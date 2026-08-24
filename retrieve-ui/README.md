# retrieve-ui — full-text retrieval helper

A local browser tool that makes manual retrieval painless and **visible**. It reads
the Unpaywall triage (a `raw/search-rounds/fulltext-status-*.csv`, from
`scripts/fetch-fulltext.py`) and tracks, per paper, whether we have its PDF and its
source text.

Goal: every screened paper ends with **both** `raw/pdf/<stem>.pdf` (reference
archive, for human checking) and `raw/txt/<stem>.md` (source text, what the
ingest step reads), on the same `YYYY-Author-Venue` stem.

> **"Source intake" vs "ingest."** This tool does *source intake* — getting the raw
> PDF + text onto disk. "Ingest" is reserved for the later ingest step that reads a
> source text and drafts wiki pages. Don't conflate them.

## Why this design
A downloaded PDF's text is compressed, so its DOI usually isn't in the raw bytes —
content-matching PDFs is unreliable, and `~/Downloads` holds unrelated files too
(including your own personal clippings). So:

- **Clips (`.md`) move straight into `raw/txt/<stem>.md`** (DOI stamped in) when their
  DOI matches a survivor with no text yet — there is **no `Clippings/` staging dir**.
  A clip whose DOI *isn't* one of ours is never touched, so personal clippings in
  `~/Downloads` stay put. A clip that can't auto-match (no DOI in the clip at all)
  appears in the **Downloads to file** panel with a one-click paper picker; assigning
  it supplies the DOI from the chosen paper.
- **PDFs are never guessed.** Each pending PDF in `~/Downloads` appears in the
  **Downloads to file** panel with a one-click paper picker, pre-selected to its
  DOI-match (or the paper you most recently opened via **Open →**). Deterministic.

## Workflow per paper
1. **Open →** opens `https://doi.org/<doi>` and remembers it as "last opened".
2. Download the **PDF** and clip the article with the **Web Clipper** (configured to
   download the `.md` to `~/Downloads` — *not* a personal sub-folder).
3. The clip moves into `raw/txt/` and is finalized automatically; the PDF shows in
   **Downloads to file** with your last-opened paper pre-selected — click **File**.
   (`✕` dismisses a non-paper.)
4. **⬇ intake clips** re-runs `scripts/source-intake.py` over `raw/txt/` if you ever
   need to finalize manually (manifest + partial check); normally it's automatic.

## Visible progress
Two meters at the top — **PDFs n/total** and **Source text n/total** — update live as
you work, plus a "complete (PDF+text)" count and a collapsible list of completed
papers. Papers are grouped 🟠 OA-bot-blocked / 🔴 not-OA (library) / ⚠️ lookup-failed
/ ✅ PDF-in-hand-needs-clip.

## Incomplete clips (text ⚠)
Some sites render full text via JS or behind a paywall, so the Web Clipper captures
only the abstract/a truncated preview. The UI flags these live with a **text ⚠** chip
(and a "partial text" count) via `wikilib.assess_text` — a paper with partial text is
NOT counted complete, so it stays visible for re-clipping. The same check runs at
source intake (`source-intake.py` warns) and in `scripts/check-fulltext.py`
(lists/stamps them; `raw/to-reclip.md` is the worklist). Re-clip → the new text
supersedes the same stem.

## Run
```bash
python3 retrieve-ui/server.py        # defaults: status csv, ~/Downloads, :8767
# open http://localhost:8767
```
Flags: `--status <csv>`, `--downloads <dir>`, `--pdf-dir <dir>`, `--port`.
**↻ to-clip.md** regenerates `raw/to-clip.md`, the offline/RA-delegable worklist.

## RA workflow
Good RA task: work top-down (🟠 first — quick wins). Open → download PDF → clip text →
File the PDF. The two meters show progress; 🔴 items need institutional access.

## Naming / collisions
`.pdf` and `.md` share the `YYYY-Author-Venue` stem via `wikilib.resolve_stem`, with a
DOI→stem registry (fetch status CSV + `raw/manifest.jsonl`) so they always pair, and
same-`(year,author,venue)` collisions auto-disambiguate with a DOI tail.
