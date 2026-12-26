# A11-1007: an element that arrives with the focus waits for the scroll, and an image map's area takes no focus

A link that appears as it takes the focus, and was not shown then, is told once a tree shows where the browser left it. A Tab to an `<area>` leaves NVDA's focus where it was. The write-up is `middleware/results/dev-loop/a11-1007/closing.md`.

The recordings and the development reading are on the agents host, so they are not part of the block. The block runs the new tests and A11-909's; the two that boot NVDA run where the NVDA 2026.3.2 downloads are, and are skipped elsewhere (the default folder on the agents host holds 2026.1.1, which does not boot).

Acceptance:

```bash
cd middleware/runtime && EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest test_a11_1007_focus test_a11_909_pictures
```
