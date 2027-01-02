# A11-1232: what each part of the ticket turned out to be

DEVELOPMENT findings on seen pages and made pages, never the production figure (ADR 0047). Counts and causes only. Steps 1 and 2 (the stand-in and the predictor; what the page script and the page's elements say) and step 3 (what needed a reading), each under its own headings.

## Mended

| Part | Rule | Held by |
| --- | --- | --- |
| Linked images | The nearest node of a link role decides, and its address (`AXNodeObject::IsLinked`, `AnchorElement`) | `test_a11_1232_linked.py` |
| Failed video named by a relation or at a focus | Chromium 159's notice, put where 160 leaves it out | `test_a11_1232_media_relations.py` |
| `contenteditable` on an `input` or a `textarea` | Neither is an editing host (`AXNodeObject::IsEditableRoot`): the page's note is the field's `value`, and had been the text inside it | `test_a11_1232_editable_fields.py`, `test_a11_1186_editing_hosts.py` |
| Which boxes hold fixed ones | `LayoutObject::ComputeIsFixedContainer`, with `offset-position`, which the ticket did not name | `test_a11_1232_holds_fixed.py` |
| A set that grew before NVDA+Tab | The page's count with its `reading` (`ofKind`) says whether it had grown, where no tree read by then does | `test_a11_1232_set_at_nvda_tab.py`, `test_a11_1232_set_counted.py` |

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

## 18135 stop 134: left, with the reason

The page now counts the elements of the focused element's kind with its `reading` too, which is NVDA+Tab's moment. Replay of the step 2 recording, Chromium 160.0.8195.19. Times are from the focus of the stop.

| What | Time | Items or set |
| --- | --- | --- |
| The page's count at the focus | 0 ms | 10 |
| The newest tree read when the move is told | 50 ms | 10 |
| The page's count with the `reading` | 100 ms | 20 |
| The boxes' NVDA+Tab | not recorded | 20 |

So the items were there at NVDA+Tab's moment, and no tree Foresay tells the move from holds them. Saying `10 of 20` would take either a size the browser never gave, worked out from a count of elements (wrong where the added elements are another set's, or the page writes `aria-setsize`), or a wait for a later tree, which this ticket's plan rules out. The count does decide the other order: a tree that holds the larger set, read after `reading` (`test_a11_1232_set_at_nvda_tab.py`).

## Step 2's reading

Nine pages (18120, 18135, 18182, 18113, 18137, 18179, 18502, 18510, 18609), both builds, base `b2396e14` and change read on the compute server: the same units agreed on both sides, and no guard page gained a miss. Of 84 saved pages loaded in Chromium, the fixed-box rule answers differently on a fixed element of one (18143, in a box with `content-visibility: hidden`, which is not drawn) and one has a field with `contenteditable` (18182). 18143 is in no scored round, so it was not read.

## Step 3: asked of NVDA

Made pages (`sample-suite/pages/a11-1232/`), both passes on two boxes, Edge, NVDA 2026.3.2: fleet jobs fj-20270102T050917Z-1a8f97 and fj-20270102T052900Z-07d2c4.

| Part | What NVDA did | What was done |
| --- | --- | --- |
| A link that opened a new tab | Says `visited` as the tab opens; the link's states are then linked and visited | The account marks the opener's open documents (`visited_links.py`), and the other pages of that browser context are read again |
| `contenteditable` on an input, at a Tab | `selected` on every field but the walk's first, the editable one and a plain one alike | Nothing: Foresay already says it. A capture with no `selected` is one where the field was the first stop |
| The blank last line | See below | Left |

## Step 3: the blank last line of 18120, 18124 and 18166, left

NVDA's read-through of each ends in `blank`: a line of the document itself on 18120 and 18124, of a section on 18166. Foresay's tree for 18120 ends at the footer, with an empty box as its last child, and 18166 ends in empty boxes too.

**Ruled out,** each a made page where NVDA read no blank last line (`test_a11_1232_end_of_the_buffer.py` holds Foresay to the same list of links): an empty box (with and without an id, two of them, one in the footer), a span of white space, a box of no size, an image with no name, a box hidden after load, a frame under `visibility: hidden` (plain, and presentation with `aria-hidden`), frames not drawn, a hidden box holding a style sheet, a fixed box not drawn, and a frame followed by empty boxes.

**Gives a blank line on both:** a no-break space, a line break, a frame of no size or of one pixel, and a button whose label stands over no-break spaces. None of the three pages ends in one of these.

**Next check:** dump NVDA's own virtual buffer of one of the three saved pages on a box and read its last fields, which name the node the line is of.

**Found on a made page and not mended:** where an empty box is added after load, NVDA reads no blank last line (so it is ruled out too), and Foresay ends the buffer in one. The test leaves this case out.

## Step 3: load speech `clickable` (18141, 18173, 18710)

The first load of each page, read on the compute server on main at `ea3682ab`, against the boxes' records. The extra `clickable` is gone: none of the three says one that the box does not. 18141 and 18710 agree on `clickable`. 18173 says one `clickable` fewer than the box.

## Step 3: 20145, 18538 and A11-909's leftovers

Both builds. "Held" is a reading with the page's clock held.

| Page | Reading | Result |
| --- | --- | --- |
| 20145 | two held, on the agents host | 207 of 209 both times: a landmark and a Tab stop. No graphic is missed |
| 18538 | two held, on the compute server | 165 of 165 both times |
| 18955 | one held, `ea3682ab` | 264 of 266, was 257: a landmark and a list, both agreeing with `scrollAsNvda` on |
| 18978 | one held, `ea3682ab` | 268 of 269, was 265: one form field, not explained |
| 18164, 18514, 18516, 18663, 18679 | full pass of 1 January | no miss |
| 18114, 18519, 18521 (landmarks), 18602 (links) | full pass of 1 January | agree with `scrollAsNvda` and miss without it (A11-1185, the option is off) |
| 18521 (graphics 10 to 13), 18602 (a graphic, a form field) | full pass of 1 January | differ between NVDA's own readings, or as already written down |

Nothing here was mended: no rule in the source decides what is left.

18104 and 18174 moved to A11-1283 (the ticket's Decision of 2027-01-02).
