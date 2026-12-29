---
"@a11ign/foresay": patch
---

The runtime's own recording (`AE_RECORD`, used to work on Foresay) is no longer unreadable after a run with more than one worker: each runtime writes a file of its own (`walk.jsonl.gz`, `walk-2.jsonl.gz`), and a recording that is already there is left as it is. Nothing you see changes.
