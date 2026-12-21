# A11-770, 18501: the suite's browser prefers reduced motion, as the fleet's does

Counts, ports and kinds only (ADR 0047). Rows: `units.jsonl` of readings `a770-5a`/`5b` (base: `main` without #185, which is why 18174 reads 9 in every one of them) and `a770-7a`/`7b`.

## Cause (read raw)

18501's carousel (a Splide) reads `Start autoplay` and `Go to last slide` for the fleet at its first reach and in its form-field sweep (no focus on it yet), and `Pause autoplay` and `Previous slide` for Foresay. The fleet's Edge is launched with `--force-prefers-reduced-motion` (`screenreader-worker` `src/clean-capture.ts`, `CALM_LAUNCH_ARGS`, used by `src/browsers.ts`), and Splide's own option `reducedMotion: { autoplay: "pause" }` starts a paused carousel at its first slide when that is set. Foresay's units record `reducedMotionNoPreference: true` on every page. Not focus and not the pointer: in the same browser a Tab walk and a mouse move left the label `Pause autoplay` throughout; with the preference set the label is `Start autoplay` from load and the previous button is `Go to last slide`, as the fleet read.

## Fix

`sample-suite/base.config.ts` sets `use.reducedMotion: "reduce"` for every project, as the fleet's launch does. `tests/field/reduced-motion.spec.ts` asserts `prefers-reduced-motion: reduce` matches (fails on the base). Live probe of 18501 under the config: `Start autoplay` / `Go to last slide`.

## Measure (SHARDS=8, both builds, development and exam 4 against the recapture)

| | development 160 / 159 | exam 4 160 / 159 | combined 160 / 159 |
|---|---|---|---|
| base `a770-5a` | 97.9% / 97.6% (159: 77 pages) | 98.4% / 98.7% | 98.0% / 97.8% |
| base `a770-5b` | 97.9% / 97.8% | 98.5% / 98.5% | 98.1% / 98.0% |
| `a770-7a` | 97.7% / 98.0% | 98.8% / 98.8% | 97.9% / 98.2% |
| `a770-7b` | 98.0% / 97.9% (59 pages) | 94.5% / 98.8% | 97.2% (83 pages) / 98.1% |

18501: 6 -> 1 (160) and 6 -> 1-2 (159) in-figure misses in both readings (the carousel's three button stops and two form-field items). 18113 3 -> 0-1 on both builds (also a reduced-motion page). `7b`/160 lost a page group (18539 shows 103 misses and 83 pages compared, as `4b`/160 did earlier): that reading is not read for the figure. 160's dip in `7a` (97.9%) is 18146's `off screen` swing (19 misses there; 1, 2 in `5a`/`5b` and 9, 8 in `6a`/`6b` with no change of rule): geometry of a page the two sides place either side of the window's edge. Combined 159 rises in both readings (98.2, 98.1 against 97.8, 98.0).

## What is left on 18501

`Skip to main content ... off screen` (1 unit, the fleet's window's edge) and the slide's text at stop 25 (a slide that the first slide shows: not read raw).
