---
"@a11ign/foresay": patch
---

A drain no longer waits for ever for a sweep that never comes. A sweep sent to the sweeper process that gives no result within its time limit (`SWEEP_WAIT`) ends the sweeper, and the sweeps still out are told as `sweep-skipped`, so the run's report is made. A tree that could not be sent to the sweeper at all (its JSON could not be made, say) is told as not made at once, and no longer stays out silently.
