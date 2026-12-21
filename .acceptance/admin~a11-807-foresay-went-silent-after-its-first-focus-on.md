# A11-807 (step 2 of 2): a page that navigates before its listener is in is still heard

A page can begin to navigate before the commands that hold it have taken effect. The new document is then made before `addScriptToEvaluateOnNewDocument` covers it, and the navigation ends the `Runtime.evaluate` of the listener with `Inspected target navigated or closed`. Nothing read that answer, so the page was heard from its frames only. `Cdp._run_listener` reads it and runs the listener again (at most 5 times), for a page and for a frame of another site.

`runtime/test_silent_page.py` drives `Cdp` with the messages of the silent loads: without the change, the two "run again" tests and the "given up and said so" test fail. `results/dev-loop/a11-807/cause.md` has the counts (page 18626 did not reproduce in 20 readings; the shape did on development page 18148), the evidence and three whys.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_silent_page.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_cdp.py'
test -s middleware/results/dev-loop/a11-807/cause.md
```
