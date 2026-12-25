# A11-971, step 1: the corpus walk is laid out as the box's page was (2026-12-25)

Readings: `dev_loop.sh --only ...` on both builds against pass `owner-9` (6f73d3ed). These are the pages named, not the figure.

## 18135: two causes

1. **Cut names (5 stops and form fields).** The page asks for Helvetica and cuts long labels to a width. The box draws Arial; this host drew DejaVu, which is wider. Headless Chromium also hid the scrollbar, so the page was 1904 px wide where the box's was 1889. **Fixed:** the Linux corpus browser shows scrollbars and uses Liberation 2.1.5.
2. **`N of 10` against `N of 20` (9 stops).** The page loads more results when scrolled. Foresay's scroll pass loaded them; the box had loaded them too, so its worker loaded the page again before its Tab walk (`walkStartReload`, `reloaded: true`, both passes). **Not fixed:** see below.

| 18135, units of 279 | `owner-9` | with the second load | committed (fonts and scrollbars) |
|---|---|---|---|
| Chromium 160 | 261 | 278 | 270 |
| Chromium 159 | 261 | 278 | 270 |

## The second load was built, read, and taken back

Loading the page again, as the box did, mended 8 of the 9 stops. The ninth (stop 126, `9 of 10`) is timing within the walk: the box's second batch arrived between its items 9 and 10, Foresay's before its item 9 was read.

It cost more than it mended. On 18657 both builds went from 327 to 241 of 330: after the second load the page holds 77 links where the first held 213, its lower sections render on scroll, and Foresay's walk does not render them as the box's walk did. Tried on the saved page, none of these rendered them all: a `resize` after the load, a 20 s wait, `location.reload()`, and starting from scroll place 541 or 4114. What rendered them on the box is **not known**.

So the plan's rule applies (a step that loses more than it gains takes back the part that does it). `walkStart` in the pages file went with it; a later step adds it again.

## The committed code, over the pages read

The five ticket pages, the six guards, and the 18 other pages both fleet passes loaded again (the set the second load was judged on, read again without it). The five were read twice on this code; a range is the two readings.

| page | 160: before, after | 159: before, after | a lost unit |
|---|---|---|---|
| 18135 | 261, 270 | 261, 270 | |
| 18139 | 195, 197–198 | 195, 198 | |
| 18602 | 204, 205 | 205, 205 | |
| 18663 | 231, 232 | 231, 232–234 | |
| 18627 | 200, 200 | 200, 200 | |
| 18123 | 325, 327 | 325, 327 | |
| 18128 | 252, 253 | 252, 253 | |
| 18657 | 327, 326 | 327, 326 | stop 3, the search box: `expanded` on the box, `collapsed` here. Likely the page's state (the box walked it after a second load); not shown |
| 18662 | 297, 296 | 297, 296 | stop 1: the same words, `level 1` said first here and last on the box. A difference in what was said before, not in the page |
| 18115 | 301, 301 | 302, 301 | stop 110, a footer link: `off screen` on the box, not here. The link is at x 2157 in the old layout and the new, outside the 1904 px window in both, so the layout did not move it; why Foresay stopped saying it is **not known** |
| 18634 | 133, 133 | 133, 132 | stop 22: a counter that animates (`0 ST`, the box read `1 ST`); one reading only |
| 18170 | 68, 67 | 68, 67 | a carousel, out of scope |

18109, 18112, 18116, 18120, 18121, 18124, 18158, 18166, 18686, 18709, 18710 and the six guards (18113, 18137, 18179, 18502, 18510, 18609) kept their counts.

In one reading with the second load, 18113 and 18663 lost units on Chromium 160 alone: the load was spoken 18 s late and the walk ran ahead of it. The next reading did not repeat it.

## What changes for every page

The scrollbars and fonts change the measure for every page of a Linux corpus reading. **The next full pass is not like for like with `owner-9`.** macOS readings are as they were.
