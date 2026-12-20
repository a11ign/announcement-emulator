# A11-770, step 4: the field probe on 18181's editor (the walk types into an editor made of a div; NVDA's focus object follows its node by id)

Counts, ports and kinds only (ADR 0047). Rows: `units.jsonl` of the readings; recordings of `a770-4a`; Foresay's own log of the page's keys.

## Cause (two parts, both read raw)

The fleet's typing probe is NVDA's next-edit-field command, and on 18181 it lands on the page's one editor, a `div` with `contenteditable` and the `textbox` role (a multi-line cell editor); it types six digits and the fleet's records hold `field` and 6 `typed` units. The corpus walk's test chose its field with a selector of inputs and a textarea only, so it found none (`test-field.json`: `reached: none`) and typed nowhere (18181: 7 units a build, none moved by a run swing; 18113 and 18118 had the same shape in a765-5a/5b and not in a770-3a/3b: run swings, not this cause).

With the test reaching the editor (reading `a770-4a`: `reached: focused`, a consent dialog covers it so the click is refused and the field is focused) the keys still got no speech. Foresay's log of the page: the key events held `editable: true`, NVDA's tree interceptor was in focus mode, and `speakTypedCharacters` said nothing because NVDA's focus object was a table row (no states): `LiveDoc.settle` and `refresh_in_place` pointed the focus chain at the node with the same *index* in the tree just read, and the editor was at index 230 in the read of its focus and 458 in the read of its first key.

## Fixes

1. `middleware/sample-suite/tests/corpus/field.ts`: `TEXT_FIELD` (inputs of a text kind, textarea, `contenteditable`, `role=textbox`/`searchbox`) and `expectTyped` (the value of an input, else the text of an editor); `corpus.spec.ts` uses them. Spec `tests/field/editor-field.spec.ts` (3 tests; fails on the base: no such exports).
2. `emu/live.py` `_same_node`: the focus chain is rebound by the node's `uid` (indexes are renumbered at every read), by index only where nodes carry no id. Test `middleware/runtime/test_a11_770_field_probe.py` (fails on the base: the focus object ends on another node).

## Measure (SHARDS=8, both builds, development and exam 4 against the recapture)

Base = `a770-3a`/`3b` (the code before both fixes).

| | development 160 / 159 | exam 4 160 / 159 | combined 160 / 159 |
|---|---|---|---|
| `a770-3a` | 97.7% / 97.8% | 98.6% / 98.6% | 97.9% / 98.0% |
| `a770-3b` | 97.7% / 97.8% | 98.6% / 98.5% | 97.9% / 98.0% |
| `a770-4a` (test fix only) | 97.6% / 97.7% | 98.6% / 98.6% | 97.8% / 97.9% (160 compared 83 pages) |
| `a770-4b` (test fix only) | 95.5% / 97.7% | 98.5% / 98.4% | 96.2% / 97.9% (a run lost a page group on 160) |
| `a770-5a` (both fixes) | 97.9% / 97.6% | 98.4% / 98.7% | 98.0% / 97.8% (159 compared 77 pages: 7 exam-4 pages missing, not like for like) |
| `a770-5b` (both fixes) | 97.9% / 97.8% | 98.5% / 98.5% | 98.1% / 98.0% |

The test fix alone moved no unit (4a/4b: 18181's `typed` units stay, `reached: focused`). With the focus fix, replay of `a770-4a`'s recordings (`out-a770-5r`): 18181 9 -> 3 misses on both builds (the `field` and 6 `typed` units agree; the remaining 3 are a stop of the same editor, twice, and its order), no other page moved, 159 combined 97.9% -> 98.0%, 160 97.8% -> 97.9%. In both live readings 5a/5b 18181's `field`/`typed` misses are 0 on both builds. The keep rule is met (rose on both builds, fell on neither); the gain is 6 units a build, about 0.06 point: under the 0.5 of the stop rule (the second measured PR in a row under it, after step 3's 0.1).

Runs of this size swing by a page group (4b/160, 5a/159); those readings are listed and not used for the keep rule.

## What is left on 18181

3 units a build: a stop of the editor the fleet makes twice (once on Tab, once after the page's own focus) and Foresay's order. Not read raw here.

## After the readings (not measured)

The review of the diff found three more things, fixed after the readings and not in them: `LiveDoc.repoint` (the focus-mode arrow key's path, which a snapshot reading does not take) rebinds by id like the other two; the selector leaves out `aria-readonly` and `aria-disabled` textboxes (no keys are echoed in them); the `expectTyped` check has a time limit. Each has a test (`test_a_focused_object_is_repointed_at_its_node_of_the_new_read`, the two `aria-` specs of `editor-field.spec.ts`).
