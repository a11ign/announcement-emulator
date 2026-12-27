---
"@a11ign/foresay": patch
---

Foresay no longer says "off screen" of an element the window scrolled into view as the Tab key focused it, where the next Tab scrolled back before the page's tree was read.

It also now counts a box in a shadow tree as cutting off what is slotted into it, both for this note and for the two that already asked (`cutOff`, `carriedAway`).
