# A11-807 step 2: why a page goes silent

**Page 18626 did not reproduce in 20 readings.** The same shape (the top document never heard, its frames heard) did reproduce on development page 18148, and its cause is found and fixed. That this is what happened to 18626 in exam 5 is inferred and not observed: exam 5 kept no recording of the DevTools messages.

Counts, ports and builds only; no page's speech is kept here (ADR 0047). Nothing was written in exam 5's folders. No fleet box was used.

## The 20 readings of 18626

Exam 5's frozen snapshot, copied to a home of its own and served on 18626, read by the exam's `production_exam.sh read-one` with `AE_RECORD`, `AE_DUMP` and a log of the DevTools messages. At the end of each walk the test read the page's listener state.

| Build | How | Silent of read |
|---|---|---|
| 160.0.8195.19 | alone | 0 of 5 |
| 160.0.8195.19 | beside 5 other shards | 0 of 5 |
| 159.0.8154.6 | alone | 0 of 5 |
| 159.0.8154.6 | beside 5 other shards | 0 of 5 |

All 20 heard the 168 keys of the walk. The 5 neighbours of each "beside" row read pages 18123, 18148 and 18111 (18537 and 18539 are not on the shared server, so 18123 and 18148 were read twice): 0 of 50 silent.

## The reproduction

A small harness launched Playwright 1.66's headless shell (build 160), attached the runtime's own `cdp.Cdp` to it, and for each load made a new context and page, went to the address, pressed Tab and asked whether the top document's `keydown` was heard. A load is not a reading: there is no walk and no prediction.

| Pages | Loads | Silent |
|---|---|---|
| a small local page, idle and under CPU load, 1 to 24 at once, and with random delays between the install commands | 1,900 | 0 |
| 18123, 18148, 18111 | 120 | 0 |
| 18123, 18148, 18111 | 2,000 | 1 (18148) |
| 18148, with every DevTools message logged | 5,000 | 5 |

## Where the events stop

Row 4 of the plan's table: **the document has no listener.** In each of the 6 silent loads, read through Playwright's own connection: `typeof window.__ae` is `function` (the binding is there), `window.__aeKeys`, `__aeProbe` and `__aeFocused` are undefined (the script never ran on this document), and one message had come from a child frame.

The 5 logged ones have the same sequence (times of the first, from the attach):

| At | Message |
|---|---|
| 0 to 6 ms | the runtime sends `Runtime.enable`, `addBinding`, `Accessibility.enable`, `Page.enable`, `Page.addScriptToEvaluateOnNewDocument`, `Runtime.evaluate` of the listener and `Runtime.runIfWaitingForDebugger` |
| 57 ms | the page starts to navigate (`Page.frameStartedNavigating`) |
| 65 ms | `Runtime.evaluate` is answered with the error `Inspected target navigated or closed` |
| 73 ms | `addScriptToEvaluateOnNewDocument` is answered: the new document is made by then |

So neither of the two ways in ran in the new document. Frames made later got the script, which is why they were heard.

The three recordings of development passes (18148, 18123, 18539) have the same shape: every message came from a frame (no `doc` field), and none from the top document.

## Three whys

1. **Why was the page silent?** Its top document had no listener, so no key press or focus move of it was told.
2. **Why had it no listener?** The page navigated before the commands sent to hold it had taken effect: the navigation ended the evaluate for the document already there, and the script for new documents was in place only after the new one.
3. **Why did nothing put that right or say so?** The runtime sent the evaluate and never read its answer, so an install that failed looked like one that worked. It relied on `waitForDebuggerOnStart` holding the page until `runIfWaitingForDebugger`. The log shows that it did not hold; why the browser let the page go was not established.

## The fix

`Cdp._run_listener` reads the answer and, on an error, runs the listener again (at most 5 times), for a page and for a frame of another site. The script's own guard (`__aeKeys`) makes a second run no change where the first one ran. `runtime/test_silent_page.py` drives `Cdp` with the messages above and fails without the fix.

**With the fix**, the same harness on 18148 heard every top document: 0 silent of 5,300 loads (4,000 at 6 at once, and 1,300 at 3 at once of a run cut off by its time limit). The evaluate was ended by a navigation 90 times in the 4,000 and 40 times in the 1,300, so the race happened and the loads were heard. Most of those 130 would have been heard without the fix too (the script for new documents was already in place), and how many would not was not counted. The evidence that the fix works is the rate: 6 silent of 7,000 loads before (about 4.5 expected in 5,300, and none by chance about 1 time in 100), beside the test.

## The readings with no speech at all

The survey lists 11 readings with no utterance at all, not even the load (18506, 18537, 18140, 18406, 18400, 18111 and one macOS reading). **Not shown to be the same fault.** In the three recordings of this fault the trees of the load were still read, while the recording of 18506 (`pass-a781s3r1`, `pages-007`) has no event and no tree at all. The fix may or may not reach them. From step 1 on they are reported as `unheard`.
