# With typed text masked, nothing is written before the mask has heard what was typed (A11-1301)

A tree, an event, a page's facts and a scope message are held until each DevTools session has answered a question asked after them; where an answer cannot be had, their texts are bullets (`middleware/runtime/typed_order.py`).

`test_a11_1301_typed_order.py` needs no browser: it drives the real connection class over a stand-in socket, then the real mask and a real recording, in the orders that leaked. One of its tests needs the pinned NVDA (`EMU_DOWNLOADS`) and skips without it.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1301_typed_order.py'
```
