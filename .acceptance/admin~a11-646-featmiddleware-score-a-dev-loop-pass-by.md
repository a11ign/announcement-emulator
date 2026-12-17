# A11-646: score a dev-loop pass by replaying recorded sessions

`dev_loop.sh <out> --record` keeps the runtime's inputs of each reading, and `replay_pass.sh` scores a predictor-only pass from them: the recordings are replayed through the current predictor in parallel, the report is rebuilt with the package's own `src/format.ts`, and it is scored by the unchanged agreement tooling. `replay_pass.py equal` shows that a replayed pass has the figure and every unit of the live reading it was recorded with.

Changeset: `.changeset/a-recording-replays-as-the-run-made-it.md` (patch).

Acceptance:
```bash
pnpm -C middleware install --frozen-lockfile
pnpm -C middleware exec rstest run agreement/replay_report.test.ts
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/.local/share/a11ign/dev-loop/cache/160.0.8195.19/0.0.0-linux-x64}" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_replay_clock.py'
# On the agents host only (it holds the recordings): the replay of the recorded pass equals its live reading.
HOME_DIR="${DEV_LOOP_HOME:-$HOME/.local/share/a11ign/dev-loop}"
if [ -f "$HOME_DIR/readings/pass-a646/recordings.json" ] && [ -d "$HOME_DIR/out/a646-live" ]; then
  OUT="$(mktemp -d)"
  middleware/agreement/replay_pass.sh "$OUT/replay" --pass a646 --primary-only
  python3 middleware/agreement/replay_pass.py equal "$HOME_DIR/out/a646-live" "$OUT/replay"
  rm -rf "${OUT:?}"
fi
```
