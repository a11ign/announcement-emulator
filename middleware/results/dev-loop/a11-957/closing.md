# A11-957: the frame of 18116 that is walked and not heard: the count, and the renewal against the real loss

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, builds and pass names only.

**Result: a loss is caught, and the renewal restores it** (first row of the plan's table). `runtime/cdp.py` is not changed. That the renewal restores the real loss is now shown, not inferred: the listeners are **there and not reached**, not gone.

## The count

`python3 middleware/agreement/frame_silence.py --page 18116 ~/.local/share/a11ign/dev-loop*/readings`, on 2026-12-25. About 3 minutes.

| page script the reading ran | readings | silent | heard |
|---|---|---|---|
| before the renewal | 20 | 3 | 17 |
| with the renewal | 27 | 0 | 27 |

* Silent: `pass-owner-2` on 160, A11-902's `pass-903` on 160 and `pass-941` on 159.
* No pass of the plan's count had been tidied away. The script reproduces it.
* Nine of the 20 are readings whose walk test failed before its walk was kept (`frameStops` `-`): their frame told 25 keys and focus moves, so they are heard. All nine are from before the renewal. A silent reading with no walk would be `unknown` and not counted (there is none), so among the readings with a walk the figure before the renewal is 3 of 11. All 27 with the renewal have a walk. A pass copied to another dev-loop home (`dev-loop-a11-832`'s copy of `pass-a809-4b`) is counted once.
* 0 of 27 alone allows a true rate of up to about 10% (95% bound). The probe below is what closes the question.

## The probe

`catch_loss.mjs` opens the saved 18116 as the corpus walk does up to its first Tab, in 160.0.8195.19, with the page script's renewal held back and kept callable, and presses 3 Tabs in the games frame. No screen reader and no runtime reads the page.

```
node catch_loss.mjs <folder with @playwright/test 1.66.0 in node_modules> <address of 18116> [--loads 40] [--jobs n] [--early-read] [--shipped] [--control]
```

**Plain loads seldom can show the loss.** The loss needs the `srcdoc` document to take the window over after the script has run in the frame's first document. In the first 40 plain loads that happened in none (`replacedDocument: false` in each), so they say nothing about the loss or the renewal. It is a matter of timing: **in one of 2 later plain loads it happened by itself, and that frame was silent, its listeners there and never called, and the renewal restored it**.

`--early-read` makes every load such a one: it reads each `srcdoc` frame's `contentDocument` as the frame is put in the page, which is what 18116's own script does (A11-902, step 4).

| run | loads | replaced document | silent | heard after the renewal |
|---|---|---|---|---|
| plain | 40, then 2 | 0, then 1 | 0, then 1 | the 1 |
| `--early-read` | 2 (stops at the second loss) | 2 | 2 | 2 |
| `--early-read --control` (listeners taken off first) | 2 | 2 | 2 | 2 |
| `--early-read --shipped` (renewal automatic, as a reading runs it) | 20, all judged | not told (`--shipped`) | 0 | not needed |
| `--early-read --shipped --control` | 2 | not told | 2 | not tried: the script had renewed already |

In each of the 2 caught losses of `--early-read`, and in the unforced one:

* The frame's window had one `keydown` and one `focusin` listener (`DOMDebugger.getEventListeners`): **there**.
* 3 more Tabs with nothing done to the frame were silent too, and a breakpoint on each listener was hit 0 times: **not reached**. Nothing else came from the frame either (its `keyup` listener tells a `tick`).
* The real renewal (`__aeRenew`), once: the next 3 Tabs told 3 keys and 3 focus moves, and each breakpoint was hit 3 times.

Earlier runs of the probe as it was being written caught 7 more losses with `--early-read` (5 and then 2), all restored by the renewal. In every load with a replaced document and the renewal held back, the frame was silent.

The control shows that the probe reports a loss where the listeners are gone, and tells that from the real one: with `keydown` and `focusin` taken off, the frame still told its `keyup` ticks, and in the real loss it told nothing.

The probe stops at its second loss, and the plan's cap was 40 loads. The plain loads used it up with nothing that could be lost, so the loads with `--early-read` and after are beyond it.

## What is still not known

* **Why Chromium does not call listeners that are registered.** It is out of this ticket's scope, since the renewal restores them.
* **Why adding the same listeners again restores them.** The window's listeners are the same by type and count before and after. The renewal also adds the document's `load` listener and sets the observers on the new document. Which step restores them was not separated.
* **The rate in a reading.** The probe forces the take-over. It does not say how often a reading has one, and it does not attach the runtime, which also reads the page's tree.
* The one failing reading of A11-902 found a probe's own listener still answering an event dispatched from the page above. This probe did not repeat that: it pressed keys only.

## Row for `results/dev-loop/README.md`

Not added there, since many tickets edit that file:

| `a11-957/` | the silent frame of 18116: the count over kept recordings, and the renewal shown to restore the real loss (`closing.md`, `catch_loss.mjs`) |
