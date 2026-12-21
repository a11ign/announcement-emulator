# How the 48 pages were chosen (A11-798, step 1)

Counts only; the pages' content stays on the host (ADR 0047). `selection.json` has the 48 (the first 40 are the exam, the next 8 the reserves, in order) and `selection-frozen.json` the same pages at their copies' placeholder address.

| stage | pages |
|---|---|
| candidates (`candidates.json`, 120 in each of 5 categories) | 600 |
| answered the same twice from the agents host, no failure | 424 |
| DOM test and final-address rule, `--quota 24 --most 120` | 120 (225 kept under a final address other than the one nominated, 91 dropped for a redirect to another host or page) |
| recorded, timers stopped, served | 120 |
| frozen gate | 88 kept, 32 dropped (22 more than 20% from the live load, 4 snapshot load failed, 6 empty title) |
| login check (password field) | 1 of 88 |
| page check, live and copy | 3 dropped as walls or not loaded in a run; 85 kept |
| first 48 in turn by category | 48: exam gov/education/commerce/news/app-like 8 each; reserves 2, 2, 2, 1, 1 |

* **The page check was made exact once, before any page was chosen.** Its first run flagged 7 usable pages for a captcha or Turnstile widget frame; the rule now counts a challenge frame only on a page with fewer than ten
  tab stops (`exam_page_check.mjs`, rule.md), and the check was run again on the live pages. Pages whose consent wall showed in only one of the two runs of the live check (the two NBC pages, and Resy) are dropped:
  a page that shows a wall in either run is out.
* **Looked at:** a screenshot of each of the 48 copies at 1920x1009. No page was dropped for what it showed: banners and cookie notices appear on several, none covers the page; a few are partly empty
  (images or fonts not in the copy), which the gate's 20% test allows. Four of the 48 are local stations of one company (NBC Bay Area, DFW, Chicago, Washington): they are four sites, as the rule counts them.
* The server's address is in no committed file.
