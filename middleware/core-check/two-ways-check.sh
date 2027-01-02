#!/bin/sh
# Old and new ways of use, each in a project of its own made from packed packages (A11-1208). Three packages are served by a registry on 127.0.0.1 (registry.mjs): Foresay and its add-on, stamped 1.0.0, and the
# facade, the earlier version line of Foresay's name, stamped 0.1.0. The projects are outside the workspace, each a copy of the sample suite with a HOME, cache and store of its own:
#
#     old-npm, old-pnpm   `@a11ign/foresay@^0.1.0`, imported and run as before the add-on: the root, `./core`, `./integration`, `./reporter`, the types, `foresay test`, `install` and `doctor`
#     new-npm             `@a11ign/foresay-playwright` beside `@a11ign/foresay`
#
# Each runs the sample suite's `fixtures` project and check-report.mjs, and type-checks with `skipLibCheck: false`. Nothing is published. Run by ci.yml's `two-ways` job, and by anyone before a merge.
#
#     middleware/core-check/two-ways-check.sh <bundle directory> <log file>
#
# <bundle directory> is what `middleware/bundle/build.sh <this platform>` wrote. PLAYWRIGHT_DEPS ("--with-deps" on Ubuntu) is passed to `npx playwright install`. Needs: Linux x64 or arm64, node 22 or later, npm,
# pnpm, python3, curl, and the workspace installed.
set -eu
BUNDLE="$(cd "${1:?the bundle directory}" && pwd)"
LOG="${2:?a log file}"; : > "$LOG"; LOG="$(cd "$(dirname "$LOG")" && pwd)/$(basename "$LOG")"
PACKAGE="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(cd "$PACKAGE/.." && pwd)"
FACADE="$REPO/foresay-playwright/facade"
W="$(mktemp -d)"; trap 'kill "${SERVER:-}" "${REGISTRY:-}" 2>/dev/null || true; rm -rf "${W:?}"' EXIT
mkdir -p "$W/built" "$W/stamp" "$W/packed" "$W/mirror"

# the version of a manifest, and of its dependency on another of the three, as a release would stamp them
stamp() {
  node -e 'const fs = require("node:fs"); const [file, version, dependency, range] = process.argv.slice(1); const m = JSON.parse(fs.readFileSync(file)); m.version = version; if (dependency) m.dependencies[dependency] = range; fs.writeFileSync(file, JSON.stringify(m, null, 2))' "$@"
}
packed_again() { (cd "$1" && npm pack --ignore-scripts --pack-destination "$W/packed" > /dev/null 2>&1); }

sh "$PACKAGE/release/pack.sh" "$W/built" > "$W/pack.log" 2>&1 || { cat "$W/pack.log" >&2; exit 1; }
for name in foresay foresay-playwright; do
  mkdir -p "$W/stamp/$name" && tar -xzf "$W/built"/a11ign-"$name"-[0-9]*.tgz -C "$W/stamp/$name"
done
stamp "$W/stamp/foresay/package/package.json" 1.0.0
node "$PACKAGE/bundle/write-pins.mjs" 1.0.0 "$BUNDLE"/pin-*.json > "$W/stamp/foresay/package/pins.json"
stamp "$W/stamp/foresay-playwright/package/package.json" 1.0.0 @a11ign/foresay '^1.0.0'
cp -R "$FACADE" "$W/stamp/facade" && rm -rf "${W:?}/stamp/facade/public-surface"
stamp "$W/stamp/facade/package.json" 0.1.0 @a11ign/foresay-playwright '^1.0.0'
packed_again "$W/stamp/foresay/package"
packed_again "$W/stamp/foresay-playwright/package"
packed_again "$W/stamp/facade"

# the Release's assets as a mirror, <host>/v<version>/<file>, and the packed packages as a registry
ln -s "$BUNDLE" "$W/mirror/v1.0.0"
PORT="$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$W/mirror" >/dev/null 2>&1 & SERVER=$!
node "$PACKAGE/core-check/registry.mjs" "$W/packed" "$W/port" & REGISTRY=$!
for _ in $(seq 1 50); do [ -f "$W/port" ] && curl -sf -o /dev/null "http://127.0.0.1:$PORT/v1.0.0/" && break; sleep 0.2; done
[ -f "$W/port" ] || { echo "the registry did not start" >&2; exit 1; }

PLAYWRIGHT="$(node -p "require('$PACKAGE/supported-versions.json').builds[0].playwright.at(-1)")"
CHROMIUM="$(node -p "require('$PACKAGE/supported-versions.json').builds[0].chromium")"
PNPM="$(node -p "require('$PACKAGE/package.json').packageManager")"
TYPESCRIPT="$(node -p "require('$PACKAGE/package.json').devDependencies.typescript")"
NODE_TYPES="$(node -p "require('$PACKAGE/package.json').devDependencies['@types/node']")"
# the Linux figures are x64 readings, as install-check.sh says
case "$(uname -m)" in aarch64) EXPECT=--expect-unmeasured ;; *) EXPECT=--expect-measured ;; esac

# a user's project named `$1`: the sample suite as it is, with the scope pointed at the registry; commands then run in it
project() {
  NAME="$1"; DIR="$W/$NAME"
  mkdir -p "$DIR" "$W/home-$NAME"
  (cd "$PACKAGE/sample-suite" && tar --exclude=node_modules --exclude=test-results --exclude=playwright-report -cf - .) | (cd "$DIR" && tar -xf -)
  # copied in, because Node resolves what a script imports from where the script is: from here it would find the workspace's packages
  cp "$PACKAGE/core-check/two-ways-surface.mjs" "$PACKAGE/core-check/two-ways-open.mjs" "$DIR/"
  printf '@a11ign:registry=http://127.0.0.1:%s/\n' "$(cat "$W/port")" > "$DIR/.npmrc"
  cd "$DIR"
}
# HOME, both managers' caches and the runtime cache are the project's own: a tarball of an earlier run has the same name and version
in_project() {
  env HOME="$W/home-$NAME" npm_config_cache="$W/home-$NAME/npm" npm_config_store_dir="$W/home-$NAME/store" XDG_CACHE_HOME="$W/home-$NAME/cache" \
    PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}" ANNOUNCEMENT_EMULATOR_PATH="$W/runtime-$NAME" ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST="http://127.0.0.1:$PORT" "$@"
}

typecheck() {
  in_project npx tsc --noEmit --strict --skipLibCheck false --module nodenext --target es2023 --lib es2023,dom,dom.iterable --types node types.ts && echo "two-ways: $NAME type-checks with skipLibCheck off"
}

suite_passes() {
  in_project npx playwright test --project=fixtures && in_project node check-report.mjs "$EXPECT" "$CHROMIUM"
}

# the old way, with the package manager `$1`: the project's config imports from `@a11ign/foresay`, as it did. `&&`, because `set -e` is off inside a command that `||` follows
old_way() {
  project "old-$1" &&
  # the repository's pnpm, and not whichever is newest where corepack answers for `pnpm`
  npm pkg set "packageManager=$PNPM" &&
  sed -i 's#"@a11ign/foresay-playwright"#"@a11ign/foresay"#' playwright.config.ts &&
  grep -q 'from "@a11ign/foresay";' playwright.config.ts &&
  case "$1" in
    npm) in_project npm install --no-audit --no-fund -D '@a11ign/foresay@^0.1.0' "@playwright/test@$PLAYWRIGHT" "typescript@$TYPESCRIPT" "@types/node@$NODE_TYPES" ;;
    pnpm) in_project pnpm add -D '@a11ign/foresay@^0.1.0' "@playwright/test@$PLAYWRIGHT" "typescript@$TYPESCRIPT" "@types/node@$NODE_TYPES" ;;
  esac &&
  [ "$(node -p "require('./node_modules/@a11ign/foresay/package.json').version")" = 0.1.0 ] &&
  in_project npx playwright install ${PLAYWRIGHT_DEPS:-} chromium &&
  in_project node two-ways-surface.mjs @a11ign/foresay "$FACADE/public-surface/exports.json" &&
  typecheck &&
  in_project npx foresay > usage.txt && cat usage.txt &&
  for command in install 'open <address>' test doctor; do grep -q "^  $command" usage.txt || { echo "two-ways: foresay lists no $command"; return 1; }; done &&
  in_project npx foresay install &&
  in_project npx foresay doctor > doctor.txt && cat doctor.txt &&
  # Playwright's lines, which core's own `doctor` does not print
  grep -q "Playwright $PLAYWRIGHT" doctor.txt &&
  in_project node two-ways-open.mjs &&
  suite_passes &&
  # with no line of Foresay's in the config: the wrapper that `foresay test` writes must name a package this project can resolve
  rm -f test-results/report.json &&
  in_project npx foresay test --config playwright.plain.config.ts --project=fixtures tests/fixtures/toolbar.spec.ts &&
  in_project node -e 'const report = require("./test-results/report.json"); const text = JSON.stringify(report); if (!text.includes("predicted-nvda-speech.json")) { console.error("two-ways: foresay test attached no predicted speech"); process.exit(1) }' &&
  echo "two-ways: old-$1 passed"
}

new_way() {
  project new-npm &&
  in_project npm install --no-audit --no-fund -D '@a11ign/foresay@^1.0.0' '@a11ign/foresay-playwright@^1.0.0' "@playwright/test@$PLAYWRIGHT" "typescript@$TYPESCRIPT" "@types/node@$NODE_TYPES" &&
  in_project npx playwright install ${PLAYWRIGHT_DEPS:-} chromium &&
  node -e 'require("node:fs").writeFileSync("held.json", JSON.stringify({ exports: require(process.argv[1]).addOn.exports }))' "$PACKAGE/src/public-surface/exports.json" &&
  in_project node two-ways-surface.mjs @a11ign/foresay-playwright held.json &&
  typecheck &&
  in_project npx foresay install &&
  in_project npx foresay-playwright doctor &&
  suite_passes &&
  rm -f test-results/report.json &&
  in_project npx foresay-playwright test --config playwright.plain.config.ts --project=fixtures tests/fixtures/toolbar.spec.ts &&
  grep -q predicted-nvda-speech.json test-results/report.json &&
  echo "two-ways: new-npm passed"
}

# not a pipe to tee: the shell has no pipefail, and a failed step must fail the check. Each way runs in a shell of its own, as it changes directory
{
  (old_way npm) &&
  (old_way pnpm) &&
  (new_way)
} > "$LOG" 2>&1 || { cat "$LOG"; echo "two-ways: failed" >&2; exit 1; }
grep '^two-ways:' "$LOG"
