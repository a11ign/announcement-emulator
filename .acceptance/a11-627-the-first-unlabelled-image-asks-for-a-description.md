# A11-627: the first unlabelled image asks for a description

The fleet's Edge names the first `<img>` of a page that has no `alt`, `aria-label` or `title` with "To get missing image descriptions, open the context menu.", role description "Unlabelled graphic", and NVDA says it. The DevTools tree has no such name, so
`axtree.py` gives it to the same image.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_image_prompt test_axtree
```
