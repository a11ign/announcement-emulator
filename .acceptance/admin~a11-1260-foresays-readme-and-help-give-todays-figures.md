# A11-1260: Foresay's README, usage guide and help use a reader's words, and the README gives exam 7

The README gives exam 7's figures. "Fleet" is gone from the README, the usage guide and both `--viewport` help texts.

Acceptance:

```bash
env -C middleware pnpm exec rstest run readme-held-out user-docs src/cli.test release-notes
env -C foresay-playwright pnpm exec rstest run src/cli.test
env -C middleware pnpm run typecheck
env -C middleware pnpm run lint
```
