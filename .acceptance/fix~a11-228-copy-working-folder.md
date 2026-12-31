A container of `copy_pod.py` starts in the home and goes to the caller's folder itself. Where that folder is gone by the time the container starts, the copy ends with status 1 and the folder is not made anew. The test's stand-in for the cluster makes a missing working folder, as a real cluster does; that a real one makes it as root was seen on the compute server on 31 December and has no test.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_copy_pod
```
