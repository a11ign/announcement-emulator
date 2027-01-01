# A pull request no longer measures the demo's cost, a hung job ends by itself, and a matrix stops at its first failure

The cost measure runs the whole project 27 times, over two hours, so it runs nightly or by hand. Every job has a time limit, and the test fails on one with none. On a pull request a matrix stops its other parts at the first failure; `trace` runs on, as a stale keep list needs all three artifacts.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/ci-shape.test.ts src/release-workflow.test.ts src/wait-for-trace.test.ts
```
