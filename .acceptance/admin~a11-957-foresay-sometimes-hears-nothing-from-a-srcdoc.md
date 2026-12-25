# A count of the frames a walk Tabbed into and did not hear, and the renewal shown to restore the real loss

`agreement/frame_silence.py` finds, in recorded passes, a page reading that is heard but for one frame. `results/dev-loop/a11-957/closing.md` has the count for 18116 and what the probe found: the lost listeners are registered and not called, and the renewal of A11-902 restores them. `runtime/cdp.py` is not changed.

The command needs Python only. It proves the count's rules on small recorded passes; the figures in `closing.md` come from this host's recordings and saved page, which are never committed (ADR 0047).

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frame_silence.py' -v
```
