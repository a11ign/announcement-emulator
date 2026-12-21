---
"@a11ign/foresay": patch
---

A page that navigated while Foresay was still putting its listener in is now heard. The new document had no listener, so none of its key presses or focus moves reached Foresay, and the test's report was nearly silent. Foresay now sees that the navigation ended the install and runs the listener again. This needs a runtime bundle built from this change.
