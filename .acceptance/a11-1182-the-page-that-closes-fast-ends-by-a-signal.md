# The page that closes fast ends by a signal and not after a second (A11-1182)

A test change only. The fake browser's small page no longer closes on a timer: it closes when the hold of Python's lock ends, or, where nothing holds it, once a whole read of it has been answered. The large page is answered once the small page's tree read has asked its first question.

The first command holds a reader process back by 1 s (`held`, 20 runs, stops at the first failure), then only the small page's reader by 6 s before it asks (`late-b`), then plants the fault the test is there to catch (every tree read in the runtime's own process), which must fail.

Acceptance:

```bash
python3 -B -c "import io, os, sys, unittest
from unittest import mock
os.chdir('middleware/runtime'); sys.path.insert(0, os.getcwd())
import page_reader, test_fast_close
# A reader process held back. late False: it waits 1 s once, after the first answer it has of its page. late True: only the small page's reader waits, 6 s, before it first asks.
child = '''import sys, time; sys.path.insert(0, %r)
import page_reader
ask, attach, waited, late = page_reader.PageConnection.call_many, page_reader.PageConnection.attach, [], %r
def named(self, target): self.target = target; return attach(self, target)
def slow(self, commands, session=None, timeout=20):
    due = not waited and any(method == 'Runtime.evaluate' for method, _ in commands) and (not late or self.target == 'B')
    if due and late: waited.append(1); time.sleep(6)
    out = ask(self, commands, session, timeout)
    if due and not late: waited.append(1); time.sleep(1)
    return out
page_reader.PageConnection.attach, page_reader.PageConnection.call_many = named, slow
page_reader.main()'''
def run(name):
    out = io.StringIO()
    result = unittest.TextTestRunner(stream=out).run(unittest.TestLoader().loadTestsFromName(name, test_fast_close))
    return result.wasSuccessful(), out.getvalue()
def held(late): return mock.patch.object(page_reader, 'command', lambda verify: [sys.executable, '-c', child % (os.getcwd(), late)])
both = 'AFastTestAfterALargePage'
with held(False):
    for n in range(1, 21):
        ok, out = run(both); assert ok, f'held, run {n}: {out}'
        print(f'held: {n} of 20 passed', flush=True)
with held(True):
    ok, out = run(both); assert ok, f'late-b: {out}'
    print('late-b: passed', flush=True)
with mock.patch.object(page_reader, 'PageReaders', lambda *a, **k: None):      # each tree is read in the runtime's own process
    ok, out = run(both + '.test_it_has_a_tree_though_the_runtime_holds_pythons_lock_with_the_large_page')
    assert not ok and 'no tree of the page that closed was handed on' in out, f'the planted fault was not caught: {out}'
    print('in-runtime: failed, as it must')"
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_fast_close.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_page_reader.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_871_runtime_ends.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_own_browser.py'
```
