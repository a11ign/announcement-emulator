# A11-897: the scroll probe waits until the removed node has left the tree

`probe_live.py scroll` removed the page's footer and read the tree once. Chrome can update its accessibility tree after that read, so the node was still there and the request was reported delivered. The probe now reads until the node is gone, and fails with a message after 10 s. Emulator spike and test code only.

The same test run could also stop with `no web area for about:blank`: `session.mjs` took the blank first document of a tab for the loaded page when the server answered late. It now waits for the page. `SessionStart` checks that with a server that answers after 6 s, and needs the emulator.

The block below checks the probe's wait over scripted reads and needs no emulator. `EMU_DOWNLOADS=/nonexistent` keeps the module from running the Chrome sweeps on a host that has downloads.

Acceptance:

```bash
EMU_DOWNLOADS=/nonexistent python3 -m unittest discover -s emu/gatefixes -t emu/gatefixes -p 'test_gatefixes.py' -k Removal -v
```
