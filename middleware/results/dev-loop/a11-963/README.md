# A11-963: a mirrored frame's root path (step 1 of 2)

A frame saved from another host asks for its files by a root path, and the saved-pages server answered 404 although it held them. The rule that answers them (`mirrored_root_paths`, `frozen_pages.py`) is in and **no page has it on**, so what is served has not changed: the `served` hash of all 246 pages of the three homes is the same from this branch as from `main` (`eb92c16`).

## How the list was made

`held_404s.py` serves each home of `rounds.txt` on loopback with `frozen_pages.py`'s own handler, loads each page once in a plain Chromium and scrolls (`load_pages.mjs`): 246 pages, none failed to load. [`list.json`](list.json) is what it wrote. Units are those of pass `owner-6`, one build of 27,867.

A load makes no request that only a keyboard walk makes, so the shared server's journal is a second column. It names no port and no Referer: a path's count goes to **every** page that holds that file under a mirrored host with a saved frame, so its counts belong to no one page (the YouTube paths are shared). It covers the `frozen-pages` home only; the passes serve the exam homes themselves.

## The pages whose content would change

A load asked for a held file from a mirrored document, which is what the rule answers:

| port | frame host | 404s in one load | journal (shared) | units in the pass |
|---|---|---|---|---|
| 18102 | www.youtube.com | 4 | 2364 | 187 |
| 18104 | www.youtube.com | 4 | 2364 | 150 |
| 18120 | cdn.dictionary.com | 7 | | 144 |
| 18124 | cdn.thesaurus.com | 7 | | 144 |
| 18155 | www.youtube.com | 4 | 2364 | 161 |
| 18172 | nodeassets.nbcnews.com | 1 | | not in the pass |
| 18182 | data.census.gov | 2 | 871 | 294 |
| 18503 | app.polimorphic.com | 55 | | 315 |
| 18504 | www.youtube.com | 47 | | 237 |
| 18509 | player.vimeo.com | 1 | | 222 |
| 18526 | richmond.scoreyourdeal.com | 10 | | not in the pass |
| 18528 | illini-spirit.pages.dev | 1 | | not in the pass |
| 18538 | player.vimeo.com | 1 | | 165 |
| 18601 | patterns-stg.boston.gov | 4 | | not in the pass |
| 18610 | www.youtube.com | 16 | | not in the pass |
| 18614 | www.youtube.com | 4 | | not in the pass |
| 18629 | www.youtube.com | 12 | | not in the pass |
| 18642 | player.vimeo.com | 1 | | not in the pass |
| 18650 | solve-widget.forethought.ai | 1 | | not in the pass |
| 18652 | cdn.jsdelivr.net | 1 | | not in the pass |
| 18658 | player.vimeo.com | 1 | | not in the pass |
| 18679 | static.wbur.org | 2 | | 360 |
| 18682 | e.infogram.com | 1 | | not in the pass |
| 18684 | www.youtube.com | 4 | | not in the pass |
| 18690 | winston.scoreyourdeal.com | 10 | | not in the pass |
| 18696 | cdn.overleaf.com | 11 | | not in the pass |

**26 pages; 11 are in the pass, with 2,379 of its 27,867 units (8.5%).**

Four more pages hold a file whose path the journal has as a 404, and no load asked for it from a mirrored document, so whether the rule changes them is not known: 18115 (302 units), 18117 (359), 18147 (not in the pass), 18173 (356). With them the list is **30 pages, 14 in the pass, 3,396 units (12.2%)**.

`list.json` also has pages whose only 404s for a held file came from a document that is not mirrored (`referer: root`). The rule does not answer those.

## The second hop

With the rule on, a file it answered is at a root address, so what that file asks for has a Referer that is not under `/__o/` and stays 404. The 26 pages were loaded again with the rule on ([`second-hop.json`](second-hop.json)): **2 such 404s for a held file**, one on 18182 and one on 18503.

## Left to decide

The rule being on does not by itself make a frame work: on 18182 the frame's app also needs its base path told to its router (step 2). Each other page may need a repair of its own, and each switched page needs a new recording. **Whether to repair and recapture the other listed pages is for the Owner to decide.**

## Run it again

```sh
journalctl --user -u announcement-emulator-frozen-pages.service -o cat > <journal>
atomaut budget run --name=a11-963-page-list -- python3 held_404s.py list.json --units <pass>/units/units.jsonl --journal <journal>
atomaut budget run --name=a11-963-second-hop -- python3 held_404s.py second-hop.json --units <pass>/units/units.jsonl --switched list.json
```
