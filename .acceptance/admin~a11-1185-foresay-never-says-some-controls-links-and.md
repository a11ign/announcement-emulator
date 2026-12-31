# A11-1185: why Foresay's lists differ at seven pages

Records the cause, or what is known of it, for each place the ticket lists, and adds them to the `sweep-scroll` row of `rules.md`. No code changes: the ticket's Decisions close it on the written causes.

The readings that give the counts need the agents host and are not part of the block.

Acceptance:

```bash
test "$(grep -c '^| 18' middleware/results/dev-loop/a11-1185/causes.md)" -eq 12
grep -q '^| sweep-scroll |.*A11-1185: ' middleware/docs/rules.md
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_nvda_rules.py'
```
