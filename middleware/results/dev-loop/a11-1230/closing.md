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

## When the lists begin

The tables: [step-ages-step-2-nine.md](step-ages-step-2-nine.md). Of 212 rows, 2 were within 100 ms of the box before and 130 after. The rest were reached after their age had passed. Every kind begun late is printed by an `--only` reading with both ages (`late_kinds.py`).

## The 26 minutes (9 expected) of the first reading

Not sleeping on an age: the wait for an age moves the page's held clock. The one sleep on the wall is the page clock's own wait before a load, and step 1's pass (8 min 25 s) had more of it (13 waits, 616 s summed over copies) than the 26-minute one (11 waits, 478 s). What the extra time went into was not measured.

## 18170: why its lists began at 51 to 77 s, the box's at 30 s

Read from a logged pass (`a11-1230-s2-trace`), page ages: load 0.35 s, read-through done 3.5 s, `waitForTurning` done 44.5 s, settled 47 s.

* Our rule `waitForTurning` moved the page's clock about 41 s past NVDA's. Mended: in a paced walk it is capped at the box's age of the lists, less the settle.
* The walk was then held for a quiet page (up to 10 s) on a carousel that never rests. Mended: a walk is queued once the box's age has come.
* The walk reads through before its first kind, about 2.5 s of page time: headings begin at 33 s (box 30.4 s). Not mended; handed on as a finding.

With `scrollAsNvda` on, 18170 still names other slides than the capture in `graphics`, `links` and `lists`, also where the kind begins on time. The ticket's Decision hands this on to a ticket of its own.
