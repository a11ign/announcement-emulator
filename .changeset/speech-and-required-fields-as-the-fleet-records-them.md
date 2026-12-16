---
"@a11ign/foresay": patch
---

Two differences from what NVDA's log holds are gone. The zero-width mark U+FEFF counts as white space in predicted speech, as it does in the log the fleet records through, so text such as "of Coltsville" no longer keeps the mark. And a `required` searchbox, select or radio button is now said to be required: the browser's DevTools tree leaves that off for them.
