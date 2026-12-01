"""Runs inside an isolated job container. Credentials and fixture headers stay in memory."""
import json, os, queue, secrets, subprocess, sys, threading, time
from pathlib import Path
import psycopg
from psycopg import sql
from contract import SHA,TREE,Stop,admission,alias,atomic,choose,fixture_catalog,host,matrix,number,probe_overlap,project,require,times
from diagnostics import StageStop, failure
from isolation import deny_model

ROOT=Path('/out')
KIT=Path(__file__).resolve().parent
sys.path[:0]=['/runtime','/runtime/tests']
now=time.monotonic
clock0=float(os.environ['CLOCK0'])
def phase(limit):
    require(now()-clock0<limit,'phase_timeout')
def snapshot():
    return host([Path('/runtime'),ROOT,Path('/tmp')])
class API:
    def __init__(self):
        self.p=subprocess.Popen([sys.executable,'-B',str(KIT/'batch_api.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,bufsize=1)
        self.q=queue.Queue()
        def read():
            for line in self.p.stdout:self.q.put(line)
            self.q.put(None)
        threading.Thread(target=read,daemon=True).start()
    def rpc(self,cmd,timeout):
        if cmd is not None:
            self.p.stdin.write(json.dumps(cmd)+'\n')
            self.p.stdin.flush()
        deadline=now()+timeout
        while True:
            remain=deadline-now()
            require(remain>0,'rpc_timeout')
            try:
                line=self.q.get(timeout=min(.2,remain))
                break
            except queue.Empty:
                if cmd and cmd.get('op')=='execute':
                    for marker in ROOT.glob('started-*'):
                        if not marker.with_name(marker.name.replace('started-','returned-',1)).exists():
                            stamp=marker.read_text('ascii')
                            if stamp:require(now()-float(stamp)<=30,'request_timeout')
        require(line is not None,'api_exit')
        reply=json.loads(line)
        if isinstance(reply.get('stop'),dict):raise StageStop(reply['stop'])
        return reply
    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:self.p.wait(3)
            except subprocess.TimeoutExpired:self.p.kill();self.p.wait(2)

def proc_metrics(pid):
    try:
        status=dict(line.split(':',1) for line in Path(f'/proc/{pid}/status').read_text().splitlines())
        ticks=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
        return [pid,int(status['VmRSS'].split()[0])*1024,int(status['VmHWM'].split()[0])*1024,
                (int(ticks[11])+int(ticks[12]))/os.sysconf('SC_CLK_TCK')]
    except (FileNotFoundError,ProcessLookupError):return None

def run():
    os.umask(0o077)
    admin_pw=sys.stdin.readline().strip()
    require(len(admin_pw)==64 and not sys.flags.optimize,'admission')
    db='amc_test_cloud'
    dsn=f'postgresql://postgres:{admin_pw}@127.0.0.1:5432/{db}'
    runtime=secrets.token_hex(32)
    observer=secrets.token_hex(32)
    for key in ('JWT_SECRET','AMC_SESSION_GENERATION','AMC_QUOTA_KEY','AMC_DB_PROOF_KEY'):
        os.environ[key]=secrets.token_hex(32)
    os.environ.update(DATABASE_URL=f'postgresql+psycopg://amc_runtime:{runtime}@127.0.0.1:5432/{db}',
                      APP_ENV='test',AMC_AUTH_DISABLED='0',AMC_TEST_PG='1',AMC_DEV_MAILBOX_DIR='/tmp/synthetic-mail',PYTHONPATH='/runtime:/runtime/tests')
    deny_model()
    result=dict(status='BLOCKED',sha=SHA,tree=TREE,batches=matrix(),admitted=False)
    save=lambda:atomic(ROOT/'matrix.json',result)
    import platform
    from PIL import features, __version__ as pillow_version
    result['environment']=dict(loopback_only=True,python=platform.python_version(),pillow=pillow_version,webp=features.version('webp'),
                               affinity=sorted(os.sched_getaffinity(0)),cpu_max=Path('/sys/fs/cgroup/cpu.max').read_text().strip(),
                               memory_max=Path('/sys/fs/cgroup/memory.max').read_text().strip())
    save()
    child=None
    stop=threading.Event()
    error=[]
    samples=[]
    stage='authentication'
    try:
        with psycopg.connect(dsn,autocommit=True,connect_timeout=3) as admin:
            values=admin.execute("select current_user,current_database(),inet_server_addr()::text,inet_server_port(),current_setting('server_version_num'),(select system_identifier::text from pg_control_system()),current_setting('listen_addresses')").fetchone()
            sid=os.environ['PG_SYSTEM_ID']
            require(values==('postgres',db,'127.0.0.1/32',5432,'160016',sid,'127.0.0.1'),'cluster_identity')
            require(admin.execute("select current_setting('data_directory'),current_setting('temp_tablespaces'),current_setting('default_tablespace')").fetchone()==('/var/lib/postgresql/data','',''),'cluster_identity')
            rules=admin.execute("select auth_method,error from pg_hba_file_rules where type like 'host%'").fetchall()
            require(rules and all(m=='scram-sha-256' and e is None for m,e in rules),'scram')
            result['system_id']=str(values[5])
            result['pg_version_num']=int(values[4])
            lsn=admin.execute('select pg_current_wal_lsn()::text').fetchone()[0]
            stage='migration'
            migrate=subprocess.run([sys.executable,'-B','migrations/apply.py'],env=os.environ|{'AMC_MIGRATION_DSN':dsn,'AMC_RUNTIME_PASSWORD':runtime},
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=90)
            migrate.check_returncode()
            require(admin.execute('select max(version) from amc_schema_versions').fetchone()==(26,),'migration')
            admin.execute(sql.SQL('create role lab_observer login nosuperuser nobypassrls password {}').format(sql.Literal(observer)))
            admin.execute('create schema observer')
            admin.execute("""create function observer.sessions() returns table(pid int,wait text,state text,blocks int[],granted bigint,waiting bigint)
             language sql security definer set search_path=pg_catalog as $$select s.pid,s.wait_event,s.state,pg_blocking_pids(s.pid),
             (select count(*) from pg_locks l where l.pid=s.pid and l.granted),(select count(*) from pg_locks l where l.pid=s.pid and not l.granted)
             from pg_stat_activity s where datname=current_database()$$""")
            admin.execute('revoke all on function observer.sessions() from public')
            admin.execute('grant usage on schema observer to lab_observer')
            admin.execute('grant execute on function observer.sessions() to lab_observer')
            result['roles']={}
            for role in ('lab_observer','amc_runtime','amc_pool_worker','amc_dispatch'):
                perms=admin.execute("select rolsuper,rolbypassrls,has_column_privilege(rolname,'amc_ops.attempts','result','select') from pg_roles where rolname=%s",(role,)).fetchone()
                require(perms and perms[:2]==(False,False) and (role=='amc_dispatch' or not perms[2]),'role_projection')
                result['roles'][role]=list(perms)
        def observe():
            try:
                with psycopg.connect(host='127.0.0.1',port=5432,user='lab_observer',password=observer,dbname=db,
                                     connect_timeout=3,options='-c statement_timeout=1500',autocommit=True) as conn,(ROOT/'postgres.jsonl').open('x') as f:
                    while not stop.is_set():
                        t=now()
                        wal,size,temp=conn.execute("select pg_wal_lsn_diff(pg_current_wal_lsn(),%s)::bigint,pg_database_size(current_database()),temp_bytes from pg_stat_database where datname=current_database()",(lsn,)).fetchone()
                        atomic(ROOT/'db-counters.json',[wal,temp])
                        sess=conn.execute('select * from observer.sessions()').fetchall()
                        state=snapshot()
                        admission(state['ram'],min(state['free'].values()),size+temp+wal,0)
                        row=dict(t=t,utc=time.time(),wal=wal,db=size,temp=temp,sessions=sess,
                                 processes=[v for pid in {1,os.getpid(),*(s[0] for s in sess),*([child.p.pid] if child else [])}
                                            if (v:=proc_metrics(pid)) is not None])
                        f.write(json.dumps(row)+'\n');f.flush()
                        require(not samples or 0<t-samples[-1]<2,'postgres_telemetry')
                        samples.append(t)
                        stop.wait(max(0,1-(now()-t)))
            except Exception:error.append('postgres_telemetry')
        thread=threading.Thread(target=observe,daemon=True);thread.start()
        def gate(render=False):
            require(not error and samples and now()-samples[-1]<2,'telemetry')
            state=snapshot();admission(state['ram'],min(state['free'].values()),0,0,render)
        def spawn():
            api=API()
            try:
                ready=api.rpc(None,12)
                require(ready.get('ready') and ready['pid']==api.p.pid,'api_health')
                api.generation=ready['generation']
                return api
            except BaseException:api.close();raise
        stage='api_start'
        child=spawn()
        stage='admission'
        start=now()
        while len([t for t in samples if t>=start])<22:
            phase(720);require(not error,'postgres_telemetry')
            time.sleep(.2)
        window=[t for t in samples if t>=start]
        require(len(window)>=20 and window[-1]-window[0]>=20 and max(b-a for a,b in zip(window,window[1:]))<2,'preflight_window')
        gate(True);result.update(admitted=True,preflight=[window[0],window[-1]],preflight_span=window[-1]-window[0],schema=26);save()
        child.close();child=None
        from app.main import app
        from pool_lab import lab_client
        from fixture import prepare
        stage='fixture'
        with lab_client(app) as api:
            fixtures={d:(prepare(api,dsn,d,True),prepare(api,dsn,d,False)) for d in (18,32)}
        result['fixture_catalog']=fixture_catalog(fixtures);save()
        phase(1200)
        for b in result['batches']:
            phase(2965);gate(True)
            a,z=fixtures[b['clip']];pairs=choose(a,z,b)
            probes=[z,a] if b['topology']=='two-tenants' else [z]
            stage='api_start'
            if b['temperature']=='cold':child=spawn()
            stage='fixture'
            b['generation']=child.generation
            b['pid']=child.p.pid
            base=child.rpc(dict(op='baseline',assets=pairs,clip=b['clip'],probers=probes),25)
            require('baseline' in base,'baseline')
            b['probe_scopes']=[alias(obj['tenant']) for obj in probes]
            b['baseline']=[[times(v) for v in pair] for pair in base['baseline']]
            stage='admission'
            gate(True);b.update(issued=b['n'],status='IN PROGRESS',utc=time.time(),began=now());save()
            stage='renderer_request'
            reply=child.rpc(dict(op='execute'),45)
            b['requests']=project(reply,pairs,b['clip'])
            b['probes']=[[times(v) for v in pair] for pair in reply['probes']]
            b['delta_ms']=[[number(v) for v in pair] for pair in reply['delta_ms']]
            probe_overlap(b['requests'],b['probe_scopes'],b['probes'])
            require(len(b['delta_ms'])==len(probes) and all(len(p)==2 and
                    (not any(r['scope']['tenant_id']!=tenant for r in b['requests']) or max(p)<=500)
                    for p,tenant in zip(b['delta_ms'],b['probe_scopes'],strict=True)),'edit_qa')
            gate();b['throughput']=number(reply['throughput']);b['status']='PASS';save()
            if b['temperature']=='warm':child.close();child=None
        result['status']='PASS'
    except Exception as exc:
        result['diagnostic']=failure(stage,exc)
        result['reason']=result['diagnostic']['code']
        result['status']='FAIL' if any(b['issued'] for b in result['batches']) else 'BLOCKED'
    finally:
        try:
            if child:child.close()
        except Exception as exc:
            result.update(status='FAIL',reason='cleanup_identity',diagnostic=failure('cleanup',exc))
        stop.set()
        if 'thread' in locals():thread.join(3)
        for b in result['batches']:
            if b['status']=='IN PROGRESS':b['status']='FAIL'
        if error:result.update(status='BLOCKED',reason='postgres_telemetry')
        save()
    return int(result['status']!='PASS')

if __name__=='__main__':
    try:sys.exit(run())
    except Exception as exc:
        diag=failure('admission',exc)
        atomic(ROOT/'startup-stop.json',diag)
        sys.exit(1)
