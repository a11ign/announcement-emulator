---
"@a11ign/foresay": patch
---

The sweep of a page that is a modal dialog alone now lists the dialog. A consent notice that is open before the page's first read leaves no tree with the page in it (Chromium leaves everything outside an open modal dialog out of its accessibility tree), and the fleet's NVDA reads only the dialog: its browse-mode buffer is the dialog's own, rooted at it. The runtime rooted the sweep's buffer at the document, where a dialog is an embedded application with no children, so its sweep listed nothing though its census counted the notice's heading and links (ryanair.com on macOS: 0 items in 5 of 5 runs).

- A sweep of a tree that is a modal dialog alone is made from the dialog, so its headings, links, form fields and the rest are listed. A page with a dialog beside other content is swept from the document as before.
- A `load` sweep of such a page is no longer reported as a failure (`nearlyEmpty` no longer has `dialogOnly`). Its test's report says `the page was behind a modal dialog from its first read: like NVDA, only the dialog is listed`, and the JSON row keeps `tree.dialogOnly`.
