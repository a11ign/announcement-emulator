# The combo box test waits for what the page does

`test_a11_1142_after_the_turn` presses the next Tab once the combo box has gone through its case's states, holds the runtime's reading back until then, and no fixed wait decides what it reads. A new class serves the page with its 50 ms put off to 400 ms.

The block needs a Chromium, `middleware/node_modules` and the pinned NVDA's source (`EMU_DOWNLOADS`). It fails where a test is skipped.

Acceptance:

```bash
bash -c 'cd middleware/runtime || exit 1; out="$(EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" AE_TURN_LOADS=1 python3 -m unittest -v test_a11_1142_after_the_turn 2>&1)"; s=$?; echo "$out"; [ $s -eq 0 ] && ! grep -qF skipped <<< "$out"'
```
