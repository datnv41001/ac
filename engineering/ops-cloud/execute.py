"""Runs inside an isolated job container. Credentials and fixture headers stay in memory."""
import json, os, queue, secrets, subprocess, sys, threading, time
from pathlib import Path
import psycopg
from psycopg import sql
from contract import SHA,TREE,Stop,admission,alias,atomic,choose,fixture_catalog,host,matrix,number,probe_overlap,project,require,times
from diagnostics import StageStop, failure, record_stop
from observer import ChildSlot, Observation, observe, step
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
            try:
                for line in self.p.stdout:self.q.put(line)
            except (OSError, UnicodeError) as exc:
                self.q.put(StageStop(failure('rpc',exc)))
            finally:
                self.q.put(None)
        self.reader=threading.Thread(target=read,daemon=True)
        self.reader.start()
    def rpc(self,cmd,timeout,health=None):
        if cmd is not None:
            try:
                self.p.stdin.write(json.dumps(cmd)+'\n')
                self.p.stdin.flush()
            except (OSError,UnicodeError) as exc:
                raise StageStop(failure('rpc',exc)) from None
        deadline=now()+timeout
        while True:
            if health is not None:health()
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
        if isinstance(line,StageStop):raise line
        require(line is not None,'api_exit')
        try:
            reply=json.loads(line)
        except json.JSONDecodeError as exc:
            raise StageStop(failure('rpc',exc)) from None
        if isinstance(reply.get('stop'),dict):raise StageStop(reply['stop'])
        return reply
    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:self.p.wait(3)
            except subprocess.TimeoutExpired:self.p.kill();self.p.wait(2)
        self.reader.join(2)
        require(not self.reader.is_alive(),'api_exit')
        self.p.stdout.close()
        self.p.stdin.close()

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
    observation=Observation()
    slot=ChildSlot()
    thread=None
    pending_cleanup=[]
    def close_child(api):
        try:
            slot.retire(api.p)
        except Exception:
            try:
                api.close()
            except Exception as cleanup_exc:
                pending_cleanup.append(failure('cleanup',cleanup_exc))
            raise
        api.close()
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
        def connect_observer():
            return psycopg.connect(host='127.0.0.1',port=5432,user='lab_observer',password=observer,dbname=db,
                                   connect_timeout=3,options='-c statement_timeout=1500',autocommit=True)
        thread=threading.Thread(target=observe,args=(connect_observer,lsn,ROOT,snapshot,stop,observation,slot),daemon=True)
        thread.start()
        def gate(render=False):
            observation.snapshot(fresh=True)
            state=snapshot();admission(state['ram'],min(state['free'].values()),0,0,render)
        def spawn():
            api=API()
            try:
                slot.register(api.p)
            except Exception:
                try:
                    api.close()
                except Exception as cleanup_exc:
                    pending_cleanup.append(failure('cleanup',cleanup_exc))
                raise
            try:
                ready=api.rpc(None,12)
                require(ready.get('ready') and ready['pid']==api.p.pid,'api_health')
                api.generation=ready['generation']
                return api
            except BaseException:
                try:
                    close_child(api)
                except Exception as cleanup_exc:
                    pending_cleanup.append(failure('cleanup',cleanup_exc))
                raise
        stage='api_start'
        child=spawn()
        stage='admission'
        start=now()
        while len([t for t in observation.snapshot() if t>=start])<22:
            phase(720)
            time.sleep(.2)
        window=[t for t in observation.snapshot(fresh=True) if t>=start]
        require(len(window)>=20 and window[-1]-window[0]>=20 and max(b-a for a,b in zip(window,window[1:]))<2,'preflight_window')
        gate(True);result.update(admitted=True,preflight=[window[0],window[-1]],preflight_span=window[-1]-window[0],schema=26);save()
        retiring,child=child,None
        close_child(retiring)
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
            probes=[p for p in (z,a) if any(actor['scope']['tenant_id'] != p['tenant'] for actor,_ in pairs)]
            stage='api_start'
            if b['temperature']=='cold':child=spawn()
            stage='fixture'
            b['generation']=child.generation
            b['pid']=child.p.pid
            base=child.rpc(dict(op='baseline',assets=pairs,clip=b['clip'],probers=probes),25,lambda:observation.snapshot(fresh=True))
            require('baseline' in base,'baseline')
            b['probe_scopes']=[alias(obj['tenant']) for obj in probes]
            b['baseline']=[[times(v) for v in pair] for pair in base['baseline']]
            stage='admission'
            gate(True);b.update(issued=b['n'],status='IN PROGRESS',utc=time.time(),began=now());save()
            stage='renderer_request'
            reply=child.rpc(dict(op='execute'),45,lambda:observation.snapshot(fresh=True))
            b['requests']=project(reply,pairs,b['clip'])
            b['probes']=[[times(v) for v in pair] for pair in reply['probes']]
            b['delta_ms']=[[number(v) for v in pair] for pair in reply['delta_ms']]
            probe_overlap(b['requests'],b['probe_scopes'],b['probes'])
            require(len(b['delta_ms'])==len(probes) and all(len(p)==2 and max(p)<=500 for p in b['delta_ms']),'edit_qa')
            gate();b['throughput']=number(reply['throughput']);b['status']='PASS';save()
            if b['temperature']=='warm':
                retiring,child=child,None
                close_child(retiring)
        result['status']='PASS'
    except Exception as exc:
        record_stop(result,failure(stage,exc))
        result['status']='FAIL' if any(b['issued'] for b in result['batches']) else 'BLOCKED'
    finally:
        try:
            if child:close_child(child)
        except Exception as exc:
            pending_cleanup.append(failure('cleanup',exc))
        stop.set()
        if thread is not None and thread.ident is not None:
            thread.join(3)
            if thread.is_alive():
                try:
                    with step("join"):
                        raise Stop("postgres_telemetry")
                except StageStop as exc:
                    pending_cleanup.append(exc.receipt)
        for diagnostic in [*observation.faults(), *pending_cleanup]:
            record_stop(result,diagnostic)
        if "diagnostic" in result:
            result['status']='FAIL' if any(b['issued'] for b in result['batches']) else 'BLOCKED'
        for b in result['batches']:
            if b['status']=='IN PROGRESS':b['status']='FAIL'
        try:
            save()
        except (OSError,ValueError,TypeError):
            if 'diagnostic' in result:
                raise StageStop(result['diagnostic']) from None
            raise
    return int(result['status']!='PASS')

if __name__=='__main__':
    try:sys.exit(run())
    except Exception as exc:
        diag=failure('admission',exc)
        atomic(ROOT/'startup-stop.json',diag)
        sys.exit(1)
