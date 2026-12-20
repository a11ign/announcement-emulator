# A11-765, pass 2: a named link that holds block content keeps its children (18407's cards). Dropped

Counts, pages and kinds only (ADR 0047). A predictor-side change (`emu/standin.py`), scored by replay (`replay_pass.sh`) over the recordings of `a765-1b`, both builds; replays are deterministic (A11-646), so one replay stands for one reading. Not committed: the fix is dropped.

## The cause found

`standin.py` renders no children of a link whose name the author gave (aria-label), as a port of gecko_ia2.cpp's fillVBuf has it. 18407's cards are `<a aria-label="Olathe - ..."><img><div><h3>Olathe</h3><p>..</p></div></a>`, and the fleet's NVDA lists their heading and graphic; Foresay's buffer holds the name alone. That is 7 headings, 6 graphics and the link texts at links i 43-46 of 18407.

## What was tried (replay, 160 / 159, over `a765-1b`)

| variant | 18407 | other pages | combined | development | exam 4 |
|---|---|---|---|---|---|
| before (`a765-1b`) | - | - | 97.0% / 97.1% | 98.0% / 98.0% | 93.8% / 93.8% |
| every named link renders its children | +13 -3 | 14 pages lose 4 to 17 units each, ~70 in all | 96.5% / 96.5% | 97.4% / 97.5% | 93.3% / 93.4% |
| only a link that holds block content (a heading, a paragraph, a non-inline box) | +13 -3 | ~35 lost on 12 pages (18167: 16) | 96.8% / 96.9% | 97.6% / 97.7% | 94.2% / 94.3% |
| and whose name is not the very words of its content | +13 -3 | the same, one fewer | 96.8% / 96.9% | 97.6% / 97.7% | 94.2% / 94.3% |

## Why it is dropped

The keep rule: the combined figure falls on both builds (development -0.3 to -0.4). Exam 4 rises 0.4 and the 18407 units agree, so the cause is real, but the rule that separates 18407's cards from the links where the fleet says the name alone is not found. Where the fleet says the name alone, the links are of two kinds: ones that hold only inline content (a picture, an icon, plain text), which the block test separates; and tiles of the same shape as a card (marksandspencer.com's, an `aria-label` over an `img`, an `h2` and a `p`) where the fleet lists no heading. The second kind has the shape of 18407's cards and the opposite answer, so one rule over the DOM does not decide them; the fleet's page state (a tile in a carousel it did not show, or NVDA's own condition on what it renders) is the open question. Nothing was committed; the stand-in's rule is unchanged.

## For a later run

Read, in the fleet's records of the M&S tiles and 18407's cards, whether the heading is in the fleet's heading list at the same walk position (a carousel slide state), and what NVDA 2026.1.1's gecko_ia2.cpp does with an explicit name and children (the fleet runs NVDA 2026.1.1; the stand-in ports an older reading of it).
