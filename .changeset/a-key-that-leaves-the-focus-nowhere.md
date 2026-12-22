---
"@a11ign/foresay": patch
---

A key that leaves no element with the focus no longer raises `KeyError`. No focus event is predicted for it, as the browser raises none. This was seen on the Enter a sweep presses on a collapsed control.

The new behaviour needs a runtime bundle built from this change.
