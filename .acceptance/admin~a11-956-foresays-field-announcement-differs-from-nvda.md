# A11-956, step 1: the measure finds the field of a walk that echoed nothing

A read-only box echoes nothing, so the measure counted the walk's click on it as a Tab stop and left `field` empty. It now takes the last focus move as the `field` where the walk says it reached its field and the move is to a text field.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py' -k FieldThatEchoedNothing -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py'
```
