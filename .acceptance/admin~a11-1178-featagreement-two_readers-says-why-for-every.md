https://linear.app/a11ign/issue/A11-1178/featagreement-two-readers-says-why-for-every-page-it-leaves-out-and

Refs A11-1178

Partial: step 1 of 3; late words, moving parts and several `--code` versions (step 2), then the keys without a reader (step 3) remain
Closes: none — step 1 of 3 of A11-1178; the merge of step 3 closes it
Worked against the ticket as updated 2026-12-31T06:33:42.071Z
no-release: the comparison tool and a results page only; nothing a user installs changes

## What changes

- `design.APART` goes. 18129 and 18149 are batched with the other pages, with the usual passes; 18149 keeps its `frozenPage` body.
- A page that is not compared carries the captures each reader has, the number needed, and every capture that did not count with why.
- Every other page and every unit that is not `alike` carries a `reason`: the clock (capture, step, page age), a side that differs from itself (a capture with the unit and one without), a failed probe, or `reason not known` with what was ruled out.
- `two_readers reason` stores a person's reason as a person's, with the captures it names; `compare --reasons` carries it beside the tool's.
- A failure message stays in `--detail`. `--out` and the terminals of `compare`, `check` and `pace` name only the kind of failure.
- The title rule applies only where the current records of the page hold a title.
- `docs/two-readers-final-a11-933.md` gets the correction for 18129 and 18149 under its "A correction" heading.

On "left out only when this run's own captures of it failed": the ticket's Decision (https://linear.app/a11ign/issue/A11-1178/featagreement-two-readers-says-why-for-every-page-it-leaves-out-and, entry "Decisions (the planner, 2026-12-31)") also allows a page captured too few times or not at all, with the counts and the number needed. A capture that does not count (another worker code, the Edge notice, and so on) is one of those the page is short of, and is listed with its reason.

## Verification

- `python3 -m unittest` over the `two_readers` modules: 170 tests, OK, 1 skipped.
- Over the kept captures of the two pages (`set-apart2`): 18129 `alike` (284 units); 18149 344 `alike`, 8 `not asked of both`, all `routeChange`, reason "the clock cut it: guidepup in 3 of 3 captures". These match the Owner's earlier report over the same captures (628 alike, 8 not asked). On the base both pages are `apart` with two counts and no reason. Those captures hold two worker codes and `--code` takes one until step 2, so this run was made by a script that set them to one before `check`.
- The new tests import the new module, so they cannot run on the base. That each rule is held is shown by the break check below.

Acceptance:

```sh
cd middleware/agreement && python3 -m unittest two_readers.test_reasons two_readers.test_two_readers two_readers.test_design
```

## Review

A second agent that had not seen the work read the diff. Fixed, each with a test: `check` and `pace` printed a manifest's failure message; captures replaced by a longer `maxMs` reading were not named for a page left out; a person's reason could move to another occurrence of the same words; `reason` over an older report ended in a traceback. Kept: a page with no current record has no title to be held to (the plan's rule, now tested).

## Break check

33 faults written for this change, 33 caught, 0 not reached (`atomaut break-check --faults`, over `test_reasons`, `test_two_readers`, `test_design`).

## After merge: how and by whom

None.

## Decisions made without a person

From the plan:

- Technical: three steps. The ticket asks for items 1 and 2 first, and item 4 alone needs a browser and a CI step.
- Technical: `reasons.py`, `keys.py` and `press_keys.mjs` are parts of the same tool, not a second one; `explain.py` stays the command.
- Technical: `--keys` (step 3) is off by default, and a report made without it says so at each unit it could have helped.
- Technical: `--sides code` (step 2) is in this ticket, for "any two readers or two versions of one".
- Technical: the title rule is skipped where the old records hold no title, so that an old failure does not leave a page out.
- Technical: the committed `design.json` and `docs/two-readers-a11-1050.md` stay as they are; the test that reads `design.json` keeps checking what that run did.
- Product: the wrong reason in the final comparison is corrected in step 1.
- Product: `reason not known` is printed in those exact words.
- Technical: no ADR; each choice can be changed in one module.

Made while building:

- Technical: the stored hash covers which occurrence of the words the unit is, beside the words, so a reason does not move between two units that say the same.
- Technical: the hash is in `--out`, as the plan asks. It is short and unsalted, so someone who guesses a unit's words can confirm the guess.
- Product: a capture replaced by a longer reading is listed by `check` as not counting, with that reason; no retry is owed for it.
- Product: `compare` prints each page that is not compared with its reason and captures, and each stored reason it did not apply.
- Product: a stored reason that no longer fits is kept in `--out` under `reasons by a person not applied`, with why.

Outside-Region: middleware/agreement/two_readers/pace.py — it prints `check`'s reasons, which can now hold a manifest's failure message

🤖 Generated with [Claude Code](https://claude.com/claude-code)
