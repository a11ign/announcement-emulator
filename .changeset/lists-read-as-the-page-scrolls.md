---
"@a11ign/foresay": patch
---

A new option, `scrollAsNvda` (off by default), and a call for it, `readListsAsNvda(page)`: Foresay reads the lists of headings, landmarks, links, form fields and the rest from your page scrolled as NVDA's quick-navigation keys scroll it, so what the page adds, disables or removes on scroll is listed as NVDA would hear it. The page is scrolled while the call is awaited and is put back where it stood. The lists are added to the report under the trigger `asked`.
