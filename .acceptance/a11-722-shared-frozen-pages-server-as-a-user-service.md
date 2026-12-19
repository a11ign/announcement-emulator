# A11-722: the shared frozen-pages server is a user service, and a run can no longer start or stop it

`announcement-emulator-frozen-pages.service` (unit template `middleware/agreement/frozen-pages.service.in`, installed by `frozen_pages.sh service-install`) serves the development pages from a fixed checkout of `main`. `serve-start`, `serve-stop` and `record` exit 3 while it runs, unless `serve-start --own` / `serve-stop --own` on a FROZEN_HOME of the run's own and a port outside 18100-18299. `dev_loop.sh` and `unexplained_split.sh` read the running service. The README section "The shared server" (`middleware/results/frozen-pages/README.md`) says how runs use it.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages_service.py' 2>&1 | tail -3
grep -q "^## The shared server" middleware/results/frozen-pages/README.md
grep -q "runs never start or stop it" middleware/results/frozen-pages/README.md
test -f middleware/agreement/frozen-pages.service.in
```
