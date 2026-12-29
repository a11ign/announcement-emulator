"""Run the predictor over a session that was recorded (AE_RECORD=<file> when the runtime ran), without a browser:

    python -I replay.py <recording.jsonl[.gz]> [--page <n>] [--report-focus] [--no-sweeps] [--quiet] [--out <file>]

A recording is one runtime's. A run with more than one worker leaves one for each (`walk.jsonl.gz`, `walk-2.jsonl.gz`, or by process number with `%p`), and the one with the test's pages may not be the first (A11-1099).

`--page <n>` replays the rows of the page the runtime numbered <n> alone (A11-1047, page_rows.py).

Prints the records as one JSON list (or writes them to `--out`). What the tests of the predictor are made from, and a way to see again what a run was told.

A recording of a runtime that kept its own inputs (its first row is `meta`, `main.py Recording`, A11-646) is replayed as the run made it: each row is one call of `main.Feed`, the loop's own code, with the times the run read
from the clock while it did it, the answers it was given (`busy`), and the sweeps' results it took. The sweeps are made in a `sweeper.Sweeper` process, as a run makes them. The records are those the run sent, with
the same `t`, and where the predictor's code is the run's the same in everything but the milliseconds it took to make them (`ms`, `sweepMs`).

A recording of a runtime that was killed has no drain (A11-970). It is replayed up to the last page that was closed with no other page open, the drain's end is called there, and what was cut is said (`cut` of
the output: `closedAt`, the time in ms of that page's `closed` event, `pages`, how many were closed by then, and `ports`, those their addresses name). With no such page it is refused. A packed file that ends early is read as far as it goes.

An older recording has no more than what the browser's side told: `--quiet` takes a gap in it longer than STATE_QUIET as a time in which the runtime had nothing to do, and the states that are quiet are swept in it, as
they are in a run (without it a state is swept when the recording ends, from the last tree it had), and a sweep is made where the predictor is, with nothing else waiting for Python's lock.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import import_trace; import_trace.install()      # first, so that an import that fails is in the trace; only when ANNOUNCEMENT_EMULATOR_IMPORT_TRACE is set: what the run read from the bundle (A11-231)
import collections, itertools, json, time, urllib.parse, zlib
import page_rows, sweeper

DRAINED = b'{"k":"drained"'      # how the row of a run's drain begins (main.py `Recording.step`)


def packed_lines(path, missing_end_is_the_end=False):
    """The whole lines of a gzip file, as bytes. One that ends early (its writer was killed) raises EOFError after its last whole line, or ends there with `missing_end_is_the_end`. Damaged data raises in both."""
    unpacker, started, parts = zlib.decompressobj(31), False, []
    with open(path, 'rb') as f:
        while data := f.read(1 << 20):
            while data:
                text, started = unpacker.decompress(data), True
                data = b''
                if unpacker.eof: data, unpacker, started = unpacker.unused_data, zlib.decompressobj(31), False      # a gzip file may be several, one after another
                if b'\n' not in text: parts.append(text); continue
                first, *lines = text.split(b'\n')
                yield b''.join(parts) + first
                parts = [lines.pop()] if lines else []
                yield from lines
    if (started or any(parts)) and not missing_end_is_the_end: raise EOFError(f'{path} ends early')


def raw_lines(path, missing_end_is_the_end=False):
    """The rows of a recording as bytes, one at a time."""
    if path.endswith('.gz'): yield from packed_lines(path, missing_end_is_the_end)
    else:
        with open(path, 'rb') as f:
            for line in f: yield line.rstrip(b'\n')


def read_rows(path, missing_end_is_the_end=False):
    """The rows of a recording, one at a time."""
    for line in raw_lines(path, missing_end_is_the_end): yield json.loads(line)


def drained(path):
    """Whether the recording holds its run's drain. No row is parsed: a row is large."""
    return any(line.startswith(DRAINED) for line in raw_lines(path, True))


def whole_pages(rows):
    """What a recording with no drain can be replayed to: (how many of its rows, {closedAt, pages, ports}), up to the last `closed` row at which no other page is open; None where there is none. A page is open from its first
    `page` or `snap` row to its `closed` row, and a row that comes late for a closed page does not open it. A browser reached again (`ready`) has none of the pages of the one before, and numbers its own from the start."""
    found, open_pages, closed, pages, ports, port_of = None, set(), set(), 0, set(), {}
    for n, row in enumerate(rows):
        kind = row['k']
        if kind == 'ready': open_pages.clear(); closed.clear(); port_of.clear()
        if kind not in ('page', 'snap'): continue
        body = row['body']; page = body.get('page')
        if page is None: continue
        url = body.get('url')
        if page not in port_of and isinstance(url, str) and urllib.parse.urlsplit(url).port: port_of[page] = urllib.parse.urlsplit(url).port
        if kind == 'page' and body.get('e') == 'closed':
            open_pages.discard(page); closed.add(page); pages += 1
            ports.update({port_of[page]} if page in port_of else ())
            if not open_pages: found = (n + 1, {'closedAt': body['t'], 'pages': pages, 'ports': sorted(ports)})
        elif page not in closed: open_pages.add(page)
    return found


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
    unanswered = None      # the number of the walk of a live page whose question has been taken and not answered
    unrecorded = 0      # the scrolls a walk asked for that the recording holds no answer to

    def answer(self, ident, reply):
        self.unanswered = None
        super().answer(ident, reply)

    def next_result(self, wait):
        if not wait and self.allowed <= 0: return None
        self.allowed -= 1
        if self.unanswered is not None and self.results.empty():      # the run took a result here, so its walk had asked for no more: a changed predictor's is told that nothing changed, and goes on
            self.unrecorded += 1
            self.answer(self.unanswered, {'tree': None})
        result = super().next_result(True)      # the run had it by then: the process is waited for, as far as a run waits (`SWEEP_WAIT`)
        if result is None and not wait: raise RuntimeError('the recording took a sweep result at this row that the sweeper did not give within SWEEP_WAIT')      # not a replay that goes on with its records in another order
        if result and 'ask' in result: self.unanswered = result['id']
        return result


def replay_recorded(meta, rows, sweeps=True, report_focus=False, drain_at_end=False):
    """The records and totals of a recording that kept the runtime's own inputs (`Recording`). `drain_at_end`: the rows have no drain, and its end is called after the last (a recording that was cut)."""
    from predictor import clock
    from predictor.predictor import Predictor
    from main import Feed

    loop, own = ReplayClock(), ReplayClock()
    records, stats = [], None
    here = clock.time
    clock.time = own
    sweeps = sweeps and meta.get('sweeps', True)
    sweeping = RecordedSweeper() if sweeps else None
    try:
        predictor = Predictor(lambda rec: records.append(rec), sweeps=sweeps, report_focus=report_focus or meta.get('reportFocus', False), sweep_with=sweeping, scroll_as_nvda=meta.get('scrollAsNvda', False))
        feed = Feed(predictor, lambda message: records.append(message['rec']), loop.time)
        feed.ordered.expected = meta.get('firstSeq')      # a page's cut whose first two trees arrived the other way round (page_rows.py); None, as `Ordered` starts, everywhere else
        for row in rows:
            loop.give(row.get('clock')); own.give(row.get('predict')); kind = row['k']
            if kind == 'tick': feed.tick(lambda answer=row.get('busy', False): answer)
            elif kind == 'drained': stats = feed.drained()
            else:
                if sweeping: sweeping.allowed = row.get('taken', 0)
                (feed.take if row.get('drain') else feed.arrive)(kind, row.get('body', {}), row.get('arrived', 0))
        if stats is None and drain_at_end: stats = feed.drained()      # so that what is held is told, and the waiting sweeps are made
        if stats is not None and sweeping and sweeping.unrecorded: stats = {**stats, 'askedElsewhere': stats.get('askedElsewhere', 0) + sweeping.unrecorded}
    finally:
        clock.time = here
        if sweeping: sweeping.close()
    if stats is None: raise ValueError('the recording ends before its drain: the run did not reach the end')
    return records, stats


def replay_old(rows, quiet=False, **options):
    """The records and totals of a recording of what the browser's side told, and no more (a v1 recording)."""
    from predictor.page_states import STATE_QUIET
    from predictor.predictor import Predictor
    from main import Ordered
    records = []
    predictor = Predictor(records.append, **options)
    ordered = Ordered()
    last = None      # when the recording last told the runtime of the page
    for row in rows:
        if quiet and row['k'] in ('snap', 'page'):
            if last is not None and row['arrived'] - last > STATE_QUIET:      # the runtime was idle: what it had is read, and a state that has been quiet this long is swept (`main.py idle`)
                for snap in ordered.ready(float('inf'), final=True): predictor.on_snapshot(snap)
                predictor.settle_states(time.time() + STATE_QUIET + 1)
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


def replay_page(path, number, **options):
    """(records, totals) of the page the runtime numbered `number`, replayed from its own rows (page_rows.py), with those of any page that was open beside it."""
    for cut in page_rows.cuts(raw_lines(os.path.abspath(path), True)):
        if number not in cut.pages: continue
        rows = (json.loads(line) for line in cut.lines)
        return replay_recorded(next(rows), rows, **options)
    raise ValueError(f'the recording holds no whole page {number}')


def replay(path, quiet=False, **options):
    """The records and totals of the recording at `path`."""
    return replay_to_the_cut(path, quiet=quiet, **options)[:2]


def replay_to_the_cut(path, quiet=False, **options):
    """(records, totals, cut). `cut` is None for a recording that is whole, else what `whole_pages` says of the part that was replayed."""
    path = os.path.abspath(path)      # NVDA's boot changes the working directory
    first = next(read_rows(path, True), None)
    if first is None or first['k'] != 'meta': return (*replay_old(read_rows(path), quiet=quiet, **options), None)      # one of before cannot be told to be cut: a file that ends early raises
    found = None if drained(path) else whole_pages(read_rows(path, True))
    rows = read_rows(path, True); next(rows)
    if found is None: return (*replay_recorded(first, rows, **options), None)      # whole, or cut with no whole page, which is refused there
    count, cut = found
    return (*replay_recorded(first, itertools.islice(rows, count - 1), drain_at_end=True, **options), cut)


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if argv[-1:] == ['--out']: raise SystemExit('replay.py: --out needs a file')
    out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else None      # NVDA's boot changes the working directory
    if out: args = [a for a in args if os.path.abspath(a) != out]
    options = {'sweeps': '--no-sweeps' not in argv, 'report_focus': '--report-focus' in argv}
    if '--page' in argv:
        number = argv[argv.index('--page') + 1]
        args = [a for a in args if a != number]
        (records, stats), cut = replay_page(args[0], int(number), **options), None
    else: records, stats, cut = replay_to_the_cut(args[0], quiet='--quiet' in argv, **options)
    text = json.dumps({'records': records, 'stats': stats, **({'cut': cut} if cut else {})})
    if out:
        with open(out, 'w', encoding='utf-8') as f: f.write(text)
    else: print(text)


if __name__ == '__main__': main(sys.argv[1:])
