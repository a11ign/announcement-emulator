# A11-858: no measurement workflow reads on a merge queue's branch

The `reading` job of the ten measurement workflows is skipped on a push to a `gh-readonly-queue/` branch and to `main`. It runs on a push to an ordinary branch and on every dispatch. `middleware/src/measurement-guard.test.ts` evaluates each guard.

Acceptance:

```bash
(cd middleware && pnpm install --frozen-lockfile && pnpm run typecheck && pnpm run lint)
(cd middleware && pnpm exec rstest run src/measurement-guard.test.ts src/ci-shape.test.ts)
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_macos_shards.py'
```
