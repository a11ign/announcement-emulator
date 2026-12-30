# The second reading of the lists reads the page once for each scroll, and is not given up while the runtime works (A11-1155)

While a walk of the live page holds a page, a tree is read only after a scroll. While the walk has no question out, the runtime says it is at work and the helper waits on. A helper that leaves says so.

The block needs no browser and no NVDA. The live count of trees read is `APageThatChangesAsItScrolls`, which skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1155_held_reads.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1127_scrolls.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_walk_times.py' && (cd middleware && pnpm exec rstest run src/lists-as-nvda.test.ts)
```
