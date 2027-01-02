# Old imports keep working through the facade, and the release guard holds

The facade, the earlier version line of `@a11ign/foresay`, gives the names, subpaths and commands the package had before the move. The `plan` job releases nothing that would leave it or the add-on behind. Both ways from packed packages is CI's `two-ways` job, which needs a runtime bundle.

Acceptance:

```bash
cd middleware && pnpm run build && pnpm exec rstest run src/release-workflow.test.ts src/ci-shape.test.ts src/user-docs.test.ts src/public-surface.test.ts && cd ../foresay-playwright && pnpm run build && pnpm exec rstest run
```
