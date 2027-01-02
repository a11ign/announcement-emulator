# A session can be recorded and replayed (A11-1210, step 2 of 3)

`foresay record` writes a recording with typed text masked, and `foresay replay` prints its predictions, or new ones with `--recompute`. The browser test records secrets typed into a page it makes and searches the unpacked file and what is printed for them. It needs a Chromium and NVDA's source in a bundle's full layout, and skips without them; the tests under `src/recording/` need neither.

Acceptance:

```bash
pnpm --dir middleware install --frozen-lockfile
pnpm --dir middleware exec rstest run src/recording src/public-surface.test.ts src/user-docs.test.ts
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1210_record.py'
```
