"""The workload shares only PostgreSQL's loopback network namespace."""
import socket, sys
from pathlib import Path

def deny_model():
    from app import pool_worker
    def denied(*args,**kwargs):
        raise RuntimeError('provider_disabled')
    pool_worker.bounded_call=denied
    def audit(event,args):
        if event=='socket.connect' and isinstance(args[1],tuple) and args[1][0]!='127.0.0.1':
            raise PermissionError('external_network_disabled')
    sys.addaudithook(audit)
    if sys.platform=='linux' and any(line.split()[1]=='00000000' for line in Path('/proc/net/route').read_text().splitlines()[1:]):
        raise RuntimeError('unexpected_network')
    if {p.name for p in Path('/sys/class/net').iterdir()}!={'lo'}:
        raise RuntimeError('unexpected_network')
