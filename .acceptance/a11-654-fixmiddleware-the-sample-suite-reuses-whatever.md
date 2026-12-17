# A11-654: the sample suite serves its pages on a port of its own and never takes over a server that is already listening

`middleware/sample-suite/base.config.ts` takes `SAMPLE_SUITE_PORT`, or asks the system for a free loopback port and writes it to the environment (workers inherit it). The `webServer` runs on that port with `reuseExistingServer: false`, so a run cannot use another checkout's server, and runs side by side no longer collide. `contexts.spec.ts` takes Playwright's `baseURL` fixture instead of naming 4173.

Acceptance:
```bash
set -eu
W="$(mktemp -d)"; D="$(mktemp -d)"; DECOY=""
trap 'kill "${DECOY:-}" 2>/dev/null || true; rm -rf "${W:?}" "${D:?}"' EXIT
for n in a b; do mkdir "$W/$n"; cp -R middleware/sample-suite/. "$W/$n/"; (cd "$W/$n" && npm install --silent --no-audit --no-fund); done
echo DECOY > "$D/index.html"
python3 -m http.server 4173 --bind 127.0.0.1 --directory "$D" >/dev/null 2>&1 & DECOY=$!
sleep 1
# a decoy on 4173 is not used: its pages are this checkout's
(cd "$W/a" && npx playwright test -c playwright.plain.config.ts --project=fixtures --project=contexts --reporter=line)
# a pinned busy port fails loudly
if (cd "$W/a" && SAMPLE_SUITE_PORT=4173 npx playwright test -c playwright.plain.config.ts --project=fixtures --reporter=line) >"$W/pinned.log" 2>&1; then echo "pinned busy port passed"; exit 1; fi
grep -q 'already used' "$W/pinned.log"
# two runs side by side
(cd "$W/a" && npx playwright test -c playwright.plain.config.ts --project=fixtures --reporter=line) & P1=$!
(cd "$W/b" && npx playwright test -c playwright.plain.config.ts --project=fixtures --reporter=line) & P2=$!
wait "$P1"; wait "$P2"
(cd middleware && npm test && npm run typecheck && npm run lint)
```
