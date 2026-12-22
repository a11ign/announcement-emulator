# How the 56 pages were chosen (A11-824)

Counts only; the pages' content stays on the host (ADR 0047). `selection.json` has the 56 (the first 40 are the exam, the next 16 the reserves, in order) and `selection-frozen.json` the same pages at their copies' placeholder address.

| stage | pages |
|---|---|
| candidates (`candidates.json`, 120 in each of 5 categories) | 600 |
| answered the same twice from the agents host | 447 |
| DOM test and final-address rule, `--quota 24 --most 120` | 120 (224 kept under a final address other than the one nominated, 65 dropped for a redirect to another host or page) |
| recorded, timers stopped, served | 120 (117 snapshots set to stopped timers) |
| frozen gate | 100 kept, 20 dropped |
| login check (password field) | 0 |
| page check, live and copy | 2 dropped: `coastal.edu` (the check could not read the live page: its script threw), `goodr.com` (consent wall) |
| first 56 in turn by category | 56: exam gov/education/commerce/news/app-like 8 each; reserves 4, 3, 3, 3, 3 |

* **The DOM step was run twice.** Its first run opened no page (the worktree had no `node_modules`, so Playwright did not load) and took none; the dependencies were installed and it ran again on the same resolved addresses.
* **Looked at:** a screenshot of each of the 56 copies at 1920x1009. No page was dropped for what it showed. Several show a cookie banner or notice; some are partly empty (images or fonts not in the copy); `allentx.gov`'s copy is
  unstyled; `santacruzbicycles.com` shows a region chooser and `thebulwark.com` a newsletter screen over the page. None is a reason to drop a page under the rule.
* The server's address is in no committed file.
