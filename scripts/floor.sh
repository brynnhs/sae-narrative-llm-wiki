#!/usr/bin/env bash
# floor.sh — run the verification floor for a page (or the whole corpus). ONE command.
#
# WHY THIS EXISTS. Before this script, running the floor meant reconstructing four
# things from CLAUDE.md every session: which interpreter (the conda env, for the openai
# SDK), whether .env had been sourced, which scripts in which order, and which flags.
# That is a decision surface, and decision surfaces eventually get decided wrong — which
# is exactly how the sibling project ended up with 82 floor-passed pages that no page
# recorded. Collapse it to one command with no options that matter, and the failure mode
# disappears.
#
# It is IDEMPOTENT: re-running a finished page re-verifies and re-stamps to the same
# state. Safe to run on anything, at any time.
#
# Usage:
#   scripts/floor.sh <stem|wiki/sources/<stem>.md>   # one page
#   scripts/floor.sh --all                           # every source page
#   scripts/floor.sh <stem> --model gpt-5.5          # override the verifier
#   scripts/floor.sh --all --no-ping                 # skip the live model check
#
# Exit 0 = the floor ran and every page it touched is now recorded at its true rung.
# Non-zero = preflight failed, verification could not run, or a write-back did nothing.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# The floor's verifier. Must be from a DIFFERENT VENDOR than the model that writes the
# pages — that decorrelation is the entire mechanism, not a detail. gpt-5.4-mini as of
# 2026-08-01: current-generation, and the only current-generation model measured that
# still honours temperature=0, so a verdict that functions as an attestation stays
# reproducible. Re-measure before trusting this default in a later year; see
# docs/page-building.md §4 for how the comparison was run.
MODEL="${WIKI_VERIFIER_MODEL:-gpt-5.4-mini}"
PING=1
TARGET=""

while [ $# -gt 0 ]; do
  case "$1" in
    --all)      TARGET="--all"; shift ;;
    --model)    MODEL="$2"; shift 2 ;;
    --no-ping)  PING=0; shift ;;
    -h|--help)  sed -n '2,25p' "$0"; exit 0 ;;
    *)          TARGET="$1"; shift ;;
  esac
done

if [ -z "$TARGET" ]; then
  echo "usage: scripts/floor.sh <stem> | --all   [--model M] [--no-ping]" >&2
  exit 2
fi

# --- interpreter -------------------------------------------------------------------
# Overridable, because a hardcoded absolute path is a portability bug waiting to
# happen; but defaulted, because making the operator choose is the thing we're fixing.
# The floor (unlike the rest of the toolchain) needs the `openai` SDK, so it may need a
# different interpreter than plain `python3`. Set WIKI_PY in your shell profile to the
# python of whatever env has it; preflight verifies the choice rather than assuming it.
PY="${WIKI_PY:-$(command -v python3)}"

# --- credentials -------------------------------------------------------------------
# Sourcing .env here is the point: forgetting it is one of the documented ways this
# pipeline fails quietly. `set -a` exports; the subshell-safe restore keeps `set -u` happy.
if [ -f "$ROOT/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$ROOT/.env"
  set +a
fi

# --- preflight: refuse to start rather than fail halfway ---------------------------
if [ "$PING" -eq 1 ]; then
  "$PY" "$ROOT/scripts/preflight.py" --ping "$MODEL" --quiet
else
  "$PY" "$ROOT/scripts/preflight.py" --quiet
fi

VERIFY_DIR="$ROOT/validation/qa-data/verify"
mkdir -p "$VERIFY_DIR"

run_one () {                     # $1 = stem
  local stem="$1"
  local page="$ROOT/wiki/sources/$stem.md"
  if [ ! -f "$page" ]; then
    echo "! no such source page: wiki/sources/$stem.md" >&2
    return 2
  fi
  echo "── $stem"
  "$PY" "$ROOT/scripts/verify-page.py" "$page" \
        --verifier-model "$MODEL" \
        --json "$VERIFY_DIR/$stem.json"
}

status=0
if [ "$TARGET" = "--all" ]; then
  shopt -s nullglob
  pages=("$ROOT"/wiki/sources/*.md)
  if [ ${#pages[@]} -eq 0 ]; then
    echo "no source pages yet — nothing to verify."; exit 0
  fi
  echo "verifying ${#pages[@]} page(s) with $MODEL …"
  for p in "${pages[@]}"; do
    run_one "$(basename "$p" .md)" || status=1
  done
  echo
  "$PY" "$ROOT/scripts/reconcile-page.py" --all --write-status || status=1
else
  stem="$(basename "$TARGET" .md)"
  run_one "$stem" || exit 1
  echo
  "$PY" "$ROOT/scripts/reconcile-page.py" "$ROOT/wiki/sources/$stem.md" --write-status || status=1
fi

# --- report the resulting state, and the next action -------------------------------
# The operator should never have to infer "did that work?" from the absence of an error.
echo
"$PY" "$ROOT/scripts/status.py" --floor-only || true
exit $status
