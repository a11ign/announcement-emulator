# `predict.py` and `cdp.py` are split by subject (A11-1001, step 1 of 2)

`middleware/runtime/predict.py` is now the package `middleware/runtime/predictor/`, and `cdp.py` is `cdp.py`, `page_script.py`, `frame_listening.py` and `resolution.py`. No code changed, only where it is.

The first command compares every function, method and constant with the base by `ast.dump`, and the two scripts the page runs by their bytes. The tests are the agreement tools that find these files, and the predictor's clock. The replay of the recorded pages needs the agents host's recordings and is not part of the block (`middleware/results/dev-loop/a11-1001/closing.md`).

Acceptance:

```bash
python3 middleware/results/dev-loop/a11-1001/moved_only.py d406c48
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_miss_groups.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frame_silence.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_replay_clock.py' -k Feed -k Recording
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_959_slow_browser.py' -k ABusyBrowser
```
