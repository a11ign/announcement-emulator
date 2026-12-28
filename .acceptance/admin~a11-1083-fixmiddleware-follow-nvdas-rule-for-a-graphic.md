# A graphic with no name in a link: Chromium's linked state and NVDA's own rule (A11-1083)

Chromium marks an image in a link with an address as linked (`ax_node_object.cc` `IsLinked`, a canvas left out by `AXObject::IsImage`), and NVDA's `gecko_ia2.cpp:1043-1046, 1256-1272` then decides: left out under a named interactive node, else kept. Foresay follows both, in place of three exceptions. The expected words are the fleet NVDA 2026.3.2's, over six generated pages. The readings of the named pages are in `middleware/results/dev-loop/a11-1083/graphics.md`; they need the agents host and are not part of the block.

Acceptance:

```bash
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1083_graphics.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_pictures.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_pseudo_element_image.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_image_prompt.py'
```
