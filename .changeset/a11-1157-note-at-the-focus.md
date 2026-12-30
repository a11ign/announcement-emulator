---
"@a11ign/foresay": patch
---

A control that its page changes as it takes the focus, such as a combo box whose list opens then, is announced as NVDA finds it: it is no longer said `collapsed` because the state was read before the page's own focus handlers had run.
