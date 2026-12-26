# A11-1004, step 1: a walk from the top can leave elements out

Development figures on seen pages (ADR 0047). Counts, kinds, uids and places only.

**This step changes no prediction.** The sweeper now leaves out what the tree's key `unmetFromTop` names from a list walked down from the top. Nothing sets the key yet: step 2 does, in the predictor, once A11-1001's split has merged.

## The 11 units

| page, unit | cause | state |
|---|---|---|
| 18140 first unit of `formFields`, `graphics`, `headings`, `links` (4 units) | the stored records came from a buffer NVDA built while the page loaded | settled by [A11-992](../a11-992/closing.md): 151 of 151 on both builds |
| 18174 `lists` 0 | the same | settled by A11-992 |
| 18174 `links` 48, 91, 92 | the same. The new records say an unnamed link at 48, as Foresay does: an `<a name>` that the page's script makes clickable at DOM ready (A11-920). It takes one of the walk's 48 link steps, which moved the last units | settled by A11-992 |
| 18686 `headings` 44, `links` 89, 90 | below | **open until step 2** |

The settled rows are A11-992's readings, not read again here. Step 2's two readings measure all 11.

## 18686: why Foresay stops short

The page's script draws a fixed header while the page is scrolled and takes it away at the top. The walk goes up from the page's end to its step cap (23 headings, 48 links), then Control+Home and down for as many steps.

* On the boxes Control+Home scrolls to the top, so the fixed header is gone and all 23 heading steps down give a new row.
* Foresay's walked tree is the page at the top plus what the tree read furthest down shows (`with_what_scrolling_shows`, A11-909). Its walk down meets the fixed header's heading (one step) and links (two steps). They say what the ordinary header said, so they give no new row.

Foresay did not stop early and joined no units: it spent three steps on elements the boxes never meet.

**NVDA's side** (2026.3.2). `cursorManager.script_topOfDocument` moves the caret to `POSITION_FIRST`, and `browseMode.BrowseModeDocumentTreeInterceptor._set_selection` then does, unless another script is waiting or the object is the document itself:

    obj.scrollIntoView()

which is `IAccessibleObject.scrollTo(IA2.IA2_SCROLL_TYPE_ANYWHERE)` (`NVDAObjects/IAccessible`). So the first element decides: one that scrolls with the page brings the page back up, and one that is fixed in the window scrolls nothing.

## The proof, through the new key

The load sweep's tree of 18686 was taken from A11-998's first recorded reading and swept under its own step plan, as it is and with `unmetFromTop` naming the heading and the two links that scrolling added.

| build | heading and link uids | headings | links |
|---|---|---|---|
| 160.0.8195.19 | 2212; 2204, 2215 | 44 -> 45 | 89 -> 91 |
| 159.0.8154.6 | 2193; 2194, 2198 | 44 -> 45 | 89 -> 91 |

The rows gained are `headings` 44 and `links` 89 and 90. No row is lost and no other list changes.

## Reach

All 16 recordings of `owner-11` (both builds) were replayed with this branch's predictor, and for each page's load the headings, links and images that `with_what_scrolling_shows` added were counted. Both builds give the same five pages.

| page | added by scrolling | planned walk from the top | first element (the plan's reading on 160) |
|---|---|---|---|
| 18686 | 1 heading, 2 links, 2 images | headings, links | scrolls away: **step 2 should change it** |
| 18627 | 4 links, 2 images | links | fixed: must not change |
| 18139 | 2 links | links | fixed: must not change |
| 18129 | 1 link, the page's last | links | scrolls away, and the walk has scrolled long before it |
| 18153 | 1 link, 1 image | none | not read |

The plan's table has 18133 (1 link) where this count has 18153. Neither has a planned walk from the top, so the rule does not reach either. The "first element" column is the plan's and was not checked again: step 2 tests it.

## Limits

* A second sweep has one tree fewer to walk, so its walk up can reach the top where the first did not. The list and mark are then those of that `tail` walk, which meets nothing that was left out.
* 18174 `links` 47, 87, 88, which are not among the 11, agree in some readings and not in others (A11-992). The cause is not known.
