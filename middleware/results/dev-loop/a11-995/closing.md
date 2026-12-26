Every figure on this page is a DEVELOPMENT figure on SEEN pages, never the production figure (ADR 0047).

# Foresay names a language where the boxes do (A11-995)

## Causes

**18106: the page says no language, and the browser gives it one.** `<html>` has `xml:lang="en"` and no `lang`, and the one part in another language is a link with `lang="fr"`. Foresay gave the document an empty language, so after "French" there was nothing to change back to: "English" was never said and "French" not again. Chromium's `AXObject::Language` goes from the `lang` of `<html>` to the content language, to the first accept language, to its default. Foresay now does the same (`axtree.py` `document_language`), with `navigator.languages[0]` as the browser's language. An empty `lang` on an element is passed over, as Chromium passes over it.

**18505: the lists were walked in another order.** The page has `lang="en"` and parts in `lang="haw"`. The fleet's worker walks headings, landmarks, links, form fields, lists, frames, graphics; Foresay walked form fields and graphics before links, so a form field used up the change back to English. The runtime now walks in the worker's order (`q3/sweep.py` `WORKER_ORDER`). The q3 tools keep the old one.

## Units

`dev_loop.sh <out> --only 18106,18505,18180,18709,18104,18145,18167,18539,18608,18660,18710`, on the agents host, 26 December, with `main` at `9ae1317` (before) and with this change (after). Each side is one reading.

| unit | the boxes | before | after, 159 and 160 |
|---|---|---|---|
| 18106 links 50 | list, with 1 item, French (not supported), Fr, link | list, with 1 item, Fr, link | agrees |
| 18106 links 51 | English, Find your program, link | Find your program, link | agrees |
| 18106 lists 0 | list, with 1 item, French (not supported), Fr, link | list, with 1 item, Fr, link | agrees |
| 18106 lists 1 | list, with 4 items, clickable, English, … | list, with 4 items, clickable, … | agrees |
| 18505 links 0 | English, Terms of Use, link | Terms of Use, link | agrees |

## The other pages

| page | 159 before → after (units) | 160 before → after (units) |
|---|---|---|
| 18106 | 198 → 202 of 202 | 197 → 202 of 202 |
| 18505 | 208 → 209 of 209 | 208 → 209 of 209 |
| 18180 | 105 → 105 of 106 | 106 → 106 of 106 |
| 18709 | 117 → 117 of 117 | 117 → 117 of 117 |
| 18104 | 148 → 148 of 149 | 148 → 148 of 149 |
| 18145 | 245 → 246 of 248 | 245 → 246 of 248 |
| 18167 | 289 → 289 of 290 | 289 → 289 of 290 |
| 18539 | 227 → 226 of 227 | 226 → 226 of 227 |
| 18608 | 139 → 139 of 140 | 139 → 139 of 140 |
| 18660 | 195 → 195 of 196 | 195 → 195 of 196 |
| 18710 | 279 → 279 of 282 | 279 → 279 of 282 |

18539 stops 18 (a Tab stop said `off screen` by the boxes) agreed before and missed after on 159, in both of two readings with the change. It is a Tab stop, which neither rule is about, and it varies on `main` too: it missed on 159 in passes owner-10 and owner-11, and agreed in owner-2, 5, 6, 8 and 9. 18539 is not a guard page.

The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss and have the same units.

18180 and 18709 have no document language either, and no part with one of its own: no language name appeared.

18106 typed 0 ("English, 1" where the box said "1") was in the before reading on 160 only, and in neither build after. 18145 stops 102 is a Tab stop, which neither rule is about: it is not claimed.

The language read is the browser context's, which is `en-US` in these readings. A browser whose first language is another one was not read on a page.

## Left

`middleware/agreement/measure.py` still takes the old order in `moved_walks` and `READ_WHILE_OPEN`. It moves what is scored, so it is a ticket of its own.
