# Foresay says a formula through NVDA's math provider (A11-1169, step 2 of 2)

The stand-in starts NVDA's own MathCAT provider and gives it the MathML Chromium gives NVDA (the element's inner HTML), so each of the 21 pages of our own is said as the boxes said it (`middleware/results/dev-loop/a11-1169/`, job `fj-20261231T003922Z-2791a7`). An equation renders no child, and an `<img role="math">` is a graphic.

The block below runs what needs no download: the inner HTML, the incremental reading and the start. The made pages and the recorded session need NVDA's source and run in CI's `runtime-nvda` job (`test_a11_1169_math.py`, `AsTheBoxesSaidThem` and `TheRecordedSession`), where a test that skips fails the job.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest -v test_a11_1169_math
```
