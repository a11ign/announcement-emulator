---
"@a11ign/foresay": patch
---

After a cut connection to the browser, nothing is sent to the page on a new connection before the page has been looked at on it. Before, a read that was under way could be finished on the new connection, and a reader process could attach to the page unchecked.
