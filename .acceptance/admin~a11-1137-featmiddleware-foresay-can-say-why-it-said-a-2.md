# The history of a missed unit (A11-1137, step 2 of 3)

`python3 middleware/agreement/why.py <out dir> <port> <channel> <i>` replays one unit's page with `AE_HISTORY` on and prints the history of the phrase that stands against it; `miss-groups.md` writes that command under each unit of a saved page.

`test_why.py` makes a pass of the generated pages of `runtime/fixtures/a11-1137`, replays them and reads the answer; that part needs NVDA's source and Node, and skips without NVDA. `EMU_DOWNLOADS`, where unset, names the agents host's folder with the pinned NVDA.

Acceptance:

```bash
env EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_why.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_miss_groups.py'
```
