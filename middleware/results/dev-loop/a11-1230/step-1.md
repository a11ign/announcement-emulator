# A11-1230, step 1 of 2: the walk, Escape and typing at the box's age of the page

## One finding: the age, for four different reasons where it is still off

Of 86 rows (nine pages, both builds, five kinds of step), 2 were within 100 ms of the box's first capture before, and 53 after. Each of the 33 rows still over is a step the walk came to after its age had passed. The table is [step-ages-step-1.md](step-ages-step-1.md).

| Rows | Pages | What was already late, and by how much |
|---|---|---|
| 6 | 18104, 18109, 18170 | The lists start at 62.5, 62.4 and 47.0 s, the box's at 26.2, 18.6 and 30.4 s. On 18104 the walk waits the 60 s cap of `waitForTurning` for a page that never rests (`read-160` log). 18109 and 18170 were not traced to one wait. |
| 14 | 18104, 18107, 18174, 18511 | The first Tabs come after the lists: on 18104 because they started late (above), on the others because the walk's lists take longer than the box's (18107: lists from 48.2 s in both, first Tab at 124.7 s, the box's at 106.3 s). Step 2 paces the lists. |
| 5 | 18109, 18511, 18602 | A later Tab: a reading at a stop outlasted the box's gap, and the next key waits for it, as it must (18602 by 0.2 s, 18109 by 2.1 s). |
| 8 | 18135, 18174, 18634 | Escape and typing after the walk. The walk presses on past the box's last press (to 160), at the box's median gap: 18135's Escape is at 80.8 s (box 76.4), 18634's at 76.2 s (box 24.8 s, before this change 51.4 s). 18174's are late from the lists on. |

## Units, the same nine pages, both builds

Before and after are passes of the compute server over the same pages (`a11-1230-base`, `a11-1230-change`).

| Page | Default, 160 | Default, 159 | `scrollAsNvda` on, 160 | on, 159 |
|---|---|---|---|---|
| 18104 (150) | 149 → 149 | 149 → 149 | 149 → 149 | 149 → 149 |
| 18107 (330) | 328 → 328 | 328 → 328 | 328 → 328 | 328 → 328 |
| 18109 (232) | 230 → 230 | 230 → 230 | 230 → 230 | 230 → 230 |
| 18135 (279) | 278 → 278 | 278 → 278 | 278 → 278 | 278 → 278 |
| 18170 (77) | 75 → 76 | 75 → 76 | 69 → 70 | 69 → 70 |
| 18174 (311) | 308 → 308 | 308 → 308 | 308 → 308 | 308 → 308 |
| 18511 (227) | 226 → 226 | 226 → 226 | 226 → 226 | 226 → 226 |
| 18602 (207) | 204 → 204 | 204 → 204 | 207 → 207 | 207 → 207 |
| 18634 (226) | 220 → 222 | 222 → 222 | 220 → 223 | 223 → 223 |

Guard pages (18113, 18137, 18179, 18502, 18510, 18609): no miss gained, the same units in the figure.

## What is left at the places the plan named

- 18109 `stops` 15: the box has "Academic Calendar", the walk "Academic Calenda": one typed character behind at the same press (before: "Housin").
- 18109 `field` 0: both typed at 11.8 s; the box's field holds "Housing", ours "Indianapolis". The age does not explain it; not traced further.
- 18104 `formFields` 7, 18107 `stops` 15 and 28, 18174 `links` 47, 87 and 88: unchanged. The lists are step 2's; 18107's `stops` 15 is A11-1224's key (out of scope).
- 18170 `stops` 16 is now said.

Each place was read once before and once after: which agree every time is step 2's four readings.

## Time of a pass

`a11-1230-base` 12 min 16 s, `a11-1230-change` 8 min 25 s, wall time as each log says. The server is shared, so the two do not say what the waits cost; they do say that the nine pages did not take twice as long (the plan's limit).
