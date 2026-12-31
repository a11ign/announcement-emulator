# A focused frame is judged by the window as the stop before left it

The browser scrolls to nothing as it gives a frame the focus. Where the reading of the stop before is newer than the tree in force at the key, `off screen` of the frame's document is judged by that reading's window. A frame that a box cuts off inside the tree's own window stays off, and a frame fixed to the window is answered by the tree.

Two gaps are left. A frame inside a box that itself scrolled for the stop before is still placed as the tree has it. A stop before that was itself in a frame of another site says nothing of the page's window, so the last one that did is used.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_frame_window
```
