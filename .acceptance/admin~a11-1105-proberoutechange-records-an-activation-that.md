# A11-1105 step 4: a link press that was not measured gives the comparison no unit

One capture of a page records a timed-out link press (`announced: null`, `failed` set). `two_readers` makes no `routeChange` unit from the page, keeps the other channels and names the probe. A silent press (`announced: ""`) in every capture still gives its units. No code changes: A11-1122 already drops a failed probe's channel.

Acceptance:

```bash
cd middleware/agreement && python3 -m unittest two_readers.test_two_readers
```
