# A11-781, closing note

Every figure here is a DEVELOPMENT figure on SEEN pages, never the production figure. Counts, ports and kinds only (ADR 0047); a replayed or predicted figure fills no evidence field (ADR 0021). Rows read: `out-a781s3/units/units.jsonl` (the last reading, step 3's code, which step 4 did not change by a unit).

## The figures by step (combined, development and exam 4)

| step | pull request | what | 159 | 160 | measured |
|---|---|---|---|---|---|
| base | A11-770's last readings | | 98.0-98.2% | 98.0-98.2% | |
| 1 | #193 | 18182's clock follows the fleet's records (host change, no code) | 98.2% (`a781r1`) | 96.8%, a lost page group (18123, 158 units): dropped | one reading; 18182 12-14 -> 2-4 misses a build; not counted by the stop rule |
| 2 | #196 | a field in an empty label is named by its title | 98.4% (`a781s2r1`) | 98.4% | about +0.2 on 159: under 0.3 |
| 3 | #198 | a page that did not scroll cannot have brought a node on screen | 98.3% (replay and `a781s3r1`) | 98.3% | +5 units on 159, +3 on 160: under 0.3 |
| 4 | #199 | a native `<article>` has no `xml-roles` | 98.3% | 98.3% | replay: no unit moves, none falls; not measured, not counted |

Net: 98.0-98.2% -> 98.3-98.4%, about +0.1-0.2 point, inside the 0.1-0.2 swing between readings. 159 and 160 are as one another again. The first reading that makes 160 fair is `a781s2r1`.

## The stop rule's state

Two measured pull requests (steps 2 and 3) each added under 0.3 point; step 1 and step 4 are not measured pull requests. The rule's three are therefore **not** counted, and this note does not claim they are. The note is written now for the other two reasons in the ticket: the 4 h budget is spent (a reading of both builds took 90 minutes until the Owner's SHARDS=8 Decisions took effect), and what is left is fleet page state or single units that no one rule covers (below).

## What is left, by side (raw rows of `out-a781s3`)

| page | units a build (159 / 160) | what the raw rows say | side |
|---|---|---|---|
| 18103 | 1 / 2 | (1) `Back to top, navigation landmark, Back to top, button` against Foresay's landmark alone, on both builds; (2) a frame's words: the fleet adds `Unable to play media., grouping` after the frame's description, on 160 only. | **Not one rule.** Three shapes were planned for (the plan's third: a field's placeholder said twice); two remain in the rows. The third is **gone from `out-a781s3`**: 18103 has no miss on a field's words in either build, and the repeated-description drop of step 2 (a description equal to the name is dropped) is the likely cause; no other reading was taken to prove it. The two left, one per build set: the landmark's trailing button is a list-end read of the walk; the frame's tail is a media fallback's text. No code was written, as the ticket allows. Both are named as follow-up work, not planned here. |
| 18117 | 4 / 3 | its two landmarks have no counterpart in Foresay's list (`main landmark, ...`, `section, Email`); on 159 only, stop 0 is `Skip to main content` for the fleet's `Home, ..., off screen`; the search field's click stop: the fleet says `off screen`, Foresay does not. | The click stop is **not step 3's shape**: the recording holds a before tree at scroll 5839 and no after tree, so a still page cannot be decided there. Landmarks and stop 0 are not explained by the rows; open. The label order of the field is fixed (step 2). |
| 18182 | 6 / 2 | the calendar's focus order on 159 (`Next Month`, dates, `Selected date`) and a navigation landmark's glyph against Foresay's `Back to Header` link. | Calendar order: the page's state when the fleet read it (the buttons are a widget the date moves). Landmark: open, not one of the clock. The clock itself is **done**: no unit of 18182 is a calendar word now. |
| 18135 | 11 units on both | the set size `N of 30` (the fleet) against `N of 20`; step 4 made the role word agree, so the units are "no counterpart" now, not "unexplained". | Fleet page state until the development records are captured again on a worker release that has A11-782 (the feed's set size) with the frozen-page body. The trailing `￼` (part c) is not added: it cannot be read without NVDA here and no unit could show it. |

## What this ticket leaves

- **18135's recapture**: its 11 units turn only with that recapture. It is requested through `writer-request.json` of this run.
- **18103's two shapes, 18117's landmarks and stop 0, 18182's landmark**: single units, listed above; none is a rule.
- Nothing here is Foresay's code left undone for a rule that the rows support.
