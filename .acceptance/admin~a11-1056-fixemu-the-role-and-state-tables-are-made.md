# The role and state tables are proven for each listed Chromium build and each the reading scripts run (A11-1056, step 1 of 2)

`python3 emu/gen_tables.py add <build>` reads that build's Chromium source and records the build in `emu/tables.json` only when its tables and the four ported functions are those already there. A test fails on a listed or read build with no record, `compare_builds.py --list` refuses one, and the bundle's `bundle.json` lists the builds. No speech changes: the five builds' tables are the committed ones.

Acceptance:

```bash
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_build_tables.py'
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_bundle.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_builds.py'
```
