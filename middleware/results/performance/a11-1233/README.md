# 500 Tabs 40 ms apart (A11-1233, step 3)

The benchmark's `focus-500` browser case (2 tests, 500 buttons, with sweeps), on the agents host (16 cores) under other runs' load, 2 January 2027. Base: `origin/main` at `fc3e46a7`. In every run below but the first table's, each test waits 3 s after `goto` before its first Tab, so that startup is not counted as a loss.

## Cause

A profile of one replay of a base recording (`--no-sweeps --report-focus`): `VBuf_createBuffer`, NVDA's buffer built from every node, was 274 of 447 s, in 1,744 calls. Between focus moves the trees differed only in the states `focused` and `offscreen`, which the buffer holds as one attribute each. Patching them left 2 builds, the replay took 176 s (profiled both times), and all 987 records were equal to the base's.

## The buffer alone

| | unheard keys | drain s | p95 event to prediction s | speech s |
|---|---|---|---|---|
| base, no wait | 20 | 179 | 148 | 92 |
| buffer kept, no wait (2 runs) | 2, 1 | 47, 56 | 28, 31 | 25, 26 |

Base with the wait, 3 runs: lost 0, 40, 80; unheard 0, 0, 31; drain 192, 80, 70 s. Every lost event was a focus move `unanswered`: the browser answered in order, half of the answers over 1.3 s and the last after 7.8 s, and a question was given up 1.5 s after it was asked.

## With and without the wait for a queued move

The buffer kept in both; alternated.

| run | lost without | lost with | drain s without / with |
|---|---|---|---|
| 1 | 16 | 3 | 6 / 7 |
| 2 | 27 | 6 | 8 / 9 |
| 3 | 9 | 0 | 10 / 26 |
| 4 | 16 | 3 | 20 / 25 |

No key was unheard in these 8 runs.

## What is left

* **Not 0 yet.** With both changes, lost events were 0 to 7 in most runs, and one run of 11 lost 52 events and left 82 keys unheard. In that run the runtime's recording holds 418 of the second page's 500 keydowns: the others never reached it before the page closed, 2 s after its last Tab. The loss is between the browser and the runtime, not in speech.
* Before the change to `resolution.py`, runs with the buffer kept also had 9 unheard keys in one of 4.
* The first Tab of a test can be pressed before Foresay is listening (1 unheard key in runs with no wait). Step 4 has the report say so.
