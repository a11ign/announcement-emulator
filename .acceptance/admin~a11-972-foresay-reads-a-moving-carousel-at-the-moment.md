# A11-972: a strip is moved only on a page that turns

On 18685 the corpus walk's own read-through moved a video strip that the fleet's box had not moved. The walk now moves a strip only on a page with a live repeating timer. Readings and causes are in
`middleware/results/dev-loop/a11-972/closing.md`.

The block needs a Chromium for the sample suite (CI's `sample-suite` job runs the same spec).

Acceptance:
```bash
pnpm --dir middleware exec playwright test --config sample-suite/playwright.plain.config.ts --project=fixtures a11-935-read-through
```
