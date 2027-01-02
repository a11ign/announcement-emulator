# A11-1283: causes (ports and counts only, ADR 0047)

## 18104, formFields 7 (step 1, mended)

* The page's `load` handler draws a widget, and the widget adds its click listener a few tasks later.
* Foresay read the loaded page once before that (`why` `installed`, `loadComplete`) and once after (`load`, `pageshow`), 50 ms of the page's time apart (recording of `batch-jan2`, build 159.0.8154.6).
* `keep_read_actions` took the first for NVDA's buffer. NVDA builds its buffer after the load's handlers (`source/virtualBuffers/__init__.py:613`).
* Also found: the listener script keeps one waiting note for 20 ms, and a change of the page wrote over the note of the load. On a made page the script sent `installed`, `mutation` and no note of the load.

### Reading, compute server, main fc3e46a7 beside the change

Read twice, at 0186498d and at fe36674e, with the same figures. The commit between them changes the listener script and a test.

| port | units before | units after, each build, `scrollAsNvda` off and on |
|--|--|--|
| 18104 | 149 of 150 | 150 of 150 |
| 18538 | 165 of 165 | 165 of 165 |
| 18141 | 210 of 210 | 210 of 210 |
| 18173 | 363 of 363 | 363 of 363 |
| 18710 | 281 of 281 | 281 of 281 |

The server's standing guards (18113, 18137, 18179, 18502, 18510, 18609) gained no miss.

### Reading, agents host, 19602

19602 is not among the saved pages the server serves. It was read here (`dev_loop.sh --only 19602`, `AE_PAGE_CLOCK=1`, one reading each side), main fc3e46a7 beside 7abdb3be.

| port | units before | units after, each build, `scrollAsNvda` off and on |
|--|--|--|
| 19602 | 175 of 177 | 175 of 177 |

The two `formFields` units that miss are the same on both sides: none was gained or lost. The standing guards, read in the same two passes, gained no miss.

## The other rows

Their causes are in the ticket's plan, and steps 2 to 5 read them.
