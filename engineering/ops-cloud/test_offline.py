"""Contract tests run without PostgreSQL, renderer, network, Docker or provider."""
import copy, hashlib, io, json, sys, tempfile, unittest
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
from contract import GIB,SHA,TREE,Stop,admission,cgroup_chain,choose,matrix,project
from seal import seal,validate_matrix
from types import SimpleNamespace

def actor(tenant):
    return dict(tenant=tenant,scope=dict(tenant_id=tenant,client_id='c',brand_id='b',campaign_id='p'),
                boards=[dict(storyboard_document_id=tenant+str(i),expected_run_id='r',expected_revision=2,
                             expected_content_digest='a'*64,expected_landing_digest='b'*64) for i in (0,1)])
def raw(a,board):
    return dict(id='request',receipt='receipt',scope=a['scope'],board_id=board['storyboard_document_id'],
                revision=2,pin='a'*64,distribution_digest='d'*64,source_revisions='e'*64,board_digest='f'*64,qa_receipt='qa',
                start=1,end=2,utc_start=1,utc_end=2,backend=3,http=200,latency_ms=1000,commit_ms=5,render_ms=800,render_start=1,render_end=1.8,
                media_bytes={f:10 for f in ('poster.png','preview.webm','captions.vtt')},
                media_hashes={f:'a'*64 for f in ('poster.png','preview.webm','captions.vtt')},
                locks=[[1,1.1]],do_commit=[[1.9,2]],do_rollback=[],first_lock_hold_bounds_ms=[800,1000],foreign_read_http=404)

class Admission(unittest.TestCase):
    def test_exact_limits(self):admission(4*GIB,20*GIB,2*GIB,14.99,True)
    def test_general_memory(self):
        with self.assertRaisesRegex(Stop,'ram'):admission(2*GIB-1,20*GIB,0,0)
    def test_renderer_memory(self):
        with self.assertRaisesRegex(Stop,'ram'):admission(4*GIB-1,20*GIB,0,0,True)
    def test_disk(self):
        with self.assertRaisesRegex(Stop,'disk'):admission(4*GIB,20*GIB-1,0,0)
    def test_growth(self):
        with self.assertRaisesRegex(Stop,'growth'):admission(4*GIB,20*GIB,2*GIB+1,0)
    def test_cpu(self):
        with self.assertRaisesRegex(Stop,'cpu'):admission(4*GIB,20*GIB,0,15)
    def test_cgroup_ancestors(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();leaf=root/'s'/'job';leaf.mkdir(parents=True);(leaf/'cgroup.controllers').touch()
            self.assertEqual(cgroup_chain(root,'/s/job'),[leaf,leaf.parent,root])
            with self.assertRaises(Stop):cgroup_chain(root,'../outside')

class Measurements(unittest.TestCase):
    def setUp(self):
        self.a=actor('A');self.z=actor('Z');self.pair=[(self.a,self.a['boards'][0])]
        self.row=raw(*self.pair[0])
    def test_all_cells(self):
        m=matrix();self.assertEqual((len(m),sum(b['n'] for b in m)),(24,36))
        for cold,warm in zip(m[::2],m[1::2]):
            self.assertEqual((cold['temperature'],warm['temperature']),('cold','warm'))
            self.assertEqual({k:cold[k] for k in ('n','topology','clip')},{k:warm[k] for k in ('n','topology','clip')})
            p=choose(self.a,self.z,cold);self.assertEqual(len(p),cold['n'])
            if len(p)==2:
                self.assertEqual(p[0][0]['tenant']==p[1][0]['tenant'],cold['topology']!='two-tenants')
                self.assertEqual(p[0][1]==p[1][1],cold['topology']=='same-board')
    def test_same_tenant_refused(self):
        with self.assertRaises(Stop):choose(self.a,self.a,matrix()[0])
    def test_valid_projection_strips_payload(self):
        self.row['headers']={'Authorization':'SYNTHETIC-SENTINEL'}
        r=project({'requests':[self.row]},self.pair,18)
        self.assertNotIn('SENTINEL',json.dumps(r))
        self.assertEqual(r[0]['qa'],hashlib.sha256(b'qa').hexdigest())
    def test_scope(self):
        self.row['scope']=self.z['scope']
        with self.assertRaises(Stop):project({'requests':[self.row]},self.pair,18)
    def test_revision(self):
        self.row['revision']=3
        with self.assertRaises(Stop):project({'requests':[self.row]},self.pair,18)
    def test_timeout(self):
        self.row['latency_ms']=30001
        with self.assertRaises(Stop):project({'requests':[self.row]},self.pair,18)
    def test_cross_tenant_read(self):
        self.row['foreign_read_http']=200
        with self.assertRaises(Stop):project({'requests':[self.row]},self.pair,18)
    def test_partial(self):
        with self.assertRaises(Stop):project({'requests':[]},self.pair,18)
    def test_duplicate(self):
        with self.assertRaises(Stop):project({'requests':[self.row]*2},self.pair*2,18)

class Disclosure(unittest.TestCase):
    def completed_fixture(self):
        from contract import alias,fixture_catalog
        batches=matrix()
        a,z=actor('A'),actor('B')
        z['scope'].update(client_id='cz',brand_id='bz',campaign_id='pz')
        for i,b in enumerate(batches):
            pairs=choose(a,z,b)
            start=125+i*4
            items=[]
            for j,(account,board) in enumerate(pairs):
                row=raw(account,board)
                row.update(id=f'{i}-{j}',receipt=f'rc-{i}-{j}',start=start,end=start+1,
                           utc_start=start+1000,utc_end=start+1001,render_start=start+.1,render_end=start+.9,
                           locks=[[start,start+.1]],do_commit=[[start+.9,start+1]],commit_ms=100)
                items.append(row)
            peers=[alias('B'),alias('A')] if b['topology']=='two-tenants' and b['n']==2 else [alias('B')]
            def probes(t):
                return [[dict(start=t,end=t+.1,ms=100,tenant=scope,op=op) for op in ('edit','qa')] for scope in peers]
            b.update(issued=b['n'],status='PASS',pid=100+i//2,generation=f'{i//2:032x}',requests=project({'requests':items},pairs,b['clip']),
                     began=start,utc=start+1000,throughput=b['n'],baseline=probes(start-1),probes=probes(start+.3),
                     delta_ms=[[0,0] for _ in peers],probe_scopes=peers)
        return dict(fixture_catalog=fixture_catalog({d:(a,z) for d in (18,32)}),batches=batches,sha=SHA,tree=TREE,admitted=True,schema=26,status='PASS',system_id='77123',pg_version_num=160016,
                    environment=dict(python='3.12',pillow='12.0',webp='1.4',affinity=[0],cpu_max='max 100000',memory_max='max',loopback_only=True),
                    roles={r:[False,False,r=='amc_dispatch'] for r in ('amc_runtime','amc_dispatch','amc_pool_worker','lab_observer')},
                    preflight=[100,121],preflight_span=21)
    def test_mock_complete_matrix(self):
        self.assertEqual(validate_matrix(self.completed_fixture())['status'],'PASS')
    def test_changed_warm_process(self):
        v=self.completed_fixture();v['batches'][1]['pid']+=1
        with self.assertRaisesRegex(Stop,'cold_warm'):validate_matrix(v)
    def test_probe_after_render_is_not_contention(self):
        v=self.completed_fixture()
        v['batches'][0]['probes'][0][0]['start']=127
        with self.assertRaisesRegex(Stop,'probe_overlap'):validate_matrix(v)
    def test_edit_qa_501ms(self):
        v=self.completed_fixture();v['batches'][0]['delta_ms'][0][1]=501
        with self.assertRaisesRegex(Stop,'edit_qa'):validate_matrix(v)
    def test_provider_fence(self):
        from isolation import deny_model
        worker=SimpleNamespace(bounded_call=lambda:1)
        with patch.dict(sys.modules,{'app':SimpleNamespace(pool_worker=worker)}),patch('isolation.Path.iterdir',return_value=[Path('lo')]),patch('isolation.Path.read_text',return_value='Iface Destination'),patch('sys.addaudithook') as hook:
            deny_model()
            with self.assertRaisesRegex(RuntimeError,'provider_disabled'):worker.bounded_call()
            guard=hook.call_args.args[0]
            guard('socket.connect',(None,('127.0.0.1',5432)))
            with self.assertRaises(PermissionError):guard('socket.connect',(None,('192.0.2.1',443)))
    def test_external_interface(self):
        from isolation import deny_model
        with patch.dict(sys.modules,{'app':SimpleNamespace(pool_worker=SimpleNamespace())}),patch('isolation.Path.iterdir',return_value=[Path('lo'),Path('eth0')]),patch('sys.addaudithook'):
            with self.assertRaisesRegex(RuntimeError,'unexpected_network'):deny_model()
    def test_uncertain_is_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'private.txt').write_text('SYNTHETIC-SENTINEL')
            seal(p,p/'public')
            self.assertEqual(json.loads((p/'public/summary.json').read_text())['status'],'BLOCKED')
            self.assertFalse((p/'public/private.txt').exists())
            for line in (p/'public/SHA256SUMS.txt').read_text().splitlines():
                h,f=line.split();self.assertEqual(h,hashlib.sha256((p/'public'/f).read_bytes()).hexdigest())
    def test_unreviewed_field(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'host.jsonl').write_text(json.dumps({'Authorization':'SYNTHETIC-SENTINEL'}))
            with self.assertRaises(Stop):seal(p,p/'public')
            self.assertFalse((p/'public').exists())
    def test_false_pass(self):
        with self.assertRaises(Stop):validate_matrix(dict(batches=matrix(),sha=SHA,tree=TREE,status='PASS'))
    def test_interruption(self):
        m=matrix();m[0].update(status='IN PROGRESS',issued=1)
        v=validate_matrix(dict(batches=m,sha=SHA,tree=TREE,status='BLOCKED'))
        self.assertEqual(v['batches'][0]['status'],'FAIL')
    def test_nonfinite(self):
        m=matrix();m[0]['utc']=float('nan')
        with self.assertRaises(Stop):validate_matrix(dict(batches=m,sha=SHA,tree=TREE,status='BLOCKED'))

class SealEvidence(unittest.TestCase):
    """Each mutation is applied to a full, sealable synthetic execution."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.doc=Disclosure().completed_fixture()
        self.identity=dict(workflow_sha='a'*40,harness_tree='b'*40,run_id='987')
        self.host=dict(status='PASS',runtime=SHA,tree=TREE,phase='complete',cleanup=True,system_id='77123',
                       postcheck=dict.fromkeys('api postgres volume image containers volumes images child private'.split(),True),
                       isolation=dict.fromkeys('namespace private_ports nonroot readonly capabilities privileges mounts environment'.split(),True),
                       started=95,finished=222,wall_seconds=127,recovery_seconds=2,affinity=[0],cgroup='/',quota='max 100000',
                       memory_max='max',image_version='20261130',runner_image='ubuntu24',cpu='synthetic',post_dependency_ram=6*GIB,
                       post_dependency_disk=25*GIB,volume_kib=25*1024**2,counts={'started':36,'committed':36},**self.identity)
        ids=sorted(r['id'] for b in self.doc['batches'] for r in b['requests'])
        self.host['observed_ids']=dict(started=ids,committed=ids)
        self.series={}
        for name in ('host','postgres'):
            self.series[name]=[dict(t=i,utc=i+1000,**(dict(ram=6*GIB,free=[25*GIB],cpu=20,pgdata=1024) if name=='host' else
                dict(wal=8,db=1024,temp=0,required_pids=[1,2,3],retired_backends=[],processes=[[pid,10,12,1] for pid in (1,2,3)],sessions=[[1,None,'active',[],1,0]]))) for i in range(99,221)]
    def check(self):
        for n,data in [('matrix',self.doc),('host',self.host)]:
            (self.root/(n+'.json')).write_text(json.dumps(data))
        for n,rows in self.series.items():
            (self.root/(n+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows))
        seal(self.root,self.root/'public',self.identity)
        return json.loads((self.root/'public/summary.json').read_text())['status']
    def rejects(self):
        with self.assertRaises((Stop,KeyError,ValueError)):self.check()
        self.assertFalse((self.root/'public').exists())
    def test_complete_synthetic_seal(self):self.assertEqual(self.check(),'PASS')
    def test_missing_system_id(self):del self.host['system_id'];self.rejects()
    def test_different_system_ids(self):self.doc['system_id']='321';self.rejects()
    def test_missing_preflight(self):del self.doc['preflight'];self.rejects()
    def test_short_preflight(self):self.doc.update(preflight=[102,121],preflight_span=19);self.rejects()
    def test_duplicate_sample(self):self.series['postgres'][3]=self.series['postgres'][2];self.rejects()
    def test_reverse_sample(self):self.series['host'][3],self.series['host'][4]=self.series['host'][4],self.series['host'][3];self.rejects()
    def test_missing_sample(self):del self.series['postgres'][3];self.rejects()
    def test_wrong_workflow(self):self.identity['workflow_sha']='c'*40;self.rejects()
    def test_wrong_harness(self):self.identity['harness_tree']='c'*40;self.rejects()
    def test_wrong_run(self):self.identity['run_id']='111';self.rejects()
    def test_wrong_topology(self):self.doc['batches'][12]['requests'][1]['board_id']='0'*64;self.rejects()
    def test_duplicate_probe(self):self.doc['batches'][16]['probe_scopes'][1]=self.doc['batches'][16]['probe_scopes'][0];self.rejects()
    def test_wrong_probe_tenant(self):self.doc['batches'][0]['baseline'][0][1]['tenant']='0'*64;self.rejects()
    def test_swapped_board_pin(self):self.doc['fixture_catalog']['18'].reverse();self.rejects()
    def test_missing_role(self):del self.doc['roles']['amc_dispatch'];self.rejects()
    def test_duration_units(self):self.doc['batches'][0]['requests'][0]['latency_ms']=1;self.rejects()
    def test_cleanup_unverified(self):self.host['postcheck']['containers']=False;self.rejects()
    def test_budget_exceeded(self):self.host.update(finished=3400,wall_seconds=3305);self.rejects()
    def test_every_mandatory_host_field(self):
        self.check()
        import shutil
        for key in list(self.host):
            with self.subTest(key=key):
                shutil.rmtree(self.root/'public',ignore_errors=True)
                shutil.rmtree(self.root/'public.pending',ignore_errors=True)
                value=self.host.pop(key)
                self.rejects()
                self.host[key]=value
    def test_missing_environment(self):del self.doc['environment'];self.rejects()
    def test_empty_scope(self):self.doc['batches'][0]['requests'][0]['scope']={};self.rejects()
    def test_empty_media(self):self.doc['batches'][0]['requests'][0]['files']['poster.png']['size']=0;self.rejects()
    def test_generation_reused(self):
        for b in self.doc['batches'][2:4]:b['generation']=self.doc['batches'][0]['generation']
        self.rejects()
    def test_unverified_commit_count(self):self.host['counts']['committed']=35;self.rejects()
    def test_wrong_postgres(self):self.doc['pg_version_num']=160015;self.rejects()
    def test_wrong_schema(self):self.doc['schema']=25;self.rejects()

class RecoveryTests(unittest.TestCase):
    def test_child_failure_still_collects_labelled_resources(self):
        import subprocess
        from launch import recover
        from unittest.mock import Mock
        child=Mock()
        child.poll.return_value=None
        child.terminate.side_effect=OSError()
        calls=[]
        remaining={'volume1'}
        def query(*args,**kw):
            calls.append(args)
            if args[1:3]==('volume','ls'):return ' '.join(remaining)
            if args[1:3]==('volume','inspect'):return json.dumps([dict(Name='volume1',Labels={'amc.lab':'mine'})])
            if args[1:3]==('volume','rm'):remaining.remove(args[3])
            return ''
        with tempfile.TemporaryDirectory() as d:
            private=Path(d)/'private';private.mkdir()
            checks=recover(child,'mine',[('volume','volume','volume1')],private,query)
            self.assertFalse(checks['child'])
            self.assertTrue(checks['volume'] and checks['volumes'] and checks['private'])
            self.assertFalse(remaining)
    def test_cleanup_refuses_foreign_identity(self):
        from launch import recover
        def query(*args,**kw):
            if args[1:3]==('volume','ls'):return 'volume1'
            if args[1:3]==('volume','inspect'):return json.dumps([dict(Name='volume1',Labels={'amc.lab':'another'})])
            self.assertNotIn('rm',args)
            return ''
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'private';p.mkdir()
            checks=recover(None,'mine',[('volume','volume','volume1')],p,query)
            self.assertFalse(checks['volume'] or checks['volumes'])
    def test_rpc_and_request_timeouts_distinct(self):
        from diagnostics import failure,StageStop
        for code in ('rpc_timeout','request_timeout'):
            d=failure('renderer_request',Stop(code))
            self.assertTrue(d['timeout'])
            self.assertEqual(failure('docker',StageStop(d)),d)
            self.assertEqual(d['code'],code)
    def test_container_readback_rejects_privileged_socket_and_extra_env(self):
        from launch import isolation_checks
        cfg=dict(HostConfig=dict(NetworkMode='container:pg',PidMode='container:pg',PortBindings={},PublishAllPorts=False,ReadonlyRootfs=True,CapDrop=['ALL'],CapAdd=[],Privileged=False,SecurityOpt=['no-new-privileges']),Config=dict(User='1000:1000',Env=['PATH=/bin']),Mounts=[])
        self.assertTrue(all(isolation_checks(cfg,'123','pg',1000,{}).values()))
        cfg['HostConfig']['Privileged']=True
        cfg['Config']['Env'].append('EXTRA=synth')
        cfg['Mounts'].append(dict(Source='/var/run/docker.sock',Destination='/socket',RW=True))
        checks=isolation_checks(cfg,'123','pg',1000,{})
        self.assertFalse(checks['capabilities'] or checks['mounts'] or checks['environment'])
    def test_exception_never_serializes_private_message(self):
        from diagnostics import failure
        d=failure('authentication',RuntimeError('SYNTHETIC-SENTINEL'))
        self.assertNotIn('SYNTHETIC-SENTINEL',json.dumps(d))
        self.assertEqual(d['stage'],'authentication')
    def test_media_reason_survives_both_boundaries(self):
        from diagnostics import failure,StageStop
        d=failure('media_verification',Stop('media'))
        self.assertEqual(failure('docker',StageStop(failure('renderer_request',StageStop(d)))),d)

if __name__=='__main__':unittest.main(verbosity=2)
