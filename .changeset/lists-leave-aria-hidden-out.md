---
"@a11ign/foresay": patch
---

The lists of a page (headings, links, form fields and the rest), and their counts, no longer hold what the page marks `aria-hidden="true"`. Chromium puts such a part back into its accessibility tree once the focus has been among it, and keeps it there, so a list read after a test had Tabbed through held content that NVDA, listing the page it has just loaded, does not have: a table cell could be named by a header that held two hidden menus. What the focus is on is told as before.
