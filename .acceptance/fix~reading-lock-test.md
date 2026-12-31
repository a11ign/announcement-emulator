# A stopped reading's lock is waited for, and what keeps it is named

The tests that kill a reading looked at its lock once, the moment its known processes and its scope were gone. They now give the lock the same 10 s as the processes and the scope get. A lock that is still held then fails the test, which names the process that holds it.

Which process let the lock go late in the merge queue is not known: the old test did not say.

Acceptance:

```bash
systemd-run --user --scope --collect -q python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_pass_scope.py -k TheReadingLock
```
