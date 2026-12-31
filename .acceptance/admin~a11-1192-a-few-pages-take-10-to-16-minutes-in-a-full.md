A tree's conversion works out what every node asks of the elements above it once an element (`page_dom.py`: whether no scroll moves it, what hides it), and asks no node for `contenteditable` on a page that has no such attribute. A large page is read sooner and no word changes.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1192_tree_conversion test_incremental test_axtree
```
