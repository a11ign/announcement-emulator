# A11-759: a740-9 scored again with the current measure; the units table builds with #163's order units

`middleware/results/dev-loop/a11-759/rescore.md` reports a740-9's kept readings scored with `main`'s measure (97.5% / 97.7%, 7671 units, unchanged) and the decision that no Foresay-side class is over 0.5 points. The units
builder (`middleware/agreement/units/build_units.py`) now places a moved stop (an `order` unit, A11-755) where the scorer paired it, so `units.sh build` of that scoring no longer stops. The block runs the builder's tests and
checks the note's figures against the figure file kept on the agents host when it is there.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_build_units.py'
grep -q 'No Foresay-side class\|no Foresay-side class over 0.5 points' middleware/results/dev-loop/a11-759/rescore.md
grep -q '| A11-759 1 |' middleware/results/dev-loop/README.md
F="$HOME/.local/share/a11ign/dev-loop/out/a759-rescore/dev-figure.txt"
if [ -f "$F" ]; then grep -q '7479 of 7671 units = 97.5%' "$F"; grep -q '7493 of 7671 units = 97.7%' "$F"; fi
```
