# The agreement measure refuses or names what it did not measure, step 1 of 2

Parts 2 to 10 of A11-1236. Each mended part has a test that fails without it: served identity, idle workers, the census of form fields and lists, the sweep's order, the spread over shared pages, and (in the files they were already tested in) the text-field roles, the reload marks and the state words of a control.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_a11_1236_served_identity test_a11_1236_idle_workers test_a11_1236_form_fields_and_lists test_a11_1236_sweep_order test_a11_1236_same_pages test_load_state test_measure test_fleet_share units.test_build_units
```

Mutation: take `keyboardReturn` out of `RELOADS` in `load_state.py`, and `test_load_state` fails.
