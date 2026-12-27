"""A11-1062: the writing side of the monitoring. A pass that reports has a folder named in $FORESAY_EVENTS (start.py), and each process of it appends one line of JSON for each event to a file of its own there,
which the sender (send.py) reads. With no folder nothing is written. An append that fails is ignored: a reading never fails for its monitoring."""
import json, os, time

FOLDER = 'FORESAY_EVENTS'


def emit(event, /, **fields):
    folder = os.environ.get(FOLDER)
    if not folder: return
    try:
        with open(os.path.join(folder, f'py-{os.getpid()}.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps({'e': event, 't': time.time(), **fields}) + '\n')
    except (OSError, TypeError, ValueError): pass


def born(pid, proc='/proc'):
    """When the process started, in the kernel's ticks, or None where there is none that lives: with the PID it names one process, so that a PID used again is not taken for it."""
    try:
        with open(f'{proc}/{pid}/stat', encoding='utf-8', errors='replace') as f: fields = f.read().rsplit(')', 1)[1].split()
    except (OSError, IndexError): return None
    return None if fields[0] == 'Z' else int(fields[19])
