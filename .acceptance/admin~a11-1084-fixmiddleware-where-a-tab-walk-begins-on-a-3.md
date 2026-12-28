# A11-1084, step 3: Foresay follows NVDA's focus move at the walk start

NVDA's `Control+Home` is heard, so the next Tab is taken from the top as NVDA takes it. With `followNvdaFocus` (off by default) the test's focus is moved there, each Tab held until it has; with it off the report notes the difference.

The Python commands boot the pinned NVDA where a machine has it (`EMU_DOWNLOADS`) and skip where none is there. The last two also need Playwright and a Chromium, and skip without them.

Acceptance:

```bash
node --test middleware/src/format.test.ts middleware/src/config.test.ts middleware/src/runtime.test.ts
python3 middleware/runtime/test_a11_1084_walk_start.py
python3 middleware/runtime/test_a11_1084_tab_hold.py
python3 middleware/runtime/test_a11_1084_focused_list.py
python3 middleware/runtime/test_a11_1084_tab_differs.py
python3 middleware/runtime/test_a11_1084_follow_live.py
python3 middleware/runtime/test_a11_1084_corpus_start.py
```
