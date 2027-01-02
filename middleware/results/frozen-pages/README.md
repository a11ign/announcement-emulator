**Every figure here is a DEVELOPMENT figure on SEEN pages (rounds 2, 3 and 4), never the production figure.** A fresh held-out round is the production figure.

# Frozen pages: how much of the miss is the live page changing (A11-630)

Each development page was saved once, and the same bytes were served to the fleet and to Foresay. On such a copy, what differs between the two cannot be the web moving.

## The answer

**With fleet records a few hours old, the live page changing is about 1 of the 13 points that separate the figure from 100%. With records 9 to 23 hours old it is 8 to 28 points.**

The same 52 pages, compared on both sides (Chromium 160 / 159):

| pages | fleet record's age at the live read | live | frozen | points of the live gap to 100% that the copy removes |
|---|---|---|---|---|
| all 52 | mixed | 76.9% / 77.2% | 87.2% / 89.8% | 10.3 of 23.1 / 12.6 of 22.8 |
| 21 of round 4 | about 3 hours | 86.6% / 87.4% | 87.9% / 88.2% | 1.3 of 13.4 / 0.8 of 12.6 |
| 15 of round 3 | about 9 hours | 64.9% / 64.6% | 92.5% / 92.4% | 27.6 of 35.1 / 27.8 of 35.4 |
| 16 of round 2 | about 23 hours | 72.1% / 71.9% | 80.3% / 89.8% | 8.2 of 27.9 / 17.9 of 28.1 |

The rounds are different pages, so the rows do not measure one page ageing, and round 2 (older) lost less than round 3. Round 2's 80.3% on Chromium 160 is mostly one page, `timeanddate.com/worldclock` (200 units, a class only that build has).

About 12 points are left on round 4's pages when the page cannot change. On all 60 frozen pages compared, the figure is **86.4% / 88.6%, below the 90% bar**.

"The copy" is not only "the same moment". It also lacks whatever was not recorded (see "What a copy lacks"), so it is a figure about the copies.

## The figures

| Chromium build | side | pages compared | figure | with `fleet-differs` | the fleet agrees with itself |
|---|---|---|---|---|---|
| 160.0.8195.19 | frozen | 60 | **86.4%** (8176 of 9462) | 85.2% (8411 of 9876) | **95.8%** (9462 of 9876) |
| 160.0.8195.19 | live | 54 | 77.1% (6091 of 7904) | 73.5% (6632 of 9017) | 87.7% (7904 of 9017) |
| 159.0.8154.6 | frozen | 60 | **88.6%** (8381 of 9462) | 87.3% (8618 of 9876) | **95.8%** (9462 of 9876) |
| 159.0.8154.6 | live | 54 | 77.3% (6112 of 7904) | 73.8% (6682 of 9059) | 87.3% (7904 of 9059) |

The two sides' figures above are over different page sets; the first table's are over the same pages. Every number is in [`figures.json`](figures.json); [`bars.txt`](bars.txt) and [`causes.txt`](causes.txt) are `round2_records.py`'s own output for both sides.

**The fleet still differs from itself on a copy:** 414 units, 133 of them `businessinsider.com`, then `nps.gov/findapark` 72, `hud.gov` 33, `doi.gov` 26, `marksandspencer.com` 21 and `northwestern.edu` 20. A copy does not make a script-driven page say the same thing twice.

## The classes left on frozen pages

Units of 9462, in the order of Chromium 160's reading. Classes under 6 units are in `figures.json`.

| class | 160: units, share | 159: units, share | pages | its largest pages (160) | share on live pages (160) |
|---|---|---|---|---|---|
| `unexplained, stops` | 320, 3.4% | 323, 3.4% | 38 | ocw.mit.edu/search 104, bu.edu 49 | 2.6% |
| `no counterpart, stops` | 242, 2.6% | 241, 2.5% | 26 | classes.berkeley.edu 67, marksandspencer.com 49, jsfiddle.net 25 | 3.9% |
| `chromium build, links` | 213, 2.3% | under 6 | 4 | timeanddate.com/worldclock 200 | 0.4% |
| past the end of the predicted walk, the test finished | 180, 1.9% | 181, 1.9% | 6 | trello.com's consent dialog 98, thesaurus.com 34, dictionary.com 28 | 0.5% |
| `no counterpart, headings` | 130, 1.4% | 130, 1.4% | 8 | salon.com 61, vitacost.com 40 | 1.1% |
| `no counterpart, links` | 55, 0.6% | 55, 0.6% | 6 | crates.io/search 27, news.ycombinator.com 15 | 5.3% |
| `unexplained, headings` | 24, 0.3% | 24, 0.3% | 16 | northwestern.edu 4, jsfiddle.net 4 | 1.6% |
| `unexplained, formFields` | 20, 0.2% | 11, 0.1% | 5 | house.gov 7, northwestern.edu 5 | 0.3% |
| `no counterpart, formFields` | 16, 0.2% | 12, 0.1% | 4 | house.gov 7, northwestern.edu 5 | 0.9% |
| `chromium build, stops` | 14, 0.1% | 15, 0.2% | 9 | northwestern.edu 5 | 0.7% |
| `unexplained, links` | 9, 0.1% | 15, 0.2% | 6 | northwestern.edu 3 | 2.8% |
| `no counterpart, typed` | 6, 0.1% | 6, 0.1% | 1 | tablesgenerator.com 6 | 0.1% |
| `prompt, graphics` | 6, 0.1% | 6, 0.1% | 6 | one unit each | under 6 units |
| `unexplained, landmarks` | 6, 0.1% | 6, 0.1% | 5 | slashdot.org 2 | 0.2% |

**Live classes that all but vanish on a copy** (live share to frozen share, 160): `no counterpart, links` 5.3% to 0.6%, `unexplained, links` 2.8% to 0.1%, `unexplained, headings` 1.6% to 0.3%, `chromium build, stops` 0.7% to 0.1%. The `graphics` and `lists` classes (live 0.3% each) have no 6-unit row left, apart from `prompt, graphics`. On live pages these are mostly the page changing, so a fix should not be judged by them there.

**What stays:** the two `stops` classes and `no counterpart, headings`. They are there on a page that cannot change, so they are Foresay's, the fleet's page state, or the copy itself. This ticket does not say which.

`past the end of the predicted walk` is larger on frozen pages partly because more of it is counted there: trello.com's consent dialog was dismissed in one live capture, which put its stops outside the live figure, and open in both frozen captures. On `thesaurus.com` and `dictionary.com` Foresay predicts almost none of the Tab walk on either side.

## Pages not compared

Of 85 development pages, 65 pass the gate and 60 compare. Of the 65, one has no fleet reading (`regex101.com`, below), three are in another page state (the consent banner was dismissed for the fleet and open for Foresay: `barnesandnoble.com`, `bostonglobe.com`, `kcl.ac.uk`) and one is not comparable (`cornell.edu`: another title).

The 20 the gate dropped, before the capture:

| page | round | why |
|---|---|---|
| `https://www.tutorialspoint.com/` | 4 | more than 20% from the live load: headings 151, live 874; links 268, live 2389 |
| `https://www.staples.com/` | 4 | more than 20% from the live load: headings 16, live 250; links 395, live 1158 |
| `https://www.mapquest.com/` | 4 | the title is '', live 'Official MapQuest - Maps, Driving Directions, Live Traffic' |
| `https://www.tcd.ie/courses/` | 2 | more than 20% from the live load: headings 6, live 248; links 270, live 431 |
| `https://www.booking.com/` | 2 | more than 20% from the live load: headings 3, live 269; links 1, live 315 |
| `https://www.aljazeera.com/` | 2 | more than 20% from the live load: headings 69, live 114; links 139, live 214 |
| `https://www.xe.com/currencyconverter/` | 2 | the title is '', live 'Currency Converter - Currency Exchange / Xe' |
| `https://www.healthcare.gov/` | 3 | more than 20% from the live load: headings 8, live 14; links 63, live 130 |
| `https://www.edx.org/` | 3 | the title is 'Something went wrong.', live 'edX / Online Courses, Certificates & Degrees from Leading Institutions / edX' |
| `https://www.sydney.edu.au/` | 3 | more than 20% from the live load: links 64, live 50 |
| `https://www.ucas.com/` | 3 | more than 20% from the live load: headings 32, live 200; links 191, live 299 |
| `https://www.costco.com/` | 3 | more than 20% from the live load: headings 18, live 259; links 163, live 947 |
| `https://www.target.com/` | 3 | more than 20% from the live load: headings 8, live 35; links 85, live 141 |
| `https://www.zappos.com/` | 3 | more than 20% from the live load: headings 4, live 19; links 71, live 404 |
| `https://www.nbcnews.com/` | 3 | more than 20% from the live load: links 331, live 555 |
| `https://techcrunch.com/` | 3 | more than 20% from the live load: headings 96, live 336; links 307, live 958 |
| `https://www.craigslist.org/` | 3 | more than 20% from the live load: headings 22, live 0; links 393, live 269 |
| `https://www.diffchecker.com/` | 3 | the title is '', live 'Compare text and find differences online or offline - Diffchecker' |
| `https://stackoverflow.com/questions` | 3 | the live load failed: the page answered 403 |
| `https://www.worldtimebuddy.com/` | 3 | more than 20% from the live load: headings 3, live 238; links 25, live 671 |

## A gap the gate did not see

`regex101.com` passed the gate, and its copy does not hold: its script sends the window to the live site when the host name is an IP address. The first fleet capture landed there and failed, so the measure reads the page as `no fleet reading` and it is in **no frozen figure**. The second capture is in the committed records, and may be of the live page. The gate could not see it, because the live page the copy reached matches itself.

The gate is left as it was frozen for this measurement. `frozen_pages.sh gate` now also drops a page whose copy sends the window to another host (`frozen_record.mjs` refuses every other host while it loads a copy), so run again it keeps 64 of these pages. All 65 copies were loaded twice that way after the capture: `regex101.com` alone left, both times.

## What a copy lacks

- **Only what was recorded.** A request the page makes later, or with another address, is a 404: advertising, analytics, live data. The gate checks the title and the heading and link counts, not the rest.
- **No video.** A browser fetches video in parts, and parts are not served. 10 of the 65 pages had such requests; at most 11 of 9462 units are misses that name the player's error.
- **The clock still runs.** `Math.random` is seeded; the date is not (`set-clock` starts it at the snapshot's instant, A11-754).
- **A page's clock can follow the fleet's capture** (A11-765). `frozen_pages.py set-clock-from-records <snapshots dir> <serve.json> <records dir>` writes as each snapshot's `clock` the earliest `capturedAt` among the fleet's `capture-host-<port>-*.json` records of that page (its port from `serve.json`), so a page that shows a date relative to today is read by Foresay on the day the fleet read it. A snapshot with no record is named and left as it was; a record whose `capturedAt` is not an instant fails the command naming the file, with nothing written. Bodies and every other key stay. It sits beside `set-clock`, which gives every page one instant.
- **Timers of a second or more can be stopped** (A11-764). `frozen_pages.py set-timers <snapshots dir> frozen` writes `timers` into each snapshot's `index.json`, as `set-clock` writes `clock`, and the server then puts a script first in each HTML page's head: a `setTimeout` or `setInterval` with a delay of 1,000 ms or more is accepted and never runs, so a carousel never turns and a late reveal never shows, the same for the fleet's Edge and for Foresay's Chromium. Shorter timers run. `live` turns it off. A running server reads the setting when it starts, and a rebuilt snapshot (`build`) has none until `set-timers` is run again. A page that clears an anti-flicker style or a splash on a timer of a second or more stays hidden: the fidelity gate counts titles, headings and links, so read the pages raw. The records already committed were captured without it, so they are scored only against pages served without it.
- **The AnyClip player is not served** (A11-769). A request to `anyclip.com` or a subdomain is answered with an empty 204, the answer a consent script gets (`VIDEO_PLAYERS` in `frozen_pages.py`; consent-management hosts are blocked the same way, `CONSENT_MANAGEMENT`, A11-727). The snapshot holds no media for the player, so it opened video.js's "Playback error" modal on a race with its ad waterfall: on `dictionary.com` (18120) the modal trapped one pass's Tab walk at 146 stops and not the other's, 52. The fleet and Foresay read the one server, so both see the page without the player. `page-024` loads it too. Another player is a new entry in the list.
- **No Osano consent banner** (A11-872). `osano.com` is one of the `CONSENT_MANAGEMENT` hosts. The fleet's worker 0.26.0 dismissed that banner with its own first Escape and Foresay did not, so the two sides read different pages ([`../dev-loop/a11-872`](../dev-loop/a11-872/README.md)). Records captured before this block are of the page with its script.
- **The host name is an IP address**, which a script can see (regex101 does).
- **One Foresay reading per side and build**, on Linux only. A "spread" in `bars.txt` compares the two fleet captures.

## Method

Fixed, with the pages in [`frozen-pages.json`](frozen-pages.json), before the first fleet capture of these pages (the freeze commit is named under "The run").

- **Pages.** Round 4's 28 pages the fleet captured, first (ticket Decisions), then the 57 pages of rounds 2 and 3. Each was saved once as a Playwright HAR (1008 x 729, `load`, then network quiet for at most 30 s, scrolled to the bottom and back, 5 s) with the Chromium of Playwright 1.66.0.
- **Served.** `frozen_pages.py` turns each HAR into a directory of response bodies and serves one page on one port of the agents host's LAN address. The page's own origin is served at the root and another host's files under `/__o/<host>`; redirects are resolved; only `Content-Type` is kept of the origin's headers; every answer is `no-store`; anything not recorded is a 404. The server's own `Content-Security-Policy` stops the page fetching anything outside the snapshot. It does not stop a script sending the window elsewhere (see "A gap the gate did not see").
- **The fidelity gate.** A page is kept when the snapshot's load has the live load's title, and heading and link counts within 20% of it. The dropped pages are listed below.
- **The fleet.** `fleet capture submit --boxes ready --passes 2 --steps 600 --probe typing,dialog`, the rounds' own settings: two captures of each page, on two boxes. Nothing on a box was changed.
- **Foresay.** The corpus project in both Chromium builds (160.0.8195.19 with Playwright 1.66.0, 159.0.8154.6 with 1.65.2), DevTools tree, Linux, one reading each, with one package built by A11-627's harness at commit `213afd1` (merged since; `middleware/runtime` is the same on `main`).
- **The live side** is the same pages at their live addresses, read by the same package in the same session, against the records their rounds committed.
- **The measure** is unchanged: `measure_round.sh`, `round.py report`, `round2_records.py bars` and `causes`.

## Pages served in one state

Some pages draw different content from one capture to the next (A11-813, 2026-12-22), and self-agreement counts the difference against the screen reader. `ONE_STATE_PAGES` in `frozen_pages.py` lists the ones with a fix under which four passes of one release agreed, on each of two releases (the two releases still read a page differently from each other):

- **homedepot.com** is served without its homepage script. On a scroll that script replaces the products the server sent with tiles of its own, so a capture read one set or the other. The page served now holds the server's products and lacks the tiles.
- **justice.gov and vitacost.com** have their timers of a second or more frozen (A11-764), so their carousels do not turn.

A reading of these three taken before the server was updated is not comparable with one taken after. That includes the fleet records committed for this round, which `dev_loop.sh` scores against: for these three pages they are stale until the development set is captured again (A11-813 step 5). `set-timers` does not reach the two pages listed with their own timers mode. Two other pages also differed and are not listed, because no fix was found: walmart.com (which promo tiles are present; freezing its timers did not stop it) and abc.net.au/news (which images are present).

### Pages the workers lost on every capture (A11-838, 2026-12-22)

Five development pages gave no whole capture in one or both of two jobs on worker 0.26.0: the frozen-page mode job `fj-20261222T111137Z-195a1c` and the ordinary one `fj-20261222T130235Z-32be47`. All five are repaired in the copy, through `ONE_STATE_PAGES`, so the workers and Foresay read the same page.

| page | cause | repair | what is not there any more |
|---|---|---|---|
| 18115 `businessinsider.com` | a callback that is not ready arms another one-second interval of itself on every tick, so the live intervals grow without end (348,846 after 17 s, measured locally) and the renderer passes the worker's 2048 MB limit | `max_intervals_per_callback`: a callback has at most 8 live intervals | intervals past the eighth of one callback, one the page shares on purpose included |
| 18129 `fda.gov` recalls | focus on the search field sends a request for the table's rows that was never recorded; DataTables reports the 404 in an `alert` | `answers`: the request gets the ten rows of the page's own table | nothing. Once redrawn, the cells have no `class` or `headers` attribute, and a search, a filter or another page of the table shows the same ten rows |
| 18143 `euronews.com` | Ad-Shield, in two parts that each open a `confirm`: a loader inside the document, and the script beside it, recorded from `fit.antiquesbid.com`. With only the first left out, both captures of `fj-20261222T170918Z-1bbc03` still met the dialog | `removed_inline_scripts` for the loader, `unserved_scripts` for the recorded script | the two scripts. The headings (113), links (455) and text length are the same with and without the second one in a local Chromium, where the `confirm` does not open either way |
| 18149 `regex101.com` | two things in the page's bundle: a host guard sends the window to the live site when the host name is an IP address, and once the walk has typed in the expression the page asks before a reload (a `beforeunload` dialog, both passes of `fj-20261222T155459Z-01c1dc`, about 295 s in) | `script_edits`: that branch of the guard returns, as it does for the site's own host, and the reload handler does nothing | the redirect, and the browser's question before a reload with unsaved text. The page's own "Unsaved Changes" dialog is still there. The copy has the live load's title, headings (10) and links (15) |
| 18116 `bostonglobe.com` | two things. The "Subscribe Now" button opens `subscribe.bostonglobe.com` on any key, so the Tab that should move past it sent the window to the live site. And in frozen-page mode only, two `blob:` worker scripts never report as finished, so the worker's wait for a quiet network runs to its limit (`idle.waitedMs` 20097, `timedOut: true`), and the capture passes 520 s | `script_edits`: the button opens the site on a press, no longer on any key. Nothing for the second cause, which is the worker's: in ordinary mode the captures end at 474 s and 476 s, about 45 s inside the limit | the jump on any key. The button is still there, and Enter, Space and a click still press it |

A repair that no longer finds what it names (a page recorded again without the script, the table or the text) stops the server as it starts, naming the page.

**The repaired copies on the fleet** (2026-12-22, worker 0.26.0, NVDA 2026.3.2, ordinary mode, two passes a page, no dialog in any whole capture):

| page | job | units, both captures the same | whole captures ended at | largest process |
|---|---|---|---|---|
| 18115 | `fj-20261222T170918Z-1bbc03` | 301 of 301 | 434 s, 434 s | 203 MB |
| 18129 | `fj-20261222T170918Z-1bbc03` | 182 of 182 | 323 s, 336 s | 203 MB |
| 18143 | `fj-20261222T172604Z-01dd00` | 310 of 310 | 453 s, 456 s | 209 MB |
| 18149 | `fj-20261222T170918Z-1bbc03` | 201 of 201 | 444 s, 441 s | 220 MB |
| 18116 | `fj-20261222T181838Z-342763` | 301 of 301 | 474 s, 476 s | 304 MB |

The five pages add 1,295 units. They were captured from servers of the ticket's own: the shared server serves a repair once it is moved to a `main` that holds it.

**Two whole captures that agree can still hold another page.** 18116 was first counted from `fj-20261222T130235Z-32be47`, whose captures were whole and agreed on 301 of 301 units. In both, the last 28 of the 150 Tab stops were the privacy banner of the live `subscribe.bostonglobe.com`: the worker's `focusEventLog` mark has that address as the walk's end. The figures above are from the repaired copy, whose walk ends on the page.

**Why frozen-page mode held 18115's memory down:** not by blocking outside requests. Both of its captures there record `blocked.count: 0`. The mode also applies the worker's own limit of 8 live intervals for each callback (A11-700), which ordinary mode does not. With the same limit in the copy, a local Chromium's largest renderer peaked at 171 MB, against 732 MB without it in the same 40 s.

### The check before a page joins (A11-838)

`frozen_join.py` refuses a copy the fleet would lose, with the reason. A page joins only when it passes both stages.

| refused | local stage (`gate` runs it) | fleet stage (`join`, after `collect`) |
|---|---|---|
| opens a dialog | on load, on scroll, on a Tab stop, on typing in a field, or on a reload after typing | the worker ended the capture for one, or could not watch for them |
| memory | a renderer above 1200 MB (1500 until [A11-940](../dev-loop/a11-940/step-2.md): the corpus walk ends a tab there) | a process above 1500 MB, or a capture ended for its memory |
| leaves its own address | its window goes to any other document | the page was not the one asked for, or the Tab walk ended elsewhere |
| cannot finish | the load, or a walk of 150 Tab stops, has not ended after 120 s | the 520 s limit was passed, or a whole capture ended after 500 s |
| cannot be read | the page or its memory could not be read | fewer than two captures, or any other failure |

- **Why two stages:** 18143's `confirm` never opened in a local Chromium. Only the fleet stage refuses it.
- **Why 500 s:** a page that ends in the last 20 s is lost to a small change in a worker release. 18116 went from about 443 s to 475 s in three days.
- **What it does not refuse:** a page that opens another window (a popup), and one that rewrites its own address without loading another document.
- **Cost:** the local stage takes about a minute a page, one page for each job of `$ATOMAUT_BUDGET_JOBS`. It reads memory from `/proc`, so it runs on Linux only.
- **On the captures of `fj-20261222T130235Z-32be47`,** the fleet stage refuses the five pages above, each for its own cause, and lets the other 60 join. It lets all five repaired copies join.
- **Pages already in the set stay in it** until it is gated again.

### Should the development set be captured in frozen-page mode?

**Not yet.** The two jobs above hold the same 65 pages, two passes each, on the same worker.

| | frozen-page mode | ordinary mode |
|---|---|---|
| pages with two whole captures | 62 | 61 |
| self-agreement on the 60 pages whole in both | 99.82% (12254 of 12276) | 99.60% (12317 of 12367) |
| headings / landmarks / form fields, all pages compared | 99.91% / 99.71% / 99.88% | 99.45% / 97.26% / 99.24% |
| graphics / links / lists / Tab stops, all pages compared | 99.25% / 99.83% / 99.66% / 99.91% | 99.12% / 99.65% / 98.30% / 99.94% |
| median end of a whole capture | 296 s | 320 s |
| lost in this mode alone | 18116 | 18115, 18149 |

- **The gain in agreement is mostly one page.** `noaa.gov` (18157) holds 33 of ordinary mode's 50 differing units. Without it the two modes are within 0.1 point.
- **The pages only ordinary mode lost are repaired in the copy,** and 18116 would be lost by the switch until the worker stops counting `blob:` requests.
- **Foresay would read a different page.** The worker's mode holds `Date` at 2026-12-01 until `load`, seeds `Math.random` and `crypto` itself, and blocks other hosts. The served copy has its own clock and its own seed. The mode does change what some pages say: `utexas.edu` gives 130 units in it and 230 in ordinary mode, `walmart.com` 130 and 81. Foresay would need the same clock, seeds and blocking first, or those differences would count as its misses.

Look again when the worker's wait leaves `blob:` requests out and Foresay can read with the mode's clock and seeds.

## The shared server

The development pages are served by one **user service on the agents host**, `announcement-emulator-frozen-pages.service`, from port 18100. The fleet's quick checks and gates and Foresay's measure tickets read it, so no run owns its lifetime (A11-722). The block **18100-18299 is reserved to it**: it serves 84 pages of its own home today, to 18183. It also serves every home that `results/dev-loop/rounds.txt` names with `snapshots=`, each at the ports that home's `serve.json` records (A11-1059). A home it cannot serve (no folder, no `serve.json`, a `serve.json` that records other pages or ports, a port that is held) is named in its log, does not stop the others, and is tried again every 30 s. Its own home is refused the same way where its `serve.json` records other ports; `service-install`, run by hand, sets that record aside (as `serve.json.ports`) and serves the ports it is given. The server reads each snapshot once, as it starts: after `set-clock`, `set-timers` or a rebuild of a home it serves, `systemctl --user restart announcement-emulator-frozen-pages`, or readings go on borrowing what it read before.
- **Does every development page answer?** `sh middleware/agreement/frozen_pages.sh check-pages` asks for each once: exit 0 where all do, 1 where one does not (named), 2 where it cannot tell which to ask.

- **A run reads it: runs never start or stop it.** `frozen_pages.sh serve-start`, `serve-stop` and `record` (which deletes the served snapshots) exit 3 with a message while the service runs. `dev_loop.sh` and `unexplained_split.sh` use it as it is.
- **Is it up?** `sh middleware/agreement/frozen_pages.sh serving` exits 0 when it is, or `curl` a page's port (`<address>:18100`). If it is down, look: `systemctl --user status announcement-emulator-frozen-pages` and `journalctl --user -u announcement-emulator-frozen-pages`. It restarts itself within 5 s of a crash or a kill. **Never `serve-start` it.** To install it again: `sh middleware/agreement/frozen_pages.sh service-install <address> 18100`.
- **A different page set** is served on the ticket's own `FROZEN_HOME` and ports, never 18100-18299: `FROZEN_HOME=<a home of the ticket's own>`, `record` there, then `serve-start --own <address> <port from 18300>`, and `serve-stop --own` when done. `--own` refuses the shared home and the reserved block, with or without the service running. Pick a block nobody else serves (the exam's is 18300 on). `gate` writes the ports it was served on into the pages file, so a pages file made from an own server names ports from 18300, not the shared server's. A pass of `dev_loop.sh` reads the shared service as it runs from `main`: a change to the server's own code is measured with `--own` or after `service-install` moves the service.
- **It moves to `main` by itself (A11-941).** `announcement-emulator-frozen-pages-follow.service` runs `follow_service.py` from the service's clone after every firing of control's `a11ign-fleet-cli-follow.timer` (every 15 minutes), through a drop-in on that unit (`OnSuccess=` and `OnFailure=`). It restarts the server only where a file the server loaded (`server.files` in `serve.json`) or the unit template differs at `origin/main` (`rounds.txt` is among them; the new commit's own code reads it and says which homes must answer again, so a commit may change its form (A11-1271); after the restart every one of those it served before must answer, else it goes back); for any other commit it moves the clone and restarts nothing. It moves only while the service is not stopped by hand (to record its snapshots again, say), no fleet job is queued or running, no box is leased, nothing holds the reading lock and the service has answered no request for 5 minutes; an answer it cannot read counts as in use. A move that waits keeps the clone where it was. Before it stops anything it builds every page's answers with the new code. A server that does not come up is put back on the commit before, and that target is not tried again until `main` moves. A fleet job submitted during the few seconds of a move can reach a stopped server: that capture fails in its job.
- **Is it waiting?** `journalctl --user -u announcement-emulator-frozen-pages-follow` shows one line at each firing (`frozen-pages: waiting since <time> to move <from> to <to>: <what is in use>`), and `~/.local/state/a11ign/frozen-pages-follow.json` holds the same facts. The unit shows as failed after 24 hours of waiting, or after a failed move; it never moves by force.
- **Installing it:** `service-install <address> 18100`, by hand, once, while nothing reads the server. It installs the service, the follower and the drop-in; where control's unit is not on the host it says that nothing will update the server. The clone is `~/.local/share/a11ign/frozen-pages-service/announcement-emulator`, detached at `origin/main`. The address is in `~/.config/a11ign/announcement-emulator-frozen-pages.env` on the host, never in this repository. `service-uninstall` removes all three units' files and keeps the clone and the home.

## What served a page (A11-941)

`frozen_pages.py` decides at serve time what a page gets, so the server records it: `serve.json` has the `server`'s commit and loaded files and, for each page, `served`, a hash of what it answers to every recorded request; `<home>/served-log.jsonl` has a line at each start and clean stop. `collect` writes into the job's note (and so into the round's `fleet-job.json`) what served each capture, `unknown` where the page's hash changed within 5 minutes of it; the records stay as the box wrote them. Each reading writes `served.json` beside `times.json`, and is not kept where it changed during the reading. Rounds committed before this have no identity and are compared as before. A round's two sides that differ are named in its tables: see [`../dev-loop/README.md`](../dev-loop/README.md#a-page-served-by-different-code-a11-941).

## The run

- **Freeze:** commit `c7a2512` (the tool, `frozen-pages.json`, the Method above), 2026-12-15 22:18:18Z, before the first fleet capture of these pages. `frozen-pages.json` here is that commit's, unchanged.
- **Fleet:** job `fj-20261215T222440Z-07ba72` (22:24Z to 23:47Z), 65 pages twice, 129 of 130 captures done. Edge 156.0.4314.42, Windows 26300.9711, NVDA 2026.1.1, capture protocol 24.
- **Foresay:** live pages 22:18Z to 22:39Z, frozen pages 23:55Z to 00:09Z (64 pages: `regex101.com`'s copy was not read, its page being in no figure).
- **Committed here:** `frozen-pages.json` (the 65, with `capture-host` for the server's address), `fleet-job.json`, `fleet-records.tar.gz` and its `.sha256` (the two records of each of the 65 pages), `bars.txt`, `causes.txt`, `figures.json`. **Not committed:** the snapshots, HARs and Foresay reports (third parties' pages and speech; ADR 0047). They are under `~/.local/share/a11ign/frozen-pages` on the agents host.

To run it again, from the repository's root (`<address>` is the agents host's LAN address; `FROZEN_HOME` is a home of your own, since the shared one is the service's):

```sh
export FROZEN_HOME=~/.local/share/a11ign/<your ticket>-frozen-pages
DEV_LOOP_HOME=$FROZEN_HOME middleware/agreement/dev_loop.sh $FROZEN_HOME/live-pass --full "<why>"      # one pass of A11-627's loop: it builds the package and makes a project for each Chromium build. Its pages are live ones, so it serves nothing and needs no server or serve.json (it reads or serves frozen pages only for a pages file naming capture-host)
python3 middleware/agreement/frozen_pages.py dev $FROZEN_HOME/dev-pages.json middleware/results/agreement-round-4 middleware/results/agreement-round-2 middleware/results/agreement-round-3 --captured-only agreement-round-4
middleware/agreement/frozen_pages.sh record $FROZEN_HOME/dev-pages.json      # a FROZEN_HOME of your own: it refuses the shared one (see "The shared server")
middleware/agreement/frozen_pages.sh serve-start --own <address> <port from 18300>
middleware/agreement/frozen_pages.sh gate $FROZEN_HOME/dev-pages.json middleware/results/frozen-pages/frozen-pages.json
python3 -c 'import json, sys; print(json.dumps([p["url"] for p in json.load(open(sys.argv[1]))["sample"]]))' $FROZEN_HOME/frozen-pages-real.json > $FROZEN_HOME/fleet-urls.json
fleet capture submit --pages $FROZEN_HOME/fleet-urls.json --boxes ready --passes 2 --steps 600 --probe typing,dialog --label A11-630      # then wait for the job it names
middleware/agreement/frozen_pages.sh collect <job ID>
middleware/agreement/frozen_pages.sh join middleware/results/frozen-pages/frozen-pages.json      # exits 1 naming each page that should not join: take it out, or repair its copy and capture it again
middleware/agreement/frozen_pages.sh read frozen
middleware/agreement/frozen_pages.sh read live middleware/results/frozen-pages/frozen-pages.json
middleware/agreement/frozen_pages.sh score middleware/results/frozen-pages/frozen-pages.json middleware/results/frozen-pages
middleware/agreement/frozen_pages.sh serve-stop --own
```

**To read the frozen pages again after a fix** (A11-627): build with `dev_loop.sh` as above, then `serve-start --own` (or use the shared server, for the development pages it serves), `read frozen` and `score`. No new fleet capture is needed while the snapshots, `records` and the live reading are on the host; a new `record` makes other bytes, which these records do not describe. `dev_loop.sh` does not read this set itself: that is not wired here.
