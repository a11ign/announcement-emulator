# A11-1062: a computer that reads pages with Foresay reports to Grafana

With a settings file that names an address, a pass of the reading tools sends figures and one line for each failure to the store (`middleware/agreement/monitor/README.md`). With none, nothing is started or sent, and the published package has nothing to send with.

The first block shows each figure and line from made-up readings at a stand-in store, and the reporter's kinds both ways. The second runs a pass through the real `pass_scope.sh` with no address, a dead one and a stand-in, and needs a systemd user manager: `PASS_SCOPE_REQUIRED=1` makes it fail, not skip, without one.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_send.py'
pnpm --dir middleware exec rstest run agreement/monitor/progress.test.ts src/package-files.test.ts
PASS_SCOPE_REQUIRED=1 python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass.py' -v
```
