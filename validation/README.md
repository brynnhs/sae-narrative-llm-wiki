# validation/ — lab QA tooling (page verification + screening)

> **Optional layer.** The only *required* QA is the structural floor (`scripts/qa.sh`). Everything in `validation/` is an **opt-in** human fidelity-audit + screening trail for projects that want a measured error rate (the *defensible* regime); a convenience-regime wiki can ignore this folder entirely. It is field-agnostic — no dependency on paperQA2 or any specific ingest engine.

The lab-QA toolkit for keeping the wiki faithful to its sources: **verify** built pages against the original papers, and **screen** literature-search results. RAs use these as a training + QA activity — building critical-reading skill while catching extraction errors before they reach a grant or paper.

> The formal pre-registration *study* this began as — the shelved "Anchora" extraction-fidelity validation — is parked in [`study-archive/`](study-archive/) with a note on the pivot. The tools below are its reusable, de-study-fied core.

## What RAs use

| File | What it is |
|---|---|
| `audit-ui/` | **Page-verification tool.** Shows a built source page's claims beside the original paper; the RA scores each claim (quote / number / direction / scope) + a page-level fabrication sweep, working in their own git branch. Writes one `audit-<rater>.csv` per rater. |
| `rubric.md` | The scoring rubric — what counts as a claim, the four checks, severity, a worked example. Refined as real edge cases come up. |
| `screen-ui/` | **Literature-screening tool** for the defensible search: shows candidate abstracts + the LLM triage decision; the PI confirms/overrides a reproducibly-sampled set of excludes + every borderline + a sample of includes. Writes `screening-<reviewer>.csv`. |
| `audit-form-template.csv` · `screening-form-template.csv` | Canonical column schemas (single source of truth; the tools read them at startup). |
| `audit-data/` | Where the per-rater verification CSVs land + sync. |
| `check-schema.py` | QA guard (run by `scripts/qa.sh`): the tools and their templates must agree. |

## How verification works in lab use (not a blinded experiment)

Two light disciplines carry over from the study; the rest is dropped.

- **Independent work, per-rater branches.** Each rater works on their own `audit/<rater>` branch and writes only their own file, so one RA's reading doesn't bias another's. Reconcile *after* both have scored, not before. This is honest light decorrelation — **not** a sealed-arm blind experiment.
- **The source of truth is the published paper** (opened via its DOI), not the pipeline's extracted copy — see `rubric.md` → "Accessing the source paper."

**Dropped from the study version** (now in `study-archive/`): random verification-arm assignment, the sealed `arm-assignments.csv` key, planted-error calibration, and the formal inter-rater statistics / pre-registered analysis.

## Syncing

The audit tool auto-commits + pushes each rater's file on every page submit (on the rater's own branch), so work is never lost and raters never collide. Aggregate by merging the rater branches — conflict-free, since it's one file per rater. Full details in `audit-ui/README.md`.
