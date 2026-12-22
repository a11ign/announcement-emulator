---
"@a11ign/foresay": patch
---

A slow page is read and swept to its end. The read before a sweep was cut off after 60 s, and the sweeps after 120 s, so what a page listed depended on how fast the machine was. They now end on their step limits, with one limit of 15 minutes for the whole job as a last resort (a sweep that never answers is now given up on after 16 minutes, not 5), and each sweep in the report says how its reading ended (`readThrough`).
