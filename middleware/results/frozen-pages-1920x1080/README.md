**Every figure here is a DEVELOPMENT figure on SEEN pages (rounds 2, 3 and 4), never the production figure.** A fresh held-out round is the production figure.

# The development set at the fleet's 1920x1080 window (A11-644)

The 65 frozen pages of A11-630, the same saved bytes, were captured again on the fleet after it moved to a maximised 1920x1080 window at 100% scaling (A11-643), and Foresay read them at the viewport each page's records say. The old captures stay in [`../frozen-pages`](../frozen-pages), untouched, for comparison.

## The answer

**At the fleet's new window, Foresay agrees with the fleet on 96.2% of the units in Chromium 160 and 95.6% in Chromium 159.** Before, on the same pages at the old 1008 x 729 window, the loop's last reading (pass 23) was 93.4% and 93.2%.

| Chromium build | window | reading | pages compared | figure | the fleet agrees with itself |
|---|---|---|---|---|---|
| 160.0.8195.19 | 1920x1080 (this folder) | one reading, `dev_loop.sh`, pass `a11-644` | 61 | **96.2%** (8891 of 9246) | 97.5% (9246 of 9484) |
| 160.0.8195.19 | 1008 x 729 | dev-loop pass 23 | 60 | 93.4% (8846 of 9475) | not read again |
| 160.0.8195.19 | 1008 x 729 | A11-630's first reading | 60 | 86.4% (8176 of 9462) | 95.8% (9462 of 9876) |
| 159.0.8154.6 | 1920x1080 (this folder) | one reading, pass `a11-644` | 61 | **95.6%** (8839 of 9246) | 97.5% (9246 of 9484) |
| 159.0.8154.6 | 1008 x 729 | dev-loop pass 23 | 60 | 93.2% (8832 of 9475) | not read again |
| 159.0.8154.6 | 1008 x 729 | A11-630's first reading | 60 | 88.6% (8381 of 9462) | 95.8% (9462 of 9876) |

Read the new row as a **new baseline**, not as a fix: it is one reading of each build, with no mean of two, and what changed is the window, the fleet's records (a new capture at protocol 25, not 24) and one more page compared. It does not say that Foresay got better. It says what the loop now steers at. The figure the owner's bars are read on counts the 238 units the fleet's two captures disagree on too: 94.6% (160) and 94.1% (159). The second fleet capture alone gives 96.1% and 95.6% (`bars.txt`). Every number is in [`figures.json`](figures.json); [`bars.txt`](bars.txt) and [`causes.txt`](causes.txt) are `round2_records.py`'s own output.

## What moved

The classes over 1.5% went from two to one. Counted in Chromium 160, in units:

| class | 1008 x 729 (pass 23) | 1920x1080 |
|---|---|---|
| `unexplained, stops` | 290 | 153 |
| `no counterpart, stops` | 180 | 25 |
| all misses | 629 | 355 |

By kind, from dev-loop pass 23's "What is left, and why" table (the old numbers are the units of the kind named there, the new ones are the whole class on that page, so a new number can only be at or above its kind's):

| what | class | 1008 x 729 (pass 23) | 1920x1080 |
|---|---|---|---|
| ocw.mit.edu's open panels | `unexplained, stops` | 104 | 15 |
| classes.berkeley.edu's open panels | `no counterpart, stops` | 65 | 0 |
| trello.com's skip link | `no counterpart, stops` | 17 | 0 |
| the dictionary.com and thesaurus.com dialog | `unexplained, stops` | 85 | 90 |

The window is the likely reason for the first three: a page laid out at 1920 wide shows other panels and menus, and the fleet's probes leave other ones open. **That is read off these counts and not proved:** no page was read at both windows by the same capture, and the old fleet records are a different capture (protocol 24, not 25). The dialog on dictionary.com and thesaurus.com does not depend on the window: it is still the largest part of what is left.

## The records, checked before they were scored

Two fleet jobs, both labelled A11-644, on the ten boxes that answer (workers 6, 7, 8, 9, 10, 12, 13, 14, 15 and 16), with A11-630's settings (`--passes 2 --steps 600 --probe typing,dialog`). [`fleet-job.json`](fleet-job.json) names both.

- `fj-20261217T081434Z-331513`: all 65 pages, two passes: 118 captures. 12 failed, 9 of them on a11y-worker-12 (a leaked renderer, the box was freed), the others by a hard timeout or by the page.
- `fj-20261217T094057Z-0336de`: only the 10 pages with a failed pass (not regex101), both passes asked and only the 9 missing pairs kept. The first job's records for those 9 pairs are replaced, and `fleet-job.json` lists the first job without them.
- **127 of the 130 records captured.** Three did not and are scored as `no fleet reading`: both passes of `regex101.com`, as in A11-630 (its script sends the window to the live site when the host is an address), and the second pass of `businessinsider.com`, which hit the 520 s hard timeout on two boxes, so it has one record.

Every one of the 127 reads `windowSize` 1920x1080, `devicePixelRatio` 1, capture protocol 25, `provisionRevision` `315c65dadba52eda`, worker code `f5c4730476e28f22` and Edge 156.0.4314.42 (one reads `displayMode` `unknown`). The viewport (`innerWidth` x `innerHeight`):

| viewport | records | pages |
|---|---|---|
| 1920 x 1009 | 102 | the fleet's viewport (control#170) |
| 1912 x 948 | 19 | 15 pages, such as netlify.com, house.gov, voanews.com, vox.com, archives.gov |
| 1896 x 988 | 4 | trello.com, nps.gov (find a park), canada.ca (taxes), catalog.data.gov |
| 1904 x 1041 | 2 | bostonglobe.com, census.gov |

A page's size is the page's: voanews.com, vox.com and archives.gov give 1912 x 948 on both passes, on different boxes. These records are not wrong. They are why the harness reads the viewport from each page's own records (`agreement/capture_viewport.py`) and sets it before the page is opened, and does not fix one: a fixed 1920 x 1009 would have laid 25 of the 127 records' pages out at another size than the fleet had. Foresay's own default, 1920 x 1009, is used for a page with no recorded viewport (none here).

## How it was read

- **Package and builds.** The built package of this branch, installed in a project for each build (Chromium 160.0.8195.19 with Playwright 1.66.0, 159.0.8154.6 with 1.65.2), as `dev_loop.sh` does for every pass. One reading of each, 4 workers, 25 min 41 s for both, no process killed at the memory cap, under `agent-org budget run --name=a11-644-reading`.
- **A check that could fail.** In the installed project, a test that prints `innerWidth x innerHeight` under the corpus project read 1920 x 1009 through Foresay and 1280 x 720 through the plain config (no middleware). The real corpus spec, given one page with `viewport` 1912 x 948 and one without, read 1912 x 948 and 1920 x 1009.
- **The loop.** `results/dev-loop/rounds.txt` now lists this folder as the primary set. `../frozen-pages` is not read by the loop: the same URLs in two rounds would give duplicate test titles.

## The classes left

`unexplained, stops` is 153 units (1.7%) in both builds: dictionary.com 45 and thesaurus.com 45 (the consent dialog Foresay's frozen copy opens and the fleet's page had closed: [`../dev-loop/pass-a11-664.md`](../dev-loop/pass-a11-664.md); the label-repeat stop quoted in `causes.txt` is gao.gov's, not theirs), marksandspencer.com 19, ocw.mit.edu's search page 15, then pages with 6 or fewer. `no counterpart, stops` is 25 (0.3%), `chromium build, stops` is 5 on 160 and 53 on 159 (utexas.edu 50 of them). The full table is in [`bars.txt`](bars.txt) and the causes in [`causes.txt`](causes.txt). They have not been looked at one by one, and no fix is made here.

## Limits

- **One reading of each build.** The spread between two fleet captures is 0.0 points (`bars.txt`). A second Foresay reading of the same package was not made.
- **The live side was not read.** A11-630 also read the same pages at their live addresses, against records of 1008 x 729 windows. That comparison would put Foresay at one window and the fleet at another, so it was not made again.
- **The same snapshots.** A page that asks for other resources at 1920 wide (a `srcset`, a script that measures the window) gets a 404 from the snapshot, on the fleet and on Foresay alike. What a copy lacks is in `../frozen-pages/README.md`.
- **61 pages compared, not 60.** The page set is the same 65; one more page has a fleet reading that can be compared at the new capture (which one was not looked for), so the units are 9246 against 9475.
- **The production figure is not here.** `supported-versions.json` and the agreement table in the README are still the production exam's, measured at the old window. A new exam at 1920 x 1009 is separate work.

To read again, from the repository's root, with the snapshots under `$FROZEN_HOME` (`~/.local/share/a11ign/frozen-pages`) and the server's address in `serve.json`:

```sh
FROZEN_RECORDS_DIR=$FROZEN_HOME/records-1920x1080 middleware/agreement/frozen_pages.sh collect <fleet job ID>   # a job's records
middleware/agreement/dev_loop.sh <out dir> --pass <name> --primary-only                                            # reads and scores this folder's records
```

## A known departure from the live page: no consent banner (A11-727)

The frozen-pages server answers a request for a known consent-management script with an empty `204`, whether or not the snapshot recorded it, so no pass shows a consent banner and the Tab walk covers the page itself. Whether a banner was up when a walk began was a race with its script, and a banner traps focus. The list is `CONSENT_MANAGEMENT` in `middleware/agreement/frozen_pages.py`: hosts of OneTrust, Cookiebot, TrustArc, Didomi, Quantcast Choice (InMobi Choice) and Usercentrics, and OneTrust's own script names for copies served from a page's own origin.

The fleet and Foresay read the same server, so both see no banner. Records and figures made before this change was served include banners on these pages, so a figure from before and one from after are not comparable on them. A consent-management platform that is not in the list still shows its banner: extend the list, in that one place.


A11-669 captured these pages again on the steadier fleet: [`../frozen-pages-1920x1080-steady`](../frozen-pages-1920x1080-steady/README.md) is the folder `dev-loop/rounds.txt` read next, until A11-833 captured them once more ([`../frozen-pages-1920x1080-nvda-2026-3-2`](../frozen-pages-1920x1080-nvda-2026-3-2/README.md)). This folder stays as A11-644 left it.

## The clock (A11-754)

Two of the saved pages (house.gov and census.gov) work out what they show from the browser's date, so a reading made on another day saw other items than the fleet's. Each snapshot now carries a `clock` in its `index.json`, and the server puts a script ahead of the shim that makes `Date` start at that instant and then run at real speed (a page that animates on `Date` keeps moving).

The snapshots this set is read from have the clock **`2026-12-17T08:17:54.865Z`**: the first `capturedAt` among this folder's fleet records. Every record falls on 17 December in UTC, and in every time zone from UTC-8 to UTC+14 too, so Foresay sees the date the fleet saw, and the committed records stay valid. It was set with:

    python3 middleware/agreement/frozen_pages.py set-clock ~/.local/share/a11ign/frozen-pages/snapshots 2026-12-17T08:17:54.865Z

`set-clock` changes no body file. A new recording of the set (`frozen_pages.sh record`) takes each page's own recording time as its clock unless `build` or `build-all` is given `--clock <ISO>`. A snapshot with no `clock` is served as before.
