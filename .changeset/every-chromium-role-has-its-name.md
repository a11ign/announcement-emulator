---
"@a11ign/foresay": patch
---

Every role of Chromium's enum now has its name. 29 of them were read as `unknown`, among them a `<section>` with no name (read as a pane, and now a section), `<sub>`, `<sup>`, MathML and a menu's separator. A `<math>` formula keeps its words, since no math provider is ported to say it.
