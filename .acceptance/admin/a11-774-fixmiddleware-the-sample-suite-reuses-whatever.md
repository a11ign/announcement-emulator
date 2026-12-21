# A11-774: a sharded exam reading no longer rewrites a fixed port, and clears a pinned one

`production_exam.sh` `read_shard` rewrote `4173` in each shard's `base.config.ts`; since A11-654 the config holds no `4173`, so that did nothing. Each shard now runs with `SAMPLE_SUITE_PORT` cleared, so every shard's config asks the system for a free port even when the exam's shell pins one.

Acceptance:
```bash
set -eu
(cd middleware/agreement && python3 -m unittest test_production_exam)
! grep -q 4173 middleware/agreement/production_exam.sh
grep -q 'env -u SAMPLE_SUITE_PORT' middleware/agreement/production_exam.sh
```
