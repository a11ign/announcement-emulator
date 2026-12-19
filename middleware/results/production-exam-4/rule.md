# The fourth production exam: the rule, fixed before the first candidate is opened (A11-739)

Bar (a) of A11-228's sixth child: **Foresay at 90% word agreement or better on 20 or more fresh held-out pages, and no failure class above 2%.** A11-738's pass 1 (a11ign/announcement-emulator#148, the leaf-sweep
fix) brought the development set to 97.2% / 97.5% (Chromium 160 / 159) with no class over 1.5%. The third exam (A11-665, `../production-exam-3/`) is not held out any more: #148 read it (95.2% on 19 pages) and A11-669
captured it again. This exam asks the bar once more on pages that no development loop, exam or fix has seen. **No tuning of any kind is made on these pages.** This file is A11-665's rule with these changes, each said here:

* **The exam's name is `production-exam-4` and the capture's label is `A11-739`.**
* **The Foresay commit.** Every reading, Linux and macOS, uses `middleware/runtime/`, `middleware/src/`, `emu/` and `q3/` as they are at #148's merge commit on `main`. If #148 has not merged by the time the capture
  ends, they are #148's head (`47be549ef84d57c5576a242a1385dd6e0b1fe301` when this rule was written; `gh pr view 148 --json headRefOid,state,mergeCommit` is read again at that moment), and the write-up's first line
  says "read at #148's head, not merged". The commit is written to `freeze-readings.json` before the first reading, and nothing in those directories changes after it.
* **30 pages, not 24.** The exam takes the **first 30 that pass the gate**, with **categories interleaved**: gov, education, commerce, news, app-like, then gov again, and so on. Each category keeps its SHA-256 order, and
  a category that runs out is skipped in the later turns. (A11-665's category-after-category order left out every app-like page.) If fewer than 26 pass, candidates are added and the selection is run again
  **before the freeze**, and the write-up's first line says so (A11-665's allowance).
* **A page that opens a JavaScript dialog is dropped (new).** At the gate, a page is dropped as `opens a JavaScript dialog on load` when an `alert`, `confirm` or `prompt` opens while either its live load or its served
  copy loads (the served copy matters: the frozen server blocks ad scripts, and that is what made pages 18143 and 18321 open an anti-adblock `confirm()`). After the capture, a capture the worker failed for a
  JavaScript dialog (`page-js-dialog`, A11-737) drops the page too, and is **never retried**: the dialog is deterministic.
* **The window.** As A11-665: the fleet captures at 1920x1080, each frozen page is read at the viewport its own fleet records give, and the login check runs at 1920x1009.
* **Seen hosts.** `select_round_pages.py` drops every host written in any JSON under `middleware/results/` (except this folder), `not-held-out.json`, the banner pages and the sample suite: every development set,
  every round, and exams 1 to 3 with `production-exam-3-steady`. The selection also checks that no selected host is on the shared frozen-pages server's list (`frozen_pages.sh serving`, and its pages files under
  `~/.local/share/a11ign/frozen-pages`); a host found there is dropped as seen.
* **400 candidates, 80 in each category** (A11-665 needed 301 to get 33 pages through its gate, and this exam needs 30 or more after it), written to `candidates.json` in this commit.

Unchanged from A11-665: the URL-mismatch drop (never retried), the `browser error page` drop, `differ between boxes`, the login drop, the measure (`measure_round.sh`, `round.py report`, `round2_records.py runs`, `bars`,
`causes`), the bar read without `fleet-differs`, the PASS / FAIL wording, and each class over 2% judged unit by unit (fleet page state, walk start, Foresay's own). **Every class over 1%** is also listed for each
reading, beside the 2% bar: that is reporting, not a new bar.

## The pages

* `candidates.json` is committed with this file, **before any candidate is opened** by a browser, the emulator or the fleet: 80 addresses in each of five categories (`gov`, `education`, `commerce`, `news`,
  `app-like`), no two on one host, none of them on a host seen before.
* **Seen hosts are dropped** by `agreement/select_round_pages.py` (every JSON under `middleware/results/` except this folder, `not-held-out.json`, the banner pages and the sample suite). This takes out the
  development pages (now at 1920x1080 too), A11-641's exam, A11-642's exam and every earlier round.
* **Final address, from two boxes.** Each candidate is resolved from two ready fleet boxes through Ansible (a PowerShell script on each box, every redirect followed). A candidate whose final address differs between
  the two boxes, or that either box cannot resolve, is dropped. `select_round_pages.py --resolved` then drops a redirect to another host or another page (A11-626).
* **Login.** A page is dropped when its final path matches `/(log-?in|sign-?in|signin|auth|account)(/|$|?)` or a visible password field is on it when loaded (`agreement/production_exam.py`).
* `select_round_pages.py --quota 8 --most 48` takes the pages: the order within a category is the SHA-256 of the nominated address.
* **Gate, then 30.** Each selected page is saved once and served from a copy (`frozen_pages.sh record`, `gate`; A11-630). The gate applies the JavaScript-dialog drop, under the exam's own `FROZEN_HOME` and its own port block (18400 and up). The **first 30 that pass the gate**, categories interleaved, are the exam's
  pages (`held-out-pages.json`, `frozen-pages.json`).
* `rule.md`, `candidates.json`, `held-out-pages.json`, `frozen-pages.json` and `freeze.json` are committed **before the first fleet capture**. Nothing is replaced after that.

## The capture

`fleet capture submit --boxes ready --passes 2 --steps 600 --probe typing,dialog --label A11-739`, of the served copies (the frozen pages' settings), once, on every ready box. The fleet is read whole at 1920x1080 first
(`fleet lease list`, and the latest records' `windowSize` and `provisionRevision`). Only a page and pass that **timed out** is captured again, once, in a second job of those page-passes on one ready box other than the one that timed out; nothing else is retried and the whole capture is never
rerun. Right after the submit, `fleet lease list` must show the job holding boxes, and `boxes.md` quotes it. The captures are gated with `npx a11ign-gate-report --dir=<dir>/<id>`, which must end `CORRECTNESS: ok`; a
`CORRECTNESS: FAIL` ends the exam before any reading, and it is not mended by tuning or by capturing the whole set again. The records of a box that is not at the manifest's provision are dropped. Every record must read `windowSize` 1920x1080 and `devicePixelRatio` 1 before scoring.

A page is out after the capture when:

* a capture of it fails because the browser shows another address than the one asked for (deterministic: never retried);
* a capture of it fails for a JavaScript dialog (`page-js-dialog`: deterministic, never retried);
* **a capture's walk is on a browser error page** (`browser error page`);
* its two captures differ in final address or title (`differ between boxes`).

The write-up counts each.

## The readings

The corpus project of the sample suite, DevTools tree, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, no consent banner dismissed. Builds `160.0.8195.19` (`@playwright/test` 1.66.0) and `159.0.8154.6` (1.65.2). The walk is the
tree's `tests/corpus/walk.ts`, which goes on to 150 stops.

* **Linux (the agents host)**, frozen copies, one build after the other under `~/.local/share/a11ign/dev-loop-reading.lock` (waited for up to an hour, `LOCK_WAIT_SECONDS=3600`: another reading may hold it), each
  in a scope with `MemoryHigh` = MemAvailable minus 8 GB, no `MemoryMax` and no swap, the pages dealt into 8 shards run side by side, each in its own copy of the project under `agent-org budget run`, put together by
  `merge_shards.py` (which refuses a missing shard). A reading whose workers ran another Chromium build is refused.
* **macOS in CI, of the live pages** (a runner cannot reach the snapshot server, and the copies are never published: ADR 0047): builds x 4 page shards, `max-parallel: 5`, at Foresay's default 1920x1009, reading the Foresay commit named above (the workflow's `foresay` input, so that an unmerged #148 is read too). A job that
  gets no runner is re-run at most twice, and the build is then reported as not measured.
* One run of each. Nothing is read again to chase a pass.
* **Stop rule.** The verdict is fixed once the two Linux frozen readings are scored. A macOS job still waiting 2 hours 30 minutes after the run started is cancelled and its build reported as not measured.

## The measure and the verdict

Unchanged: `measure_round.sh`, `round.py report`, `round2_records.py runs`, `bars`, `causes`. The bar is read on the figure without `fleet-differs`.

* **PASS** when both Linux frozen readings are at least 90.0% (on counts), each on 20 or more compared pages, and no class is above 2.0% of either reading's units, **counting only units judged Foresay's
  own** (below).
* The macOS live readings are judged against the same bar and reported beside. If Linux passes and macOS does not, the verdict is `PASS on Linux (frozen); macOS (live) not met`.
* Fewer than 20 compared pages on a Linux frozen reading is a FAIL, and the first line says why.

## Each class over 2%, unit by unit

Every unit of a class over 2% is judged and written down (as A11-641's `unexplained-stops.md`), with two kinds of evidence: the fleet's capture (what its probe pressed open, the dialog and tabbable counts before
and at the walk, what the walk reads as `expanded`), and an untouched frozen copy walked with Tab in Chromium 160, headless, at 1920x1009 (a diagnostic made after the figures, which changes none). One verdict each:

* **fleet page state:** one of the two shows the fleet's page differed (an open panel, a banner, a redirect).
* **walk start:** the same page, but the fleet's walk began past a banner or editor that keeps Tab. It is not counted as Foresay's. If counting it would take a class over 2%, the write-up's first line says so.
* **Foresay's own:** neither shows a difference.

Fleet page state is reported and is not a Foresay failure. A class the frozen side does not have, found only on a live side, is fleet page state.

## Said at the freeze (before the capture)

* **Selection was cut short and the gate gave 27 pages.** The 239 candidates both boxes resolved the same were opened by the selection (`--quota 8 --most 48`), which took 45 pages, 44 after one host was found on the shared
  frozen-pages server's list. The gate passed 27 of 42 recorded copies (15 dropped: copy and live load differ by more than 20%, or a load timed out; none for a JavaScript dialog). The run was told to stop the checks at 36
  passing pages and to freeze and capture at once, and not to wait for more: 36 were not reached, so **all 27 are frozen**, above the rule's 26. No candidate was added, which keeps the rule's 26 as the floor. The
  categories in turn gave gov 8, education 8, commerce 7, news 2, app-like 2: news and app-like pages mostly fail the gate or the selection, and the exam reports that skew.
* The capture is of the 27 pages, and the exam is **all 27 that survive the post-capture drops**; the verdict needs 20 or more compared.
