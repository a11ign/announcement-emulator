# Foresay observes a browser somebody else launches, and a consumer has no Playwright (A11-1206, step 4 of 4)

`foresay.expectBrowser()` gives a session with `launchArgs` for a browser the caller launches; the session owns neither it nor its profile. The packed `@a11ign/foresay/core` is type-checked and run in a folder outside the workspace with no Playwright.

The first command uses a stand-in engine. The second packs, installs and type-checks. The third runs real browsers with NVDA and skips where the pinned NVDA's source is not in `EMU_DOWNLOADS`; the `runtime-browser` job of CI runs it.

Acceptance:

```bash
node --test middleware/src/session/expect/expect.test.ts middleware/src/session/session.test.ts middleware/src/session/core.test.ts middleware/src/public-surface.test.ts middleware/src/user-docs.test.ts
node --test middleware/src/core-package.test.ts
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1206_*.py'
```
