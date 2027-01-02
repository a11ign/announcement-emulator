---
"@a11ign/foresay": patch
"@a11ign/foresay-playwright": patch
---

A test that pressed a key or loaded a page before Foresay was listening now says so, with how late Foresay was, and so does a test that typed and had no character heard. With `--report-focus`, a focus the walk passed over is named by its own move, so a stop told in the same millisecond is no longer marked with it.
