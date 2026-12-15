# A11-607: a kind and a cause for every Tab-stop miss of round two, and three speech rules

`middleware/results/tab-stop-causes/README.md` holds the causes, the counts and the follow-ups. The runtime changes are in `emu/`: only the buffer of the page being read is in NVDA's table (`same page`), a collapsed combo box has no position, and a field named by its placeholder says it once. `middleware/runtime/test_tab_stop_words.py` holds NVDA's strings for each.

The block needs NVDA's source and the emulator's Python in `$EMU_DOWNLOADS` (`setup.sh`'s directory or an unpacked bundle). The replay tests skip themselves without them, so the block **fails on any skip**. It needs no fleet and no browser.

Acceptance:
```bash
set -eu
: "${EMU_DOWNLOADS:?set it to the directory that holds NVDA source and the emulator Python}"
log="$(mktemp)"
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p test_tab_stop_words.py -v >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
if grep -q skipped "$log"; then echo "test_tab_stop_words was skipped" >&2; exit 1; fi
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -m unittest discover -s emu/gatefixes -t emu/gatefixes -p 'test_*.py'
python3 middleware/agreement/tab_stop_causes.py middleware/results/agreement-round-2
```
