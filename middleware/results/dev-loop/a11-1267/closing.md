# A11-1267: a carousel stands on the same slide for Foresay as for NVDA with `scrollAsNvda` on

18170 with the option on: 70 of 77 places before, 77 of 77 after, in both builds (pass `a11-1267-change3`). By default 76 of 77, before and after.

## What differed

**The place in the page's script.** `…/_next/static/chunks/60642.c0f9f68ecbb669a0.js`, the carousel's `handleScroll` (about character 50,900 of the file's one line): a `scroll` of the strip that the carousel's own 4 s timer did not make calls `handlePause`, which clears the timer for good. The strip loops over 7 cards and keeps four in the document. So the slide the lists meet depends on how often the timer turned before the first such `scroll`, and on how many followed. Cards are numbered 0 to 6.

| | Box | Foresay before (`a11-1230-s2-check3`, Chromium 160) |
|---|---|---|
| First `scroll` of the strip the timer did not make | About 22.7 s (scored capture), 25.74 s (capture with a timeline): NVDA's caret in the read-through, after the timer's turns | 3.2 to 3.45 s: `strip.scrollBy` of the corpus walk's own `readThrough` (`tests/corpus/read-through.ts`), 1800 px at once |
| Moves of the strip by the read-through | Three, two cards each | One |
| First card when the lists begin | 4 | 6 |

Three things of Foresay's made it:

1. The read-through of a live walk was not live: its scrolls were held and sent in one list after it (A11-1199). NVDA scrolls at each caret move (`browseMode.py` `_set_selection`, `:1973`) and reads the next line from the buffer as that scroll left it. rules.md `sweep-scroll`.
2. The corpus walk stopped the carousel by itself before any caret came to it.
3. With 1 and 2 mended the page read 69 of 77. A page held for a walk is read only after a scroll of it (`cdp.py` `_due`), so a turn of the timer while the walk waited for a line's age reached no tree. The read-through went on over cards the page had turned past (pass `a11-1267-change2`: no tree between 19.0 and 24.9 s of the second load, over the timer's turns).

Each is mended for every page: the read-through scrolls as it reads; a paced walk that moved a strip ahead of the lists loads the page once more for the reading; and at the end of a line's wait a held page that has told of a change is read. Nothing asks whether something is a carousel.

## Commands that print the evidence

```sh
foresay-server fetch a11-1267-base > base.tar.gz        # only-pages.txt: the units, page by page, option on and off
foresay-server fetch a11-1267-change3 > change3.tar.gz
foresay-server recording a11-1267-change2 18170 160.0.8195.19 > r.tar.gz    # the trees and asked-scrolled events with their ages
```

The captures of the box are `fj-20261230T085759Z-096915` (with a page timeline, `fleet-records/a11-1156`) and the scored one. No recapture is needed.

## Two things to know when reading a later loss

- The default reading of 18170 is right by coincidence: Foresay's own move of the strip ahead of the lists lands it on card 4, as the box's five turns and three moves do.
- A recording made with the option on before this change does not replay its walk, as after A11-1199. A replay takes up a page's own change during a line wait one line later than the run did.

## Readings

18 pages (`a11-1267-*`), places agreed, Chromium 160 / 159.

| Pass | 18 pages, option off | 18 pages, option on | 18170 on |
|---|---|---|---|
| base | 4144/4173 / 4145/4173 | 4153/4173 / 4153/4173 | 70/77 / 70/77 |
| change1 (91a26e7f) | 4145/4173 / 4145/4173 | 4153/4173 / 4153/4173 | 70/77 / 70/77 |
| change2 (04473480) | 4144/4173 / 4145/4173 | 4151/4173 / 4153/4173 | 69/77 / 69/77 |
| change3 (fc80eaf2) | 4145/4173 / 4145/4173 | 4159/4173 / 4160/4173 | 77/77 / 77/77 |
| change4 (492c45d6) | 4145/4173 / 4146/4173 | 4158/4173 / 4161/4173 | 77/77 / 77/77 |

| Page, option on | base 160 / 159 | change4 160 / 159 |
|---|---|---|
| 18170 | 70/77 / 70/77 | 77/77 / 77/77 |
| 18521 | 159/159 / 159/159 | 159/159 / 159/159 |
| 18114 | 327/328 / 327/328 | 327/328 / 327/328 |
| 18519 | 323/323 / 323/323 | 323/323 / 323/323 |
| 18602 | 207/207 / 207/207 | 207/207 / 207/207 |
| 18627 | 204/205 / 204/205 | 204/205 / 204/205 |
| 18516 | 126/126 / 126/126 | 124/126 / 126/126 |

18104 (149 or 150 of 150) and 18634 (one place either way) move between passes with the option off too.

All 129 pages (`a11-1267-all`, the commit of change4), places agreed of 28005:

| Chromium | option off | option on |
|---|---|---|
| 160 | 27963 | 27985 |
| 159 | 27964 | 27986 |

No page scores lower with the option on than off. 18170 is 77 of 77, and 18516 is 126 of 126 in this reading. Against `batch-jan1b` (an older `main`, `3bb39d6459`) two pages lose a place, neither by this change: 18114 by default, which reads the same on the base `60885b6c`; and 18511, which moves by one between readings with the default lists (225 or 226 of 227).
