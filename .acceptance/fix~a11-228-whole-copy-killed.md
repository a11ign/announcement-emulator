The two tests in which the kernel ends a process of a copy start that copy again where the kernel ended a second process too, at most three times in all: where the copy ended with status 137 and no report, or where its count of kills is more than the one expected. A copy that ended with any other status and no report fails at once. Whether the kernel ends a second process cannot be chosen by a test, so the tests of this use copies that ended as given.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_a11_1057_two_copies.ReadOnceMore
```
