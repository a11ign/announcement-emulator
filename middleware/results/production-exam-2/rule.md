# The second production exam: the rule, fixed before the first candidate is opened (A11-642)

The first production exam (A11-641, `../production-exam/`) read 91.1% / 90.2% (Chromium 160 / 159) on 28 fresh pages and failed one class, `unexplained, stops`, at 2.8% Foresay's own (bar 2%). Since then `main`
has merged #103 (the corpus walk goes on to the fleet's cap of 150 stops), #104 (a description given on focus is said) and #105 (a finished page state is keyed by its own address). This exam asks the same question
again on pages nobody has seen: **at least 90% word agreement on 20 or more fresh pages, and no failure class above 2%.** This file is A11-641's rule with these changes: the exam commit, the label, the old-walk
reading, the browser-error-page drop, and the unit-by-unit split written into the rule.

**The exam commit** is `10e9c3b5d1690c71e7869edb8163351eb368af93` (`main` when the run started). Every Foresay reading, Linux and macOS, uses `middleware/runtime/` and `middleware/src/` as they are at that commit.
No tuning of any kind is made on these pages.

## The pages

* `candidates.json` is committed with this file, **before any candidate is opened** by a browser, the emulator or the fleet: 32 addresses in each of five categories (`gov`, `education`, `commerce`, `news`,
  `app-like`), no two on one host, none of them on a host seen before.
* **Seen hosts are dropped** by `agreement/select_round_pages.py` (every JSON under `middleware/results/` except this folder, `not-held-out.json`, the banner pages and the sample suite). This takes out the
  development pages, A11-641's exam and every earlier round.
* **Final address, from two boxes.** Each candidate is resolved from two ready fleet boxes through Ansible (a PowerShell script on each box, every redirect followed). A candidate whose final address differs between
  the two boxes, or that either box cannot resolve, is dropped. `select_round_pages.py --resolved` then drops a redirect to another host or another page (A11-626).
* **Login.** A page is dropped when its final path matches `/(log-?in|sign-?in|signin|auth|account)(/|$|?)` or a visible password field is on it when loaded (`agreement/production_exam.py`).
* `select_round_pages.py --quota 8 --most 40` takes the pages: the order within a category is the SHA-256 of the nominated address.
* **Gate, then 30.** Each selected page is saved once and served from a copy (`frozen_pages.sh record`, `gate`; A11-630). The **first 30 that pass the gate**, in the order the selection listed them, are the exam's
  pages (`held-out-pages.json`, `frozen-pages.json`). If fewer than 26 pass, candidates are added and the selection is run again before the freeze, and the write-up's first line says so.
* `rule.md`, `candidates.json`, `held-out-pages.json`, `frozen-pages.json` and `freeze.json` are committed **before the first fleet capture**. Nothing is replaced after that.

## The capture

`fleet capture submit --boxes ready --passes 2 --steps 600 --probe typing,dialog --label A11-642`, of the served copies (the frozen pages' settings).

A page is out after the capture when:

* a capture of it fails because the browser shows another address than the one asked for (never retried);
* **a capture's walk is on a browser error page** (`browser error page`): Edge's "Network error" or "This page isn't working" page, or a `chrome-error://` or `edge://` address. A11-641's `space.com` was such a
  page and was not dropped;
* its two captures differ in final address or title (`differ between boxes`).

The write-up counts each.

## The readings

The corpus project of the sample suite, DevTools tree, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, no consent banner dismissed. Builds `160.0.8195.19` (`@playwright/test` 1.66.0) and `159.0.8154.6` (1.65.2).

**Two walks.** The **new walk** is the tree's `tests/corpus/walk.ts`, which goes on to 150 stops (#103). It is the measure, and the verdict is judged on it (A11-627's decision of 2026-12-16). The **old walk** is that
one file as it was at `f4fac3538136c3c565ae6ea4008a11f0d6c4b48e`, the commit A11-641's figures were read with, in a second project of each build with the same package and the same rest of the suite. It is read on
the frozen copies only and reported beside: the same bytes, so the difference is the walk.

* **Linux (the agents host)**, one reading at a time under `~/.local/share/a11ign/dev-loop-reading.lock`, in this order: frozen 160, frozen 159, frozen 160 old walk, frozen 159 old walk, live 160, live 159. Each
  runs in a scope with `MemoryHigh` = MemAvailable minus 8 GB, no `MemoryMax` and no swap; workers = that / 4 GB (1 to 8); the browsers are restarted every 25 pages (one `playwright test` run per 25 pages). A
  reading whose workers ran another Chromium build is refused.
* **macOS in CI, of the live pages**, new walk (a runner cannot reach the snapshot server, and the copies are never published: ADR 0047): builds × 2 page shards, `max-parallel: 4`. A job that gets no runner is
  re-run at most twice, and the build is then reported as not measured.
* One run of each. Nothing is read again to chase a pass.
* **Stop rule.** The verdict is fixed once the two new-walk frozen readings are scored. If the readings pass 2 hours, those still waiting are skipped and the write-up says which.

## The measure and the verdict

Unchanged: `measure_round.sh`, `round.py report`, `round2_records.py runs`, `bars`, `causes`. The bar is read on the figure without `fleet-differs`.

* **PASS** when both new-walk Linux frozen readings are at least 90.0% (on counts), each on 20 or more compared pages, and no class is above 2.0% of either reading's units, **counting only units judged Foresay's
  own** (below).
* The macOS live readings are judged against the same bar and reported beside. If Linux passes and macOS does not, the verdict is `PASS on Linux (frozen); macOS (live) not met`.
* Fewer than 20 compared pages on a Linux frozen reading is a FAIL, and the first line says why.

## Each class over 2%, unit by unit

Every unit of a class over 2% is judged and written down (as A11-641's `unexplained-stops.md`), with two kinds of evidence: the fleet's capture (what its probe pressed open, the dialog and tabbable counts before
and at the walk, what the walk reads as `expanded`), and an untouched frozen copy walked with Tab in Chromium 160, headless, at 1008x729 (a diagnostic made after the figures, which changes none). One verdict each:

* **fleet page state:** one of the two shows the fleet's page differed (an open panel, a banner, a redirect).
* **walk start:** the same page, but the fleet's walk began past a banner or editor that keeps Tab. It is not counted as Foresay's. If counting it would take a class over 2%, the write-up's first line says so.
* **Foresay's own:** neither shows a difference.

Fleet page state is reported and is not a Foresay failure. A class the frozen side does not have, found only on a live side, is fleet page state.
