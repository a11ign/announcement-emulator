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

The buffer kept in both; alternated. "With" is a first form of the change, which did not wait on a later move's answers.

| run | lost without | lost with | drain s without / with |
|---|---|---|---|
| 1 | 16 | 3 | 6 / 7 |
| 2 | 27 | 6 | 8 / 9 |
| 3 | 9 | 0 | 10 / 26 |
| 4 | 16 | 3 | 20 / 25 |

No key was unheard in these 8 runs.

## As merged

| | lost events | unheard keys | drain s | p95 event to prediction s |
|---|---|---|---|---|
| with the 3 s wait, 4 runs | 0, 0, 0, 0 | 0, 0, 0, 0 | 38, 41, 39, 22 | 39, 29, 27, 14 |
| no wait, 3 runs | 0, 0, 0 | 2, 1, 2 | 37, 51, 52 | 16, 36, 21 |

Every unheard key of the runs with no wait is a first or second Tab of the first test, pressed before Foresay was listening. Step 4 has the report say so.

## What is left

* **The first Tabs of a run**, as above.
* **A loss between the browser and the runtime, seen once.** In one run of the first form (with the wait) 52 events were lost and 82 keys unheard: the runtime's recording holds 418 of the second page's 500 keydowns, so the others never reached it before the page closed, 2 s after its last Tab. No prediction was dropped. It did not recur in the 7 runs above.
* **Speech still runs behind the Tabs** by up to 50 s on this loaded host. Nothing is dropped for it.
