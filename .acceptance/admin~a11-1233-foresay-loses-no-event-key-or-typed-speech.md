# Typed speech is told, or its loss is (A11-1233, step 2 of 4)

A key typed into a field with no echo is a `lost` record, `not-echoed`, with its own sentence in the report. A tree that arrives ahead of the key it shows no longer puts the typed letters into a field's announcement.

The runtime test needs NVDA's source (the `runtime-nvda` CI job runs it); without it the words' tests skip.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1233_typed.py'
pnpm --dir middleware exec rstest run src/format.test.ts
```
