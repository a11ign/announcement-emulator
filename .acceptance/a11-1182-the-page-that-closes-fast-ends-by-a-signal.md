# The page that closes fast ends by a signal and not after a second (A11-1182)

A test change only. The fake browser's small page no longer closes on a timer: it closes when the hold of Python's lock ends, or, where nothing holds it, once a whole read of it has been answered. The large page is answered once the small page's tree read has asked its first question.

The block writes a harness to a temporary directory. `held` holds a reader process back by 1 s (20 runs, stops at the first failure), `late-b` holds back only the small page's reader by 6 s before it asks, and `in-runtime` plants the fault the test is there to catch (every tree read in the runtime's own process), which must fail.

Acceptance:

```bash
set -e
cd middleware/runtime
dir="$(mktemp -d)"
cat > "${dir:?}/planted.py" <<'PY'
import os, sys, unittest
sys.path.insert(0, os.getcwd())
import cdp, page_reader
if sys.argv[1] == 'in-runtime': cdp.page_reader.PageReaders = lambda *a, **k: None      # each tree is read in the runtime's own process
else:
    # 'held': a reader's process waits 1 s once, after the first answer it has of its page. 'late-b': only the small page's reader waits, 6 s, before it first asks.
    held = '''import sys, time; sys.path.insert(0, %r)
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
page_reader.main()''' % (os.getcwd(), sys.argv[1] == 'late-b')
    page_reader.command = lambda verify: [sys.executable, '-c', held]
import test_fast_close
unittest.main(module=test_fast_close, argv=['test_fast_close', *sys.argv[2:]])
PY
for i in $(seq 1 20); do python3 -B "${dir:?}/planted.py" held || { echo "failed at run $i"; exit 1; }; done
python3 -B "${dir:?}/planted.py" late-b
if python3 -B "${dir:?}/planted.py" in-runtime AFastTestAfterALargePage.test_it_has_a_tree_though_the_runtime_holds_pythons_lock_with_the_large_page > "${dir:?}/in-runtime.log" 2>&1; then echo "the planted fault passed"; exit 1; fi
grep -q "no tree of the page that closed was handed on" "${dir:?}/in-runtime.log"
python3 -B -m unittest test_fast_close test_page_reader test_a11_871_runtime_ends test_own_browser
rm -rf "${dir:?}"
```
