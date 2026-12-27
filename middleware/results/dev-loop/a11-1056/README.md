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
