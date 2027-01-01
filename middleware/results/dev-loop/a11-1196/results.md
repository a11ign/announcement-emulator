# A11-1196: converting again only what changed

A whole read now converts again only the nodes whose answer from the browser changed (`runtime/converted_again.py`), and converts the page whole where it cannot tell that is safe.

**In short.** Most of a tree is unchanged, and the two trees were equal at every read compared. The conversion itself is cheaper, by less than hoped on two of the three slowest pages. The compute server's seconds for a whole page show **no gain that can be told from noise**. On 18173, 18540 and 18708 next to nothing is taken in part.

## The share of unchanged nodes

Counted by `python3 middleware/agreement/unchanged_nodes.py <pass-final> --ports <the ten>` over the recordings of the pass `pass-final`, both builds. Each tree is set beside the tree before it of the same page, and nodes are matched by `uid`. "Identical" is every field equal; the fourth column leaves out the box and `off screen`. "Same shape" is the same nodes, each with the same parent and role. A recording also holds the reads made from a few changed nodes, so these are shares of trees, not of whole reads.

| Page | Build | Trees | Nodes identical | Identical but for box and off screen | Reads with the same shape |
| --- | --- | --- | --- | --- | --- |
| 18112 | 159 | 406 | 88.5% | 98.3% | 335 of 405 |
| 18112 | 160 | 407 | 88.4% | 98.1% | 336 of 406 |
| 18519 | 159 | 479 | 68.4% | 99.3% | 474 of 478 |
| 18519 | 160 | 479 | 68.4% | 99.3% | 474 of 478 |
| 18144 | 159 | 567 | 88.2% | 99.1% | 559 of 566 |
| 18144 | 160 | 457 | 85.4% | 98.8% | 450 of 456 |
| 18114 | 159 | 309 | 76.5% | 86.7% | 189 of 308 |
| 18114 | 160 | 308 | 76.4% | 86.6% | 188 of 307 |
| 18708 | 159 | 377 | 70.8% | 96.3% | 336 of 376 |
| 18708 | 160 | 370 | 70.5% | 96.2% | 330 of 369 |
| 18689 | 159 | 371 | 80.3% | 86.4% | 317 of 370 |
| 18689 | 160 | 353 | 78.9% | 85.1% | 296 of 352 |
| 18173 | 159 | 294 | 89.9% | 98.9% | 288 of 293 |
| 18173 | 160 | 318 | 90.7% | 99.0% | 312 of 317 |
| 18160 | 159 | 446 | 93.0% | 99.6% | 444 of 445 |
| 18160 | 160 | 441 | 92.9% | 99.6% | 439 of 440 |
| 18657 | 159 | 382 | 85.5% | 98.6% | 363 of 381 |
| 18657 | 160 | 391 | 85.6% | 98.7% | 374 of 390 |
| 18540 | 159 | 388 | 85.1% | 92.3% | 354 of 387 |
| 18540 | 160 | 393 | 84.9% | 92.1% | 358 of 392 |

| Page | Build | What changed, in how many of the reads with the same shape |
| --- | --- | --- |
| 18112 | 159 | underline 5 |
| 18112 | 160 | underline 8 |
| 18519 | 159 | backgroundColor 25, color 25, state.focusable 8, restriction 8 |
| 18519 | 160 | backgroundColor 25, color 25, state.focusable 8, restriction 8 |
| 18144 | 159 | underline 108, backgroundColor 5, color 5 |
| 18144 | 160 | underline 104, backgroundColor 4, color 4 |
| 18114 | 159 | liveStatus 3, liveAtomic 2, containerLiveBusy 2, liveRelevant 2, containerLiveAtomic 2, containerLiveStatus 2, containerLiveRelevant 2 |
| 18114 | 160 | liveAtomic 2, containerLiveBusy 2, liveRelevant 2, containerLiveAtomic 2, containerLiveStatus 2, containerLiveRelevant 2, liveStatus 2, italic 1 |
| 18708 | 159 | backgroundColor 45, color 8, nameFrom 6, name 6, text 2, wordEnds 1, wordStarts 1, sentenceStarts 1 |
| 18708 | 160 | backgroundColor 44, color 8, nameFrom 6, name 6, text 5, wordEnds 2, wordStarts 2, sentenceStarts 2 |
| 18689 | 159 | nameFrom 6, name 6, url 1 |
| 18689 | 160 | nameFrom 8, name 8 |
| 18173 | 159 | color 48, backgroundColor 10 |
| 18173 | 160 | color 46, backgroundColor 10 |
| 18160 | 159 | color 104, backgroundColor 35 |
| 18160 | 160 | color 104, backgroundColor 35 |
| 18657 | 159 | display 9, backgroundColor 1 |
| 18657 | 160 | display 9, backgroundColor 1 |
| 18540 | 159 | textSelStart 3, textSelEnd 3, fontSize 3, docLoadingProgress 1, liveBusy 1, docLoaded 1, state.collapsed 1 |
| 18540 | 160 | textSelStart 3, textSelEnd 3, fontSize 3, docLoadingProgress 1, liveBusy 1, docLoaded 1, state.invisible 1, state.collapsed 1 |

## In part against whole

A new reading of the ten pages here, with `AE_CHECK_CONVERSION`: each whole read's answer is also converted from scratch and the two trees are compared in full. It ran in the first build (160); the other pages of the table are the loop's guard pages, read with them.

| Page | Whole reads compared | Differences | In part | Nodes made again, in part | Most frequent reasons for converting whole |
| --- | --- | --- | --- | --- | --- |
| 18112 | 384 | 0 | 312 | 0.02% | changed shape 66, page state 2, other elements 2 |
| 18519 | 473 | 0 | 428 | 0.01% | filter 23, other elements 7, an attribute 7 |
| 18144 | 328 | 0 | 260 | 0.05% | after an incremental read 32, changed shape 27, page state 3 |
| 18114 | 296 | 0 | 153 | 0.01% | changed shape 137, other elements 4, page state 2 |
| 18708 | 363 | 0 | 3 | 0.00% | an attribute 247, changed shape 54, display 54 |
| 18689 | 267 | 0 | 205 | 0.04% | changed shape 57, page state 2, other elements 1 |
| 18173 | 304 | 0 | 1 | 0.00% | refused frame 300, page state 2, changed shape 1 |
| 18160 | 562 | 0 | 544 | 0.10% | overflow-x 10, page state 7, changed shape 1 |
| 18657 | 188 | 0 | 113 | 0.03% | other elements 34, after an incremental read 18, changed shape 7 |
| 18540 | 349 | 0 | 0 | – | refused frame 340, page state 6, changed shape 3 |
| All ten | 3514 | 0 | 2019 | | |

With the guard pages, 4,140 reads were compared, with 0 differences. All 16 pages of the reading ended in 160. It ran the runtime of d43bb6f2; `main` was merged again after it (A11-1190 changes `incremental.py` and `page_raw.py`), and that merge has the unit tests alone.

An earlier reading, of the same runtime before the merge of `main` and without the port on each line, compared 7,000 reads more, in 160 and part of 159: 0 differences.

## Seconds, on the compute server

Seconds of each page's whole test. Base is `main` (24c8d303), change is this branch. The two of a pair were read side by side.

| Page | Build | Base 1 | Change 1 | Base 2 | Change 2 |
| --- | --- | --- | --- | --- | --- |
| 18112 | 159 | 757 | 564 | 526 | 565 |
| 18112 | 160 | 813 | 594 | 589 | 498 |
| 18519 | 159 | 587 | 487 | 480 | 486 |
| 18519 | 160 | 628 | 557 | 486 | 485 |
| 18144 | 159 | 579 | 472 | 478 | 471 |
| 18144 | 160 | 618 | 526 | 477 | 470 |

The first base took 33 minutes of wall time and the second 22, on the same commit, so the first pair says how busy the server was more than what changed. The second pair is within 2% on 18519 and 18144, and moves both ways on 18112. An earlier pair, of an older commit of this branch against the `main` before the merge, was also level (469 to 609 against 477 to 584). The server said of each base that it was read with uncommitted changes, though each was handed in as a commit of `main`. The number of tree reads for each page is not given: what `foresay-server fetch` returns holds no count.

**Words.** Of 3,960 units, 2 differ in what Foresay says between base and change of the second pair and 2 of the first: Tab stops of 18112 that say `visited` in some readings and not in others. `main` against `main` differs at the same stops (base 1 says `visited` in both builds, base 2 in neither), so the change did not make it. No other word differs. The guard pages gained no miss.

## One conversion, by part

Consecutive raw reads captured from local readings, up to 40 a page, converted both ways here (milliseconds, means; the host was loaded, and `Dom.of` in particular is noisy).

| Page | Nodes | `Dom.of` | Whole | In part (reads) | Refused, then whole (reads) | Mean of a whole read, before to after |
| --- | --- | --- | --- | --- | --- | --- |
| 18112 | 6,166 | 162 | 524 | 245 (21) | 199 + 524 (11) | 686 to 571 (17% less) |
| 18519 | 2,103 | 197 | 381 | 189 (21) | 14 + 381 (18) | 578 to 481 (17% less) |
| 18144 | 2,581 | 42 | 262 | 126 (32) | 15 + 262 (7) | 304 to 195 (36% less) |

The plan's stop rule was to leave the reuse out if the mean fell by less than a quarter on all three; 18144 falls by more.

## Which part to shorten next

1. **A refused frame.** 18173, 18510 and 18540 have one at most reads, and each such read is converted whole. Keeping the rest where the same frame is refused as before would open those pages to the reuse.
2. **A changed shape, and an attribute.** A node added or removed converts the whole page (18114: nearly half of its reads). On 18708 an attribute changes at two reads in three, and 3 reads of 363 are taken in part.
3. **`Dom.of` and the comparison**, which are made over the whole page at every read.
4. **The browser's own part**, 0.16 to 0.38 s a read (A11-1192): asking for less is not measured here.
5. **Why the whole test's seconds do not follow.** Not established. Before more is taken off the conversion, measure what the walk waits for on the server.
