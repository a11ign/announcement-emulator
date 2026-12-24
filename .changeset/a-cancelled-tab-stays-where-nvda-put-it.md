---
"@a11ign/foresay": patch
---

A page that cancels Tab is told as NVDA meets it. With the focus on the document NVDA does not send Tab to the page: it focuses the next control after its caret itself (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2). Where the page cancels the test's own Tab (a dialog's overlay that cancels every key behind it), the report now says that control, and says it again for each later Tab, instead of the document.
