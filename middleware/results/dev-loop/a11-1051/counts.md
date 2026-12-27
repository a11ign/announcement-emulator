# The report by NVDA's rule, run on owner-12 and exam 8 (A11-1051)

Counts of units on pages and rule ids only, no page's words (ADR 0047). Run on the agents host with an empty list of open tickets:

```sh
python3 middleware/agreement/next_batch.py report <owner-12> --before <owner-11> --tickets <empty list> --exam production-exam-8 --to <folder>
```

Missed units: owner-12 94 (Chromium 160) and 95 (159); exam 8 99 and 120. Each rule's counts equal those of [a11-1048/misses.md](../a11-1048/misses.md), whose `no rule found` is `no rule known` here.
Exam 8 beside the development figure: 98.85% (8488 of 8587) on 160 and 98.60% (8467 of 8587) on 159, Foresay at `5b8ba230ed`.

## The rules, in the report's order

| Rule | owner-12, 160.0.8195.19 | owner-12, 159.0.8154.6 | production-exam-8, 160.0.8195.19 | production-exam-8, 159.0.8154.6 | Foresay | Fixed before by |
| --- | --- | --- | --- | --- | --- | --- |
| off-screen | 18 on 12 | 18 on 12 | 46 on 6 | 45 on 5 | approximates | A11-622, A11-627, A11-660, A11-791, A11-865, A11-902, A11-931, A11-971, A11-982, A11-994, A11-999, A11-1027, A11-1039, A11-1045, A11-1048 |
| link-listed | 16 on 12 | 11 on 8 | 18 on 10 | 24 on 11 | copies | A11-689, A11-1004, A11-1010, A11-1018, A11-1043, A11-1044 |
| name | 7 on 6 | 10 on 7 | 6 on 1 | 11 on 2 | approximates | A11-574, A11-781, A11-809, A11-934, A11-1008, A11-1055 |
| graphic-listed | 13 on 7 | 11 on 6 | 1 on 1 | 1 on 1 | copies | A11-1003, A11-1004, A11-1010, A11-1018 |
| stop-order | 12 on 10 | 12 on 10 | 3 on 3 | 3 on 3 | approximates | A11-942, A11-999, A11-1007 |
| stop-states | 5 on 4 | 8 on 5 | 3 on 2 | 3 on 2 | copies | A11-660, A11-971 |
| field-listed | 5 on 5 | 6 on 6 | 4 on 3 | 5 on 4 | copies | A11-996, A11-1010 |
| heading-listed | 0 | 0 | 2 on 2 | 8 on 3 | copies | A11-1004, A11-1010 |
| clickable | 1 on 1 | 1 on 1 | 1 on 1 | 5 on 2 | approximates | A11-883, A11-909, A11-998, A11-1027 |
| landmark-words | 1 on 1 | 2 on 2 | 3 on 1 | 3 on 1 | approximates | A11-770, A11-1043 |
| field-unavailable | 3 on 2 | 3 on 2 | 0 | 0 | copies | A11-866 |
| link-words | 2 on 1 | 2 on 1 | 0 | 0 | approximates | A11-607, A11-809, A11-866 |
| list-count | 0 | 0 | 1 on 1 | 1 on 1 | copies | A11-1043 |
| typed | 0 | 0 | 1 on 1 | 0 | runs | A11-770 |
| landmark-listed | 4 on 4 | 4 on 4 | 3 on 3 | 3 on 3 | copies | - |
| list-listed | 2 on 2 | 2 on 2 | 4 on 3 | 4 on 3 | copies | - |
| role | 0 | 0 | 2 on 1 | 2 on 1 | copies | - |
| frame-listed | 1 on 1 | 1 on 1 | 0 | 0 | approximates | - |
| no rule known | 4 on 3 | 4 on 2 | 1 on 1 | 2 on 2 | - | - |
| all | 94 on 50 | 95 on 45 | 99 on 23 | 120 on 25 | - | - |

## The ticket texts

1. `off-screen` (high)
2. `link-listed` (high)
3. `name` (high)
4. `no rule known` (high)

Every other rule with a miss is left out as past the four.
