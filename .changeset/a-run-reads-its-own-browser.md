---
"@a11ign/foresay": patch
---

Two test runs on one machine can no longer be told each other's pages. Each worker's browser now chooses its own DevTools port and is read only once it has shown its run's mark. When Foresay never reaches a worker's browser, its tests say so in their reports, instead of looking like a page with nothing to announce. A `launchPersistentContext` given a profile folder of its own is no longer observed.
