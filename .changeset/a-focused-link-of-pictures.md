---
"@a11ign/foresay": patch
---

A focused link that holds only pictures, such as a logo, is no longer predicted as the first link on the page that has no name. Where the browser has not said which element took the focus, the runtime now guesses by the pictures' `alt` words as well as by the element's text.
