# foundation-ui — curate the seminal spine

A local browser tool (same stdlib mold as `screen-ui`/`audit-ui`) to screen the
foundation candidates down to the seminal ~50–60, each mapped to a concept/method
page. It is **step 3** of the foundation-first process
(`raw/search-rounds/foundation-method.md`).

## Configure for your field
The concept/method pages live in **`pages.json`** (shared with
`scripts/foundation-finder.py`). Replace the placeholder `pages` with your field's
taxonomy; the `hints` (page → title keywords) let the finder pre-suggest a page.

## Input / output
- Reads `raw/search-rounds/foundation-firstpass.jsonl` — the ranked candidates (from
  `scripts/foundation-finder.py`) with a first-pass keep/exclude + page tag.
- Writes `validation/audit-data/foundation-curation-<reviewer>.csv` (upsert by rank,
  resumable — re-launching reloads prior decisions).

## Run
```bash
python3 validation/foundation-ui/server.py --reviewer <INITIALS>   # → http://localhost:8768
```
Flags: `--items <jsonl>`, `--out <dir>`, `--port`.

## The screen
- Each row: two explicit buttons **KEEP / REJECT** (active one highlighted), the title
  (DOI-linked), a metadata line, the first-pass reason, a **page** dropdown, and a note.
- Rejected rows stay **in place** (greyed + struck-through, red rail) — nothing vanishes.
- Rows are **grouped by page**, so the spine takes shape as you work; changing the page
  dropdown regroups a row. The header warns if any kept item has no page.

## Legend (also shown in-app)
- **★** — an anchor paper (`raw/anchor-papers.bib`), guaranteed-in.
- **votes** — how many seed papers connect to it (backward references + forward citers);
  the consensus signal, robust to citation-count's age/field/review biases.
- **cites/yr** — age-normalized citation rate (keeps recent foundations fair).
- **#** — co-citation rank from `foundation-finder.py`.

After screening, the kept papers are the Layer-1 ingest spine; the broad defensible
search (Layer 2) then expands outward.
