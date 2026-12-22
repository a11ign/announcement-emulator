---
"@a11ign/foresay": patch
---

When a run is given the step plan of a real NVDA capture (`AE_SWEEP_PLANS`, a file of each page's plan; a normal run has none), the sweep is made a second time under that plan and the JSON report's sweep row carries it as `planned`: the lists as version 0.23.11 of the capture worker walked them, each type for the steps its plan gave it. Nothing changes for a run without the file, and the page's own lists are as they were.
