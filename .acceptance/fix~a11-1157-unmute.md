# The browser's own mute button is worded as Edge words it (A11-1157)

Edge 156 names the mute button in its own video and audio controls `un-mute` where Chromium names it `unmute`; `node_facts.py` `edge_words` gives it Edge's name. It is told from a page's button by the `pseudo` attribute the browser puts on its own, so a page that writes that attribute and the name `unmute` on a button of its own gets Edge's word as well.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1157_edge_words
```
