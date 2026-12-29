# A11-1129: three rules of `off screen`: an empty box with a pseudo-element, the element NVDA goes on to, and when the walk calms a page

The rules are asked of Chromium itself on small generated pages. The readings of the saved pages are in `middleware/results/dev-loop/a11-1129/closing.md` and stay on the agents host (ADR 0047).

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1129_off_screen test_a11_1129_next_element test_a11_1129_fixed_box test_a11_1030_off_screen
cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts --project=fixtures as-captured settle
```
