# A11-883: `clickable`, as NVDA last read it

Every figure here is a development figure on seen pages, from a replay, never the production figure, and fills no evidence field (ADR 0047). Counts and ports only.

## The result is smaller than the ticket hoped

The units on 18653, 18538 and 18710 are fixed and the four guard pages lose nothing. But the rule also turns units wrong: NVDA does say `clickable` of some listeners added after Foresay's earlier tree, and nothing in the trees tells those from the ones it does not say it of. On every page the replay ran, the net is **+4 units in each build**.

## The rule, with its lines

NVDA `4bdd1e4c` (2026.3.2), Chromium `156.0.8078.4` for the last row.

| what | where |
|---|---|
| The state comes from the action name `click` and no other | `source/virtualBuffers/gecko_ia2.py:148-149` |
| Said for the outermost clickable field entered, only if layout with nothing else to say; fields already entered are not entered again | `source/speech/speech.py:1694-1707`, `1771-1829` |
| Never said of a link, button, tab and the like | `source/controlTypes/processAndLabelStates.py:54-58` |
| A node's actions are read only when it is rendered | `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp:859-880` |
| The events that render it again | `gecko_ia2.cpp:1406-1422`, `1487` |
| Children are reused, but for named-by-content nodes and parts of a table | `nvdaHelper/vbufBase/backend.cpp:258-340`; `gecko_ia2.cpp:891-912`, `1033` |
| Chromium on Windows sends nothing when an action verb changes | `ui/accessibility/platform/browser_accessibility_manager_win.cc:730` |

NVDA's speech code already runs in Foresay. What it lacked is the buffer: `predict.keep_read_actions`.

## Before and after

The 42 pages of A11-866 and 4 guard pages, pass `owner-1` replayed: before is `main`'s predictor, after is this change. Both replays ran with `runtime/axtree.py`, `main.py`, `cdp.py` and `page_reader.py` as at the recorded commit (7c3abf5). 18505 (160) and 18527 (both) are not compared: other page state.

| 42 pages | units | agreed before -> after | turned right / wrong | `clickable` misses before -> after |
|---|---|---|---|---|
| Chromium 160 | 8910 | 8355 -> 8366 | 29 / 18 | **61 -> 47** |
| Chromium 159 | 8934 | 8429 -> 8440 | 29 / 18 | **61 -> 44** |

A `clickable` miss is a unit where the word is said a different number of times.

Guards 18173, 18519, 18155, 18156: 1099 of 1102 units before and after in both builds, none turned either way.

## By cause (the 61 before)

| cause | 160 | 159 | after |
|---|---|---|---|
| A listener added late (Foresay's buffer handling): 18653 (18), 18538 (5), 18710 (4), 18157 (1), 18706 (1) | 29 | 29 | fixed |
| A listener on an ancestor (`clickAncestor`) | 0 | 0 | silent on both sides |
| Page state: 18709's own script fails in Foresay's browser, so no element gets a listener | 16 | 16 | open |
| Another element at that place in the list (18112 and single units) | 14 | 14 | open |
| Foresay alone, the listener there from the first tree (18114, 18686) | 2 | 2 | not established |

18709's script error was found in planning (`Cannot read properties of undefined (reading 'html')`). The one bounded try at why was not made: the saved page's server was not running.

## The units that turn wrong

In each, a node gains `click` between two of Foresay's trees with no change that raises an event, and the fleet's NVDA says `clickable`: it evidently rendered the node after the listener was there. The trees cannot say when NVDA rendered.

| page | units 160 / 159 | the node |
|---|---|---|
| 18139 | 4 / 4 | the body, a header, tab lists and tabs; all before the page had loaded |
| 18141 | 1 / 6 | a `div` |
| 18511 | 8 / 1 | a carousel's list items; before the page had loaded |
| 18706 | 5 / 5 | a `navigation` and a `div`, 2.9 s after the first tree |
| 18516 | 0 / 2 | no held node in the 160 trees; not traced in 159 |

No narrowing by NVDA's events was found. "Only trees after the load count" would lose 18653 (18 units), whose listeners arrive before the load.

## Pages outside the set

A replay runs whole recordings, so it also scored 79 other pages. None gained a unit. Each build lost 7: 18111 (3), 18632 (2), and 18130 (2, build 160) or 18158 (2, build 159).

## Cost

On a made-up tree of 5000 nodes, `keep_read_actions` takes about 2 ms where nothing is held back and about 44 ms where something is, which is then every later tree of that page.

## Not modelled

A frame's nodes are forgotten when the focus leaves it.
