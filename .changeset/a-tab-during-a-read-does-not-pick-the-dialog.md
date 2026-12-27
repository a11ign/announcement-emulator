---
"@a11ign/foresay": patch
---

A page whose test pressed Tab while the page was still being read is no longer predicted as its cookie dialog alone. On a slow host the Tab could move the focus into a dialog during that read, and the `load` sweep then listed only the dialog: no headings, no landmarks, and only the dialog's links. A sweep that is made from a dialog now says so in its `tree.rooted`: whether the dialog had the focus before the first key, and how many headings, landmarks, links, form fields, lists and graphics are outside it.
