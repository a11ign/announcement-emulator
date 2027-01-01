# A11-1230: each step at the page's age at which NVDA made it

Step 1 ([step-1.md](step-1.md)): Tabs, Escape and typing. Step 2: each kind of list begins at its age in the capture, and a kind whose age has passed begins at once (ticket Decision, 1 January 2027).

## Units, the nine changing pages

Agreed of all units, as after step 1 then now. Pass `a11-1230-s2-nine-3`, and `a11-1230-s2-check3` for 18170.

| Page | Default | `scrollAsNvda` on | Note |
|---|---|---|---|
| 18104 | 149 / 149 | 149 → 150 in one build, else same | |
| 18107 | 328 (159), 330 (160) | same or better | |
| 18109 | 230 of 232 | same | |
| 18135 | 278 | same | |
| 18170 | 76 of 77 | 70 of 77, as after step 1 | its own ticket |
| 18174 | 308 | same | |
| 18511 | 226 | same | |
| 18602 | 204 | 207 | |
| 18634 | 222 to 223 | 223 to 225 | one unit differs between readings |

No guard page gained a miss in the three readings of the nine.

## All 129 pages

Pass `a11-1230-s2-final-all2` (commit c312b79e) against `a11-1230-s2-before-all`. The `before` of this comparison is the walk from **before the ticket** (eed64ed3, with a log of when each kind began), not step 1's.

| Agreed units | 160 before → after | 159 before → after |
|---|---|---|
| Default | 27,954 → 27,957 | 27,959 → 27,955 |
| `scrollAsNvda` on, against the default before | 27,954 → 27,968 | 27,959 → 27,966 |

Of 27,998 units after, in each build. The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss. Pages with fewer agreed units:

* 18166, both builds, both settings: 357 → 356 of 358, the Tab stop `close, button, focused`. A second reading of the final code (`a11-1230-s2-guards`) repeats it. Which step lost it is not traced.
* 18540, 159: 153 of 153 → 146 of 146. Seven typed units left the figure: the walk made no Escape or typing there (box: 99 s and 103 s). The `before` pass made none in 160 either.
* `scrollAsNvda` on only: 18153 (one `graphics` unit lacks `content info landmark`) and 18170 (above the floor in the default reading, 70 of 77 with the option).

Time of the pass: 83 min 9 s before, 88 min 16 s after, on a server shared with other work.

## When the lists begin

The table for every page: [step-ages-step-2.md](step-ages-step-2.md). Of 3,040 rows, 10 were within 100 ms of the box before and 1,720 after. 1,316 were reached after their age had passed; 4 are steps the walk did not make (18540).

An `--only` reading prints every kind begun 100 ms or more after the box's age, with both ages (`late_kinds.py`). The pass of all pages counted 380 of 903 in 160 and 391 in 159 with its code of then, which left out a kind at exactly 100 ms.

**A second walk is not paced.** Where a page's step plan ends a direction on its steps, the walk is made a second time, and the lists that did not end so are taken from it. It waits for no age. This was so on 119 pages in each build. A kind taken from it has no age, and none is made up: the reading's output says beside the late ones how many such kinds each page has and which (`no age: second walk`). On the guard pages' pass (`a11-1230-s2-guards`), whose reports are still served, it names 13 kinds on 5 of 8 pages in each build.

## The 26 minutes (9 expected) of the first reading

Not sleeping on an age: the wait for an age moves the page's held clock. The one sleep on the wall is the page clock's own wait before a load, and step 1's pass (8 min 25 s) had more of it (13 waits, 616 s summed over copies) than the 26-minute one (11 waits, 478 s). What the extra time went into was not measured.

## 18170: why its lists began at 51 to 77 s, the box's at 30 s

Read from a logged pass (`a11-1230-s2-trace`), page ages: load 0.35 s, read-through done 3.5 s, `waitForTurning` done 44.5 s, settled 47 s.

* Our rule `waitForTurning` moved the page's clock about 41 s past NVDA's. Mended: in a paced walk it is capped at the box's age of the lists, less the settle.
* The walk was then held for a quiet page (up to 10 s) on a carousel that never rests. Mended: a walk is queued once the box's age has come.
* The walk reads through before its first kind, about 2.5 s of page time: headings begin at 33 s (box 30.4 s). Not mended; handed on as a finding.

With `scrollAsNvda` on, 18170 still names other slides than the capture in `graphics`, `links` and `lists`, also where the kind begins on time. The ticket's Decision hands this on to a ticket of its own.
