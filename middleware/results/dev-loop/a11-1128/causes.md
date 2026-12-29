# A11-1128: the six units where `off screen` was the only difference in pass owner-16

`off screen` is said for NVDA+Tab alone (`states.py:62/67`, NVDA 2026.3.2), from the focus as it is when the key is pressed (`globalCommands.py:2948`). The causes differ. Two units are a matter of the moment and are fixed here. Three have rules of their own (A11-1129). One is not explained.

## When each reader asks

| Reader | Between the Tab and NVDA+Tab | Source |
| --- | --- | --- |
| guidepup | The Tab's first phrase; 100 ms with the scroll and the element still (1 s at most); guidepup stops speech and waits for 250 ms without speech; the key | `screenreader-worker` `src/capture-probes.ts` `pressTabAndObserve`, `src/clean-capture.ts` `SCROLL_SETTLE_EXPRESSION`; guidepup 0.41.1 `NVDAClient.js` `#stopReading` |
| our own | The same, without the 250 ms: 443 ms after the Tab at the median on 18663, 461 ms at stop 23 (A11-1050's records) | the same |
| Foresay before | 100 ms of stillness counted from the focus | `middleware/runtime/page_script.py` `sample` |
| Foresay now | the same, and the work the focus began has ended (below) | the same |

guidepup's 250 ms is a delay of the tool, not NVDA's rule, and it is not what separated the boxes from Foresay here: in A11-1050's captures (worker 0.38.3) our own reader gives guidepup's answer about `off screen` at all six units. **None of the six would go if the pages were recorded again with our reader.**

## The rule that replaces "still for 100 ms"

A stop's reading ends when the scroll and the focused element have been still for 100 ms, no one-shot timer set since the last key is still to run within the reading's 1 s, 100 ms have passed since such a timer ran, and no finite animation or transition of the element or of what is around it is running or waiting out its delay. The next key and the 1 s limit end it as before. This replaces the description in [off-screen-moment.md](../a11-1058/off-screen-moment.md).

## Each unit, with its times

The times are from the walk's recordings, both builds (160 / 159): `before` is pass owner-16, `after` the reading of 2026-12-29 at commit c6753ae5, the last to change the runtime. A time is when the reading was taken after the Tab. A box is `left, top, width, height` on the page, the window 1889 wide.

| Unit | Before | After | Cause |
| --- | --- | --- | --- |
| 18663 stop 23, `View Zetto UL Jacket` | 236 / 247 ms, left 3089, `off screen` | 449 / 468 ms, left 1200, on screen. Agrees on both builds | **The reading was taken before the slider had brought the link in.** The page sets a 250 ms timer as it scrolls to the focus, and slides when it runs, so it is still for longer than 100 ms first. Fixed |
| 18663 stop 55, `Explore our efforts` | 261 / 186 ms, left 2288, `off screen` | 821 / 868 ms, left 399, on screen. Agrees on both builds | The same. Fixed |
| 18100 stop 1, `America 250` | 117 / 114 ms, box 48 x 0 | 104 / 107 ms, the same box, still differs | **Not a moment.** The link is 48 x 0 px with a 0 px font and nothing moves. In the planning run, taking its 0 x 0 text out of the recorded reading turned the answer to on screen in both builds: `placed_twice` puts the link where its empty text is. A11-1129 |
| 18626 stop 76, `Ask NOVA` | 110 / 127 ms, box 0 x 0 | 110 / 116 ms, the same box, still differs | **The page is calmed too early.** The button grows from `scale(0)` by an animation (0.2 s delay, 0.25 s long), which the walk pauses at the load (`as-captured.ts`), so it never grows. In the planning run it was 75 px wide when paused 2.5 s later; the boxes calm the page 2.9 to 3.1 s in. A11-1129 |
| 18145 stop 0, `Skip to main Navigation` | the stop's reading holds nothing of the link; the browser focuses it one Tab later, read 125 / 123 ms after that Tab | 108 / 118 ms, still differs | **No reading of an element the browser did not focus.** NVDA's own Tab goes one link further than the browser's, and an element not read is answered "on the screen" (`off_screen.py` `unreached`). A11-1129 |
| 18104 stop 21, a `You Tube` frame's document | no reading: a frame of another site; the stop before it is read about 110 ms after its Tab with the window scrolled to 727 | the same, still differs | **Not explained.** The window is 1041 high and ends at 1768; the frame's top is at 1754 (planning run), so 14 px show, by the walk of the boxes' clips that is on screen, and both readers of the boxes say `off screen`. No line of Chromium's or NVDA's source was found that decides it, and no record holds how far the boxes had scrolled |

## The pages read

`dev_loop.sh --only 18100,18104,18145,18626,18663,18112,18115,18179,18688` against owner-16, one reading for each build, with the guard pages 18113, 18137, 18502, 18510 and 18609. No unit is lost on any page and no reading had to be repeated. 18663 gains 2 units on each build. 18112 and 18688 gain their typed field, which is A11-1123's (owner-16 is older) and is not counted for this ticket. The figures for 18100 are from a second run of it alone. In the first it lost 1 unit on each build: it was the run's first page, and the runtime did not hear the walk's `Control+Home` nor its first Tab, which scored the last stop out of order. The second run heard both and matches owner-16.

How long the readings waited, ms (median / longest), and how many ended at the 1 s limit:

| Page | Before 160 | After 160 | Before 159 | After 159 | At the limit, all four |
| --- | --- | --- | --- | --- | --- |
| 18100 | 108 / 128 | 111 / 134 | 110 / 135 | 110 / 134 | 0 |
| 18104 | 110 / 151 | 147 / 276 | 109 / 142 | 148 / 170 | 0 |
| 18112 | 110 / 469 | 109 / 484 | 111 / 492 | 111 / 482 | 0 |
| 18115 | 111 / 187 | 128 / 242 | 110 / 211 | 127 / 209 | 0 |
| 18145 | 109 / 145 | 109 / 221 | 110 / 157 | 110 / 235 | 0 |
| 18179 | 108 / 120 | 110 / 127 | 110 / 122 | 109 / 132 | 0 |
| 18626 | 111 / 165 | 110 / 130 | 111 / 145 | 110 / 132 | 0 |
| 18663 | 112 / 254 | 128 / 858 | 112 / 289 | 130 / 926 | 0 |
| 18688 | 111 / 249 | 115 / 166 | 112 / 218 | 114 / 138 | 0 |

The longest wait, 926 ms on 18663, is 74 ms short of the limit: a slower host could end such a reading at `limit`, as it would have been read before the rule. The host was heavily loaded during this reading.
