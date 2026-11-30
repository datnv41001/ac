"""Single synthetic API process for one cold/warm pair. Commands arrive only through stdin."""
import base64,hashlib,json,os,sys,time,threading,contextvars
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/'tests')]

from app.main import app
from app.database import engine
from app import storyboard_distribution as dist
from pool_lab import lab_client
from sqlalchemy import event
from starlette.requests import Request
from contract import Stop,alias
from diagnostics import StageStop,failure,progress
from isolation import deny_model
deny_model()
clock=time.perf_counter
request_ctx=contextvars.ContextVar('request_id',default=None)
traces={}
render_started=threading.Event()
@app.middleware('http')
async def trace_scope(request:Request,call_next):
    token=request_ctx.set(request.headers.get('x-lab-request'))
    try:return await call_next(request)
    finally:request_ctx.reset(token)
def trace():
    return traces.get(request_ctx.get())
@event.listens_for(engine,'before_cursor_execute')
def before(conn,cursor,statement,params,context,many):
    t=trace()
    if t is None:return
    st=statement.lower()
    if any(s in st for s in ('for update','for share','pg_advisory','lock_scope','amc_knowledge.lock')):
        context.lab_lock=clock()
        t['backend']=conn.connection.driver_connection.info.backend_pid
@event.listens_for(engine,'after_cursor_execute')
def after(conn,cursor,statement,params,context,many):
    if hasattr(context,'lab_lock'):trace()['locks'].append([context.lab_lock,clock()])
for op in ('do_commit','do_rollback'):
    def wrap(original,kind):
        def measured(connection):
            start=clock()
            result=original(connection)
            t=trace()
            if t is not None:t[kind].append([start,clock()])
            return result
        return measured
    setattr(engine.dialect,op,wrap(getattr(engine.dialect,op),op))
renderer=dist.render_bytes
def timed_render(*args,**kw):
    t=trace();assert t is not None
    t['render_start']=clock();render_started.set()
    try:return renderer(*args,**kw)
    finally:t['render_end']=clock()
dist.render_bytes=timed_render
def receive(res):
    if res.status_code//100!=2:raise Stop('http_status')
    return res.json()
def prep_probe(api,actor):
    base=actor['base']+'/deliverables'
    def make():
        return receive(api.post(base,headers=actor['headers'],json={'campaign_id':actor['scope']['campaign_id'],'title':'Qualification probe','content':{'client_preview':'Synthetic editorial copy.'}}))
    edit,qa=make(),make()
    pending=receive(api.post(base+'/'+qa['id']+'/submit',headers=actor['headers']))
    evidence=pending['qa_evidence']
    return [(api.patch,base+'/'+edit['id']+'/draft',actor['headers'],{'title':'Qualification probe edit','client_preview':'Revised synthetic editorial copy.'}),
            (api.post,base+'/'+qa['id']+'/review',actor['qa'],{'decision':'approved','expected_qa_revision':evidence['qa_revision'],'expected_content_digest':evidence['content_digest'],'note':'Synthetic editorial QA'})]
def probe(q,actor,op):
    fn,url,h,body=q
    begin=clock();resp=fn(url,headers=h,json=body);end=clock()
    receive(resp)
    return {'start':begin,'end':end,'ms':(end-begin)*1000,'op':op,'tenant':alias(actor['tenant'])}
def tell(v):
    print(json.dumps(v,separators=(',',':')),flush=True)
def target(api,actor,body,clip,barrier,other):
    rid=uuid4().hex;body=body|{'request_id':rid}
    t=traces[rid]={'locks':[],'do_commit':[],'do_rollback':[],'id':rid}
    barrier.wait(timeout=5);t['utc_start']=time.time();start=t['start']=clock()
    progress(Path('/out'),'started',rid)
    response=api.post(actor['url'],headers=actor['headers']|{'x-lab-request':rid},json=body)
    end=t['end']=clock();t['utc_end']=time.time();t['latency_ms']=(end-start)*1000;t['http']=response.status_code
    progress(Path('/out'),'returned',rid)
    if t['do_commit'] and response.is_success:progress(Path('/out'),'committed',rid)
    if end-start>30:raise Stop('request_timeout')
    b=receive(response)
    assert all(b['scope'][k]==v for k,v in actor['scope'].items()),'scope'
    s=b['storyboard'];assert (s['run_id'],s['document_id'],s['revision'],s['content_digest'])==(body['expected_run_id'],body['storyboard_document_id'],body['expected_revision'],body['expected_content_digest']),'revision'
    assert b['landing']['package_digest']==body['expected_landing_digest'],'landing digest'
    try:
        return media_receipt(api,actor,other,clip,b,s,t)
    except Exception as exc:
        raise StageStop(failure('media_verification',exc)) from None

def media_receipt(api,actor,other,clip,b,s,t):
    media=b['preview']['renderer'];assert media['duration_seconds']==clip and set(media['files'])=={'preview.webm','captions.vtt','poster.png'}
    sizes={}
    for name,digest in media['files'].items():
        file=receive(api.get(actor['url']+'/'+b['id']+'/files/'+name,headers=actor['qa']))
        raw=base64.b64decode(file['base64'],validate=True)
        assert raw and hashlib.sha256(raw).hexdigest()==digest
        magic={'captions.vtt':b'WEBVTT','preview.webm':bytes.fromhex('1a45dfa3'),'poster.png':bytes.fromhex('89504e47')}
        assert raw.startswith(magic[name])
        sizes[name]=len(raw)
    assert actor['tenant']!=other['tenant']
    foreign=api.get(actor['url']+'/'+b['id']+'/files/captions.vtt',headers=other['qa'])
    assert foreign.status_code in (403,404),'foreign media reader'
    assert t['locks'] and t['do_commit'] and 'render_end' in t and 'backend' in t
    lock=t['locks'][0];commit=t['do_commit'][-1]
    t.update(receipt=b['id'],scope=b['scope'],board_id=s['document_id'],revision=s['revision'],pin=s['content_digest'],distribution_digest=b['distribution_digest'],media_bytes=sizes,render_ms=1000*(t['render_end']-t['render_start']),commit_ms=1000*(commit[1]-commit[0]),first_lock_hold_bounds_ms=[1000*(commit[0]-lock[1]),1000*(commit[1]-lock[0])],lock_statement_ms=[1000*(y-x) for x,y in t['locks']])
    t['media_hashes']=media['files']
    t['source_revisions']=b['source_revisions_digest']
    t['board_digest']=s['board_digest']
    t['qa_receipt']=s['qa_receipt']
    t['foreign_read_http']=foreign.status_code
    return t
def serve():
    with lab_client(app) as api:
        tell({'ready':receive(api.get('/api/health')).get('status'),'pid':os.getpid(),'generation':uuid4().hex})
        for line in sys.stdin:
            cmd=json.loads(line)
            if cmd=='finish':break
            try:
                if cmd['op']=='baseline':
                    assets=cmd['assets'];clip=cmd['clip'];probers=cmd['probers']
                    baseline=[[probe(q,a,op) for q,op in zip(prep_probe(api,a),('edit','qa'),strict=True)] for a in probers]
                    qs=[prep_probe(api,a) for a in probers]
                    tell({'baseline':baseline})
                else:
                    render_started.clear();barrier=threading.Barrier(len(assets)+1)
                    with ThreadPoolExecutor(max_workers=len(assets)+2*len(qs)) as pool:
                        targets=[pool.submit(target,api,a,b,clip,barrier,next(p for p in probers if p['tenant']!=a['tenant'])) for a,b in assets]
                        barrier.wait(timeout=5)
                        if not render_started.wait(10):
                            if any(f.done() for f in targets):next(f for f in targets if f.done()).result()
                            raise RuntimeError('No render start telemetry')
                        probes=[[pool.submit(probe,q,a,op) for q,op in zip(pair,('edit','qa'),strict=True)] for pair,a in zip(qs,probers,strict=True)]
                        observed=[[f.result() for f in pair] for pair in probes]
                        delta=[[v['ms']-base['ms'] for v,base in zip(pair,bs)] for pair,bs in zip(observed,baseline)]
                        rows=[f.result() for f in targets]
                    tell({'requests':rows,'probes':observed,'delta_ms':delta,'throughput':len(rows)/(max(t['end'] for t in rows)-min(t['start'] for t in rows))})
            except BaseException as ex:
                tell({'stop':failure('renderer_request' if cmd['op']=='execute' else 'fixture',ex),'partial':list(traces.values())})
                break

if __name__=='__main__':
    serve()
