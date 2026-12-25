In a run that measures agreement, the Tab stop of a focusable article is told, with no utterance and NVDA+Tab's words (A11-960).

The block runs what needs no NVDA source. The replay tests of `test_a11_960_focusable_article.py` need NVDA 2026.3.2's source and the emulator's virtualenv in `$EMU_DOWNLOADS`.

Acceptance:
```bash
cd middleware/runtime && python3 -B -m unittest test_a11_960_focusable_article.ACardTheTreeShowedFirst test_frame_document_focus.AFrameOutsideAgreementMode
```
