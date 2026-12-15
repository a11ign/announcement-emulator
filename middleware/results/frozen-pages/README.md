**Every figure here is a DEVELOPMENT figure on SEEN pages (rounds 2, 3 and 4), never the production figure.** A fresh held-out round is the production figure.

# Frozen pages: how much of the miss is the live page changing (A11-630)

## Method

Fixed, with the pages in [`frozen-pages.json`](frozen-pages.json), before the first fleet capture of these pages (the freeze commit is named under "The run").

- **Pages.** Round 4's 28 pages the fleet captured, first (ticket Decisions), then the 57 pages of rounds 2 and 3. Each was saved once as a Playwright HAR (1008 x 729, `load`, then network quiet for at most 30 s, scrolled to the bottom and back, 5 s) with the Chromium of Playwright 1.66.0.
- **Served.** `frozen_pages.py` turns each HAR into a directory of response bodies and serves one page on one port of the agents host's LAN address. The page's own origin is served at the root and another host's files under `/__o/<host>`; redirects are resolved; only `Content-Type` is kept of the origin's headers; every answer is `no-store`; anything not recorded is a 404. The server's own `Content-Security-Policy` stops the page fetching anything outside the snapshot. It does not stop a script sending the window elsewhere; the gate's last rule does.
- **The fidelity gate.** A page is kept when the snapshot's load has the live load's title, and heading and link counts within 20% of it. The dropped pages are listed below.
- **One rule added after the capture**, before any frozen reading or score: a page whose snapshot sends the window to another host is dropped from both sides. One capture of regex101.com landed on the live site: its script redirects when the host name is an IP address. The first gate could not see it, because the live page it reached matches itself. All 65 captured snapshots were then loaded twice with every other host refused; regex101.com alone left, both times, and 64 pages remain.
- **The fleet.** `fleet capture submit --boxes ready --passes 2 --steps 600 --probe typing,dialog`, the rounds' own settings: two captures of each page, on two boxes. Nothing on a box was changed.
- **Foresay.** The corpus project in both Chromium builds (160.0.8195.19 with Playwright 1.66.0, 159.0.8154.6 with 1.65.2), DevTools tree, Linux, one reading each, with one package built from `main`.
- **The live side** is the same pages at their live addresses, read by the same package in the same session, against the records their rounds committed.
- **The measure** is unchanged: `measure_round.sh`, `round.py report`, `round2_records.py bars` and `causes`.
