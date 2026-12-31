https://linear.app/a11ign/issue/A11-1178/featagreement-two-readers-says-why-for-every-page-it-leaves-out-and

Closes A11-1178
Worked against the ticket as updated 2026-12-31T07:33:24.449Z
no-release: the comparison tool only; nothing a user installs changes
Outside-Region: middleware/agreement/two_readers/compare.py — the comparison hands `--keys` on to the reason rules

## What changes

Step 3 of 3: the keys without a reader (Done when 4). Items 1 and 2 merged in #478; 3, 5 and 6 in #481.

- `explain --keys` serves the saved page on loopback and presses each reader's own keys in plain Chromium, each side in a context of its own. It prints where the focus is after every key, the first key after which the sides part, and the browser's version.
- `compare --keys` does it for every unit that separates the sides and follows key presses, and gives "the page's own keys" as the unit's reason where the focus parts at or before the unit's key.
- Without `--keys` no browser is opened, and an unknown reason for such a unit says the keys were not tried.
- A browser that cannot start is told as `missing`, and the rest of `explain` prints.
- CI runs the browser tests in `sample-suite` (part `runtime`) and fails on a skip.

## Verification

- `python3 -m unittest discover -s two_readers -t .` in `middleware/agreement`: 222 tests pass, 1 skipped (it needs the pinned NVDA). The Chromium tests of `test_keys` ran on this host.
- 18654 `stops` 6 over the kept captures, the terminal summary's last section (no page text). With guidepup's bare Control the first Tab lands on element 1; with our keys it lands on element 6, and element 1 only at the second Tab:

```
9. The keys without a reader, in Chromium 161.0.8219.4
  guidepup: started at page age 53.399 s (the capture's part at 132.9 s); keys of a capture
    key 1 Control: no element
    key 1 Tab: element 1
    key 2 Control: element 1
    key 2 Tab: element 2
    key 3 Control: element 2
    key 3 Tab: element 3
    key 4 Control: element 3
    key 4 Tab: element 4
    key 5 Control: element 4
    key 5 Tab: element 5
    key 6 Control: element 5
    key 6 Tab: no element
  own: started at page age 56.582 s (the capture's part at 66.5 s); keys of a capture
    key 1 Tab: element 6
    key 2 Tab: element 1
    key 3 Tab: element 2
    key 4 Tab: element 3
    key 5 Tab: element 4
    key 6 Tab: element 5
  the sides part first after key 1
```

- The new step in `ci.yml` has not run yet: CI is its first run.
- Unchecked live: `compare --keys` over the kept captures of a whole comparison. It takes about a minute for each part of a page that it presses.
- Limits of what Chromium can show: the keys go to a freshly loaded page, not to the state the earlier parts of a capture left; an Enter that NVDA turns into a click in browse mode is pressed as a plain Enter; and the wait for the page's age is at most 60 s (guidepup's walk above started at 132.9 s and was pressed at 53.4 s).

Acceptance:

```sh
cd middleware/agreement && python3 -m unittest two_readers.test_keys two_readers.test_explain two_readers.test_reasons two_readers.test_late_and_moving two_readers.test_two_readers
```

