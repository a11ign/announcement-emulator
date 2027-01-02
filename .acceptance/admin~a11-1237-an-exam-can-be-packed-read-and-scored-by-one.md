# A11-1237: an exam is packed, read and scored by commands, and its figures say what they leave out

The release notes give the agreement with the disputed words counted beside it. Every figure has an Edge version. The README's last held-out reading is exam 8. A page that does not load for the password check is loaded once more and then refused. `production_exam.py pack` packs step 1's records in the exam's home. A scored exam is held to a line in `rounds.txt`.

Acceptance:

```bash
set -euo pipefail
env -C middleware/agreement python3 -m unittest test_a11_1237_exam_pack test_a11_1237_password_check test_production_exam test_wide_set test_next_batch
env -C middleware pnpm exec rstest run release-notes disputed-words readme-held-out release-workflow user-docs
env -C middleware pnpm run typecheck
env -C middleware pnpm run lint
```
