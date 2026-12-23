# How the 56 pages were chosen (A11-908)

Counts only; the pages' content stays on the host (ADR 0047). `selection.json` has the 56 (the first 40 are the exam, the next 16 the reserves, in order) and `selection-frozen.json` the same pages at their copies' placeholder address.
No Foresay reading was made of these pages.

| stage | pages |
|---|---|
| candidates (`candidates.json`, 120 in each of 5 categories) | 600 |
| answered the same twice from the agents host | 422 |
| DOM test and final-address rule, `--quota 24 --most 120` | 120 (193 kept under a final address other than the one nominated, 44 dropped for a redirect to another host or page) |
| frozen gate, on the copies with timers stopped | 95 kept, 25 dropped |
| login check (password field) | 0 dropped |
| page check, live and copy | 0 dropped |
| first 56 in turn by category | 56: exam gov/education/commerce/news/app-like 8 each; reserves 4, 3, 3, 3, 3 |

* **Looked at:** a screenshot of each of the 56 copies at 1920x1009. No page was dropped for what it showed. Several show a cookie banner or notice; some are partly empty (images or fonts not in the copy).
* The server's address is in no committed file: a gate reason that quoted it reads `capture-host` in `selection.json`.
