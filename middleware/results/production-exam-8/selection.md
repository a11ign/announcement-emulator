# How the 60 pages were chosen (A11-1031)

Counts and addresses only (ADR 0047). `selection.json` has the 60 (the first 44 are the exam, the next 16 the reserves, in order) and `selection-frozen.json` the same pages at their copies' placeholder address.
No Foresay reading was made of these pages.

| stage | pages |
|---|---|
| candidates (`candidates.json`, 120 in each of 5 categories) | 600 |
| answered the same twice from the agents host | 406 |
| DOM test and final-address rule, `--quota 24 --most 120` | 115 (217 kept under a final address other than the one nominated, 43 dropped for a redirect to another host or page) |
| frozen gate, on the copies with timers stopped | 91 kept, 24 dropped |
| login check (password field) | 0 dropped; 2 could not be loaded for the check and were left to the gate, as the rule says |
| page check, live and copy | 1 dropped (a consent wall on the live page) |
| first 60 in turn by category | 60: exam gov/education/commerce/news 9 each, app-like 8; reserves app-like 4, gov, education, commerce, news 3 each |

* **Looked at:** a screenshot of each of the 60 copies at 1920x1009. No page was dropped for what it showed. Several show a cookie banner or a pop-up; some are partly empty (images, fonts or a map not in the copy).
* **One reserve is not the site it is named for.** The recording of `http://www.long-mcquade.com/` got the web server's placeholder page, and the copy is faithful to that recording, so the gate kept it (the DOM test, earlier, had read the real page). The rule gives no
  reason to drop it, and it stays reserve number 4 (position 48 of 60).
* **Not committed:** the pages' titles, and any reason that quoted a page or the server's address (`production_exam.py unquoted`). The unchanged files are on the host.
