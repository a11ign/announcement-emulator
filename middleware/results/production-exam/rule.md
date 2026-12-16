# The production exam: the rule, fixed before the first candidate is opened (A11-641)

Foresay is at 91.2% / 91.3% (Chromium 160 / 159) on the frozen DEVELOPMENT pages (`../frozen-pages/`), which the development loop fixes against. This exam asks the production question on pages nobody has seen:
**at least 90% word agreement on 20 or more fresh pages, and no failure class above 2%.**

**The exam commit** is `0dfdcdc5b7157b441a3704602c5e6c3e9c199a18` (`main` when the run started). Every Foresay reading, Linux and macOS, uses `middleware/runtime/` and `middleware/src/` as they are at that commit.

## The pages

* `candidates.json` is committed with this file, **before any candidate is opened** by a browser, the emulator or the fleet: 32 addresses in each of five categories (`gov`, `education`, `commerce`, `news`,
  `app-like`), no two on one host.
* **Seen hosts are dropped** by `agreement/select_round_pages.py` (every JSON under `middleware/results/` except this folder, `not-held-out.json`, the banner pages and the sample suite).
* **Final address, from two boxes.** Each candidate is resolved from two ready fleet boxes through Ansible (`ansible.windows.win_uri`, every redirect followed). A candidate whose final address differs between the two
  boxes, or that either box cannot resolve, is dropped. `select_round_pages.py --resolved` then drops a redirect to another host or another page (A11-626).
* **Login.** A page is dropped when its final path matches `/(log-?in|sign-?in|signin|auth|account)(/|$|?)` or a visible password field is on it when loaded (`agreement/production_exam.py`).
* `select_round_pages.py --quota 8 --most 40` takes the pages: the order within a category is the SHA-256 of the nominated address.
* **Gate, then 30.** Each selected page is saved once and served from a copy (`frozen_pages.sh record`, `gate`; A11-630). The **first 30 that pass the gate**, in the order the selection listed them, are the exam's
  pages (`held-out-pages.json`, `frozen-pages.json`). If fewer than 26 pass, candidates are added and the selection is run again before the freeze, and the write-up's first line says so.
* `rule.md`, `candidates.json`, `held-out-pages.json`, `frozen-pages.json` and `freeze.json` are committed **before the first fleet capture**. Nothing is replaced after that.

## The capture

`fleet capture submit --boxes ready --passes 2 --steps 600 --probe typing,dialog --label A11-641`, of the served copies (the frozen pages' settings). A capture that fails because the browser shows another address
than the one asked for drops the page and is never retried. A page whose two captures differ in final address or title is out (`differ between boxes`). The write-up counts both.

## The readings

The corpus project of the sample suite, DevTools tree, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, no consent banner dismissed. Builds `160.0.8195.19` (`@playwright/test` 1.66.0) and `159.0.8154.6` (1.65.2).

* **Linux (the agents host), of the frozen copies and of the live pages**, one reading at a time under `~/.local/share/a11ign/dev-loop-reading.lock`, in this order: frozen 160, frozen 159, live 160, live 159. Each
  runs in a scope with `MemoryHigh` = MemAvailable minus 8 GB, no `MemoryMax` and no swap; workers = that / 4 GB (1 to 8); the browsers are restarted every 25 pages (one `playwright test` run per 25 pages). A
  reading whose workers ran another Chromium build is refused.
* **macOS in CI, of the live pages** (a runner cannot reach the snapshot server, and the copies are never published: ADR 0047): builds × 2 page shards, `max-parallel: 4`.
* One run of each. Nothing is read again to chase a pass.

## The measure and the verdict

Unchanged: `measure_round.sh`, `round.py report`, `round2_records.py runs`, `bars`, `causes`. The bar is read on the figure without `fleet-differs`.

* **PASS** when both Linux frozen readings are at least 90.0% (on counts), each on 20 or more compared pages, and no class is above 2.0% of either reading's units.
* The macOS live readings are judged against the same bar and reported beside. If Linux passes and macOS does not, the verdict is `PASS on Linux (frozen); macOS (live) not met`.
* Fewer than 20 compared pages on a Linux frozen reading is a FAIL, and the first line says why.

## Each class over 2%

* **Fleet page state:** more than half of the class's units are on pages where the fleet's own two captures disagree, or in another page state (a banner or disclosure open on one side); or the class is absent on the
  frozen side and present only on the live side.
* **Foresay's:** the class is on the frozen side, where both sides read the same bytes, and the fleet's two captures agree on those units.
