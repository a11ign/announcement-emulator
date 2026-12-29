# A11-1099: a recording belongs to one runtime

The reporter starts a runtime for each of Playwright's configured workers, and all were given the same `AE_RECORD`: they appended to one file and mixed their pieces. A runtime now makes the file it records in, and takes a numbered name where that one is taken.

The last test of `test_a11_1099_one_recording.py` starts two real runtimes and replays both files; it needs NVDA 2026.3.2 and its Python (`EMU_DOWNLOADS`), and is skipped without them.

Acceptance:
```bash
EMU_DOWNLOADS=$HOME/spikes/announcement-emulator-a11-832 python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1099_one_recording.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_packed_file.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_replay_clock.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_copy_limit.py'
```
