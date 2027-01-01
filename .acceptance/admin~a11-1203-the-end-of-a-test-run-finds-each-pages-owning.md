# The end of a run holds less in memory (A11-1203, step 2 of 2)

`records-<i>.json` is written a record at a time, so no text of all of a worker's records is held. Its bytes are the same. The measurement stops if any report differs between before and after.

Acceptance:

```bash
cd middleware \
  && npx rstest run src/record-store.test.ts src/reporter-memory.test.ts src/reporter.test.ts \
  && node results/performance/a11-1203/measure-memory.ts --runs 3
```
