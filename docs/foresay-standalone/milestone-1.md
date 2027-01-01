# Milestone 1: the session and event contract (A11-1206)

[decision.md](decision.md) is the decision, [map.md](map.md) the dependency map.

## Checklist

- [x] Step 1: the decision, the map and the baseline.
- [x] Step 2: the engine can serve a long session (a protocol number, a second drain, a closed page let go).
- [x] Step 3: `launch`, events, drain and close, in a real browser with the pinned runtime.
- [x] Step 4: a browser somebody else launches (`expectBrowser`), and a consumer with no Playwright.

## Check the session

```bash
cd middleware && pnpm exec rstest run src/session src/core-package.test.ts src/user-docs.test.ts
middleware/bundle/build.sh linux-x64 "$R/bundle" --full-dir "$R/full" --layout-only      # from the repository's root
cd middleware && EMU_DOWNLOADS="$R/full" python3 -m unittest discover -s runtime -t runtime -p 'test_a11_1206_*.py'
```

`core-package.test.ts` is the consumer with no Playwright. The last command drives a real browser with NVDA: `launch` (`test_a11_1206_session.py`) and `expectBrowser` (`test_a11_1206_expected.py`).

## What changed

Only `@a11ign/foresay` (`middleware/`) and its runtime. [The SDK quick start](../../middleware/docs/sdk.md) is what a user reads.

Compatibility: `withAnnouncements`, the reporter and the report are as they were. The package root exports `foresay` in addition. `@playwright/test` is still a required peer, and the root's types still need it: only `@a11ign/foresay/core` is free of it, until the Playwright files move (A11-1208). A consumer without Playwright therefore installed with `--omit=peer --legacy-peer-deps`, until [milestone 2](milestone-2.md) made the peer optional.

Still open, and not part of this milestone: finding a browser for `launch`, and the commands (A11-1207); attaching to a browser that is already open (A11-1209).

## Check the public surface

```bash
cd middleware && node --test src/public-surface.test.ts agreement/suite-reports.test.ts
```

## Compare the sample suite over two trees

Build each tree's bundle (`middleware/bundle/build.sh linux-x64 <out> --full-dir <bundle> --layout-only`), then run this in each, with `R` a new folder outside the repository:

```bash
cd middleware && pnpm run build && pnpm pack --pack-destination "$R"
cp -R sample-suite "$R/consumer" && cp -R runtime "$R/runtime"      # some tests read ../../../runtime/page_script.py
cd "$R/consumer" && npm i "$R"/*.tgz @playwright/test@1.66.1
ANNOUNCEMENT_EMULATOR_BUNDLE=<bundle> npx foresay test --config playwright.plain.config.ts --project=fixtures --project=contexts --project=misses --project=site-isolation --project=fields
node <repository>/middleware/agreement/suite-reports.mjs write test-results/report.json "$R/summary.json"
node <repository>/middleware/agreement/suite-reports.mjs compare <before>/summary.json <after>/summary.json
```

The `field` project is left out: it holds the walk's helpers to local pages and is not about what Foresay attaches.

**Two runs of one tree are not the same.** On 2027-01-01, at `eb21c221`, two runs of the commands above (142 tests, all passed) differed in 16 tests: 7 of 111 in `fixtures`, 4 of 24 in `misses`, 4 of 4 in `fields` and 1 of 1 in `site-isolation`. Among them were timeline lines in another order, events told in one run and not in the other, and a page with no speech at all in one run. So run the tree before the change twice, and read a difference only in a test that is the same in those two runs.

## Figures before the session

Linux x64, 16 cores shared with other work, Chromium 161.0.8219.4, NVDA 2026.3.2, `eb21c221`.

| Figure | Direct probe: medians of two sets of 5 (range of all 10) | Sample suite (`run.json`, 2 workers) |
|---|---|---|
| Engine boot | 613 and 1305 ms (579 to 3514) | 520 to 4002 ms, 5 runs |
| First prediction, from starting the engine and the browser together | 863 and 1669 ms (816 to 4450) | not in `run.json` |
| Memory at rest, the engine and its processes | 152 MiB in all 10 | not in `run.json` |
| Drain | 251 ms in both (251 to 261) | 290 to 391 ms with the `field` project (3 runs), 41 to 66 s without it (4 runs) |

Boot and first prediction move with the host's load, which was not controlled: compare a before and an after taken together, not against this table alone.

The suite's drain is the time the runtime still needed for its queue when the last test ended. The `field` project's tests, run last, gave it that time.

The direct probe, which needs no Playwright package:

```bash
python3 docs/foresay-standalone/measure.py <bundle> <chromium> 5
```

## Figures after the session

The same host and Chromium, on 2027-01-01, under a load of about 14. "Before" is the runtime of `eb21c221` and "after" the runtime with the session, both over one bundle layout, taken in turn; medians of 5 runs in each of two sets.

| Direct probe (`measure.py`) | Before | After |
|---|---|---|
| Engine boot | 826 and 2177 ms | 560 and 776 ms |
| First prediction | 1105 and 2622 ms | 838 and 1034 ms |
| Memory at rest, the engine and its processes | 149 MiB | 150 MiB |
| Drain | 251 ms | 251 ms |

The differences in boot and first prediction are within what the load moves them. The session's work is not meant to make anything faster.

| A session of the SDK (`measure-sdk.mjs`), which has no "before" | Two sets |
|---|---|
| `launch` resolves | 1406 and 837 ms |
| First speech of the local site, from `launch` | 1664 and 1017 ms |
| Memory at rest, the engine and the browser together | 1306 MiB |
| Drain | 252 and 251 ms |

```bash
node docs/foresay-standalone/measure-sdk.mjs <bundle> <chromium> 5
```

## Not run

macOS and Windows. Linux arm64.

## Rollback

Each step is one pull request, and they are reverted newest first. Step 4 adds `expectBrowser`, the engine's message for a closed page and a guide: reverting it leaves `launch` as it was. Step 3 adds the session beside the reporter, step 2 changes the engine and step 1 adds documents, tests and one script. The Playwright path does not use the session until A11-1208 builds the reporter on it.
