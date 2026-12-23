# A11-874, step 1 of 2: an exam or replay pass leaves nothing running, however it ends

`production_exam.sh` (`build`, `read`, `score`) and `replay_pass.sh` run in a systemd scope of their own under `agreement/pass_scope.py`, which kills whatever is left in it when the pass ends, SIGKILL included. What a failed pass wrote stays apart from a finished pass's results. `dev_loop.sh` is step 2.

The tests make real scopes over stand-in projects, so they need a user service manager. `PASS_SCOPE_REQUIRED=1` makes them fail, not skip, without one. Run them in a scope of their own, as below: a stand-in that runs without its scope is then not in the caller's group.

Acceptance:

```bash
PASS_SCOPE_REQUIRED=1 systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_scope.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'
```
