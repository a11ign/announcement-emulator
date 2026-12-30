# The agreement measure's tests run side by side

The `python` job ran them in one process, for 14 of its 15 minutes. `side_by_side.py` runs them in groups, as many at once as there are cores, and fails when a group fails or a test it found did not run.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_side_by_side
```

Mutation: return 0 from `main` when `ran` differs from the number of tests found, and `test_a_group_that_ends_early_with_success_fails_it` fails.
