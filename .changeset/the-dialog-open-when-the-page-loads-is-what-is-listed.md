---
"@a11ign/foresay": patch
---

An `aria-modal` dialog that takes the focus as the page loads is now listed as what the load is read from, as the screen reader on the boxes reads it: the capture leaves a dialog that was open when it began, and sends it no Escape. This replaces what the earlier note on a timed `aria-modal` notice says, that the page is listed. The page is still listed where the focus in such a dialog is in a field that takes typing, where the focus came into it only after a key, and where it opens more than 10 seconds after the load.
