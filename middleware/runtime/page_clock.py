"""The page's own time as the runtime's (A11-228). A walk that holds the page's clock (sample-suite `tests/corpus/clock/page-clock.ts`) moves it in steps, and after each step says here what time it is on the page and waits for the answer,
which main.py gives once it has nothing left to do. So every time that the predictor compares, of an event or of a tree, is the page's, and none of them depends on how busy the computer is."""
import contextlib, json, os, socket, threading, time

real_time = time.time      # taken before main.py has `time.time` give the page's. Not `time.monotonic`: on macOS each process may count that from its own start, and a read's start is told from one process to another


class PageClock:
    """A Unix socket at `path`: a line `{"now": <ms>}` sets the time, `{"now": null}` gives the real time back. Each is answered with a line, once `answer` is called for it."""
    def __init__(self, path, asked):
        self.now, self.asked = None, asked
        with contextlib.suppress(FileNotFoundError): os.unlink(path)      # left by a runtime that was killed: a mark given again could not be bound
        self.server = socket.socket(socket.AF_UNIX); self.server.bind(path); os.chmod(path, 0o600); self.server.listen()
        threading.Thread(target=self._accept, daemon=True, name='page-clock').start()

    def time(self): return real_time() if self.now is None else self.now

    def _accept(self):
        while True:
            connection, _ = self.server.accept()
            threading.Thread(target=self._hear, args=(connection,), daemon=True).start()

    def _hear(self, connection):
        with connection, connection.makefile('r', encoding='utf-8') as lines:
            for line in lines:
                now = json.loads(line)['now']; self.now = None if now is None else now / 1000
                self.asked(lambda: connection.sendall(b'{}\n'))


def path_of(mark): return os.path.join('/tmp', f'ae-clock-{mark}.sock')


def may_go_on(predictor, cdp, inbox, is_busy):
    """Whether nothing is left to do at the page's present time, so that the walk may move it. `is_busy` is of the runtime as a whole: what the browser still has to say, and the events held for it."""
    if predictor.walk_is_at_work(): return False
    return not is_busy or bool(cdp and inbox.empty() and cdp.waits_for_page_time())
