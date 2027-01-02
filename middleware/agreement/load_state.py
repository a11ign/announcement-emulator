"""Whether the page of a fleet capture had finished loading when it was read (A11-967).

    python3 load_state.py list <round dir> ...      for each round: how many of its records give each answer, and the names of those whose load did not end

A record's diagnostics give one of three answers:
  did not end   the worker gave up waiting for the load event (`pageLoadTimedOut`), or one of its reloads did (`RELOADS`);
  ended         the load is marked (`pageLoaded`, or `browserReused` for a window that was navigated) and nothing above is;
  not known     neither: most captures by a worker before capture protocol 49, which could not log the timeout. Its absence says nothing of them.
Those three marks are read wherever they are in the record, a recovered capture's discarded attempt's too."""
import argparse, collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

DID_NOT_END, ENDED, NOT_KNOWN = 'did not end', 'ended', 'not known'
TIMED_OUT = 'pageLoadTimedOut'
LOADED = ('pageLoaded', 'browserReused')
# the marks of every reload the worker makes (A11-1236): screenreader-worker's `RELOAD_MARKS`, src/walk-start-reload.ts, copied and not imported (ADR 0045)
RELOADS = ('walkStartReload', 'revealStartReload', 'contextStartReload', 'pressStartReload', 'sweepStartReload', 'afterPressReload', 'keyboardReturn')
NESTED = {'keyboardReturn': 'reload'}      # the mark that holds its reload's record under a key of its own
NO_LOAD_EVENT = 'Page.loadEventFired'      # what the worker's error names when a load it waited for never came


def did_not_end(mark):
    event = mark.get('event')
    if event == TIMED_OUT: return True
    if event not in RELOADS: return False
    reload = (mark.get(NESTED[event]) or {}) if event in NESTED else mark
    return NO_LOAD_EVENT in (reload.get('error') or '')


def load_state(record):
    """DID_NOT_END, ENDED or NOT_KNOWN for one record; NOT_KNOWN for one that is not there."""
    marks = ((record or {}).get('capture') or {}).get('diagnostics') or []
    if any(map(did_not_end, marks)): return DID_NOT_END
    return ENDED if any(mark.get('event') in LOADED for mark in marks) else NOT_KNOWN


def lines_of(round_dir, records):
    """The lines `list` prints for one round: counts, then the names of the records whose load did not end. `records` is {file name: record}."""
    states = {name: load_state(record) for name, record in records.items()}
    counts = collections.Counter(states.values())
    head = f"{round_dir}: {len(states)} records: " + ', '.join(f'{state} {counts[state]}' for state in (DID_NOT_END, ENDED, NOT_KNOWN))
    return [head] + [f'  {name}' for name, state in sorted(states.items()) if state == DID_NOT_END]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('command', choices=['list']); ap.add_argument('rounds', nargs='+')
    a = ap.parse_args(argv)
    import round2_records      # here: round2_records imports measure, which imports this module
    for round_dir in a.rounds:
        records = {name: json.loads(data) for name, data in round2_records.records_in(round_dir).items()}
        print('\n'.join(lines_of(round_dir, records)))


if __name__ == '__main__': main(sys.argv[1:])
