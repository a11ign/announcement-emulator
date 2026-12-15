---
"@a11ign/foresay": patch
---

A page that draws something more than 1.5 s after it last changed is swept again, once, and says so. Before, its `load` was swept when it went quiet and never looked at again, so a feedback form or a consent panel that arrived after that was in no list, though the fleet's NVDA, which reads the page some time after it loads, has it. The report's sweep row and text carry `late`. The first sweep's record stays as it was told.
