# A11-1074: why the pages of 2026-12-25 did not load, and why 18657 showed 7 headings

Development figures on seen pages (ADR 0047). Counts only.

[A11-961](../a11-961/closing.md) left two questions open. No new capture was made for this note: the three pages this ticket names were dealt with on loaded pages by [A11-967](../a11-967/closing.md) (18170, 18706) and [A11-1028](../a11-1028/step-1.md) (18657).

## Why the load event did not fire on the boxes

**Most likely the network of the agents host, which runs the page servers. This is A11-967's inference, not a proof. What broke the network is not known.** Its counts are in [its note](../a11-967/closing.md): from 01:00 UTC to the host's restart at 08:05 on 2026-12-25, 53 of 60 captures of pages served from that host did not finish loading, all 36 of pages served from another machine did, and all 44 from the agents host did after the restart.

18114 and 18157, which timed out in A11-961's jobs, were captured twice each on 2026-12-26 with the same worker code (`e0750baae1d7c498`) and Edge (156.0.4314.42): all four logged `pageLoaded`, 2 to 4 seconds in. So neither the worker nor Edge explains the timeouts.

`capture_fleet.py` now submits nothing while the host loses connections (`host_network.py`). It checks the start of a job only, and a job sent with `fleet capture submit` is not checked. A capture whose load did not end is void and replaces nothing (`load_state.py`).

## Why 18657 showed 7 headings

**The page draws the rest only when it is scrolled.** `draw_probe.mjs` on the saved page (`production-exam-5/snapshots/page-057`), served on loopback, headless shell 1259, window 1896x988, one run on 2026-12-28:

| load | moment | `load` fired | `readyState` | headings | links |
|---|---|---|---|---|---|
| normal | at load | yes | complete | 7 | 77 |
| normal | 6 s later, not scrolled | yes | complete | 7 | 77 |
| normal | scrolled to the end | yes | complete | **82** | 212 |
| one script never answered | after 8 s | no | interactive | 7 | 77 |
| one script never answered | 6 s later, not scrolled | no | interactive | 7 | 77 |
| one script never answered | scrolled to the end | no | interactive | **7** | 77 |

* **A healthy load draws 7 until it is scrolled.** A11-961's local load fired `load` and drew 7: that is what an unscrolled load gives, not a sign of a fault.
* **The good captures agree.** Both of A11-1028's captures (2026-12-27) hold 7 headings as the load settles (`pageSettled` `7/35/26/2`), 61 when the sweeps begin and 82 by the list sweep.
* **One stalled script reproduces the bad captures.** A11-961's two captures of 18657 log `readyState` `interactive` and 7 headings in every mark that counts them, and scrolling the stalled copy here adds none. It reproduces them; it does not prove that a script stalled on the boxes. **Which request stalled there is not known.** The probe stalls the first Next.js chunk requested.
* **The server's log does not rule it out.** A11-961 found that both boxes were sent all 23 scripts. `SnapshotHandler.answer_with` writes that log line (`send_response`) before it writes the body, so a script that never fully arrived is logged as sent.

## What in A11-961's write-up no longer holds

It is left as written.

* "Why 18657 draws 7 headings now: not found", and the local load's 82 against 7 "not explained": the page had not been scrolled.
* "Not a script a box missed": the log shows the requests, not that the bodies arrived.
* The comparison with the 76 stored exam-5 captures, none of which logs `pageLoadTimedOut`: a worker could not log it before capture protocol 49 (2026-12-23). A11-967 said so.

## Running the probe

It needs the saved page, which the agents host holds. [The acceptance file](../../../../.acceptance/admin~a11-1074-frozen-pages-captured-on-2026-12-25-never.md) runs `run_probe.sh`, which serves it, runs the probe and stops the server. The probe exits 1, naming the difference, unless the normal load fires `load`, gains no heading while unscrolled and more than doubles its headings by scrolling, and the stalled load fires no `load`, stays `interactive`, holds as many headings as the normal load before scrolling, scrolls, and gains no heading by it.
