"""What the benchmark reads of a side while its code runs: the calls each stage makes, when each record is made, and which files were loaded. The product holds no timing code: all of it is put round the side's own names from here.

It runs in the side's process (replay_driver.py), with the bundle's Python."""
import collections, gc, hashlib, os, sys, time

# the part of a stage a call belongs to, by the file of the code that runs (for a C call, of the code that made it); a file that is in none is the predictor's, or NVDA's where it is not the repository's
PARTS = {'matching.py': 'matching', 'speaking.py': 'speech', 'speech_state.py': 'speech', 'sweeps.py': 'sweeps', 'walks.py': 'sweeps', 'page_dom.py': 'conversion', 'axtree.py': 'conversion', 'trees.py': 'trees'}


def counted(work, side):
    """(what `work()` gave, the Python and C calls it made, {part: calls}). The same input gives the same numbers, so that no load of the machine moves them; the calls of other threads are not seen."""
    by_file = collections.Counter()

    def seen(frame, event, arg):
        if event == 'call' or event == 'c_call': by_file[frame.f_code.co_filename] += 1

    gc.collect(); gc.disable()      # a collection runs finalizers, at a time that is no part of the work
    sys.setprofile(seen)
    try: result = work()
    finally: sys.setprofile(None); gc.enable()
    parts = collections.Counter()
    for path, calls in by_file.items():
        parts[PARTS.get(os.path.basename(path), 'predictor') if path.startswith(side + os.sep) else 'nvda'] += calls
    return result, sum(by_file.values()), dict(sorted(parts.items()))


class Latency:
    """The seconds from each call into the runtime to each prediction (a `speech` record) made during it; a sweep's records come at a drain, long after anything asked for them. Put round the calls (`main.Feed`) and the record's way out (`Predictor`'s `emit`)."""
    def __init__(self): self.began = None; self.samples = []

    def attach(self, feed_class, predictor_class):
        for name in ('arrive', 'take', 'tick', 'drained'): setattr(feed_class, name, self._timed(getattr(feed_class, name)))
        made = predictor_class.__init__

        def init(predictor, emit, *args, **kwargs):
            def told(record):
                if self.began is not None and record.get('kind') == 'speech': self.samples.append(time.perf_counter() - self.began)
                emit(record)
            made(predictor, told, *args, **kwargs)
        predictor_class.__init__ = init

    def _timed(self, call):
        def timed(*args, **kwargs):
            self.began = time.perf_counter()
            try: return call(*args, **kwargs)
            finally: self.began = None
        return timed


def loaded_code(side, layout):
    """({path in the repository: hash} of the modules loaded from `side`, the files of the repository's code that were loaded from the layout instead)."""
    hashes, elsewhere = {}, []
    for module in list(sys.modules.values()):
        path = getattr(module, '__file__', None)
        if not path: continue
        path = os.path.realpath(path)
        if path.startswith(side + os.sep) and path.endswith('.py'):
            with open(path, 'rb') as f: hashes[os.path.relpath(path, side)] = hashlib.sha256(f.read()).hexdigest()
        elif any(path.startswith(os.path.join(layout, folder) + os.sep) for folder in ('emu', 'middleware', 'q2', 'q3')): elsewhere.append(path)
    return hashes, sorted(elsewhere)
