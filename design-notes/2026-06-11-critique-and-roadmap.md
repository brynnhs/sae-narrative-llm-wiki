# Critique and development roadmap — 11 June 2026

**Status:** adopted as the working roadmap (PI-approved 2026-06-11).
**Document discipline:** snapshot. Frozen as written, with two exceptions: roadmap
checkboxes may be ticked as items complete, and corrections/updates go in the dated
**Addenda** section at the end — never silent rewrites.
**Provenance:** independent critique of the template by Claude (Fable 5) with full
repo access; cross-integrated with a second model's critique of the same prompt and
context; revised per PI (Aaron Newman, NCIL) feedback on use-case priorities,
validation plans, and positioning. Saved as part of the project's development
record: the artifact and its development history are potentially publishable as a
methods paper if the approach proves reliable and generalizable.

---

## 1. Why this document exists

The template (the `llm-wiki-bootstrap.md` prompt + `scripts/` + folder conventions)
was reviewed end-to-end with a brief: critique the aims, architecture, and methods;
suggest improvements; and raise hard questions about whether the system is robust,
faithfully represents the scientific articles it ingests, and synthesizes
accurately. This document records the critique, the integrated recommendations,
and the decisions taken — so that future development (and any eventual paper about
the method) can trace *why* the design moved the way it did.

---

## 2. Critique

### 2.1 Strengths

The template is unusually mature prompt-ware, with operational details that are
clearly battle-tested:

- The **source-of-truth chain**: `\cite{citekey}` → source page (`citekey:`
  frontmatter) → `doi:` → raw file.
- The **living vs. snapshot artifact** distinction, with explicit failure modes it
  prevents.
- **Scoped superlatives** and `[HYPOTHESIS — verify]` tagging — naming and
  containing two real LLM failure classes at write time.
- The **PDF post-download verification ritual**, born of the measured discovery
  that the CORE fallback returns the wrong paper ~30% of the time.
- A **deep content lint** with named failure classes (stale superlatives, numeric
  drift, cohort conflation, overclaim, leftover ingest-time language).
- Defensive, stdlib-only, dry-run-first scripts.

### 2.2 The central weakness: verification asymmetry

The system has heavy machinery for **citation integrity** (DOIs, BibTeX,
filenames, wikilinks — all checked, some mechanically) and almost none for **claim
fidelity** (does the source page say what the paper says?). What is easy to check
mechanically is checked exhaustively; the property that actually determines
whether outputs are trustworthy — extraction accuracy — is checked by nothing.

Emblematic: the repo ships the **RAISE guidelines** (Responsible use of AI in
Evidence Synthesis — see `reference/README.md`) without the workflow referencing
them anywhere.

### 2.3 Architecture findings

1. **The compression cascade.** Syntheses are built from source pages, not papers.
   Every fact passes through two lossy LLM compressions (paper → source page →
   synthesis). Critically, the deep content lint reads *wiki pages only*, not
   `raw/txt/` — it can catch cross-page *inconsistency* but is structurally
   incapable of catching *consistent misextraction*. An error made once at ingest
   and propagated faithfully is invisible to every existing check.
2. **Anchoring path-dependence.** Tier-based ingest order fixes the wiki's
   conceptual vocabulary from the first ~10 papers; later papers are interpreted
   through concept pages written before 90% of the corpus was read. No scheduled
   revisit exists.
3. **Prompt-discipline vs. enforcement.** Most load-bearing invariants live in
   prose instructions, which decay across long sessions, context compaction, and
   model versions. `wiki-stats.py` detects violations but always exits 0.
4. **Training-knowledge contamination.** The model already "knows" much of any
   literature; a synthesis can cite `[[page]]`s for claims the pages don't
   contain, blending training memory with wiki content, and pass every existing
   lint.
5. **Triage selection bias.** "Tangential / deprioritize" decisions are made by an
   LLM reading abstracts — a judgment that correlates with citation prominence and
   mainstream framing, systematically at risk of dropping null results and
   contrarian work. The README routes triage to the *cheapest* model tier. A
   synthesis then reports "convergence" on a curated subset with no record of what
   was excluded.
6. **No reproducibility provenance.** Nothing records which model/version ingested
   a page, under which bootstrap version, or whether a human reviewed it.

### 2.4 Script-level bugs (confirmed by code reading)

- `build-refman.py:253` — hand-set `citekey:` frontmatter bypasses the collision
  check (`disambiguate` applies only to computed keys); two pages with the same
  citekey silently collapse into one BibTeX entry.
- `wiki-stats.py` orphan detection is near-vacuous once `index.md` is populated:
  the index links every page and is counted as a link *source*, so no page can be
  orphaned. Hub pages must be excluded as link sources, not just targets.
- `wiki-stats.py:74-77` — wikilink matching is case-insensitive but inbound counts
  key on raw link text; case-mismatched links credit a nonexistent key while the
  real page can be flagged orphaned.
- `ingest-clippings.py` body-DOI fallback takes the *first* DOI in the body, which
  in a clipping with a reference list can be a cited paper's DOI. Needs a
  CrossRef-title vs. clipping-title cross-check before acceptance.
- Three separate hand-rolled "YAML subset" parsers (one per script) will drift;
  frontmatter validation covers only four fields on source pages and none on
  method/concept pages.
- `manifest.md` maintained by string surgery on a Markdown table — fragile; should
  be generated from a structured sidecar (JSONL/CSV).
- The venue-abbreviation map is hardcoded with NCIL-specific journals — a
  generality problem for a template; CrossRef `short-container-title` could
  populate it automatically.

### 2.5 The hard questions

These framed the roadmap; each maps to roadmap items below.

1. **Who verifies the extraction, and at what measured rate?** Until extraction
   error rate is a tracked metric, "accurately represents the literature" is an
   assumption, not a property.
2. **Is LLM-lints-LLM sound oversight or correlated failure?** Same model family →
   shared priors → shared blind spots.
3. **How would training-knowledge contamination be detected?**
4. **Is the wiki's "consensus" an artifact of triage?**
5. **Can anyone reproduce this?** Same papers, fresh run — materially the same
   syntheses?
6. **What happens at 500 papers?** The index is the only retrieval mechanism, and
   synthesis-time page selection is an unaudited LLM judgment that records what it
   used but never what it didn't consult.

---

## 3. Use-case priorities (revised per PI, 2026-06-11)

Earlier drafts of this critique over-weighted grant preparation. The corrected
priority order, with each use case's distinct failure profile:

1. **Experimental design** — *costliest errors.* A misextracted task parameter,
   sample characteristic, or effect direction propagates into a flawed study and
   months of wasted data collection. Fidelity of **methods detail** is the design
   driver here (claim anchors on parameters, not just headline statistics).
2. **Manuscript writing** — *highest external scrutiny.* Paper reviewers are often
   more expert in the specific topic than grant reviewers. Claim-level fidelity
   and citation support are non-negotiable; this is the primary customer of the
   synthesis citation-support lint and the disclosure boilerplate.
3. **Student orientation to a literature** — *most insidious errors.* A wrong
   claim becomes a student's foundational understanding; students lack the
   expertise to detect it, and the error surfaces much later, embedded in their
   work. Also the use case with a built-in remedy — see **verification as
   onboarding** (§6).
4. **Grant preparation** — comparatively forgiving (narrative-level claims, less
   specialized reviewers). Supported, but no longer the framing example for
   fidelity requirements.

Implication for the roadmap: verification machinery should be prioritized and
documented around use cases 1–3, and examples in human-facing docs should rotate
away from grant-writing as the default illustration.

---

## 4. Positioning: a documented rapid review, not a systematic review

**The tension.** The template's goals (manuscript Background sections, gap
identification) brush against evidence-synthesis standards (PRISMA, Cochrane)
that the workflow does not meet — and should not pretend to meet. Full systematic
reviews take a year or more and trained teams; that is precisely why most
literature reviews supporting papers and grant applications are, in practice,
undocumented and irreproducible ad-hoc searches.

**The resolution (adopted):** position the defensible path as a **documented
rapid review with PRISMA-style reporting**. "Rapid review" is a recognized
evidence-synthesis genre (Cochrane Rapid Reviews Methods Group), which gives
reviewers a citable methodological category; "PRISMA-lite" remains internal
shorthand for the reporting artifact, not a public claim.

What the documentation must say (especially human-facing docs — README, bootstrap
§7, and the generated project CLAUDE.md):

- **Claim superiority over the actual status quo** — the undocumented ad-hoc
  search — on documentation, reproducibility, and coverage accounting. This claim
  is true and defensible.
- **Never claim parity with systematic review.** State explicitly what is absent:
  pre-registered protocol, dual independent *human* screening, formal
  risk-of-bias / GRADE assessment.
- **Freeze the search plan before running it.** The
  `raw/search-rounds/literature-search-plan.md` file already exists in the
  workflow; writing and freezing it *before* the first query is lightweight
  pre-registration, essentially free, and materially strengthens the method's
  story.
- **Disclose machine screening.** In human rapid reviews, screening is human.
  Here, triage is LLM-assisted: the PRISMA-style flow accounting needs a column
  recording who/what made each screening decision and the human spot-check rate.
  This is exactly the transparency RAISE 1/3 call for.
- **Two labeled regimes** (see roadmap): a *convenience* path (knowledge base,
  teaching, exploration) and a *defensible* path (frozen search plan, flow
  accounting, exclusion reasons). Every synthesis page is labeled with the regime
  that produced it, so any reader — co-author, reviewer, student — knows what they
  are looking at.

---

## 5. Roadmap

Sourced from two independent model critiques, merged. Notes on the merge: the
second model contributed the search-regime fork, retraction checks, and named
sign-off (adopted; sign-off tiered to avoid rubber-stamping at scale); its
`confidence:` field proposal was revised to a *derived* metric, since LLM
self-reported confidence is poorly calibrated. The first critique's items on
contamination linting, script bugs, provenance frontmatter, enforcement,
anchoring, and copyright survive unchanged. The combined shape: one model's items
make **trust legible to outsiders** (sign-offs, regime labels, retraction flags,
disclosures); the other's make **error rates real and small** (anchors, audits,
decorrelated reads, bug fixes). The method needs both — a measured error rate
nobody attests to is as weak as an attestation nobody measured.

### Cross-cutting principles

- **Decorrelate verification.** The writer never checks its own work. Ladder of
  independence: different model family > different Claude tier > fresh-context
  same model. In a Claude-only configuration, Opus-verifies-Sonnet is real but
  partial decorrelation — documentation should say so rather than imply
  independence that isn't there.
- **Fork the regimes.** Convenience path vs. defensible path (§4); every synthesis
  labeled with its regime.

### Tier 1 — the verification ladder (sequenced by dependency)

- [x] **1. Claim anchors with an enforcing lint.** Every load-bearing claim in
  `## Key results` — and, per §3, every *methods parameter* a study design might
  depend on — carries a verbatim quote anchor with location (e.g.
  `> "N = 42 children (M age 8.3)" (p. 4)`). The lint **fails** on unanchored
  statistics, not merely reports them. First, because it makes every downstream
  check cheap: without anchors, all verification is a full re-read.
- [x] **2. Measured fidelity audit with a rubric.** Sample K source pages per
  ingest wave; a decorrelated reader re-reads the *raw paper* and scores the page:
  numbers correct · direction correct · scope correct · nothing fabricated. Error
  *history* appends to `log.md` (snapshot); the *current* rate sits in
  `overview.md`'s header (living). Breaching a threshold triggers a full-wave
  audit. This converts "accurate" from an assertion into a tracked metric.
- [x] **3. Tiered second reads.** Routine **dual extraction** of load-bearing
  fields at ingest (two passes — different model or fresh context — mechanical
  diff; disagreement is a free hallucination detector). A targeted **adversarial
  second reader** (different model, instructed only to find page-vs-source
  discrepancies) for high-stakes pages: anything feeding an experimental-design
  decision, a manuscript claim, or a gap claim.
- [x] **4. Synthesis-side checks.** (a) **Citation-support lint**: for each
  claim–citation pair in a synthesis, verify the cited page actually supports the
  claim — the only check that catches training-knowledge bleed; flag uncited
  claims. (b) **Coverage statement** on every synthesis ("based on N of an
  estimated M relevant papers; regime: convenience/defensible"). (c) Mandatory
  **Disagreements / contested** subsection — the schema must not flatten conflict
  into consensus. (d) **Derived confidence**: computed from countable structure
  (supporting pages, contradicting pages, regime label), never self-reported.

### Tier 2 — accountability infrastructure

- [x] **5. Operationalize RAISE with tiered human sign-off.** A CLAUDE.md section
  mapping each output type → required verification level → who signs. Full named
  sign-off for synthesis pages and anything feeding a manuscript or design
  decision; *sampled* sign-off for source pages (drawn by the fidelity audit).
  Per-page sign-off at scale invites rubber-stamping, which launders machine
  output with human credibility — worse than no signature. Ship boilerplate
  AI-use disclosure text for manuscripts (RAISE 3; journals increasingly require
  it).
- [x] **6. Retraction/correction checks.** `build-refman.py` already makes a
  per-DOI CrossRef call; Retraction Watch data now flows through Crossref. Flag
  retracted/corrected DOIs in the stats report; refuse to emit a retracted entry
  without an explicit override.
- [x] **7. Provenance frontmatter.** `ingested_by:` (model/version),
  `bootstrap_version:`, verification status, sign-off. Three lines per page; the
  substrate items 2, 3, and 5 write into, and the basis for tier-targeted
  re-audits (e.g. "re-audit everything a small model ingested").

### Tier 3 — mechanical hardening

- [x] **8. Enforcement and bug fixes.** `wiki-stats.py` exits non-zero on
  violations; single lint entry point; fix the four bugs in §2.4
  (citekey-collision, orphan vacuity, case mismatch, body-DOI guard); unify the
  three frontmatter parsers; validate method/concept frontmatter; `manifest.md`
  generated from a JSONL sidecar; venue map auto-populated from CrossRef.
- [x] **9. Concept-page revisit pass** after a corpus stabilizes — re-read early
  concept/method pages against the full ingested set. Counters Tier-1 ingest
  anchoring; no verification machinery above catches *framing* bias, only factual
  error.
- [x] **10. Copyright defaults.** Default-deny `raw/txt/` and `raw/pdf/` for
  paywalled content in `.gitignore`; the Quartz build-time exclusion protects the
  published site, but the bigger leak is the git repo itself.
- [x] **11. Documentation pass for positioning (§4) and use-case priorities
  (§3)** across README, bootstrap, and the CLAUDE.md template.

---

## 6. Human-validation phase (planned, summer 2026)

**Personnel:** three undergraduate research assistants, possibly one or more
graduate students, starting summer 2026.

**Sequencing decision (PI, 2026-06-11):** implement the roadmap above *first*;
then plan one or two **new wiki projects as validation testbeds** — dogfooding the
verification machinery on fresh literatures and discovering how human validation
actually works in practice before formalizing it.

Elements to consider in that planning conversation (recorded now, designed later):

- **Verification as onboarding.** A new student's first task: audit source pages
  in their project area against the raw papers using the Tier-1 fidelity rubric.
  Trains the student, orients them to the literature (use case 3 in §3), and
  generates validation data — three birds, one protocol.
- **Inter-rater design.** Two RAs independently score each sampled page so
  human–human agreement is measured; that agreement is the ceiling against which
  LLM extraction accuracy is judged. Without it, "the LLM got X% right" has no
  reference point.
- **Report against RAISE 2.** RAISE 2 is specifically guidance on *evaluating AI
  evidence-synthesis tools* — metrics, evaluation design, reporting. Designing
  the validation study to its framework makes the eventual write-up legible to
  the evidence-synthesis community and is the natural methods skeleton for a
  paper.
- **Consider pre-registering the validation protocol** (OSF) — consistent with
  the project's own freeze-before-running discipline (§4), and it strengthens the
  publishability story.

---

## 7. Decisions log

| Date | Decision | Rationale |
|---|---|---|
| 2026-06-11 | Repo under git; GitHub repo `llm-wiki-template` (aaronjnewman), **private** | History tracking and transparency for a potentially publishable method. Private because (a) not ready for outside users, (b) competitive edge while innovating. Full history becomes public at the flip, so hygiene (no secrets, no paywalled full text) applies from commit one. |
| 2026-06-11 | RAISE PDFs not committed; linked via `reference/README.md`; `reference/*.pdf` gitignored | Consultation drafts; redistribution rights not ours. Safe even if the repo is later flipped public. |
| 2026-06-11 | GitHub "template repository" flag deferred | Not meaningful while private and not ready for outside use; set when public. |
| 2026-06-11 | Use-case priority: experimental design > manuscripts > student orientation > grants | PI direction; see §3. |
| 2026-06-11 | Positioning: "documented rapid review", two labeled regimes | See §4; bake into human-facing docs (roadmap item 11). |
| 2026-06-11 | Implement roadmap before designing the human-validation projects | See §6. |

---

## 8. Next actions

1. Tier 3 item 8 (bug fixes + enforcement) and Tier 1 items 1–2 — these are pure
   code/template changes with no open design decisions.
2. Documentation pass (item 11): positioning and use-case reweighting in README,
   bootstrap, CLAUDE.md template.
3. Remaining Tier 1–2 items.
4. Then: the validation-phase planning conversation (§6).

---

## Addenda

*(Dated corrections and updates go here; the body above is frozen as written.)*

**2026-06-11 — Tier 1 and Tier 3 implemented** (same day as adoption; Tier 2
remains open). Notes beyond the ticked checkboxes:

- All five scripts now share `scripts/wikilib.py` (one frontmatter parser, one
  DOI toolkit, one manifest writer). `scripts/lint.sh` is the single enforcing
  entry point; `wiki-stats.py` classifies ERRORS (exit 1: missing frontmatter
  by page type, missing Source-file links, duplicate citekeys, unanchored
  Key-results statistics, missing synthesis Coverage/Disagreements) vs
  warnings. All four §2.4 bugs fixed and verified against a fixture wiki with
  deliberate violations (8/8 errors detected; repaired fixture lints clean).
- `ingest-clippings.py` now rejects body-scanned DOIs unless the CrossRef
  title matches the clipping title (verified live: accepts a title-matching
  body DOI, rejects a non-matching one, warns on frontmatter-DOI title
  mismatch without blocking). Venue slugs auto-derive from CrossRef
  `short-container-title`; the hardcoded map shrank to four overrides.
  `fix-clipping-authors.py` lost its NCIL-pilot hardcoded DOI map.
- Manifest: `raw/manifest.jsonl` is now the append-only source of truth;
  `manifest.md` is a generated view (`wikilib.render_manifest_md`).
- *Design addition during testing:* synthesis pages are exempt from orphan
  flagging (they are terminal documents — they cite, nothing cites them back
  except hub pages, which don't count as link sources).
- Tier 1 items 2–4 are implemented as operative workflow in the bootstrap
  (fidelity-audit protocol + rubric + log/overview accounting; mandatory
  load-bearing-field second pass + adversarial reader for high-stakes pages;
  synthesis schema with `regime:`/`confidence:` frontmatter and the
  citation-support check in the deep lint). Their first *measured outputs*
  arrive with the first ingest wave on a real project — the summer validation
  testbeds (§6) are where they get exercised.
- Positioning (§4) and use-case reordering (§3) are now in the README ("What
  this is — and isn't"), bootstrap §2 (Method positioning), §7 (two labeled
  search regimes), and the goal-specific guidance.

**2026-06-12 — Tier 2 implemented; roadmap complete except validation phase.**

- **Retraction sweep** (item 6): `wikilib.fetch_updates()` queries Crossref's
  updates registry (which carries the Retraction Watch data);
  `build-refman.py` checks every DOI on every rebuild — retracted/withdrawn
  entries are withheld with exit 3 (`--allow-retracted` emits them with a
  RETRACTED note), expressions of concern and corrections are reported but
  kept. Verified live against Wakefield 1998 (both the 2004 partial
  retraction and the 2010 full retraction detected). Since the end-of-batch
  checklist rebuilds the .bib, every batch doubles as a whole-wiki retraction
  sweep. *Deviation from the design note:* the flag lives in build-refman's
  report, not wiki-stats — the lint stays offline by design; the bootstrap
  documents the response workflow (`retracted: true` + banner + synthesis
  refresh), and the lint reminds about syntheses when it sees the marker.
- **Provenance frontmatter** (item 7): source pages now require
  `ingested_by:` and `verification:` (`none | second-pass | audited |
  human-verified`, value-validated by the lint), warn without
  `bootstrap_version:`; synthesis pages require a `human_signoff:` field
  (value may stay empty until signed). The bootstrap now carries a version
  line (**v0.3.0**, tagged) that pages stamp at ingest. The verification
  ladder updates the field: second pass → `second-pass`, fidelity audit →
  `audited`/`human-verified` + sign-off.
- **RAISE sign-off** (item 5): the bootstrap's CLAUDE.md template gains
  "Verification levels and human sign-off (RAISE alignment)" — an output-type
  → machine-verification → human-sign-off table (sampled for routine pages,
  named for high-stakes pages and syntheses, author-owned for manuscript
  text), the anti-rubber-stamp principle, the recording convention, and
  fill-in AI-use disclosure boilerplate for manuscripts.
- **Repo transferred** to the lab org:
  `NeuroCognitiveImagingLab/llm-wiki-template` (from the personal account;
  still private). Standing rule recorded in memory: lab repos default to the
  org.
- Open: Tier 2's measured outputs (sign-offs, audit rates, retraction hits in
  a real corpus) arrive with the summer validation testbeds — next step is
  the validation-phase planning conversation (§6).

**2026-06-12 (later) — README/docs revision from PI review.** PI reviewed the
README and directed a set of revisions, all applied to README + bootstrap +
scripts:

- **Models**: Fable (Mythos-class) added to the tier guidance (reserved for
  adversarial verification, deep content QA, hardest syntheses — not routine
  ingest). Documented the two-level model story: the *conversation* model is
  user-picked, but tier mixing happens through *automatic subagent routing*,
  now an explicit bootstrap instruction (§8) — matching the pilot experience
  of rarely switching by hand. Added decorrelated-verifier model guidance
  (different provider > different tier; a second-provider pay-as-you-go API
  key costs cents per audited page, so no second subscription needed) and a
  local-model assessment (unfit for adversarial review — context + reasoning
  limits, and a weak reviewer's false "verified" stamps are worse than none;
  at most a Haiku substitute). Gemini CLI added to the harness table;
  non-Claude tier examples made version-agnostic with a premium-reasoning
  tier added.
- **Costs**: Claude Pro (~$20/mo) flagged as often-better ROI than API
  pay-as-you-go, with the time-boxed-limits caveat reframed as a feature
  (forced small batches = the review cadence that catches bad extractions
  early).
- **Search**: Google Scholar demoted per RAISE-style transparency reasoning —
  citation-weighted opaque ranking, non-reproducible results, no API;
  supplementary recall net in the convenience regime only (README +
  bootstrap §7 caveat). Database suggestions made domain-conditional at
  intake instead of locked to PubMed/PsycINFO/Scholar.
- **Generalization**: new README section on what generalizes beyond human
  sciences and what to check first (article-as-unit assumption, DOI/CrossRef
  dependence, quantitative tuning of the claim-anchor detector, page-type
  vocabulary); batch-flow and ingest-tier wording de-methodsified.
- **Terminology**: "lint" retired in favor of **QA** across docs and tooling
  (`lint.sh` → `qa.sh`; report wording updated); Karpathy's original term
  kept as a one-line lineage note. (This document predates the rename and
  intentionally retains "lint" — snapshot discipline.)
- **Accessibility**: HTML section reframed as "publishing the wiki as a
  website" with Quartz as an implementation detail; pilot-project references
  anonymized (no more named ICA wiki).

**2026-06-13 — Project/repo renamed `llm-wiki-template` → `academic-llm-wiki`**
(PI decision). The GitHub repo is now
`NeuroCognitiveImagingLab/academic-llm-wiki` (still private). Live files
(README H1, `scripts/wikilib.py` user-agent, `validation/protocol.md`) updated;
the historical entries above intentionally keep the old name (snapshot
discipline — they record what was true at the time). The local working folder
was left as `_science/llm-wiki-template` for now (renaming it mid-stream would
move the session's memory path); it can be renamed separately.
