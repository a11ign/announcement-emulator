Counts and addresses only (ADR 0047). A DEVELOPMENT reading on SEEN pages, never the production figure.

# A11-779: a stop is `invisible` only if it was hidden when it had the focus (kept: a fix the development set cannot measure)

**The change.** The page's `focusin` says `shown` (`checkVisibility({visibilityProperty: true})` and no `aria-hidden="true"` on the element or an ancestor; `null` if the check threw). `predict.py` `focused_on` drops `invisible` from the focused node, and from no other, when `shown` is `true`. A `false`, `null` or absent field changes nothing.

**The keep rule.** One recording (`dev_loop.sh --pass a11-779-invisible --primary-only --record`, build 160.0.8195.19, 1 worker, 45 min 29 s, 84 pages compared), replayed by `replay_pass.sh` with this predictor and with `HEAD`'s `predict.py` (the capture side the same; deterministic, so a single run each):

| | units that agree | figure |
|---|---|---|
| main's predictor | 9888 of 10083 | 98.1% |
| with the change | 9888 of 10083 | 98.1% |

`dev-figure.json` is identical on both sides. `dev_loop.py keep` says drop only because the figure rose on no build; no class fell or rose. The 60 development pages' figure is 7507 of 7671 both ways. Six misses of production-exam-4 (a11-765) change their cause label from page state to another (page state 132 -> 126) with the same count of agreeing units. No unit of page 18107 changed from a miss to an agreement.

**Why it is kept.** As pass 18 (A11-640): the recording holds no late tree for the stops of 18107 (as A11-671 found, those depend on timing), so the set cannot measure the fix, and nothing fell. The deterministic tests prove it (`test_a11_779_shown_on_focus.py`, `test_cdp.py` `WhetherAFocusedElementIsShown`). Unchecked live: a real late tree on northwestern.edu.

**After the recording.** The review found that `closest` stops at a shadow root, so the listener now also walks up through the shadow hosts (`aria-hidden` on a host). That only turns a `shown: true` into `false`, i.e. it clears fewer states. It was made after the recording and is covered by the stand-in test only (`data-in-hidden-host`), not by the replay.
