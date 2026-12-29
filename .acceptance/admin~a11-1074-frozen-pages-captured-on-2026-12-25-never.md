# A11-1074: why the pages of 2026-12-25 did not load, and why 18657 showed 7 headings

The answers are in `middleware/results/dev-loop/a11-1074/closing.md`. The block serves the saved page of 18657 on loopback, runs `draw_probe.mjs` against it and stops the server.
It **needs the agents host**, which holds the saved page (`~/.local/share/a11ign/production-exam-5`, read only here) and the headless shell of Playwright's build 1259. It takes under two minutes.

Acceptance:

```bash
set -eu
work=$(mktemp -d)
mkdir "$work/snapshots"
ln -s "$HOME/.local/share/a11ign/production-exam-5/snapshots/page-057" "$work/snapshots/page-000"
port=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
python3 middleware/agreement/frozen_pages.py serve "$work/snapshots" --bind 127.0.0.1 --base-port "$port" --out "$work/serve.json" > "$work/server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true; rm -rf "${work:?}"' EXIT
for i in $(seq 1 100); do [ -s "$work/serve.json" ] && break; sleep 0.1; done
[ -s "$work/serve.json" ] || { cat "$work/server.log" >&2; exit 1; }
middleware/agreement/copy_limit.sh 1 node middleware/results/dev-loop/a11-1074/draw_probe.mjs "http://127.0.0.1:$port/" "$HOME/.cache/ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell"
```
