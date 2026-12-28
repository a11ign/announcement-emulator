---
"@a11ign/foresay": patch
---

A new option, `followNvdaFocus` (off by default): where NVDA's Tab goes to another element than the browser's own Tab would, the Tab is held in the page until that element has the focus, and the report says so, once the element was seen to take it. An element in a frame of another origin is not moved to: the report has an error that names it. Foresay also follows NVDA's `Control+Home` in every run: the cursor goes to the top, so the next Tab is taken from there, as NVDA takes it.

Two readings of a focused element are NVDA's now: an unnamed focusable list, or another element Chromium names only while it has the focus, is said with what it holds, and `aria-keyshortcuts` is said.
