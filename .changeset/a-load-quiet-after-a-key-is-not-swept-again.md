---
"@a11ign/foresay": patch
---

A page that goes quiet only after the test's first key is no longer swept a second time in the middle of the test. That sweep could list a menu the test's own Tab had opened, and leave out what stood after it. The keys of a replaced browser are also forgotten, so a dialog that holds the focus in the new browser is read as a dialog and not as though the test had already pressed a key.
