# A11-1283: causes (ports and counts only, ADR 0047)

## 18104, formFields 7 (step 1, mended)

* The page's `load` handler draws a widget, and the widget adds its click listener a few tasks later.
* Foresay read the loaded page once before that (`why` `installed`, `loadComplete`) and once after (`load`, `pageshow`), 50 ms of the page's time apart (recording of `batch-jan2`, build 159.0.8154.6).
* `keep_read_actions` took the first for NVDA's buffer. NVDA builds its buffer after the load's handlers (`source/virtualBuffers/__init__.py:613`).
* Also found: the listener script keeps one waiting note for 20 ms, and a change of the page wrote over the note of the load. On a made page the script sent `installed`, `mutation` and no note of the load.

### Reading, compute server, main fc3e46a7 beside the change

Read twice, at 0186498d and at fe36674e, with the same figures. The commit between them changes the listener script and a test.

| port | units before | units after, each build, `scrollAsNvda` off and on |
|--|--|--|
| 18104 | 149 of 150 | 150 of 150 |
| 18538 | 165 of 165 | 165 of 165 |
| 18141 | 210 of 210 | 210 of 210 |
| 18173 | 363 of 363 | 363 of 363 |
| 18710 | 281 of 281 | 281 of 281 |

The server's standing guards (18113, 18137, 18179, 18502, 18510, 18609) gained no miss.

### Reading, agents host, 19602

19602 is not among the saved pages the server serves. It was read here (`dev_loop.sh --only 19602`, `AE_PAGE_CLOCK=1`, one reading each side), main fc3e46a7 beside 7abdb3be.

| port | units before | units after, each build, `scrollAsNvda` off and on |
|--|--|--|
| 19602 | 175 of 177 | 175 of 177 |

The two `formFields` units that miss are the same on both sides: none was gained or lost. The standing guards, read in the same two passes, gained no miss.

## 18149, stops 85 (step 2)

* The page draws its field in a 14 px fixed-width web font: 8.4 px a letter. Linux's headless shell hints to full by default and rounds that to 8, so the same 46 letters are 368 px here and 386.4 px unhinted, and one more word fitted on the first line.
* A box's Edge places glyphs at fractions of a pixel (`font_platform_data_win.cc`, `setSubpixel(true)`). The corpus reading's browser on Linux now runs with `--font-render-hinting=none`.
* An installed family does not show it: fontconfig's settings for it may hint slightly and keep the fractions. The test's made page uses a web font of its own.

### Reading, main 5d87dc2e beside 4b4e36ce

Compute server, two readings each side, and one of each on the agents host: the same figures in all.

| port | units before | units after, each build, `scrollAsNvda` off and on |
|--|--|--|
| 18149 | 207 of 208 | 208 of 208 |
| 18135 | 278 of 279 | 278 of 279 |
| 18516 | 126 of 126 | 126 of 126 |
| 18120 | 142 of 144 | 142 of 144 (144 of 144 with `scrollAsNvda` on, before and after alike) |
| 18166 | 357 of 358 | 357 of 358 |

The one unit that changed is 18149 stops 85. The server's standing guards (18113, 18137, 18179, 18502, 18510, 18609) gained no miss.

## 18174, links 47, 87, 88 (step 3: the capture cannot settle it, no change)

* The page asks for its advert by two like requests from a script near the end of the body. Its DOM ready handlers then give every link a click listener and the side column's articles a close link, once. An advert that comes after DOM ready gets neither.
* The box's captures have both (6 of 6). Foresay's reading has neither.
* The two things that differ: when the advert's answer reaches the page, and when the parser reaches DOM ready. Nothing in the page orders them.
* Plain loads of the saved page (headless shell 161.0.8219.4, no Foresay, a new browser each load), two sets of 10: the side column's advert was there at DOM ready in 9 and in 6.
* With the page clock not held, so with no file queue, one earlier reading on the agents host had no miss on this page (311 of 311, the ticket's comment of 2 January). The held queue's order is what puts the answer after DOM ready in every reading, and plain loads mostly do the opposite.
* The planned change (give files by the browser's priority, then in the order asked) was not made, by the plan's stop rule. At the moment the advert was asked for, both builds' queues held no script: the two parser-blocking scripts at the end of the body had been asked for ahead by the preload scanner and given already. Priority orders only what is still held, so it had nothing to move. The first answer was given 32 and 12 ms after the ask, and the three links missed all the same.
* Reading of main d12280a8 on the agents host, one pass, both builds, `scrollAsNvda` off and on: 308 of 311 units each, the three misses all in links.
* open: the second of the two like requests is held until the next step (given 928 and 829 ms after the ask), because the file queue takes a second answer of one address in one step for a script asking again (`page-files.ts`, `isAskedAgain`), also where both were asked before either was answered. No miss was shown to come of it: the first answer was already too late, and the plan keeps that rule.

## The other rows

Their causes are in the ticket's plan, and steps 4 and 5 read them.
