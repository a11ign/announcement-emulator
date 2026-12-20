# A11-765, step 3: 18439's form-field list. Named, not fixed

Counts and kinds only (ADR 0047). Read from `a765-1b` (160), the fleet's records `capture-host-18439-*.f1/f2.json` and Foresay's `predicted-nvda-speech.json`.

## What the raw read shows

The ticket's "Foresay lists 9" is not what the reading gives now: Foresay's sweep lists **30** of the fleet's 33 form fields (the 9 was before the A11-738 sweep protocol). All 24 remaining `no counterpart, formFields` units are one thing: **the same items in a different order**.

- Fleet's list (both passes): the six consent-panel buttons and the country select first, then the page's controls from the footer's email field **backwards** to the skip link (35 items less the three below), then three items forwards.
- Foresay's list: the same items in document order.

The worker's array is `reverse(everything before the caret)` followed by `everything after it, in document order` (screenreader-worker `collectByType`, its own comment), so its order depends on where the caret was when the sweep began. The measure pairs the lists by position, so one different split point turns a list of 33 into 24 misses.

## Cause

Not confirmed. The list is complete on Foresay's side; what differs is the caret's position at the start of the fleet's sweep, which is the page's state in the fleet's capture (the fleet had operated a consent panel earlier in the same capture; Foresay's sweep starts at the document start). If that is so these 24 units are fleet page state, 1% of the units of the exam-4 pages. A rule in Foresay cannot be general: it would have to guess where an earlier probe left the caret.

## What was not done

No code changed. To settle it the fleet's marks (`observed.formFields`, the `sweep:` page-state marks in `diagnostics`) have to be read against Foresay's keys for the same sweep; that is a read of the fleet's diagnostics, and a worker ticket if the caret position is the fleet's own artefact.
