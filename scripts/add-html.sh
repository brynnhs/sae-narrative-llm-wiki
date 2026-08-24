#!/usr/bin/env bash
# add-html.sh — install a Quartz v5 HTML layer over the wiki (optional; see bootstrap §10).
#
# Quartz lives in site/ INSIDE this repo; site/content symlinks to the vault (wiki/),
# so there is no copy step and no drift. node_modules/public/.quartz* are gitignored.
# Run this only when a wiki wants to be read in HTML or shared — it is not needed to
# build or use the wiki itself.
#
# Usage:
#   scripts/add-html.sh [VAULT_DIR] [BASE_URL]
# Defaults: VAULT_DIR=./wiki  BASE_URL=localhost:8080
# Run from the project root. Requires Node >= 22 / npm >= 10.9.2.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VAULT_DIR="${1:-$ROOT/wiki}"
BASE_URL="${2:-localhost:8080}"
SITE="$ROOT/site"

# --source must be absolute for the symlink strategy.
VAULT_ABS="$(cd "$VAULT_DIR" && pwd)"

if ! command -v npm >/dev/null 2>&1; then
  echo "npm not found — install Node >= 22 first (https://nodejs.org)." >&2
  exit 1
fi
node_major="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
if [ "$node_major" -lt 22 ]; then
  echo "Warning: Node $(node -v) detected; Quartz v5 wants Node >= 22." >&2
fi

if [ -d "$SITE" ]; then
  echo "site/ already exists — skipping clone. Re-run 'npx quartz build --serve' inside it." >&2
else
  git clone --depth 1 https://github.com/jackyzha0/quartz.git "$SITE"
  rm -rf "$SITE/.git"          # site/ is part of THIS repo, not its own
fi

cd "$SITE"
npm i

# `quartz create` ends with `git remote add upstream …`, which exits 128 when site/
# is not its own git repo (expected here). Everything is written before that step,
# so the trailing error is non-fatal — swallow it.
npx quartz create --template obsidian --strategy symlink \
    --source "$VAULT_ABS" --baseUrl "$BASE_URL" || \
  echo "(ignored expected non-fatal 'git remote add upstream' error from quartz create)" >&2

echo
echo "Quartz installed in site/. To serve with hot-reload:"
echo "    cd site && npx quartz build --serve   # -> http://$BASE_URL"
echo
echo "Next: add the source->DOI transformer to site/quartz.ts (bootstrap §10),"
echo "and re-assert fonts in site/quartz/styles/custom.scss if you change typography."
