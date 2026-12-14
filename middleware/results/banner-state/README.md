# The cookie banner: what each side met, and caselaw and Sheffield re-scored with its state held equal (A11-583)

**Not held out.** Both pages are in `agreement/not-held-out.json`: their misses were read before this was measured. Read the numbers as an account of two pages, not as Foresay's agreement.

The rule measured by is in `docs/playwright-middleware-spike.md` ("The cookie banner"): a page is compared only when the banner's state is the same on both sides; otherwise it is left out of the figure and the units that differ are listed as `page state`.

## What was read, on 2026-12-14

Round one's fleet records were to be the oracle of this re-score. They were never committed (no `<page>.f<k>.json` in any commit of any branch) and no copy is left: round one's plan captured from the control plane, and no `.f1.json` or `.f2.json` is on any path of it (up since 2026-08-15, searched read-only); on the agents host the only files of round one's names are this re-score's own. So both sides were read again, and what round one did commit is used below ("Round one's misses"). The new fleet capture is the oracle of this re-score by the ticket's decision ([A11-583](https://linear.app/a11ign/issue/A11-583/fixmiddleware-predict-the-page-as-an-nvda-user-meets-its-cookie-banner), "Decisions (Owner (Claude, delegated by the chairman), 2026-12-14)"); a re-score against round one's records is not required.

- **Fleet:** job `fj-20261214T185227Z-1fbced`, the five pages of round one that have cookie controls, two captures each, probes `typing,dialog`, 600 steps; `a11y-worker-8`, `-9`, `-10` and `-12`, Windows 26300.9711, Edge 156.0.4314.42, NVDA 2026.1.1.
- **Passive:** Chromium 156.0.8078.4 (Playwright 1.64.1) and 153.0.8010.12 (Playwright 1.63.0), Linux x64, the DevTools tree (the extension was removed by A11-229, so there is no extension figure), the runtime at `140b46e` (A11-582's fix in).
- **Two passive walks:** `open` is the corpus walk as it was; `held` is the same walk after a setup test has dismissed the banner and kept the browser's memory of it (`sample-suite/tests/banner/`).
- The re-score's walks are of the two pages alone, two runs each.

## Where the fleet's records are kept

The ten records are third-party pages' speech and this repository is public, so they are not committed (as in round one). They are kept, so that they are not lost as round one's were:

- in the fleet job service's store on the control plane (`/var/lib/a11y-fleet-jobs/fj-20261214T185227Z-1fbced/results`). The service's code removes no job's results, and on 2026-12-14 the store held 35 jobs back to 2026-10-25;
- in a second copy on the agents host, under the workers' account: `~/.local/share/a11ign/fleet-records/fj-20261214T185227Z-1fbced/`.

Those are two machines and no off-site backup. To get the records back under the names `measure.py` reads, from `middleware/`, into a directory outside the repository (run on 2026-12-14: ten records, and the eight tables here came out byte for byte):

```bash
here=$PWD/results/banner-state; job=fj-20261214T185227Z-1fbced; d=$(mktemp -d)
mkdir -p "$d/.fleet-jobs" && cp "$here/fleet-job.json" "$d/.fleet-jobs/$job.json"
python3 agreement/capture_fleet.py collect "$d" "$job"
(cd "$d" && sha256sum -c "$here/fleet-records.sha256")
```

`fleet-records.sha256` says whether a copy is the one the figures were read from. The passive reports are not kept: they can be made again, the pages permitting.

## What the fleet does with a banner

Each worker launches Edge with a persistent profile, and a capture neither clears cookies nor touches a banner, so a box meets whatever it last kept (`screenreader-worker` `src/browsers.ts`, `src/browser-profile.ts`). The state differs by page and by day:

| page | fleet, both captures | passive, `open` | passive, `held` |
|---|---|---|---|
| caselaw.nationalarchives.gov.uk/search?query= | **open** | open | dismissed |
| sheffield.ac.uk/postgraduate/taught/courses/2027 | **dismissed** | open, a modal | dismissed |
| www.mygov.scot/scottish-child-payment | open | open | dismissed |
| tfl.gov.uk/plan-a-journey/ | open | open | dismissed |
| www.nidirect.gov.uk/…/mot-and-vehicle-testing | capture 1 is not of the page; capture 2 open | see below | dismissed |

These are the states of this day. Round one's caselaw state is not shown by anything committed (below). So neither walk alone matches the fleet on both pages: caselaw is compared by the `open` walk and Sheffield by the `held` one, and each other walk is `other page state`.

## The re-score

Every unit of the first fleet capture against the first passive run, and in brackets the units of the channels that were the same in both captures and both runs (round one's headline rule).

| page | build | banner held equal | banner differing (not a figure: these units are `page state` or set aside) |
|---|---|---|---|
| Sheffield | 156 | 225 / 318 (177 / 182) | 224 / 318 (223 / 231) |
| Sheffield | 153 | 231 / 318 (211 / 217) | 224 / 318 (223 / 231) |
| caselaw | 156 | 121 / 301 (118 / 229) | 118 / 301 (77 / 151) |
| caselaw | 153 | 125 / 301 (125 / 300) | 116 / 301 (76 / 150) |

The bracketed counts are not comparable across a row: a channel that differs between two readings leaves them, and Sheffield's Tab stops, where the banner shows most, differ between the two fleet captures (86 and 83 stops).

`<build>/<open|held>/agreement.txt` and `agreement-second.txt` are `measure.py`'s tables. `<build>/misses.json` lists the first reading's misses: those of the walk whose state is equal, with `measure.py`'s cause, and those of the other walk, as `page state`. A `page state` entry says the two sides' states differed, **not** that the banner caused that unit: `agreedWithStateEqual` is true where the walk with the state equal agrees on the unit, which is the most the banner can be given.

### What the banner cost

The same units, walk against walk. Some are agreed only with the state held equal and some only with it differing (two walks of a page also differ from run to run), so the banner's cost is the difference:

| page | build | agreed only with the state equal | agreed only with it differing | net | net Tab stops |
|---|---|---|---|---|---|
| Sheffield | 156 | 10 | 9 | 1 | 8 |
| Sheffield | 153 | 9 | 2 | 7 | 8 |
| caselaw | 156 | 10 | 7 | 3 | 2 |
| caselaw | 153 | 12 | 3 | 9 | 3 |

On Sheffield the open banner is a modal: the passive walk goes round inside it and agrees with 0 of the fleet's 86 stops; dismissed, it agrees with 8, the first ones among them. On Sheffield 156 the units lost the other way are 7 graphics and 2 form fields. On both pages the banner's effect is real and it is **small**: round one put nine in ten of the extension's held-out misses on these two pages and suspected the banner. Most of what is missed there is missed whichever state the banner is in.

### What is still missed is largely a page the capture changed

The fleet's state-change probe presses collapsed buttons before the Tab walk, and some stay open: caselaw's "Apply filters" (the walk reads "Hide filters, button, expanded") and Sheffield's "About" menu ("About, button, focused, expanded", followed by its links). A passive walk never shows either. On caselaw, a throwaway walk that opened the filter panel first agreed on 95 of the 150 stops against 43; its form fields did not move, being read as the page loads. Round one's committed misses show both patterns. This is not a banner state, the rule here does not cover it, and those misses keep `measure.py`'s cause; it is left for a ticket of its own (A11-583's found-on-path list).

## Round one's misses, held against today's two walks

Round one's `misses.json` keeps the fleet's string of every unit a reading missed, and nothing of the units it agreed on. `agreement/round_one_misses.py` asks of each DevTools Linux miss on these two pages whether today's `corpus` walk (banner open) and today's `banner` walk (dismissed) list that string, word for word, in the same channel. **Not an agreement figure:** it is blind to order and to how often a string is said, and the page has changed since 2026-10-25. The first walk of each pair:

| page | build | round one's misses | fleet's banner in round one | listed by both walks | by the dismissed walk only | by the open walk only | by neither |
|---|---|---|---|---|---|---|---|
| Sheffield | 156 | 320 | **dismissed** | 247 | **10** | 3 | 60 |
| Sheffield | 153 | 320 | **dismissed** | 248 | **9** | 2 | 61 |
| caselaw | 156 | 180 | not shown | 13 | 1 | 0 | 166 |
| caselaw | 153 | 180 | not shown | 13 | 0 | 1 | 166 |

* **Sheffield's state in round one is shown:** the fleet read a "Cookie preferences" region and no choice. So the dismissed walk holds the state equal, and the units only it lists are `page state` in `<build>/round-one.json`: 8 Tab stops (the page's first: "Skip to main content", "Home", ...) and the region itself, with one heading more at 156. Round one labelled them `emulator`. The second pair of walks gives 9 and 8, and none listed by the open walk only, so those 2 or 3 are a walk differing from a walk.
* **Most of Sheffield's "listed by both" is A11-582's fix,** not the banner: 261 of its 320 misses were `conversion: node`.
* **caselaw's state in round one is not shown:** no committed string says it, and a choice may be among the units it agreed on, which are not committed. Nothing there is relabelled. It would change little either way: 166 of 180 are listed by neither walk.

## Does the emulator mispredict the banner itself?

No change to `runtime/`. Where both sides had the banner open, the units naming cookies or consent agreed: caselaw 12 of 13, mygov 17 of 18, TfL 10 of 14 at 156 and 12 of 12 at 153 (the five-page walks, first run). The misses seen were a stop the fleet calls "off screen" on its second time round, a stop past the end of the passive walk, and TfL lists that differ in order or length; none is a wrong name or role for a banner control.

## Also seen

- **caselaw answers first with an empty document** (a bot check, HTTP 202) and loads itself again. `measure.py` took that first load for the page and called it not comparable; it now passes over a blank one.
- **nidirect is not comparable:** an Edge Copilot window took over the fleet's captures. Its banner also differs between passive walks: walked alone, Tab reaches "Accept cookies" and "Reject cookies"; in the five-page runs the browser's own Tab passed them by and met only "Cookie settings", as a collapsed banner would.
- **TfL's corpus test does not finish with the banner dismissed either:** its first text field that counts as visible is off screen. Round one's reading that the cookie dialog blocked it was not the whole of it.
- **The runtime can lose the end of a test's events, or all of them.** In the second two-page `held` run at each build, Sheffield has 62 and 71 Tab stops where the first run has 150, and nothing typed (at 156 the runtime received 62 key events against 158). In three of four five-page `held` runs caselaw recorded nothing at all, though its test passed. The first run of each pair, which the figures above are of, is whole; the `held` `agreement-second.txt` is of the runs that are not. The cause is not established.
- **macOS and Windows runners were not read,** and no page outside round one.
