---
"@a11ign/foresay": patch
---

On a busy machine, where Foresay falls behind the browser, it now decides by when things happened and not by when it got round to them: a page that had gone quiet is swept, and swept again when it changes, and a focus move is told from the page as it was being read as the move was made. A focus move the browser never explained is no longer matched to an element by its name: the report says "the browser was too busy to say which element took the focus" (`lostEvents`, cause `unanswered`).
