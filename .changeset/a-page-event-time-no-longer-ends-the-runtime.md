---
"@a11ign/foresay": patch
---

A page that patches its own clock no longer silences the pages after it, and the runtime no longer exits 1. The listener tells each event's time with the page's own `Date.now` and `JSON.stringify`; a page whose `Date.now` returns a Date (cornell.edu's does) told it as a string, and one such event made every later tree of every page of that Playwright worker fail, ended the runtime with `TypeError`, and lost the sweeps still waiting (no `sweep-skipped` record either).

- An event's time is now a number whatever the page does: a number is kept, a numeric string or an ISO date with its zone is read, and anything else is the time the runtime received it, with `clock: 'runtime'` on the event.
- The predictor refuses an event whose time is not a number (an `error` record of `page-event`), and a failure in an idle moment, a restart or the final drain is a record and no longer ends the runtime. A drain that fails still answers, and tells each state it did not sweep as `sweep-skipped`.
