---
"@a11ign/foresay": patch
---

A frame that was loaded before Foresay had set its listener up, and whose page had replaced `window.dispatchEvent`, is no longer said on stderr to be unheard while it is heard. A frame that runs no script (a sandbox without `allow-scripts`) reached that late is left as one reached in time. This needs a runtime bundle built from this change.
