---
"@a11ign/foresay": patch
---

The reader needs less memory on heavy pages. It keeps several reads of each page's tree, and now keeps one copy of what two reads in a row have in common. What it predicts is the same.
