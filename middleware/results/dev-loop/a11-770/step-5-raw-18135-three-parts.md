# A11-770: 18135's feed items, the three parts read raw (the Owner's 21:55 Decision, item 1)

Counts, ports and kinds only (ADR 0047). Rows: `out-a770-3a/units/units.jsonl` (build 160), port 18135; the fleet's records `capture-host-18135-search-ebd40d07.f1/.f2`; the served snapshot's script; the frozen-pages service, read live.

## What the rows show (confirms the Decision)

11 `Tab` stops of the feed's articles per reading-build; `fleet_agrees` is true on every one. Each differs in three parts at once: the role word (`document` for the fleet, `article` for Foresay), the set size (`N of 30` against `N of 20`) and the fleet's trailing embedded-object mark. The 8 other misses are 5 check-box labels cut at another length and 3 `off screen`.

## Part (b), the set size: not a walk difference that a general rule can remove

The page is an infinite feed (a scroll listener, not an observer of the feed's end): it holds 10 results at load and gains 10 more on a scroll near the bottom, without end. Read live from the frozen-pages service with the corpus walk's own scroll pass: 10 results at load, 20 after the pass (2 steps), 20 after 2.5 s more. Run as the worker's own `scrollPass` is written (`screenreader-worker` `src/frozen-page.ts`: a step of 0.9 of the window, a wait for 100 ms without a request in flight, at most 300 ms, stop at the bottom when the height did not change since the step before): also 20 after 2 steps, twice. Waiting for the network after each step in the corpus walk's pass (tried, not kept): also 20. Scrolling on without that stop reads 20, 30, 40 and more at steps 2, 4 and 7: the count is where a scroll loop happens to stop, because a result list's height is read before its render (heights `2653, 2653, 4676, 4676, 6698` for counts `10, 20, 20, 30, 30`).

The fleet's record points to where its 30 came from (an inference, not read from a scroll record: the record holds none): its `links` and `formFields` sweeps ended at their deadline (`complete: false, stop: deadline`), that is, NVDA moved through the page until the time ran out, and a move of NVDA's through a page brings its element into view, which for this page loads the next results. Foresay's sweeps run on trees and do not scroll the browser. So the 30 is how far the fleet's sweeps got in their time, and no scroll rule of the walk gives it: a walk that scrolled further would read 40 or more. This is the page's state at the fleet's time, in the sense of the ticket's stop rule, not a difference of the walk.

## Parts (a) and (c)

The stand-in gives an `<article>` node `xml-roles: article` (`emu/standin.py` `XML_ROLES`, reconstructed: chrome.automation does not give the author's role) and Chromium's own role for it, a document, is what the fleet speaks on a focused article, with `read only` and the embedded-object mark. A change of the role word and the mark moves no unit while the set size differs (`N of 20` against `N of 30`), so it is not made: the keep rule needs a rise and the Decision says the three go together.

## What this leaves

The 11 article units a build stay (about 0.11 point of the combined figure), named page state of the fleet's capture: sent to the fleet ticket with 18135's other fleet page state (`writer-request.json`). The 5 truncated check-box labels and the 3 `off screen` stops are not read here (the labels follow the window's width: the Decision names them as page-side truncation).
