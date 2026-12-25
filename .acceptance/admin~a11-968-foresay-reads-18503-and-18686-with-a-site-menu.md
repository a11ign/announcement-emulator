# A11-968: a load that goes quiet after the test's first key is not swept again

A page's `load` state that ended quiet after the test's first key armed a late sweep, so the next Tab swept the tree before it, with the menu the walk had opened. It no longer does. `restart()` also forgets the old browser's keys.

The block runs every runtime test module in a process of its own, as CI's `runtime-nvda` job does. It needs NVDA's source and uses the bundle of the agents host; without it the tests that need NVDA fail or skip. The replay and the readings are in [closing.md](../middleware/results/dev-loop/a11-968/closing.md).

Acceptance:
```bash
cd middleware/runtime
python3 -B -m unittest -v test_a11_968_quiet_after_a_key
export EMU_DOWNLOADS="$HOME/.local/share/a11ign/dev-loop-owner-1222/cache/160.0.8195.19/0.0.0-linux-x64"
printf '%s\n' test_*.py | xargs -P 4 -n 1 python3 -B -m unittest
```
