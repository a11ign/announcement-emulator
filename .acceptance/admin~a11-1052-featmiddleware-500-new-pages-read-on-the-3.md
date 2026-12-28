# The wide set, step 3: Foresay on Chromium 160, and the misses by rule (A11-1052)

The report is `middleware/results/wide-set-1/README.md`. Its figures are counted from the hosts' pages and readings, which are not committed (ADR 0047), so the block checks the code that counts them on made-up homes: the misses by rule in the order of their sites, what is
not compared, the split by category and builder, coverage, that no page is named, which pages are scored (no sealed one), and that the earlier steps' checks still hold.

On the host that holds the batch homes, the report's tables and `coverage.json` are counted again with the command in `middleware/results/wide-set-1/reading.md`.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_wide*.py'
python3 -B -m unittest discover -s middleware/results/dev-loop/a11-1048 -t middleware/results/dev-loop/a11-1048 -p 'test_*.py'
```
