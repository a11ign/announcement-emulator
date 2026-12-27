# A11-1057 step 2: 8 to 16 copies can be asked for and measured

`DEV_LOOP_COPIES` reads in that many copies; `capacity.py` measures 8, 12 and 16 on a quiet host and writes a table of counts. The blocks need nothing but Python: the readings in them are stand-ins, so no browser is started.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capacity.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
```
