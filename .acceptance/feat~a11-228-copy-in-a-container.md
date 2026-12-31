With `FORESAY_COPY_IN=pod`, `copy_limit.py` runs the corpus in one container of a cluster, under the same memory limit, and the caller has its output and its status. Without it nothing changes. The tests use a stand-in for `kubectl`; what only a cluster shows (the limit itself, that everything left ends with the container) is measured in `middleware/results/dev-loop/copy-in-a-container.md` and has no test.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_copy_pod
```
