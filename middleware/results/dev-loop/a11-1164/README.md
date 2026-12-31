# A11-1164: a link the page or the test has followed is said as `visited`

Ticket: https://linear.app/a11ign/issue/A11-1164/fixforesay-a-link-the-page-or-the-test-has-already-followed-is-said-as. The rule, with Chromium's and NVDA's lines, is the `link-words` row of [rules.md](../../../docs/rules.md).

## What Foresay does now

The runtime keeps, for each browser context, what the pages followed, from the `Page.*` navigation events, and marks each tree it hands on (`runtime/visited_links.py`). A document knows what was followed up to the navigation that loaded it. An address only the test opened (`goto`, `page.reload()`) is not followed. A history call to the address the page is already at, with no user gesture, counts once that history entry is loaded again by a reload or by back or forward.

The predictor changed in one place: a sweep of a page was keyed by its address and its roles and names, so a document that differs from an earlier one only in a visited link was never listed again. The key now holds which links are visited.

## The evidence

* `runtime/test_a11_1164_live.py`, real Chromium 159 and 160: one generated page for each row of the ticket's table and for the windows, asserting the links list, a Tab stop and NVDA+Tab, and a replay of each recording.
* `runtime/test_a11_1164_visited_links.py`: the conditions of the rule, from made-up events.
* Kept pass `pass-owner-19` (`compare_replays.py origin/main`), the 10 of its 129 pages whose recorded trees hold a visited link, with 18676 and 18710, in both builds: 26 replays the same, 0 different, 889 s. A kept recording holds no navigation events, so this shows that nothing is lost and says nothing about the new rule. Pages with no visited link in a recorded tree have the same sweep key as before and were not replayed.

The new rule has not met the saved pages. The next full pass is where it does.

## 18710: should the walk load the page again where the box did?

Yes, as work of its own, with its own readings. The box walked a second document, and `visited` is one of the things that differ in it. Loading again is not certain to be enough for 18710: the walk's second load is a `goto`, and under the rule above its own `replaceState` calls count for that load only if one of them ran while the page had a user gesture (Playwright's `page.evaluate` gives one for some seconds). This was not tried: saved pages are not read by this ticket.

Cost, a range and not a measurement of saved pages:

* One load again took 3.4 s on `fixtures/a11-1164/replace-own.html` (3451, 3448, 3436 ms), and may take at most 48.5 s (`LOAD_AGAIN_CAP_MS`).
* The planning run counted 23 of the 129 pages as loaded again in both readings (33 in at least one). This ticket did not count them again.
* For 23 pages: 79 s at the least and 1116 s (about 19 min) at the most, for each reading of each build.

A second load can change other units of those pages.

## Left open

* The document that stays open: Chromium changes the link in it (after `pushState` to another address, or a click that opens a tab), and what NVDA then says is not captured.
* The other gaps are listed in the `link-words` row.
* Another site's frame is read only while it holds the focus, so its links are in no list, visited or not (A11-742).
