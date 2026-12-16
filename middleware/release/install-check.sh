#!/bin/sh
# The package of a dry-run release installs its bundle, through the mirror variable (A11-232), and the sample suite passes with it (A11-628): the packed package is installed beside @playwright/test into a
# copy of middleware/sample-suite, the Release's assets are laid out as a mirror (<host>/v<version>/<file>) on a static server on this machine, and `npx foresay install`, `doctor`, the suite's `fixtures`
# project and its check-report.mjs run. That is the real http download, the sum check against the packed pins.json, the unpack of the real bundle and speech predicted by the installed package. Used by
# release-dry-run.yml on each platform, and by anyone before a merge.
#
#     middleware/release/install-check.sh <dry-run output directory> <release-files directory> <log file>
#
# <dry-run output> is what dry-run.sh wrote (the packed package and its version). The suite serves its pages on port 4173 (sample-suite/base.config.ts). PLAYWRIGHT_DEPS ("--with-deps" on Ubuntu) is passed to `npx playwright install`. Needs: node, npm, python3, curl.
set -eu
DRY="$(cd "${1:?the dry-run output directory}" && pwd)"
FILES="$(cd "${2:?the release-files directory}" && pwd)"
LOG="${3:?a log file}"; : > "$LOG"; LOG="$(cd "$(dirname "$LOG")" && pwd)/$(basename "$LOG")"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
VERSION="$(cat "$DRY/version")"
W="$(mktemp -d)"; trap 'kill "${SERVER:-}" 2>/dev/null || true; rm -rf "${W:?}"' EXIT

mkdir -p "$W/mirror" && cp -R "$FILES/assets" "$W/mirror/v$VERSION"
SERVE_PORT="${MIRROR_PORT:-$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')}"      # a free port: another job on the machine may hold 8099
unset PORT      # the sample suite's server listens on $PORT where it is set, and Playwright waits for it on 4173
python3 -m http.server "$SERVE_PORT" --bind 127.0.0.1 --directory "$W/mirror" >/dev/null 2>&1 & SERVER=$!
for _ in $(seq 1 50); do curl -sf -o /dev/null "http://127.0.0.1:$SERVE_PORT/v$VERSION/SHA256SUMS" && break; sleep 0.2; done
curl -sf -o /dev/null "http://127.0.0.1:$SERVE_PORT/v$VERSION/SHA256SUMS" || { echo "the mirror did not start" >&2; exit 1; }

# the Playwright the package supports first, so that doctor finds its Chromium on the list
BUILD="require('$REPO/middleware/supported-versions.json').builds[0]"
PLAYWRIGHT="$(node -p "$BUILD.playwright.at(-1)")"
CHROMIUM="$(node -p "$BUILD.chromium")"
# what each report must say of that build's agreement here: the Linux figures are x64 readings, so a report on Linux arm64 says "not measured" (src/supported.ts `sourceKey`)
case "$(uname -s)-$(uname -m)" in
  Linux-aarch64) EXPECT=--expect-unmeasured ;;
  *) EXPECT=--expect-measured ;;
esac
# a user's project: the sample suite as it is, with the packed package and that Playwright installed into it
cp -R "$REPO/middleware/sample-suite" "$W/project"      # a line of its own: `set -e` does not stop at a failure before `&&`
cd "$W/project"
npm i -D "$DRY"/*-"$VERSION".tgz "@playwright/test@$PLAYWRIGHT" >/dev/null
npx playwright install ${PLAYWRIGHT_DEPS:-} chromium >/dev/null
export ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST="http://127.0.0.1:$SERVE_PORT" ANNOUNCEMENT_EMULATOR_PATH="$W/cache"
# not a pipe to tee: the shell has no pipefail, and a failed step must fail the check. `&&`, because `set -e` is off inside a command that `||` follows
{
  echo "mirror: $ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST/v$VERSION/ (Playwright $PLAYWRIGHT)" &&
  npx foresay install &&
  npx foresay doctor &&
  npx playwright test --project=fixtures &&
  node check-report.mjs "$EXPECT" "$CHROMIUM"
} > "$LOG" 2>&1 || { cat "$LOG"; echo "install, doctor or the sample suite failed" >&2; exit 1; }
cat "$LOG"
grep -q 'sha256 [0-9a-f]\{64\} matches the pin' "$LOG" || { echo "install did not check the pin" >&2; exit 1; }
