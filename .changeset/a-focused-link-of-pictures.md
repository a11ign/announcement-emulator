---
"@a11ign/foresay": patch
---

A focused link that holds only pictures, such as a logo, is no longer predicted as the first link on the page that has no name. Where the browser has not said which element took the focus and the element has no other name, the runtime now guesses it by its pictures' `alt` words. Dialog and error reports are unchanged.
