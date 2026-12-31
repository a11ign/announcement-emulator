# CI runs every runtime test that needs a browser and NVDA's source, and a test that skips in every job is red (A11-1184, step 2 of 2)

A new job, `runtime-browser`, runs the modules of `middleware/runtime` that need a browser, found by what they need (`middleware/runtime-suite/suite.py`), in four shards, and fails on any skip. `runtime-nvda` now fails on a skip in any other module. So no test can skip in every job. `ci-shape.test.ts` holds the workflow's shape and runs `runtime-nvda`'s step over stand-in modules.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime-suite -t middleware/runtime-suite -p 'test_*.py' && node --test middleware/src/ci-shape.test.ts
```
