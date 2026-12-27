# The next tickets are made by NVDA's rule (A11-1051)

`next_batch.py` counts the misses of a pass and of the last exam by rule (the rows of `middleware/docs/rules.md`, read by `nvda_rules.py`), writes one ticket text a rule (rules fixed before first, one for `no rule known`), and tells the last exam's figure beside the development figure. `CLAUDE.md` says: fix the rule, not the page. The commands fail where a test of those points fails or a row of the table has no source location.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_nvda_rules.py' \
  && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_next_batch.py' \
  && python3 -B middleware/results/dev-loop/a11-1048/check_rules.py
```
