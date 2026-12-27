# The role and state tables, checked against each Chromium that Foresay runs (A11-1056, step 1 of 2)

`emu/tables.json` was generated from Chromium 155.0.8059.84, and the bundles run 159 and 160. The ticket asked what differs and which missed units each difference explains.

## What differs between the builds: nothing the tables hold or the state functions do

Read on 2026-12-27 from each tag's source, for 153.0.8010.12, 155.0.8059.84, 156.0.8078.4, 159.0.8154.6 and 160.0.8195.19:

| Read | Result on the five builds |
| --- | --- |
| The tables `emu/gen_tables.py` generates | the same bytes, those of the committed file (sha256 `f18dd1ca…`) |
| `MSAARole`, `ComputeIA2Role` (`ax_platform_node_win.cc`), comments and spacing aside | the same |
| `MSAAState`, `ComputeIA2State` (same file; `emu/standin.py` follows these by hand), comments and spacing aside | the same |
| The `Role` enum of `ax_enums.mojom` | the same, 214 roles |

`python3 emu/gen_tables.py add <build>` repeats the first three rows for a build, and `emu/tables.json` records each under `builds`. The enum row was read by hand.

## So no missed unit is explained by a table's age

The units A11-1048 put on the rules `role` and `stop-states`. The description of each difference is a reading of the two texts, not an established cause.

| Rule | Units | What differs |
| --- | --- | --- |
| `role`, exam 8 | 2 on each build, both 19069 `graphics` | Foresay adds the next link to a graphic's words: where a list step ends, not a role |
| `stop-states`, exam 8 | 3 on each build: two on 19071, one on 19097 | `expanded` against `collapsed`, and a `collapsed` that Foresay lacks |
| `stop-states`, owner-12 | 5 on 160, 8 on 159: 18128, 18130, 18139, 18141, 18540, 18662 | `expanded` against `collapsed`, which radio button is checked, and the place of `clickable` |

No speech changes in this step: the tables are unchanged.

## Found beside it: 29 of the 214 roles are missing from `roles.json`, on every build

`middleware/runtime/gen_roles.py` skips each enum line that starts with `[MinVersion=N]`, so `roles.json` ends at 184. An unnamed `<section>` (role 211) and `<sub>`/`<sup>` (185, 186) are read as `unknown`. That is step 2 of this ticket.

## Step 2: the 29 roles are named, and what that changes on owner-12's pages

The enum is read whole (214 roles). 209, 210 and 212 were already named by hand, so 26 roles change from `unknown`.

A scan of owner-12's recordings (both builds) finds two of them: an unnamed `<section>` on 85 pages and a `<sup>` on 4, 88 pages in all. **`<sub>`, the 22 MathML roles and the menu separator occur on no page**: the unit tests on small generated pages alone prove them.

### The replay

A recording holds the tree as it was read with the old `roles.json`, so the same code was replayed twice over each page: as recorded, and with each `unknown` `<section>`, `<sup>` or `<sub>` renamed as it is loaded, and the list positions that follow from that made again (an unnamed section is not looked through, as `unknown` was). That renaming is a patch of the measurement alone and is not committed. It recomputes positions without the page's `aria-*` numbers, so it stands in for a new reading and is not one.

| Pages | Build | Result |
| --- | --- | --- |
| 18170, 18602, 18712, 18657, 18146, 18705, 18710, 18157, 18685, 18662, 18123 | 159 and 160 | 22 of 22 the same |
| 18515, 18179, 18527, 18174 | 160 | the same (5 of 5 page replays) |

Chosen as the ticket's Decision says, at most 24: the 11 pages with the most misses of the 30 that have a miss and hold one of the two roles (ranked by the page's misses, not by the element a miss is in); and, on 160 alone, 18515 and 18179 (`<sup>`) and 18527 and 18174 (the most list items under an unnamed section).

**No unit changed**, on these pages. The other 73 of the 88 are not replayed: the next full pass reads them.
