# `foresay.connect` watches one page of a browser that is open already (A11-1209, step 2 of 3)

`connect` asks a loopback endpoint two questions, chooses one page, and gives a session over the engine's attach of step 1. It owns nothing, reads no other page, and leaves the page as it was.

The cases with a real browser (`runtime/test_a11_1209_connect.py`) need a bundle's full layout in `EMU_DOWNLOADS` and a Chromium, and skip without them: CI's runtime-browser job runs them, where a skip fails. The block below needs neither.

Acceptance:

```bash
cd middleware && npx rstest run src/attach src/session src/public-surface.test.ts src/user-docs.test.ts && cd runtime && python3 -B -m unittest test_a11_1209_scoped test_wsclient
```
