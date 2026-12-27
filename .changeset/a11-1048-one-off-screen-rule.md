---
"@a11ign/foresay": patch
---

Foresay says `off screen` by Chromium's own rule: each box that clips a focused element is walked up to the window, as the browser does it. A control cut off by a shut or scrolled box, or only touching the window's edge, is now told as off screen, and a link of no size around an image is no longer.
