The test of a tab ended by the kernel starts a copy again where the kernel ended the whole copy (status 137 and no report), at most three times in all, as it already does where the runner or a worker went with the tab. A copy that ended with any other status and no report fails at once.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_a11_1181_tab_ended.ReadOnceMore
```
