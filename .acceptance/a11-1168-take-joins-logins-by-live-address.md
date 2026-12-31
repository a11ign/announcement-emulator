# `take` joins the password check to the selection by the page's live address (A11-1168)

`production_exam.py logins` is run on `frozen-pages-real.json`, so `logins.json` is keyed by each copy's served address, while `take` looked a page up by its live one: a page with a visible password field was never dropped. `take` now reads that file too (a new argument after `logins.json`), joins on each page's `live`, and stops where a page the gate kept has no answer.

The last command reads exam 8's home, where it is on the host, and prints no address: the same pages are taken, in the same order.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam*.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_wide_set.py' && PYTHONPATH=middleware/agreement EXAM=production-exam-8 python3 -B -c 'import os, sys, production_exam as pe; h = os.path.expanduser("~/.local/share/a11ign/production-exam-8/"); os.path.exists(h + "selection-60.json") or sys.exit(print("host check skipped: the exam home is not on this host")); l = lambda n: pe.load(h + n + ".json"); t = pe.take_first_passing(l("selection-raw"), l("check-with-page-check"), pe.by_live_address(l("logins"), l("frozen-pages-real-all")), most=60, interleave=True); got, want = [[p["address"] for p in x["sample"]] for x in (t, l("selection-60"))]; assert got == want, "exam 8 takes other pages"; print(len(got), "pages, as exam 8 took them")'
```
