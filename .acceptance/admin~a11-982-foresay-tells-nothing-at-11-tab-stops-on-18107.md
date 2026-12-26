# A stop whose focus the page dropped is the document's (A11-982, step 2 of 2)

In agreement mode, where the key after a Tab's `focusin` says the document has the focus, the runtime sends a `focus-left` record and the report puts the document's NVDA+Tab phrase in that stop's `repeatFocus`. What was said and the number of stops do not change.

Recordings replayed are in `middleware/results/dev-loop/a11-982/closing.md`. They need the agents host and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_982_stops.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_silent_tab.py'
cd middleware && npx rstest run src/format.test.ts
```
