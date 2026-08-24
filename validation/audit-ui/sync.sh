#!/usr/bin/env bash
# sync.sh — push this rater's audit file to GitHub (one command for raters).
#
# Commits and pushes ONLY your own audit-<rater>.csv. Because each rater has
# their own file, this never conflicts with anyone else's work.
#
# Usage:   validation/audit-ui/sync.sh <RATER>
# Example: validation/audit-ui/sync.sh MB
set -eu
RATER="${1:?usage: sync.sh <RATER initials, e.g. MB>}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
FILE="validation/audit-data/audit-${RATER}.csv"

cd "$ROOT"
if [ ! -f "$FILE" ]; then
  echo "No file at $FILE yet — score at least one page first (and run the tool with --out validation/audit-data)." >&2
  exit 1
fi

git add "$FILE"
git commit -m "audit data: ${RATER} ($(date +%Y-%m-%d))" || { echo "Nothing new to sync."; exit 0; }
git pull --rebase --autostash
git push
echo "Synced ${FILE} ✓"
