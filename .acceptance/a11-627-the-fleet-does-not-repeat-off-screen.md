# A11-627: the fleet does not repeat off screen on a smooth-scrolling page

The development loop's notes record how often the fleet's two captures disagree about `off screen`, that the class is parked, what the fleet's sfgate banner was, and the next pass's class.

Acceptance:
```bash
grep -q "^## The fleet does not repeat \`off screen\` on a smooth-scrolling page" middleware/results/dev-loop/README.md
grep -q "they disagree on | 31 of 66 | 0 of 110 |" middleware/results/dev-loop/README.md
grep -q "^\*\*Next pass: \`no counterpart, stops\`" middleware/results/dev-loop/README.md
```
