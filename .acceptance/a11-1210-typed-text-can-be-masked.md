# Typed text can be masked in the engine (A11-1210, step 1 of 3)

`main.py --mask-typed` masks what is typed into a page before the predictor, the sweeper and the recording have it, and in all that is sent (`typed_mask.py`). The browser test types secrets into a page it makes and searches every byte the engine sends, records and prints for them. It needs a Chromium and the emulator's virtualenv and NVDA's source, and skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1210_masked.py'
```
