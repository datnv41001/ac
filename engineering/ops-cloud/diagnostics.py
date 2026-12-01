"""Only enumerated diagnostics cross the process and public artifact boundaries."""
import json
import subprocess
import time
import traceback
from pathlib import Path
from contract import Stop, require

STAGES = set('dependency docker postgres_start authentication migration api_start fixture admission renderer_request media_verification evidence_seal artifact_upload cleanup'.split())
CODES = set('stage_timeout rpc_timeout request_timeout stage_exit api_exit http_status render_invariant media scope_or_pin role_projection migration api_health baseline preflight_window telemetry postgres_telemetry cancelled pg_start pg_disk pg_isolation isolation matrix machine_budget cleanup_identity ram disk growth cpu clock cgroup oom host_telemetry_gap cpu_counter cluster_identity scram edit_qa probe_overlap probe_event_timeout internal_error'.split())
SITES = {'batch_api.py','execute.py','fixture.py','launch.py','contract.py','seal.py','proof.py','diagnostics.py'}
CLASSES = {'Stop','TimeoutExpired','CalledProcessError','AssertionError','ValueError','RuntimeError','OperationalError','PermissionError','OSError','Unknown','None'}

STAGES.update({"observer", "rpc"})
SITES.add("observer.py")
CLASSES.update({"KeyError", "IndexError", "FileNotFoundError", "ProcessLookupError",
                "QueryCanceled", "InterfaceError", "DiskFull", "UnicodeDecodeError", "BrokenPipeError",
                "TypeError", "TimeoutError", "JSONDecodeError", "DatabaseError", "ProgrammingError"})
OBSERVER_STEPS = set("connect open counters counters_write sessions resources required_process api_process backend_process "
                     "confirm_exit freshness write flush close_file close_connection join persist schedule".split())


class StageStop(Stop):
    def __init__(self, receipt):
        self.receipt = check(receipt)
        super().__init__(receipt['code'])

# Call sites in approved_destination at the pinned runtime SHA. Unknown sites remain generic.
DESTINATION_STEPS = {34: "brief", 40: "submission", 43: "registry", 44: "activation", 46: "manifest",
                     47: "commission", 49: "queue", 57: "worker", 58: "document", 60: "studio",
                     62: "studio_save", 65: "submit", 67: "field_qa", 69: "group_qa",
                     72: "document_qa", 76: "landing_package", 80: "landing_approval"}
DESTINATION_FILE = "test_storyboard_distribution.py"
ACCEPTED_FILE = "knowledge_fixtures.py"


def destination_assertion(exc):
    if not isinstance(exc, AssertionError):
        return {}
    frames = list(traceback.walk_tb(exc.__traceback__))
    for frame, line in frames:
        if Path(frame.f_code.co_filename).name == DESTINATION_FILE and frame.f_code.co_name == "approved_destination":
            origin, origin_line = frames[-1]
            filename = Path(origin.f_code.co_filename).name
            status = None
            if filename == ACCEPTED_FILE and origin.f_code.co_name == "accepted":
                status = getattr(origin.f_locals.get("response"), "status_code", None)
            if filename not in (DESTINATION_FILE, ACCEPTED_FILE):
                filename, origin_line = DESTINATION_FILE, line
            return dict(substage=DESTINATION_STEPS.get(line, "destination"), destination_line=line,
                        http_status=status, file=filename, line=origin_line)
    return {}


def check(d):
    fields = {'stage','utc','mono','exit_code','timeout','code','exception','file','line'}
    sites = SITES | {None}
    if "observer_step" in d:
        fields.add("observer_step")
        require(d["stage"] == "observer" and d["observer_step"] in OBSERVER_STEPS, "diagnostic")
    if "substage" in d:
        fields |= {"substage", "http_status", "destination_line"}
        sites = {DESTINATION_FILE, ACCEPTED_FILE}
        status = d["http_status"]
        require(d["stage"] == "fixture" and d["exception"] == "AssertionError"
                and type(d["destination_line"]) is int and d["destination_line"] > 0
                and d["substage"] == DESTINATION_STEPS.get(d["destination_line"], "destination")
                and (status is None or (d["file"] == ACCEPTED_FILE and type(status) is int and 100 <= status <= 599)), "diagnostic")
    require(set(d)==fields,'diagnostic')
    require(d['stage'] in STAGES and d['code'] in CODES and d['exception'] in CLASSES and d['file'] in sites,'diagnostic')
    from contract import number
    require(number(d['mono'])>=0 and number(d['utc'])>0 and type(d['timeout']) is bool and type(d['line']) is int and d['line']>=0,'diagnostic')
    require(d['exit_code'] is None or type(d['exit_code']) is int,'diagnostic')
    return d

def failure(stage, exc):
    if isinstance(exc,StageStop):
        return exc.receipt
    frames=[f for f in traceback.extract_tb(exc.__traceback__) if Path(f.filename).name in SITES]
    if stage == "observer":
        frames = [f for f in frames if f.name != "require"]
    where=frames[-1] if frames else None
    code=str(exc) if isinstance(exc,Stop) and str(exc) in CODES else 'internal_error'
    if stage=='rpc' and code=='internal_error':code='api_exit'
    if isinstance(exc,subprocess.TimeoutExpired):code='stage_timeout'
    if isinstance(exc,subprocess.CalledProcessError):code='stage_exit'
    if stage=='migration' and isinstance(exc,subprocess.CalledProcessError):code='migration'
    cls=type(exc).__name__
    detail = destination_assertion(exc) if stage == 'fixture' else {}
    if detail.get('http_status') is not None:
        code = 'http_status'
    return check(dict(stage=stage,utc=time.time(),mono=time.monotonic(),exit_code=getattr(exc,'returncode',None),
                      timeout=code in {'stage_timeout','rpc_timeout','request_timeout','probe_event_timeout','pg_start'},code=code,
                      exception=cls if cls in CLASSES else 'Unknown',file=Path(where.filename).name if where else None,line=where.lineno if where else 0) | detail)

def record_stop(result, diagnostic):
    """Retain the primary STOP across cleanup and observer shutdown."""
    diagnostic = check(diagnostic)
    if "diagnostic" not in result:
        result.update(diagnostic=diagnostic, reason=diagnostic["code"])
    elif diagnostic != result["diagnostic"]:
        others = result.setdefault("secondary_diagnostics", [])
        if diagnostic not in others:
            others.append(diagnostic)


def progress(path,event,rid):
    require(event in ('started','returned','committed'),'diagnostic')
    # Separate per-request files retain observations even if the RPC times out.
    with (path/(event+'-'+rid)).open('xb') as f:
        f.write(str(time.monotonic()).encode('ascii'))
