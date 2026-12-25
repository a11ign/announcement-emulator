# A11-956, step 1 of 2: the field of a walk that echoed nothing

Counts and causes only: reports quote third parties' pages and stay on the agents host (ADR 0047). Development figures on seen pages; they fill no evidence field.

## Cause

18506's text field is read-only. Foresay said it as the fleet did, in both builds (`edit, focused, read only, blank` after the name). A read-only box echoes nothing, so the report holds no `typed` record, and `measure.passive_channels` took the walk's click on the field only where such a record followed it. The click was counted as one more Tab stop, and `field` was empty: `no counterpart, field`. The fault was in the measure, not in Foresay.

## The rule

With no `typed` record, the last focus move is the `field` where the walk's `test-field.json` says it reached its field (`clicked` or `focused`) and the move is to a `textField` or a `searchBox`. It is then not a stop.

Two limits stay:

* Where the click records no focus move and the last Tab stop is a text field (that field or another one), the stop is taken as the `field`. A walk with typing has the same limit.
* A read-only number input (`spinButton`) or combobox input (`textFieldWithComboBox`), which the walk can also pick, stays a stop, as before.

## Before and after

`pass-owner-5` scored again with `dev_loop.sh <out> --score-only`, `measure.py` as on `main` (434c50a) and then with the change. No page was read. Compared unit by unit (the `fleet-vs-passive` rows):

| build | agreed / units before | after | units that changed |
|---|---|---|---|
| 159.0.8154.6 | 23692 / 24051 | 23693 / 24051 | 18506 `field`: `no counterpart` to `agree` |
| 160.0.8195.19 | 27239 / 27486 | 27240 / 27486 | 18506 `field`: `no counterpart` to `agree` |

No other unit changed, in agreement or in class.

In the same reports, 8 pages (159) and 3 (160) have a walk that reached its field and echoed nothing. The channels read from the report differ from before on 18506 alone.

Both scorings, before and after, end with exit 3 and `FIGURE NOT VALID: 16 pages were lost in one build and compared in the other`: that is the A11-945 check on this reading, which the change does not touch. The counts above are of the units that were compared, and are not a figure.
