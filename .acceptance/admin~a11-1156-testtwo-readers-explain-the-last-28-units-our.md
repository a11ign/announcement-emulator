# The last 28 units on which our reader and guidepup differ

`two_readers.pace` takes the units to judge from a file, and gives no answer where a paced capture sent the unit's key late. The table of 72 units then holds one unexplained unit, which names the capture that would settle it.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest two_readers.test_pace && cd ../results/two-readers-same-box-idle && python3 -B check.py
```
