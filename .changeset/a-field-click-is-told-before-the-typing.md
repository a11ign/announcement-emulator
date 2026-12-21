---
"@a11ign/foresay": patch
---

A field the test clicked and then typed into is told as it was when the typing began. A test types a few milliseconds after the click and a read of the page takes longer, so the words of the click used to be those of a page read across the typing: the field said what had been typed into it (`123456`) and what the page made of it (`invalid entry`). The click now takes the newest read that ended before the first key and holds the same element.
