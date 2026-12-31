https://linear.app/a11ign/issue/A11-1178/featagreement-two-readers-says-why-for-every-page-it-leaves-out-and

Refs A11-1178

Partial: step 2 of 3; the keys without a reader (step 3) remain
Closes: none — step 2 of 3 of A11-1178; the merge of step 3 closes it
Worked against the ticket as updated 2026-12-31T07:28:50.534Z
no-release: the comparison tool only; nothing a user installs changes

## What changes

- `explain` prints, for a unit of a key's answer, each late answer (words, ms, when the step closed) beside how long the other side listens.
- `explain` prints, for a place that held different words, one line an item in order of age: which captures met it, and when.
- `compare` gives late words and a moving part as a unit's reason.
- `--code` takes several worker versions in `check`, `compare`, `records` and `pace`, and `compare` counts each side's captures by version. `--sides code` compares two versions of one reader, in `compare` and `explain`.

The moving-part rule is asked **before** the page rule, which the plan had the other way round: in the plan's order it never fired, since a side that met two items already differs from itself. The ticket's Decision records this (https://linear.app/a11ign/issue/A11-1178/featagreement-two-readers-says-why-for-every-page-it-leaves-out-and, entry "Decisions (Owner (Claude, delegated by the chairman), 2026-12-31)"): "the moving-part rule is asked before the page rule, and needs two items each met by two captures. Its reason names both items' ids or positions, how many captures of each reader met each one, and the page ages". An item's position here is the number of its own unit in the channel, whose words the `--detail` file holds.

## Verification

- `python3 -m unittest` over the seven `two_readers` test modules: all pass, 1 skipped (`test_explain_foresay`, which needs a pinned NVDA).
- Over the 129 pages of the final comparison's kept captures (`set-final45b`; captures counted by success alone, not by `check`, on the code before the reason's wording changed): 2 units read late words, 11 a moving part, 39 `reason not known`, 359 the clock, 8870 the page.
- 18170 `transcript` 49, over the same captures on the current code: "a moving part: 3 items at this place … item 1 (unit 49) met by guidepup 8, own 0 captures, at page age 6.7 to 8.2 s; item 2 (unit 19) met by guidepup 1, own 5 captures, at page age 9.3 to 19.7 s; item 3 (unit 48) met by guidepup 0, own 1 captures, at page age 20.7 to 20.7 s".
- The terminal summaries of `explain`, which hold no page text (`--records` set to the same set), cut to their last sections:

```
page 18111: captures {'guidepup': 9, 'own': 6}
== routeChange 0
...
7. What the place said over time
  item 1: met in 6 captures; own 6: part started at 27.9 to 28.7 s and ended at 35.1 to 36.3 s
  item 2: met in 9 captures; guidepup 9: part started at 52.5 to 54.3 s and ended at 63.3 to 65.1 s
8. Words that came after their step closed
  own late answer 1: 2163 to 2184 ms after the key, in 6 of 6 captures; the step closed at 654 to 735 ms; guidepup listens 500 ms
  4 things are missing, listed in the full output
```

```
page 18170: captures {'guidepup': 9, 'own': 6}
== transcript 49
...
7. What the place said over time
  item 1: met in 8 captures; guidepup 8: part started at 6.7 to 8.2 s and ended at 23.8 to 31.4 s
  item 2: met in 6 captures; guidepup 1: part started at 9.3 to 9.3 s and ended at 26.4 to 26.4 s; own 5: key at 19.2 to 19.7 s
  item 3: met in 1 captures; own 1: key at 20.7 to 20.7 s
  3 things are missing, listed in the full output
```

Acceptance:

```sh
cd middleware/agreement && python3 -m unittest two_readers.test_late_and_moving two_readers.test_reasons two_readers.test_explain two_readers.test_pace two_readers.test_two_readers two_readers.test_design
```

## Review

A second agent that had not seen the work read the diff. Fixed, each with a test: one odd capture read as a moving part; "no moving part accounts for it" said where the check could not run; a Tab walk's stop dated differently by `compare` and `explain`; a paced capture of a third version counted under `--sides code`; a repeated `--code` kept only the last. Kept: `--code` takes several words, so the jobs folder goes before it, as every documented use has it.

The Clean Code review ran and split `moving_part` into `items_at`, `could_move`, `ages_at` and `moving_reason`.

## Break check

Faults written for this change, over `test_late_and_moving`, `test_reasons`, `test_explain`, `test_pace` and `test_two_readers`:

| Where | Fault | Result |
|---|---|---|
| middleware/agreement/two_readers/reasons.py:122 | late: answer inside listening time counts | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:123 | late: one capture lacking it still counts | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:120 | late: no limit treated as 0 | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:219 | empty twin not given the reason | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:202 | moving asked after page | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:143 | one odd capture is enough | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:143 | no shared item needed | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:183 | age need not order items | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:154 | key age ignored | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:153 | stops not dated by press | caught (exit 1) |
| middleware/agreement/two_readers/moments.py:172 | one age, two items | caught (exit 1) |
| middleware/agreement/two_readers/moments.py:43 | routeChange part from any mark | caught (exit 1) |
| middleware/agreement/two_readers/moments.py:38 | typed has no part | caught (exit 1) |
| middleware/agreement/two_readers/moments.py:87 | late answers from the whole record | caught (exit 1) |
| middleware/agreement/two_readers/explain.py:33 | paced of a third version kept | caught (exit 1) |
| middleware/agreement/two_readers/explain.py:324 | items for one item | caught (exit 1) |
| middleware/agreement/two_readers/explain.py:405 | terminal shows words of an item | caught (exit 1) |
| middleware/agreement/two_readers/explain.py:419 | terminal shows late words | caught (exit 1) |
| middleware/agreement/two_readers/check.py:59 | codes: a third accepted | caught (exit 1) |
| middleware/agreement/two_readers/captures.py:45 | code sides of the other reader | caught (exit 1) |
| middleware/agreement/two_readers/__main__.py:57 | two codes not enforced by compare | caught (exit 1) |
| middleware/agreement/two_readers/pace.py:302 | kept-code not a set | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:164 | counts not by side | caught (exit 1) |
| middleware/agreement/two_readers/reasons.py:212 | item numbered by its last occurrence | caught (exit 1) |

break-check: 24 faults, 24 tried, 24 caught, 0 not caught, 0 not reached.

## After merge: how and by whom

None.

## Decisions made without a person

From the plan:

- Technical: three steps. The ticket asks for items 1 and 2 first, and item 4 alone needs a browser and a CI step.
- Technical: `reasons.py`, `keys.py` and `press_keys.mjs` are parts of the same tool, not a second one; `explain.py` stays the command.
- Technical: `--keys` (step 3) is off by default, and a report made without it says so at each unit it could have helped.
- Technical: `--sides code` is in this ticket, for "any two readers or two versions of one".
- Technical: the title rule is skipped where the old records hold no title (step 1).
- Technical: the committed `design.json` and `docs/two-readers-a11-1050.md` stay as they are (step 1).
- Product: the wrong reason in the final comparison is corrected (step 1).
- Product: `reason not known` is printed in those exact words.
- Technical: no ADR; each choice can be changed in one module.

Made while building:

- Technical: the reasons come from the counted captures through the functions `explain` prints from, not from `explain`'s files, which also read captures that do not count.
- Technical: in the moving-part rule a capture's age is the key's where it holds the time of the key that said the item, else its part's start, as `explain` prints it. A part's start is earlier than the moment the item was met, so for guidepup's read-through this age is a lower bound; the reason says which of the two it uses.
- Technical: the plan's other conditions of a moving part stay beside the Decision's: a side by itself met two items, an item was met by both sides, and the age orders every capture.
- Technical: `routeChange` (from the `activating` mark) and `typed` (the field's probe) now have a start, so `explain` shows their ages too.
- Technical: a paced capture of a third version is on neither side.
- Product: `--reader` names the reader for `--sides code` where the captures hold both.
- Product: `reason not known` lists "no late words" or "no moving part" only where that check could run.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
