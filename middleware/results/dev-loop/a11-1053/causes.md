# The 72 missed units on the element lists, by cause (A11-1053)

Chromium 160: the six `*-listed` rules of `docs/rules.md`, in `owner-12` (40) and exam 8 (32), split before any change. Counts, ports, kinds and causes only (ADR 0047). `a11-1048/count_misses.py` counts the same units.

* **(a)** the element is not in Foresay's tree
* **(b)** it is there and the search passes it
* **(c)** the walk left it out or stopped early
* **(d)** it was there at another time than the boxes read it
* **(e)** the boxes' own walk is at fault
* **(f)** both list the element; the words or their order differ (none of a to e)

(f) is added to the ticket's five: these units are on the lists under a rule of the list, and none of (a) to (e) is true of them.

## By kind

| Kind | (a) | (b) | (c) | (d) | (e) | (f) | all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| links | 6 | 0 | 3 | 8 | 0 | 17 | 34 |
| graphics | 5 | 0 | 1 | 6 | 0 | 2 | 14 |
| formFields | 1 | 0 | 0 | 6 | 0 | 2 | 9 |
| landmarks | 2 | 0 | 0 | 0 | 0 | 5 | 7 |
| lists | 2 | 0 | 0 | 2 | 0 | 2 | 6 |
| headings | 0 | 0 | 0 | 2 | 0 | 0 | 2 |
| all | 16 | 0 | 4 | 24 | 0 | 28 | 72 |

## By page

| Page | (a) | (b) | (c) | (d) | (e) | (f) | all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 18102 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 18114 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| 18133 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| 18141 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| 18157 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| 18164 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 18166 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 18170 | 0 | 0 | 0 | 10 | 0 | 0 | 10 |
| 18174 | 3 | 0 | 0 | 0 | 0 | 0 | 3 |
| 18514 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 18519 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 18521 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 18538 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 18602 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| 18627 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 18676 | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| 18678 | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| 18688 | 4 | 0 | 0 | 0 | 0 | 0 | 4 |
| 18712 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 19041 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 19043 | 0 | 0 | 0 | 3 | 0 | 0 | 3 |
| 19065 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 19066 | 0 | 0 | 0 | 3 | 0 | 0 | 3 |
| 19069 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| 19071 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 19090 | 3 | 0 | 0 | 0 | 0 | 0 | 3 |
| 19096 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 19097 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 19107 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| 19110 | 0 | 0 | 0 | 0 | 0 | 6 | 6 |
| 19112 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| 19113 | 0 | 0 | 0 | 5 | 0 | 0 | 5 |
| 19115 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| 19140 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| all | 16 | 0 | 4 | 24 | 0 | 28 | 72 |

## Every unit

Unit: the pass and the position in the list of that kind, from 0.

| Page | Kind | Unit | Cause | Held by | Evidence |
| --- | --- | --- | --- | --- | --- |
| 19041 | landmarks | exam-8 7 | f | A11-1043 | words of the first landing |
| 19043 | graphics | exam-8 0 | d | A11-1042 | the boxes read the dialog's buffer and Foresay the page's |
| 19043 | formFields | exam-8 0 | d | A11-1042 | the boxes read the dialog's buffer and Foresay the page's |
| 19043 | headings | exam-8 0 | d | A11-1042 | the boxes read the dialog's buffer and Foresay the page's |
| 19065 | lists | exam-8 0 | f | A11-1043 | words of the first landing |
| 19066 | links | exam-8 0 | d | A11-1042 | the same |
| 19066 | formFields | exam-8 0 | d | A11-1042 | the same |
| 19066 | headings | exam-8 0 | d | A11-1042 | the same |
| 19069 | links | exam-8 92 | f | fixed (A11-1044) | a node NVDA hides was not hidden (`gecko_ia2.cpp:709-712`) |
| 19069 | links | exam-8 93 | f | fixed (A11-1044) | a node NVDA hides was not hidden (`gecko_ia2.cpp:709-712`) |
| 19069 | links | exam-8 94 | f | fixed (A11-1044) | a node NVDA hides was not hidden (`gecko_ia2.cpp:709-712`) |
| 19071 | landmarks | exam-8 3 | f | A11-1043 | words of the first landing |
| 19090 | landmarks | exam-8 17 | a | left | the list of 11 items the boxes say is in none of the trees sampled, and both builds miss it |
| 19090 | lists | exam-8 0 | a | left | the list of 11 items the boxes say is in none of the trees sampled, and both builds miss it |
| 19090 | lists | exam-8 5 | a | left | the list of 11 items the boxes say is in none of the trees sampled, and both builds miss it |
| 19096 | links | exam-8 39 | f | left | both list it; Foresay's name has its words twice |
| 19097 | links | exam-8 61 | f | left | both list it; Foresay lacks `collapsed` |
| 19107 | links | exam-8 80 | c | fixed (A11-1018) | the same (`a11-1044/closing.md`) |
| 19110 | links | exam-8 0 | f | fixed (A11-1040) | `same page` said by Foresay only |
| 19110 | links | exam-8 1 | f | fixed (A11-1040) | `same page` said by Foresay only |
| 19110 | links | exam-8 2 | f | fixed (A11-1040) | `same page` said by Foresay only |
| 19110 | links | exam-8 3 | f | fixed (A11-1040) | `same page` said by Foresay only |
| 19110 | links | exam-8 6 | f | fixed (A11-1040) | `same page` said by Foresay only |
| 19110 | links | exam-8 7 | f | fixed (A11-1040) | `same page` said by Foresay only |
| 19112 | links | exam-8 82 | c | fixed (A11-1018) | the same (`a11-1044/closing.md`) |
| 19113 | links | exam-8 0 | d | A11-1042 | the same |
| 19113 | links | exam-8 1 | d | A11-1042 | the same |
| 19113 | formFields | exam-8 0 | d | A11-1042 | the same |
| 19113 | formFields | exam-8 1 | d | A11-1042 | the same |
| 19113 | lists | exam-8 0 | d | A11-1042 | the same |
| 19115 | links | exam-8 37 | d | left (A11-1044) | `a11-1044/closing.md`: the page's script shows the link |
| 19140 | links | exam-8 6 | f | left | both list it; Foresay lacks `visited` |
| 18102 | lists | owner-12 2 | f | left | both list it; `current` is said at another place |
| 18114 | formFields | owner-12 1 | d | left (A11-1018) | `a11-1018/closing.md`: no tree that holds the page as swept has the button |
| 18133 | links | owner-12 0 | d | left | the link is in the first tree of the page (2643 nodes) and in none of the 834-node trees read after it |
| 18141 | links | owner-12 0 | f | A11-1043 | words of the first landing |
| 18141 | graphics | owner-12 0 | f | A11-1043 | words of the first landing |
| 18141 | formFields | owner-12 20 | f | A11-1043 | words of the first landing |
| 18157 | links | owner-12 50 | c | fixed (A11-1018) | a link to the top that the page does not draw took a step of the walk |
| 18157 | graphics | owner-12 6 | c | fixed (A11-1018) | a link to the top that the page does not draw took a step of the walk |
| 18164 | links | owner-12 53 | f | A11-1028 | Foresay lists the same words one place later (`a11-1028/step-1.md`) |
| 18166 | formFields | owner-12 0 | f | A11-1028 | Foresay lists the same words last (`a11-1028/step-1.md`) |
| 18170 | links | owner-12 0 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | links | owner-12 13 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | links | owner-12 14 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | graphics | owner-12 0 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | graphics | owner-12 1 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | graphics | owner-12 2 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | graphics | owner-12 3 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | graphics | owner-12 4 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | formFields | owner-12 0 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18170 | lists | owner-12 2 | d | ruled out (A11-1003) | a strip of slides on a timer |
| 18174 | links | owner-12 47 | a | left | two links the page's script adds are in the 159 tree of the pass and not in the 160 tree; the third unit is the list out of step after them. Why the two builds' pages differ is not known |
| 18174 | links | owner-12 87 | a | left | two links the page's script adds are in the 159 tree of the pass and not in the 160 tree; the third unit is the list out of step after them. Why the two builds' pages differ is not known |
| 18174 | links | owner-12 88 | a | left | two links the page's script adds are in the 159 tree of the pass and not in the 160 tree; the third unit is the list out of step after them. Why the two builds' pages differ is not known |
| 18514 | landmarks | owner-12 0 | f | left | both list the region; Foresay reads a first line the boxes do not, and both builds' trees hold both |
| 18519 | formFields | owner-12 19 | a | A11-1028 | not said in Foresay's list (`a11-1028/step-1.md`); the tree was not read here |
| 18521 | landmarks | owner-12 6 | f | A11-1028 | Foresay lists the region without its link (`a11-1028/step-1.md`) |
| 18538 | links | owner-12 46 | f | left | both list it; Foresay lacks `clickable` (rule `clickable`) |
| 18602 | links | owner-12 1 | f | left | both list it; Foresay says words more (a graphic in the link, a first line of the landmark) |
| 18602 | graphics | owner-12 3 | f | A11-1028 | Foresay says it first and without the landmark (`a11-1028/step-1.md`) |
| 18602 | landmarks | owner-12 7 | f | left | both list it; Foresay says words more (a graphic in the link, a first line of the landmark) |
| 18627 | links | owner-12 52 | f | A11-1028 | Foresay lists it with another landmark before it (`a11-1028/step-1.md`) |
| 18676 | links | owner-12 82 | a | this ticket | image with a white-space `alt`, which Chromium 160 leaves out (`ax_node_object.cc` 1237-1256) |
| 18676 | graphics | owner-12 9 | a | this ticket | image with a white-space `alt`, which Chromium 160 leaves out (`ax_node_object.cc` 1237-1256) |
| 18678 | links | owner-12 57 | a | this ticket | the same |
| 18678 | graphics | owner-12 3 | a | this ticket | the same |
| 18688 | links | owner-12 62 | a | this ticket | the same |
| 18688 | graphics | owner-12 6 | a | this ticket | the same |
| 18688 | graphics | owner-12 20 | a | this ticket | on 160 only; placed here by the reading after the change, which matched it |
| 18688 | graphics | owner-12 23 | a | this ticket | on 160 only; placed here by the reading after the change, which matched it |
| 18712 | landmarks | owner-12 1 | a | A11-1028 | not said in Foresay's list (`a11-1028/step-1.md`); the tree was not read here |

## The biggest cause, and the second

The biggest cause this ticket could take is an image whose `alt` is white space only (8 units on 18676, 18678 and 18688). Dialog pages (11 units) are A11-1042's, 18170 (10) was ruled out (A11-1003) and 13 units were already fixed.

The second: no rule is established. Of the units nothing holds, the largest group is 6 units of (a) on two pages, 18174 and 19090, and why those elements are missing is not known, so they do not show one rule. No ticket is filed for it.

## Read after the change

One reading of 18676, 18678 and 18688 with six guard pages, `dev_loop.sh --only`, in both builds. The 8 units matched on Chromium 160. The guard pages gained no miss.

## Seen on the way

Chromium 160 gives every image inside an `<a href>` the linked state (`ax_node_object.cc` 354 and 3228); `runtime/axtree.py` sets it on links and text only, and `emu/standin.py` makes up for it in three cases. No unit here falls on it.

