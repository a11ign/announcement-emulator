# The agreement tests that replay a recorded page skip on an unpinned NVDA (A11-1167)

`middleware/agreement/test_why.py` `HAVE` now asks `have_pinned_nvda`, as the runtime tests do; `two_readers/test_explain_foresay.py` takes its flag from it. Where the downloads folder holds another NVDA, the four replaying tests skip and one line says why.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1017_pinned_nvda.py'
```
