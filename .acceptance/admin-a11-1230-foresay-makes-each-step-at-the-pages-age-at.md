# Foresay's walk, Escape and typing at the box's age of the page (A11-1230, step 1 of 2)

In an agreement run that holds the page's clock, each press of Tab, Escape and the typing waits for the page's age at which the box made it, and the page is loaded again before Escape where the box did. No other run is paced. Results: `middleware/results/dev-loop/a11-1230/step-1.md`.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_step_ages.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capture_viewport.py'
cd middleware/sample-suite && SAMPLE_SUITE_PORT= npx playwright test --config playwright.plain.config.ts tests/fixtures/a11-1230-moments.spec.ts --project=fixtures --no-deps
```

## Step 2: each kind of list at the capture's age

A paced walk begins each kind of list at the box's age of the page, says which began late, and keeps the words it had. Results: `middleware/results/dev-loop/a11-1230/closing.md`.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1230_*.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1230_paced_lists.py'
```
