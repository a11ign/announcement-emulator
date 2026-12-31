# The browser's own mute button is worded as Edge words it (A11-1157)

Edge 156 names the mute button in its own video and audio controls `un-mute` where Chromium names it `unmute`. A node named `unmute` that is inside a video or an audio, and that the DOM snapshot has no element for, is the browser's own button and gets Edge's name (`axtree.py`, `node_facts.py` `edge_words`).

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1157_edge_words
```
