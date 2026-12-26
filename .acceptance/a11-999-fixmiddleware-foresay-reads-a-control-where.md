# The Tab past a page's last stop is told as the first one (A11-999)

In agreement mode, a Tab that no `focusin` answers, from the page's last focusable element, is told as its first focusable element, as the fleet's browser goes there with no stop between. Causes, the 5 stops and the pages' before and after are in `middleware/results/dev-loop/a11-999/closing.md`; the replay needs the agents host and is not part of the block. The scenarios that run real NVDA name the agents host's 2026.3.2 layout (its default one is 2026.1.1, which they cannot run on); they skip where that folder is not, and CI's `runtime-nvda` job runs them.

Acceptance:

```bash
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_999_past_the_last_stop.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_silent_tab.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_942_boxes_state.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_797_tab_from_the_caret.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_982_stops.py'
```
