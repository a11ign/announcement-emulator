Every figure on this page is a DEVELOPMENT figure on SEEN pages (the pages of rounds 2 and 3, and round 4's once it has merged), never the production figure. The pages were read by the fleet before this loop began, and the loop was fitted to them, so their figures flatter the middleware. The production figure is a fresh held-out round, the final exam, which is a separate ticket. Nothing here goes into `supported-versions.json` or the middleware README.

# The development loop (A11-627)

One run fixes, measures, and fixes again, against the fleet captures already committed (`../agreement-round-2/`, `../agreement-round-3/`), instead of one ticket and one fresh round for each batch of fixes.

## One pass

```sh
middleware/agreement/dev_loop.sh <out dir> [--pass <n>] [--no-build]
```

1. Builds the Linux bundle and the package from the working tree (`bundle/build.sh linux-x64`, `pnpm run build`, `npm pack`) and installs them into one project for each build under `~/.local/share/a11ign/dev-loop/projects/<build>/`: Chromium `160.0.8195.19` with `@playwright/test` 1.66.0, and `159.0.8154.6` with 1.65.2. Each project has its own `ANNOUNCEMENT_EMULATOR_PATH` cache (`dev-loop/cache/<build>`), as round three's lesson was.
2. Reads the development pages (`dev-pages.json`, the union of the rounds listed in `rounds.txt`, each page tagged with its round) once in each build, with the DevTools tree and 8 Playwright workers (the corpus project is `fullyParallel`, so Playwright's workers are the shards; 4 when less than 18 GB is free or the load is above 8). A reading whose workers report another Chromium build is not kept. The reports hold third parties' speech and the repository is public (ADR 0047): they stay on the host and are never committed.
3. Scores each round with its own pages file and committed fleet records, with the measure as the rounds ran it (`measure_round.sh`, `round.py report`, `round2_records.py runs` and `bars`, unchanged), and adds the rounds up (`dev_loop.py figure`): the figure against 93%, each round's own figure beside the sum, every class above 1.5% of the units, the top 10 miss causes. It writes `dev-figure.txt` and `dev-figure.json` to `<out dir>`.
4. One run stands for both runs `measure_round.sh` takes (as `check_round3_tab_stops.sh` did), so the spread between two runs, a production-round bar, is not this loop's.

The macOS readings run through `.github/workflows/tab-stops-macos.yml` unchanged (its stamp's `pages:` line names `dev-pages.json`), at pass 0, when the Linux figures first meet the bar, and at the last pass; they are scored by `dev_loop.sh <out> --score-only <readings dir> devtools-macos`.

**The keep rule** (`dev_loop.py keep <before> <after>`): a fix is kept only if the Linux development figure rises on at least one build and falls on neither, and no class's share of a reading's units rises by more than 0.6 points (`round.py`'s `BAND`: what the same pages moved with nothing changed but the run). A move under 1 point is judged on the mean of two runs, never more than two. A dropped fix is reverted and its row says why.

**Done when:** the development figure is at least 93% on every listed reading with no class above 1.5%, or 10 passes are made and the table says what is left and why.

## The table

| pass | cause (fixed, or dropped) | PR | Linux 160 before -> after | Linux 159 before -> after | classes over 1.5% (over 2%) | workers, wall time |
|---|---|---|---|---|---|---|
| 0 | the baseline: main's runtime, read with the harness (the same code read before the harness existed: 160 67.8%, 159 68.7%, so a run moves a figure by about 1 point) | #1 | 68.7% | 68.7% | 160: 7 (7), 159: 7 (7) | 8, 20 min 44 s |

## Pass 0: what the baseline is made of

`pass-0.txt` and `pass-0.json` hold the figure and the class table (counts and page addresses only). 44 of the 57 development pages are in the figure; the 13 others are `no fleet reading`, `other page state` or `not comparable` in their round (their units are not in any figure). Both builds read 68.7% (4225 of 6152 units on 160, 4224 on 159) against the 93% bar, with 7 classes over 1.5% (all 7 over 2%).

What the largest classes are made of, read off the pages (the rows are in `pass-0.txt`; each is a reading of the pass, not a verdict on every page of its class):

* **The page changed since the fleet captured it** (a drift, recorded and skipped): the news and aggregator pages (news.ycombinator.com, independent.co.uk, voanews.com, slashdot.org, nbcnews.com, epa.gov's news list) list other stories now than in their capture, so the same index holds another heading or link. They are most of `no counterpart, stops`, `unexplained, links`, `unexplained, headings` and a part of `no counterpart, links`. The pass cannot tell these from the middleware's own misses (only two passive readings of one page could, and the plan keeps one), so each is a candidate for the owner's fresh capture of the development set.
* **The fleet's page state** (recorded and skipped): the fleet's sweep pressed disclosures open before it read the lists that follow (regex101.com's menus, the government banners' "Here's how you know"), and its Edge scrolled the page, so elements that appear on scroll are in its lists (noaa.gov's "Back to top"). The middleware reads the page it is given and presses nothing.
* **Not yet attributed**: timeanddate.com's table (144 + 56 units on 160). The fleet speaks the table's header cell as its heading alone ("Current Local Times Around the World, column 3, Denver, link"); the live tree's header cell holds the heading and the two "Sort By" and "Cities Shown" selects too, and NVDA's buffer text of that cell (`virtualBuffers/__init__.py`, the `table-columnheadercells` handling) then names the whole of it, so the sweep's 80-character key (`q3/sweep.py` `DEDUPE_KEY_LEN`) is the same for every cell and the list collapses to 108 of 211 links. Whether the fleet's page had no selects there (the page's own state or a drift) or the emulator takes them into the cell is not settled.
* **A reading that depends on the host's load** (noise to be measured, not a cause): costco.com, homedepot.com, zappos.com and walmart.com load their lists as the test's own Tab walk scrolls, so a reading under load (the host runs another ticket's captures beside this one) has fewer headings, form fields and graphics than the same page replayed from a recording (costco.com: 8 headings in the pass, 29 replayed). Two readings of the same code differed by 0.9 point on 160 and 0.0 on 159.

No measure question stands between the figure and the bar yet: the classes are the measure's own.
