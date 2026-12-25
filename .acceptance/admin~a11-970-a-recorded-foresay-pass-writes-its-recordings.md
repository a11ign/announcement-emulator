# A11-970: a recorded Foresay pass writes its recordings compressed

With `--record`, each runtime packs its recording as it writes it, and a recording of a killed runtime replays up to its last whole page. The readings on the agents host are in [closing.md](../middleware/results/dev-loop/a11-970/closing.md); the block does not read pages again.

The block runs the new and changed tests with no NVDA's source (`EMU_DOWNLOADS` points nowhere), and checks the figures of closing.md against the ticket's lines: bytes at most a fifth, equal units, time per page within 5%.

Acceptance:
```bash
env EMU_DOWNLOADS=/nonexistent python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_packed_file.py'
env EMU_DOWNLOADS=/nonexistent python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_970_cut_recording.py'
env EMU_DOWNLOADS=/nonexistent python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_replay_clock.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -I middleware/results/dev-loop/a11-970/check_closing.py
```
