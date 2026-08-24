#!/usr/bin/env bash
# qa.sh — single entry point for the wiki's structural QA.
#
# Runs every mechanical check and exits non-zero if any errors out, so it can
# gate a commit or an end-of-batch checklist. (The deep content QA and the
# fidelity audit are critical reads, not scripts — see bootstrap §6.)
#
# Usage: scripts/qa.sh [--strict] [--write]
#   --strict   fail on warnings too, not just errors
#   --write    also write the report to wiki/stats.md
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
status=0

python3 "$ROOT/scripts/wiki-stats.py" "$@" || status=1

# Documents vs code: every script an operating document names must exist, nothing
# described as "to build" may already exist, and the verification rungs the docs offer
# must be the rungs the schema accepts. Drift here is not cosmetic — these documents are
# the operating instructions, and a stale one causes real duplicated or wrong work.
python3 "$ROOT/scripts/selfcheck.py" || status=1

# Claims broader than the corpus can support: universal quantifiers, superlatives, and
# appeals to "the literature" weighed against how many sources are actually ingested.
# The verification floor cannot catch these — it checks one page against one paper, and a
# claim about a literature is not a claim about any single paper.
python3 "$ROOT/scripts/scope-check.py" --self-test || status=1
python3 "$ROOT/scripts/scope-check.py" || status=1

# How much of this project's policy is enforced by code vs. left as prose an assistant must
# remember? The unenforced count is the exposure to stochastic behaviour. RATCHET: adding a
# prose rule without a check fails QA. Lower the ceiling whenever the number drops.
python3 "$ROOT/scripts/rule-inventory.py" --unenforced-only --max-unenforced 6 || status=1

# Source-file back-link check (idempotent backfill in check-only mode).
python3 "$ROOT/scripts/add-source-links.py" --check || status=1

# Clipped-source completeness: flag abstract-only / truncated clips. Informational
# (a thin clip is a re-clip TODO, not a structural error) — run check-fulltext.py
# with --write to persist text_status + raw/to-reclip.md.
python3 "$ROOT/scripts/check-fulltext.py" || true

# Audit-form schema (validation packet): the audit tool and the analysis must
# agree with audit-form-template.csv — the single source of truth for its columns.
if [ -f "$ROOT/validation/check-schema.py" ]; then
  python3 "$ROOT/validation/check-schema.py" || status=1
fi

exit $status
