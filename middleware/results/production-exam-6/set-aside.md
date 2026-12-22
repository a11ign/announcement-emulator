# The units set aside (A11-824)

Of 8009 units the fleet said on the 40 pages, 4607 are in no figure, the same in both builds. `set_aside.py check` puts each in exactly one of these.

| pattern | units | pages | of all units |
|---|---|---|---|
| A menu or disclosure the fleet's form-field sweep opened and did not close | 4241 | 22 | 53.0% |
| The consent banner was in a different state for the fleet and for Foresay's browser | 288 | 3 | 3.6% |
| Sweeps the fleet did not finish before its deadline | 56 | 2 | 0.7% |
| The fleet's two captures were told different things | 22 | 5 | 0.3% |

## A menu or disclosure the fleet's form-field sweep opened and did not close

The fleet's walk presses menu buttons before it has read the page; the records' left-open list names disclosures not shown closed, so every channel read afterwards is set aside. A11-808 (merged, not on the fleet) is the fix for this; how many units it would give back is not tested.

Example page: 18802. Pages: 18802, 18804, 18806, 18807, 18808, 18809, 18825, 18830, 18831, 18832, 18853, 18854, 18856, 18858, 18859, 18876, 18877, 18878, 18880, 18881, 18895, 18897.

## The consent banner was in a different state for the fleet and for Foresay's browser

The measure reads a banner open on one side and dismissed on the other (`other page state`, 3 pages). Which side dismissed it, and why, is open. None of A11-808, A11-804 or A11-801 is shown to cover it (one of the 3 pages also has disclosures left open, which A11-808 is about).

Example page: 18803. Pages: 18803, 18852, 18879.

## Sweeps the fleet did not finish before its deadline

The records of these pages end the sweeps on `deadline`. A11-804 is about the walk after a `budget` stop, not a deadline: not shown to cover it. Open.

Example page: 18901. Pages: 18901, 18903.

## The fleet's two captures were told different things

The two captures of the page disagree on the unit, so it has no single fleet truth. Why the page differed is open.

Example page: 18828. Pages: 18828, 18853, 18880, 18901, 18902.
