---
"@a11ign/foresay": patch
---

The report now says where NVDA's Tab would land on another element than your browser's own Tab did (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2): a `note` line at that key names both elements, and the JSON report lists them in `tabDifferences`. It is not a flag, fails nothing, and your test's focus is not moved.
