"""What the browser half reads of a side while a real run goes on (A11-1202). It is copied into the side's private runtime bundle as `bench_probe.py` and loaded by the wrappers that stand in place of the three entry files
(browser.py), in the runtime, each page reader and the sweeper: the product holds no timing code. Each process writes its own file in $BENCH_PROBE, a line as it learns, since the processes are ended without warning.

A name that the side does not have is written as `missing`: the figure it feeds is then "not comparable", never zero."""
import hashlib, json, os, queue, sys, threading, time

ENTRIES = ('main', 'page_reader', 'sweeper')
_lock = threading.Lock()
_out = None
_totals = {'bytes': 0, 'matching': 0.0, 'transport': 0.0}


def tell(**row):
    with _lock: _out.write(json.dumps(row, separators=(',', ':')) + '\n')


def add(total, value):
    """The runtime reads each page's socket on a thread of its own: the totals are added to under the lock."""
    with _lock: _totals[total] += value


def around(owner, name, make):
    """`owner.name` replaced by `make(the one it had)`, or told as missing."""
    had = getattr(owner, name, None) if owner is not None else None
    if had is None: tell(missing=f'{getattr(owner, "__name__", owner)}.{name}')
    else: setattr(owner, name, make(had))


def timed(total):
    """Adds the seconds of each call to `_totals[total]`; a call made during one of the same total is not added twice."""
    held = threading.local()

    def make(call):
        def run(*args, **kwargs):
            if getattr(held, 'inside', False): return call(*args, **kwargs)
            held.inside = True; began = time.perf_counter()
            try: return call(*args, **kwargs)
            finally:
                held.inside = False
                add(total, time.perf_counter() - began)
        return run
    return make


def flush():
    """The totals so far (each line holds the whole of them, so the last one counts) and the files of the side that this process loaded."""
    root = os.path.realpath(os.environ['EMU_DOWNLOADS'])
    loaded = {}
    for module in list(sys.modules.values()):
        path = getattr(module, '__file__', None)
        if not path or not path.endswith('.py'): continue
        path = os.path.realpath(path)
        if not path.startswith(root + os.sep) or os.path.basename(path) == 'bench_probe.py' or path.startswith(os.path.join(root, 'python') + os.sep): continue
        relative = os.path.relpath(path, root)
        folder, name = os.path.split(relative)
        if name.startswith('_bench_'): relative = os.path.join(folder, name[len('_bench_'):])      # the side's own entry file, under the name the wrapper gave it
        elif folder == os.path.join('middleware', 'runtime') and name[:-3] in ENTRIES: continue      # the wrapper, which is no code of the side
        with open(path, 'rb') as f: loaded[relative] = hashlib.sha256(f.read()).hexdigest()
    tell(totals=_totals, loaded=loaded)


def _bytes(recv):
    def counting(socket, *args, **kwargs):
        message = recv(socket, *args, **kwargs)
        if message is not None: add('bytes', len(message) if isinstance(message, bytes) else len(message.encode()))
        return message
    return counting


def _leaving(leave):
    def told(*args, **kwargs):
        flush()
        return leave(*args, **kwargs)
    return told


def _sent(answer_lines):
    def told(number, tree, before, reader):
        began = time.perf_counter()
        lines = answer_lines(number, tree, before, reader)
        tell(sent=sum(len(line.get('nodes', ())) for line in lines), transport=time.perf_counter() - began, bytes=_totals['bytes'])
        return lines
    return told


def _feed(feed_class):
    """The runtime's loop: when each page event came, how long it waited to be handled, the predictions made of it, and the deepest the queue it is taken from has been."""
    arrived_of, deepest, wrapped = {}, [0], []
    put = queue.Queue._put

    def watched(inbox, item):
        put(inbox, item)
        if type(item) is tuple and len(item) == 3 and type(item[0]) is str and len(inbox.queue) > deepest[0]:      # the runtime's inbox: (kind, body, when it came)
            deepest[0] = len(inbox.queue); tell(depth=deepest[0])
    queue.Queue._put = watched

    def received(call):
        def handling(feed, kind, body, arrived):
            if kind == 'page':
                arrived_of[body.get('t')] = arrived
                tell(waited=max(time.time() - arrived, 0.0))
            return call(feed, kind, body, arrived)
        return handling

    def emitted(emit):
        def told(record):
            if record.get('kind') == 'speech':
                arrived = arrived_of.get(record.get('t'))
                tell(spoke=time.time(), latency=None if arrived is None else time.time() - arrived)
            return emit(record)
        return told

    def made(init):
        def run(feed, predictor, *args, **kwargs):
            init(feed, predictor, *args, **kwargs)
            around(predictor, 'emit_record', emitted)
            matching = sys.modules.get('predictor.matching') or sys.modules.get('matching')
            if not matching: return tell(missing='matching')
            if wrapped: return None
            wrapped.append(True)
            replaced, make = {}, timed('matching')
            for owner in [matching, *(each for each in vars(matching).values() if isinstance(each, type) and each.__module__ == matching.__name__)]:
                for name, each in list(vars(owner).items()):
                    if type(each).__name__ == 'function' and each.__module__ == matching.__name__:
                        replaced[each] = make(each)
                        setattr(owner, name, replaced[each])
            for module in list(sys.modules.values()):      # a module that took a name with `from` holds the function it was given
                if not getattr(module, '__name__', '').startswith('predictor'): continue
                for name, each in list(vars(module).items()):
                    if type(each).__name__ == 'function' and each in replaced: setattr(module, name, replaced[each])
            return None
        return run

    def drained(call):
        def told(feed):
            stats = call(feed)
            flush()
            return stats
        return told
    around(feed_class, '__init__', made)
    for name in ('arrive', 'take'): around(feed_class, name, received)
    around(feed_class, 'drained', drained)


def install(role, module):
    """Wraps the names of the side's `module`, the process being `role` ('main', 'page_reader' or 'sweeper'). It is called by the wrapper a process was started as, never by one it imports."""
    global _out
    _out = open(os.path.join(os.environ['BENCH_PROBE'], f'{role}-{os.getpid()}.jsonl'), 'a', buffering=1, encoding='utf-8')
    import wsclient, sweeper
    around(wsclient.WebSocket, 'recv', _bytes)
    around(sweeper, 'leave', _leaving)
    if role == 'main':
        _feed(getattr(module, 'Feed', None))
        import page_reader
        around(getattr(page_reader, 'PageProcess', None), '_tree_of', timed('transport'))
    elif role == 'page_reader':
        around(module, 'answer_lines', _sent)
