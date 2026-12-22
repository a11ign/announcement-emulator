# The units set aside (A11-833)

Of 27349 units the fleet said on the pages both sides read, 1290 are in no figure, the same in both builds. `set_aside.py check` puts each in exactly one of these. Development pages, SEEN: no figure here is a production figure.

| pattern | units | pages | of all units | baseline's units | whose the fix is |
|---|---|---|---|---|---|
| The consent banner was gone for the fleet and open for Foresay | 677 | 3 | 2.5% | 596 | workers (not established) |
| The consent banner was open for the fleet and gone for Foresay | 276 | 1 | 1.0% | 287 | page snapshots (not established) |
| The fleet's two captures were told different things | 254 | 24 | 0.9% | 109 | page snapshots (not established) |
| Foresay's test did not finish its walk of the page | 44 | 4 | 0.2% | 43 | Foresay (not established) |
| The fleet's graphics sweep ran out of time going forward (stops `budget`, `deadline`) | 33 | 1 | 0.1% | 0 | workers (not established) |
| The fleet's graphics sweep ran out of time in both directions (stop `deadline`) | 6 | 1 | 0.0% | 64 | workers (not established) |

The baseline's units are on Chromium 160. It also had 8901 units (48 pages) set aside for a menu the fleet left open, which is now 0. Its unfinished sweeps held 2145 units in all, where they hold 39 now: links 1552, headings 285, form fields 149, graphics 64, landmarks 50, lists 45.

"Not established" means the likeliest owner is named and not proved.

## The consent banner was gone for the fleet and open for Foresay

The worker's own mark says the banner was open when the page had settled (`dialogAtStart`, `open: true`, in the first capture of all three pages), and its reading then starts on a page without it. What closed it on that first load is not in the record. One clue points at the worker: on a later load of 18663, in the same capture, the banner closes 0.3 s after it opened and the record gives a key press as the trigger. Foresay's browser never closes it, so the two sides read different pages.

Pages: 18628, 18660, 18663.

**2026-12-22 (A11-872), cause proven:** the worker's own first Escape dismissed Osano's non-modal banner. The pages are served without it and captured again: [the write-up](../dev-loop/a11-872/README.md).

Raw examples (first capture):

| page | list | index | record | the fleet's phrase |
|---|---|---|---|---|
| 18628 | form fields | 3 | `capture-host-18628-9078c39f.f1.json` | `Cookie Preferences, button` |
| 18660 | form fields | 0 | `capture-host-18660-b27f5a6b.f1.json` | `Message from company, frame, clickable, Hi. Need any help?, button` |
| 18663 | stops | 2 | `capture-host-18663-dae357a5.f1.json` | `Search, button, focused, collapsed, 1 of 1` |

At 18663's stop Foresay has the same button as `2 of 4`. 550 of the 677 units would agree as they stand (160).

## The consent banner was open for the fleet and gone for Foresay

One page. The fleet's Tab walk reaches `ACCEPT ALL`; Foresay's browser shows no consent choice on the same saved copy. Why the copy opens the banner for one browser and not the other was not looked into.

Pages: 18116.

**2026-12-22 (A11-872), cause proven:** the saved copy had sent the fleet's window to the live site, whose banner this was (repaired by A11-838). The page is captured again: [the write-up](../dev-loop/a11-872/README.md).

Raw examples (first capture):

| page | list | index | record | the fleet's phrase |
|---|---|---|---|---|
| 18116 | stops | 125 | `capture-host-18116-d90ca448.f1.json` | `ACCEPT ALL, button, focused` |
| 18116 | headings | 24 | the same | `TOP PLACES TO WORK, heading, level 4` |

Foresay has no counterpart for either; the stop itself counts under the unfinished walk below, and is shown for the banner. 202 of the 276 units would agree as they stand (160).

## The fleet's two captures were told different things

The two captures disagree on the unit, so it has no single fleet truth. Four pages hold 189 of the 254: 18634 (91), 18630 (37), 18157 (33) and 18608 (28). On 18634 the two link lists hold 86 and 93 links, on 18630 46 and 40: the page itself was different between the passes. Why is open.

Pages: 18103, 18104, 18107, 18109, 18117, 18139, 18150, 18157, 18507, 18509, 18511, 18516, 18521, 18535, 18537, 18606, 18608, 18630, 18633, 18634, 18685, 18686, 18689, 18712.

## Foresay's test did not finish its walk of the page

The Tab walk or the typing of Foresay's reading test ended early, so the fleet's units after that point have nothing to be compared with: 18116 (27), 18515 (9), 18105 (7), 18506 (1). The test reported an error on each of the four. The same test errors were there in the baseline reading.

Pages: 18105, 18116, 18506, 18515.

## The fleet's graphics sweep ran out of time going forward (stops `budget`, `deadline`)

Channel graphics, one page. The first capture stopped on the clock after 25 round trips forward; the second made 55 in 15 s and ended on its step budget.

Pages: 18144.

## The fleet's graphics sweep ran out of time in both directions (stop `deadline`)

Channel graphics, one page. The sweep had 4 s left in the first capture and under 1 s in the second.

Pages: 18657.
