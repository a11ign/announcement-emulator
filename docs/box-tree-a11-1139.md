# Foresay run on the tree a box's NVDA had (A11-1139)

One trial on `a11y-worker-9`, 30 December 2026: worker 0.39.12, our NVDA from build run 52674371725 (the add-on with `treeRecording` on by default, never merged), Edge 156.0.4314.42. It read the two control pages, the five
trial pages and 18679, one pass each. Foresay is the pass `owner-17` (build 159.0.8154.6). The numbers are in [`sorted.json`](../middleware/results/box-tree-a11-1139/sorted.json); the captures, which hold page text, stay on the
host (`~/.local/share/a11ign/fleet-records/a11-1139/`, ADR 0047). The tool is [`middleware/agreement/box_tree`](../middleware/agreement/box_tree/).

## The answer

* **On the box's tree, Foresay's NVDA side says what the box said.** 4,223 of 4,287 keys that could be run (98.5%), and on the control pages its whole lists miss nothing.
* **No unit of the 30 was a wrong rule inside NVDA's code.** 13 are wrong information, 13 are pages that had moved on, 4 are wrong rules of ours outside NVDA's code.
* **Do it for some misses, not for every one** (see "Is it worth it").

## The sorted units

Each unit was missed on both builds. Numbers are the unit's number in its list in the pass.

| page | units | sorted as | property, function or change |
| --- | --- | --- | --- |
| 18604 | graphics 6, 7, 8; links 19, 29, 57, 58 | wrong information | the image inside a link's `::after` holds one space in the box's buffer and nothing in ours |
| 18710 | Tab stops 1, 32 | wrong information | the visited state of the link: the box's browser had visited the address |
| 18712 | Tab stop 14 | wrong information | the focused document's off-screen state, and its text |
| 18712 | landmarks 1; frames 1 | wrong information | one `div` with text inside the player's frame, which our tree does not hold |
| 18679 | Tab stop 38 | wrong information | the button's off-screen state (see below) |
| 18685 | Tab stops 74, 75, 88 | wrong rule, outside NVDA | the order of Foresay's Tab walk |
| 18710 | field 0 | wrong rule, outside NVDA | what Foresay says of a field focused by a click |
| 18170 | graphics 0 to 4; links 0, 13, 14; form field 0; list 2 | page moved on | the carousel had another slide shown, between the pass's readings and the trial (05:49Z) |
| 18170 | landmarks 2; form field 11 | page moved on | the search field's placeholder, which is its name, differs from load to load: A11-1132's captures of 30 December read the longer one, the trial (05:49Z) the shorter; one of 798 snapshots of our recording holds the shorter |
| 18170 | Tab stop 13 | page moved on | the slide with this link was not shown when our pass tabbed: 304 of 798 snapshots of our own recording hold the link, the last one does not |

**How each was decided.** The tool's three tests are: the swap (the box's buffer under Foresay's NVDA side), the walk of our own tree's buffer (does the unit show there?), and putting our value of one differing
input back into the box's buffer (does the unit's words change?). Where those did not settle a unit, it was settled by hand from the buffers, the box's focus object or the kept captures; `evidence` in `sorted.json`
says which for each row. Four kinds of row rest on less than the others:

* **18604.** The elements and their attributes are equal on both sides; only the image's text differs. The markup cannot show whether Edge gave that space or NVDA's `fillVBuf` made it, so a fault in our port of
  `fillVBuf` is not ruled out. Taking the image out of the box's buffer gives Foresay's words for links 57 and 58.
* **18685.** The words are equal and only their order differs. The swap does not press Tab, so it tests nothing here: the class follows the rule table (order is ours), not an experiment.
* **18710 field 0.** The trial did not click the field. On Tab, the box says Foresay's words. On a click, both readers said the pass's words in the kept captures of 29 December (A11-1132).
* **18679 stop 38.** Foresay's tree **does** hold a focusable button with no name at that place, marked off screen. Why its Tab walk makes no stop there is not established: the box's buffer for that key was
  dropped for size. Said on A11-1149.

## The control

18100 and 18600 had no misses in `owner-17` (342 and 734 units).

* **Whole lists:** the swap adds none (103 and 220 listed units, no miss in the box's lists or the swap's).
* **Key by key:** 6 of 453 keys differ on 18100, 12 of 744 on 18600. None is a unit of a list, and each of the 18 has one of three causes, all in what the swap is given, none in a rule:
  * 8: a container's name ("out of list", a landmark) said on one side only. NVDA announces what the cursor newly entered or left, and the swap's earlier position is not always the box's (the first line read, a Tab
    after `nvda+tab`, `control+home`).
  * 8: Enter on a button. The box says only the changed state; the swap has no state-change event and says the whole button.
  * 2: `nvda+tab` after a Tab whose buffer was dropped for size, so the swap still stood where the last key it ran left it.

No unit of the trial pages rests on a key of these kinds.

## The three blurs

**Browser version (Edge 156 against Chromium 159).** On the control pages every unit agrees, yet the last page-wide buffers differ (elements with a different value):

| input | 18100 (257 elements) | 18600 (666) |
| --- | --- | --- |
| `class`, `text-align`, context-menu action (read by no speech rule) | 178, 230, 230 | 465, 645, 645 |
| click actions (`clickAncestor`, `doDefault`) | 134 | 461 |
| `link-target` | 1 | 61 |
| state 65536 | 48 | 46 |
| an element on one side only | 27 | 21 |
| the visited state, the off-screen state | 0 | 0 |

So a difference in `link-target`, state 65536 or an element's presence is weak evidence alone (18604 therefore rests on the image's text and on the box's words, not on the list of differences), and a difference in the
visited state or the off-screen state is strong (18710, 18712, 18679).

**The slow record.** The recording costs NVDA's main thread 10 to 26 ms a key on average, most of it the focus chain (26 to 55 ms each time it is read). It did not change what was said: on seven of the eight pages
the trial's lists are, item for item, those of A11-1132's three captures by the same reader and worker release without recording. On 18170 they differ by 2 to 30 items, and A11-1132's own captures differ there by up
to 3; the page is a carousel. Capture length is within the spread of A11-1132's (seconds, trial / without): 18100 159 / 151 to 165, 18600 257 / 230 to 249, 18679 251 / 243 to 246, 18710 234 / 235 to 244.

**The reader.** The pass is scored against guidepup's captures of 22 December; the trial is read by our reader. In A11-1132's three captures by each reader, the two differ on six of the 30 units, all on 18170
(graphics 0, 1, 2; links 13, 14; list 2), where the carousel also differs between captures of one reader. The other 24 are alike in both.

## Cost

| | |
| --- | --- |
| box time | 65 minutes (05:33:28Z to 06:38:44Z): put-on 11, captures 29, put-back 10, the rest waiting between steps and one refused put-back |
| a page on the box | 3 to 4 minutes |
| main thread | 10 to 26 ms a key |
| bytes a page, unpacked | 15 to 62 MB |
| bytes a page, packed | 1.2 to 4.2 MB |
| buffers a page | 64 to 122 |
| on the host | 0.5 to 3 minutes a page for the swap, and 2 to 3 minutes to find our own tree in the pass's recordings |

**The size bound cuts.** On six of the eight pages the add-on dropped buffers over its per-document bound (4 to 109 events), and up to 224 keys a page could not be run, mostly late in the Tab walk. It left 18679's
stop 38 and, on 18685, keys near its units unrun.

## Is it worth it

**For some kinds of miss, not for every one.**

* **Worth it** where Foresay's words differ from NVDA's on an element that stays on the page (18604, 18710 stops, 18712). One run of about 4 box minutes a page named the input, on 13 units.
  Put several pages in one trial: put-on and put-back cost 20 minutes whatever the number.
* **Not worth it** for pages that change from load to load (13 of the 30 units, all on 18170): compare further captures of the same page first, which needs no special build.
* **Not useful as it stands** for Tab order or Tab stops (4 units and stop 38): the swap does not press Tab.
* **Before the next one:** raise the add-on's size bound, or send what changed rather than the whole buffer.

## Limits

* NVDA's markup leaves out a control with no text (`storage.cpp:275`), so "an element on one side only" means "absent or empty".
* A name that is also the content is in the markup as text, not as a name. Without a focus chain the swap takes the name from the text.
* One capture a page is one run: a unit that depends on timing was seen once.
* The box was one machine with one window size and one browser history.
