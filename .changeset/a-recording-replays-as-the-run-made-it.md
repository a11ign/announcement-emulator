---
"@a11ign/foresay": patch
---

A runtime started with `AE_RECORD` set now also records what drives its predictor between two events (the clock it read, whether the browser was busy, the sweep results it took), and `replay.py` replays such a recording as the run made it. Nothing changes for a run without `AE_RECORD`.
