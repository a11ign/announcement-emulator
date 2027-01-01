# A11-1232: what each part of the ticket turned out to be

DEVELOPMENT findings on seen pages and made pages, never the production figure (ADR 0047). Counts and causes only. Steps 1 and 2 of 3 (the stand-in and the predictor; what the page script and the page's elements say).

## Mended

| Part | Rule | Held by |
| --- | --- | --- |
| Linked images | The nearest node of a link role decides, and its address (`AXNodeObject::IsLinked`, `AnchorElement`) | `test_a11_1232_linked.py` |
| Failed video named by a relation or at a focus | Chromium 159's notice, put where 160 leaves it out | `test_a11_1232_media_relations.py` |
| `contenteditable` on an `input` or a `textarea` | Neither is an editing host (`AXNodeObject::IsEditableRoot`): the page's note is the field's `value`, and had been the text inside it | `test_a11_1232_editable_fields.py`, `test_a11_1186_editing_hosts.py` |
| Which boxes hold fixed ones | `LayoutObject::ComputeIsFixedContainer`, with `offset-position`, which the ticket did not name | `test_a11_1232_holds_fixed.py` |

## The reading

Six pages (18101, 18120, 18124, 18135, 18160, 18710) and the six guard pages, both builds, base `d550b219` and change read on the compute server: the same units agreed on both sides, and no guard page gained a miss.

## Right already

| Part | What was found | Held by |
| --- | --- | --- |
| Radio group, 19142 stop 11 | The group took the focus at 7940 ms and the radio at 7941 ms. A passed focus is no stop (A11-1054). The page kept no recording, so it was not scored again | `test_a11_1232_already_right.py` |
| `data-mathml` | Chromium gives NVDA no value for the attribute. The boxes said `Then, , follows` | `test_a11_1232_already_right.py` |
| Menu item count after Chromium 155 | Changed only for a `list` whose tag is `menubar` or `menulist`. Both elements are behind `MenuElements`, which is `experimental` (off) at 160.0.8195.19. An author's own `<menulist role="list">` would meet it, and none is handled | this page |
| `text-input-type` of a search box after 155 | Neither NVDA 2026.3.2's `source/` nor its virtual buffer reads it | this page |

## Left

* **An unnamed form on Chromium 151.** No supported build; the reason is in `rules.md` `role`.
* **A failed video under `aria-disabled` or `aria-hidden`,** and a relation to a hidden element: the tree has neither.

## 18135 stop 134: the rule is followed, the stop still differs

Replay of pass `full-jan1`, Chromium 160.0.8195.19. Times are from the focus of the stop.

| What | Time | Set |
| --- | --- | --- |
| The page counted the items at the focus | 0 ms | 10 |
| Foresay's moment for NVDA+Tab (the page's `reading`) | 112 ms | last tree read by then: 10 |
| The first tree that holds the new items | read from -1 ms to 235 ms | 20 |
| The boxes' NVDA+Tab | not recorded | 20 |

The tree cannot say whether the items were there at 112 ms. Stops 1 to 9, which A11-991 mended, are not touched: this recording restores an earlier size at stop 134 alone.

**Next check:** have the page count the items of the focused element's kind in its `reading` too (`page_script.py`, where the focus already counts `ofKind`), and tell NVDA+Tab by that count.
