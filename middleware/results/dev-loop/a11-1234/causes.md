# A11-1234: steps told from a page too young or too old

## The shared cause

**What has the focus is told at the wrong age, in two ways.** One finding for the running count and the held thread, which three places show (18634 stops 22 and 23, and the two timed cases of `pages/a11-1142`).

1. **The answer is taken too early.** The box sends NVDA+Tab a median 393 ms after the Tab (13,250 gaps in 128 captures: 5th percentile 246, 95th 516, most 4487). Foresay's reading ended `still` after 100 to 150 ms. At 18634 stop 22 the box asked after about 1,000 ms (its reader first waits for changes near the line to stop, screenreader-worker `src/page-caught-up.ts`). In Foresay's recording the focus came at 190,700 ms with the count at 0, the reading ended at 190,800 with 0, and the tree at 191,000 had 1. NVDA said 0 at the focus and 1 when asked. (Figures from the ticket's plan.)
2. **The pace is one press off.** The box's ages were matched to Foresay's presses by number. On 18634 and 18104 Foresay's walk starts one stop before the box's (A11-761), so the box's long wait at the count was made one stop early.

A held thread is the same mistake in a run whose page notes no timers, as a team's own does not: `sample` counted time in which it could not look as time in which the page was still.

## What step 1 does

| What | Where | Test |
|---|---|---|
| The reading ends when the box asked, and the focus announcement is still told as of the page's first stillness | `page_script.py` `__aeAskReading`, `predictor/as_at_focus.py` `as_first_still`, `walk.ts` | `runtime/test_a11_1234_asked.py`, `fixtures/a11-1234-asked.spec.ts` |
| The box's ages are matched by where the walks land | `moments.ts` `Pace.landed`, `step_ages.py` | `agreement/test_a11_1234_press_shift.py`, `fixtures/a11-1234-asked.spec.ts` |
| A stalled page is not a still one | `page_script.py` `sample` | `runtime/test_a11_1234_asked.py` (`AHeldThreadWithNoTimerNotes`) |

**The corpus is not changed by the first two yet.** No pages file has `asks` or `starts`: step 2 writes them from the box's captures. Until then 18634 stops 22 and 23 are as they were.

The press that matched was waited for by the walk's own number, as nothing says before a press where it lands: the box's first press is made one gap late, and the walk is back on the box's ages once it has passed them. A start counts as found only once the walk has landed on all of `starts`, so with two of them the box's first press is told no ask age, and that stop is read once the page is still.

## Each part of the ticket

| Part | State | Why, or what shows it |
|---|---|---|
| 18634 stops 22 and 23, a running count | Step 2 | The rule is in place, and shown on `pages/a11-1234/count.html`; the box's ask ages come with step 2 |
| Strip's arrow (`pages/a11-1199/strip.html`) | Step 2 | Waits for A11-1252 and A11-1267, which hold the code |
| Form fields walked again from the caret | Step 2 | `q3/sweep.py` is held by the same two |
| A held thread in a run with no timer notes | Mended | `AHeldThreadWithNoTimerNotes`. The reading is used only where the run reports NVDA+Tab (`ANNOUNCEMENT_EMULATOR_REPORT_FOCUS`); no other run says anything of it |
| 18166 `formFields` 0 | Gone | A11-1265: `runtime/test_a11_1265_blank_last_line.py`, `../a11-1265/causes.md` |
| 18602 `graphics` 3 | Gone with `scrollAsNvda` on | The plan's reading of passes `a11-1230-s2-final-all2` and `a11-1265-final`. With the option off Foresay does not scroll, so the row is still missed there |
| A silent Tab, 18107 stops 15 and 21 | Gone | A11-1227: `runtime/test_a11_1227_tree_after_the_key.py` |
| The page's time ahead of the walk's count | Gone | A11-1227: `sample-suite/tests/field/a11-1227-frame-after-page-time.spec.ts` |
| A key's `timeStamp` is not on the page's time | Left | Measured, below. Nothing in Foresay's runtime reads it, and no missed place has been traced to a page that does |
| 18660 `formFields` 0 and 6 | Left | Two scripts of the page add the messaging frames and the last button in either order, and the order changes between readings of the same code (`../a11-1200/causes.md`). The box's order is one draw of the same race |
| 18174 links 47, 87, 88 | Left | The text is in the recording with no link role, and no tree has the `close` control: the page did not serve that content to that load (the plan's reading of pass `a11-1230-s2-final-all2`). No rule over the trees can say it |
| 18104 `formFields` 7 | Left | A listener added 50 ms after the first tree is dropped by `read_again.py` `keep_read_actions` (found by A11-1265, which asked for a ticket of its own; A11-1232 holds the file) |

## `timeStamp` under a held clock

A page held by `Emulation.setVirtualTimePolicy`, its time moved 5 s before each of three Tabs pressed about 1 s apart by the computer's clock. At the three keydowns `performance.now()` was 5019, 10019 and 15019 ms, and `event.timeStamp` was 23, 1027 and 2033 ms: the stamp goes by the computer's clock, not by the page's.

## Not measured

A run on a team's own page has no box to follow, so it keeps the stillness rule. Whether NVDA on an equally busy computer would say the same as Foresay now does after a held thread has not been measured.
