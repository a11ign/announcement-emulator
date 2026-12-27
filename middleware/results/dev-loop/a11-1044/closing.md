# A11-1044: links that NVDA hides, and links the boxes' walk does not meet

Every figure here is a DEVELOPMENT figure on SEEN pages (exam 8, A11-1031, whose published figure does not change), never the production figure. Counts, ports and causes only.

## Units

| Page, unit | Whose | Cause, with file and line | Before → after |
|---|---|---|---|
| 19069 `links` 92, 93, 94 | Foresay | NVDA hides a focusable node whose `xml-roles` has the word `presentation` (`GeckoVBufBackend_t::fillVBuf`, `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp:709-712`); Foresay never set the flag (`emu/standin.py` `Builder.fill`) and never had the words for a link (`runtime/node_facts.py` `XML_ROLE_NODES`) | missed → agree, both builds |
| 19069 `graphics` 10, 11 | Foresay | the same: a hidden link is not said round its graphic | missed → agree, both builds |
| 19107 `links` 80 | Foresay, fixed before this ticket | a link to the top that the page does not draw took a step of the walk. A11-1018 (`runtime/sweeper.py:87` `NOT_DRAWN_BY`, `with_top_links_shown`), merged after exam 8's commit | agrees on `main` and on the branch |
| 19112 `links` 82 | Foresay, fixed before this ticket | the same | agrees on `main` and on the branch |
| 19115 `links` 37 | the page's timing; Foresay approximates it | LEFT, see below | missed → missed, both builds |

The A11-1018 cause was checked by replaying the `main` reading's recordings of 19107 and 19112 with `NOT_DRAWN_BY` emptied: both builds then differ at link 81 of 19107 and link 83 of 19112, the two units (counted from 1).

## 19115 `links` 37 is left

The walk meets the page's fixed "back to top" link, which the boxes' list does not hold, so it ends one link earlier. At the top neither Chromium's tree nor `topLinks` holds the link; the trees read after a scroll do, at the same place in the window. `runtime/predictor/scrolling.py:302` (`unmet_from_the_top`) counts it as met because an earlier link has already made the walk scroll. No function of NVDA's or Chromium's source was found that decides what the boxes' walk hears here: it follows from when the page's own script shows the link. By the ticket's Decision of 2026-12-27 it gets no rule, and it is written down on A11-1048.

The plan's rule for it (a link to the top that is `visibility: hidden` is not drawn) is not in this change: `topLinks` is empty for the page, so the rule could not act.

## 19070: the page showed a different list

The 12 units are a list of events that the page's own script adds. In every reading the first tree of the page has 876 nodes; the page then grows it to 968 nodes without the events, or to 1050 with them. This is Chromium's tree, before any code this ticket changes.

| Reading | 159 | 160 |
|---|---|---|
| exam 8 (without this change) | events | none |
| `main` at `fa9fdb40` | none | none |
| branch, two readings | events | events |

## Readings

The five pages and the guard pages (18113, 18137, 18179, 18502, 18510, 18609), both builds, on the agents host on 2026-12-27. Exam 8's pages are read from a scratch checkout with `results/production-exam-8 snapshots=production-exam-8` added to `rounds.txt` and the exam's fleet records unpacked (as A11-1040 did); neither is committed.

| Page | `main` at `fa9fdb40`, 160 / 159 | branch at `d25dca6f`, 160 / 159 |
|---|---|---|
| 19069 | 296 / 296 of 301 | 301 / 301 of 301 |
| 19070 | 262 / 263 of 263 | 251 / 250 of 263 (the events list; on 159 also one Tab stop the two NVDA readings disagree on) |
| 19107 | 305 / 305 of 305 | 305 / 305 of 305 |
| 19112 | 306 / 306 of 306 | 306 / 306 of 306 |
| 19115 | 261 / 260 of 262 | 261 / 260 of 262 |

The guard pages gained no miss.

No replay of the last full pass: the rule needs `authorRole` on roles the old recordings do not carry it for, and `node_facts.py` is on the capture side. The next full pass proves the rest.
