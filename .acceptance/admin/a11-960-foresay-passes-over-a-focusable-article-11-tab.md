In a run that measures agreement, the Tab stop of a focusable article is told, with no utterance and NVDA+Tab's words (A11-960).

The replay tests need the emulator's virtualenv and NVDA's source in `$EMU_DOWNLOADS`; without them they are skipped.

Acceptance:
```bash
cd middleware/runtime && python3 -B -m unittest test_a11_960_focusable_article test_frame_document_focus
```
