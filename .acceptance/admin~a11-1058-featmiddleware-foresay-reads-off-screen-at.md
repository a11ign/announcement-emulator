# `off screen` is read at NVDA's moment and answered by Chromium's walk (A11-1058)

The page reads the boxes and scroll offsets once the focused element has been still for 100 ms, or as the test presses its next key, and `middleware/runtime/predictor/off_screen.py` runs Chromium's walk over that reading. The commands fail where a generated page differs from what Chromium's own tree says (they need Playwright's Chromium), where a wait for the reading changes, on a port of a saved page in the module's code, or on a row of the table of rules without a source location.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1030_off_screen.py' \
  && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_resolution_wait.py' \
  && python3 -B -c "
import ast, re
tree = ast.parse(open('middleware/runtime/predictor/off_screen.py').read())
for node in ast.walk(tree):
    if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(node) is not None: node.body = node.body[1:] or [ast.Pass()]
assert not re.search(r'\b1[89]\d{3}\b', ast.unparse(tree)), 'a port of a saved page in the code'
" \
  && python3 -B middleware/results/dev-loop/a11-1048/check_rules.py
```
