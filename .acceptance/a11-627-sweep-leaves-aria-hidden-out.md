# A11-627: a page's lists leave out what it marks `aria-hidden`

Chromium puts a part marked `aria-hidden` back into its accessibility tree once the focus has been among it. The sweep that lists a page's headings, links and form fields is made from a tree that can be read after a test's Tabs, so it listed what the fleet's NVDA,
on the page it has just loaded, does not have. The lists, their counts, and which trees are one state now leave such parts out. What is said of a focus move is made from the whole tree, as before. No fleet and no NVDA is needed; the one test that runs NVDA
skips itself without it.

Acceptance:
```bash
bash -c 'cd middleware/runtime && python3 -m unittest test_aria_hidden test_axtree test_modal_at_load test_pure'
test -f .changeset/lists-leave-aria-hidden-out.md
```
