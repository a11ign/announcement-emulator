"""A11-970: a recording packed as it is written (`packed_file.PackedFile`). Nothing but Python."""
import contextlib, gzip, io, os, sys, tempfile, threading, unittest, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packed_file

ROWS = [f'{{"k":"tick","n":{n}}}\n' for n in range(200)]


def unpacked(path):
    """What can be read of the file as it is now."""
    with open(path, 'rb') as f: return zlib.decompressobj(31).decompress(f.read()).decode()


class Held:
    """A file whose writes wait, as on a disk that has stalled."""
    def __init__(self, path, mode): self.file, self.go = open(path, mode), threading.Event()
    def write(self, data): self.go.wait(); return self.file.write(data)
    def flush(self): self.file.flush()
    def close(self): self.file.close()


class Full:
    def __init__(self, path, mode): self.writes = 0
    def write(self, data): self.writes += 1; raise OSError(28, 'No space left on device')
    def flush(self): pass
    def close(self): pass


class PackedFileTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.path = os.path.join(d.name, 'r.jsonl.gz')
        self.said = io.StringIO(); quiet = contextlib.redirect_stderr(self.said); quiet.__enter__(); self.addCleanup(quiet.__exit__, None, None, None)

    def test_the_rows_come_back_as_they_were_written_and_the_end_says_what_it_took(self):
        packed = packed_file.PackedFile(self.path)
        for row in ROWS: packed.write(row)
        packed.close(); packed.join(30)
        with gzip.open(self.path, 'rt') as f: self.assertEqual(f.readlines(), ROWS)
        self.assertRegex(self.said.getvalue(), rf'{len("".join(ROWS))} bytes in, {os.path.getsize(self.path)} bytes out, at most [1-9]\d* bytes waiting')

    def test_after_a_mark_the_file_on_disk_can_be_read_up_to_it_without_a_close(self):
        packed = packed_file.PackedFile(self.path)
        for row in ROWS: packed.write(row)
        packed.mark()
        for _ in range(3000):
            if unpacked(self.path) == ''.join(ROWS): break
            threading.Event().wait(0.01)
        self.assertEqual(unpacked(self.path), ''.join(ROWS))
        packed.close(); packed.join(30)

    def test_a_file_that_is_held_up_does_not_hold_up_who_writes(self):
        held = []
        packed = packed_file.PackedFile(self.path, lambda *a: held.append(Held(*a)) or held[0])
        for row in ROWS: packed.write(row); packed.mark()      # every mark has something to hand the file
        packed.close(); packed.join(0.05)
        self.assertTrue(packed.thread.is_alive())      # still waiting for the file, and we are here
        held[0].go.set(); packed.join(30)
        with gzip.open(self.path, 'rt') as f: self.assertEqual(f.readlines(), ROWS)

    def test_a_write_that_fails_ends_the_recording_and_raises_nothing_in_who_writes(self):
        packed = packed_file.PackedFile(self.path, Full)
        packed.write(ROWS[0]); packed.mark(); packed.join(30)
        self.assertFalse(packed.thread.is_alive())
        packed.write(ROWS[1]); packed.mark(); packed.close(); packed.join(30)
        self.assertEqual((packed.file.writes, self.said.getvalue().count('No space left on device')), (1, 1))


if __name__ == '__main__': unittest.main()
