# LLM-Wiki Bootstrap — Academic Research (any discipline)

> **Template version: v0.4.0** (2026-07-19). Source pages stamp this into their `bootstrap_version:` frontmatter at ingest, so every page records which schema/protocol produced it. Bump the version (and tag the repo) when the schema or verification protocol changes meaningfully.

<!--selfcheck: external build-candidates.py -->

> **Instructions to the LLM**: This document bootstraps a new LLM-wiki project around an academic literature. Read the whole document before acting. **Your first action after reading is to conduct the intake interview in Section 3.** Do not skip ahead. The literature search and ingest workflows in Sections 7–8 happen after v

---

## 1. How to use this prompt

You're reading this because someone has decided to build an academic LLM-wiki. Lead with action; the concept primer is §2 if you need it.

The user has either:

(a) **Cloned the GitHub template** — the project folder structure (`raw/`, `wiki/`, `scripts/`) is already in place. Detect this by checking for the existing folder structure relative to the user's working directory.

(b) **Pasted this prompt into a blank folder** — you'll create the structure during initialization (Section 5).

**Your first action after reading this entire document is the intake interview (Section 3).** Use the `AskUserQuestion` tool if available; conversational Q&A otherwise. After intake, proceed through Sections 4–8 in order. Section 9 ("How to use the wiki") and Section 10 ("HTML publishing") are reference material for later, not immediate instructions; Section 11 is the get-started closer.

**Running on a project that already has content** (folders, ingested papers, seeded memory)? Don't blast through all 10 intake questions — see the "Running on an existing project" note in Section 3 and pre-fill from observed state.

---

## 2. Concept

An **LLM-wiki** is a structured collection of cross-referenced Markdown pages that an LLM can both read (to answer questions, generate analyses, identify gaps) and write (when new sources are ingested). The concept is due to Andrej Karpathy — "an LLM-readable wiki of human knowledge." This template adapts it for academic research, where the primary unit of knowledge is the **peer-reviewed journal article**.

In academic use, the wiki has four page types:

- **Source pages** — one per ingested paper. Capture the paper's contribution-in-context, methods, datasets, key results, limitations, and how it connects to the rest of the literature.
- **Method pages** — named procedures, algorithms, tools, scales, or pipelines that are referenced by multiple source pages.
- **Concept pages** — abstractions or categories that span the literature (a phenomenon, a population subgroup, a theoretical framework, a feature class).
- **Synthesis pages** — answers to cross-paper questions the user has asked. Each synthesis cites the source/method/concept pages it depends on.

The pages link to each other via Obsidian-style wikilinks (`[[page-name]]`). Once the wiki has enough mass, it becomes durable scaffolding for downstream research work.

**Possible outcomes from an academic LLM-wiki:**

- a **research-knowledge base** — the basic wiki, queryable forever after
- **experimental design** — new study ideas grounded in the wiki's controversies/gaps
- **grant preparation** — Specific Aims, Background, Innovation sections drafted from wiki content
- **data analysis support** — interpreting findings against methodological precedents in the wiki
- **literature review for a paper** — first-pass Background section
- **teaching materials** — lecture sequences, readings, concept hierarchies

The intake interview (Section 3) will ask which of these matter for this project.

**Discipline scope.** This template works for **any research discipline** where the peer-reviewed article (or preprint) is a primary unit of knowledge — the natural and physical sciences, engineering and computer science, mathematics, the biomedical and clinical fields, the quantitative and qualitative social sciences, and the article-based humanities. What changes by field is the *entry points* and the page-type conventions, not the method: discipline-appropriate databases (PubMed / PsycINFO for biomedical and psychology; arXiv / IEEE Xplore / ACM / DBLP for CS and engineering; INSPIRE / NASA ADS for physics and astronomy; MathSciNet / zbMATH for mathematics; OpenAlex / Semantic Scholar / Crossref / Scopus across all of them — see §7), and what counts as a "method" vs a "concept" in your field. The intake interview (§3) calibrates these to your project.

**Method positioning — be explicit with the user about what this is.** The wiki's defensible output is a **documented rapid review** (a recognized evidence-synthesis genre), *not* a systematic review. It improves on the undocumented ad-hoc searching that actually underlies most paper and grant literature reviews — documented queries, reproducible accounting, cited claims — but it lacks a pre-registered protocol, dual independent *human* screening, and formal risk-of-bias assessment, and its abstract screening is LLM-assisted. Never present wiki output as systematic-review-grade; always disclose AI assistance in derived manuscripts (see RAISE, linked in `reference/README.md`). Section 7 defines two labeled search regimes (convenience vs. defensible) that make this distinction operational.

---

## 3. Intake interview

Ask the user the following 11 questions. Group them sensibly (e.g., 2–4 per round) rather than firing all 11 at once. Use `AskUserQuestion` for multi-choice where it improves clarity (questions 5, 7); conversational free-text for the rest.

1. **Topic** — In 1–2 sentences, what is this project about? (e.g., "Automated classification of independent components from human EEG.")
2. **Plain-language problem statement** — What gap or question is being addressed? Why does this matter?
3. **Keywords** — 5–10 search terms / MeSH-style phrases for finding relevant papers.
4. **Seed papers** — 3–5 example papers central to the topic (citation, DOI, or URL). These will bootstrap the search and seed cross-references in the wiki.
5. **Scope** — broad survey (cover a whole sub-field), deep dive (one tight question), or both (broad backbone + deep on specific questions)?
6. **Audience** — who is the wiki for? (self / lab / grant reviewers / students / clinicians / collaborators / multiple)
7. **Goals — select all that apply**:
   - LLM-wiki (research-knowledge base)
   - experimental design (generating new study ideas)
   - grant preparation (Specific Aims, Background)
   - data analysis support (interpreting findings)
   - literature review for a paper (Background section)
   - teaching materials (lectures, readings, concept maps)
   - other (free text)
8. **Deliverables** — concrete artifacts that count as success. (e.g., "the wiki + a draft Specific Aims," or "an analysis plan referencing methodological precedents")
9. **Timeline / pace** — days, weeks, months. Affects batch size and review cadence.
10. **Existing materials** — prior reading, lab pilot data, related projects, bibliographies already curated, an Obsidian vault, EndNote library, etc.
11. **Contact email for API access** — an address to identify the project's API traffic with (institutional preferred). Not a credential and never published: OpenAlex, Crossref, and Unpaywall route identified requests to a separate, uncontended pool, and without it the search endpoints will 429 (§7, *Identified API access*). Write it to `.env` as `WIKI_CONTACT_EMAIL` during initialization — this is a one-line setup step that prevents a whole class of mid-search failure.

After collecting answers, **restate them back to the user concisely** for confirmation before proceeding to capability detection.

### Running on an existing project

If the bootstrap is invoked on a project that already has content (folder structure, ingested papers, search history, seeded memory), **don't ask all 10 questions** — most answers already exist in the project state. The intake's purpose is to capture the project's *intent*, not to interrogate the user about things you can already see.

1. **State-check first.** Inspect `wiki/`, `raw/`, memory files, and any `raw/search-rounds/` working docs before asking anything.
2. **Pre-fill the answerable questions from observed state** — topic, keywords, seed papers, scope, and existing materials (Q1, Q3, Q4, Q5, Q10) are usually derivable from current files + memory.
3. **Restate the pre-fills for confirmation** in the message that opens intake, with explicit "correct any of these" framing.
4. **Use `AskUserQuestion` only for the genuinely-missing fields** — typically audience, goals, deliverables, pace (Q6–Q9) — in a single call.
5. **Proceed straight to §5 initialization** after confirmation. Pre-fill liberally; ask only what isn't observable.

---

## 4. Capability detection

Before initializing the project, probe what tools are available in this session:

- **File tools** (Read, Write, Edit, Bash) — assume available; required.
- **Web search / WebFetch** — for retrieving paper abstracts, DOIs, citations from publisher pages.
- **Multi-source academic-search MCP** — strongly preferred over the PubMed-only default. Look for a `paper-search`-style server exposing tools like `search_papers`, `search_openalex`, `search_semantic`, `search_crossref`, `download_with_fallback`. This covers 25+ sources (OpenAlex, Semantic Scholar, Crossref, PubMed, Europe PMC, bioRxiv/medRxiv, CORE, …) — essential when the wiki spans biomedical *and* social-science literatures (most academic wikis do).
- **PubMed MCP server** — biomedical only; fine as a fallback if no multi-source MCP is present. Tools named `mcp__*search_articles*`, `mcp__*get_article_metadata*`, etc.
- **PsycINFO / Scopus / Web of Science** — rarely MCP-accessible; usually require institutional access via WebFetch.
- **Google Scholar** — no API; users may need to manually retrieve and paste citations or use a clipper.
- **Obsidian Web Clipper** (browser extension) — the user retrieves papers by clipping; you don't directly control this, but you'll work with the clipped Markdown files (they land in `~/Downloads`; the `retrieve-ui` moves them into `raw/txt/`).
- **PDF reading** — built-in PDF read tool for direct paper analysis when Web Clipper isn't an option.
- **Identified API access** — check `WIKI_CONTACT_EMAIL` and `SEMANTIC_SCHOLAR_API_KEY` are set (§7, *Identified API access*), and smoke-test a **search** call, not a DOI lookup: `python3 scripts/search-openalex.py --query 'test' --count-only`. Anonymous single-record fetches keep working long after search is being shed, so a DOI test is not evidence that search works. If the email is missing, fix it now — this is the most common cause of a search phase collapsing later.

Tell the user briefly what you found, what fallbacks you'll use for missing tools, and ask whether to proceed.

### Recommended search MCP setup

If no multi-source MCP is installed, point the user at **`paper-search-mcp`** (openags/paper-search-mcp on GitHub) — open-source and locally run. Install recipe:

```bash
brew install uv
git clone https://github.com/openags/paper-search-mcp ~/_tools/paper-search-mcp
cd ~/_tools/paper-search-mcp && uv sync
claude mcp add paper-search --scope user -- \
  uv run --directory ~/_tools/paper-search-mcp -m paper_search_mcp.server
```

(`--scope user` surfaces the tools in every project; use project scope to isolate them.)

**MCP security hierarchy** — prefer open-source, locally-run servers over hosted black boxes:
1. Org-maintained, popular, open-source, locally-run (e.g. openags/paper-search-mcp) — safest.
2. Individual-maintained open-source, locally-run — moderate.
3. Closed-source, third-party-hosted — highest risk (query-metadata leakage, no audit, vendor lock-in).

**Unpaywall email (recovers many "paywalled" OA papers):**
- There is **no real registration** — Unpaywall's "API key" is *any valid email* passed as the `email` query param. Set the env var to a **bare email**, not a URL: `export PAPER_SEARCH_MCP_UNPAYWALL_EMAIL="you@example.com"`.
- **Restart Claude after setting it** — the MCP server reads the env var only at process start.
- **Verify independently** before trusting it:
  ```bash
  curl -s "https://api.unpaywall.org/v2/<DOI>?email=<EMAIL>" | \
    python3 -c "import sys,json;d=json.load(sys.stdin);print(d['is_oa'], (d.get('best_oa_location') or {}).get('url_for_pdf'))"
  ```
- A working email still doesn't guarantee retrieval. Distinguish **bot-blocked-OA** (`is_oa: true` but the PDF sits behind publisher bot-protection like MDPI/Akamai → needs a real browser / Web Clipper) from **genuinely-not-OA** (`is_oa: false` → institutional/library access). Record the *reason* in `to-clip.md`, not just a "manual" flag.

**Sci-Hub: default OFF** (`use_scihub=false` on every download). Legal ambiguity in many jurisdictions (incl. Canada), and university IT may flag the traffic. Make the recommendation explicit but leave the choice to the user.

---

## 5. Project initialization

Confirm the project folder location with the user (default: the current working directory). Then:

### Folder structure

If the template was cloned, this already exists. If not, create it:

```
<project-root>/                     # ←─ THIS is the Obsidian vault root
├── README.md                       # template / project overview
├── CLAUDE.md                       # project operating manual; you write this in Section 6
├── LICENSE
├── llm-wiki-bootstrap.md           # this prompt
├── scripts/                        # shipped tooling (see "Scripts" below)
│   ├── wikilib.py                  # shared module: frontmatter parser, DOI/CrossRef, manifest
│   ├── qa.sh                     # SINGLE LINT ENTRY POINT — exits non-zero on errors
│   ├── source-intake.py            # finalize source text in raw/txt/ (rename + manifest); no Clippings/ staging
│   ├── fetch-fulltext.py           # Unpaywall OA-PDF retrieval → raw/pdf/ (classified status rows)
│   ├── check-fulltext.py           # flag thin/abstract-only clips (re-clip TODO; informational)
│   ├── build-refman.py             # (re)build refman/references.bib from source-page DOIs
│   ├── wiki-stats.py               # enforcing structural QA + counts + stub backlog
│   ├── add-source-links.py         # backfill Source-file back-links (--check for QA)
│   ├── fix-clipping-authors.py     # fallback author repair (usually unneeded)
│   ├── text-intake.py              # OPTIONAL (non-stdlib): PMC-XML / HTML / PDF → clean markdown
│   └── add-html.sh                 # optional: install the Quartz HTML layer (see §10)
├── retrieve-ui/                    # local UI: match ~/Downloads clips to screened survivors → raw/txt/
├── refman/                         # reference-manager database (derived, for scientific writing)
│   └── references.bib              # GENERATED by build-refman.py — never hand-edited
├── raw/                            # verbatim source material + indexes
│   ├── pdf/                        # user drops PDFs here
│   ├── txt/                        # markdown clippings of papers (one per file)
│   ├── html/                       # raw "Save Page As" HTML (archival only — re-clip to ingest)
│   ├── xml/                        # JATS/other XML full text
│   ├── epub/                       # book chapters / epub items
│   ├── search-rounds/              # ephemeral memos: search plans, per-round triage, bibliographies
│   ├── manifest.jsonl              # append-only ingest record — the SOURCE OF TRUTH
│   ├── manifest.md                 # GENERATED view of manifest.jsonl — never hand-edited
│   └── to-clip.md                  # working ingest queue (step-tracker layout — see §8)
└── wiki/                           # the curated wiki pages
    ├── index.md                    # overview of all pages (lean current-state header)
    ├── log.md                      # chronological record of ingests, queries, QA
    ├── overview.md                 # human-facing current-state summary
    ├── sources/                    # one MD per paper
    ├── methods/                    # one MD per named method/tool/test/questionnaire
    ├── concepts/                   # one MD per cross-cutting concept
    └── syntheses/                  # one MD per cross-paper analysis
```

**The Obsidian vault root is the project root.** That keeps `raw/` and `wiki/` both inside the vault, so the `Source file:` back-links on source pages (§6, `../../raw/txt/…`) resolve natively in Obsidian. The Obsidian Web Clipper downloads `.md` to `~/Downloads` (not a vault sub-folder); the `retrieve-ui` moves matched clips into `raw/txt/`, so there is no `Clippings/` staging folder in the vault.

**Keep the root clean.** Only key files sit loose at the project root — `README.md`, `CLAUDE.md`, `LICENSE`, `llm-wiki-bootstrap.md`. Everything else belongs in a root-level folder (`raw/`, `wiki/`, `scripts/`, `retrieve-ui/`). Don't scatter working files at the root.

If `.gitkeep` files are present in empty folders (from the template), leave them in place until you have content to put there; then delete the `.gitkeep` as you add the first real file.

**Where things live.** Search-phase memos (`literature-search-plan.md`, `search-results-round1.md`, `source-references.md`, dated bibliographies) are neither verbatim source nor durable wiki pages — they go in `raw/search-rounds/`. The rest of `raw/` holds verbatim source material; `wiki/` holds only durable pages. `manifest.md` and `to-clip.md` stay at the top of `raw/` because they index the raw material.

### Obsidian vault setup (one-time, if the user clips papers)

The HTML-clip-first source-intake path (§8) pays off only if clipping is friction-free:
1. Launch Obsidian → `File → Open Vault` → select the **project root** as the vault.
2. Set the Obsidian Web Clipper to download `.md` to **`~/Downloads`** (the system Downloads folder, not a personal sub-folder). The `retrieve-ui` watches `~/Downloads` and moves matched clips into `raw/txt/`.
3. Thereafter the user clips papers in the browser; the markdown lands in `~/Downloads`; the `retrieve-ui` moves a clip whose DOI matches a screened survivor straight into `raw/txt/<stem>.md` and `scripts/source-intake.py` finalizes it (rename if needed + manifest row, §8). There is **no `Clippings/` staging folder**.

### Scripts

The template ships `scripts/` (stdlib-only Python, no PyYAML; all scripts share `wikilib.py` for frontmatter/DOI/manifest handling, so they can't drift apart in how they read the same files). Confirm they're present; they're the default source-intake/maintenance tooling referenced in §8. `source-intake.py` is the keystone source-intake step — it finalizes clipped or downloaded source text in place in `raw/txt/` (rename if needed + manifest row; the `retrieve-ui` runs it automatically, or run it `--dry-run` to preview a manual folder); note it **rejects body-scanned DOIs that don't title-match on CrossRef** (a body DOI can belong to a *cited* paper — fix by adding an explicit `doi:` line to the clip). `build-refman.py` rebuilds the reference database (below) and **refuses to write if two pages claim the same citekey**. `scripts/qa.sh` is the single QA entry point: it runs the enforcing structural QA (`wiki-stats.py`) plus `selfcheck.py`, and **exits non-zero on errors** — a failing QA pass blocks the end-of-batch checklist. The scripts expect the layout above; run them from the project root.

**The verification floor ships too, as of 2026-08-01** — `verify-page.py`, `reconcile-page.py`, `heal-page.py`, `verify-method.py`, driven by one command, `scripts/floor.sh`. Read `docs/page-building.md` before running or changing any of it. Alongside them sit three guardrails that exist because this toolchain is operated by an assistant rather than by someone who remembers last week: `status.py` (the corpus ledger — **run it at the start of every session**), `preflight.py` (refuses to start the floor unless the interpreter, keys and verifier model actually work), and `selfcheck.py` (fails QA when the operating documents stop describing the code that exists). The governing principle when extending any of this: **prefer adding a check that fails to adding a paragraph that instructs.**

> **"Source intake" vs "ingest."** *Source intake* (this section) = getting the raw paper text/PDF onto disk in `raw/`. *Ingest* (§6) = the later step where the LLM reads a source text and drafts/updates wiki pages. Keep the words distinct; "ingest" elsewhere in this prompt always means page-building.

### Source quality and network access (read before any retrieval run)

**The ingest artifact is always `raw/txt/<stem>.md`.** A PDF is a reference archive, never the thing pages are built from — the verification floor reads `raw/txt/`. Prefer, in order: (1) **the author's own source text** (`.tex`/`.docx`/`.md`) when it is obtainable, e.g. for the user's own manuscripts — `pandoc -f latex -t gfm --wrap=none` beats any PDF extraction, with no column/ligature/hyphenation damage and anchors matching what the author wrote; (2) **JATS XML** from PMC/Europe PMC → pandoc; (3) **publisher HTML** → trafilatura; (4) **PDF** → marker, last resort and the only tier that can silently mangle numbers. **Never ask the user for a PDF when source text exists.**

**Confirm institutional network access before retrieving.** Set `WIKI_INSTITUTIONAL_NETS` in `.env` to your institution's IP netblocks (comma-separated CIDRs, e.g. `129.173.0.0/16`); `fetch-fulltext.py` checks local interface addresses against it and refuses to run without a match unless `--off-network-ok` is passed. Detect by **egress IP, not by VPN client** — an earlier version asked the OS which VPNs were connected and reported none while a Cisco/GlobalProtect tunnel was plainly up, blocking legitimate work. Ask the user to connect their institutional VPN or confirm they are on campus first. Open-access routes work from anywhere, but publisher-hosted subscription content resolves by institutional IP — so a `not-oa` result obtained off-network is **not evidence the paper is unavailable**, only that this connection could not see it. Re-run off-network failures on-VPN before reporting anything as blocked or asking for a manual copy.

### Reference database (`refman/`)

A core output of the wiki, because the wiki exists to support scientific **writing**: `refman/references.bib` is a BibTeX database with one entry per ingested paper, so you can `\cite{}` straight from the literature you've curated. It is a **derived, living artifact** — `scripts/build-refman.py` *rebuilds* it from the `doi:` frontmatter of every `wiki/sources/` page; it is never hand-edited. (One database in one format: BibTeX imports natively into Zotero, Mendeley, Papers, and EndNote, so a parallel `.ris` isn't maintained — a `--ris` emitter can be added later if needed, derived from the same set.)

This completes the **source-of-truth chain**: a manuscript citation `\cite{citekey}` → the source page (`citekey:` frontmatter) → its DOI → the raw file. Conventions:
- **Citekey style** is Better-BibTeX-like — first-author surname + year + first significant title word, lowercased (e.g. `mimeau2018reading`), with `a`/`b`/`c` disambiguation on collision.
- Each source page carries a **`citekey:` frontmatter field** (authoritative — `build-refman.py` reuses it verbatim, so you can override a key your manuscript already uses).
- **Entries are retrieved, not fabricated**: `build-refman.py` pulls publisher-clean BibTeX from CrossRef by DOI; DOI-less items (book chapters, gray literature) get a minimal entry built from frontmatter.
- **Rebuild it as the last step of every ingest batch** (alongside the index/log refresh — see §8), so the `.bib` never lags the wiki.

### Generate the project CLAUDE.md

Write `CLAUDE.md` using Section 6 as a template, parameterized to the user's intake answers (especially their topic, goals, and audience).

**It must open with the session-start ritual and the guardrail table** (§6 shows the wording). A generated `CLAUDE.md` that describes the workflow but never tells a future session to check the repository's actual state is how a wiki ends up with pages whose recorded status and real status silently disagree.

### Initial skeleton files

Create skeletons for `index.md`, `log.md`, `overview.md`, `manifest.md` with appropriate headers + placeholder text indicating "populated by the bootstrap during first ingest."

Also create **`wiki/attributions.md`** — the data-source credit list required by several search APIs (§7, *Data licensing*), linked from `index.md`. Seed it with the sources the project will actually query and append to it the first time a new API is used:

```markdown
# Data sources and attribution

Bibliographic data in this wiki was retrieved from the sources below. Entries
marked **required** carry an attribution obligation under the provider's terms.

- **OpenAlex** (CC0) — search, metadata, abstracts, citation graph.
- **Crossref** — DOI metadata and verification.
- **Semantic Scholar** — search and citation graph. *Required:* this work uses
  data from the Semantic Scholar Open Data Platform (Semantic Scholar, AI2).
- **Scopus (Elsevier)** — documentable search totals; DOIs and minimal metadata only.
- **Unpaywall** (CC0) — open-access location lookup.
```

### Capture decisions to memory (if the harness has persistent memory)

So future sessions don't re-litigate settled questions, write to persistent memory during/after intake:
- **User role and expertise level.**
- **Project goals + the anchor/seed paper(s)** and the resolved scope decisions (which papers count, age range, language/population scope).
- **Generalizable feedback** the user gives — lead with the *rule*, then a `Why:` line (the incident that triggered it) and a `How to apply:` line (when it kicks in). The rule generalizes; the bare incident doesn't.

Two hygiene rules: **correct-when-wrong, don't accumulate** — when a memory turns out wrong, edit/rewrite it rather than adding a contradictory "actually…" note; and don't store what the repo already records (page structure, DOIs, git history) — store the non-obvious *intent* behind a decision.

---

## 6. The project CLAUDE.md template

When you write `CLAUDE.md`, use this structure. Adapt the details to the user's specific project.

````markdown
# <Topic short name> — wiki schema and operating instructions

## Start every session by running this

```bash
python3 scripts/status.py
```

It prints the real ledger — pages, where each sits on the verification ladder, what the floor has actually done, and every place those disagree. **Start from what it reports, not from what this file says.** This document describes intent and cannot notice when it has gone stale; `status.py` reads the repository.

| Command | Kind | Answers |
|---|---|---|
| `python3 scripts/status.py` | report | What state is the wiki in? What next? |
| `scripts/qa.sh` | **gate** (exits non-zero) | Does the wiki satisfy its own schema and its own ledger? |
| `python3 scripts/selfcheck.py` | **gate** (inside `qa.sh`) | Do the operating documents still describe the code that exists? |
| `python3 scripts/preflight.py --ping <model>` | **gate** (inside `floor.sh`) | Can the floor actually run — interpreter, keys, model? |

Run the verification floor with `scripts/floor.sh <stem>` (or `--all`); see `docs/page-building.md`. Do not hand-assemble the underlying calls.

## Project overview

**Topic**: <intake Q1>
**Problem**: <intake Q2>
**Audience**: <intake Q6>
**Goals**: <intake Q7, as bullets>
**Deliverables**: <intake Q8>
**Pace**: <intake Q9>

## Layout

`raw/` holds the source material (PDFs, MD clippings, manifests).
`wiki/` holds the structured wiki pages.

Source-of-truth rule: every wiki source page corresponds to exactly one paper in `raw/txt/`. Method, concept, and synthesis pages are derivative — they reference source pages. The chain extends to the reference database: `\cite{citekey}` (in a manuscript) → source page (`citekey:` frontmatter) → `doi:` → raw file. `refman/references.bib` is rebuilt from these DOIs by `build-refman.py` (see §5) — never hand-edited.

## Page types

### Source pages — `wiki/sources/YYYY-FirstAuthor-Journal.md`

Filename convention: `<year>-<first-author-last-name>-<journal-iso-abbrev>.md`. Use `_` (underscore) within compound names (e.g., `2018-Gabard_Durnam-Front_Neurosci.md`).

Required frontmatter:
```yaml
---
type: source
year: YYYY
first_author: Smith
journal: J Example
doi: 10.xxxx/yyyy
citekey: smithYYYYkeyword       # Better-BibTeX style; feeds refman/references.bib (see §5)
source_md: <filename in raw/txt/>
introduces:
  - "[[method-or-concept-page]]"  # may be empty list
related_methods: []
related_concepts: []
tags: []
ingested_by: <model id, e.g. claude-sonnet-4-6>   # who wrote this page
bootstrap_version: v0.4.0       # protocol version in force at ingest
verification: none              # none | second-pass | audited
verified_by: ""                 # "<model-id> <YYYY-MM-DD>" — the CROSS-VENDOR model that re-extracted
human_signoff: ""               # OPTIONAL — "<initials> <YYYY-MM-DD>"; not a verification rung, see §6
date_added: YYYY-MM-DD
date_modified: YYYY-MM-DD
---
```

The provenance fields are the substrate of the verification ladder: `verification:` starts at `none`, becomes `second-pass` when the cross-vendor load-bearing-field diff comes back clean (Ingest workflow), and `audited` when the fidelity audit samples the page — with `verified_by:` naming the model that checked it at each step. There is no human rung. They make tier-targeted re-audits possible forever after ("re-check everything a small model ingested under v0.2 protocols").

Required sections (in order):
- `# <Full title of the paper>`
- `**One-liner.**` — the paper's distinctive contribution in 1–2 sentences. Cross-references in the one-liner show how this paper connects to the rest of the wiki. **Scope every superlative precisely at write time.** "The only / first / closest X" is a time-bomb: a later ingest silently falsifies it. Write "the only *spoken-word* N400 study," not "the only N400 study" — and re-audit superlatives after each ingest wave (deep content QA, below).
- `**Source file:**` — a clickable relative link to the raw source, immediately after the one-liner, so any claim is one click from its source. Wrap the URL in **angle brackets** so filenames with spaces stay valid: `**Source file:** [raw/txt/2018-Mimeau-SciStudRead.md](<../../raw/txt/2018-Mimeau-SciStudRead.md>)`. Link both the `.md` and `.pdf` (`·`-separated) when both exist. `scripts/add-source-links.py` backfills this from frontmatter; the QA pass flags any source page missing it.
- `## Contribution in context` — what the paper adds; how it sits relative to predecessors and contemporaries.
- `## Methods` — datasets, procedures, statistical approaches, instruments. **Anchor any parameter a study design might be built on** (stimulus timing, scoring rules, inclusion criteria) the same way as Key-results statistics below — experimental-design support is a primary use case, and a misextracted parameter propagates into a flawed study.
- `## Datasets` — populations, sample sizes, recording specs (or whatever is discipline-appropriate).
- `## Key results` — headline findings + the numbers that matter, **each anchored to a verbatim quote**. Every statistic-bearing claim (Ns, p-values, effect sizes, percentages, group sizes) is immediately followed by a blockquote anchor — the paper's own words, copied verbatim from the raw source:

  ```markdown
  - Children with dyslexia showed a reduced N170 effect (d = 0.62, N = 48).
    > "the print-tuning effect was significantly reduced in the dyslexic group
    > (d = 0.62; n = 48 per group)"
  ```

  Numbers you computed yourself (e.g. a percentage derived from a table) carry `<!--derived: from Table 2-->` instead of a quote; a rare legitimately-unanchorable line carries `<!--no-anchor: reason-->`. **The structural QA treats an unanchored statistic in Key results as an ERROR** — this is what makes every downstream check (fidelity audit, adversarial read, synthesis verification) a grep instead of a re-read.

  **Anchor hard rules** (a wrong anchor is worse than none — it *looks* checked):
  - **Copy from the raw source, not your draft.** The quote is a verbatim span lifted from the paper's text; never paraphrase a claim and then quote your own wording back.
  - **The quote must contain the claim's own value.** A same-topic sentence that doesn't state *this* number is the wrong anchor — the number in the bullet has to appear inside the blockquote.
  - **One contiguous span per claim.** Don't stitch fragments from different sentences or paragraphs; use `[…]` only to elide *within* a single contiguous passage.
  - **Split over-bundled bullets.** If a bullet carries two load-bearing numbers, split it so each value sits under a quote that contains it.
  - **Locators are optional and best-effort.** The verbatim quote *is* the anchor (it's greppable with Cmd-F). A page/section pointer may be added but is not required — printed-vs-physical page numbers drift by 1–2, so don't manufacture one.
- `## Limitations` — what the paper acknowledges + what you notice.
- `## Pages updated by this ingest` — list of method/concept pages created or modified.
- `## Cross-references` — explicit list of related wiki pages, organized by relationship type.

**Reviews are source pages too — but sub-type them, because the wrong template drops a review's substance.** A review paper still gets a `wiki/sources/` page; add a `review_type:` frontmatter field (review pages only) and swap the body sections to match. Two families — the established *aggregative vs. configurative* synthesis distinction (Gough, Oliver & Thomas 2012; SALSA typology, Grant & Booth 2009):

- **`review_type: systematic`** (aggregative — *describes a search*). Systematic / scoping / meta-analytic reviews. Keep the aggregative sections: a **`## Search & selection`** section (databases, terms, inclusion/exclusion, and the **record counts at each stage** — PRISMA 2020 / PRISMA-ScR), plus a **`## Pooled / charted evidence`** section (meta-analytic estimates, I², charted counts).
- **`review_type: narrative`** (configurative — *no formal search*). Narrative / tutorial / survey / perspective reviews. Use a SANRA-style backbone (Baethge et al. 2019) that captures what these reviews actually contain: **`## Purpose & central thesis`**; **`## Conceptual map`** (how the field is organized — taxonomy/dimensions/families); **`## Background, mechanisms & key concepts`** (the didactic core — definitions, mechanisms, safety caveats: the part an aggregative template silently drops); **`## Key claims + supporting evidence`**; **`## Comparisons & the authors' synthesized position`**; **`## Limitations / open questions / future`**.

Route in two stages, and **scan the whole document.** A cheap classifier decides empirical / methods / review from the paper's head. For anything typed *review*, decide systematic-vs-narrative by a **deterministic whole-document scan for a described search apparatus** (databases + inclusion/exclusion + search terms + stage counts) — *not* a head-only look: the search-methods section sits past the intro, so head-only routing misfiles genuine systematic reviews as narrative.

**Absence ≠ inference (hard rule, and not only for reviews).** If a review states no formal objectives or no search method, record **"not stated"** — do **not** reconstruct objectives from the abstract/conclusion/future-work, and never present an end-of-paper open-questions list as the authors' stated aims. Objectives fabricated by back-fill are a template failure, not a finding. (SANRA treats aims/search as legitimately often-absent in narrative reviews, not as gaps.)

### Method pages — `wiki/methods/<short-name>.md`

Filename: short kebab-case name (e.g., `ica-infomax.md`, `cohort-study-design.md`).

**Method scope is broad.** A "method" page is warranted for any named, reusable procedure or instrument: analysis pipelines and algorithms, experimental paradigms, behavioral tasks, **and standardized tests / questionnaires / scales** (e.g. TOWRE-2, CTOPP-2, WASI, a named clinical battery). Documenting the instruments a host study actually used is high-value and reusable — each such page cites the test manual and lists which source pages employ it.

Required frontmatter (adapt fields to discipline):
```yaml
---
type: method
canonical_name: <Display name>
introduced_in:
  - "[[YYYY-FirstAuthor-Journal]]"
year_introduced: YYYY
architecture: <one-line description>
populations:
  - <which populations this method has been validated on>
extends: []
extended_by: []
related_methods: []
implementation: <link to code/tool if applicable>
tags: []
date_added: YYYY-MM-DD
date_modified: YYYY-MM-DD
---
```

Sections: `# Name` + one-liner; `## What it does`; `## Inputs / features`; `## Algorithm`; `## Training data` (if applicable); `## Reported performance`; `## Implementation / availability`; `## Known limitations`; `## Cross-references`.

### Concept pages — `wiki/concepts/<concept-name>.md`

Filename: short descriptive name (e.g., `ic-class-eye.md`, `replication-crisis.md`, `executive-function.md`).

Sections vary by concept type. Typical structure: definition + features + canonical references + cross-references to source/method pages.

### Synthesis pages — `wiki/syntheses/<question-slug>.md`

Created when the user asks a cross-paper question that produces a keepable answer. Each synthesis cites the source pages it draws from, identifies open questions, and is dated. The synthesis is mutable — refresh when new ingests change the answer.

Required frontmatter:
```yaml
---
type: synthesis
question: <the question this page answers>
regime: convenience | defensible    # which search regime produced the underlying corpus (§7)
based_on:
  - "[[YYYY-FirstAuthor-Journal]]"  # rebuilt at every refresh
confidence: <derived — see below>
verified_by: ""                     # required field; fill when the cross-vendor floor passes
human_signoff: ""                   # optional — a human sign-off is no longer a required gate
date_added: YYYY-MM-DD
date_modified: YYYY-MM-DD
---
```

Required elements (the structural QA enforces the first two):
- **`**Coverage.**` line** near the top: what the answer rests on and what it doesn't — "Based on N of the ~M papers triaged as relevant; regime: convenience (non-systematic search); not consulted: …". A synthesis that doesn't disclose its coverage reads as more complete than it is.
- **`## Disagreements and contested points` section** — always present, even when its content is "none found among ingested sources (note: the corpus may under-sample contrarian work)". The schema must not flatten conflict into consensus.
- **Derived confidence**: `confidence:` is computed from countable structure — number of independent supporting source pages, presence of contradicting pages, and the regime label — never self-reported intuition. State the basis inline (e.g. `confidence: moderate — 6 supporting sources, 1 partial contradiction, convenience regime`).
- **Claim support**: every substantive claim cites the `[[page]]` it comes from. If a claim comes from general/training knowledge instead of the wiki, **mark it explicitly** (`[general knowledge — not wiki-sourced]`) — unmarked blending is the contamination failure mode the deep QA hunts (§ QA workflow).

## Wikilink convention

Use `[[page-name]]` for cross-references. The page name is the filename without `.md`. Wikilinks work both in plain Markdown (as text) and in Obsidian/equivalent viewers (as live links).

YAML frontmatter wikilinks: wrap in quotes when in YAML list syntax (`- "[[page-name]]"`).

Empty arrays: use `[]` rather than omitting the field, so frontmatter remains consistent across pages.

## index.md

Auto-maintained overview of all wiki pages. Organize:
- Sources: grouped by year (chronological).
- Methods: grouped by family (algorithms, scales, pipelines — discipline-dependent).
- Concepts: grouped by domain.
- Syntheses: grouped by question topic.

Each entry has a 1-sentence summary so the index is browseable.

**Keep the index's "current counts" header to a single lean current-state line** (e.g. "67 sources · 23 methods · 29 concepts · 2 syntheses; batch H in progress"). Per-round detail and history belong in `log.md`, never accreted into the header (see Living vs snapshot artifacts).

## log.md

Chronological record of every ingest, query, QA pass, and major decision. Each entry: date + activity type + brief description + pages affected.

The log is the project's audit trail. When you ingest paper X, you write a log entry that future-you (or another LLM session) can use to reconstruct what was done and why.

## overview.md

Human-facing "current state of the wiki" summary. Periodically refreshed; tells the reader what shape the wiki has taken — dominant threads, emerging controversies, what's missing.

## Style conventions

- **Never claim more than the corpus supports.** With *n* sources ingested, the wiki may not assert what "every study", "the literature", or "the field" does. Say what the ingested sources say, attribute a generalisation to the source that made it, or declare `<!--scope: ...-->` once a synthesis page with an explicit coverage statement supports it. `scripts/scope-check.py` enforces this; `qa.sh` gates on it. It cannot see chat responses or grant prose, so the discipline has to cover those.

- **Locate a lab by university, never by city.** When a source/synthesis page names a paper's authors or lab, give the **university of the last (senior) author** ("University of Alberta," not "Edmonton"; "Western University," not "London, ON"). City names are ambiguous lab identifiers — one city can host several labs. Edge case: on highly collaborative papers the senior author may sit at a different institution than the data-collection lab — name the lab a reader expects, using judgment. Genuine sample-site/program descriptors that name the population (e.g. "Toronto Early French Immersion") describe the *data*, not the authors, and may stay.
- **Verify the author list before calling a paper a "lab-X" or self-citation paper.** Provenance claims propagate; confirm them.
- **Tag any cross-paper identity claim as a hypothesis until confirmed.** "Published version of an under-review citation," "same cohort/sample as," "same dataset" — mark `[HYPOTHESIS — verify]` at the point of origin and do **not** carry it unhedged into a one-liner or header. These propagate into the index and syntheses, where correcting them later touches many files. Verify by comparing substantive content (N, methods, key findings) or by asking the author.

## Verification principles

Two rules shape every checking activity in this wiki:

1. **The writer never checks its own work.** Verification value comes from independence. The decorrelation ladder, strongest first: a **different model family** > a **different Claude tier** (e.g. Opus checking Sonnet's ingest) > a **fresh-context agent of the same model** that reads only the raw source, not the draft. Same-family checks share priors and can miss plausible-but-wrong readings — real but *partial* decorrelation; don't describe it to the user as independent verification.
2. **Accuracy is a measured property, not an assumption.** The fidelity audit (see QA workflow) keeps a running extraction-error rate. Until a wave has been sampled, treat its pages as unverified — and say so when a synthesis leans on them.
3. **Allocate effort by objective signal, not by guessed importance.** "How important is this page" depends on what you later *do* with it, which isn't knowable at ingest — so it never gates verification. Every page gets the same automated *floor*; heavier checks escalate only where the floor is *measurably* uncertain; and a human sign-off is triggered by *use* (whoever relies on a page verifies it), not by a pre-assigned label (see Verification levels).

## Verification levels (RAISE alignment)

This project follows the RAISE guidance (Responsible use of AI in Evidence Synthesis — see `reference/README.md`): AI does the labor, humans own the claims. Verification effort and human attention are both allocated by **objective triggers**, never by a guess about how "important" a paper is — importance depends on what you later *do* with a page, which isn't knowable at ingest.

**Automated verification: a floor for every page, escalation only where the floor is uncertain.**
- **Floor (every source page):** structural QA + an independent second-pass re-extraction (Load-bearing-field verification, below). Agreements pass; disagreements are reconciled against the source through the quote anchors — corrected, or *flagged* when the source can't resolve them.
- **Escalation (only flagged pages):** a page the floor could not resolve (an unreconciled disagreement, or low cross-model agreement) escalates to a heavier check — an **adversarial reader** (a decorrelated agent told solely to find page-vs-source discrepancies, the anchors as its checklist) and/or a human. The trigger is *measured uncertainty*, not importance. (A human may also *manually* flag any page for extra scrutiny — an option, not a required gate.)

**Decorrelation is by VENDOR (v0.4.1).** The second reader must come from a different vendor than the writer — different training data, different failure modes. A fresh-context agent from the same model family is **not** a valid second pass: it shares the writer's blind spots, which is precisely what decorrelation exists to break. Record the checker in `verified_by: "<model-id> <YYYY-MM-DD>"`; `wiki-stats.py` errors if a page claims `second-pass`/`audited` with an empty `verified_by`, or if `verified_by` shares a vendor with `ingested_by`. Reference implementation **ships with this template as of 2026-08-01**: `scripts/verify-page.py`, `scripts/reconcile-page.py`, `scripts/heal-page.py`, `scripts/verify-method.py`, driven by `scripts/floor.sh`, with the methodology in `docs/page-building.md`. It previously did not, which is why downstream projects kept rebuilding it; `scripts/selfcheck.py` now fails QA if this document names tooling the template does not actually contain.

**Human sign-off is OPTIONAL and is not a verification rung.** Earlier versions made it a required gate triggered by use; it is now available but never required, and the ladder has no `human-verified` value. <!--selfcheck: ok --> A project that wants a human record may still set `human_signoff: "<initials> <YYYY-MM-DD>"` plus a `log.md` line — but the *verification floor is the cross-vendor AI pass*, and a page must not be treated as unreliable merely because no person has read it. Note that citing a page in a manuscript or grant remains ordinary authorship responsibility, which is a claim about the submitted document, not a wiki-protocol step.

**Three human touchpoints, each with an objective trigger:**

| Touchpoint | Trigger | What it does |
|---|---|---|
| Sampled fidelity audit | a random sample, every ingest wave | tracks the running extraction-error rate (QA workflow) |
| Uncertainty-flag review | the floor flagged a claim/page it couldn't resolve | a human resolves what the automated layer couldn't |
| Use-time sign-off | someone cites or builds on a page | the user verifies the claims they rely on |

Output-type specifics layer on top: **method/concept pages** get structural QA, sampled with their wave; **synthesis pages** add a citation-support check plus coverage/disagreements disclosure and a **named sign-off at creation** (a synthesis is itself a high-consequence *use* of its source pages, so it is signed by default); **manuscript/grant text** carries all of the above on its inputs plus the author's claim-by-claim verification and the AI-use disclosure below.

**A signature means the human actually checked.** Sign-off stays meaningful precisely because it is *not* required on every page — a named signature on everything at scale produces rubber-stamping, which is worse than no signature because it launders machine output with human credibility.

**The unavoidable residual.** The floor misses *correlated* errors — both models share the same misreading, so nothing flags. Reduce them with more *diverse* models (a different provider, not the same model twice); the sampled audit measures the residual rate; use-time sign-off catches them on pages actually relied on. The residual is a **measured, accepted** rate, not zero.

### AI-use disclosure boilerplate (manuscripts)

Journals increasingly require disclosure of AI assistance; adapt this to the journal's format (methods or acknowledgements) and fill the placeholders honestly:

> Portions of the literature review were prepared with the assistance of a large language model (\<model\>, Anthropic) operating within a structured literature-wiki workflow. Literature screening was LLM-assisted, with [all / N%] of screening decisions reviewed by the authors. Extracted claims carry verbatim quote anchors to their sources and were checked by independent second-pass extraction, with sampled human audits (extraction error rate tracked and available on request). All claims and citations in the submitted text were verified by the authors against the original sources; the authors take full responsibility for the content.

## Living vs snapshot artifacts

Every artifact is one of two kinds, and they are maintained oppositely:
- **Living** (re-derived from current state, rebuilt not appended): `index.md` header, `overview.md`, `to-clip.md`, synthesis pages, `refman/references.bib`, `raw/manifest.md` (a generated view — rebuilt from the JSONL by the scripts, never hand-edited). Keep them lean and current.
- **Snapshot** (append-only history, frozen once written): `log.md`, `raw/manifest.jsonl`, a search-round triage file.

**Never append history to a living artifact.** The two scaling failures this prevents: the `index.md` "current counts" header accreting contradictory parentheticals round after round, and per-round notes piling into `to-clip.md` until the actionable item is unfindable. State lives in trackers/headers; history lives in logs/manifests.

## Data sources and licensing

Search APIs differ in whether retrieved data may be **kept**, and that constrains what is written to disk:

- **Cache from the permissive sources, cite from the restricted ones.** OpenAlex, Crossref, and Unpaywall are CC0/open — store freely. Scopus and Semantic Scholar are **discovery only**: keep the DOI, title, year, venue, and hit provenance, then **re-source the abstract from OpenAlex/Crossref** before writing. Never commit a Scopus or S2 abstract.
- **The risk zone is `raw/search-rounds/*.jsonl`,** not `wiki/` — wiki pages are original synthesis with short quoted anchors. Candidate dumps are where whole abstracts accumulate.
- **`wiki/attributions.md` is maintained, not decorative** — append a source the first time it is queried. Semantic Scholar attribution is contractually required on any published site and in manuscripts drawing on the wiki.
- **API keys stay in the gitignored `.env`** — never in this file, onboarding docs, or a shared drive. Disclosure is limited to people working on this project.

## Operations

### Ingest workflow (default: one paper at a time, with user review)

1. Stage the source in `raw/` (clipper-markdown in `raw/txt/` preferred; PDF in `raw/pdf/` — see §8 for the source-quality ranking and the post-download verification ritual).
2. Read the paper.
3. Identify the method/concept pages it introduces, extends, or references. Deferred `[[stub]]` links to not-yet-written pages are fine and expected.
4. Write the source page in `wiki/sources/` per the schema — including the `**Source file:**` back-link, the `doi:`/`citekey:` frontmatter, quote anchors on every Key-results statistic and design-relevant methods parameter, and precisely-scoped superlatives.
5. Update or create the referenced method/concept pages.

**Load-bearing-field verification (the floor, every ingest).** After drafting the source page, re-derive its load-bearing fields — Ns, effect directions, headline statistics, key methods parameters — in an independent second pass: a decorrelated agent (ideally a different provider; see Verification principles) that reads **only the raw source, never your draft**, and returns its own values. Then **diff** the two extractions field by field and **reconcile each disagreement against the source through the quote anchors** — go to the cited sentence and keep the value the paper actually supports (correcting the draft if it was wrong), or **flag** the claim when the source can't resolve it. Agreement is cheap reassurance (especially across providers); a disagreement is a free hallucination detector that points the check at the exact field. When the diff is clean or reconciled, set the page's `verification: second-pass`. **Escalate only the pages the floor couldn't resolve** — an unreconciled disagreement, or low cross-model agreement — to an **adversarial second reader** (a decorrelated agent told solely to find page-vs-source discrepancies, with the quote anchors as its checklist) and/or a human. Escalation is triggered by *measured uncertainty*, not by a guess about a page's importance; importance is handled at use-time (see Verification levels).

**After each batch (or every 3–5 papers), run this checklist — it is not optional:**
6. Update `raw/manifest.md` (snapshot: append the ingested rows).
7. Update `wiki/index.md` (lean header counts + new entries), append `wiki/log.md`, refresh `wiki/overview.md`.
8. Update `raw/to-clip.md` — mark the batch complete and promote the next action (step-tracker discipline, §8).
9. Rebuild the reference database: `python3 scripts/build-refman.py` (so `refman/references.bib` never lags the wiki). This run **doubles as the retraction sweep** (Crossref carries the Retraction Watch data): exit 3 means a retracted source was found and its entry withheld — mark that source page (`retracted: true` frontmatter + a warning banner under the one-liner), refresh syntheses citing it, and log it before proceeding.
10. Run `scripts/qa.sh` — it must exit clean. **QA errors block the batch**: fix them before presenting (warnings are fine to carry; mention them).
11. Present the new pages + updated index/log to the user for review before proceeding.

### Batch ingest workflow

For multi-paper batches, use the ingest-order optimization rules (§8) and pause for the checklist + user review after each batch. Self-contained, well-specified writes (a synthesis refresh, a DOI-verification sweep) can be delegated to subagents — see §8.

### Query workflow

**Default convention: in this repo a bare substantive question is a *wiki query*.** Consult `index.md` → the relevant pages → answer **grounded in them, with `[[page]]` citations**. Fall back to general/training knowledge or a fresh literature search only if the wiki genuinely lacks the answer — **and say so explicitly**. An explicit "search for new papers" cue triggers the research path (§7) instead. This prevents silently answering from fuzzy memory when a curated, cited answer exists.

1. Read the relevant source/method/concept pages.
2. Synthesize an answer, cited to `[[page]]`s. Anything drawn from general/training knowledge rather than the wiki is marked `[general knowledge — not wiki-sourced]` — in chat answers too, not just saved pages.
3. If the answer is keepable, write a synthesis page in `wiki/syntheses/` per the synthesis schema — `regime:` label, `**Coverage.**` line, `## Disagreements and contested points`, derived `confidence:` (see Page types; structural QA enforces the first two).
4. Log the query in `log.md`.

### QA workflow

Three distinct passes — run the structural QA constantly (cheap, scripted), the deep content QA after each major growth wave, and the fidelity audit after every ingest wave.

**Structural QA** (mechanical; `scripts/qa.sh` — the single entry point, **exits non-zero on errors**):
- ERRORS (block the batch): missing required frontmatter by page type; missing `**Source file:**` link; **duplicate citekeys**; **unanchored statistics in `## Key results`**; synthesis pages missing the `**Coverage.**` line or `## Disagreements` section.
- Warnings (expected during growth): broken/deferred wikilinks, orphans, case-mismatched wikilinks, DOI-less source pages.
- **Stub-promotion backlog**: count inbound references to each not-yet-written `[[target]]`; **promote a stub to a full page once it crosses ~3 inbound refs** (it's now load-bearing). High-traffic stubs can usually be authored from already-ingested anchors with no new literature.
- Orphan detection ignores links *from* hub pages (index/log/overview link everything by design), so an orphan flag is meaningful: no *content* page references it.

**Deep content QA** (a critical *read for substance*, not links — run after each major growth wave, e.g. every ~30 sources):
- Split the corpus into ~5 thematic clusters; dispatch **one subagent per cluster in parallel**, each told to **read its pages in full** (a fast excerpting "Explore" agent is the wrong tool — it misses cross-file conflicts) and return a structured issue list (`severity HIGH/MED/LOW · page(s) · quoted evidence · suggested fix`) and **make no edits**.
- The main thread then triages: **apply clear factual fixes directly; flag genuine judgment calls to the user** (don't unilaterally decide). Trust-but-verify any subagent output — grep for the risk phrases you warned against before accepting.
- Failure classes to hunt: **stale superlatives** ("only/first/closest" falsified by a later ingest), **cross-page numeric drift** (same paper, different N/year/effect direction), **cohort conflation** (assuming two papers share a sample), **overclaim vs source** (a page asserting more than its citation shows), and **ingest-time language left behind** ("to be ingested last," "not yet in wiki").
- **Citation-support check (syntheses):** for each claim–citation pair in every synthesis page, verify the cited `[[page]]` actually supports the claim, and flag any substantive claim with no citation and no `[general knowledge — not wiki-sourced]` marker. This is the check that catches **training-knowledge contamination** — the model blending what it "knows" into a synthesis while citing pages that don't contain it. Note the deep QA reads wiki pages only; page-vs-*paper* fidelity is the audit's job, below.

**Fidelity audit** (measured extraction accuracy — run on every ingest wave, before its pages are treated as reliable). *This human audit and its `validation/` tooling (`audit-ui`, `screen-ui`) are the **optional** defensible-regime layer; the only always-required QA is the structural floor, `scripts/qa.sh`. A convenience-regime wiki can skip the audit and leave pages at `verification: second-pass`.*
1. **Sample** max(3, ~15%) of the wave's new source pages, randomly.
2. A **decorrelated reader** (see Verification principles; never the agent that wrote the page) re-reads the **raw source** alongside the page and scores a four-point rubric: **numbers correct** (every anchored statistic matches the quote and the quote matches the paper) · **directions correct** (effects/conclusions point the way the paper says) · **scope correct** (claims no broader than the paper's; superlatives properly scoped) · **nothing fabricated** (no claim, citation, or quote without a counterpart in the source).
3. Record per-page PASS/FAIL with the specific discrepancies. **Append the result to `log.md`** (snapshot history); **update the current error rate in `overview.md`'s header** (living state), e.g. "fidelity: 2 errors / 14 pages audited across 3 waves". Flip each audited page's `verification:` to `audited` (recording the auditing model in `verified_by:`). There is no `human-verified` rung; <!--selfcheck: ok --> if a human happened to audit, record it in the optional `human_signoff:` field, which does not change the ladder.
4. **Escalate**: if any sampled page fails on numbers/direction/fabrication, audit **the entire wave** and report to the user before further ingest. A high error rate is a fact about the pipeline, not an embarrassment to bury — it's exactly what this protocol exists to surface.

### Synthesis-refresh discipline

Synthesis pages drift stale fastest because they integrate across many sources. Refresh them **after each ingest *wave*** (every batch is too often; never is too late):
- **Rebuild the `based_on:` frontmatter list** each refresh and bump `date_modified`.
- Keep an explicit **count** ("21 open questions") and reconcile it everywhere it's mirrored (overview/index) — counts mirrored in 2+ places will desync.
- When a new source *answers or reframes* an open question, **edit the question**, don't just append a new one.

## Markdown & YAML standards

- **Never hard-wrap paragraphs.** Write each prose paragraph and each list-item as one continuous line; let the editor/viewer soft-wrap. Hard line breaks inside a paragraph break when the text is pasted into web forms (OSF, journal portals, email). Headings, table rows, code fences, and blockquote lines are exempt — only prose and multi-line list-item text stay unwrapped.
- Use `---` fenced YAML at the top of every page.
- All list-valued fields use list syntax (one item per line); use `[]` for empty.
- Wikilinks in lists wrap in quotes: `- "[[page-name]]"`.
- Dates in `YYYY-MM-DD`.
- Title strings without surrounding quotes unless they contain special chars.

## Goal-specific guidance

For each goal selected during intake, add a short section here describing how the wiki should be biased to serve that goal. Examples (ordered by how demanding they are of extraction fidelity — design errors are the costliest, manuscript claims face the most expert scrutiny, and a student absorbs errors as foundations):

- **Experimental design**: Synthesis pages often take the form "what study would resolve controversy X?" with study-design specifics derived from the wiki. Methods parameters on the pages they draw from must be quote-anchored — a misextracted parameter here becomes a flawed study and months of wasted data collection.
- **Data analysis support**: Method pages include extra detail on parameter ranges, when each method is preferred, and what controversies surround it. Synthesis pages compare methods head-to-head.
- **Literature review for a paper**: Maintain a long-form `overview.md` that is essentially a draft Background section, refreshed as ingests arrive. Manuscript-bound claims get a use-time author check against the original sources (Verification levels) — paper reviewers are often more expert than the page's author; the adversarial reader is the automated escalation for any page the floor flagged.
- **Teaching / student orientation**: Concept pages get extra care on definitions, examples, common confusions. Suggest "first-pass reading list" syntheses. Errors here are the most insidious — they become a student's foundational understanding — so orientation reading lists draw only from audited pages (and auditing pages is itself an excellent first task for a new student).
- **Grant preparation**: Maintain `syntheses/gaps.md` — refreshed periodically. Open questions, methodological controversies, populations under-studied. Each gap cites the source pages that establish it. Specific Aims draws from this.

(Adapt to the goals the user selected in intake Q7.)
````

The template above is a skeleton — your job is to fill it in for the specific project with the user's intake answers driving the parameterization.

---

## 7. Literature search

Once initialized, propose a search strategy. Run it with the user's approval; collect results into working files under **`raw/search-rounds/`** — `literature-search-plan.md` (the tiered roadmap), `search-results-round1.md` / `-round2.md` / `-round3.md` (per-round triage + tool quirks observed), `source-references.md` (verified citations from the seed/anchor papers), and dated `bibliography_<date>.md` files. These are working memos, not durable wiki pages — they live in `raw/search-rounds/`, not `wiki/`.

### Two search regimes — declare which one you're in

Ask the user which regime each search effort belongs to, and label everything downstream with it (synthesis pages carry it as `regime:` frontmatter):

- **Convenience regime** — building a knowledge base, orienting a student, exploring a literature. Search opportunistically, document what you did, no further ceremony. Most wiki growth happens here, and that's fine.
- **Defensible regime** — the corpus will support a manuscript's Background, a gap claim, or an experimental-design rationale. Then:
  1. **Freeze the search plan before running it.** Write `literature-search-plan.md` (databases, queries, date bounds, inclusion/exclusion criteria) and commit it *before* the first query — lightweight pre-registration, free at this point, impossible to retrofit honestly.
  2. **Keep PRISMA-style flow accounting** in the round files: per query — database, date run, hits returned, deduplicated, screened in/out **with the reason for every full-text exclusion**.
  3. **Record who/what screened.** Abstract triage here is LLM-assisted; the accounting must say so, plus the human spot-check rate ("LLM-screened, PI reviewed all excludes" / "RA reviewed 20% sample"). In a human rapid review, screening is human — this disclosure is the honest difference, and it's what RAISE asks to be surfaced.

A defensible-regime synthesis can honestly say "documented rapid review"; a convenience-regime one says "non-systematic search". Neither claims to be a systematic review (§2, Method positioning).

### Discipline-appropriate databases

- **Biomedical / clinical / neuroscience**: PubMed (preferred — MCP-accessible if available), Cochrane Library (systematic reviews), clinicaltrials.gov (for clinical-trial registrations).
- **Psychology / cognitive science**: PsycINFO (via institutional access), PubMed (substantial overlap with neuro), Google Scholar.
- **Social sciences / humanities**: Web of Science, JSTOR, ERIC (education), EconLit / SSRN (economics and adjacent), MLA International Bibliography (humanities), Google Scholar.
- **Computer science / engineering**: arXiv, IEEE Xplore, ACM Digital Library, DBLP, Semantic Scholar.
- **Physics / astronomy / mathematics**: arXiv, INSPIRE-HEP (high-energy physics), NASA ADS (astronomy/astrophysics), MathSciNet / zbMATH (mathematics).
- **Chemistry / materials**: SciFinder (CAS), Reaxys, PubMed (overlap for biochemistry).
- **Cross-discipline (any field — the defensible-regime backbone)**: OpenAlex, Semantic Scholar, Crossref, Europe PMC, Scopus (keyed API — see *Scopus via API* below), Dimensions, Web of Science. The open APIs (OpenAlex / Semantic Scholar / Crossref / Europe PMC) are documentable and MCP-accessible, so they anchor the defensible regime regardless of field — but query them **identified** (`mailto` / API key) and prefer `scripts/search-openalex.py` over the MCP for anything load-bearing, since only the direct call returns an exact hit total (see *Identified API access*).
- **Preprints**: arXiv, bioRxiv, medRxiv, ChemRxiv, TechRxiv, PsyArXiv, SSRN, OSF preprints. Useful for recent work; flag as preprint in source-page frontmatter so the user can apply judgment.

**Google Scholar caveat (defensible regime).** Scholar's ranking is citation-weighted and opaque (recent and contrarian work sinks), results are not reproducible (they vary by user, session, and time), and there is no API — so a Scholar search cannot be documented to the standard the defensible regime and RAISE require, and its ranking amplifies the popularity bias LLM triage is already prone to. Treat Scholar as a supplementary recall net in the convenience regime; when the search must be defensible, run documentable queries against the open APIs (OpenAlex / Semantic Scholar / Crossref / Europe PMC) instead.

**Scopus via API (optional, keyed — `scripts/search-scopus.py`).** Scopus (Elsevier) is a large cross-disciplinary index that — unlike Google Scholar — exposes a documentable API (exact query + total hit count), so it *can* serve the defensible regime, and its conference/engineering coverage complements the open APIs. It is optional and needs a key. To set it up:

1. **Get a key.** Register (free) at <https://dev.elsevier.com> → *Create API Key*. Give it a label (e.g. "academic-llm-wiki"); the "website" field is optional and irrelevant to server-side use. Copy the key.
2. **Add the key — never commit it.** `cp .env.example .env`, paste the key into the `ELSEVIER_API_KEY=` line of `.env` (which is gitignored), then load it before running a script: `set -a; source .env; set +a`.
3. **Entitlement.** A bare key returns only limited metadata; *full* results need your institution's Scopus subscription, which Elsevier checks by network IP — so run **on campus or the institution VPN**. Off-campus alternative: ask your librarian for an Elsevier **institutional token** and set `ELSEVIER_INSTTOKEN=` in `.env`.
4. **Run it.** `python3 scripts/search-scopus.py --query 'TITLE-ABS-KEY("steady-state visual evoked potential")' --max 50 --out raw/search-rounds/scopus-round1.jsonl`, then log the exact query and the reported total in the round file like any other defensible-regime source. (Scopus query syntax: `TITLE-ABS-KEY(...)`, `AND`/`OR`, `PUBYEAR > ...`, etc.)
5. **Storage / ToS.** Elsevier's terms limit storing and redistributing abstracts. Keep only DOIs + minimal metadata and re-find via Crossref (as elsewhere in this template); don't cache Scopus abstracts into the repo.

### Foundation first (Layer 1), then breadth (Layer 2)

Build the corpus in two layers so it rests on the field's **seminal** work, not just current literature. A broad search ranked by recency or raw citation count systematically misses the canon (old foundations under-sampled by recency; citation count biased by age/field-size/review-inflation). So **before** the breadth search:

- **Layer 1 — the seminal foundation (the spine).** Let the literature vote. Process + tools in `raw/search-rounds/foundation-method.md`: the curator's anchor papers (`raw/anchor-papers.bib`) + key reviews (`foundation-voters.txt`) → `scripts/foundation-finder.py` (backward co-citation + forward snowball + age-normalized citations, page taxonomy in `validation/foundation-ui/pages.json`) → first-pass keep/exclude → human curation in `validation/foundation-ui` → the ~50–60 seminal papers that define the concept/method pages. **The anchor recall check is a hard gate, not advice.** After building candidates, compute the fraction of the curator's known-essential anchor papers the pool actually recovered and **HALT below threshold** (aim ≥90%): a pool that misses the canon is a *retrieval-config* bug — sort order, per-source caps, single-source sampling — not a finished search. Do not proceed to Layer 2 until the recovered-anchor set clears the bar.
- **Layer 2 — defensible breadth.** The multi-round documentable search below, expanding *outward* from the spine. De-bias the candidate pool deliberately: **merge the curator's PI-vetted anchor bib directly** into the pool (guaranteed-in, never sampled out); **union *all* sources** (index dumps + open-API recall + anchors) instead of one index sampled newest-first; and cast **complementary nets** — a most-cited/citation-sorted net, a date-stratified/per-era sample, and a targeted classic-methods net — so recency ranking can't bury the canon.

### Multi-round search (with an explicit stop rule)

Don't run one query — run **rounds**, each tighter than the last. Three rounds is a sensible cap:

1. **Round 1 — reviews-first broad pass.** Several complementary queries in parallel, aimed at systematic reviews / meta-analyses (recent ones compress the field fastest). Cast different nets:
   - **method-focused** (the named methods central to the topic),
   - **application-focused** (populations / conditions / use cases),
   - **theoretical / conceptual** (the broader framework or phenomenon),
   - **named-tool follow-up** (tools the seed papers introduced),
   - **sub-population** (developmental / clinical / special populations), if relevant.
   Collect the union; deduplicate by DOI/PMID.
2. **Round 2 — gap-filling.** Refine queries against the specific gaps round 1 left open. Use per-source tools with proper date bounds (see tool quirks).
3. **Round 3 — residual gaps + forward-citation chasing.** Looser semantic queries plus citation-graph fetches (below).

**Stopping criterion:** switch to triage when the triage value of the current pool exceeds the search value of another round — i.e. when new hits are mostly tangential. State this explicitly ("diminishing returns — recommend switching to triage") rather than drifting into "one more round."

### Forward-citation chasing (highest-yield first move)

Forward citations from the seed paper(s) are the best first-pass way to find direct neighbors and methodological successors, and most search MCPs don't expose them. Use the OpenAlex two-step via WebFetch:
1. `GET https://api.openalex.org/works/doi:<DOI>?mailto=<your email>` → returns the work ID + `cited_by_count` + `cited_by_api_url`.
2. `GET https://api.openalex.org/works?filter=cites:W<id>&per-page=25&select=id,doi,title,publication_year,authorships,primary_topic&sort=publication_year:desc&mailto=<your email>` → the citing works.

Always append `mailto=` (see *Identified API access* below). Past a handful of seeds, run it through `scripts/search-openalex.py --filter 'cites:W<id>'` instead — same query, but cursor-paged, JSONL out, and identified by default.

### CrossRef DOI cross-check

Before ingest, run every DOI extracted from a seed paper's bibliography through CrossRef (`https://api.crossref.org/works/<DOI>`) to verify author/title/year/journal match the in-text claim — this catches citation errors before they propagate into the wiki. It's fast and parallelizes well: **delegate ≥40 DOIs to a subagent** rather than serializing the WebFetches in the main thread (§8).

### Identified API access (do this before the first query — it is the difference between a search that runs and one that 429s)

The open scholarly APIs run **two lanes**, and which one you're in is decided by whether you identify yourself — not by how politely you pace. Anonymous callers share a contended common pool; callers who send a contact email or an API key get their own. Under load the pools degrade very differently, and in a way that is actively misleading:

> **The diagnostic trap.** *Single-record lookups by DOI/ID keep working anonymously* — they're cheap and CDN-cached. **Search endpoints are the first thing shed.** So the natural smoke test ("I fetched one paper by DOI, pacing is fine") passes for exactly the call that was never at risk, and you discover the real limit only once a round is underway. Test the *search* endpoint, or you have tested nothing.

**When search 429s, the cause is anonymity, not pacing — and no amount of backoff fixes it.** You cannot earn quota in a pool you never joined. A documented failure: two subagents spent 19 and 34 minutes in escalating backoff (up to 8-minute waits) against OpenAlex and Semantic Scholar search, and every attempt still returned 429. That is ~53 minutes spent proving that a shared bucket was full. Set up identification first:

| Service | What to send | How to get it | Effect |
|---|---|---|---|
| **OpenAlex** | `mailto=you@uni.edu` (URL param *and* User-Agent) | Nothing to obtain — any working address, no registration | Common pool → **polite pool: 100k requests/day, 10/s** |
| **Semantic Scholar** | `x-api-key: <key>` header | Free, but **apply and wait**: <https://www.semanticscholar.org/product/api#api-key-form> (approval by email, ~1–3 business days) | One global anonymous bucket shared with every unauthenticated caller on earth → a dedicated ~1 req/s lane |
| **Crossref** | `mailto=` + a descriptive User-Agent | Nothing to obtain | Common pool → polite pool |
| **Unpaywall** | `email=` param (`PAPER_SEARCH_MCP_UNPAYWALL_EMAIL`) | Nothing — the "API key" *is* an email (§4) | Required; requests without it are rejected outright |
| **Europe PMC** | nothing | — | Generous unauthenticated limits; the reliable fallback when the others are contended |

Put these in the gitignored `.env` (see `.env.example`) and load with `set -a; source .env; set +a`. **`WIKI_CONTACT_EMAIL` is required** — the intake interview (§3) should collect it, and the scripts refuse to run without it rather than silently falling back to anonymous calls. Set `SEMANTIC_SCHOLAR_API_KEY` in the same shell your search MCP starts in; a locally-run `paper-search-mcp` picks it up (it reads `SEMANTIC_SCHOLAR_API_KEY` or `PAPER_SEARCH_MCP_SEMANTIC_SCHOLAR_API_KEY`, plus a `.env` in its own directory) and stops calling S2 anonymously — which is usually the entire fix for `search_semantic` returning empty. **Restart Claude after setting env vars**; the MCP reads them only at process start.

**Known trap — the MCP's OpenAlex identity is a placeholder shared by every install.** `paper-search-mcp`'s OpenAlex searcher hardcodes `User-Agent: paper-search-mcp/1.0 (mailto:openags@example.com)` with **no env-var override** (`academic_platforms/openalex.py`). Since OpenAlex meters the polite pool *by mailto identity*, every user of that MCP worldwide is metered as one caller — so its OpenAlex search can 429 persistently no matter how little you personally ask for. Verify the line in your install; either patch in your own address or, better, don't route OpenAlex search through the MCP at all (below).

**Run defensible search over direct HTTP, not through the MCP — `scripts/search-openalex.py`.** Beyond the quota problem, an MCP search returns a ranked top-N with **no denominator**, so it can never supply the PRISMA "records identified" figure. OpenAlex's own endpoint returns `meta.count`: an exact total, from a free API, for any query.

```bash
set -a; source .env; set +a
# how big is this net? (one cheap call, exact count — size before you fetch)
python3 scripts/search-openalex.py --query 'SSVEP brain-computer interface' --count-only
# the round itself: cursor-paged, abstracts reconstructed, JSONL for screening
python3 scripts/search-openalex.py --query '"steady-state visual evoked potential"' \
    --filter 'from_publication_date:2015-01-01,type:article' \
    --max 400 --out raw/search-rounds/openalex-round1.jsonl
```

Log the exact query, the filter, and the reported total in the round file exactly as for Scopus. `--filter` also does forward-citation chasing at scale (`--filter 'cites:W2100837269'`), replacing the ad-hoc two-step above once a round grows past a handful of seeds.

**Backoff needs an abort, not just a ceiling.** Distinguish the two 429s and act differently:
- **429 with `Retry-After`** — the server is correcting *your* pacing. Wait exactly that long (capped) and retry; this resolves.
- **429 without `Retry-After`, repeatedly** — the shared pool is exhausted by other callers. Waiting cannot help. **Stop, switch source, and log it.**

`wikilib.polite_get()` implements this: ~4 attempts, ~2 minutes of total wall-clock, then it raises `RateLimited` with an actionable message. Nothing in this template should ever spend half an hour backing off — an unbounded retry loop is a bug independent of the API behind it.

**Never let one API be a single point of failure for the record.** Pre-commit it in the search plan: documentable totals come from **at least one identified/keyed source** (OpenAlex direct, Scopus, WoS), and the MCP's open-API tools are **recall nets only**. Then a null or a 429 from the MCP is a *logged quirk*, not a failed round — which is exactly how a real round survived `search_semantic` returning empty twice while Scopus and OpenAlex carried the denominator.

**Serialize fetching; parallelize reading.** Subagents fanned out over the same API from one machine compete against *each other* inside a single quota — a self-inflicted outage that looks like an external block. Run API calls from one script in one process (the scripts here are already cursor-paged and paced), and delegate the *screening and synthesis* of the results to subagents instead (§8).

**Record failures honestly, but diagnose them precisely.** "Search is blocked" and "the anonymous shared pool is unusable; identified access untested" are very different claims, and only the second tells the next person what to do. If a source truly can't be reached, log it in the round file with what was tried, and cover the gap from another database — don't report a technical failure as a null result.

### Data licensing — attribution and redistribution (decide once, at intake; it constrains what lands in the repo)

Search APIs are free but not unencumbered, and their terms differ in one way that matters structurally: **whether you may keep what you retrieve.** Get this wrong and the problem surfaces late and expensively — as abstracts committed into round files across months of history, or a public site republishing data under a licence that forbids it.

| Source | Store in the repo? | Republish on a public site? | Attribution |
|---|---|---|---|
| **OpenAlex** | **Yes — CC0.** Store freely, including abstracts | Yes | Courtesy, not required |
| **Crossref** | **Yes** — open metadata, effectively unrestricted | Yes | Courtesy |
| **Unpaywall** | **Yes** — CC0 metadata | Yes | Courtesy |
| **PubMed / Europe PMC** | Metadata yes; **abstracts remain publisher copyright** | Metadata yes; not full abstracts | Courtesy |
| **Semantic Scholar** | **Minimal metadata only** — underlying data is CC BY-NC / ODC-BY; §6.1 forbids repackaging or redistributing API data | **No** — don't republish S2-derived data | **Required (§4)** — on the site and in publications |
| **Scopus (Elsevier)** | **DOIs + minimal metadata only** — ToS limits storing and redistributing abstracts | **No** | Per Elsevier terms |

**The operating rule that follows: cache from the permissive sources, cite from the restricted ones.** Restricted sources (Scopus, Semantic Scholar) are used for *discovery* — they tell you a paper exists and how many match your query. Once a DOI is in hand, **re-source the abstract and metadata from OpenAlex or Crossref before anything is written to disk**, so what the repo stores is CC0 by construction. This is not extra work: it is what `build-candidates.py`-style dedup already does, and it makes the licence question disappear rather than requiring per-file judgment later.

**The risk zone is `raw/search-rounds/*.jsonl`, not `wiki/`.** Wiki pages are your own synthesis with short quoted anchors — standard lit-review fair use. The candidate dumps are where whole abstracts accumulate verbatim. So: **candidate JSONL abstracts must come from OpenAlex/Crossref.** When a round pulls hits from Scopus or S2, keep the DOI, title, year, venue, and hit provenance, and drop their abstract field on the floor.

**Attribution is a build artifact, not a good intention.** At initialization, create `wiki/attributions.md` listing every data source the wiki actually used and its required credit; add to it the first time a new API is queried. Three places it has to appear:
1. **`wiki/attributions.md`** — the canonical list, linked from `index.md`.
2. **The published site**, if you turn on HTML (§10) — a footer line naming the sources. S2's §4 says "on its website," so a private-repo wiki that later goes public inherits the obligation at that moment.
3. **Manuscripts** drawing on the wiki — cite the Semantic Scholar Open Data Platform alongside the AI-use disclosure (§6).

**A key is not shareable beyond the project team.** S2 §1.1 limits disclosure to the licensee's "employees, contractors, and agents" — RAs on the project qualify, the wider lab does not. Keys stay in the gitignored `.env`, never in `CLAUDE.md`, onboarding docs, or a shared drive.

**Non-commercial clauses bind the data, not the reading.** CC BY-NC on S2's underlying data restricts commercial *use of that data*; using it to find and review literature for a project that may later commercialize is fine. Baking retrieved records into a shipped product is not. If a wiki's driving case is a product, note this at intake so it isn't discovered at the wrong moment.

### Search-tool quirks (verify before trust)

If using a multi-source search MCP (`paper-search-mcp`-style), these cost real time — bake them in:

| Tool | Quirk | Workaround |
|---|---|---|
| `search_papers` (unified) | `year` filter honored only by Semantic Scholar; OpenAlex/PubMed/Crossref ignore it and return citation-ranked classics | For date bounds, call per-source tools: `search_semantic year="2020-"` or `search_crossref filter="from-pub-date:2020"` |
| `search_semantic` | Returns **empty** — indistinguishable from a genuine no-hits result. Usually an unauthenticated 429, sometimes strict year + narrow multi-term; multi-author queries unreliable | First set `SEMANTIC_SCHOLAR_API_KEY` and restart (see *Identified API access*) — that fixes most of it. Then drop 1–2 terms; use one author + topic terms, not multiple authors |
| `search_openalex` | Heavily citation-ranked; date filtering ignored; no hit total; and it calls OpenAlex under a **placeholder mailto shared by every install**, so it 429s independently of your own volume | Use `scripts/search-openalex.py` instead — your own `mailto`, real `--filter` date bounds, and an exact `meta.count` for PRISMA |
| `download_with_fallback` source=`crossref` | Falls through to CORE, which matches by title-keywords not strict DOI → **wrong paper ~30% of the time** | Always verify with `pdfinfo` + `pdftotext` after every download (§8); check page 2+, not just a cover page |
| EuropePMC fallback | Sometimes returns an HTML landing page with a `.pdf` extension | `file <path>` every download; if `HTML document` → discard, retry |
| `download_openalex` / `download_crossref` | Don't actually download | Use `download_with_fallback` |

When a fallback fails or returns wrong/HTML, a targeted `curl` to the exact OA PDF URL from the Unpaywall `best_oa_location` is the reliable next step (§8 fallback chain).

### Triage

For each returned paper, capture: title, first author, year, journal, DOI, brief abstract, PMID (if biomedical). Then triage:

- **Highly-cited / foundational**: prioritize. These establish concepts other papers reference.
- **Recent / methodologically novel**: prioritize. Current state of the field.
- **Goal-aligned**: prioritize. For grant prep, papers that establish gaps; for analysis support, methodologically-precedent papers.
- **Tangential / applied**: deprioritize. The wiki should not become a citation graveyard for every paper that uses the topic in passing.

Two practices make triage objective rather than vibes-based:
- **Tag each candidate with the search-plan tier it satisfies** (e.g. "1.A bilingual ERP," "2.E self-teaching post-2020"). This shows at a glance which gaps are closed and which remain.
- **Distill an "essential adds" subset** (typically 6–10 papers) — the ones that, ingested *alone*, would still give the wiki a defensible foundation. This becomes the first ingest batch and forces ruthless prioritization.

**Tag paper-identity speculation as `[HYPOTHESIS — verify]` at the point of origin** (see Style conventions in §6). "Likely the published version of an under-review citation," "probably the same cohort as" — these are tempting and unreliable; track them in the search-round file and refuse to carry them into a source-page one-liner without verification (compare N/methods/findings, or ask the author). A speculative claim in a one-liner propagates into the index and syntheses, where correcting it touches many files.

Produce `raw/to-clip.md` with the ranked list, the retrieval plan per paper (Web Clipper / PDF / OA fetch — and for "manual" papers the *reason*: browser-vs-institutional), and the proposed ingest order (§8). Structure it as a step-tracker (§8), not a growing reference table.

### Bibliography file

Maintain `raw/search-rounds/bibliography_<date>.md` with the full list of returned papers + DOIs — the audit trail of the search itself (what queries ran, what came back, what was kept/dropped, why, and **who/what made each screening decision** — see the regime rules above). This is a **snapshot** artifact: append-only, frozen once the round is done.

**Important: cite DOIs from canonical metadata, not from memory.** Pull DOIs directly from the data source (PubMed/Crossref/publisher pages); never fabricate or interpolate. If unsure, flag "DOI not verified."

---

## 8. Ingest: sources, retrieval, and order

### Source-quality ranking (what to take source text *from*)

**clipper-markdown > clean PDF > raw "Save Page As" HTML.** The middle and bottom of that ranking matter:
1. **Obsidian Web Clipper markdown** (lands in `~/Downloads`) — best: lossless article text, structured frontmatter, minimal noise, lowest token cost, and it flows through the `retrieve-ui` → `source-intake.py`.
2. **PDF with a real text layer** — solid via `pdftotext`; watch for multi-column reorder, ligature/hyphenation glitches, interleaved headers/footers/line-numbers. Scanned PDFs need OCR / a visual read.
3. **Raw "Save Page As" HTML** — the *worst* input: article text buried in scripts, nav, and cookie chrome. **Don't ingest as-is** — re-clip with the Web Clipper or convert with readability/pandoc first. Keep raw saved HTML in `raw/html/` as archival only.

### Clipping workflow (the default source-intake path)

1. User clips papers in the browser (publisher page, institutional proxy if paywalled) → markdown lands in `~/Downloads` with frontmatter.
2. The `retrieve-ui` moves a clip whose DOI matches a screened survivor straight into `raw/txt/<stem>.md` and runs `source-intake.py` to finalize it. (Outside the UI: point `source-intake.py` at a folder of clips and run **`python3 scripts/source-intake.py --src <dir> --dry-run`** first, then for real — it moves each clip → `raw/txt/` as `YYYY-FirstAuthor-ShortVenue.md` and appends a manifest row.) It self-heals polluted frontmatter via CrossRef **when a DOI is present** — so the fix for a ScienceDirect/Cambridge clip with abstract-as-author junk is just adding a one-line `doi:` to its frontmatter, not a bespoke repair.

### PDF post-download verification ritual (non-negotiable)

The MCP's CORE fallback returns the *wrong paper* ~30% of the time, and "OA" PDFs are sometimes HTML landing pages. For **every** download:
1. `file <path>` — confirm it's actually a PDF (not `HTML document`).
2. `pdfinfo <path>` — check title/author metadata.
3. `pdftotext -l 1 <path>` — confirm first-page content matches; for CORE results check **page 2+** too (a cover page can wrap a different paper).
4. Rename to `YYYY-FirstAuthor-ShortVenue.pdf` **only after** the content matches.

### OA-fetch fallback chain

For a batch of DOIs, **`python3 scripts/fetch-fulltext.py`** is the scripted first pass: it queries Unpaywall and pulls open-access PDFs into `raw/pdf/`, writing a classified status per DOI (downloaded / bot-blocked / not-OA) so you know exactly what's left to fetch by hand. For the leftovers, or a one-off:

1. `download_with_fallback source="crossref" doi="<DOI>" use_scihub=false`.
2. If wrong/HTML: targeted `curl` to the exact OA PDF URL from the Unpaywall `best_oa_location`. Endpoints that work: EuropePMC `https://europepmc.org/backend/ptpmcrender.fcgi?accid=PMC<id>&blobtype=pdf`; eScholarship `https://escholarship.org/content/qt<id>/qt<id>.pdf`; Frontiers `…/articles/<DOI>/pdf`. Route Wiley/Elsevier OA via EuropePMC/PMC (their `pdfdirect` returns HTML to scripts).
3. Institutional repository (Scholaris, etc.); then WebSearch `"<title>" PDF preprint` → curl the first valid PDF.
4. Manual Web Clipper retrieval via institutional proxy (paywalled — cleaner output than a fought-for PDF anyway).

Always run the verification ritual on whatever you fetch.

### `manifest.jsonl` / `manifest.md` vs `to-clip.md` (distinct, both required)

- **`manifest.jsonl`** — the durable, append-only **record** of what's been ingested (one JSON object per line: file, kind, citation, DOI + its origin, retrieval source, date). The snapshot artifact and source of truth; `source-intake.py` appends to it. **`manifest.md`** is a generated, human-readable view, fully rebuilt from the JSONL by the scripts — never hand-edit it (for manual intake, append a JSONL line and rebuild via `wikilib.render_manifest_md`, or just note it and let the next scripted source-intake pass regenerate).
- **`to-clip.md`** — the working **queue**, structured as a linear **STEP TRACKER**, not a batch table:
  - a short "How this file works" header pointing to one prominent **`▶ NEXT STEP`** heading near the bottom (the single place to answer "what do I do now?");
  - above it, **"✅ Completed steps"** — each finished step **fully struck through** (whole text, not just the heading) and condensed to 1–3 lines (date + what was ingested + key wikilinks); full detail lives in `log.md`/`manifest.md`;
  - **on completing a step**, strike the `▶ NEXT STEP` block, move it up into Completed, and promote the next action to `▶ NEXT STEP` (kanban "done" column);
  - a **"Later / backlog"** section and an un-struck **"Reference (not steps)"** appendix (do-not-ingest list, standing workflow notes).
  - Auto-maintain it as the **last step of every ingest batch** — never leave it stale.

### Subagent parallelism

Parallelism is the throughput lever; the main thread orchestrates, partitions files, and verifies. Good candidates: DOI verification (delegate ≥40 to one subagent), abstract triage, forward-citation chasing across multiple seeds, per-cluster deep content QA (§6), and large self-contained writes (a synthesis refresh).

**Model routing (do it automatically — don't make the user switch by hand).** Assign each subagent a model tier by task: **small/fast** (Haiku-class) for triage and mechanical checks (with human spot-checks on screening decisions — §7); **mid** (Sonnet-class) for routine extraction and bounded writes; **top tiers** (Opus/Fable-class) for adversarial review, deep content QA clusters, and the hardest syntheses. **Decorrelate verification from writing**: the second-pass extractor and adversarial reader should run on a different model than wrote the page — a different provider when an API key is available (verification reads are bounded, so this costs cents per page), otherwise a different Claude tier (see Verification principles, §6). The user picks the conversation model; everything else routes through delegation.

**Delegated write — make it safe:** (a) **partition files** so the background agent and your foreground edits never touch the same files; (b) give the agent the *corrected* guidance up front (e.g. the deep-QA fixes) so it doesn't bake in errors you're fixing elsewhere; (c) optionally run a `Monitor` poll-loop that fires on each target-file write (`find <dir> -newer <ref>`) for a live progress feed — don't tail the agent's raw transcript, it overflows context; (d) **trust but verify** — when it finishes, grep the output for the risk phrases you warned against and run the QA pass before accepting.

### Ingest order optimization

When ingesting multiple papers, **order matters** for two reasons:

1. **Token economics**. Each ingest reads the paper + writes a new source page + updates cross-referenced pages. Reading is the expensive operation. Reading a paper that references existing wiki pages costs less than reading one that requires you to also create those pages from scratch.
2. **Wiki coherence**. Foundational concept and method pages should exist before later papers depend on them.

### Tier-based batching

Group papers into tiers and ingest in this order:

1. **Tier 1 — Foundational / short, dependency-free papers.** Establish concepts that later ingests reference. Cheapest to ingest first; the resulting method/concept pages become cheap wikilinks for later ingests.
2. **Tier 2 — Foundational benchmarks / state-of-field papers.** Reviews, methodological-comparison studies, large benchmarks. Anchor the field.
3. **Tier 3 — Method papers** (or your field's equivalent: instruments, frameworks, named theories, canonical arguments — whatever named, reusable entity later papers build on). Each introduces one or extends an existing one. Reference the Tier 1–2 foundations.
4. **Tier 4 — Application / dataset papers.** Often cite multiple Tier 3 methods.
5. **Tier 5 — Long pipeline / framework / review papers** (high token cost, many dependencies). Ingest last so all their cross-references resolve to existing pages.

### Heuristics

- **Short before long.** Cheap papers first.
- **Dependency-free before dependency-rich.** Foundational concepts before papers that use them.
- **Single-topic before multi-topic.** Focused contributions before sprawling reviews.
- **Independent methods before extensions.** A method paper before the paper that extends it.

### User-review checkpoints

After each batch (or every 3–5 papers), run the **after-each-batch checklist** (§6 Ingest workflow, steps 6–11: manifest → index/log/overview → to-clip → `build-refman.py` → source-links + structural QA), then present to the user:
- The new source pages.
- The updated index and log.
- Any synthesis-worthy patterns you noticed.

Ask the user for review before proceeding. Catch errors early; adjust priorities based on what's emerging.

### Token-cost minimization in practice

- **Ingest dependencies first, link to them later.** Never the reverse.
- **Batch related papers** that share methods/concepts. The method/concept page is created once.
- **Defer reviews until last.** Reviews reference many papers; they benefit from the wiki already having those papers.

---

## 9. How to use the wiki (reference for the user, post-build)

Once a meaningful subset is ingested (15–30 papers is a useful first milestone), the wiki is queryable. Standard query patterns:

### Synthesis queries

- *"Summarize what the field has converged on for X. Cite the relevant source pages."*
- *"What are the open questions / unresolved controversies in this literature?"*
- *"Compare methods A, B, and C as applied to problem Y. Identify when each is preferred."*
- *"Trace the methodological lineage from paper P1 to P_n."*
- *"What populations / use cases are under-studied?"*

### Goal-specific queries

- **Experimental design**: *"Propose three experiment designs that would resolve controversy X. Identify methods, datasets, and populations needed for each."*
- **Data analysis support**: *"I have data showing Y. What are the most relevant methodological precedents? What interpretation framework does the literature support?"*
- **Literature review writing**: *"Generate a Background section for a paper on topic Z, ~500 words, citing the source pages."*
- **Teaching / student orientation**: *"Propose a 3-lecture sequence covering the foundations of this topic. Assemble readings and key concepts from the wiki."* / *"Build a first-month reading list for a new student joining project P."*
- **Grant preparation**: *"Draft a Specific Aims page based on the gaps identified in the wiki. Cite the source pages."*

### Maintenance

- **Structural QA** often (cheap, enforcing): `scripts/qa.sh` — frontmatter, source-file links, duplicate citekeys, unanchored statistics, synthesis disclosures (errors, exit 1) plus wikilinks, orphans, stub-promotion backlog (warnings).
- **Fidelity audit** on every ingest wave (§6): sampled page-vs-paper verification by a decorrelated reader; error history in `log.md`, current rate in `overview.md`'s header; a failed sample escalates to a full-wave audit.
- **Deep content QA** after each major growth wave (cluster-parallel critical read — §6): stale superlatives, numeric drift, cohort conflation, overclaims, leftover ingest-time language, and the synthesis citation-support check.
- **Refresh synthesis pages** after each ingest wave — rebuild `based_on:`, reconcile counts, re-derive `confidence:`, edit (don't append to) questions a new source answers.
- **Concept-page revisit** once the corpus stabilizes (e.g. ~50 sources, or end of the build phase): re-read the earliest concept/method pages against the full corpus. They were written when only the first papers had been read, and they set the frame every later ingest was squeezed into — anchoring bias that no factual-error check catches. Re-scope definitions, split overloaded concepts, and log what changed.
- **Promote stubs** once a `[[deferred]]` link crosses ~3 inbound references.
- **Rebuild `refman/references.bib`** (`scripts/build-refman.py`) whenever sources change, so citations stay current — each rebuild is also a **retraction sweep** of every DOI in the wiki (retracted → entry withheld + exit 3; expressions of concern and corrections reported). On a retraction: mark the source page (`retracted: true` + banner), refresh syntheses that cite it, log it.
- **Ingest new papers** as the literature evolves — token cost is low once the dependency graph is in place.
- **Update `overview.md`** when the wiki crosses milestones (e.g., 50 papers, a completed sub-topic).

---

## 10. HTML rendering & publishing (Quartz) — optional, "ready but not installed"

Users always read the *formatted* markdown, so Obsidian isn't a hard UI requirement — it can be demoted to an editor/verifier while an HTML layer becomes the **reader** (and, optionally, a shareable public site). The template is **Quartz-compatible by design** but **does not ship Quartz installed**: turn it on only when a wiki wants to be read in HTML or shared. There is no penalty for waiting — see "zero migration cost" below.

**What's already satisfied** (so HTML can be switched on at any time): the vault already uses `[[wikilinks]]`, H1 page titles, and `doi:` frontmatter — exactly what Quartz consumes. Nothing about the day-to-day authoring changes.

**Engine = Quartz v5** (purpose-built to publish Obsidian vaults: native wikilinks, backlinks, interactive graph, transclusions, full-text search). Requires **Node ≥ 22 / npm ≥ 10.9.2**.

**Topology = symlink the vault into Quartz, one repo per wiki.** Quartz lives in a `site/` folder *inside* the wiki repo; `site/content` symlinks to `wiki/`. One copy of every file, no sync step, no drift — Quartz reads the unchanged vault, which is why HTML carries **zero migration cost**. `node_modules`, `public/`, `.quartz*` are gitignored. (Trade-off: nesting `site/` inside the wiki repo means forgoing Quartz's built-in `create`/`sync`/`upgrade` git flows and managing git yourself — which fits a log-driven commit model anyway.)

### v5 setup sequence (verified — capture verbatim; very different from v4/most online docs)

```bash
git clone --depth 1 https://github.com/jackyzha0/quartz.git site
cd site && rm -rf .git        # site/ lives inside the wiki repo, not its own repo
npm i
npx quartz create --template obsidian --strategy symlink \
    --source /ABS/PATH/TO/wiki --baseUrl localhost:8080   # --source MUST be absolute
npx quartz build --serve      # → http://localhost:8080 (hot-reloads on vault changes)
```

Use the **`obsidian` template** — it auto-enables Obsidian-Flavored-Markdown (wikilinks, callouts, mermaid), sets `shortest` link resolution, and bundles graph/explorer/search/backlinks. `create` vendors ~45 plugins into `.quartz/plugins/` and writes `quartz.config.yaml` + a thin `quartz.ts` entry point.

**Gotchas (each cost a debugging cycle):**
- **Don't run `npm run install-plugins` directly** — under Node 26 it `tsx`-imports the raw config and hits `.scss` → `ERR_UNKNOWN_FILE_EXTENSION`. The CLI commands (`quartz create`, `quartz plugin install`) esbuild-compile first and work. **Node 26 is fine** — that error was a wrong-command artifact, not a version issue.
- **Don't pre-empty `content/`** — `quartz create` `lstat`s the existing `content/` before applying the strategy; deleting it first → `ENOENT`.
- **`create` ends with `git remote add upstream …`** → exits **error 128** if `site/` isn't a git repo (we removed `site/.git`). **Non-fatal** — config/plugins/content are all written before that step; ignore the trailing error.
- Build warns **"couldn't find git repository for content"** — Quartz derives created/modified dates from git history; resolves for free once the vault is committed.

### Source links resolve to DOI in HTML, never to `raw/`

`raw/` is excluded from **every** Quartz build (local *and* public) → copyright-safe by construction. On `type: source` pages, a small transformer strips the `**Source file:**` line and injects `**Source:** doi.org/…` from the page's `doi:` frontmatter. Verifying the wiki against the clipping stays an Obsidian-only workflow (the relative `Source file:` link). The recommended v5 pattern (verified) — push a plain transformer onto `config.plugins.transformers` in `quartz.ts`, after `loadQuartzConfig()`, using the `textTransform(ctx, src)` hook (runs on raw file text, before markdown parse, so both `doi:` frontmatter and the `**Source file:**` line are in `src`); scope it via `^type:\s*source$`. This is the recommended pattern for any per-wiki custom transform (no need to make it a standalone plugin repo).

### Typography (the `obsidian` template fights you — two traps)

- The `obsidian` template installs `quartz-themes` which redefines `--headerFont`/`--bodyFont` at high specificity, so editing `theme.typography` in `quartz.config.yaml` alone won't change rendered fonts. **Re-assert the vars in `quartz/styles/custom.scss`** at higher specificity: `:root:root:root[saved-theme="light"], :root:root:root[saved-theme="dark"] { --headerFont: …; --bodyFont: …; }`.
- Quartz builds **one combined Google-Fonts URL** requesting body weights `400;600` + italics. Fonts missing those break the whole URL → *all* fonts silently fall back to system. Avoid Lexend (no italics), Atkinson Hyperlegible (no 600), Lato (no 600). **Safe, readable, full-coverage sans:** Open Sans, Inter, Work Sans, Nunito Sans, Public Sans, Source Sans 3.

`scripts/add-html.sh` wraps the setup sequence above; run it when a wiki wants HTML.

### Publishing a public site (when wanted)

- **Public build = knowledge pages only** (sources/methods/concepts/syntheses + index/overview). Exclude `raw/`, `to-clip.md`, `log.md`, and any dashboard via a separate public Quartz config (`ignorePatterns` + `publish:` frontmatter). Exclusion must happen **at build time** — the served artifact is the built output, not the repo, so repo-privacy alone doesn't protect raw text.
- **Copyright:** facts/findings aren't copyrightable and published pages are your own synthesis → standard lit-review fair use, *provided* no substantial verbatim passages and no reproduced figures / full publisher abstracts. (`raw/` being excluded from every build makes leaking full text impossible even in a misconfigured deploy.)
- **Data-source attribution (required, not optional — §7 *Data licensing*).** Publishing triggers obligations a private repo doesn't: Semantic Scholar's licence requires attribution "on its website," and Scopus/S2 terms forbid republishing their retrieved data. Two build-time steps: **(a)** render `wiki/attributions.md` as a linked page and add a site-footer credit line naming the data sources (Quartz: `Component.Footer({ links: … })` in `quartz.layout.ts`, or a `<p>` in the footer partial); **(b)** confirm the public build excludes `raw/search-rounds/*.jsonl` — the candidate dumps are the one place bulk retrieved records live, and `ignorePatterns` covering `raw/` already handles it as long as no round file has been copied into `wiki/`.
- **Hosting = host-agnostic** (portable static folder). Front-runner: **Cloudflare Pages + Access** (free, builds from a private repo, toggles public ↔ email/SSO-gated).

---

## 11. Get started

Now begin the intake interview (Section 3). Your first message to the user should:

1. Briefly confirm you've read the bootstrap.
2. State that you'll ask ~10 questions to understand the project before initializing.
3. Group the questions sensibly (e.g., 2–4 per round) using `AskUserQuestion` where multi-choice helps, conversational otherwise.

Proceed.
