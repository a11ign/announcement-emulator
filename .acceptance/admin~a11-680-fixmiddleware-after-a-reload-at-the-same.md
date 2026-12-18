# A11-680: a focus move of a document that a reload replaced is not predicted on the new document

The listener sends `doc` on top-window events, the reader puts the probe's `doc` on the tree, and the predictor tells a move of a replaced document from its own trees or loses it as `replaced` (reported by `format.ts`).

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_replaced_document_focus.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware && pnpm test
```
