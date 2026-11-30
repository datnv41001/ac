"""Only enumerated diagnostics cross the process and public artifact boundaries."""
import json
import subprocess
import time
import traceback
from pathlib import Path
from contract import Stop, require

STAGES = set('dependency docker postgres_start authentication migration api_start fixture admission renderer_request media_verification evidence_seal artifact_upload cleanup'.split())
CODES = set('stage_timeout rpc_timeout request_timeout stage_exit api_exit http_status render_invariant media scope_or_pin role_projection migration api_health baseline preflight_window telemetry postgres_telemetry cancelled pg_start pg_disk pg_isolation isolation matrix machine_budget cleanup_identity ram disk growth cpu clock cgroup oom host_telemetry_gap cpu_counter cluster_identity scram edit_qa probe_overlap internal_error'.split())
SITES = {'batch_api.py','execute.py','fixture.py','launch.py','contract.py','seal.py','proof.py','diagnostics.py'}
CLASSES = {'Stop','TimeoutExpired','CalledProcessError','AssertionError','ValueError','RuntimeError','OperationalError','PermissionError','OSError','Unknown','None'}

class StageStop(Stop):
    def __init__(self, receipt):
        self.receipt = check(receipt)
        super().__init__(receipt['code'])

def check(d):
    require(set(d)=={'stage','utc','mono','exit_code','timeout','code','exception','file','line'},'diagnostic')
    require(d['stage'] in STAGES and d['code'] in CODES and d['exception'] in CLASSES and d['file'] in SITES|{None},'diagnostic')
    from contract import number
    require(number(d['mono'])>=0 and number(d['utc'])>0 and type(d['timeout']) is bool and type(d['line']) is int and d['line']>=0,'diagnostic')
    require(d['exit_code'] is None or type(d['exit_code']) is int,'diagnostic')
    return d

def failure(stage, exc):
    if isinstance(exc,StageStop):
        return exc.receipt
    frames=[f for f in traceback.extract_tb(exc.__traceback__) if Path(f.filename).name in SITES]
    where=frames[-1] if frames else None
    code=str(exc) if isinstance(exc,Stop) and str(exc) in CODES else 'internal_error'
    if isinstance(exc,subprocess.TimeoutExpired):code='stage_timeout'
    if isinstance(exc,subprocess.CalledProcessError):code='stage_exit'
    if stage=='migration' and isinstance(exc,subprocess.CalledProcessError):code='migration'
    cls=type(exc).__name__
    return check(dict(stage=stage,utc=time.time(),mono=time.monotonic(),exit_code=getattr(exc,'returncode',None),
                      timeout=code in {'stage_timeout','rpc_timeout','request_timeout','pg_start'},code=code,
                      exception=cls if cls in CLASSES else 'Unknown',file=Path(where.filename).name if where else None,line=where.lineno if where else 0))

def progress(path,event,rid):
    require(event in ('started','returned','committed'),'diagnostic')
    # Separate per-request files retain observations even if the RPC times out.
    with (path/(event+'-'+rid)).open('xb') as f:
        f.write(str(time.monotonic()).encode('ascii'))
