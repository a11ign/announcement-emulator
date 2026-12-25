# A11-965: Foresay's Tab walk is scored to the end of its first lap

The fleet's walk was cut to its first lap and Foresay's was not, so a stop that Foresay read differently in the first lap was found again in the second and called moved (`order`). `measure.py` now cuts both, and the units builder places each stop in the lap it was scored against. A miss that differs only in where `level N` stands, on a list item or a tree view item, is classed `history`. Nothing in the runtime changes.

The block needs NVDA's source (`setup.sh`): without it these tests are skipped. The reading of the three pages is in [closing.md](../middleware/results/dev-loop/a11-965/closing.md); it needs the saved pages of the agents host.

Acceptance:
```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py'
python3 -B -m unittest discover -s middleware/agreement/units -t middleware/agreement/units
```
