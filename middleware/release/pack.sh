#!/bin/sh
# Builds Foresay and its Playwright add-on and packs both into <folder> (A11-1208): a11ign-foresay-<version>.tgz and a11ign-foresay-playwright-<version>.tgz, which the glob a11ign-foresay-*.tgz both matches.
# `pnpm pack` and not `npm pack`, which leaves the add-on's `workspace:` dependency in its manifest. Foresay is packed first: the add-on is built against its declarations. Nothing is published.
#
#     middleware/release/pack.sh <folder>
#
# Needs: the workspace installed (pnpm install --frozen-lockfile).
set -eu
mkdir -p "${1:?the folder to pack into}"; OUT="$(cd "$1" && pwd)"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
for package in middleware foresay-playwright; do
  (cd "$REPO/$package" && pnpm pack --pack-destination "$OUT")
done
