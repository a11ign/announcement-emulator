Step 2 of 4 of A11-1298: the fleet's NVDA and Foresay read the geometry set, the two are compared case by case, and the cases that agree are a fixed test.

Acceptance:

```bash
cd middleware/agreement && python3 -m unittest -v rule_pages.test_rule_pages test_a11_1298_rule_pages_agreed
```
