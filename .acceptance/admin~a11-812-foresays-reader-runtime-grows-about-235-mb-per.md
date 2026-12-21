# A11-812: the reader releases each virtual buffer the next one replaces

The emulator's `VBuf_destroyBuffer` did nothing and `LiveDoc.refresh` never called it, so every read of a page's tree added a whole buffer to the reader's memory. It now forgets the buffers a read replaces.

The first command runs anywhere. The second needs NVDA's source and a Python to boot it with: set `EMU_DOWNLOADS` to an installed Foresay bundle (without one the test skips, and says so).

Acceptance:

```bash
python3 -m unittest discover -s emu/gatefixes -t emu/gatefixes -p 'test_buffers.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_812_buffers_released.py' -v
```
