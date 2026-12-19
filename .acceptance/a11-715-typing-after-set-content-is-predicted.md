# A11-715: typing and focus moves after `page.setContent` are predicted

The page listener detects that `document.open` erased its window listeners, arms them again (once each) and gives the rewritten document a new `doc`.

Acceptance:
```bash
pnpm --dir middleware install --frozen-lockfile
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_set_content.py'
```
