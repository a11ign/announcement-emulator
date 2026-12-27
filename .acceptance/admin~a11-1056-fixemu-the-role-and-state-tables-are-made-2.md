# Every role of Chromium's enum has its name, and each build's enum is held to `roles.json` (A11-1056, step 2 of 2)

`gen_roles.py` skipped each enum line that starts with `[MinVersion=N]`, so 29 roles were read as `unknown`. It now reads all 214 and fails on an entry it cannot read. `emu/gen_tables.py add` compares a build's role numbers with `roles.json` and records their hash, and the test of the record fails where they differ.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1056_roles.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_axtree.py'
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_build_tables.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_builds.py'
```
