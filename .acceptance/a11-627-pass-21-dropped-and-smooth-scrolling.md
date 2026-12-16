# A11-627: pass 21 dropped, and off screen under smooth scrolling tried on dev

The development loop's notes record pass 21 (a rule the keep rule dropped) and the test of the owner's smooth-scrolling rule on the development pages, with what was found of the consent banner the owner named apart.

Acceptance:
```bash
grep -q "^## Pass 21: off screen for what no scroll can reach" middleware/results/dev-loop/README.md
grep -q "^## Off screen and smooth scrolling: the rule tried on dev" middleware/results/dev-loop/README.md
grep -q "^| 21 | .*Dropped" middleware/results/dev-loop/README.md
```
