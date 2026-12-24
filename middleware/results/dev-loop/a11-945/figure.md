# A11-945, step 2: the full pass fails on a page lost in one build

`dev_loop.py units` writes `page-status.json` beside `all-units.json`, and `dev_loop.py figure` judges it (`agreement/lost_pages.py`). No shell script changed: `dev_loop.sh` runs under `set -e`, so the exit 3 ends the pass `.unfinished`.

## The real passes, with no new reading (2026-12-24)

Each pass's `scored/` was copied to a scratch folder, `units` was run for each round from the pass's own `work/<round>/held-out` into the copy, then `figure` on the copy. The host's passes were only read. No `--set` was passed, so there is no `by set` line.

```
== owner-5: exit 3
FIGURE NOT VALID: 16 pages were lost in one build and compared in the other
  159.0.8154.6 devtools-linux: 18602 (not comparable), 18603 (not comparable), 18604 (not comparable), 18609 (not comparable), 18626 (no passive reading), 18627 (not comparable), 18628 (no passive reading), 18634 (not comparable), 18653 (not comparable), 18654 (not comparable), 18663 (no passive reading), 18676 (no passive reading), 18678 (no passive reading), 18702 (not comparable), 18704 (not comparable), 18705 (not comparable)
159.0.8154.6 devtools-linux: 23692 of 24051 units = 98.5% against 93%: met (111 of 127 pages compared)
160.0.8195.19 devtools-linux: 27239 of 27486 units = 99.1% against 93%: met (127 of 127 pages compared)

== owner-4: exit 0
159.0.8154.6 devtools-linux: 27229 of 27488 units = 99.1% against 93%: met (127 of 127 pages compared)
160.0.8195.19 devtools-linux: 27197 of 27488 units = 98.9% against 93%: met (127 of 127 pages compared)

```

As the pass itself left it, `owner-5`'s `dev-figure.txt` reads `met (111 pages compared)` for 159, with no word about the 16 pages.

## The planted test on the base (`origin/main`), before the change

`test_lost_pages.py` copied into a tree of `origin/main`:

```
ERROR: test_a_page_lost_in_every_build_does_not_fail_and_shows_in_the_line
KeyError: 'lostPages'
ERROR: test_a_page_of_a_secondary_round_is_listed_and_does_not_fail
KeyError: 'lostPages'
ERROR: test_a_pass_of_one_build_does_not_fail
KeyError: '160.0.8195.19'
ERROR: test_a_round_without_the_file_reads_as_before
FileNotFoundError: [Errno 2] No such file or directory: '<tmp>/scored/r/page-status.json'
ERROR: test_the_figures_own_line_says_the_pages_expected_beside_the_pages_compared
IndexError: list index out of range
FAIL: test_a_page_lost_in_one_build_fails_the_figure_with_its_port_and_status
AssertionError: 0 != 3
Ran 7 tests in 0.674s
FAILED (failures=1, errors=5)
```
