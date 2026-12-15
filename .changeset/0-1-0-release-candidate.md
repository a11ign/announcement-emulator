---
"@a11ign/foresay": minor
---

**Foresay 0.1.0, the first preview.** Foresay (`@a11ign/foresay`) predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

It attaches to the Playwright tests you already have. Wrap your config once in `withAnnouncements`, change no test, and each test's report gains the speech predicted while it ran: what is read when a page loads, each focus move, the echo of typing, live-region changes, and lists of the page's headings, links, form fields and more. The tests run in your own Playwright Chromium. **The speech is a prediction. It is advisory and never evidence** of what NVDA says, and it does not replace testing with NVDA.

**Install.** `npm i -D @a11ign/foresay@preview`, then `npx foresay install`, which downloads a pinned, checksummed runtime (a download of about 8 to 10 MB, about 27 to 41 MB unpacked). No Docker, and no browser is bundled. The [README](https://github.com/a11ign/announcement-emulator/blob/main/middleware/README.md) has the whole quick start.

**Placeholder until the final exam round reports:** these are the figures of the latest held-out round (round four, measured 2026-12-15), and they are advisory, never evidence. Each is the share of real NVDA announcements that the prediction matched word for word, on pages Foresay had not been tuned on.

| Playwright | Chromium | Linux (x64) | macOS |
|---|---|---|---|
| 1.66.0 | 160.0.8195.19 | 89.8% of 3468 units on 21 pages | 86.6% of 3415 units on 20 pages |
| 1.65.1, 1.65.2 | 159.0.8154.6 | 89.9% of 3468 units on 21 pages | 88.2% of 3535 units on 21 pages |

The figures leave some things out, chiefly: the words on which two NVDA readings of the same page disagreed with each other (with those counted, they are 82% to 87%); the lists of a page that NVDA was read with while a control was pressed open (with those counted, 84% to 88%); pages, and parts of a page, that the two sides saw in a different state, such as a consent banner open on one side only; and, where a long page ran out of time, everything after the point reached.

**Supported Playwright versions.** Measured with 1.63.0 (Chromium 153.0.8010.12), 1.64.0 and 1.64.1 (Chromium 156.0.8078.4), 1.65.1 and 1.65.2 (Chromium 159.0.8154.6) and 1.66.0 (Chromium 160.0.8195.19). The figures for 1.63 and 1.64 are older (2026-10-25, 4 to 5 pages, an earlier Foresay) and much lower: use a current Playwright. Another version from 1.40 still runs, and its report says `agreement not measured`.

**Platforms.** Linux x64 and macOS on Apple silicon are measured. Linux arm64 has a runtime and no measured agreement. There is no runtime for Windows or for Intel Macs.

**Known limits.**

- Chromium only. Firefox and WebKit projects run as before, with no prediction.
- English only.
- `page.setContent` loses the focus moves and typing that follow it: load the page with `page.goto`.
- A second browser, a browser you connect to remotely, and `test.use` with `launchOptions` are not observed.
- A test is faster than a person, so the words can describe the page a moment later.
- Not every page is read in full, and very large pages can add minutes to a run.
- Count on several extra GB of memory for a suite with many large pages.

The [README's known limits](https://github.com/a11ign/announcement-emulator/blob/main/middleware/README.md#known-limits) say more. The other entries under 0.1.0 record what changed while this preview was built; an agreement figure quoted in one of them is superseded by the figures here and under Measured agreement.
