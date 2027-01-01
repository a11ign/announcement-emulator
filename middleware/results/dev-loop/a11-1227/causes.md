# The places the changes of 1 January lost (A11-1227, step 1)

## What was read

The compute server, 1 January 2027, both browser versions (160.0.8195.19 and 159.0.8154.6), the page's clock held, each reading scored with `scrollAsNvda` off and on. A "reading" below holds both versions; a place is wrong in a reading where it is wrong on either.

| Name | Commit | Pages | Readings |
|---|---|---|---|
| `a11-1227-old-*` | `7873b0c7`, before the changes | 18150, 18516 | 4 |
| `a11-1227-pre-*` | `3b008473`, before #526, #527 and #529 | 18150, 18516 | 4 |
| `a11-1227-mid-*` | `4bb51f7f`, main without #527 | 18150, 18516 | 4 |
| `a11-1227-new-*` | `4925811f`, main | 18150, 18516 | 4 |
| `a11-1227-s1-base-*` | `4925811f` | the eight below | 4 |
| `a11-1227-s1-final-*` | this change | the eight below | 4 |

The eight: 18107, 18129, 18150, 18153, 18513, 18516, 18540, 18634.

## The places

A place that differs between readings of one commit is a fault of its own, by the ticket's rule.

| Place | Seen | Cause, and what was ruled out |
|---|---|---|
| 18107 `stops` 15 and 21 | 159: `stops` 15 wrong in 3 of 4 base readings and 4 of 4 of the change, `stops` 21 in 1 and 0. 160: `stops` 15 in 2 and 0, `stops` 21 in 0 and 1 | **A fault of its own**, on main before the changes (13 of 20 and 5 of 20 reads of `7873b0c7`, A11-1225). The runtime takes a tree of the Tab's own millisecond ([A11-1225](../a11-1225/causes.md)). Mended in step 2 (below). |
| 18634 `stops` 24, `links` 53 | Right in all 4 base and all 4 change readings | **A fault of its own**: wrong in 1 of 14 reads of `7873b0c7` and in one of `bbc0d21d`, which has no #527. The page's time ran ahead of the walk's count of it (below). Mended here. **These readings do not show the mend**: the fault did not occur on the base either. The made page does. |
| 18634 `links` 54 and 55 (option off) | Wrong in every base and every change reading | Not moved by this change. No cause was looked for here. |
| 18150 `frames` 0, `landmarks` 0 | Wrong in 1 of 4 `new` readings and 1 of 4 `pre` readings. Right in all 4 of `old`, `mid`, `s1-base` and `s1-final` | **A fault of its own.** It occurs on `3b008473`, so neither #526, #527 nor #529 took it. In the wrong read of `batch-jan1` the load settled before the advertisement was there. **Why the page's script was later is not known.** |
| 18516 `links` 0 and 87 (option on) | Wrong in 2 of 4 `new`, 2 of 4 `mid`, 2 of 4 `pre`, 1 of 4 `s1-base`; right in 4 of 4 `old` and `s1-final` | **A fault of its own.** It occurs on `3b008473` and on `4bb51f7f`, so neither #526, #527 nor #529 is needed for it. #524, #525 and #528 are not ruled out as changing how often. The walk's scrolled button differs between readings; that a tree from before the scroll is taken (`take_walk_tree`) is **ruled out** (below). |
| 18129 and 18634 `graphics` 0 (option off) | Right in every base and change reading | |

## The page's time ran ahead (mended)

`goOn` sent `advance` with no budget. A step that ended by itself while that was on its way left the browser with nothing to bound the page's time: it ran on, by hours, until the next step. A frame was then dated before a `performance.now()` a script had already read, which is how 18634 counts below zero.

Seen on the made page `a11-1227-frame-after-page-time.spec.ts`: on main a frame is dated 16,650,700 ms before a time already read. With the change none is.

* `goOn` stops the page's time first, and goes on only where the step is not over by then. A stopped step keeps its budget (probed here: it ends at 50 ms of its own time, as one never stopped does).
* One `goOn` at a time: of two at once, both stopped the step before either looked, and the second's `advance` could follow an end the first's had brought about.

Not checked: a budget that ends after the stop has been answered. No way to force it was found.

## 18107: the next key decides a tree of the Tab's millisecond (step 2, mended)

Where the tree read for a silent Tab is of the key's own millisecond, has the focus on the element the Tab left, and the next key says the document has it, the key decides (`tabs.py` `tree_of_a_silent_tab`). The newest tree the key then points to can be of the key's millisecond too, and was dropped for that: it is kept.

`compare_replays.py origin/main` over the four `a11-1227-s1-base-*` recordings of 18107, both versions (8 replays, the same browser input on both sides; the focus records are numbered from 1):

| What moved | In how many of 8 |
|---|---|
| Record 16 or 22: main answered with the link the Tab left, the change with the document | 6 (every one in which main had it wrong) |
| Record 128: a Tab main told nothing of (`untoldTabs`) is told on the document | 8 |

Made pages: `runtime/test_a11_1227_tree_after_the_key.py`.

Scored against NVDA on the compute server: `a11-1227-s2-base` (main `50c132a4`) and `a11-1227-s2-change` (`4ff41527`), one reading each of 18107, 18129, 18150, 18153, 18513, 18516 and 18634, both versions, 2,976 places. The same with `scrollAsNvda` off and on:

| Place | main | change |
|---|---|---|
| 18107 `stops` 15, 159 and 160 | wrong | right |
| 18107 `stops` 21, 160 | wrong | right |
| 18107 `stops` 28, 159 | right | wrong |

`stops` 28 is the carousel that turns by itself ([A11-1225](../a11-1225/causes.md)), not this change: replayed from that reading's own recording, main and the change differ only in focus records 22 and 128. No other place moved. 18516 did not lose its link in either reading, which proves nothing about it.

## 18516: the scroll's tree is not the tie (step 2, nothing changed)

Read in the recordings `a11-1227-s1-base-1` to `-4`, Chromium 159; readings 2 and 4 are the two that lack the link.

* Every tree the walk went on over was read for a scroll (its `why` has `asked-scrolled`), which the runtime asks for only once the page's word of the scroll has been handed on. So no tree read before that word was taken, whatever its millisecond: `take_walk_tree` is not the cause, and is not changed.
* What differs is the page: at the same late jump, the readings that have the link ask the page to scroll to "Go to top of page", and readings 2 and 4 do not, as the tree they walk does not have the button then.
* **Not known:** what makes the page's script show the button later in some readings. The walk's reads follow the scrolls by different times from reading to reading.

## 18540's typing

18540's second load often does not end, on main too (A11-1225), and then its `typed` and `field` units are not reached. It uses the same `goOn`, so it was read eight more times on each side (`a11-1227-540-base-*`, `-new-*`).

| Loads of 18540 that ended | main `4925811f` | this change |
|---|---|---|
| `s1` readings | 3 of 8 | 1 of 8 |
| `540` readings | 1 of 16 | 0 of 16 |
| both | 4 of 24 | 1 of 24 |

(A load is one version's walk.) The change's count is lower. With so few loads that ended this does not tell the two apart, and it does not show that they are the same. The commit before "one `goOn` at a time" ended 0 of 8.
