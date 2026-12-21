# A11-781 step 2: a field in an empty label is named by its title (18117's label order)

Every figure here is a DEVELOPMENT figure on SEEN pages, never the production figure. Counts only (ADR 0047); nothing here fills an evidence field (ADR 0021).

## Confirmed before coding

The protocol (CDP) gave the field `<label><input title="Search for:" placeholder="Search..."></label>` the name `""`: the empty wrapping label (`nativeSource: labelwrapped`) marks the title `superseded`. The same markup read through `chrome.automation` (the extension in `emu/ext2`, Chrome 155) names it `Search for:`, `nameFrom: title`, with no description. A label with words gives the words (`relatedElement`), and an empty label with only a placeholder gives **no name** (`nameFrom: none`). So the empty name is an artefact of the protocol's source listing, not the fleet's browser version: the fix is Foresay's. The raw protocol shape was read on Chromium 159's line; build 160 adds the title as a description as well, which the fix drops when it repeats the name.

## The rule (`runtime/axtree.py`, `title_under_empty_label`)

When a node's name is empty, and the first source with a value-slot that is a native label (`label`, `labelfor`, `labelwrapped`) has an empty value, and no earlier source (`aria-labelledby`, `aria-label`) has words, the name is the first later `title` source that has words, `nameFrom: title`. A placeholder is never taken. A description equal to that name is dropped. Tests: `test_a11_781_empty_label.py` (9, four of them fail on the base: the title, the repeated description, the guard and the type-less source).

## The reading

`a781s2r1`, `dev_loop.sh --primary-only --record`, both builds, **one worker** (the Owner's 05:32 Decision: budget.sh had collapsed SHARDS=8 to 1; the reading was left to finish), 90 min 38 s. 84 pages, 10083 units. Base: `a781r1`.

| | `a781r1` (base) | `a781s2r1` |
|---|---|---|
| 159, combined | 98.2% (9901) | **98.4% (9922)** |
| 160, combined | 96.8% (9757), a lost page group (18123, 158 units) | 98.4% (9923), not a fair comparison with the base |
| 18117 misses, 159 | 10 | **6** |
| 18117 misses, 160 | 9 | **4** |

18117's search field no longer differs in its words: its click stop still misses on `off screen`, which is step 3's, and its two landmarks and its stop 0 are left to step 5. The other page changes between the two readings (18113, 18146, 18176, 18118, 18123 on 160, and others, in both directions) are the readings' own swing. Looked at one by one, the new misses on other pages are not this cause: 18123 (159) and 18102 (160) lose the placeholder on one click stop and swap builds between readings (the placeholder the page clears, A11-778); 18135's `off screen`, 18174's landmark list, 18182's date and 18513's list item are not names of fields. **No page fell for the same cause.**

The gain on 159 is about 0.2 point, mostly 18117's 4 and the rest the readings' swing; it is **under 0.3 point**, the first of the three measured pull requests in the stop rule's count. A second reading was skipped: 18117's units turned as the rule predicts and no page lost units for this cause, so it could not change the decision.

## The placeholder rule, tried and withdrawn

The plan's wording (the first later source with a value) was tried under the Owner's 06:30 Decision and read as `a781s2r2` (SHARDS=8, `workers.txt` 8): 159 98.2%, 160 98.3%, against 98.4% for `a781s2r1`. **18118 went from 0 to 4 misses a build**: its search field has only a placeholder under an empty label, the fleet says `edit, focused, Search, blank` (no name) and the placeholder rule said `Search, edit, ...`. The Owner's later Decision replaced it with title only, never the placeholder; the code is back at the title-only head, which `a781s2r1` measured, so no further reading was taken. The placeholder-only case is now a test that asserts no name.
