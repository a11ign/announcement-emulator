# A11-959: why Foresay's words were wrong on a busy host

Pass owner-6 (code 27c7624, Chromium 159, load 23 to 27 on 16 cores). Read from the recordings, with no new reading. The calm recording is pass owner-5's (commit c9a8d94): the calm re-read of owner-6 kept none.

**Not one of the ticket's three causes, for four of the five pages.** The pages were whole and no file was late. Foresay fell behind, and its rules decided by when it got round to something and not by when it happened.

| Page | Cause | Evidence |
| -- | -- | -- |
| 18148 | **A.** The question "which element took the focus" was given up after 1.5 s, while the browser was reading the page's tree and could not answer. The move was then matched by the page script's guess at a name, and a namesake answered | The first busy tree is whole: 1,884 nodes, 219 links, all 41 icon characters, loaded, as in the calm recording. It took 18.1 s to read and the next 16.8 s (calm: 0.7 s). Of 162 moves 22 ended `timeout` and 21 `no-element` (calm: none). With those 43 answers filled in and nothing else changed, 160 of 160 stops of the calm walk are as the calm ones; as read, 144 |
| 18153 | **B.** "The page has gone quiet" is judged by the clock when a tree is handled. The predictor was up to 121 s behind and never idle, so no load went quiet and no late sweep was made | Busy: 1 sweep, `endedBy: finish`. The same recording replayed with each row handled as it arrived: 5 sweeps, the last `endedBy: key`, as in the calm pass |
| 18705 | **B and C** | 195 s behind. Busy: 69 links, 4 landmarks. Without the lag: a late sweep with 71 links and 5 landmarks. Without C alone, lag kept: also 71 and 5 |
| 18679 | **C.** A `keyup` that a script dispatched was taken for the test's first key and froze the load's tree | Only 3 s behind, and removing the lag changes nothing (167 links). Dropping that one `keyup` gives 165 links and 60 graphics, as in the calm pass |
| 18180 | **D.** A focus move is answered from the tree after it, although the tree being read as it happened shows it | The tree read while the move was made (63,937 to 64,063 ms) has the control focused and `expanded`; the next, at 64,505 ms, has it `collapsed`, and that was told |

`no-element` has a cause of its own: the page script kept the last 64 focused elements, and by the time the browser answered, 99 to 103 moves had been made.

The predictor was at most this far behind (calm pass in brackets): 18148 159 s (22 s), 18153 121 s (0.5 s), 18180 248 s (3 s), 18705 195 s, 18679 3 s (1 s).

**Not known.** Why handling one tree took about 4 times longer (18148: 0.51 s against 0.13 s at the median) while the speech cost the same (92 ms against 98 ms). Writing the recording to a stalled disk is a candidate: both passes used `--record`.

## What step 1 changes (`cdp.py`)

A and C. The browser is asked until it can answer, to 20 s, while a tree read of the page is in flight or wanted; the page script keeps 1,024 focused elements; a `keyup` a script dispatched is noted as `scripted-key`. B, D and the report's words for a move with no answer are step 2.
