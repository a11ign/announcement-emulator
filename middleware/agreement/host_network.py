"""Whether this host is losing network connections (A11-967). The fleet loads its pages from servers on this host, and while the host's connections failed, loads on the boxes did not end.

The check is A11-958's measurement: TRIES new TCP connections, one after the other. Healthy ones took 8 to 20 ms and faulty ones 1 to 5 s. It says nothing of a fault that begins later: the void rule catches that
(recapture_verdict.py)."""
import socket, time

HOST, PORT = 'github.com', 443
TRIES = 20
LIMIT_SECONDS = 5      # how long one connection is waited for
SLOW_SECONDS = 1


def connect():
    with socket.create_connection((HOST, PORT), timeout=LIMIT_SECONDS): pass


def times_of(connection, clock=time.monotonic):
    """The seconds each of TRIES connections took, None for one that failed."""
    found = []
    for _ in range(TRIES):
        start = clock()
        try: connection()
        except OSError: found.append(None)
        else: found.append(clock() - start)
    return found


def refusal(connection, clock=time.monotonic):
    """Why nothing should be submitted, with every time, or None where all connections were quick."""
    times = times_of(connection, clock)
    if all(seconds is not None and seconds < SLOW_SECONDS for seconds in times): return None
    shown = ', '.join('failed' if seconds is None else f'{seconds:.3f} s' for seconds in times)
    return f'this host is losing network connections: of {TRIES} new connections to {HOST}:{PORT} one failed or took {SLOW_SECONDS} s or more ({shown})'
