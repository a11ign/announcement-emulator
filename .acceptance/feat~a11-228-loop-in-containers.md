# The development loop reads with the compute server's containers

With `FORESAY_COPY_IN=pod` a reading takes 24 copies, the count that was measured, and never more. Each copy books 1.25 processors and 1 GiB, or its whole limit where that is less, and keeps the memory limit it had. Its scratch folder is under the home, which is all of the disk a container sees. Without the setting nothing changes.

A computer with no NVDA source of its own is scored by the pinned source in the bundle its copies read with. One that has its own uses that.

That a real cluster runs 24 copies side by side is measured (`middleware/results/dev-loop/copy-in-a-container.md`) and not tested here.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_copy_pod test_copy_limit test_reading_turn test_dev_loop
```
