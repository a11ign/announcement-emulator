# A11-1110, closing: a control as it was when NVDA read it

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

## The rule

NVDA reads a control live: for the focus announcement at the focus event, for a Tab stop and the clicked field at NVDA+Tab. The page notes the control's own properties at both (`page_script.py` `controlNote`), and one rule says whether the note or the tree tells each property (`predictor/control_note.py` `as_noted`). NVDA's and Chromium's lines are in `docs/rules.md`.

## The 14 ports

One reading of the branch and one of `main` (`d20378c3`, which has step 1), both on 2026-12-29, each against the full pass owner-15. Units that agree / units:

| port | build | owner-15 | main | branch |
|---|---|---|---|---|
| 18132 | 160 | 197/198 | 198/198 | 198/198 |
| 18179 | 160 | 136/137 | 137/137 | 137/137 |
| 18505 | 159 and 160 | 208/209 | 209/209 | 209/209 |
| 18128 | 159 | 255/256 | 256/256 | 255/256 |
| 18139 | 160 | 201/202 | 201/202 | 202/202 |
| 18139 | 159 | 202/202 | 201/202 | 202/202 |
| 18141 | 160 | 209/210 | 210/210 | 210/210 |
| 18634 | 160 | 135/135 | 133/135 | 133/135, and 135/135 read once more |
| 18634 | 159 | 133/135 | 134/135 | 134/135 |

18511, 18606, 18100, 18145, 18626, 18663 and 18688 are as in owner-15 on both sides. No unit that agreed in owner-15 misses twice.

## What is left, and why

* **18634 stops 22 and 23** (a counter in a link's name) and **18139 stop 18** on the runs that miss it: the box asked NVDA+Tab later than Foresay's page reading, which is taken 100 to 180 ms after the focus.
* **18128 stop 2** (159), on the runs that miss it: the stop is told from a tree begun 420 ms after the focus, after the next Tab had left the combo box. A tree begun after the note stands, so the note does not reach it. Tried twice over the branch's recordings: a tree that no longer has the focus on the control yields to the note, whole, and fact by fact (states, value, caret and selection from the note; role, name and description from the tree). Both gain this stop and lose 18139 stop 18 on 159, which agrees today: `expanded` decides it (`docs/rules.md`, the paragraph on moments). Neither is in the change.
* **18606 stop 12** (Play's icon with the word Pause): unchanged by the note. No moment of Foresay's page gives the box's words.
* **18511 stop 21**: the slider is 100% in every tree; Foresay's page never has 0.
* **18100, 18145, 18626, 18663, 18688**: the place, not the moment (A11-1106).

## When the box asks

A generated page counts the tenths of a second since its focus, to 30. The fleet said `At 8` and `At 3` for a button (fleet jobs fj-20261229T052708Z-373597 and fj-20261229T060229Z-3c5195), so NVDA+Tab was answered about 0.8 s and 0.3 s after the focus. For a counting slider it said `at 30`: 3 s or more; why the slider's answer is that much later was not established. Foresay's reading is at about 0.1 s. Whether the walk should follow is the Owner's to weigh against the time of a pass.

## Cost

| | main | branch |
|---|---|---|
| `costMs` of a reading, median / 95th percentile, 6060 readings | 1.5 / 2.9 ms | 1.5 / 2.8 ms |
| highest `peakMb` of a copy | 1631 | 1636 |

The note alone, in Chromium, 100 loads: 0.2 ms at the median on a small page, 0.4 ms on a focused block of 1500 paragraphs. A note is at most 2 KB as sent. No wait, tree read or browser question was added.

## Special cases tried and kept

Each was taken out for a trial and turned a test red: `not_yet_shut` (`test_a11_866_state_words.ToldThroughAMove`), `with_number_selected` (`test_a11_809_predicted`, a number field tabbed past before it was read), the `typed` argument of `named_on_focus` (`test_a11_1008_name_at_focus`).
