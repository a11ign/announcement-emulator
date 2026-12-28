---
"@a11ign/foresay": patch
---

`off screen` is measured from the boxes Chromium's accessibility tree holds, as Chromium measures it: a box the tree ignores, such as a plain `overflow: clip` wrapper of blocks or a visually hidden `span`, no longer cuts off what it holds. Inside a box scaled to nothing, a clip no longer leaves a 1 px strip behind.
