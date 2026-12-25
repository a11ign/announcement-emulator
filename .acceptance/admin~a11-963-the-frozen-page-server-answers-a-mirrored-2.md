# 18182 is captured again and served with its search frame drawing

`https://www.census.gov/` (18182) has `mirrored_root_paths` and one router edit on, its two fleet records are replaced by captures of the page as now served (on the host, named by hash in `host-records.json`), and Foresay's walk types into a frame's field where that comes first, as the fleet's edit-field key does.

The block runs the unit tests and the field tests, then loads the saved page in a plain Chromium. The saved page is on the agents host only (ADR 0047): elsewhere `search_field.sh` says it did not check and exits 2.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round2_records.py'
sh -c 'cd middleware/sample-suite && ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=field a11-963'
sh middleware/results/dev-loop/a11-963/search_field.sh
```
