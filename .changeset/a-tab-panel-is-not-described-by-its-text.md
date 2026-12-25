---
"@a11ign/foresay": patch
---

NVDA's objects now have their children everywhere, as on Windows, not only while an alert is spoken. A tab panel or a `role="dialog"` element is no longer treated as NVDA's `Dialog` object, so it is not described by all its text. A `<dialog>` with no role, a `role="alertdialog"` and a `role="alert"` are now described by their text, as NVDA's own rule has it; this has not been checked against a recording of real NVDA.
