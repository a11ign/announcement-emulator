---
"@a11ign/foresay": patch
---

A page that goes quiet only after the test's first key is no longer swept a second time in the middle of the test. That sweep could list a menu the test's own Tab had opened, and leave out what stood after it. A replaced browser's keys are also forgotten, so they no longer stop the new browser's pages from being swept again when they change.
