---
"@a11ign/foresay": patch
---

The list of measured agreement now carries round three's figures for Playwright 1.66.0 (Chromium 160.0.8195.19) and 1.65.1 and 1.65.2 (Chromium 159.0.8154.6), measured on 32 new held-out pages after the fixes of A11-606 to A11-611: DevTools on Linux 57.5% and 56.2%, on macOS 56.1% and 64.3%, where the fleet agrees with itself on 86% to 89%. 14 to 17 of the 32 pages could be compared, so neither the 90% bar nor the 2% class bar nor the 20-page bar is met (`results/agreement-round-3/README.md`). A run on one of these builds prints round three's figure. Round two's figures are kept in the list under `earlier`, which `supported-versions.json` now allows, and `round.py` moves a replaced figure there instead of dropping it. The figures for Chromium 156 and 153 are unchanged.
