---
"@a11ign/foresay": patch
---

Where two of a page's keys and focus moves have the same millisecond, the order the page made them in now decides which came first. A focus move made just before `Control+Home` could be taken for one made after it, so that the next Tab was no longer predicted from the top of the page.
