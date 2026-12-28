# A11-1084, first pull request of step 3

The report says, at the key, where NVDA's Tab lands on another element than the browser's own Tab did, and names both. The test's focus is not moved.

The second command boots the pinned NVDA from the agents host's copy.

Acceptance:

```bash
(cd middleware && node --test src/format.test.ts)
(cd middleware/runtime && EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 test_a11_1084_tab_differs.py 2>&1 | grep -x OK)
```
