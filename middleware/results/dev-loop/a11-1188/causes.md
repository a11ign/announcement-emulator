# A11-1188: `visited` on 18710's link to its own page

Counts and causes only. Page text stays on the host (ADR 0047). NVDA's words for this place are the ones the ticket quotes.

## Where the miss was still there

A new reading of 18710 on `main` (`20d086a1`), both builds: Tab stops 1 and 32 were still said without `visited` (279 of 282 units; the third miss, `field` 0, is A11-1187's). The plan expected A11-1164 and A11-1184 to have mended it. They had not.

## Cause

The visit comes from the page itself, as it was read the first time, and shows after the load the box made before its Tab walk.

1. The page calls `history.replaceState` with the address it is at, once as it loads and again as it is scrolled (seen as `Page.navigatedWithinDocument`, `historyApi`, on the saved page).
2. Chromium enters such a call only with a user gesture (`content/browser/renderer_host/navigation_request.cc:9758/10033`). The box's keys give one. The entry is also a link of its own site to itself (`components/visitedlink/core/visited_link.cc:9-24`), which is what the home link is looked up as (`third_party/blink/renderer/core/dom/visited_link_state.cc:84-111,182-232`).
3. A document knows what was entered before its load. So the box's links list, read from the first document, has no `visited`, and its Tab walk, in the second, has it.
4. NVDA says the word from `STATE_SYSTEM_TRAVERSED` (`source/IAccessibleHandler/__init__.py:216`), on a link only (`states.py`).

Both Tab stops are the same link met twice, so both have this cause.

**Foresay's runtime was right.** On the saved page, a key, a scroll and a second load make it say `visited`. What differed is the corpus walk, which loaded again only a feed (A11-991), so it walked the first document.

## Ruled out

* A second load alone: in Chromium 160 and 161 with a profile that keeps history, `goto` of the address the page is at marked no link, with or without a history call of the page's own and with or without a key before it. A `reload` after such a call did.
* A difference between the box's navigation and Playwright's: both are `Page.navigate`.

Not measured: whether the box's page also had an entry from the reload itself. The one above is enough to explain both stops.

## Fix

`capture_viewport.py` marks `walkStart.loadAgain` wherever every capture of the box loaded the page again, a feed or not. The walk (`walk-start.ts`) is unchanged. A11-971 took a general second load back because 18657 lost units; its Decisions bring it back only with 18657's lower sections rendered. The last full pass (`owner-final`) already loaded 18657 again, as a feed, and agreed on 337 of 337 units in both builds, so this change does not move it.

## The readings

On the compute server, `--only`, base `0d64fb81` (`a11-1188-base2`) against the change `d8b4fdc6` (`a11-1188-change2`), the 18 pages the change newly loads twice. Units agreed, before → after, the same in both builds:

| page | units | before → after |
|---|---|---|
| 18710 | 282 | 279 → 281 (stops 1 and 32; `field` 0 is left, A11-1187) |
| 18109 | 230 | 230 → 230 |
| 18116 | 303 | 303 → 303 |
| 18120, 18124 | 144 | 144 → 144 |
| 18121 | 120 | 120 → 120 |
| 18123 | 329 | 327 → 327 |
| 18140 | 151 | 151 → 151 |
| 18166 | 359 | 358 → 358 |
| 18503 | 315 | 315 → 315 |
| 18514 | 147 | 146 → 146 |
| 18527 | 313 | 313 → 313 |
| 18535 | 141 | 141 → 141 |
| 18630 | 124 | 124 → 124 |
| 18686 | 321 | 321 → 321 |

* **18112 is left out: it is compared in neither build.** It was 347 of 347 before, and in `change2` its reading after the change was lost in both builds (`not read, over its memory limit` of 2304 MB). Whether the second load is what took it over the limit is not established. The ticket's Decisions (Owner (Claude, delegated by the chairman), 2026-12-31) leave it out here: the owner checks it in the first full pass after the merge.
* **18170 (a carousel) and 18634 (an animated counter) are left out:** their content changes with time, which the ticket puts outside it. In the one reading they moved (18170 up on 160 and down on 159, 18634 down one unit on 160), and no second reading says whether the load is part of that.
* Guard page 18609, which the change does not load twice, lost two units on 160 in the same reading.

## Row for rules.md

| link-words | links | `same page` for an address in this document, `visited` for a visited link, and a link that goes nowhere is no link | `gecko.py:175`; `visited` is `STATE_SYSTEM_TRAVERSED` (`source/IAccessibleHandler/__init__.py:216`), and only a link keeps the word (`states.py`, `role != Role.LINK`) | `win.cc:8156/8156`; what is visited: looked up by address with fragment, top-level site and frame origin (`third_party/blink/renderer/core/dom/visited_link_state.cc:84-111,182-232`; an empty `href` always, 216-222; never in a credentialless or fenced frame, 201-213); an address is also a link of its own site to itself (`components/visitedlink/core/visited_link.cc:9-24`); a same-document navigation to the address the page is at, with no gesture, is not entered (`content/browser/renderer_host/navigation_request.cc:9758/10033`); an entry needs a top-level and a frame address, the initiator's origin (`components/history/core/browser/history_backend.cc:287/288`, `chrome/browser/history/history_tab_helper.cc:394-434/416-458`); frames loaded with the page are left out (`chrome/browser/history/history_tab_helper.cc:528-536`, 160); the state reaches Windows by `ax_object.cc:2396/2468`, `node_object.cc:3232/3239`, `ui/accessibility/platform/ax_platform_node_win.cc:8155` | approximates | NVDA's code runs. A Playwright context keeps no history, so the runtime keeps an account per browser context of what the pages followed, from the `Page.*` navigation events, and marks each tree and `focusTree` (`middleware/runtime/visited_links.py`, A11-1164); an empty `href` is marked by the converter (`middleware/runtime/axtree.py:423`, `refers_to_its_own_document`). Where the two part: a document's links do not change while it is open (Chromium raises a state change); the top-level origin stands for the site; the middle addresses of a chain of redirects are not known; a `goto` with a `referer` counts in Chromium and not here; credentialless and fenced frames are not told apart; a history entry is known by its address; the account lasts until the connection to the browser is lost. Who asked is named only for a frame in a process of its own: for one kept in the page's process (another origin of the same site, or of another site without site isolation, as Playwright's headless shell runs) the loaded document is asked for its `document.referrer`, and the entry is for that origin where the page held it (A11-1184); a link that sends no referrer (`noreferrer`, a `no-referrer` policy, https to http) is entered for the origin of the frame that navigates, and so is a reload, which is not asked: the referrer of what it loads is that document's own address; a page that writes its own address as it is read (on scroll, say) has, once a key is pressed, a link to itself that the NEXT document says as `visited` and the open one does not, so a corpus reading loads a page again wherever every capture of the box did (`middleware/agreement/capture_viewport.py`, A11-1188) | 2 / 2 / 0 / 0 |
