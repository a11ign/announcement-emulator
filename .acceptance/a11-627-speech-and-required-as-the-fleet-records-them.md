# A11-627: speech and required fields as the fleet records them

The fleet's log trims NVDA's strings with JavaScript's idea of white space, which takes U+FEFF, and NVDA there says `required` of a searchbox, a select and a radio button that have the attribute, where the DevTools tree has no such property.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_pure test_axtree
```
