# NVDA tests skip on a downloads folder whose NVDA is not the pinned one

A test that boots NVDA now asks which NVDA the folder holds. On another version than `pins.env`'s it skips and says why. `setup.sh` moves an existing NVDA and CLDR checkout to the pins, fetching the pinned commit alone.

The new tests use temporary folders and local git repositories: no network.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1017_pinned_nvda.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_812_buffers_released.py'
```
