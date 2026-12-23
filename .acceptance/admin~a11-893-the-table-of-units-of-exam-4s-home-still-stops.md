# A11-893: exam 4's home has its table of units again

The units builder refused the home for two real reasons: its macOS readings had been replaced after the score, and `measure.py` had changed since. It now says which of the two it is, and refuses both as before. The home on the agents host was repaired by moving things aside and scoring it again (no file deleted); the committed exam figures do not change.

The command needs neither the home, the NVDA source nor the fleet.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement/units -t middleware/agreement/units
```
