# A11-1003, step 1: 18170 and 18514 captured again

Development figures on seen pages (ADR 0047). Counts, kinds and places only.

## The rule, written before the first job was submitted

* **18170** is captured prepared (`frozenPage` in the request, never `holdTimers`), two passes on two boxes, `--passes 2 --steps 600 --probe typing,dialog`. **18514** the same, plain (no body file). A small smoke capture on the same boxes runs directly before.
* **What counts** is `agreement/recapture_verdict.py` as it is on `main`, with `owner-11`'s readings of both builds. For 18170 one thing more: the last thing done to the page before the first sweep must leave it prepared. A capture with an NVDA+F5 before the first sweep that has `documentReplaced: true` and no `frozenPage` mark after it does not count.
* **One second try for each page, no more.** If 18514's first try fails because NVDA+F5 replaced the document, its second try runs on worker 0.30.22 on trial on two boxes (A11-997), which are put back with a read-back.
* **The verdict decides.** `replace`: the new pair is stored. `varies` or `stays`: the stored record stays. The 5% limit is not changed.
