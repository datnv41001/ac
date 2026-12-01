"""Independent, fail-closed allowlist between private work and the artifact upload directory."""
import hashlib,json,math,os,re,statistics,sys,time
from diagnostics import CODES,check,failure
from proof import matrix_proof,series_proof
from pathlib import Path
from contract import SHA,TREE,Stop,matrix,number,probe_overlap,require

def match(value,rx):
    require(isinstance(value,str) and re.fullmatch(rx,value),'unsafe_text')
def numeric(value):
    if isinstance(value,list):
        for v in value:numeric(v)
    else:number(value)
def keys(obj,allowed,needed=()):
    require(type(obj)==dict and set(obj)<=set(allowed.split()) and set(needed)<=set(obj),'unexpected_field')
HEX=r'[0-9a-f]{64}'
IDENT=r'(?:[0-9]{1,24})'
VER=r'[0-9]+(?:\.[0-9]+){1,4}'
LABEL=r'(?:PASS|BLOCKED|FAIL|NOT RUN|IN PROGRESS)'
REASONS=set('runner paths checkout clock machine_budget host_telemetry_gap cpu_counter oom stage_timeout stage_exit pg_disk pg_start pg_isolation api_exit matrix cleanup_identity ram disk growth cpu admission cluster_identity scram migration role_projection api_health postgres_telemetry telemetry phase_timeout preflight_window baseline request_timeout render_invariant scope_or_pin latency duplicate partial_receipt metric digest edit_qa cancelled fixture_tenant fixture_board unexpected_network'.split())
def clean_reason(obj):
    if 'reason' in obj and obj['reason'] not in REASONS|CODES|{'probe_overlap','cgroup'}:obj['reason']='internal_error'

def validate_diagnostics(doc):
    if 'diagnostic' in doc:
        check(doc['diagnostic'])
    if 'secondary_diagnostics' in doc:
        others=doc['secondary_diagnostics']
        require('diagnostic' in doc and doc['status']!='PASS' and isinstance(others,list) and len(others)<=16,'diagnostic')
        for item in others:check(item)

def validate_matrix(doc):
    keys(doc,'status sha tree batches admitted preflight_span environment system_id roles schema reason pg_version_num preflight diagnostic secondary_diagnostics fixture_catalog',('batches','status','sha','tree'))
    require(doc['sha']==SHA and doc['tree']==TREE,'wrong_runtime')
    match(doc['status'],LABEL)
    clean_reason(doc)
    if 'fixture_catalog' in doc:
        catalog=doc['fixture_catalog'];keys(catalog,'18 32',('18','32'))
        for slots in catalog.values():
            require(isinstance(slots,list) and len(slots)==len(set(slots))==3,'topology')
            for item in slots:match(item,HEX)
    validate_diagnostics(doc)
    if 'preflight' in doc:numeric(doc['preflight'])
    if 'system_id' in doc:match(doc['system_id'],IDENT)
    if 'environment' in doc:
        env=doc['environment'];keys(env,'python pillow webp affinity cpu_max memory_max loopback_only')
        for k in ('python','pillow','webp'):match(env[k],VER)
        numeric(env['affinity']);match(env['cpu_max'],r'(?:max|\d+) \d+');match(env['memory_max'],r'max|\d+')
        require(env.get('loopback_only') is True,'isolation')
    for k in ('schema','preflight_span','pg_version_num'):
        if k in doc:numeric(doc[k])
    if 'admitted' in doc:require(type(doc['admitted'])==bool,'admitted')
    for role,v in doc.get('roles',{}).items():
        require(role in ('lab_observer','amc_runtime','amc_dispatch','amc_pool_worker') and len(v)==3 and all(type(x)==bool for x in v),'role')
    for expected,b in zip(matrix(),doc['batches'],strict=True):
        keys(b,'clip topology n temperature status issued utc began pid probe_scopes baseline requests probes delta_ms throughput partial generation',expected)
        require(all(b[k]==expected[k] for k in ('clip','topology','temperature','n')) and type(b['issued'])==int and b['issued'] in (0,b['n']),'matrix')
        match(b['status'],LABEL)
        for k in ('utc','began','pid','delta_ms','throughput'):
            if k in b:numeric(b[k])
        if 'generation' in b:match(b['generation'],r'[a-f0-9]{32}')
        for v in b.get('probe_scopes',[]):match(v,HEX)
        for k in ('baseline','probes'):
            for pair in b.get(k,[]):
                for probe in pair:
                    keys(probe,'ms start end tenant op',('start','end','ms','tenant','op'))
                    match(probe['tenant'],HEX);match(probe['op'],r'edit|qa')
                    numeric([probe[v] for v in ('ms','start','end')])
        for part in b.get('partial',[]):
            keys(part,'http start end backend latency_ms render_start render_end')
            for v in part.values():numeric(v)
        for row in b.get('requests',[]):
            nums='start end utc_start utc_end backend http latency_ms commit_ms render_ms render_start render_end revision locks do_commit do_rollback lock_hold_bounds_ms foreign_read_http'
            ids='id receipt board_id run pin landing distribution sources board_digest qa'
            keys(row,nums+' '+ids+' scope files',(nums+' '+ids+' scope files').split())
            for k in nums.split():numeric(row[k])
            for k in ids.split():match(row[k],HEX)
            keys(row['scope'],'tenant_id client_id brand_id campaign_id')
            for v in row['scope'].values():match(v,HEX)
            keys(row['files'],'preview.webm poster.png captions.vtt',('preview.webm','poster.png','captions.vtt'))
            for f in row['files'].values():
                keys(f,'size digest',('size','digest'));numeric(f['size']);match(f['digest'],HEX)
        if b['status']=='IN PROGRESS':b['status']='FAIL'
        if b['status']=='PASS':
            require(len(b['requests'])==b['n']==b['issued'],'partial_receipt')
            probe_overlap(b['requests'],b['probe_scopes'],b['probes'])
            for row in b['requests']:
                require(row['http']//100==2 and row['foreign_read_http'] in (403,404) and
                        0<row['latency_ms']<=30000 and row['locks'] and row['do_commit'],'render_invariant')
            require(len(b['delta_ms'])==len(b['probes'])==len(b['baseline'])==len(b['probe_scopes'])==
                    (2 if b['topology']=='two-tenants' and b['n']==2 else 1),'edit_qa')
            for base,observed,deltas in zip(b['baseline'],b['probes'],b['delta_ms'],strict=True):
                require(len(base)==len(deltas)==len(observed)==2 and all(
                    abs((o['ms']-a['ms'])-v)<.001 and v<=500 for a,o,v in zip(base,observed,deltas,strict=True)),'edit_qa')
    if doc['status']=='PASS':
        require(doc.get('schema')==26 and doc.get('admitted') is True and all(b['status']=='PASS' for b in doc['batches']),'incomplete_pass')
        rows=[r for b in doc['batches'] for r in b['requests']]
        require(len({r['id'] for r in rows})==len({r['receipt'] for r in rows})==36,'duplicate')
        for cold,warm in zip(doc['batches'][::2],doc['batches'][1::2],strict=True):
            require(cold['pid']==warm['pid'],'cold_warm')
        matrix_proof(doc)
    return doc

def validate_host(d):
    keys(d,'status phase cleanup runtime tree workflow_sha harness_tree run_id image_version runner_image cpu affinity cgroup quota memory_max post_dependency_ram post_dependency_disk volume_kib system_id reason wall_seconds recovery_seconds started finished isolation counts postcheck diagnostic secondary_diagnostics observed_ids',('status','runtime','tree'))
    require(d['runtime']==SHA and d['tree']==TREE,'runtime')
    match(d['status'],LABEL);clean_reason(d)
    validate_diagnostics(d)
    for key,names in [('postcheck','api postgres volume image containers volumes images child private'),('isolation','namespace private_ports nonroot readonly capabilities privileges mounts environment')]:
        if key in d:
            keys(d[key],names,names.split())
            require(all(type(v) is bool for v in d[key].values()),'readback')
    if 'observed_ids' in d:
        keys(d['observed_ids'],'started committed',('started','committed'))
        for ids in d['observed_ids'].values():
            require(type(ids) is list and len(ids)<=36,'counts')
            for item in ids:match(item,HEX)
    if 'counts' in d:
        keys(d['counts'],'started committed',('started','committed'))
        require(all(type(v) is int and 0<=v<=36 for v in d['counts'].values()),'counts')
    for k in ('started','finished'):
        if k in d:numeric(d[k])
    if 'phase' in d:match(d['phase'],r'dependencies|startup|renderer|complete')
    if 'system_id' in d:match(d['system_id'],IDENT)
    if 'workflow_sha' in d:match(d['workflow_sha'],r'[0-9a-f]{40}')
    if 'cleanup' in d:require(type(d['cleanup'])==bool,'cleanup')
    if 'harness_tree' in d:match(d['harness_tree'],r'[0-9a-f]{40}')
    if 'run_id' in d:match(d['run_id'],IDENT)
    for k in ('post_dependency_ram','post_dependency_disk','volume_kib','wall_seconds','recovery_seconds','affinity'):
        if k in d:numeric(d[k])
    if 'quota' in d:match(d['quota'],r'(?:max|\d+) \d+')
    if 'memory_max' in d:match(d['memory_max'],r'max|\d+')
    for k in ('image_version','runner_image','cpu'):
        if k in d:match(d[k],r'[a-zA-Z0-9_.,@() +/:-]{1,150}')
    if 'cgroup' in d:d['cgroup']=hashlib.sha256(d['cgroup'].encode()).hexdigest()
    return d
def safe_series(src,name):
    with src.open(encoding='utf8') as f:
        for line in f:
            row=json.loads(line)
            if name=='host.jsonl':
                keys(row,'t utc ram free cpu pgdata',('t','utc','ram','free','cpu','pgdata'))
                for v in row.values():numeric(v)
            else:
                keys(row,'t utc wal db temp sessions processes retired_backends required_pids',('t','utc','wal','db','temp','sessions','processes'))
                for k in ('t','utc','wal','db','temp','processes'):numeric(row[k])
                if 'required_pids' in row:
                    required=row['required_pids']
                    require(isinstance(required,list) and all(type(pid) is int and pid>0 for pid in required)
                            and len(set(required))==len(required) and 1 in required
                            and set(required)<={p[0] for p in row['processes']}, 'postgres_telemetry')
                if 'retired_backends' in row:
                    retired=row['retired_backends']
                    require(isinstance(retired,list) and all(type(pid) is int and pid>0 for pid in retired),'postgres_telemetry')
                    sampled={p[0] for p in row['processes']}
                    require(len(retired)==len(set(retired)) and set(retired)=={s[0] for s in row['sessions']}-sampled,
                            'postgres_telemetry')
                for pid,wait,state,block,granted,waiting in row['sessions']:
                    numeric([pid,block,granted,waiting])
                    if wait is not None:match(wait,r'[A-Za-z0-9_]{1,64}')
                    if state is not None:match(state,r'active|idle|idle in transaction(?: \(aborted\))?|fastpath function call|disabled|starting')
            yield row
def seal(src,dst,identity=None):
    require(not dst.exists(),'existing_export')
    tmp=dst.with_name(dst.name+'.pending');tmp.mkdir()
    def source(name):
        p=src/name
        require(not p.is_symlink() and p.resolve()==src.resolve()/name,'unsafe_path')
        return p
    def write(name,data):
        (tmp/name).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
    matrixpath=source('matrix.json');hostpath=source('host.json')
    m=validate_matrix(json.loads(matrixpath.read_bytes()) if matrixpath.exists() else dict(status='BLOCKED',sha=SHA,tree=TREE,batches=matrix()))
    h=validate_host(json.loads(hostpath.read_bytes()) if hostpath.exists() else dict(status='BLOCKED',runtime=SHA,tree=TREE))
    counts={};series={}
    for name in ('host.jsonl','postgres.jsonl'):
        p=source(name);counts[name]=0;series[name]=[]
        if p.exists():
            require(p.stat().st_size<=24*1024**2,'artifact_size')
            with (tmp/name).open('x',encoding='utf8') as f:
                for row in safe_series(p,name):
                    series[name].append(row)
                    f.write(json.dumps(row,allow_nan=False)+'\n');counts[name]+=1
    passed=h['status']==m['status']=='PASS'
    if passed:
        required='phase cleanup workflow_sha harness_tree run_id system_id image_version runner_image cpu affinity cgroup quota memory_max post_dependency_ram post_dependency_disk volume_kib wall_seconds recovery_seconds started finished isolation postcheck counts'.split()
        require(all(k in h for k in required) and h['affinity'] and h['counts']=={'started':36,'committed':36},'incomplete_pass')
        identity=identity or dict(workflow_sha=os.environ.get('GITHUB_WORKFLOW_SHA'),harness_tree=os.environ.get('LAB_HARNESS_TREE'),run_id=os.environ.get('GITHUB_RUN_ID'))
        ids=sorted(row['id'] for b in m['batches'] for row in b['requests'])
        require(h.get('observed_ids')==dict(started=ids,committed=ids),'counts')
        series_proof(h,m,series,identity)
    status='PASS' if passed else ('FAIL' if 'FAIL' in (h['status'],m['status']) or any(b['issued'] for b in m['batches']) else 'BLOCKED')
    summary=dict(status=status,issued=sum(b['issued'] for b in m['batches']),samples=counts,observed=h.get('counts'),cleanup_verified=h.get('cleanup',False),by_batch=[])
    for b in m['batches']:
        data=[r['latency_ms'] for r in b.get('requests',[])]
        summary['by_batch'].append(dict(n=len(data),median_ms=statistics.median(data) if data else None,max_ms=max(data,default=None)))
    write('matrix.json',m);write('host.json',h);write('summary.json',summary)
    files=sorted(tmp.iterdir())
    (tmp/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in files),encoding='ascii')
    tmp.rename(dst)
if __name__=='__main__':
    try:
        start=time.monotonic()
        require(start-float(os.environ['LAB_MONO'])<3300,'machine_budget')
        seal(*map(Path,sys.argv[1:]))
        finish=time.monotonic()
        require(finish-float(os.environ['LAB_MONO'])<3420,'machine_budget')
        print(json.dumps(dict(stage='evidence_seal',start=start,end=finish,seconds=finish-start,exit_code=0)))
    except Exception as exc:
        print(json.dumps(failure('evidence_seal',exc)))
        sys.exit(1)
