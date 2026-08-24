# audit-ui — local audit tool (PROTOTYPE)

A zero-dependency local web app for the extraction-fidelity audit: it shows an auditor the wiki page's claims and the source paper side by side, and records their scores in the standard audit CSV — instead of hand-editing a spreadsheet.

**Status: prototype** — a working tool we're still refining. The claim-extraction rules and the UI are a first cut, tuned as RAs hit real pages.

## Run it

Try the demo:

```bash
python3 validation/audit-ui/server.py --rater MB
# then open http://localhost:8765
```

A real audit session (one rater, their assigned queue, writing to the committed data dir, auto-syncing every page):

```bash
python3 validation/audit-ui/server.py \
    --rater MB \
    --queue queues/queue-MB.txt \
    --out validation/audit-data \
    --sync
```

- `--rater MB` — the auditor's initials (the output filename and the `rater` column).
- `--task DIR` — a single task folder (defaults to the bundled `demo/`).
- `--queue FILE` — a text file with one task dir per line: **this rater's assigned pages**, served in order with a "page N of M" indicator. Each rater gets their own queue, so a rater only ever sees their own pages.
- `--out DIR` — where to write `audit-<rater>.csv`. Default `output/` is gitignored scratch (for the demo); for real audits point at `validation/audit-data` so it syncs (see below).
- `--sync` — auto-commit + push **on every page submit** (off by default; the demo runs without it). See below.
- `--port 8765` — change if the port is busy.

Each Submit appends one page's rows (one per claim, plus a `__page__` row carrying the fabrication flag and the auto-timed minutes), in the exact column format defined by `../audit-form-template.csv` (the canonical schema an optional analysis script also reads).

## Syncing the audit data (via GitHub)

The audit scores are **committed** as the lab-QA record and sync like the rest of the project. Each rater writes only their own `audit-<rater>.csv` on their own branch.

**When pushes happen:** with `--sync`, the tool commits and pushes **after every page** the rater submits — so a rater can't forget to commit and can't lose work between pages. The "Finish, sync & next page" button does all three (save → push → advance) in one click. Two layers of insulation keep raters from colliding:

1. **Per-rater branch** — each rater works on `audit/<rater>` (the tool checks it out / creates it at startup). A rater's commits never land on `main` or another rater's branch.
2. **Per-rater file** — each rater only ever writes `audit-<rater>.csv`, so even on a shared branch there'd be no conflict.

Commit is always local-first (safe); the push is best-effort — if the network or auth hiccups, the work is committed locally and goes up on the next page, and the UI says so.

**One-time setup per rater's machine:** a clone of the repo with push access, and git auth configured (so `--sync`'s push doesn't prompt). The tool manages the branch; the rater never types a git command.

**Manual fallback (`sync.sh`):** if you'd rather not use `--sync` (or a push kept failing), a rater can push their file by hand from the repo root:
```bash
validation/audit-ui/sync.sh MB
```

**Aggregating (PI):** merge the rater branches — conflict-free because the files are per-rater — then reconcile any claim the two raters scored differently:
```bash
git checkout main && git merge --no-edit origin/audit/MB origin/audit/SG   # …all raters
```

See `../audit-data/README.md`.

## A task folder

```
demo/
├── page.md       # the wiki page under audit (the object being scored)
├── source.txt    # the paper's text — shown as the fallback / when there's no PDF
└── source.pdf    # optional — embedded in the left pane when present
```

In real use a task points at a `wiki/sources/*.md` page and the matching `raw/pdf/*.pdf`. The bundled `demo/` is fictional and deliberately contains a few mis-statements (mirroring the rubric's worked example) so you can see what catching an error feels like.

## What it does (and why it's trustworthy)

- **Shows only page + source** — the server loads just the built page and the original paper; no build-pipeline bookkeeping leaks into the rater's view. The rater's job is page-vs-paper fidelity, nothing else.
- **Deterministic claim set** — claims are extracted the same way every time (Key-results bullets → `kr#`; numbered Methods bullets → `m#`), so both raters score an identical list. The unit of analysis is fixed by the tool, not by each rater's enumeration.
- **Same data schema** — output is the `audit-form-template.csv` format; the analysis pipeline is unchanged.
- **Auto-timed** — elapsed minutes per page are recorded automatically (the effort measure), so raters don't log time by hand.
- **Independence** — each rater runs their own instance writing their own file; nobody sees another rater's in-progress scores.

## Known prototype limits

- Superlatives and missing-anchor "claims" are **not** auto-extracted — they're caught by the prominent page-level sweep and the "+ Add a claim" button. The official version may auto-flag superlative keywords.
- Methods-claim extraction is "bullets containing a number," a heuristic; prose-only methods sections won't yield `m#` claims yet.
- No login/auth (it's a single-user local tool); no editing a submitted audit from the UI (fix the CSV directly if needed).
- `output/` is gitignored — audit data is research data, kept out of the repo.
