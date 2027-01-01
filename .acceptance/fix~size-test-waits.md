# The test of a page's size waits until the browser has the size

Foresay sends the size and goes on, as the browser takes commands in order. The test read what the browser had been asked with nothing to wait for. It now navigates first, which the browser answers only after it has taken the size.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/session/session.test.ts
```
