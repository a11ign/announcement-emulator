Every figure on this page is a DEVELOPMENT figure on SEEN pages, never the production figure, and a replayed figure fills no evidence field (ADR 0047, A11-228). Two rows are quoted for each pattern and no recording or page copy is committed (ADR 0021).

# Three whys on the remaining misses (A11-791)

A11-781's closing note called the remaining misses "single units, none is a rule". The raw rows of `a781s3` (`units.jsonl`, `in_figure`, `verdict=miss`: 343 units over both builds) say otherwise: most repeat across pages. Each pattern below is written as: **(1)** what differs, **(2)** why Foresay says its words, **(3)** why that code or data differs from what NVDA did, and whose cause it is. This page grows one step of the plan at a time; a pattern with no section yet is not reached.

## P1: a field's click says `123456` where the fleet says it is blank (19 rows, 15 pages, both builds)

**(1) What differs.** The click stop of a text field.

```
160.0.8195.19 :18102 click   fleet:    Search, edit, focused, Search GAO dot gov, blank
                             Foresay:  Search, edit, focused, 123456
```

`123456` is the worker's `TYPED_PROBE_TEXT`: the walk types it into the field after the click. NVDA, and so the fleet, spoke the field before the typing; Foresay spoke it after.

**(2) Why Foresay says it.** `Predictor.answer_focus` (`runtime/predict.py`) answers a focus move from `page.last`, the newest tree read. A test types its first key 7 to 79 ms after the focus, and a tree takes 130 to 300 ms to read. The tree that answers is therefore finished after the typing, and holds the field's value and what the page made of it (18535 also says `invalid entry`, set by the typing). A tree that merely *began* before the key is no safer: what counts is when its read ended (18102, 18153 and 18163 on 159 all began earlier and still read `123456`).

**(3) Why that differs from NVDA.** An ordering bug in Foresay, on Foresay's side. The worker reads the field's words (`focusBefore`) before it types (`probeTypedFeedback`, screenreader-worker `src/capture-probes.ts`), so the fleet's capture is right. Foresay's passive middleware sees only the page's events and the trees, and it chose the tree by the newest read, not by when the test acted. The right words were there: in 16 of the 17 click units of the plan's first count, the tree in force at the focus holds the same DOM node with an empty value.

**The fix** (`before_typing`, `typed_after`, `note_typed` in `predict.py`): when a printable key into an editable field followed the focus move, and the tree that would answer was finished after that key, the move is answered, whole node included, from the newest tree whose read ended by the key and that holds the element's own DOM node. With none, as before. Real tests type straight after a click, so this is the predictor's to fix and not the corpus walk's to pause.

## P2: the first Tab stop is not the skip link (13 rows, 7 pages)

**(1) What differs.** The fleet's stop 0 is not the page's skip link; Foresay's is.

```
159.0.8154.6 :18111 Tab 0   fleet:    banner landmark, focused
                            Foresay:  Skip to main content, link, focused, linked, same page
159.0.8154.6 :18122 Tab 0   fleet:    Netlify, link, focused, visited, linked, same page
                            Foresay:  Skip to content, link, focused, linked, same page
```

**(2) Why Foresay says it.** Foresay follows the focus the test really made. The test's `Tab` took the browser to its own first stop, the skip link, and Foresay speaks that.

**(3) Why that differs from NVDA.** NVDA's browse-mode Tab is `_tabOverride` (`browseMode.py`, NVDA source of the build): when the caret was not last moved by a focus change, `Tab` goes to the next focusable node *after the virtual caret*. The caret stands at the top of the page, on the skip link, so NVDA steps over it, and the fleet's stop 0 is the node after. A Playwright `Tab` does not do that. This is NVDA's behaviour and not page state. Foresay emulates NVDA, so it is **Foresay's to model** (the Owner's decision of 10:12, A11-791): when NVDA's caret was not last moved by a focus change, its first Tab must start from the caret, as `browseMode.py` does, and not take the browser's own first stop. It is not the scorer's to change. Until that is built (step 2b), it usually costs nothing: the fleet's stop 0 pairs with Foresay's stop 1 and agrees on most pages; the 7 pages are those where the next stop's words differ as well, so the pairing falls back to stop 0.

| page | what the difference underneath is |
|---|---|
| 18117, 18144, 18145 | `off screen` on one side only: goes to P4 |
| 18122 | `visited`: browsing history of the fleet's profile, not a rule |
| 18111 | **confirmed in the frozen page:** the fleet's stop is `<header id="coretheme-mainmenu-wrapper" role="banner" tabindex="-1">`. NVDA counts a `tabindex="-1"` node as focusable after the caret; the browser's Tab skips it |
| 18142 | the fleet's stop is the cookie notice's paragraph, which the page's script builds from a `messageBlob`: not in the static page, so the `tabindex` lead is **not confirmed** from it |
| 18515 | the fleet's walk stalls on `Previous Slide` for 3 stops. **Not explained**; no fix is proposed |

**What the record keeps (the Owner's decision of 09:30, A11-791).** The fleet record is NVDA's words (A11-790: guidepup matches NVDA's own log on 99.9% of read-through utterances), so the causes are Foresay's or the worker's recording rules. Rule (a), that on Tab NVDA speaks landmark context first and the record keeps only the control, was checked against the 7 pages: it does not explain stop 0. On 18111 the fleet's stop is the banner element itself (its own words are `banner landmark, focused`, not a context prefix), and on the other six the fleet's stop words carry no landmark prefix that Foresay's lack, or the reverse; the pages where stop 0 pairs with Foresay's stop 1 agree word for word, so a dropped context would have shown there as a prefix mismatch on many pages, and it does not. Rule (b), `phraseAction` skipping a phrase equal to the previous one (`screenreader-worker` `src/capture-pure.ts`), is applied to the read-through's phrases and not to Tab stops, so it is P3's to answer (step 2), not P2's. The A11-790 note itself is not in the worker checkout on this host, so its numbers are quoted from the ticket's decision and not re-read.

**Whose cause.** Foresay's: it speaks the stop the browser made and has no model of `_tabOverride`. The fix is its own pull request (step 2b), not in this one. Two things it must get right, found here: the node NVDA counts as focusable includes a `tabindex="-1"` one (18111's banner), which the browser's Tab skips; and after the first Tab NVDA's focus is on its own target, so the next Tab goes from there and not from the browser's second stop.

## Measured: step 1 (P1's fix), `a781s3` recordings

| | before (`main`, replayed) | after (replayed) |
|---|---|---|
| 159.0.8154.6 | 9909 of 10083 = 98.3% | 9920 of 10083 = 98.4% (+11) |
| 160.0.8195.19 | 9855 of 10030 = 98.3% | 9869 of 10030 = 98.4% (+14) |

The replay decides "no page may drop": 25 field-click units went from miss to agree on 25 pages, and no unit went the other way, no page is lower. Each gain is under 0.3 points, the stop rule's line.

The one live reading of this change was hit by host memory freezes (`state quiet` on 28 of 30 pages that moved, by `reading_diff.py`), so **no figure of it is quoted**. It is to be taken again once the host is calm, before a figure from a reading is quoted. 18114 on 160 showed the same in an earlier replay (8 `lists` units lost to a sweep `deadline`); replaying its recording again with the change gave all 8 back.
