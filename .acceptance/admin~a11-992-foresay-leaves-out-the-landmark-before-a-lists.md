# A11-992: the landmark before a list's first item

A recapture whose record does not show that NVDA's buffer was rebuilt before the lists were read is now void (`buffer_state.py`), and `recapture_verdict.py` judges a page served at a path, on versions the caller gives. 18140, 18174 and the control 18686 are scored against new records, read from a rebuilt buffer. 18120 and 18124 are not established and keep their records. The write-up is `middleware/results/dev-loop/a11-992/closing.md`.

The captures and the reading need the fleet and the agents host and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_buffer_state.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_recapture_verdict.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_920_late_anchor.py'
```
