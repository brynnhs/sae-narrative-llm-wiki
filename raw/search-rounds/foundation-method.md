# Foundation-first search (Layer 1) — the repeatable process

A wiki's spine should be its field's **seminal** work — chosen because the literature
keeps citing it, not because it's recent or has a big raw citation count. This is the
"find the foundation first" approach, made reproducible. (Layer 2 — the broad
defensible search — expands *outward* from this spine; see `literature-search-plan.md`.)

Why not just search-and-sort: citation count is biased by age (old papers accrue more),
field growth, and review inflation; a flat broad search is a *recall* tool, not a
foundation-selector. Build the spine first, then widen.

## Configure for your field
- Concept/method **page taxonomy** → `validation/foundation-ui/pages.json` (shared by
  the finder and the UI).
- **Anchors** → `raw/anchor-papers.bib`: the curator's vetted seed papers
  (guaranteed-in). See `raw/anchor-papers.example.bib`.
- **Voters** → `raw/search-rounds/foundation-voters.txt`: major reviews whose reference
  lists also vote. See `foundation-voters.example.txt`.

## Steps

1. **Discover** — `python3 scripts/foundation-finder.py`
   - BACKWARD co-citation: how many seeds reference each work (OpenAlex).
   - FORWARD snowball: top citers of each anchor (catches recent foundations the old
     anchors can't cite).
   - Age-normalized citations (`cites/yr`) as a cross-check.
   - Writes `foundation-candidates.{md,csv}`, ranked by **votes** (seeds connected).
   - **Recall check (hard gate):** the anchors should surface near the top. If known-
     essential papers are missing, the seed/method is inadequate — fix before continuing.
   - Set `--email` to a real contact (OpenAlex polite pool); `--year` defaults to now.

2. **First-pass curate** — keep/exclude + a page tag per candidate (keep method/concept
   origins, datasets, defining reviews, seminal systems, field lineage/context; exclude
   tooling, pure-application, off-topic, generic non-field reviews). Anchors are
   guaranteed-in. Output: `raw/search-rounds/foundation-firstpass.jsonl` (schema: rank,
   doi, title, year, cites, cites_per_yr, votes, is_anchor, firstpass, page, reason).

3. **Human screen** — `python3 validation/foundation-ui/server.py --reviewer <INITIALS>`
   (→ http://localhost:8768). Confirm/override keep/reject, fix the page, add notes.
   Saves to `validation/audit-data/foundation-curation-<reviewer>.csv` (resumable).

4. **Spine** — the kept papers (~50–60), each mapped to its page, are the Layer-1 ingest
   queue; each defines (or is a load-bearing source for) its concept/method page.

The tooling is field-agnostic — only `pages.json`, the anchor bib, and the voters list
are field-specific.
