---
"@a11ign/foresay": patch
---

A page with a dialog open as it loads, such as a cookie banner, now has its `load` sweep in the report. It was dropped when the dialog's sweep had already walked the same tree, so the report listed the page's headings, links, landmarks, form fields, graphics and lists under `dialog` only. Both sweeps are now listed. The tree is walked once for the two when nothing about it changed in between, and a second time when it did.
