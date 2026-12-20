---
"@a11ign/foresay": patch
---

The sample suite's corpus walk scrolls the page down and back before the load is swept, so a page that keeps its lower part out of its accessibility tree until it is scrolled near is read in one state on every run. The measuring walk only; the shipped package does not change.
