#!/bin/sh
# The packed package on a machine with no Playwright (A11-1207). The package is built and packed with a pin of the given runtime bundle, the bundle is laid out as a mirror of a Release as install-check.sh does,
# and in an empty project with its own HOME, npm cache and temporary folder, and a PATH that holds node, npm and the system's tools only: `npm i` of the tarball, no Playwright in `npm ls --all`,
# `foresay install`, `doctor` and `open --headless --jsonl` on the test site, keys pressed from outside, the speech read, Ctrl+C, and nothing left behind, then `record`, `replay`, `diff` and `report` (core-check.mjs). Nothing is published, and the working
# tree is not written: the package is built in a copy. Run by ci.yml's `runtime-nvda` job, and by anyone before a merge.
#
#     middleware/core-check/core-check.sh <bundle directory> <log file>
#
# <bundle directory> is what `middleware/bundle/build.sh <this platform>` wrote: the archive and its pin-<platform>.json. The browser is the one Foresay finds installed (CORE_CHECK_BROWSER names another, as
# FORESAY_BROWSER does for a user). CORE_CHECK_SANDBOX=off runs it with --no-sandbox, for a host whose browser has no sandbox. Needs: Linux, node 22 or later, npm, pnpm, python3, curl, and the middleware's node_modules.
set -eu
BUNDLE="$(cd "${1:?the bundle directory}" && pwd)"
LOG="${2:?a log file}"; : > "$LOG"; LOG="$(cd "$(dirname "$LOG")" && pwd)/$(basename "$LOG")"
PACKAGE="$(cd "$(dirname "$0")/.." && pwd)"
W="$(mktemp -d)"; trap 'kill "${SERVER:-}" 2>/dev/null || true; rm -rf "${W:?}"' EXIT
mkdir -p "$W/build" "$W/mirror" "$W/bin" "$W/home" "$W/tmp" "$W/project"

# the package as it would be published, with this bundle pinned
for name in package.json rslib.config.ts tsconfig.json tsconfig.build.json src supported-versions.json README.md CHANGELOG.md LICENSE NOTICE; do
  if [ -e "$PACKAGE/$name" ]; then cp -R "$PACKAGE/$name" "$W/build/$name"; fi
done
ln -s "$PACKAGE/node_modules" "$W/build/node_modules"
VERSION="$(node -p "require('$PACKAGE/package.json').version")"
node "$PACKAGE/bundle/write-pins.mjs" "$VERSION" "$BUNDLE"/pin-*.json > "$W/build/pins.json"
(cd "$W/build" && npm pack --pack-destination "$W" > "$W/pack.log" 2>&1) || { cat "$W/pack.log" >&2; exit 1; }

# the Release's assets as a mirror: <host>/v<version>/<file>
ln -s "$BUNDLE" "$W/mirror/v$VERSION"
PORT="$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$W/mirror" >/dev/null 2>&1 & SERVER=$!
for _ in $(seq 1 50); do curl -sf -o /dev/null "http://127.0.0.1:$PORT/v$VERSION/" && break; sleep 0.2; done

# a user's machine: an empty project, and of Node's tools node, npm and npx alone
for tool in node npm npx; do ln -s "$(command -v "$tool")" "$W/bin/$tool"; done
cp "$PACKAGE/core-check/core-check.mjs" "$PACKAGE/core-check/core-check-mcp.mjs" "$W/project/"
cp -R "$PACKAGE/test-site" "$W/project/test-site"
printf '{ "name": "core-check", "private": true, "type": "module" }\n' > "$W/project/package.json"
user() {
  (cd "$W/project" && env -i HOME="$W/home" TMPDIR="$W/tmp" PATH="$W/bin:/usr/bin:/bin" npm_config_cache="$W/npm-cache" \
    ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST="http://127.0.0.1:$PORT" FORESAY_BROWSER="${CORE_CHECK_BROWSER:-}" CORE_CHECK_SANDBOX="${CORE_CHECK_SANDBOX:-on}" "$@")
}
# not a pipe to tee: the shell has no pipefail, and a failed step must fail the check. `&&`, because `set -e` is off inside a command that `||` follows
{
  user npm install --no-audit --no-fund "$W"/*.tgz &&
  user npm ls --all && user npm ls --all --parseable > "$W/installed.txt" &&
  if grep -qi playwright "$W/installed.txt" || [ -n "$(find "$W/project/node_modules" -type d \( -name '@playwright' -o -name 'playwright' -o -name 'playwright-core' \))" ]; then echo "core-check: Playwright was installed"; false; else echo "core-check: no Playwright is installed"; fi &&
  user npx --no-install foresay install &&
  user npx --no-install foresay doctor &&
  user node core-check.mjs
} > "$LOG" 2>&1 || { cat "$LOG"; echo "core-check: failed" >&2; exit 1; }
cat "$LOG"
grep -q 'sha256 [0-9a-f]\{64\} matches the pin' "$LOG" || { echo "core-check: install did not check the pin" >&2; exit 1; }
