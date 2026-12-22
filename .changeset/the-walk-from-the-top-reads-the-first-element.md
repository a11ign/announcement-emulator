---
"@a11ign/foresay": patch
---

When a list is long enough that the sweep goes back to the top of the page, the first element of the page is now read when it belongs to the list, as the capture worker reads it, where before it was skipped. A run with a step plan (`AE_SWEEP_PLANS`) does so only where the plan's `head` key says the recorded capture did.
