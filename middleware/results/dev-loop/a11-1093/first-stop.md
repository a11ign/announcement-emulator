# A11-1093, step 3: where the first Tab lands, and what is said there

Counts and ports only (ADR 0047). A DEVELOPMENT reading of seen pages, not a figure.

## Two causes

| Unit | Cause | Rule |
| --- | --- | --- |
| 18151 stop 0 | NVDA's own Tab moves the focus, the test's browser does not, and the stop was answered from a tree that the browser's later Tab had reached: the field's text was then selected | the stop is told as `setFocus()` leaves the element |
| 18180 stop 0 | the page's editor takes the focus on load, so Foresay stayed in focus mode and never took over the first Tab | the box presses `Escape` before `Control+Home`, which leaves focus mode |

The plan read 18180 as a matter of which tree the stop is told from. That was false; the ticket's Decision of 2026-12-28 replaces the line.

## The keys of the box (capture worker 0.30.7)

| Part | Keys at its start | Source |
| --- | --- | --- |
| reading walk | `Escape` (held for a modal open at the start), `Control+Home` | `capture-core.ts:532`, `capture-setup.ts:1801-1802` |
| lists | before the first sweep, blur and `Escape` only where the focus takes typing, then `Control+End`; a sweep that needs its own anchor, `Escape` and `Control+Home` | `capture-probes.ts:2589-2592`, `browse-mode-guard.ts:128`, `capture-probes.ts:3026` |
| Tab walk | `Escape` (held as above), `Control+Home`, then the focus is put at the document's start | `capture-probes.ts:3456` |

The measure's walk presses keys only for its Tab walk: Foresay takes the reading walk and the lists from the load's tree. So the walk start presses `Escape`, then `Control+Home`.

## The pages read (the Decision's condition 4)

Of the 129 pages `owner-14` recorded:

* focus in a typing field before the first key: 18120, 18124, 18132, 18149, 18150, 18180, 18181, 18182, 18603;
* one real `Escape` on the saved page changes something beyond the page's own noise: 18114, 18144, 18166, 18173, 18180, 18521, 18527, 18540, 18659, 18662, 18663;
* to make 25, the next whose sources test for `Escape` beside an overlay or dialog: 18706, 18116, 18604, 18522, 18112, 18139.

Not read, though their sources test for `Escape` (95): 18100, 18101, 18102, 18103, 18104, 18105, 18107, 18108, 18109, 18110, 18111, 18113, 18115, 18117, 18118, 18121, 18122, 18123, 18125, 18128, 18129, 18130, 18131, 18133, 18134, 18135, 18140, 18141, 18142, 18146, 18153, 18155, 18156, 18157, 18158, 18160, 18163, 18164, 18167, 18170, 18174, 18176, 18500, 18501, 18502, 18503, 18504, 18505, 18506, 18509, 18510, 18511, 18512, 18513, 18514, 18515, 18516, 18518, 18519, 18535, 18536, 18537, 18538, 18539, 18600, 18602, 18606, 18608, 18609, 18626, 18627, 18628, 18630, 18631, 18632, 18633, 18634, 18653, 18654, 18657, 18660, 18676, 18678, 18679, 18685, 18686, 18688, 18689, 18702, 18704, 18705, 18708, 18709, 18710, 18712. `owner-15` covers them.

With them the guard pages and 18151 and 18514: 33 pages, both builds.

## What the readings changed

* The walk's two later `Escape` presses leave focus mode. A click on a field that already holds the focus moves none, so 18181 lost its 6 typed characters. The walk now drops that focus before it reaches the field (`field.ts` `leaveWhereHeld`), and Foresay takes the returning focus as an arrival (`note_arrival`). 18181 then agreed on 127 of 127 units on both builds.
* 18151: 148 of 149 units on both builds (was 147). 18180: 106 of 106 (was 105 and 104).

## The replay of the first-stop construct's 106 pages

A recording made before this change has no event for the walk's new arrival at a held field. Three pages (18111, 18140, 18513) therefore lose their 6 typed characters in a replay; the same words are otherwise replayed for every page that differs. Read live, the three score as before on both builds: 18111 238 of 238, 18140 151 of 151, 18513 313 of 314.
