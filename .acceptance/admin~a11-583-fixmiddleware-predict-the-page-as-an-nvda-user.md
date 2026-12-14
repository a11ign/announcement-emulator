# A11-583: the cookie banner's state is recorded and held equal

A consent banner changes what is on a page, and the agreement measure compared one state with the other and called the difference the emulator's. Every fleet and passive reading now records the banner as `open`, `dismissed` or `none`, with how it was told (`middleware/agreement/banner_state.py`); a page whose two sides differ is `other page state` and its units leave the figure; `round.py` lists each differing one as `page state` and refuses a compared page with no recorded state. The rule and its reason are in `docs/playwright-middleware-spike.md`, the re-score of the two pages in `middleware/results/banner-state/README.md`. Round one's fleet records were never committed, so the re-score reads the fleet again; what round one did commit, its misses, is held against both walks by `middleware/agreement/round_one_misses.py`.

The block below runs the runtime's and the agreement tooling's tests. `test_banner_state.py` and the `PageState` tests of `test_round.py` need no NVDA and no browser: they read states from units quoted from the fleet's captures and from made-up readings. The captures of the live pages are not repeatable in this block.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
```
