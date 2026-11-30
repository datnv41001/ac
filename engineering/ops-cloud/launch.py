"""Host supervisor. Run only in a separately authorized, single-use Linux lab."""
import json, os, re, secrets, shutil, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
from contract import SHA,TREE,Stop,admission,atomic,host,cgsetting,require

PG='postgres:16.16-alpine@sha256:9d9e487c1bd6413c52ccb3c02f46c8e37fa1e1d1a32a84519eb4e68d0ad1da30'
kit=Path(__file__).resolve().parent
def cmd(*args,timeout=12):
    return subprocess.check_output(list(map(str,args)),text=True,stderr=subprocess.DEVNULL,timeout=timeout).strip()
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
    mounted=False
    pg_created=False
    api_created=False
    built=False
    child=None
    status={'status':'BLOCKED','phase':'dependencies','cleanup':False,'runtime':SHA,'tree':TREE,
            'workflow_sha':os.environ['GITHUB_WORKFLOW_SHA'],'harness_tree':os.environ['LAB_HARNESS_TREE'],
            'run_id':os.environ['GITHUB_RUN_ID'],'image_version':os.environ.get('ImageVersion','unknown'),
            'runner_image':os.environ.get('ImageOS','unknown'),'cpu':next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),
            'affinity':sorted(os.sched_getaffinity(0)), 'cgroup':Path('/proc/self/cgroup').read_text().strip(),
            'quota':cgsetting('cpu.max','max 100000'),'memory_max':cgsetting('memory.max','max')}
    atomic(out/'host.json',status)
    paths=[runtime,kit,out,tmp,Path('/tmp')]
    prev=host(paths);last=time.monotonic();high=0
    volume_metrics=False
    recovering=False
    def tick(render=False):
        nonlocal prev,last,high
        t=time.monotonic()
        require(t-start<(3570 if recovering else 2990),'machine_budget')
        s=host(paths);dt=t-last
        if dt>=.85:
            require(dt<=3,'host_telemetry_gap')
            total=s['total']-prev['total'];require(total>0,'cpu_counter')
            cpu=100*(1-(s['idle']-prev['idle'])/total)
            for (new,cores),(old,previous_cores) in zip(s['quotas'],prev['quotas'],strict=True):
                require(cores==previous_cores,'cpu_counter')
                cpu=max(cpu,100*(new-old)/(1_000_000*dt*cores))
            high=high+dt if cpu>85 else 0
            require(s['oom']==prev['oom'],'oom')
            pgseries=out/'postgres.jsonl'
            if pgseries.exists() and not recovering:
                require(time.time()-pgseries.stat().st_mtime<3,'postgres_telemetry')
            pgbytes=0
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
            faults.append(str(exc) if type(exc)==Stop else 'host_telemetry_gap')
    def guard():
        if faults:raise Stop(faults[0])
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
        require(code==0,'stage_exit')
    def interrupt(*unused):raise Stop('cancelled')
    signal.signal(signal.SIGTERM,interrupt)
    # A read-only probe of the daemon backing filesystem. No bulk cleanup on shared hosts.
    def label_ok(kind,name):
        fmt='{{index .Config.Labels "amc.lab"}}' if kind=='container' else '{{index .Labels "amc.lab"}}'
        return cmd('docker',kind,'inspect','-f',fmt,name)==label
    try:
        tick();watcher.start()
        bounded(['docker','pull',PG],120)
        bounded(['docker','build','--label','amc.lab='+label,'-t',image,'-f',str(kit/'Dockerfile'),str(kit)],240)
        built=True
        guard()
        # The volume lives under the daemon root. Measure its actual free bytes inside its mount.
        cmd('docker','volume','create','--label','amc.lab='+label,vol);mounted=True
        ds=cmd('docker','run','--rm','--network','none','-v',vol+':/measure:ro','--entrypoint','df',PG,'-Pk','/measure')
        require(int(ds.splitlines()[-1].split()[-3])*1024>=20*1024**3,'pg_disk')
        status.update(phase='startup',post_dependency_ram=prev['ram'],post_dependency_disk=min(prev['free'].values()),volume_kib=int(ds.splitlines()[-1].split()[-3]));atomic(out/'host.json',status)
        secretfile.write_text(password,encoding='ascii');secretfile.chmod(0o444)
        cmd('docker','create','--name',pg,'--label','amc.lab='+label,'--network','none','--log-driver','none',
            '-v',vol+':/var/lib/postgresql/data','-v',str(secretfile)+':/run/lab-password:ro',
            '-e','POSTGRES_PASSWORD_FILE=/run/lab-password','-e','POSTGRES_DB=amc_test_cloud',
            '-e','POSTGRES_INITDB_ARGS=--auth-local=scram-sha-256 --auth-host=scram-sha-256','-e','POSTGRES_HOST_AUTH_METHOD=scram-sha-256',
            PG,'postgres','-c','listen_addresses=127.0.0.1','-c','log_min_error_statement=panic','-c','log_statement=none')
        pg_created=True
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
        volume_metrics=True
        guard()
        status.update(phase='renderer',system_id=sid);atomic(out/'host.json',status)
        cmd('docker','create','--name',api,'--label','amc.lab='+label,'--network','container:'+pg,'--pid','container:'+pg,
            '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user',f'{os.getuid()}:{os.getgid()}',
            '--log-driver','none','-i','-v',str(runtime)+':/runtime:ro','-v',str(kit)+':/lab:ro',
            '-v',str(out)+':/out','-v',str(tmp)+':/tmp','-e','PG_SYSTEM_ID='+sid,'-e','CLOCK0='+str(start),
            image,'python','-B','/lab/execute.py')
        api_created=True
        bounded(['docker','start','-ai',api],max(1,3000-(time.monotonic()-start)),(password+'\n').encode())
        require(cmd('docker','inspect','-f','{{.State.ExitCode}} {{.State.OOMKilled}}',api)=='0 false','api_exit')
        require(json.loads((out/'matrix.json').read_text())['status']=='PASS','matrix')
        guard();status.update(status='PASS',phase='complete')
    except BaseException as ex:
        status.update(reason=str(ex) if type(ex)==Stop else type(ex).__name__)
        try:
            result=json.loads((out/'matrix.json').read_text())
            if any(b['issued'] for b in result['batches']):status['status']='FAIL'
        except (OSError,ValueError):pass
    finally:
        recovering=True
        volume_metrics=False
        recovery_start=time.monotonic()
        if child and child.poll() is None:child.terminate();child.wait(timeout=5)
        cleaned=True
        for owned,kind,name in [(api_created,'container',api),(pg_created,'container',pg),(mounted,'volume',vol),(built,'image',image)]:
            if not owned:continue
            try:
                require(label_ok(kind,name) if kind!='image' else cmd('docker','image','inspect','-f','{{index .Config.Labels "amc.lab"}}',name)==label,'cleanup_identity')
                if kind=='container':
                    cmd('docker','stop','-t','10',name,timeout=15)
                    if cmd('docker','inspect','-f','{{.State.OOMKilled}}',name)!='false':
                        status.update(status='FAIL',reason='oom')
                cmd('docker',kind,'rm',name)
            except Exception:cleaned=False
        try:
            for args in [('ps','-aq'),('volume','ls','-q'),('image','ls','-q')]:
                if cmd('docker',*args,'--filter','label=amc.lab='+label):cleaned=False
        except Exception:cleaned=False
        secretfile.unlink(missing_ok=True)
        shutil.rmtree(private)
        stopped.set()
        if watcher.is_alive():watcher.join(3)
        status.update(cleanup=cleaned,wall_seconds=time.monotonic()-start,recovery_seconds=time.monotonic()-recovery_start)
        if not cleaned or (faults and status['status']=='PASS'):status['status']='BLOCKED'
        atomic(out/'host.json',status)
    return int(status['status']!='PASS')

if __name__=='__main__':sys.exit(main())
