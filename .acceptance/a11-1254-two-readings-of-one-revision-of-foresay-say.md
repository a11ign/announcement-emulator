# A state is said only where it changed (A11-1254, step 1)

`LiveDoc.settle` offers a state change to an ancestor of the focus only where that ancestor's own states differ from the tree it was last offered.

The test boots NVDA, and skips without its source at the pinned version (`setup.sh`, `$EMU_DOWNLOADS`).

Acceptance:

```bash
cd middleware/runtime && EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -m unittest test_a11_1254_state_of_an_ancestor
```
