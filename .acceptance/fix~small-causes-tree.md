# Unnamed images in links, a lone summary's number, and a focusable paragraph's name

Read on 2026-12-24 in both Chromium builds, before (pass owner-4) and after: 18540 gains 6 units, 18160 gains 2 and 18142 gains 1 in each build, and 18663's Tab stop is told right. 18536 and 18708, which hold the numbering these changes could have broken, are as they were, and no guard page gained a miss.

The tests that need NVDA's source are run by the `runtime-nvda` job; without it they skip.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_797_tab_from_the_caret test_a11_909_pictures test_axtree test_image_prompt
```
