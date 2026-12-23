# A11-874, step 2 of 2: a development-loop pass leaves nothing running, however it ends

`dev_loop.sh` runs in a systemd scope of its own under `agreement/pass_scope.py` (step 1), which kills whatever is left in it when the pass ends, SIGKILL included. It works in `<out dir>.unfinished` and reads into `readings/unfinished/`, so that a pass that did not finish leaves no result where a finished pass's go.

The tests of `test_dev_loop_ends.py` and `test_pass_scope.py` make real scopes over stand-ins, so they need a user service manager. `PASS_SCOPE_REQUIRED=1` makes them fail, not skip, without one. Run them in a scope of their own, as below: a stand-in that runs without its scope is then not in the caller's group.

Acceptance:

```bash
PASS_SCOPE_REQUIRED=1 systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop_ends.py'
PASS_SCOPE_REQUIRED=1 systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_scope.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages_service.py'
```
