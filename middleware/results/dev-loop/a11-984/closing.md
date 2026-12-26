# A11-984: a framed document that is never heard

## What was seen

Build-readings of 18104 kept on the agents host before this ticket, counting the `page` events of its embedded video frame (the plan's count, 2026-12-26):

| listener code | build-readings | frame lost |
|---|---|---|
| with the two extra listeners (A11-931 passes 1, 2, 4, 5) | 8 | 8 |
| without them | 28 | 4 |

So `main` lost the frame too. This corrects a statement of A11-931's note, "Listeners of its own were tried and dropped": the listeners are not needed for the loss.

## The state of a lost frame

Read with the two listeners put back and a temporary probe (neither is committed). The frame was lost on 160 and heard on 159.

In the lost reading the frame's document **had no listener**: the binding `__ae` was there and `__aeKeys` was not. Its script context was reported as the runtime enabled the domains, together with the page's own, and no
`Page.frameNavigated` or `Page.frameAttached` came for it. The document had been made before `Page.addScriptToEvaluateOnNewDocument` took effect. That is A11-807's race: `_run_listener` covers it for the page's main
document, and nothing covered a frame of the page's own origin, which has no target of its own.

## The fix

* As a page's listener goes in, each frame it already has is asked whether it can be heard (`_check_frames`), and so is each that loads a document afterwards (`Page.frameStoppedLoading`).
* A frame of another site is a target of its own, and the same holds of the frames it already has: they are asked too. The test makes this one; 18104 has none.
* A frame that is not heard is cured and asked again; after `LISTEN_TRIES` it is said on stderr. A frame that runs no listener at all (a sandbox without `allow-scripts`) has nothing to cure, and is said once, at once.

## Readings after

`dev_loop.sh --only 18104 --record --primary-only`, frame events per build-reading (7 heard, 0 lost):

| what was read | passes | build-readings | frame events in each |
|---|---|---|---|
| stress shape, without the fix, with the probe | 1 | 2 | 0 on 160, heard on 159 |
| stress shape, with the fix | 3 | 6 | 7 |
| plain, `cdp.py` before frames of another site's own frames were asked | 2 | 4 | 7 |
| plain, with those asked | 1 | 2 | 7 |

No guard page (18113, 18137, 18179, 18502, 18510, 18609) lost a unit in any of them. No line saying a page or frame could not be listened on was found in the logs of the readings with the fix.

Not all readings ran the final `cdp.py`. The stress shape with the fix was read before two checks of one document were merged into one (`checking`), before the frames inside a frame of another site were asked, and before a frame that runs no listener was said; the first two plain passes before the last two of these; the last pass before the last (18104 has no such frame).

## Not established, and not checked

* Why two more listeners made the frame's document come before the script every time. They change when things happen; that it is timing is an inference.
* That the four earlier losses without them were this same race: their recordings show the same silence from load, and the state of their frames was not probed.
* A frame whose window a new document took over, one without the binding, and one whose listeners were dropped were not seen on 18104. The test makes each of them.
* No full pass.
