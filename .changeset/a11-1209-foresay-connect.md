---
'@a11ign/foresay': patch
---

`foresay.connect({ endpoint, page })` watches one page of a browser that is open already, at a debugging endpoint on this machine. It reads no other page, and `close` leaves the browser, its profile and its tabs as they were.
