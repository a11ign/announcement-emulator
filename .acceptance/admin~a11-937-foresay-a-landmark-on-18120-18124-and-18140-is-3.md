# A11-937, step 1 (part): where 18120's extra line is

A write-up only: `middleware/results/dev-loop/a11-937/closing.md` gains the round that places 18120's last line after the content of the `footer` element, and says what the next run would need. No code changes.

The block checks that the write-up holds the round and its job ID. The records themselves stay on the agents host (ADR 0047).

Acceptance:

```bash
grep -q '^## 18120: where the extra line is' middleware/results/dev-loop/a11-937/closing.md
grep -q 'fj-20261224T201010Z-27c40d' middleware/results/dev-loop/a11-937/closing.md
```
