---
"@a11ign/foresay": patch
---

On a busy machine a focus move is no longer told by guesswork after 1.5 s: while the browser is reading the page, Foresay goes on asking it which element took the focus, for 20 s at most, and it keeps the elements of the last 1,024 moves and not 64. A `keyup` that a page's script dispatches is no longer taken for your test's first key, which could leave content drawn after it out of the page's lists.
