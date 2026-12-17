# A11-645: one queryable table of every unit

`middleware/agreement/units/` builds one table of every unit of a pass (Parquet, queried with DuckDB) and a static page per reading. The reading records, in agreement mode only, where each focus move's element was and what the page
computed. The tables and pages hold third parties' words, so none is committed: the checks below use made-up rows. The run of the `smooth-scroll` query on a real reading is quoted in the pull request.

Acceptance:
```bash
set -eu
# the builder (each column, each rule of `whose`, a reading without geometry, a build that cannot read an input) and the page per reading
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_build_units.py'
# the geometry and the page facts: made-up trees and a made-up page
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_focus_geometry.py'
# the Parquet, every saved query and the README's names of them, and the report's two new fields
cd middleware
pnpm install --frozen-lockfile
npx rstest run agreement/units/units.test.ts src/format.test.ts
```
