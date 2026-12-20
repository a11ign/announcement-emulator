# A11-765, step 3: 18439's form-field list. Fixed: the probe leaves the caret where it was

Counts and kinds only (ADR 0047). Read from `a765-1b` (160), the fleet's records `capture-host-18439-*.f1/f2.json`, Foresay's `predicted-nvda-speech.json`, and a replay of the page's own recording with every key and phrase of the form-field sweep logged.

## What the raw read shows

Foresay's sweep lists 30 of the fleet's 33 form fields (the "9" of the ticket was before the A11-738 sweep protocol). The 24 `no counterpart, formFields` units left are the same items in a different order: the fleet's list is the walk backwards from the page end (`reverse(before the caret)`, screenreader-worker `collectByType`), the whole page; Foresay's backward walk stopped after 6 items and its forward walk then listed the rest in document order.

## Cause (confirmed by the logged walk)

The sweep's disclosure probe (Enter on a control announced `collapsed`, NVDA+Tab, Escape) is made on the sixth item, the country select. A sweep is made from a tree alone, so the browser refuses the Enter; NVDA's script for Enter (`_focusLastFocusableObject`, `setFocus`) falls through, and the emulator's settle step takes the caret to the tree's own focus, a "clickable, button" at offset 101 near the top of the page. The next `shift+f` says "no previous form field": the backward walk is `exhausted` at the select (`prevStopPhrase` = the select, `prevSteps` 6), where the fleet's browser keeps the caret on the control it focused and goes on.

## Fix

`q3/sweep.py` `disclosure_probe` puts the caret back where it was after the probe (`caret_place`, `put_caret_back`): the same offset where the line there is unchanged, else the line is looked for. One rule for every collapsed control of every page. The first version read every line of the page at each probe and took 142 s on 18114 (a page of 105 form fields), over the sweep's budget; it reads one line (`driver.line_at`) and looks further only when the caret moved. Tests: `middleware/runtime/test_probe_caret.py`: stub tests of the restore, and, with NVDA's source installed, the fixture `middleware/runtime/fixtures/collapsed-form-fields/` (a made-up sign-up form: a button the tree has the focus on, three text fields, a collapsed select, three more; the page is `middleware/sample-suite/pages/a11-765/collapsed-form-fields.html`, `snapshot.json` its tree) through the real sweep and driver. On the base the fixture's backward walk ends at the select (`prevStopPhrase` = the select) and the rest is listed forward; with the fix it reaches the top (`Menu, button`). A second test holds the real `driver.line_at` equal to `driver.lines` at every offset.

## What it moved (replay of the `a765-1b` recordings, both builds; the figures of the readings are in `pass-3.md`)

18439 `formFields`: +23 units. Elsewhere: 18103, 18111 and 18122 form fields move both ways by 1-3 units each (the walk's order changes where a page has a collapsed control: the probes there now continue as the fleet's does).

## Independent review of the fix (read-only subagent) and what came of it

- Same offset, different line after a buffer rebuild: the restore returned early on the offset alone. Fixed: it compares the line too (test added).
- A stored empty line text would have sent `place_caret('')` to the first line. Fixed: an empty text is left alone (test added).
- Repeated line text (many identical "Select, combo box, collapsed" lines): the fallback `place_caret(text)` takes the first match. Not fixed: it is reached only when the offset's line changed, which the replays and readings never showed; a limit, named here.

These two guards change only edge cases the readings never reached, so the readings above stand; they were not re-taken.
