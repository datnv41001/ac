"""Host supervisor. Run only in a separately authorized, single-use Linux lab."""
import json, os, re, secrets, shutil, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
from diagnostics import StageStop,check,failure,record_stop
from contract import alias,SHA,TREE,Stop,admission,atomic,host,cgsetting,require

PG='postgres:16.16-alpine@sha256:9d9e487c1bd6413c52ccb3c02f46c8e37fa1e1d1a32a84519eb4e68d0ad1da30'
kit=Path(__file__).resolve().parent
def cmd(*args,timeout=12):
    return subprocess.check_output(list(map(str,args)),text=True,stderr=subprocess.DEVNULL,timeout=timeout).strip()
def isolation_checks(cfg, pgid, pgname, uid, mounts):
    hostcfg=cfg['HostConfig']
    actual={m['Destination']:(m['Source'],m['RW']) for m in cfg['Mounts']}
    env_names={v.partition('=')[0] for v in cfg['Config']['Env']}
    return dict(namespace=all(hostcfg[key] in {'container:'+pgid,'container:'+pgname} for key in ('NetworkMode','PidMode')),
                private_ports=not hostcfg['PortBindings'] and not hostcfg['PublishAllPorts'],
                nonroot=cfg['Config']['User'].split(':')[0]==str(uid) and uid>0,
                readonly=hostcfg['ReadonlyRootfs'] is True,
                capabilities=hostcfg['CapDrop']==['ALL'] and not hostcfg['CapAdd'] and not hostcfg['Privileged'],
                privileges='no-new-privileges' in hostcfg['SecurityOpt'],
                mounts=actual==mounts and not any('docker.sock' in src for src,rw in actual.values()),
                environment=env_names<={'PATH','LANG','GPG_KEY','PYTHON_VERSION','PYTHON_SHA256','PYTHONUNBUFFERED','PYTHONDONTWRITEBYTECODE','PG_SYSTEM_ID','CLOCK0'})

def recover(child, label, resources, private, query):
    checks={}
    try:
        if child and child.poll() is None:
            child.terminate()
            try:child.wait(3)
            except subprocess.TimeoutExpired:child.kill();child.wait(2)
        checks['child']=child is None or child.poll() is not None
    except Exception:checks['child']=False
    for key,kind,name in resources:
        try:
            listing={'container':('ps','-a'),'volume':('volume','ls'),'image':('image','ls')}[kind]
            def owned():
                return query('docker',*listing,'--no-trunc','-q','--filter','label=amc.lab='+label).split() if kind!='volume' else query('docker',*listing,'-q','--filter','label=amc.lab='+label).split()
            healthy=True
            for oid in owned():
                cfg=json.loads(query('docker',kind,'inspect',oid))[0]
                labels=(cfg if kind=='volume' else cfg['Config'])['Labels']
                require(labels.get('amc.lab')==label,'cleanup_identity')
                names=cfg.get('RepoTags',[]) if kind=='image' else [cfg['Name'].lstrip('/')]
                if name not in names and name+':latest' not in names:continue
                if kind=='container':
                    query('docker','stop','-t','5',oid,timeout=8)
                    healthy &= query('docker','inspect','-f','{{.State.OOMKilled}}',oid)=='false'
                query('docker',kind,'rm',oid)
            checks[key]=healthy
        except Exception:checks[key]=False
    # Re-list even after timeout or a failure at an earlier cleanup step.
    for kind,listing in [('containers',('ps','-aq')),('volumes',('volume','ls','-q')),('images',('image','ls','-q'))]:
        try:checks[kind]=not query('docker',*listing,'--filter','label=amc.lab='+label)
        except Exception:checks[kind]=False
    try:shutil.rmtree(private);checks['private']=not private.exists()
    except OSError:checks['private']=False
    return checks

def main():
    require(sys.platform=='linux' and os.getuid()!=0,'runner')
    require(len(sys.argv)==3,'paths')
    runtime=Path(sys.argv[1]).resolve(strict=True);out=Path(sys.argv[2]).resolve(strict=True)
    require(cmd('git','-C',runtime,'rev-parse','HEAD','HEAD^{tree}').splitlines()==[SHA,TREE] and not cmd('git','-C',runtime,'status','--porcelain'),'checkout')
    start=float(os.environ['LAB_MONO'])
    require(0<=time.monotonic()-start<720,'clock')
    label='amc-cloud-'+secrets.token_hex(9)
    image=label+'-app';pg=label+'-pg';api=label+'-api';vol=label+'-data'
    private=Path(tempfile.mkdtemp(dir=os.environ['RUNNER_TEMP']))
    tmp=private/'tmp';tmp.mkdir()
    secretfile=private/'init';password=secrets.token_hex(32)
    stage='dependency'
    child=None
    status={'status':'BLOCKED','phase':'dependencies','cleanup':False,'runtime':SHA,'tree':TREE,
            'workflow_sha':os.environ['GITHUB_WORKFLOW_SHA'],'harness_tree':os.environ['LAB_HARNESS_TREE'],
            'started':start,'run_id':os.environ['GITHUB_RUN_ID'],'image_version':os.environ.get('ImageVersion','unknown'),
            'runner_image':os.environ.get('ImageOS','unknown'),'cpu':next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),
            'affinity':sorted(os.sched_getaffinity(0)), 'cgroup':Path('/proc/self/cgroup').read_text().strip(),
            'quota':cgsetting('cpu.max','max 100000'),'memory_max':cgsetting('memory.max','max')}
    atomic(out/'host.json',status)
    paths=[runtime,kit,out,tmp,Path('/tmp')]
    prev=host(paths);last=time.monotonic();high=0
    volume_lock=threading.Lock()
    volume_metrics=False
    recovering=False
    def tick(render=False):
        nonlocal prev,last,high
        t=time.monotonic()
        require(t-start<(3240 if recovering else 2990),'machine_budget')
        s=host(paths);dt=t-last
        if dt>=.85:
            require(dt<2,'host_telemetry_gap')
            total=s['total']-prev['total'];require(total>0,'cpu_counter')
            cpu=100*(1-(s['idle']-prev['idle'])/total)
            for (new,cores),(old,previous_cores) in zip(s['quotas'],prev['quotas'],strict=True):
                require(cores==previous_cores,'cpu_counter')
                cpu=max(cpu,100*(new-old)/(1_000_000*dt*cores))
            high=high+dt if cpu>85 else 0
            require(s['oom']==prev['oom'],'oom')
            pgseries=out/'postgres.jsonl'
            if pgseries.exists() and not recovering:
                marker=out/'observer-stop.json'
                if marker.exists():
                    raise StageStop(check(json.loads(marker.read_bytes())))
                require(time.time()-pgseries.stat().st_mtime<2,'postgres_telemetry')
            pgbytes=0
            with volume_lock:
                if volume_metrics:
                    fields=cmd('docker','exec',pg,'sh','-ec','df -Pk "$PGDATA" | tail -1; du -sk "$PGDATA"',timeout=2).splitlines()
                    s['free']['PGDATA']=int(fields[0].split()[-3])*1024
                    pgbytes=int(fields[1].split()[0])*1024
                    counters=out/'db-counters.json'
                    churn=json.loads(counters.read_text()) if counters.exists() else [0,0]
                    admission(s['ram'],min(s['free'].values()),pgbytes+sum(churn),high)
            with (out/'host.jsonl').open('a') as f:
                f.write(json.dumps(dict(t=t,utc=time.time(),ram=s['ram'],free=list(s['free'].values()),cpu=cpu,pgdata=pgbytes))+'\n')
            prev=s;last=t
        admission(s['ram'],min(s['free'].values()),0,high,render)
    stopped=threading.Event()
    faults=[]
    def monitor():
        try:
            while not stopped.is_set():
                sample=time.monotonic()
                tick()
                stopped.wait(max(0,1-(time.monotonic()-sample)))
        except Exception as exc:
            faults.append(failure('admission',exc))
    def guard():
        if faults:raise StageStop(faults[0])
        require(time.monotonic()-start<2990,'machine_budget')
    watcher=threading.Thread(target=monitor,daemon=True)
    def bounded(args,limit,stdin=None):
        nonlocal child
        child=subprocess.Popen(args,stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if stdin:
            child.stdin.write(stdin);child.stdin.close()
        until=time.monotonic()+limit
        while child.poll() is None:
            guard();require(time.monotonic()<until,'stage_timeout');time.sleep(.25)
        code=child.returncode;child=None
        if code:raise subprocess.CalledProcessError(code,args[0])
    def interrupt(*unused):raise Stop('cancelled')
    signal.signal(signal.SIGTERM,interrupt)
    # A read-only probe of the daemon backing filesystem. No bulk cleanup on shared hosts.
    try:
        tick();watcher.start()
        bounded(['docker','pull',PG],120)
        bounded(['docker','build','--label','amc.lab='+label,'-t',image,'-f',str(kit/'Dockerfile'),str(kit)],240)
        stage='docker'
        guard()
        # The volume lives under the daemon root. Measure its actual free bytes inside its mount.
        cmd('docker','volume','create','--label','amc.lab='+label,vol)
        ds=cmd('docker','run','--rm','--network','none','-v',vol+':/measure:ro','--entrypoint','df',PG,'-Pk','/measure')
        require(int(ds.splitlines()[-1].split()[-3])*1024>=20*1024**3,'pg_disk')
        status.update(phase='startup',post_dependency_ram=prev['ram'],post_dependency_disk=min(prev['free'].values()),volume_kib=int(ds.splitlines()[-1].split()[-3]));atomic(out/'host.json',status)
        secretfile.write_text(password,encoding='ascii');secretfile.chmod(0o444)
        cmd('docker','create','--name',pg,'--label','amc.lab='+label,'--network','none','--log-driver','none',
            '-v',vol+':/var/lib/postgresql/data','-v',str(secretfile)+':/run/lab-password:ro',
            '-e','POSTGRES_PASSWORD_FILE=/run/lab-password','-e','POSTGRES_DB=amc_test_cloud',
            '-e','POSTGRES_INITDB_ARGS=--auth-local=scram-sha-256 --auth-host=scram-sha-256','-e','POSTGRES_HOST_AUTH_METHOD=scram-sha-256',
            PG,'postgres','-c','listen_addresses=127.0.0.1','-c','log_min_error_statement=panic','-c','log_statement=none')
        stage='postgres_start'
        cmd('docker','start',pg)
        until=time.monotonic()+60
        while True:
            guard()
            probe=subprocess.run(['docker','exec',pg,'pg_isready','-h','127.0.0.1','-U','postgres','-d','amc_test_cloud'],capture_output=True,timeout=2)
            if probe.returncode==0:break
            require(time.monotonic()<until,'pg_start');time.sleep(.5)
        ctrl=cmd('docker','exec','-u','postgres',pg,'pg_controldata','/var/lib/postgresql/data')
        sid=re.search(r'^Database system identifier:\s*(\d+)$',ctrl,re.M).group(1)
        cfg=json.loads(cmd('docker','inspect',pg))[0]
        require(cfg['HostConfig']['NetworkMode']=='none' and not cfg['HostConfig']['PortBindings'] and cfg['State']['Running'],'pg_isolation')
        with volume_lock:
            volume_metrics=True
        guard()
        status.update(phase='renderer',system_id=sid);atomic(out/'host.json',status)
        cmd('docker','create','--name',api,'--label','amc.lab='+label,'--network','container:'+pg,'--pid','container:'+pg,
            '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user',f'{os.getuid()}:{os.getgid()}',
            '--log-driver','none','-i','-v',str(runtime)+':/runtime:ro','-v',str(kit)+':/lab:ro',
            '-v',str(out)+':/out','-v',str(tmp)+':/tmp','-e','PG_SYSTEM_ID='+sid,'-e','CLOCK0='+str(start),
            image,'python','-B','/lab/execute.py')
        stage='api_start'
        inspect=json.loads(cmd('docker','inspect',api))[0]
        status['isolation']=isolation_checks(inspect,cfg['Id'],pg,os.getuid(),{'/runtime':(str(runtime),False),'/lab':(str(kit),False),'/out':(str(out),True),'/tmp':(str(tmp),True)})
        require(all(status['isolation'].values()),'isolation')
        stage='renderer_request'
        bounded(['docker','start','-ai',api],max(1,3000-(time.monotonic()-start)),(password+'\n').encode())
        require(cmd('docker','inspect','-f','{{.State.ExitCode}} {{.State.OOMKilled}}',api)=='0 false','api_exit')
        require(json.loads((out/'matrix.json').read_text())['status']=='PASS','matrix')
        guard();status.update(status='PASS',phase='complete')
    except BaseException as ex:
        diagnostic=failure(stage,ex)
        record_stop(status,diagnostic)
        try:
            if (out/'startup-stop.json').exists():
                startup=check(json.loads((out/'startup-stop.json').read_text()))
                if diagnostic['code']=='stage_exit':
                    status.update(diagnostic=startup,reason=startup['code'])
                else:
                    record_stop(status,startup)
            result=json.loads((out/'matrix.json').read_text())
            if result.get('diagnostic') and diagnostic['code']=='stage_exit':
                source=check(result['diagnostic'])
                if status['diagnostic']==diagnostic:
                    status.update(diagnostic=source,reason=source['code'])
                else:
                    record_stop(status,source)
            if any(b['issued'] for b in result['batches']):status['status']='FAIL'
        except (OSError,ValueError,Stop,KeyError):pass
    finally:
        recovering=True
        with volume_lock:
            volume_metrics=False
        recovery_start=time.monotonic()
        resources=[('api','container',api),('postgres','container',pg),('volume','volume',vol),('image','image',image)]
        def recovery_query(*args,timeout=12):
            remaining=start+3240-time.monotonic()
            require(remaining>0,'machine_budget')
            return cmd(*args,timeout=min(timeout,remaining))
        status['postcheck']=recover(child,label,resources,private,recovery_query)
        cleaned=all(status['postcheck'].values())
        status['observed_ids']={event:sorted(alias(p.name.split('-')[1]) for p in out.glob(event+'-*') if re.fullmatch(event+'-[0-9a-f]{32}',p.name)) for event in ('started','committed')}
        status['counts']={event:len(ids) for event,ids in status['observed_ids'].items()}
        stopped.set()
        if watcher.is_alive():watcher.join(3)
        finished=time.monotonic()
        cleaned=cleaned and not watcher.is_alive() and finished-start<=3240
        status.update(cleanup=cleaned,finished=finished,wall_seconds=finished-start,recovery_seconds=finished-recovery_start)
        for fault in faults:
            record_stop(status,fault)
        if not cleaned:
            record_stop(status,failure('cleanup',Stop('cleanup_identity')))
        if not cleaned or (faults and status['status']=='PASS'):
            if status['status']!='FAIL':status['status']='BLOCKED'
        atomic(out/'host.json',status)
    return int(status['status']!='PASS')

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        print(json.dumps(failure('admission',exc)))
        sys.exit(1)
