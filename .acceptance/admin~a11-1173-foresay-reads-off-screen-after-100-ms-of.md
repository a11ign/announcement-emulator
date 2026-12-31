# The walk starts where the box's two Tab probes left the page (A11-1173)

`capture_viewport.py` records the Tabs the boxes' two probes pressed before their walk, `earlier_probes.mjs` presses them on the served page with no Foresay attached, and the walk starts where they leave it. Results: [`middleware/results/dev-loop/a11-1173/closing.md`](../middleware/results/dev-loop/a11-1173/closing.md).

Acceptance:

```bash
cd middleware/agreement && python3 -m unittest test_capture_viewport test_a11_1173_earlier_probes
```

**Not read:** 18627, 18663 and `dev_loop.sh`'s 6 guard pages (18113, 18137, 18179, 18502, 18510, 18609). The plan's line that they lose no unit on a repeated reading is not shown: all 8 of their walk starts move (18627 7879 to 7483 px), so the change can reach them. The ticket allows this: "No reading past 75 minutes: what is still unread then is named in the acceptance text as not read, and the pull request goes up." ([ticket](https://linear.app/a11ign/issue/A11-1173/foresay-reads-off-screen-after-100-ms-of-stillness-nvda-reads-it-while), "Decisions (Owner (Claude, delegated by the chairman), 2026-12-31)"). About 70 reading minutes were used.
