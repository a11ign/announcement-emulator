# The Playwright files are an add-on of Foresay, which asks for no Playwright

`@a11ign/foresay-playwright` holds the config, the reporter, the lists read as NVDA scrolls them and the commands that need Playwright. It uses `@a11ign/foresay` by its root and `./integration` alone.

Acceptance:

```bash
cd middleware && pnpm run build && pnpm exec rstest run src/session src/public-surface.test.ts src/package-files.test.ts src/cli.test.ts src/core-package.test.ts src/integration.test.ts && cd ../foresay-playwright && pnpm run build && pnpm exec rstest run
```
