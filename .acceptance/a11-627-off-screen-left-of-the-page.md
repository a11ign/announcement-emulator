# A11-627: off screen for what no scroll can reach

The page listener says, as an element takes the focus, whether it is wholly above the page or left of it, or within the page's reach. The runtime says `off screen` for the first though the page was scrolled up or down to it, and not for a link the page showed at once as it took the focus.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_cdp.WhereAFocusedElementIs test_cdp.AskingAgainWhereAnElementIs test_round3_tab_stops.AControlLeftOfThePageOrAboveIt
```
