# A page that cancels Tab is told as NVDA meets it (A11-942, step 1 of 2)

With the focus on the document NVDA does not send Tab to the page: it focuses the next control after its caret itself. Where the page cancels the test's own Tab, Foresay now says that control at each cancelled Tab, instead of the document.

The command builds NVDA's source and the bundle's Python (as CI's `runtime-nvda` job does) and runs the new cases; a skip fails it. The before and after counts and the four causes are in `middleware/results/dev-loop/a11-942/closing.md`; the counts need the saved pages on the agents host, so they are not run here.

Acceptance:

```bash
d="$(mktemp -d)" && middleware/bundle/build.sh linux-x64 "$d/bundle" --full-dir "$d/full" --layout-only && cd middleware/runtime && out="$(EMU_DOWNLOADS="$d/full" python3 -B -m unittest -v test_a11_942_boxes_state 2>&1)" && echo "$out" && ! echo "$out" | grep -q skipped
```
