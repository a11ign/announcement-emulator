# The walk starts with a page's strips where NVDA left them

NVDA scrolls a target into view and scrolls nothing back (`browseMode.py:1973`). `readListsAsNvda(page, { leaveScrolled: true })` leaves the page's boxes and frames where the reading scrolled them and puts only the window back. Without the option everything is put back, as before. The measure asks for it on the pages whose boxes walked the load they had swept. A page that any kept pass loaded again before its walk has its strips put back (`reloaded` in `walkStart`).

Read on 2026-12-30 in both Chromium builds: 18679 goes from 359 to 360 of 360 units, in two readings. The six guard pages gained no miss.

Not part of this: 18685's stops 74, 75 and 88, which differ from load to load with the page's own video players (the ticket's Decision of 2026-12-30).

The tests in Chromium need the pinned NVDA's source and Playwright, and skip without them.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_capture_viewport && cd ../runtime && python3 -B -m unittest test_a11_1127_lists_as_scrolled && cd .. && pnpm exec rstest run src/lists-as-nvda.test.ts
```
