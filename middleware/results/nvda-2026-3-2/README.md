# Foresay on NVDA 2026.3.2 (A11-832)

The runtime moves from NVDA `release-2026.1.1` (`5d92106f`) to `release-2026.3.2` (`4bdd1e4c`), the commit `nvda/pin.json` names in a11ign/nvda-speech-stream. The CLDR names move from `6d3ba86c` to `98f61598`, the submodule at that tag; the English file is the same bytes in both. Python stays at 3.13.16, which NVDA's `>=3.13,<3.14` takes.

* [`nvda-changes.md`](nvda-changes.md): what NVDA changed that can alter what is said or its order, written from the source diff before any replay was read.
* The figures here are counts and page numbers only. The recordings and the page's words stay on the agents host (ADR 0047).

## The port

Foresay patches no file of NVDA. It stubs modules, stands in for the native code and sets attributes. This is each of them, and whether NVDA's code under it changed.

| What Foresay applies | Did NVDA's code under it change? | What was done |
|---|---|---|
| `getLabelInfo` (`emu/standin.py`, `_label_visible`) | **Yes, and it changes speech** (#19409). It is the only change to the native buffer code | Ported: a visible label must also have accessible text, by the rules of `textFromIAccessible.cpp` (its own text, its children's, then its name or description) |
| `winBindings` stub | **Yes, new**: `winBindings.icu`. A stub's `ICU_AVAILABLE` is a class, which is true, so NVDA would cut words with made-up natives and raise no error | `emu/icu_standin.py` says ICU is missing. NVDA then uses Uniscribe for words, and has no sentences |
| `yaml` | **New** import in `config`, for the settings sections add-ons register | Stubbed: it reads a file that is never there. PyYAML is not in the bundle |
| `detect_secrets` | **New** import in `logHandler` | Stubbed: it hides secrets in NVDA's own log |
| `globalCommands`' imports | Yes: `_magnifier` is new and pulls in the screen curtain's natives | `_magnifier` stubbed |
| `braille`, `brailleInput` stubs | Yes: `braille` is a package now, and `brailleInput` is `braille.input` | None: the stub answers for the submodules |
| `regex` | **New** import in `speechDictHandler/types.py` | The real package, at NVDA's own pin (2026.9.29) |
| `speech.initialize()`, repeated by hand in `emu/driver.py` | Yes: it also registers `_setLastSpeechString` | Registered |
| `speechDictHandler.initialize()` | Yes: rewritten around dictionary definitions | None. A test holds that the three built-in rules are loaded, because a missing dictionary raises nothing |
| `EmuBuffer`, which does not run NVDA's `__init__` | Yes: identifiers are normalized, and `table-id` is `(docHandle, id)` | None: the stand-in already gives the document's handle. NVDA's own table tests pass as before |
| `VBuf_*` natives and `VBuf_destroyBuffer` (A11-812) | No: `nvdaHelper/vbufBase` changed only in its build script | None |
| `event_gainFocus`, `_tabOverride`, run as NVDA's own | `event_gainFocus` yes (item 2 of the list), `_tabOverride` no | None |
| `oleacc` and `winUser` constants, read from the source | One new constant | None: `gen_tables.py` writes the same `tables.json` |
| `kernel32` language names | Types only | None |
| `ui.message`, `watchdog`, `appModuleHandler`, the COM classes, `_bytesPerIndex`, `cancelSpeech`, the spy synthesizer | Nothing that reaches them | None |
| Live-region rules in `middleware/runtime/cdp.py` | No: `ia2LiveRegions.cpp` is the same | The version in the comment |

**What the stubs were asked for** (`stubs.LEDGER`, both versions, after booting and running the driver). Only on 2026.1.1: `brailleInput`. Only on 2026.3.2: the submodules of `braille` (`constants`, `display`, `extensions`, `input`, `labels`, `regions` and theirs), `_magnifier`, and `yaml`. `winBindings.icu` is in neither.

**The fleet's settings.** Its captures on 2026.3.2 carry the same three speech settings as on 2026.1.1, so `q3/nvda-fleet.ini` keeps its values.

## The replays

Pass `a809-4b` (80 recordings, two Chromium builds, 119 development pages; the fleet side is NVDA 2026.1.1), replayed at one commit of this repository, `c675e67`, with the bundle of each NVDA. Its stand-ins run on both versions.

| Compared | Recordings | Records | Records that differ | Units that differ, in or out of the figure |
|---|---|---|---|---|
| `main` before the port against the port, both on 2026.1.1 | 80 | 43,527 | 0 | 0 |
| The port on 2026.1.1 against the port on 2026.3.2 | 80 | 43,527 | 0 | 0 |

The only field that differs is `speechMs`, a time measured. **No unit changed, so there is none to explain by the list.** The version each bundle ran was read from NVDA's own `buildVersion`.

| Chromium | NVDA | Figure | Coverage |
|---|---|---|---|
| 159.0.8154.6 | 2026.1.1 | 14,619 of 14,846 units, 98.5% | 14,846 of 26,927 units, 55.1% |
| 159.0.8154.6 | 2026.3.2 | the same | the same |
| 160.0.8195.19 | 2026.1.1 | 14,587 of 14,846 units, 98.3% | 14,846 of 26,927 units, 55.1% |
| 160.0.8195.19 | 2026.3.2 | the same | the same |

**What this does not show.** It shows that the move changes nothing Foresay says on these pages. It does not show that the fleet says the same on both versions: item 10 of the list (alerts) is a change on the fleet's side that Foresay does not follow. That comparison needs the recaptured set (A11-813, step 5). The pages also may hold none of what items 1, 2, 4, 6, 8 and 9 change; `emu/gatefixes/test_label_text.py` holds item 1 by itself.

**Two replays are the same.** The three largest recordings (160.0.8195.19, `pages-000`, `pages-001` and `pages-002`: 11,176 records) were replayed again on the 2026.3.2 bundle. `replay_pass.py diff-records` calls each pair equal but for the times measured.

**Sweeps end on their steps** (A11-816). In the 80 replays of each version no list and no reading ended on `deadline`, and the drain gave up on none (`agreement/time_stops.py`).

## NVDA's own Chrome system tests

`emu/run_cases.py`, the 44 tests in scope on both versions (NVDA has 47 on 2026.1.1 and 55 on 2026.3.2; the new ones use keys or settings the emulator does not have).

| NVDA | Checks that pass |
|---|---|
| 2026.1.1 | 209 of 225 |
| 2026.3.2 | 208 of 225 |

* The one new miss is `test_ariaDescription_sayAll`: say all is cut by sentence now (item 12), and Foresay, with no ICU, still reads it by line. The words are the same.
* The other 16 misses are the same on both. `emu/results-final.txt` records 215 of 227 at an older commit. The four since then that are not in it are native `<article>` elements NVDA's tests expect to hear of (`test_quickNavTargetReporting`, `test_focusTargetReporting`); they fail the same way on `main` at `aed5966`. They come from a change made on purpose, `.changeset/a-native-article-has-no-xml-roles.md`.

## The bundle

The lean linux-x64 bundle gives the same bytes as the full layout over 144 replays of 48 recordings. `regex` adds 0.65 MB to the archive (12.6 to 13.2 MB), with its licence.

## Memory (A11-812)

One reader process, recordings replayed (several fed to one predictor as one run), resident and swap at the start of each page. MB is 1024 KB. In every run the reader held one buffer at most, so A11-812's fix holds.

| Recordings | Pages in one process | Peak, NVDA 2026.1.1 | Peak, NVDA 2026.3.2 |
|---|---|---|---|
| A11-812's own two (pass 31, 159.0.8154.6, `pages-000` then `pages-001`) | 32 | 253 MB | **256 MB** |
| `pages-000` alone | 16 | 240 MB (A11-812) | 240 MB |
| `pages-001` alone | 16 | 195 MB (A11-812) | 199 MB |
| The two heaviest of pass `a809-4b` (160.0.8195.19, `pages-005` then `pages-002`) | 41 | 561 MB | 558 MB |

* **The mark, 300 MB over 30 pages, is met on the pages it was set on**, with no steady growth: 254 to 256 MB from the 19th page to the 32nd.
* **It is not met on the heaviest pages, by either version.** There the memory goes up in steps at some pages and stays (494 MB from the 19th page to the 34th). The move adds nothing to it. What holds it was not looked into.
