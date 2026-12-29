# A rule behind every miss that is left after owner-15

`middleware/results/dev-loop/a11-1111/causes.md` gives each of the 54 units no other ticket covers one of four verdicts, lists the 20 others with their ticket, and gives each rule Foresay has wrong its expected gain and a proposed ticket. No product or reading code changes; the only code added is `check_causes.py`, the script of the block below.

The block runs `check_causes.py`, which reads pass owner-15's `miss-groups.json`, so it runs on the agents host. It fails if one of the 74 units is missing or listed twice, if a verdict is not one of the four, or if a `Foresay's rule wrong` row has no source with a line number.

Acceptance:

```bash
python3 -I middleware/results/dev-loop/a11-1111/check_causes.py
```
