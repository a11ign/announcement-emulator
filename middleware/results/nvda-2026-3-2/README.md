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
