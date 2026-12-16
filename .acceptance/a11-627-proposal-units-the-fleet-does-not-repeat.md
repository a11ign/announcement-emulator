# A11-627: proposal for units the fleet does not repeat

A proposal for the owner: what the measure does with a unit the fleet's two captures disagree on, and the other rules with their figures. It changes no code.

Acceptance:
```bash
f=middleware/results/dev-loop/measure-proposal-fleet-differs.md
grep -q "Merging this file changes nothing in the measure" "$f"
grep -q "^## Recommendation: A" "$f"
grep -q "fleet-differs" middleware/agreement/round.py
```
