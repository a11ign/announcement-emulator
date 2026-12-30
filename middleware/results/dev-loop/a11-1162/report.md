# A11-1162: a key the test pressed is lost without a word

## Cause

The walk keeps two of NVDA's keys from the page with a capture listener on `window` (`sample-suite/tests/corpus/start.ts`): `Control+Home` and the first Tab after it. Listeners on one target are heard in the order they
were added. The runtime reaches the browser after a worker's first test has begun. A document made before it did gets Foresay's listener only after the document's scripts (`runtime/frame_listening.py`
`_run_listener`), so the guard, added at the first node, is ahead of it and stops both keys before Foresay hears them. The report is lost before the listener: not in it, not on the way to the runtime and not in the
runtime. `lostEvents` counts only events that arrived, so no count named it.

Shown by `runtime/test_a11_1162_first_page.py` on a page of three links: with no wait for the listener the runtime hears no `Control+Home` and two of three Tabs, and the first event of a page that takes
`Date.now` away is dated by the runtime. With the wait, it hears all of them.

## How often

Walks that pressed Control+Home over the kept recordings, counted by page from the `{"k":"page"` rows:

| recordings | walks | no Home heard | pages |
| -- | -- | -- | -- |
| `owner-15` | 258 | 0 | |
| `owner-16` | 258 | 5 | 18133, 18153, 18514, 18536, 18602 |
| `owner-17` | 258 | 1 | 18609 |
| `only-18a` | 70 | 1 | 18164 |
| `only-18b`, `only-18c` | 30 | 0 | |
| `dev-loop-a11-1158` | 56 | 1 | 18179 |
| `dev-loop-a11-1153` | 18 | 2 | 18113 |
| all | 948 | **10** | |

Each of the 10 heard 159 Tabs and each of the other 938 heard 160. In each of the 10 the page's first event is dated by the runtime. The Tab stop out of order that A11-1158 saw on 18179 is one of them.

## Fix

* `openPage` waits, in an agreement run with Foresay, for the listener in the document it is about to leave (`window.__aeKeys`), before every `goto`. 10 s is the last guard, and reaching it is said.
* A named key that a test pressed and no page told of is a `lostEvents` entry of cause `unheard`, and `own_page.py` reads the page again for a lost Tab or Control+Home.

## Page 18164, five readings on Chromium 160

Each with `SHARDS=3 dev_loop.sh <out> --only 18164 --record --wait 1800` on Chromium 160 alone, in `DEV_LOOP_HOME=~/.local/share/a11ign/dev-loop-a11-1162`, BEFORE `owner-17` (`86bae3d93f`), AFTER commit `a4579699`.

| reading | walks (18164 and 6 guard pages) | with 1 Home and 160 Tabs | 18164 before and after | 18113 before and after |
| -- | -- | -- | -- | -- |
| r1 to r5, each | 7 | 7 | 188 and 188 of 189 units | not read (lost part of its page), then 193 of 193 |

These five readings could not have failed often enough to prove the fix: the base lost a press in about 1 walk in 70 to 1 in 100. The test on the generated page is what shows it, every time.
