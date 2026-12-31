# The development loop reads a page again when the browser itself crashed

A page whose browser crashed is read again, alone, at most twice more. One that crashes in every reading fails the pass, by name. A failure that is not the browser's crash is not read again for this reason.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1191_browser_crash.py' -v
```

The browser's own signals are held by `middleware/sample-suite/tests/fixtures/a11-1191-browser-end.spec.ts`, which needs a browser and runs with the sample suite's fixtures in CI.
