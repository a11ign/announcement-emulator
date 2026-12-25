"""A11-970: a recording packed as it is written (`main.Recording`, an AE_RECORD that ends in `.gz`), on a thread of its own, so that the plain file never reaches the disk and the reader's thread never waits for the
compression or the disk. The queue has no limit: a limit would hold the reader up when the disk stalls."""
import queue, sys, threading, zlib

LEVEL = 1      # fast: of a recording, 6 times smaller at about 125 MB of it a second of one core; level 6 is under 8 times at a third of that
GZIP = 31      # the window bits of a gzip file
MARK, END = object(), object()


class PackedFile:
    """`write` takes text and returns at once. After a `mark` the file on disk can be read up to it, whatever becomes of the process. A write that fails ends the file there, is said once, and raises nothing in the caller."""
    def __init__(self, path, opened=open):
        self.path, self.file = path, opened(path, 'ab')
        self.queue, self.lock, self.broken = queue.SimpleQueue(), threading.Lock(), False
        self.waiting = self.most_waiting = self.bytes_in = self.bytes_out = 0      # `waiting`: what is queued and not yet written. The text of a recording is ASCII: a character is a byte
        self.thread = threading.Thread(target=self._pack, daemon=True); self.thread.start()

    def write(self, text):
        if self.broken: return
        with self.lock: self.waiting += len(text); self.most_waiting = max(self.most_waiting, self.waiting)
        self.queue.put(text)

    def mark(self): self.queue.put(MARK)

    def close(self):
        """Queues the end of the file and does not wait for it: `join` does."""
        self.queue.put(END)

    def join(self, timeout): self.thread.join(timeout)

    def _pack(self):
        packer = zlib.compressobj(LEVEL, zlib.DEFLATED, GZIP)
        try:
            while True:
                item = self.queue.get()
                if item is END: return self._finish(packer)
                if item is MARK:
                    self._put(packer.flush(zlib.Z_SYNC_FLUSH)); self.file.flush(); continue
                data = item.encode()
                self.bytes_in += len(data); self._put(packer.compress(data))
                with self.lock: self.waiting -= len(item)
        except Exception as e: self._give_up(e)

    def _put(self, data):
        if data: self.file.write(data); self.bytes_out += len(data)

    def _finish(self, packer):
        self._put(packer.flush(zlib.Z_FINISH)); self.file.close()
        print(f'recording {self.path}: {self.bytes_in} bytes in, {self.bytes_out} bytes out, at most {self.most_waiting} bytes waiting to be written', file=sys.stderr, flush=True)

    def _give_up(self, error):
        self.broken = True
        print(f'recording {self.path} ends here, and the run goes on: {type(error).__name__}: {error}', file=sys.stderr, flush=True)
        while not self.queue.empty(): self.queue.get()
        try: self.file.close()
        except OSError: pass      # what it held cannot be written either: said above
