# Milestone 5: recording, replay, comparison and reporting (A11-1210)

[decision.md](decision.md) is the decision, [map.md](map.md) the dependency map, [middleware/docs/recordings.md](../../middleware/docs/recordings.md) the user's page.

## Checklist

- [x] Step 1: typed text can be masked in the engine (`main.py --mask-typed`).
- [x] Step 2: `foresay record` and `foresay replay`, and the format, version 1.
- [x] Step 3: `foresay diff` and `foresay report`, with `compareRecordings` and `htmlReport` in the library.

## Changed packages and what depends on what

`@a11ign/foresay` and its runtime changed; `@a11ign/foresay-playwright` did not. Nothing is published.

```
foresay record ──> session ──> engine (main.py --mask-typed) ──> browser
       │
       └──> .foresay file ──> replay ──> (--recompute) engine's replay.py
                        ├──> diff    (comparison/)
                        └──> report  (html-report/) ──> .foresay.html
```

`diff` and `report` read the file alone: no engine, no browser, no dependency of the package.

## Check it

`<layout>` is a bundle's full layout (`middleware/bundle/build.sh linux-x64 <dir> --full-dir <layout> --layout-only`), `<bundle>` a built one (`middleware/bundle/build.sh linux-x64 <bundle>`).

```bash
cd middleware && pnpm exec rstest run src/recording src/comparison src/html-report src/public-surface.test.ts src/user-docs.test.ts
cd runtime && EMU_DOWNLOADS=<layout> python3 -B -m unittest -v test_a11_1210_masked test_a11_1210_record test_a11_1210_report
cd .. && core-check/core-check.sh <bundle> /tmp/core-check.log
```

## What was run

On 2027-01-02, Linux x64, Chromium 161.0.8219.4, NVDA 2026.3.2.

- Real browser and runtime: `test_a11_1210_report.py` over the test site and a changed copy of it. `core-check.sh`, which records, replays, compares and reports from the packed package with no Playwright.
- Real browser, a recording made by hand: a hostile file's report loads nothing and runs nothing, where the same markup unescaped does both.
- The report, at 360 and 1280 pixels wide, light and dark: axe-core found no violation. It could not decide colour contrast in the dark, which is the browser's own colours.

## Not run

macOS and Windows. Linux arm64. No screen reader was used on the report.

## Exceptions

- What a recording can still hold is listed under "What can remain" in the user's page.
- The report was checked with axe-core by hand, and no test runs it.

## Rollback

Revert the three pull requests, newest first. A session that is not recorded starts and behaves as before each of them.
