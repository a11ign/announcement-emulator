# The end of a run finds each page's test once (A11-1203, step 1 of 2)

`assign()` looks for a page's owning test window once a page, "none" included, in place of once a record. Its answer is the old one's.

Acceptance:

```bash
cd middleware \
  && npx rstest run src/assign.test.ts src/format.test.ts src/silence.test.ts src/reporter.test.ts \
  && node results/performance/a11-1203/benchmark-assignment.ts
```
