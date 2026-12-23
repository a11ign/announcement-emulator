# A11-902, step 3 of 4: the scroll pass leaves the page as it found it

The walk's scroll pass goes back to the top in the same steps it went down with, and stops halfway up what is left before 0, so a header that hides on a scroll down and shows on a scroll up is there when the walk starts. The pages' counts before and after are in `middleware/results/dev-loop/a11-902/step-3.md`.

The command needs Playwright's Chromium; it needs no NVDA source and no fleet. It runs the two new tests, which fail on the base, and the four tests of the scroll pass that were there.

Acceptance:

```bash
pnpm -C middleware exec playwright test -c sample-suite/playwright.plain.config.ts --project=fixtures a11-902-scroll-back settle
```
