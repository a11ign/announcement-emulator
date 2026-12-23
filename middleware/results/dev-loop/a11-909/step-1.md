# A11-909, step 1 of 4: a Tab that moves nothing is a stop

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

Replayed with `replay_pass.sh --only 18107,18140,18180,18181` from the recordings of the full pass `owner-3` (commit `3542d93`, the base of this change), in 159.0.8154.6 and 160.0.8195.19. BEFORE is that pass's recorded reading, AFTER the replay with this change.

## Before and after (agreed / units)

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18107 | 319 / 326 | 320 / 326 | 311 / 326 | 314 / 326 |
| 18140 | 144 / 151 | 147 / 151 | 144 / 151 | 147 / 151 |
| 18180 | 97 / 106 | 99 / 106 | 94 / 106 | 96 / 106 |
| 18181 | 124 / 127 | 127 / 127 | 124 / 127 | 127 / 127 |

No guard page of the replayed recordings changed. 18149 was not compared on either side: it has no fleet reading.

## Cause A, the 12 stops with no Foresay text on both builds

| page | stops | what has the focus | with no Foresay text, after | agreed units gained (159, 160) |
|---|---|---|---|---|
| 18107 | 6 | the document | 0 counted as `no counterpart` | 1, 3 |
| 18140 | 3 | a combo box | 0 | 3, 3 |
| 18180 | 1 | an editor | 0 | 2, 2 |
| 18181 | 2 | an editor | 0 | 3, 3 |

A gain can be larger than the page's count: a stop told in its place also puts the stops after it back in order.

## What is left on 18107

A stop is told only from a tree whose read began at the Tab or later, and before the next key. On 18107 a tree takes 240 to 550 ms to read and the walk presses Tab about every 330 ms, so several of the six have no such tree. Those Tabs stay silent and are counted (`untoldTabs`). The measure then matches the stops that are told against the fleet's out of place:

| 18107, `stops` | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| `no counterpart` | 6 | 0 | 6 | 0 |
| `unexplained` | 1 | 0 | 1 | 0 |
| `order` | 0 | 2 | 0 | 4 |
| `one reading` | 0 | 4 | 4 | 4 |

So 18107 is not fixed: it has 6 units not agreed in 159 and, in `stops`, 8 in 160. An older tree would say where the focus was before the Tab, and is not used. Reading a tree fast enough is on the browser's side (`cdp.py`), which this ticket does not touch.
