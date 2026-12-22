# The Osano pages are served without their banner (A11-872)

Development pages, SEEN: no figure here is a production figure. Counts and ports only (ADR 0047). 2026-12-22.

A11-833 left four pages out of the figure because the fleet and Foresay read them with the consent banner in different states ([`set-aside.md`](../../recapture-nvda-2026-3-2/set-aside.md)). All four are in it now.

## The causes

**18628, 18660, 18663: the fleet's own first Escape closed the banner.** All three load Osano, whose banner is a non-modal dialog that takes focus on load. Worker 0.26.0's first `anchorToTop()` presses Escape; Foresay presses none.

* In the replaced records the page's tabbable elements fall between load and the first sweep: 18628 123 to 87, 18660 242 to 113, 18663 236 to 186.
* The planning run saw, in a local Chromium, the banner still open after 14 s with no key, and closed for good by one Escape.

**18116: the saved copy had sent the fleet's window to the live site**, whose banner holds `ACCEPT ALL`. A11-838 repaired the copy (#234). Each replaced record holds `ACCEPT ALL` 5 times and the live address once; each new one holds neither.

**18527 (a fourth Osano page) showed the banner is also a race:** one of its two replaced records has it, the other does not.

## The change

* `osano.com` is one of the `CONSENT_MANAGEMENT` hosts in `frozen_pages.py`, so both sides see no banner.
* **`bobsredmill.com` (18660) is served without its `formie.js`.** Osano's script held this form library back. With Osano blocked it ran, and after the capture's typing it raised a `beforeunload` dialog at the reload, which lost both passes of the first job. In a local Chromium, with the same clicks and typing: with Osano on the page `window.Formie` is undefined and a reload is silent; with Osano blocked alone it is defined and the reload raises `beforeunload`; with `formie.js` withheld too it is undefined and silent.

## The captures

`--passes 2 --steps 600 --probe typing,dialog`, no body file, worker 0.26.0 (code `5936b67530156a24`), NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711.

| job | pages | what is kept |
|---|---|---|
| `fj-20261222T204846Z-17ed24` | 5 pages x 2 | 18116, 18628, 18663 both passes; 18527 pass 2 |
| `fj-20261222T211101Z-001efa` | 18527, 18660 x 2 | 18660 both passes; 18527 pass 1 |

Three captures of the first job failed, and are in no record here (the raw results are the job's):

* 18660, both passes: `page opened a JavaScript beforeunload dialog` (above).
* 18527, pass 1: `the calming style could not be applied to the page` (`CDP: no reply to 1 within 5000ms`). Repeated once. Which pass of the second job to keep (pass 1) was fixed before it ran.

**The ports in these records were renamed.** The exam pages were served on 28527, 28628, 28660 and 28663, because another run needed the usual ports. The same snapshots and server code served them. Before `collect`, `:28NNN` was rewritten to `:18NNN` in each job's manifest and records. 18116 was captured on the shared server's own port.

Every other record in the three round folders is byte for byte what it was.

## The figures

The five pages alone, read once on each build (Linux, DevTools tree). The pages had these states on both builds: status `comparable`, banner `none` in both fleet records and in Foresay's reading.

| port | fleet units | in the figure | agreed, Chromium 160 | agreed, 159 |
|---|---|---|---|---|
| 18116 | 303 | 303 | 278 | 277 |
| 18628 | 185 | 155 | 154 | 154 |
| 18660 | 246 | 196 | 195 | 195 |
| 18663 | 243 | 236 | 228 | 227 |
| **the four** | **977** | **890** (before: 0 of 980) | **855** (96.1%) | **853** (95.8%) |
| 18527 (not asked for) | 313 | 313 | 283 | 284 |

The 87 units of the four that are not in the figure are `fleet-differs`: the fleet's two captures disagree.

The whole development set was not read again. The next pass picks these pages up, so its figure is over more units than `a833-1`'s and is not compared with it page for page.

## How the five were read

From a scratch copy of the repository whose three round folders and `rounds.txt` held these pages alone (`dev_loop.sh <out> --pass a872 --primary-only`, own `DEV_LOOP_HOME`, 2 workers, 4 min 25 s). The exam pages were served on the 28NNN ports from the same snapshots and read against the records before their ports were renamed.
