"""Semantic checks shared by the offline fixtures and the independent public sealer."""
from contract import GIB, fixture_digest, admission, number, require

ROLES = {'amc_runtime', 'lab_observer', 'amc_dispatch', 'amc_pool_worker'}
SCOPE = {'tenant_id', 'client_id', 'brand_id', 'campaign_id'}

def close(actual, expected, tolerance=.001):
    require(abs(number(actual) - expected) <= tolerance, 'measurement')

def interval(start, end, ms):
    require(end > start, 'measurement')
    close(ms, (end - start) * 1000)

def batch_proof(b):
    rows = b['requests']
    tenants = [r['scope']['tenant_id'] for r in rows]
    peers = b['probe_scopes']
    require(len(peers) == len(set(peers)) and peers[0] != tenants[0], 'probe_scope')
    if b['topology'] == 'two-tenants' and len(rows) == 2:
        require(peers[1] == tenants[0], 'probe_scope')
    if len(rows) == 2:
        x, y = rows
        if b['topology'] == 'two-tenants':
            require(tenants[1] == peers[0] and all(x['scope'][k] != y['scope'][k] for k in SCOPE), 'topology')
        else:
            require(x['scope'] == y['scope'], 'topology')
        require((x['board_id'] == y['board_id']) == (b['topology'] == 'same-board'), 'topology')
        require(max(r['start'] for r in rows) < min(r['end'] for r in rows), 'concurrency')
    for r in rows:
        require(set(r['scope']) == SCOPE and r['backend'] > 0 and type(r['revision']) is int and r['revision'] > 0, 'scope_or_pin')
        require(all(type(v['size']) is int and v['size'] > 0 for v in r['files'].values()), 'media')
        interval(r['start'], r['end'], r['latency_ms'])
        close(r['latency_ms'], (r['utc_end'] - r['utc_start']) * 1000, 10)
        close(r['utc_start'] - b['utc'], r['start'] - b['began'], .01)
        require(b['began'] <= r['start'] <= r['render_start'] < r['render_end'] <= r['end'], 'measurement')
        interval(r['render_start'], r['render_end'], r['render_ms'])
        for a,z in r['locks'] + r['do_commit'] + r['do_rollback']:
            require(r['start'] <= a <= z <= r['end'], 'measurement')
        lock, commit = r['locks'][0], r['do_commit'][-1]
        require(lock[1] <= commit[0] and len(r['lock_hold_bounds_ms']) == 2, 'commit')
        close(r['commit_ms'], (commit[1] - commit[0])*1000)
        for got, seconds in zip(r['lock_hold_bounds_ms'], (commit[0]-lock[1], commit[1]-lock[0]), strict=True):
            close(got, seconds*1000)
    close(b['throughput'], len(rows)/(max(r['end'] for r in rows)-min(r['start'] for r in rows)))
    for scope, baseline, observed in zip(peers,b['baseline'],b['probes'],strict=True):
        for op,a,o in zip(('edit','qa'),baseline,observed,strict=True):
            for p in (a,o):
                require((p['tenant'],p['op']) == (scope,op), 'probe_scope')
                interval(p['start'], p['end'], p['ms'])
            require(a['end'] <= b['began'] <= o['start'], 'probe_scope')

def matrix_proof(doc):
    require(doc['pg_version_num'] == 160016 and int(doc['system_id']) > 0 and doc['schema'] == 26, 'cluster_identity')
    roles = doc['roles']
    require(set(roles)==ROLES and all(v[:2]==[False,False] and v[2] == (k=='amc_dispatch') for k,v in roles.items()), 'role_projection')
    require(set(doc['environment']) == {'python','pillow','webp','affinity','cpu_max','memory_max','loopback_only'} and doc['environment']['affinity'] and doc['environment']['loopback_only'] is True, 'environment')
    first,last=doc['preflight']
    close(doc['preflight_span'],last-first)
    require(last-first >= 20 and last <= doc['batches'][0]['began'], 'preflight_window')
    generations=set()
    fixture={}
    last_end=last
    for cold,warm in zip(doc['batches'][::2],doc['batches'][1::2],strict=True):
        require(cold['generation']==warm['generation'] and cold['generation'] not in generations and cold['pid']>0, 'cold_warm')
        generations.add(cold['generation'])
        for b in (cold,warm):
            batch_proof(b)
            require(last_end <= min(p['start'] for pair in b['baseline'] for p in pair), 'batch_order')
            last_end=max(r['end'] for r in b['requests'])
            for i,r in enumerate(b['requests']):
                slot='primary' if i==0 or b['topology']=='same-board' else b['topology']
                pin=(r['scope'],r['board_id'],r['run'],r['revision'],r['pin'],r['landing'],r['board_digest'],r['qa'])
                index={'primary':0,'same-brand':1,'two-tenants':2}[slot]
                expected=doc['fixture_catalog'][str(b['clip'])][index]
                require(fixture_digest(*pin[:6])==expected,'scope_or_pin')
                key=(b['clip'],slot)
                require(fixture.setdefault(key,pin)==pin,'scope_or_pin')
            key=(b['clip'],'foreign_probe')
            require(fixture.setdefault(key,b['probe_scopes'][0])==b['probe_scopes'][0],'probe_scope')

def series_proof(host,doc,series,identity):
    require(all(host[k]==identity[k] for k in ('workflow_sha','harness_tree','run_id')), 'execution_identity')
    require(host['system_id']==doc['system_id'] and int(host['system_id'])>0,'cluster_identity')
    require(host['cleanup'] and all(host['postcheck'].values()) and host['phase']=='complete','cleanup')
    require(all(host['isolation'].values()), 'isolation')
    require(0 <= host['recovery_seconds'] <= host['wall_seconds'] <= 3240,'machine_budget')
    require('reason' not in doc and 'diagnostic' not in doc and 'reason' not in host and 'diagnostic' not in host,'incomplete_pass')
    admission(host['post_dependency_ram'],min(host['post_dependency_disk'],host['volume_kib']*1024),0,0)
    close(host['finished']-host['started'],host['wall_seconds'])
    first,last=doc['preflight']
    end=max(r['end'] for b in doc['batches'] for r in b['requests'])
    for name,rows in series.items():
        require(len(rows)>=21 and host['started'] <= rows[0]['t'] <= first+.001 and end-2 < rows[-1]['t'] <=host['finished'], 'telemetry')
        for b in doc['batches']:
            anchor=min(rows,key=lambda r:abs(r['t']-b['began']))
            require(abs(anchor['t']-b['began'])<2,'telemetry')
            close(b['utc']-anchor['utc'], b['began']-anchor['t'], .1)
        for a,z in zip(rows,rows[1:]):
            dt=z['t']-a['t']
            require(0 < dt < 2 and z['utc']>a['utc'],'telemetry')
            close(z['utc']-a['utc'],dt,.1)
        if name=='postgres.jsonl':
            window=[r['t'] for r in rows if first<=r['t']<=last]
            require(window and window[0]==first and window[-1]==last and last-first>=20,'preflight_window')
            for r in rows:
                require(len(r.get('required_pids',[])) in (3,4) and 'retired_backends' in r,'postgres_telemetry')
                require(all(len(p)==4 and type(p[0]) is int and p[0]>0 and 0<p[1]<=p[2] and p[3]>=0 for p in r['processes']),'postgres_telemetry')
                require(r['processes'] and r['sessions'] and min(r['db'],r['temp'],r['wal'])>=0 and r['db']+r['temp']+r['wal']<=2*GIB,'postgres_telemetry')
        else:
            require(all(r['free'] and r['pgdata']>=0 and r['cpu']>=0 for r in rows),'telemetry')
            high=0
            for i,r in enumerate(rows):
                high=high+(r['t']-rows[i-1]['t']) if i and r['cpu']>85 else 0
                admission(r['ram'],min(r['free']),r['pgdata'],high)
            for b in doc['batches']:
                recent=[r for r in rows if b['began']-2 < r['t'] <= b['began']]
                require(recent and recent[-1]['ram']>=4*GIB,'ram')
    for b in doc['batches']:
        require(not b.get('partial'),'partial_receipt')
