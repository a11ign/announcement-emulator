# `foresay attach` watches one page of a browser that is open already (A11-1209, step 3 of 3)

The command asks a loopback endpoint for one page, prints what is predicted for it as `foresay open` does, and detaches at Ctrl+C. The browser, its profile and its tabs stay.

The cases with a real browser (`runtime/test_a11_1209_attach.py`) need a bundle's full layout in `EMU_DOWNLOADS` and a Chromium, and skip without them: CI's runtime-browser job runs them, where a skip fails. The block below needs neither.

Acceptance:

```bash
cd middleware && npx rstest run src/attach src/open src/public-surface.test.ts src/user-docs.test.ts
```
