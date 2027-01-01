---
"@a11ign/foresay": patch
---

Where two of a page's events have the same millisecond, their order is now the order the page made them in. A focus move made just before `Control+Home` could be taken for one made after it, so that the next Tab was no longer predicted from the top of the page.
