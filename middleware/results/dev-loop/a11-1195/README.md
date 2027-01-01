# Empty pieces of NVDA's speech (A11-1195)

The rule, with its source lines, is the `empty-piece` row of [rules.md](../../../docs/rules.md): `phrase` keeps every string of a speech sequence, as the fleet's record does. No page's words are here (ADR 0047).

## What the development pages have

Counted over `dev-loop-owner-final/out/final/units/units.jsonl` (a pass older than A11-1186): 56,108 units, 129 pages, both builds. A unit has an empty piece where its phrase, split at `, ` (a comma that ends it counted as followed by a space), has a blank piece.

| | units | pages |
| --- | --- | --- |
| NVDA's phrase has one | 264 | 35 |
| of those, it ends in one | 34 | |
| Foresay has fewer than NVDA | 6 | 18149 |
| Foresay has more than NVDA | 0 | |

By channel: links 162, landmarks 40, lists 38, form fields 10, headings 6, stops 4, field 4. The 6 are `field`, `formFields` and `stops` of 18149 in both builds. The other 258 have as many as NVDA already: the structure lists are made by `q3/sweep.py` `phrase_of`, which drops none.

## 18149 and 18122, read on the compute server

Base `24c8d303`, change `d7bcb7cc`, both builds, `scrollAsNvda` off and on.

| Page | units before | after | what changed |
| --- | --- | --- | --- |
| 18149 | 205 of 208 | 207 of 208 | `field` 0 and `stops` 77 agree; `stops` 85 stays (accepted in A11-1186) |
| 18122 | 149 of 149 | 149 of 149 | nothing |

## Replay of the development pages

`compare_replays.py 24c8d303 d7bcb7cc` over `pass-final`.

| Build | Pages replayed | Recordings that differ | Failed |
| --- | --- | --- | --- |
| 160.0.8195.19 | every development page (129) | 26 of 130 | 0 |
| 159.0.8154.6 | the 27 pages: those that differ on 160, and 18122 and 18149 | 26 of 27 | 0 |

The same 26 pages differ on both: 18102, 18107, 18111, 18134, 18139, 18146, 18149, 18158, 18171, 18180, 18506, 18509, 18510, 18511, 18519, 18539, 18604, 18608, 18659, 18660, 18676, 18678, 18685, 18688, 18689, 18704. On each build 362 strings differ, all in the `text` and `utterances` of speech records (the focus moves, and 18539's load).

**No agreed unit is lost.** A unit is compared by `repeatFocus` (a stop or a field), by a structure list, by the load's first utterance (the title) or by a typed echo. Read over the replays' answers, none of these differs: `repeatFocus` is the same on every record, no list differs, no title differs, and every differing `text` belongs to a record that has a `repeatFocus`, which is compared in its place.

Of the new strings, 216 are a phrase NVDA said somewhere on the same page where the old string was none. 4 old strings (18509) are words NVDA's list of links has and the new ones are not: they are the `text` of focus moves, which no unit compares.
