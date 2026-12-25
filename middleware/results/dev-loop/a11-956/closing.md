# A11-956: the `field` units of 18506 and 18515

Counts and causes only: reports quote third parties' pages and stay on the agents host (ADR 0047). Development figures on seen pages; they fill no evidence field.

## Causes

* **18506** (step 1): a fault in the measure, not in Foresay. A read-only field echoes nothing, so the walk's click on it was counted as one more Tab stop. See [`step-1.md`](step-1.md).
* **18515** (step 2): the page removes the placeholder of `input#email` as the field takes the focus, and the test types about 40 ms later. A move that typing followed is told from the newest tree whose read ended before the first key (A11-791), and here that tree was read before the focus, so it still had the placeholder. Foresay said the name twice.

## The rule of step 2

Where a move is told from such an earlier tree, the field is told without its `placeholder` if the focus event's `focusTree` holds the same DOM node, with its attributes read, an empty value and no placeholder. A field named by its placeholder keeps it. Nothing else comes from the `focusTree`, and nothing waits.

Two narrow cases are reasoned from the code and were not seen on a page:

* The `focusTree`'s value and attributes are two answers of the browser. A page that removes the placeholder on the first `input`, with the key between the two, would have it left out.
* A page that adds a placeholder a few milliseconds after the focus, after the `focusTree` was read and before the key, no longer has it said.

## Pages the scan named

The recordings of `pass-owner-5` (16, both builds) were replayed with each call of the rule noted. It acted on **18515 alone**, once in each build. In 839 other calls an earlier tree answered for a field with a placeholder, and the placeholder was kept.

## Before and after

Read live with `dev_loop.sh <out> --only 18515,18506,18507,18511,18626 --record`, `predict.py` as on `main` and then with the change (agreed / units).

| page | 159 before → after | 160 before → after |
|---|---|---|
| 18515 | 15/16 → 16/16 (`field`) | 15/16 → 16/16 (`field`) |
| 18506 | 291/292 → 291/292 | 284/292 → 284/292 |
| 18507 (control) | 218/218 → 218/218 | 218/218 → 218/218 |
| 18511 (control) | 225/226 → 223/226 | 224/226 → 225/226 |
| 18626 (control) | 195/196 → 195/196 | 195/196 → 195/196 |

No miss was gained on the six guard pages.

18511 on 159 gained two `stops` misses (a slider that reads 100 percent for 0, and one `off screen`), and on 160 lost the slider one. The rule did not act on 18511 in either build's recordings. The readings with the change (`pass-42`) were then replayed twice with `replay_pass.sh`, with `predict.py` as before the change and with it: the same input to both. The only unit that changes is 18515's `field`, in both builds; 18511 is 223/226 (159) and 225/226 (160) both ways. The two misses are of the reading, not of the change. A second live reading of 18511 was asked for and did not start: another full pass held the host for the whole 30 minute wait.

The readings and replays were made before A11-954 was merged into this branch. The runtime and agreement tests were run again after the merge.

18515's own test still fails, by design: the page's dialog cancels the typed keys (A11-902). Its units are compared all the same.

## Row for `results/dev-loop/README.md`

Not added here, so that the shared file is not edited.

| A11-956 2 | a placeholder that the page removed at the focus is not said of a field typed into at once. **Kept**. Five pages read, and the reading replayed with and without the change. [`a11-956/closing.md`](a11-956/closing.md) | this pull request | 18515 15 -> 16 / 16 | 15 -> 16 / 16 | n/a | two readings of about 7 min, replays of 2 min |
