# A11-805: lists whose fleet sweep stopped on , compared with the walk the fleet made

Counts only: no page speech and no server address (ADR 0047). `sweep_plans.py counts <before> <after>` matches the fleet's units by page, channel and index; "before" is `origin/main`'s measure, "after" is this branch's, over the same readings.

## Development set, re-scored (an existing reading of both builds, `dev_loop.sh --primary-only --score-only`)

No committed development record has a `budget` stop (protocols 24 and 32), so nothing is expected to move, and nothing did: every `agreement.json` is byte-identical before and after, on both builds and both rounds.

| build | round | units in the figure | became agreed | stayed missed | became missed | left the comparison |
|---|---|---|---|---|---|---|
| 159.0.8154.6 | frozen pages 1920x1080 steady | 7671 | 0 | 143 | 0 | 0 |
| 159.0.8154.6 | exam 4 (A11-765) | 2412 | 0 | 31 | 0 | 0 |
| 160.0.8195.19 | frozen pages 1920x1080 steady | 7671 | 0 | 139 | 0 | 0 |
| 160.0.8195.19 | exam 4 (A11-765) | 2359 | 0 | 30 | 0 | 0 |

No development page is lower.

## Exam 5's records: an after-the-fact check, not the exam's figure

Exam 5's published figure and verdict are unchanged and its results folder is not touched. This is a new reading of the frozen copies (38 pages) with `AE_SWEEP_PLANS` set to the step plans of the exam's own fleet records (38 of 38 pages have one), scored with each measure.

### 159.0.8154.6

```
field: stayed agreed 17, stayed missed 1
  formFields: stayed agreed 339, stayed missed 11
  frames: stayed agreed 2, stayed missed 3
  graphics: stayed agreed 240, became agreed 15, stayed missed 2
  headings: stayed agreed 645, became agreed 32, stayed missed 9
  landmarks: stayed agreed 184, stayed missed 7
  links: stayed agreed 988, became agreed 140, stayed missed 9
  lists: stayed agreed 112, stayed missed 1
  stops: stayed agreed 1826, stayed missed 39
  title: stayed agreed 35
  typed: stayed agreed 106
  all channels: stayed agreed 4494, became agreed 187, stayed missed 82
  figure as measured: 4494 of 4763 = 94.4% -> 4681 of 4763 = 98.3%
  figure with every unit that left the comparison counted as missed: 4494 of 7966 = 56.4% -> 4681 of 7966 = 58.8%
  pages with a unit that became missed or left the comparison agreed: 0
```

### 160.0.8195.19

```
field: stayed agreed 16, stayed missed 2
  formFields: stayed agreed 336, stayed missed 14
  frames: stayed agreed 2, stayed missed 3
  graphics: stayed agreed 240, became agreed 15, stayed missed 2
  headings: stayed agreed 645, became agreed 32, stayed missed 9
  landmarks: stayed agreed 184, stayed missed 7
  links: stayed agreed 988, became agreed 140, stayed missed 9
  lists: stayed agreed 107, stayed missed 2, became missed 4
  stops: stayed agreed 1816, stayed missed 49
  title: stayed agreed 35
  typed: stayed agreed 100, stayed missed 6
  all channels: stayed agreed 4469, became agreed 187, stayed missed 103, became missed 4
  figure as measured: 4473 of 4763 = 93.9% -> 4656 of 4763 = 97.8%
  figure with every unit that left the comparison counted as missed: 4473 of 7966 = 56.2% -> 4656 of 7966 = 58.4%
  pages with a unit that became missed or left the comparison agreed: 1: one page
```

Units of lists that stopped on `budget` and are now compared with the planned walk: 1811 (links 941, headings 440, form fields 142, landmarks 112, lists 89, graphics 87). **0 units left the comparison** because of this change, on either build; the 18 graphics units that are `unfinished-sweep` (two pages) stopped on `cap` or `deadline` already and are the same before and after.

What is still missed on those lists, by cause (this branch's measure):

| build | agreed | unexplained | no counterpart | history |
|---|---|---|---|---|
| 159.0.8154.6 | 1783 of 1811 | 26 | 1 | 1 |
| 160.0.8195.19 | 1776 of 1811 | 29 | 5 | 1 |

On build 160, 4 units became missed: the `lists` list of one page (its sweep stopped on `budget` in the forward direction, 6 steps). Its planned walk has the same plan, stops and length as in build 159, where all 6 units agree, but the words of 4 of its 6 lists differ from the fleet's. The cause is not found. They are 4 of 4763 units, against 187 that became agreed.

Not modelled: the fleet's form-field activation count (5 pages), so a miss it causes stays a miss.

## Development set, one recorded reading with this branch (`dev_loop.sh --primary-only --record`, 6 shards)

Read without `AE_SWEEP_PLANS`, so the second sweep is not made and no list is compared with a planned walk: this reading shows that a normal run is as it was, and it is a new reading, not a re-score. It is compared with the existing reading (pass-a781s3r1), unit by unit.

| build | figure now | figure of the existing reading | agreed then, not now | missed then, agreed now | agreed then, left the comparison |
|---|---|---|---|---|---|
| 159.0.8154.6 | 97.4% (9699 of 9961) | 98.3% | 116 | 27 | 0 |
| 160.0.8195.19 | 96.9% (9752 of 10069) | 98.3% | 173 | 25 | 14 |

Pages read lower, and the reason: the units lost are in the Tab walk (`stops`: 113 on 159, 157 on 160; on 160 also `typed` 19, `field` 3 and `landmarks` 8; on 159 `field` 1, `typed` 1, `formFields` 1), not in the lists this ticket changes. No page loses more than a few units (the most, 2 net, on 3 pages of each build). The existing reading was made before A11-797 (the first Tab from the caret) merged, and the reading of A11-791's closing figure already found a live reading lower than a replay of the same pages. The reason is therefore attributed to those and not isolated: a reading of the base tree would have been a fifth and sixth reading job of the six. Nothing this branch adds runs without the plans file (tests: `sweep_snapshot` with no plan has no `planned` key and calls the structure sweep once; `step_limit` and `planned_forward` with no plan are the model's own).

## Notes

* The figure above is of one new reading and is not comparable with the exam's published one. "Before" and "after" are the same reading scored twice, so the difference between them is this change alone.
* A normal run is unchanged: the second sweep is made only where `AE_SWEEP_PLANS` names a file that holds the page.
* The next exam's rule should say that its frozen reading sets `AE_SWEEP_PLANS` (`sweep_plans.py pages`), or its `budget` lists leave the figure and are printed beside it.
