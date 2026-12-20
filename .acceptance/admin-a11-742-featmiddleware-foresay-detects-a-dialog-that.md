# A11-742, step 1 of 3: Foresay records a dialog that opens mid-walk in the fleet's shape and reports it

A page dialog that opens or closes in the top document while a test runs is recorded as a `dialogs` record whose events are the fleet's `DialogEvent` (A11-743), checked against the published schema; the report prints `dialog opened at step N: <name>`; a native alert/confirm/prompt box and a dialog inside a frame have marks of their own. The probe and its counts are in `results/late-dialog-a11-742/`.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_dialog_events test_late_dialog test_cdp
cd .. && pnpm exec rstest run src/late-dialog.test.ts src/dialog-event-shape.test.ts src/format.test.ts agreement/late_dialog_probe.test.ts src/user-docs.test.ts
pnpm run typecheck && pnpm run lint
```

# A11-742, step 2 of 3: the scorer lines the two sides' dialogs up

`agreement/units/build_units.py` pairs the modal dialogs of a capture's `dialogEvents` with those of Foresay's report `dialogs` (by role and name), gives each fleet Tab stop a `dialog` column (`both`, `fleet only`, `foresay only`), and classes a miss inside a one-sided dialog `page drift: dialog` in `whose`. A capture with no `dialogEvents` list is scored as before. Saved query `dialog-drift`.

Acceptance:
```bash
cd middleware && python3 -m unittest agreement.units.test_build_units
pnpm exec rstest run agreement/units
pnpm run typecheck && pnpm run lint
```
