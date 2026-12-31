# A11-1185: why Foresay's lists differ at seven pages

Records the cause, or what is known of it, for each place the ticket lists. No code changes.

The readings that give the counts need the agents host and are not part of the block.

Acceptance:

```bash
test -s middleware/results/dev-loop/a11-1185/causes.md
grep -c '^| 18' middleware/results/dev-loop/a11-1185/causes.md
```
