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
        batches=matrix()
        a,z=actor('A'),actor('B')
        for index,b in enumerate(batches):
            pairs=choose(a,z,b)
            items=[]
            for j,(account,board) in enumerate(pairs):
                row=raw(account,board)
                row.update(id=f'{index}-{j}',receipt=f'rc-{index}-{j}')
                items.append(row)
            probes=[[{'start':1,'end':2,'ms':1}]*2 for _ in range(2 if b['topology']=='two-tenants' else 1)]
            b.update(issued=b['n'],status='PASS',pid=100+index//2,requests=project({'requests':items},pairs,b['clip']),
                     baseline=probes,probes=probes,delta_ms=[[0,0] for _ in probes],probe_scopes=['e'*64 for _ in probes])
        return dict(batches=batches,sha=SHA,tree=TREE,admitted=True,schema=26,status='PASS')
    def test_mock_complete_matrix(self):
        self.assertEqual(validate_matrix(self.completed_fixture())['status'],'PASS')
    def test_changed_warm_process(self):
        v=self.completed_fixture();v['batches'][1]['pid']+=1
        with self.assertRaisesRegex(Stop,'cold_warm'):validate_matrix(v)
    def test_probe_after_render_is_not_contention(self):
        v=self.completed_fixture()
        v['batches'][0]['probes'][0][0]['start']=2.1
        with self.assertRaisesRegex(Stop,'probe_overlap'):validate_matrix(v)
    def test_edit_qa_501ms(self):
        v=self.completed_fixture();v['batches'][0]['delta_ms'][0][1]=501
        with self.assertRaisesRegex(Stop,'edit_qa'):validate_matrix(v)
    def test_provider_fence(self):
        from isolation import deny_model
        worker=SimpleNamespace(bounded_call=lambda:1)
        with patch.dict(sys.modules,{'app':SimpleNamespace(pool_worker=worker)}),patch('isolation.Path.iterdir',return_value=[Path('lo')]),patch('sys.addaudithook') as hook:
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

if __name__=='__main__':unittest.main(verbosity=2)
