# After a cut connection, the page is looked at first on every connection

A command with a session of an ended connection is not sent, and a reader process asks `Target.getTargetInfo` on its own connection before it attaches. The browser cases in `test_a11_1268_reconnect.py` need NVDA's source and a Chromium; CI's `runtime-browser` job runs them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -p 'test_a11_1268_reconnect.py'
python3 -B -m unittest discover -s middleware/runtime -p 'test_a11_1209_scoped.py'
python3 -B -m unittest discover -s middleware/runtime -p 'test_page_reader.py'
```
