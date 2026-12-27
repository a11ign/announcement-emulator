# A11-1024 step 1: each page has its own speech state

One NVDA reads every page of a worker. The language, list level and table cell it last said are now held for each page, and a document rebuilt with its focus on the document is rebuilt as a loaded page, unheard. A page's lines no longer depend on the page read before it.

The block runs the new tests and those whose stand-ins the change touches; the ones that boot NVDA run where the NVDA 2026.3.2 downloads are, and are skipped elsewhere.

Acceptance:

```bash
cd middleware/runtime && EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest test_a11_1024_page_speech_state test_a11_934_words test_sweeper test_replay_clock
```
