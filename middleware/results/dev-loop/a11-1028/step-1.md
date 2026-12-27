# A11-1028, step 1: the ticket's pages captured again

Development figures on seen pages (ADR 0047). Counts, kinds, places and the short control names the tickets quote.

## The rule, written before the first job was submitted

The stored records of these pages do not show that NVDA's buffer was rebuilt (`buffer_state.py`: `not rebuilt`). One set of captures is made for this ticket and A11-1029: `--passes 2 --steps 600 --probe typing,dialog`, label A11-1028, two boxes, a one-pass job on the same boxes directly before (A11-993).

| round | pages |
|---|---|
| `frozen-pages-1920x1080-nvda-2026-3-2` | 18164, 18166, 18180 |
| `production-exam-4-nvda-2026-3-2` | 18519, 18521 |
| `production-exam-5-nvda-2026-3-2` | 18602, 18606, 18627, 18630, 18634, 18657, 18679, 18685, 18712 |

18170 and 18514 are not captured: A11-1003 did. The exam pages are served on spare ports (the homes' port plus 1000) and renamed before collecting.

`recapture_verdict.py`, unchanged, decides with `owner-12`'s readings of both builds. `replace` stores the pair, as A11-992 did. `varies` or `stays` keeps the old one. One second try for a page whose capture failed, no more.
