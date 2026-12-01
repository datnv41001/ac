import itertools, json, math, os, re, shutil, time
from pathlib import Path

GIB=1024**3
SHA='7695565d16591dd367d392e8fa1c34655aaefcd7'
TREE='96857a2e908bf8daaaf1db6f12b04edaf551c25a'
def matrix():
    return [dict(clip=d,topology=t,n=n,temperature=s,status='NOT RUN',issued=0)
            for n,d,t,s in itertools.product((1,2),(18,32),('same-board','same-brand','two-tenants'),('cold','warm'))]

class Stop(Exception):pass
def require(ok,reason):
    if not ok:raise Stop(reason)

def atomic(path,data):
    pending=path.with_suffix('.pending')
    with pending.open('w',encoding='utf8') as f:
        json.dump(data,f,allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    pending.replace(path)

def admission(ram,disk,growth,high_seconds,render=False):
    require(ram >= (4 if render else 2)*GIB,'ram')
    require(disk >=20*GIB,'disk')
    require(growth<=2*GIB,'growth')
    require(high_seconds<15,'cpu')

def choose(a,z,b):
    require(a['tenant']!=z['tenant'],'fixture_tenant')
    require(a['boards'][0]['storyboard_document_id']!=a['boards'][1]['storyboard_document_id'],'fixture_board')
    pairs=[(a,a['boards'][0])]
    if b['n']==2:
        actor=z if b['topology']=='two-tenants' else a
        pairs.append((actor,actor['boards'][int(b['topology']=='same-brand')]))
    return pairs

def number(x):
    require(type(x) in (int,float) and math.isfinite(x),'metric')
    return x
def times(obj):
    return {k:number(obj[k]) for k in ('start','end','ms')} | {'op':obj['op'],'tenant':obj['tenant']}
def digest(x):
    require(isinstance(x,str) and re.fullmatch('[a-fA-F0-9]{64}',x),'digest')
    return x
def alias(x):
    import hashlib
    return hashlib.sha256(str(x).encode()).hexdigest()

def fixture_digest(scope,board_id,run,revision,pin,landing):
    import hashlib
    fields=[scope,board_id,run,revision,pin,landing]
    return hashlib.sha256(json.dumps(fields,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def fixture_catalog(fixtures):
    catalog={}
    for clip,(primary,other) in fixtures.items():
        slots=[(primary,primary['boards'][0]),(primary,primary['boards'][1]),(other,other['boards'][0])]
        catalog[str(clip)]=[fixture_digest({k:alias(v) for k,v in actor['scope'].items()},
                            alias(board['storyboard_document_id']),alias(board['expected_run_id']),
                            board['expected_revision'],board['expected_content_digest'],board['expected_landing_digest']) for actor,board in slots]
    return catalog

def probe_overlap(rows, scopes, probes):
    for tenant,pair in zip(scopes,probes,strict=True):
        foreign=[r for r in rows if r['scope']['tenant_id']!=tenant]
        require(foreign and len(pair)==2, 'probe_overlap')
        for op,sample in zip(('edit','qa'),pair,strict=True):
            require(sample['tenant']==tenant and sample['op']==op, 'scope_or_pin')
            require(any(max(sample['start'],r['render_start']) < min(sample['end'],r['render_end'])
                        for r in foreign),'probe_overlap')

def project(raw,pairs,clip):
    require(len(raw['requests'])==len(pairs),'partial_receipt')
    out=[]
    for item,(actor,board) in zip(raw['requests'],pairs,strict=True):
        require(item['scope']==actor['scope'] and item['board_id']==board['storyboard_document_id']
                and item['revision']==board['expected_revision'] and item['pin']==board['expected_content_digest'],'scope_or_pin')
        require(0<item['latency_ms']<=30000,'latency')
        row={k:number(item[k]) for k in ('start','end','utc_start','utc_end','backend','http','latency_ms','commit_ms','render_ms','render_start','render_end','foreign_read_http')}
        require(row['foreign_read_http'] in (403,404),'scope_or_pin')
        require(all(isinstance(item[k],str) and item[k] for k in ('id','receipt','board_id','qa_receipt')) and board['expected_run_id'],'scope_or_pin')
        row.update({k:alias(item[k]) for k in ('id','receipt','board_id')})
        row.update(scope={k:alias(actor['scope'][k]) for k in ('tenant_id','client_id','brand_id','campaign_id')},
                   run=alias(board['expected_run_id']),revision=number(item['revision']),pin=digest(item['pin']),
                   landing=digest(board['expected_landing_digest']),distribution=digest(item['distribution_digest']),
                   sources=digest(item['source_revisions']),board_digest=digest(item['board_digest']),qa=alias(item['qa_receipt']),
                   files={k:dict(size=number(item['media_bytes'][k]),digest=digest(item['media_hashes'][k])) for k in ('poster.png','preview.webm','captions.vtt')})
        for k in ('locks','do_commit','do_rollback'):
            row[k]=[[number(a),number(b)] for a,b in item[k]]
        row['lock_hold_bounds_ms']=[number(a) for a in item['first_lock_hold_bounds_ms']]
        out.append(row)
    require(all(len({row[k] for row in out})==len(out) for k in ('id','receipt')),'duplicate')
    return out

def cgroup_chain(mount, relative):
    root=mount.resolve(strict=True)
    leaf=(root/relative.lstrip('/')).resolve()
    require(leaf.is_relative_to(root) and (leaf/'cgroup.controllers').is_file(),'cgroup')
    return [leaf,*[p for p in leaf.parents if p.is_relative_to(root)]]

def cgsetting(name,default):
    relative=next(s[3:] for s in Path('/proc/self/cgroup').read_text().splitlines() if s.startswith('0::'))
    group=cgroup_chain(Path('/sys/fs/cgroup'),relative)[0]
    field=group/name
    if group==Path('/sys/fs/cgroup') and not field.exists():return default
    return field.read_text().strip()

def host(dirs, cg=Path('/sys/fs/cgroup')):
    mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024
    relative=next(s[3:] for s in Path('/proc/self/cgroup').read_text().splitlines() if s.startswith('0::'))
    chain=cgroup_chain(cg,relative)
    quotas=[]
    for group in chain:
        if (group/'memory.max').exists():
            limit=(group/'memory.max').read_text().strip()
            if limit!='max':mem=min(mem,int(limit)-int((group/'memory.current').read_text()))
        if (group/'cpu.max').exists():
            quota,period=(group/'cpu.max').read_text().split()
            if quota!='max':
                usage=int(dict(x.split() for x in (group/'cpu.stat').read_text().splitlines())['usage_usec'])
                quotas.append([usage,int(quota)/int(period)])
    counters=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
    events=chain[0]/'memory.events'
    if not events.exists() and chain[0]==cg:events=Path('/proc/vmstat')
    return dict(ram=mem,free={str(p):shutil.disk_usage(p).free for p in dirs},total=sum(counters),idle=sum(counters[3:5]),
                quotas=quotas,oom=int(dict(x.split() for x in events.read_text().splitlines())['oom_kill']))
