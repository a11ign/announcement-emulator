---
"@a11ign/foresay": patch
---

A test that moves the page's clock (`page.clock`) now gets its lost events, and its speech, in its own report. The listener tells each event with the page's own `Date.now`, and every tree, page fact and test window is on the runtime's clock, so a `lost` record of such a page matched no test: its report had no loss line and `lostEvents: []`, and a clock set into the past could pull the page's speech out of the test too.

- An event whose time is more than a second (`PAGE_CLOCK_TOLERANCE_MS`) from when the runtime received it, in either direction, is dated by the receipt and carries `clock: 'runtime'`. Within a second the page's own time is kept as before.
