# A11-998: `clickable` before a heading, a link or a landmark

Development figures on seen pages (ADR 0047). Counts and short quotes only.

**All 7 units agree on both builds.** Four had a rule missing (18663), two had stale records (18114, 18157), and one was already settled (18686).

**The ticket's title and Problem had the two sides the wrong way round** (its Decisions entry of 2026-12-26 says so): Foresay said `clickable` and the stored captures did not.

## The units

| page, unit | cause, the same on 159.0.8154.6 and 160.0.8195.19 | what was done |
|---|---|---|
| 18663 `headings` 17, `headings` 31, `links` 30, `links` 53 | the listener arrives with a scroll, after NVDA's buffer is built (below) | a rule in `keep_read_actions` |
| 18114 `landmarks` 0 | stored record: both rebuilt captures say `clickable` | record replaced |
| 18157 `links` 52 | stored record: both rebuilt captures say `clickable` | record replaced |
| 18686 `links` 0 | stored record, replaced by [A11-992](../a11-992/) after `owner-11` | nothing: captured as a control, and it stays |

For 18114 and 18157, that the old records came from a buffer built while the page loaded is an inference from [A11-930](../a11-930/) and A11-992: the old captures do not say when NVDA built it.

## 18663

The four units are inside two product carousels. The page starts a carousel, and adds its listeners, only when its section comes into view (`IntersectionObserver`). The corpus walk scrolls the page down while it loads (`scrollThrough`, A11-761), so Foresay's page has the listeners from its first loaded tree, which is scrolled. Its tree before that, read while loading, has both boxes off the screen and no listener on them. A plain load at 1920x960 left both carousels unstarted.

NVDA on the boxes says no `clickable` there in the old captures or in the new ones (two boxes, buffer rebuilt after the load). NVDA reads a node's actions only as it renders it (`fillVBuf` in `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp`, tag `release-2026.3.2`, read again here), and no event its handler takes is one for an added listener. That Chromium on Windows sends none is [A11-883](../a11-883/)'s reading, not read again. When the boxes' page starts a carousel, if it does, was not observed.

`keep_read_actions` kept nothing of a tree read while loading (A11-909). It now also keeps what that tree said of a node that was below the window there, where the next tree is of the page scrolled down to it. A node in the window, above it, beside the page or not reached by the scroll is heard as before. Tests: [`../../../runtime/test_a11_998_clickable.py`](../../../runtime/test_a11_998_clickable.py).

## The captures

`--passes 2 --steps 600 --probe typing,dialog`, label A11-998, NVDA 2026.3.2, Edge 156.0.4314.42, Windows 26300.9711, worker code `e0750baae1d7c498`. Job `fj-20261226T125219Z-2a8c9c`, 8 of 8 done, on `a11y-worker-6`, `-7`, `-11` and `-13`, behind a one-pass job on the same boxes to wake their displays (`fj-20261226T125218Z-3a5a0a`). 18663 and 18686 were served on spare ports and renamed; every capture's served hash is its home's.

`recapture_verdict.py`, unchanged, with `owner-11`'s readings of both builds (the same verdicts from each):

| page | verdict | units | unsettled | settled differences |
|---|---|---|---|---|
| 18114 | **replace** (strictly `varies`) | 328 | 7 (`field` 1, `typed` 6) | 1 (a landmark: `clickable`) |
| 18157 | **replace** | 168 | 0 | 2 (a link: `clickable`; one Tab stop) |
| 18663 | **replace** | 243 | 0 | 1 (one Tab stop) |
| 18686 (control) | stays | 321 | 0 | 0 |

The replaced records are on the agents host, named by SHA-256 in each round's `host-records.json`.

## Before and after

BEFORE is `owner-11`'s units against the records it was scored with. AFTER is `dev_loop.sh --only 18114,18157,18663,18686` on this branch. Agreed of units in the figure, the same on both builds:

| page | before | after |
|---|---|---|
| 18114 | 319 of 321 | 320 of 321 |
| 18157 | 133 of 135 | 166 of 168 |
| 18663 | 232 of 236 | 243 of 243 |
| 18686 | 314 of 318 | 318 of 321 |

The BEFORE column is from `owner-11`'s `units.jsonl`. `only-pages.txt` prints a BEFORE with fewer units in the figure (168, 97, 137 and 173), which was not looked into.

The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss and have the same units in the figure.

The misses that are left are not among the seven, and each has no counterpart: 18114 `formFields` 1, 18157 `links` 50 and one graphic, 18686 `headings` 44 and `links` 89 and 90. `owner-11` has all of them as misses but the graphic, which `only-pages.txt` counts before and after.

## Not checked

The rule was read on these four pages and the guard pages only. No full pass was made, so what it does to other pages is not known. A listener that reaches a tree only after the scrolled one, or after the page has scrolled back, is still heard.
