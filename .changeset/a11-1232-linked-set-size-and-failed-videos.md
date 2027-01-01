---
"@a11ign/foresay": patch
---

Foresay follows three more rules of NVDA and Chromium:

- An image or a text is said as linked by the nearest link above it, of any of Chromium's five link roles (`link`, `doc-backlink`, `doc-biblioref`, `doc-glossref`, `doc-noteref`): one inside an ARIA link with no address is no longer linked.
- A list or feed that grew after the focus moved into it is read by NVDA+Tab with its new size, where the page had been read as grown by then.
- A video that cannot be played has the fleet browser's `Unable to play media.` also in names and descriptions taken from a label, `aria-labelledby` or `aria-describedby`, and in the name an element is given when it takes the focus.
