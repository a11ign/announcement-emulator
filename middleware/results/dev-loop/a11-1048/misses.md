# The misses laid over the rules (A11-1048, step 1)

Counts of the misses of two passes over the rules of [rules.md](../../../docs/rules.md): **units on pages**. No page's words (ADR 0047).

* `owner-12`: the last full pass on the host, commit `ce16e1a4` (`dev-loop-owner-1222/out/owner-12/units/units.jsonl`).
* `exam-8`: `production-exam-8/units/units.jsonl`.

```sh
python3 count_misses.py owner-12=<its units.jsonl> exam-8=<its units.jsonl>
```

**How a miss is placed.** On the rule that decides what differs between the fleet's text and Foresay's: `count_misses.py` `rule_of`, first match first. That is the symptom, **not an established cause**. A unit that one side does not have at all, or that is another control (asked first, whatever else differs), is put on the rule that lists that kind of element, though the cause may be in the walk or in an earlier stop. Words that are none of NVDA's are put on `name`, which also takes descriptions and values. No replay or reading was made to confirm a single row.

| Rule | exam-8, Chromium 159 | exam-8, Chromium 160 | owner-12, Chromium 159 | owner-12, Chromium 160 |
| --- | --- | --- | --- | --- |
| off-screen | 45 on 5 | 46 on 6 | 18 on 12 | 18 on 12 |
| link-listed | 24 on 11 | 18 on 10 | 11 on 8 | 16 on 12 |
| name | 11 on 2 | 6 on 1 | 10 on 7 | 7 on 6 |
| stop-order | 3 on 3 | 3 on 3 | 12 on 10 | 12 on 10 |
| graphic-listed | 1 on 1 | 1 on 1 | 11 on 6 | 13 on 7 |
| field-listed | 5 on 4 | 4 on 3 | 6 on 6 | 5 on 5 |
| stop-states | 3 on 2 | 3 on 2 | 8 on 5 | 5 on 4 |
| landmark-listed | 3 on 3 | 3 on 3 | 4 on 4 | 4 on 4 |
| list-listed | 4 on 3 | 4 on 3 | 2 on 2 | 2 on 2 |
| no rule found | 2 on 2 | 1 on 1 | 4 on 2 | 4 on 3 |
| heading-listed | 8 on 3 | 2 on 2 | 0 | 0 |
| landmark-words | 3 on 1 | 3 on 1 | 2 on 2 | 1 on 1 |
| clickable | 5 on 2 | 1 on 1 | 1 on 1 | 1 on 1 |
| field-unavailable | 0 | 0 | 3 on 2 | 3 on 2 |
| link-words | 0 | 0 | 2 on 1 | 2 on 1 |
| role | 2 on 1 | 2 on 1 | 0 | 0 |
| frame-listed | 0 | 0 | 1 on 1 | 1 on 1 |
| list-count | 1 on 1 | 1 on 1 | 0 | 0 |
| typed | 0 | 1 on 1 | 0 | 0 |
| all | 120 on 25 | 99 on 23 | 95 on 45 | 94 on 50 |

Rules of the table that no miss falls on: `stop-told`, `name-is-content`, `field-value`, `graphic-kept`, `graphic-words`, `landmark-kind`, `heading-level`, `load-title`, `load-caret`. A rule that decides whether something exists (`graphic-kept`, `landmark-kind`, `stop-told`) shows up under the rows of what is then missing.

## Off screen

The same control on both sides, one of them saying `off screen`:

| | Chromium 160 | Chromium 159 |
| --- | --- | --- |
| owner-12: the fleet says it, Foresay does not | 14 on 8 | 15 on 9 |
| owner-12: Foresay says it, the fleet does not | 4 on 4 | 3 on 3 |
| exam 8: the fleet says it, Foresay does not | 45 on 5, 41 of them page 19090 | 44 on 4, 41 of them page 19090 |
| exam 8: Foresay says it, the fleet does not | 1 on 1 | 1 on 1 |

1 of exam 8's units (each build) differs in something else as well. 4 more units of owner-12 (each build) differ in `off screen` and are another control: they are counted on `stop-order`.

## The next rules

"Off screen" is step 2 of this ticket. The approximated rules with the most misses after it, one ticket each, filed by hand by the Owner: `name` (34 units over the four columns), `stop-order` (30), `clickable` (8). The other approximated rules with a miss are smaller and wait in this order: `link-words` (4), `frame-listed` (2).

`link-listed` (69 units) is larger than any of them, and the other `*-listed` rules are marked **copies** too: the element search and the walk are written again. Most of those units are ones a side does not have, so their cause is not told by this count. The element lists are already A11-1053.
