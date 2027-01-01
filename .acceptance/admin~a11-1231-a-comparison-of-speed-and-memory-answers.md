# An ordinary comparison of speed and memory answers within 10 minutes (A11-1231)

`middleware/benchmark/compare.py` with no flag is now the short form; the former default is `--long`. The tests run over stand-in runs on a stand-in clock, so they need no NVDA; `test_compare.py` holds the real runs and needs the full layout (CI's `benchmark-quick`).

Acceptance:

```bash
cd middleware/benchmark && python3 -B -m unittest test_short test_kept_base test_judge test_browser.Proposal
```
