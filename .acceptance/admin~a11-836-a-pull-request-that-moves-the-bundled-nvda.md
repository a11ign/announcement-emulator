# A11-836: a pull request that moves the bundled NVDA traces macOS itself, and the gate waits for it

A pull request that changes what decides the keep lists (the pins, a list, the trace tool) adds the darwin-arm64 rows to `middleware-spike`. `ci.yml`'s `keep-lists` job, which `gate` needs, waits for the three traces and names the artifacts to commit, and fails a draft that changes one of those inputs. `middleware/bundle/refresh-keep.sh` writes the three lists from one run.

Acceptance:

```bash
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_keep_refresh.py'
cd middleware && pnpm exec rstest run ci-shape wait-for-trace rerun-no-runner && pnpm run typecheck && pnpm run lint
```
