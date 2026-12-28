# A11-1084, first pull request of step 3

The report says, at the key, where NVDA's Tab lands on another element than the browser's own Tab did, and names both. The test's focus is not moved.

The second command boots the pinned NVDA where a machine has it (`EMU_DOWNLOADS`), and skips its tests where none is there.

Acceptance:

```bash
node --test middleware/src/format.test.ts
python3 middleware/runtime/test_a11_1084_tab_differs.py
```
