---
"@a11ign/foresay": patch
---

A formula is now said as NVDA says it: Foresay runs NVDA's math provider, MathCAT, over the MathML the browser gives. Before, the parts of a `<math>` element were read one after another (one half as "1", "2"), and an `<img role="math">` was silent. On Linux MathCAT needs glibc 2.34 or later: on an older one Foresay warns and says nothing of a formula.
