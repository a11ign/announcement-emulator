# A11-940, step 2: a copy's memory is 2304 MB, from the measured peaks

`COPY_MIB` in `budget.sh` is 2304: the largest whole copy of the full pass `owner-6` (1646 MB), times 1.25, rounded up to the next 0.25 GB. A reading's shards, the batch path and the round readers all count a copy by it, and a tab is ended at 1200 MB. The last command starts a Chromium (Linux). The table of the pass and the three readings of its largest page are in `middleware/results/dev-loop/a11-940/step-2.md`; their reports stay on the agents host.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_budget.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
pnpm --dir middleware exec tsc --noEmit
pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=fixtures a11-940-memory.spec
```
