"""Run the predictor over a session that was recorded (AE_RECORD=<file> when the runtime ran), without a browser:

    python -I replay.py <recording.jsonl[.gz]> [--report-focus] [--no-sweeps] [--quiet] [--out <file>]

Prints the records as one JSON list (or writes them to `--out`). What the tests of the predictor are made from, and a way to see again what a run was told.

A recording of a runtime that kept its own inputs (its first row is `meta`, `main.py Recording`, A11-646) is replayed as the run made it: each row is one call of `main.Feed`, the loop's own code, with the times the run read
from the clock while it did it, the answers it was given (`busy`), and the sweeps' results it took. The sweeps are made in a `sweeper.Sweeper` process, as a run makes them. The records are those the run sent, with
the same `t`, and where the predictor's code is the run's the same in everything but the milliseconds it took to make them (`ms`, `sweepMs`).

An older recording has no more than what the browser's side told: `--quiet` takes a gap in it longer than STATE_QUIET as a time in which the runtime had nothing to do, and the states that are quiet are swept in it, as
they are in a run (without it a state is swept when the recording ends, from the last tree it had), and a sweep is made where the predictor is, with nothing else waiting for Python's lock.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import import_trace; import_trace.install()      # first, so that an import that fails is in the trace; only when ANNOUNCEMENT_EMULATOR_IMPORT_TRACE is set: what the run read from the bundle (A11-231)
import gzip, collections, itertools, json, time
import sweeper


def read_rows(path):
    """The rows of a recording, one at a time."""
    opener = gzip.open if path.endswith('.gz') else open
    with opener(path, 'rt') as f:
        for line in f: yield json.loads(line)


class ReplayClock:
    """What the clock said to the code that asked, in the order it asked: `time.time()` of a row's call is the value the run read in that call. A call the run did not make (the predictor's code has changed) is told the
    last time given, and the time is no other: the replay reads no real clock."""
    perf_counter = staticmethod(time.perf_counter)      # how long something took is a measure, and no part of what the predictor decides by

    def __init__(self): self.values = collections.deque(); self.last = 0.0

    def give(self, values): self.values = collections.deque(values or ())

    def time(self):
        if self.values: self.last = self.values.popleft()
        return self.last


class RecordedSweeper(sweeper.Sweeper):
    """The sweeper process of a run, whose results are taken as the run took them: `allowed` of them at a row that took some, and all that wait where the predictor waits for them (`finish`)."""
    allowed = 0

    def next_result(self, wait):
        if not wait and self.allowed <= 0: return None
        self.allowed -= 1
        result = super().next_result(True)      # the run had it by then: the process is waited for, as far as a run waits (`SWEEP_WAIT`)
        if result is None and not wait: raise RuntimeError('the recording took a sweep result at this row that the sweeper did not give within SWEEP_WAIT')      # not a replay that goes on with its records in another order
        return result


def replay_recorded(meta, rows, sweeps=True, report_focus=False):
    """The records and totals of a recording that kept the runtime's own inputs (`Recording`)."""
    import predict
    from main import Feed

    loop, own = ReplayClock(), ReplayClock()
    records, stats = [], None
    here = predict.time
    predict.time = own
    sweeps = sweeps and meta.get('sweeps', True)
    sweeping = RecordedSweeper() if sweeps else None
    try:
        predictor = predict.Predictor(lambda rec: records.append(rec), sweeps=sweeps, report_focus=report_focus or meta.get('reportFocus', False), sweep_with=sweeping)
        feed = Feed(predictor, lambda message: records.append(message['rec']), loop.time)
        for row in rows:
            loop.give(row.get('clock')); own.give(row.get('predict')); kind = row['k']
            if kind == 'tick': feed.tick(lambda answer=row.get('busy', False): answer)
            elif kind == 'drained': stats = feed.drained()
            else:
                if sweeping: sweeping.allowed = row.get('taken', 0)
                (feed.take if row.get('drain') else feed.arrive)(kind, row.get('body', {}), row.get('arrived', 0))
    finally:
        predict.time = here
        if sweeping: sweeping.close()
    if stats is None: raise ValueError('the recording ends before its drain: the run did not reach the end')
    return records, stats


def replay_old(rows, quiet=False, **options):
    """The records and totals of a recording of what the browser's side told, and no more (a v1 recording)."""
    import predict
    from main import Ordered
    records = []
    predictor = predict.Predictor(records.append, **options)
    ordered = Ordered()
    last = None      # when the recording last told the runtime of the page
    for row in rows:
        if quiet and row['k'] in ('snap', 'page'):
            if last is not None and row['arrived'] - last > predict.STATE_QUIET:      # the runtime was idle: what it had is read, and a state that has been quiet this long is swept (`main.py idle`)
                for snap in ordered.ready(float('inf'), final=True): predictor.on_snapshot(snap)
                predictor.settle_states(time.time() + predict.STATE_QUIET + 1)
            last = row['arrived']
        if row['k'] == 'page': predictor.on_page_event(row['body'])
        elif row['k'] == 'ready':      # the browser was reached again (main.py)
            for snap in ordered.ready(float('inf'), final=True): predictor.on_snapshot(snap)
            ordered.reset(); predictor.restart()
        else:
            ordered.add(row['body'], row['arrived'])
            for snap in ordered.ready(row['arrived']): predictor.on_snapshot(snap)
    for snap in ordered.ready(float('inf'), final=True): predictor.on_snapshot(snap)
    return records, predictor.finish()


def replay(path, quiet=False, **options):
    path = os.path.abspath(path)      # NVDA's boot changes the working directory
    rows = read_rows(path)
    first = next(rows, None)
    if first is not None and first['k'] == 'meta': return replay_recorded(first, rows, **options)
    return replay_old(itertools.chain([] if first is None else [first], rows), quiet=quiet, **options)


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if argv[-1:] == ['--out']: raise SystemExit('replay.py: --out needs a file')
    out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else None      # NVDA's boot changes the working directory
    if out: args = [a for a in args if os.path.abspath(a) != out]
    records, stats = replay(args[0], quiet='--quiet' in argv, sweeps='--no-sweeps' not in argv, report_focus='--report-focus' in argv)
    text = json.dumps({'records': records, 'stats': stats})
    if out:
        with open(out, 'w', encoding='utf-8') as f: f.write(text)
    else: print(text)


if __name__ == '__main__': main(sys.argv[1:])
