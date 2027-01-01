# A tree read while the page loads is not the loaded page (A11-1190)

A whole read of a page asks `document.readyState` ahead of its trees, so a `load` that ends between the trees and the page's state no longer marks those trees as loaded, and `clickable` of a listener the load added is said.
The tests make their own pages and need Python alone for the first two; `test_nvda_rules.py` reads the repository's table.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1190_loaded.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1171_click_action.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_nvda_rules.py'
```
