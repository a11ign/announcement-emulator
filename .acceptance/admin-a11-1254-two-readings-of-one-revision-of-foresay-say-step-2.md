# A node keeps its ID from one read to the next (A11-1254, step 2)

The ID NVDA knows a node by is made from the page's own number for it, not from its place in the tree. The tests boot NVDA, and skip without its source at the pinned version (`setup.sh`, `$EMU_DOWNLOADS`).

Acceptance:

```bash
cd middleware/runtime && EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -m unittest test_a11_1254_same_node test_a11_1254_state_of_an_ancestor
```
