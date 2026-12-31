# What NVDA changed between 2026.1.1 and 2026.3.2 that can alter what is said

This list was written from NVDA's source diff (`5d92106f` to `4bdd1e4c`, 595 commits) and committed **before** any replay on the new version was read. Every unit that a replay changes is
explained by an item here, or it is a defect in the port. An item is added only by citing the source diff, never because a unit changed.

Items 1, 3, 6, 7, 8 and 9 were corrected against the source after an independent review, also before any replay was read. The numbers are the plan's, so items 3 and 7 stand in the second table.

## Can reach a unit Foresay is scored on

| # | What changed | Where | NVDA issue |
|---|---|---|---|
| 1 | A visible `<label>` with no accessible text (all of it `aria-hidden`, for example) no longer counts as naming its control, so the control's own name is always reported. The same check decides whether a table's name is written as its summary, and whether a checkbox's or radio button's name is its content | `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp`, `getLabelInfo`. The release notes name Firefox; the code serves Chromium too | #19409 |
| 2 | Focus mode: the text cache is filled after the object is spoken and not before, and a table's id has one form in both places. In an ARIA grid, a move no longer repeats both headers | `browseMode.py`, `event_gainFocus`; `virtualBuffers/gecko_ia2.py`, `_normalizeControlField` | #17750 |
| 4 | A single character that is selected or unselected is spoken through spelling, so a capital can be announced | `speech/speech.py`, `speakSelectionChange` | #19505 |
| 5 | Character mode is closed at the end of a spelled sequence (a command to the synthesizer, not a word) | `speech/speech.py`, `_getSpellingSpeechAddCharMode` | none given |
| 6 | White-on-black circled letters (all of A to Z) and squared letters (all but A, B, O and P, which are emoji) become Latin letters when Unicode normalization is on, which it is by default. NVDA's release notes also name regional indicators; the code has none | `textUtils/__init__.py`, `_buildSupplementaryNormalizationTable` | #19608 |
| 8 | Symbol names: Finnish, Simplified and Traditional Chinese changed, Bengali is new. The Chinese character descriptions changed too (spelling only). **English and every other language are unchanged** | `locale/*/symbols.dic`, `locale/zh_*/characterDescriptions.dic` | |
| 9 | Language names: a Windows locale number is resolved by Windows and not by Python's table. Only text whose language comes as a number is affected | `languageHandler.py` | #20589 |
| 10 | `role="alert"` also speaks the headings, lists, list items and paragraphs inside it (#14990) | `NVDAObjects/IAccessible`, `event_alert`. Followed since A11-891: Foresay runs it when an alert appears ([alerts.md](../dev-loop/a11-891/alerts.md)). No scored unit holds what is spoken when a page changes | #14990 |

## Changed, but not reached by what Foresay models or scores today

| # | What changed | Why it is not reached |
|---|---|---|
| 11 | Words are cut by ICU where Windows has it (#20343, #20494), so a full stop is no longer part of the word before it | The sweeps and the Tab stops speak no word moves. Foresay reports ICU as missing, and NVDA uses Uniscribe as before |
| 12 | Say all reads by sentence by default (#13420) | The fleet has say all at page load off |
| 13 | `alt+up` and `alt+down` also move by sentence (#20751, #20810) | Foresay speaks no sentence moves |
| 14 | Quick navigation to sliders and to clickable elements (#17005, #20628) | No key is assigned |
| 15 | Native selection mode (#20665) | Off by default |
| 16 | UI Automation: large changes | Chrome and Edge pages are read through IAccessible2 here |
| 17 | A progress bar's percentage has a plural form | English is the same in both |
| 18 | Expanding a caret at the very end of a text to a word gives nothing | `textInfos/offsets.py`, `expand`: only word moves |
| 19 | NVDA keeps what it last said, for a command that repeats it (#19173) | The command is not pressed |
| 20 | The settings schema goes from 22 to 25 | The three upgrade steps touch braille and the magnifier only |
| 3 | The three built-in rules that break words up (`fooBar`, `HTTPServer`, `Win32`) match positions and not characters (#20433) | **The output is the same**: both versions' rules were run over all 137,256 strings of one to six of `a B é 1 space _ ²`, and none differed. NVDA changed them for speed |
| 7 | Maths: a `<math>` element's MathML is read from its `math` attribute first (#20049) | Reached since A11-1169: Foresay gives NVDA Chromium's `math` attribute (`emu/standin.py` `ia2_attrs`), and NVDA's own code takes the MathML from it (`middleware/docs/rules.md` `math`) |

No label of a role or a state changed (`controlTypes/`), and neither did the English character descriptions.
