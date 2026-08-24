# academic-llm-wiki

A GitHub-template repository for building **LLM-wikis** around academic literatures, using Claude as the librarian. Designed for the NeuroCognitive Imaging Lab (NCIL) and shareable with collaborators.

## Contents

> **New here?** Jump straight to **[How to get started](#how-to-get-started)** — the rest is background you can skim.

- [How to get started](#how-to-get-started)
- [What's an LLM-wiki?](#whats-an-llm-wiki)
- [What this is — and isn't](#what-this-is--and-isnt)
- [LLM models and harnesses](#llm-models-and-harnesses)
- [How to use this template](#how-to-use-this-template) — the full search → triage → ingest workflow
- [Operations: building and using the wiki](#operations-building-and-using-the-wiki)
- [What's in this template](#whats-in-this-template)
- [Goals you can target](#goals-you-can-target)
- [Disciplines and generalization](#disciplines-and-generalization)
- [Pilot projects](#pilot-projects)
- [Versioning and contributions](#versioning-and-contributions)
- [License](#license)

## How to get started

If you've already decided to use this template, here's the short path. The rest of this README is the context behind these steps.

1. **Skim the rest of this README first.** The intake interview's answers depend on understanding the template's assumptions about scope, model tiers, costs, and workflow checkpoints — skipping straight to step 4 is tempting but produces worse outcomes (it's exactly what tripped up the pilot). See [How to use this template](#how-to-use-this-template) for the full workflow.
2. **On GitHub**, click "Use this template" → create and name your own repo → clone it locally.
3. **(If you'll clip papers)** open the cloned project root as an Obsidian vault, and install a multi-source paper-search MCP + set an Unpaywall email (Claude walks you through both — see [LLM models and harnesses](#llm-models-and-harnesses) and the bootstrap's capability-detection step).
4. **Open a fresh Claude session** in the cloned project directory (Claude Code or Claude Cowork — anything with file tools and long context).
5. **Paste the contents of `llm-wiki-bootstrap.md`** into the conversation, **answer the intake interview**, and **approve the project-initialization step** Claude proposes (this generates your project-specific `CLAUDE.md`).
6. **Proceed to the search → triage → ingest workflow.**

> Rough cost: building a ~50-paper wiki runs about **$5–20** in API usage depending on model mix and rework — or fits within a **Claude Pro subscription (~$20/month)** if you work in small batches over a few weeks (see the cost notes in the models section). The template ships tested helper `scripts/` so you don't pay tokens for mechanical file-shuffling.

## What's an LLM-wiki?

An **LLM-wiki** is a structured collection of Markdown pages — one per peer-reviewed paper, plus pages for methods, concepts, and cross-paper syntheses — with explicit wikilink cross-references between them. Once built, an LLM (Claude in our case) can read the wiki to:

- propose new experiments grounded in the literature's gaps and methodological precedents,
- interpret your own data against those precedents,
- draft a Background section for a manuscript (or a Specific Aims page for a grant),
- orient a new student to the literature behind their project,
- summarize what a field has converged on — and where it still disagrees.

The concept is due to [Andrej Karpathy](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) — "an LLM-readable wiki of human knowledge." This template adapts it for academic research, where the primary unit of knowledge is the peer-reviewed journal article.

## What this is — and isn't

The honest label for what a well-kept LLM-wiki supports is a **documented rapid review**: a literature review with recorded queries, screening decisions, exclusion reasons, and cited claims. That is a real step up from how most literature reviews behind papers and grant applications are actually done — undocumented, irreproducible, "I searched until it felt complete" — without pretending to be what it isn't.

It is **not a systematic review**. There is no pre-registered protocol (though the workflow freezes search plans before running them, which is most of the way there), no dual independent *human* screening, and no formal risk-of-bias assessment — the things that make systematic reviews take a year and a trained team. And abstract screening here is LLM-assisted, which the workflow requires you to disclose rather than bury.

The workflow makes this distinction operational with **two labeled search regimes** — *convenience* (knowledge base, teaching, exploration) and *defensible* (frozen search plan, PRISMA-style flow accounting, screening disclosure) — and every synthesis page carries the label of the regime that produced it. Verification is built in the same spirit: statistics on source pages carry verbatim quote anchors, extraction accuracy is sampled and tracked as a measured error rate, every page records which model ingested it and at what verification level, cited DOIs are swept against the Retraction Watch data on every reference-database rebuild, and synthesis pages must disclose their coverage, surface disagreements rather than flatten the literature into consensus, and carry a human sign-off field. The bootstrap allocates human verification by **objective trigger** — a sampled audit for routine pages (so signatures stay meaningful), a flag-driven check wherever the automated floor is uncertain, and a named sign-off whenever a page is actually *relied on* (a synthesis, or anything feeding a manuscript or study design) — rather than asking anyone to pre-classify a paper as "important." It also ships fill-in AI-use disclosure boilerplate for manuscripts, per the [RAISE guidance](https://osf.io/cqa82) (Responsible use of AI in Evidence Synthesis), which this template aligns with.

**Interoperability (OKF).** The wiki is structurally an [OKF](https://github.com/GoogleCloudPlatform/knowledge-catalog/tree/main/okf)-compatible bundle (Markdown + YAML frontmatter, cross-linked, git-native); we keep Obsidian `[[wikilinks]]` and our provenance/verification fields as the source-of-truth and can emit a conformant OKF export on demand (`scripts/export-okf.py`). Rationale, the field mapping, and what is preserved as OKF extensions: `design-notes/okf-assessment-2026-06-18.md`.

## LLM models and harnesses

This template was developed with Claude (Anthropic's models, primarily via **Claude Code** and **Claude Cowork**). It has **not been tested with other LLMs or harnesses**. Whether your preferred tool will work depends on capabilities, not brand — the requirements below are what matters.

### Required capabilities

To run this workflow end-to-end, your LLM + harness combination needs:

1. **Local filesystem read/write/edit** — the wiki lives on disk as Markdown files; the LLM must read existing pages and write new ones. Pure chat interfaces won't work.
2. **Long context** — practical floor is ~100K tokens; ideal is 200K+. The bootstrap prompt alone is ~3,300 words; cross-paper queries may need to load 5–20 wiki pages simultaneously.
3. **Strong agentic behavior** — multi-step planning, batch file operations, returning to the user for review. Single-turn or completion-only models won't manage the workflow.
4. **Reliable instruction-following on long structured prompts** — the bootstrap has 10 sections of instructions the LLM must execute in order.
5. **Shell / Bash access** — for batch file operations (renaming, manifest updates, dedup). Not strictly required but speeds things up significantly.
6. **MCP or equivalent extension** (optional but valuable) — for the PubMed connector (biomedical search); without it, you fall back to web search + manual citation entry.

### Picking a Claude model

Anthropic ships four model tiers, and the workflow benefits from mixing them. The rest of this README assumes you're on Claude; this is the quick guide to which model does what.

- **Claude Fable** (Mythos-class — the premium tier above Opus; highest capability, substantially higher cost) — reserve for the work where being wrong is expensive and the reasoning is genuinely hard: adversarial verification of flagged or contested pages, the deep content QA pass over a large corpus, complex cross-paper syntheses that feed a manuscript or study design, and reconciling genuinely contradictory literatures. Using Fable for routine ingest burns budget without adding accuracy a second-pass check wouldn't catch.
- **Claude Opus** (most capable of the standard tiers) — heavy lifting. Long or complex ingests (reviews, methods-dense empirical work, anything where framing matters), most synthesis pages, drafting from wiki gaps, and QA that requires cross-page reasoning ("are these two `[[method]]` pages describing the same thing under different names?").
- **Claude Sonnet** (balanced — the default) — the workhorse. Routine single-paper ingest, most queries, batch operations on already-clean material, the bulk of structural QA.
- **Claude Haiku** (fast, cheap) — mechanical and high-volume work. Triaging a 200-hit bibliography, generating filenames, frontmatter checks, dedup. Note the triage caveat: relevance screening is where selection bias enters, so Haiku-tier triage should get human spot-checks (the workflow's screening-disclosure rules cover this).

**You mostly don't switch models by hand.** There are two levels here. The *conversation* model is yours to pick (e.g. `/model` in Claude Code; Sonnet is the right default). But most tier mixing happens through *task routing*: Claude spawns subagents for bounded subtasks and assigns them an appropriate model — triage to Haiku, second-pass extraction to a different tier than wrote the page, deep-QA clusters and adversarial reviews to Opus or Fable. The bootstrap instructs this routing explicitly (§8), so it happens automatically rather than by you remembering to switch. That matches the pilot-wiki experience: tiers got mixed constantly, but almost entirely through delegation rather than manual `/model` changes.

**Models for verification (decorrelation).** The verification ladder wants the checker decorrelated from the writer, in descending strength: a **different provider** (GPT- or Gemini-class) > a **different Claude tier** (e.g. Opus checking Sonnet's extraction) > a fresh-context agent of the same model. Practical notes:

- **You don't need a second subscription.** Verification passes are bounded reads (one paper + one page), so a pay-as-you-go API key for a second provider costs cents per audited page. A reasonable setup for defensible-regime projects is: primary work on Claude (subscription or API), plus a second-provider API key used only for verification. A second $20+/month subscription only pays off if you're doing heavy cross-provider work for other reasons.
- **Local models (Ollama / LM Studio) are not a substitute for the adversarial reviewer.** Full page-vs-paper review needs both long context (a complete paper plus the page) and frontier-grade reasoning about scope and overclaim — current local models fall short on both, and a weak reviewer producing false "verified" stamps is worse than no reviewer. The one verification subtask a local model could do — checking that quoted anchor text appears in the source with matching numbers — is mechanical enough that a script does it better. Treat local models as a last-resort Haiku substitute, never as the safety net.

If you only have access to one model (e.g. a single-model API key or a fixed plan), pick **Sonnet** — it's the right default and degrades least gracefully when forced to cover the other tiers' work. You lose decorrelated-by-model verification; compensate with fresh-context second passes and a higher human-audit rate.

### What's tested vs what should work

| Harness | Status | Notes |
|---|---|---|
| **Claude Code** (terminal CLI) | ✅ Tested | Primary development environment. Long context, MCP, file tools, Bash. |
| **Claude Cowork** (desktop) | ✅ Tested | Used to build the NCIL ICA wiki. Same capabilities; nicer UI. |
| Claude.ai web (free tier) | ❌ Won't scale | No persistent filesystem; artifact-based work doesn't manage 50+ wiki pages. |
| Claude.ai web (paid, with Projects) | ⚠️ Small projects only | File uploads + Projects feature; OK for 10–20 papers, cumbersome at scale. |
| Cursor + Claude / GPT-5 | ⚠️ Likely works (untested) | Has file tools, long context, agentic mode. The workflow is model-agnostic in principle; Cursor's IDE-bound model is fine for this. |
| ChatGPT 5 (web, Plus) with Code Interpreter / Projects | ⚠️ Works with friction (untested) | File persistence is finicky on the web; expect repeated upload/download cycles. |
| Codex CLI (OpenAI's terminal harness) | ⚠️ Likely works (untested) | Function calling + long context; should be compatible. |
| Gemini CLI (Google's terminal harness) | ⚠️ Likely works (untested) | File tools, very long context, agentic mode. Subagent model-routing guidance in the bootstrap is Claude-flavored and would need adapting. |
| Aider, Continue.dev, Cline, Roo (VS Code extensions) | ⚠️ Likely works (untested) | Agentic IDE assistants with file tools. The Bash step may need adaptation. |
| **GitHub Copilot Chat** (in VS Code / JetBrains) | ⚠️ Will struggle | Designed for code completion + chat-about-code, not multi-step file-system-spanning agentic work. Possible for single-paper ingestion; not realistic for batch operations. |
| **Microsoft 365 Copilot** (chat UI only — current Dalhousie institutional access) | ❌ Won't work | Chat-only surface: no local filesystem read/write, no Bash, no agentic loop over files. Can answer questions about a pasted-in page but cannot maintain a wiki on disk. Use the chat for one-off literature questions, not for building the wiki. If/when M365 Copilot adds agentic file-tool access (it's on Microsoft's roadmap), revisit. |
| Local models via Ollama / LM Studio (Llama 3, Qwen, Mistral, etc.) | ❌ Will struggle | Context windows usually 4K–32K (too small for cross-paper queries); instruction-following on long structured prompts substantially weaker than frontier models. Worth trying only for very small projects (<10 papers). |

### Non-Claude models: tier expectations

The Fable / Opus / Sonnet / Haiku split above maps onto rough capability tiers across providers. If you're using a non-Claude model, set expectations by which tier it belongs to:

- **Premium reasoning tier** — Fable/Mythos-class. Other providers' top reasoning offerings (the "pro"/"ultra"/extended-thinking tiers). Same role: adversarial verification, deep content QA, the hardest syntheses.
- **Frontier tier** — Opus-class. Examples (untested here): GPT-5-class flagships, Gemini Pro-class, the largest open-weight reasoners. Should handle complex-paper ingest and cross-page synthesis at roughly Opus reliability.
- **Mid tier** — Sonnet-class. Examples: the providers' balanced default models; large open-weight models in a long-context harness. Fine for routine single-paper ingest and queries. Expect more review-and-fix per ingest, and visibly weaker synthesis. Avoid asking this tier to do the cross-page reasoning tasks (deep QA, big syntheses, drafting from gaps) — break those into smaller, more explicit sub-tasks instead.
- **Small/fast tier** — Haiku-class. Examples: the providers' "mini"/"flash" models, smaller open-weight models. Triage, mechanical checks, dedup, filename generation. Do **not** try to ingest papers with these — the page quality won't be recoverable downstream.

Two practical implications:

1. **Many non-Claude harnesses default to a single model.** If yours does, pick at least mid-tier and accept that you'll lose the speed-and-cost benefit of routing mechanical work to a cheaper model.
2. **Local / small models alone will not work for ingest** at any reasonable scale. They can be useful as a Haiku-tier helper alongside a frontier or mid-tier model handling the writing — but not as the sole model.

The capability-detection step at the start of the bootstrap will ask the model what it can do; that gives you a sanity check before committing a literature search to a tool that can't follow through.

### For lab members on institutional free-tier LLM access

Two situations come up regularly at Dalhousie:

**Microsoft 365 Copilot (chat UI).** Dalhousie's current M365 Copilot access is chat-only — no agentic file tools, no Bash, no ability to maintain a wiki on disk. **Don't try to build the wiki here.** It's still useful as a sidekick: ask it one-off questions about a paper you've pasted in, get plain-English explanations of a method, or draft a paragraph you'll edit by hand. But the wiki itself has to live in a tool with filesystem access. If M365 Copilot gains agentic file capabilities (Microsoft has signalled this is coming), revisit.

**GitHub Copilot Chat (Student, Pro, or institutional).** Copilot Chat is **not the right tool** for this workflow either. It's designed for code completion and chat-about-your-code, not the kind of file-system-spanning agentic work this template requires. You'll waste effort fighting the interface. If you want to use your Copilot access anyway:

- Install **Continue.dev** or **Cline** (free VS Code extensions). Both are agentic IDE assistants that can route to your Copilot models or your own API keys.
- Expect to do more manual file management than a Claude Code session requires.
- Plan to ingest paper-by-paper (not the optimized tier-batched workflow); the model's reduced context and weaker long-instruction-following will make batch operations error-prone.
- Budget more user-review time per ingest.

**If you don't have Claude access through your institution:** free claude.ai accounts work for very small projects (single-digit paper counts). For everyone else the realistic comparison is:

- **Claude Pro (~US$20/month)** — usually the better ROI for building a wiki. The catch is time-boxed usage limits: you'll hit them mid-batch if you try to power through, so plan small batches spread over days or weeks. That constraint is secretly a feature — the workflow's checkpoints assume you review each batch before the next, and a forced pause is when you actually catch a bad extraction early instead of discovering it baked into twenty downstream pages.
- **Pay-as-you-go API key** — building a 50-paper wiki runs roughly $5–20 of usage depending on model mix (Sonnet-heavy with some Opus/Haiku; Fable only for escalated verification and the hardest syntheses) and rework. No time-boxing, but also no forced cadence — impose your own batch-review discipline.
- Either way, a **second-provider API key** for decorrelated verification adds cents per audited page (see "Models for verification" above).

### Contributing back

If you successfully use this template with a non-Claude harness, please open a PR or issue with notes on what worked / didn't. The table above should grow into a community-validated reference rather than staying speculative.

## How to use this template

1. **On GitHub**: click "Use this template" → create a new repo for your project. You'll give it a new name under your personal GitHub account.
2. **Clone** the new repo (the one you made and named, not the template) locally to a working folder.
3. **Open Claude** — claude.ai, Claude Code, or Claude Cowork. Anything with file tools and a reasonably large context. Sonnet is a fine default for the conversation; heavier and lighter models get pulled in automatically for the subtasks that need them — see [LLM models and harnesses](#llm-models-and-harnesses) above.
4. **Paste the contents of `llm-wiki-bootstrap.md`** into a fresh conversation.
5. **Answer the 10 intake questions** Claude will ask. Claude then:
   - confirms what tools are available in your session,
   - initializes the project (the folder structure is pre-built; Claude writes the project-specific `CLAUDE.md`),
   - proposes a literature-search strategy.
6. **Iterate**: search → triage → ingest in optimized order → review → repeat.

## Operations: building and using the wiki

Karpathy's original LLM-wiki post described three operations: **ingest**, **lint**, and **query**. This workflow keeps all three but calls the middle one **QA** — what began as link-checking has grown into a multi-layer quality-assurance pass (automated checks, fidelity audits against the original papers, a deep content review), and "lint" both undersells that and means nothing to anyone who isn't a programmer. The workflow also extends Karpathy's trio at both ends — explicit **search/triage** before ingestion, and **synthesis** as a distinct kind of query that produces keepable pages. Once your project is bootstrapped, this is how you actually work with it.

### 0. Search and triage (deciding what to ingest)

Before ingesting anything, you need a queue. Claude helps you:

- **Run multi-query searches.** A single query rarely covers a literature; Claude proposes 3–6 complementary queries (e.g. one on the core method, one on its applications, one on competing methods) and runs them against PubMed / PsycINFO / Google Scholar.
- **Build a bibliography file.** Hits get written to `raw/search-rounds/bibliography_<date>.md` with clickable DOIs, author/year, journal, abstract. Keep this as a working artifact — you'll come back to it.
- **Triage with Claude's input.** Claude reads abstracts and proposes a tiered ingest queue: which papers are foundational vs incremental, what to skip, what to defer. You override freely; Claude is a research assistant, not a gatekeeper.
- **Curate a `to-clip-<batch>.md` queue.** This is the durable shortlist with rationale per paper, grouped into ingest tiers. Cross things out as you go.

### 1. Ingest

The unit of ingestion is one peer-reviewed paper → one wiki page in `wiki/sources/`. New methods and concepts encountered along the way spawn their own pages in `methods/` and `concepts/`.

**Single-paper flow.** For each paper:

1. Stage the source (PDF or Markdown clipping) in `raw/`.
2. Claude reads it, identifies what it contributes (method, finding, validation, review).
3. Claude proposes a filename, page type, frontmatter, and outline.
4. You confirm or adjust.
5. Claude writes the page with proper wikilinks to existing methods and concepts — and a **verbatim quote anchor under every key statistic and design-relevant parameter**, so any number is checkable without re-reading the paper.
6. A **second, independent pass** (a decorrelated agent that reads only the paper, never the draft) re-derives the load-bearing numbers and diffs them against the page — disagreement is a free hallucination detector.
7. Claude flags any new methods/concepts that need their own pages and queues them.
8. Claude updates `index.md`, `log.md`, the manifest (`raw/manifest.jsonl`, with `manifest.md` regenerated from it), and rebuilds `refman/references.bib`.
9. `scripts/qa.sh` exits clean — unanchored statistics, missing frontmatter, and duplicate citekeys are errors, not suggestions.
10. Commit.

**Batch flow.** When ingesting 5+ papers, order matters for both token cost and quality:

- **Short before long.** Brief papers first build the vocabulary that long reviews will reference.
- **Dependency-free before dependency-rich.** Ingest the paper that introduces a method, instrument, framework, or key concept before the papers that apply or extend it.
- **Single-topic before multi-topic.** A focused study is cheaper context for Claude than a sprawling review.
- **Independent before extensions.** Foundational papers before incremental work that builds on them.

The "dependencies" here are whatever pages later papers will want to link to — named methods in a methods-heavy literature, but just as well theories, populations, paradigms, or canonical arguments in other kinds of literature. The bootstrap codifies a 5-tier batching pattern; lean on it for any queue larger than ~5 papers.

### 2. QA: making sure the wiki is right

Three layers, from cheapest to deepest. Run the first constantly, the second on every ingest wave, the third after major growth.

**Structural QA** (`scripts/qa.sh` — the single entry point, and it *enforces*: errors make it exit non-zero and block the batch):
- **Errors**: missing required frontmatter (all page types), missing `Source file:` links, **duplicate citekeys**, **unanchored statistics** in Key results, synthesis pages missing their Coverage/Disagreements disclosures.
- **Warnings**: broken/deferred wikilinks, orphans (counted from content pages only — the index linking everything doesn't count), case-mismatched links, DOI-less sources, plus the stub-promotion backlog (deferred `[[links]]` that crossed ~3 inbound refs and should become real pages).

**Fidelity audit** (per ingest wave): a random sample of new source pages is re-read against the *raw papers* by a decorrelated reader and scored on a four-point rubric — numbers, directions, scope, fabrication. The error rate is tracked in `overview.md` and logged over time; a failed sample escalates to auditing the whole wave. This is what turns "the wiki is accurate" from an assumption into a measured property.

**Deep content QA** (a critical *read*, run every ~30 sources): Claude splits the corpus into thematic clusters, reads each in full (in parallel), and hunts substance bugs — stale superlatives an "only/first" claim a later paper falsified, the same study cited with different Ns on different pages, overclaims relative to the source, leftover ingest-time notes — plus a **citation-support check** on synthesis pages (does each cited page actually support the claim?), which is what catches the model quietly blending its training knowledge into "wiki-sourced" answers. It flags judgment calls to you rather than deciding unilaterally.

A clean wiki queries far better than a messy one. Don't skip this step.

### 3. Query and synthesize

This is where the wiki earns its keep.

- **One-off queries.** "What's the consensus on X?" "Which papers compare A and B?" "What sample sizes have been used to validate method M?" — Claude reads the relevant subset of pages and answers in chat. Nothing is written.
- **Synthesis queries.** "Write a synthesis page on the deep-learning EEG denoisers in the wiki." Claude produces a new page in `wiki/syntheses/` that lives alongside the source pages and links into the same graph. These compound over time and are often the most valuable artifacts.
- **Goal-conditioned queries.** Tied to the goals you set during intake — drafting a Specific Aims page, proposing new experiments grounded in the literature's gaps, interpreting your own data against methodological precedents, building a teaching sequence. These also often become keepable pages.

### Cadence

After 20–30 ingested papers the wiki becomes a useful research instrument. After 50+, it's an asset. A typical rhythm:

- **Build phase (weeks 1–4):** heavy ingest, light query. Get to ~30 papers.
- **Synthesis phase (weeks 5+):** ingest tapers; synthesis pages start accumulating. Use the wiki for grant work, paper drafts, data interpretation.
- **Maintenance (ongoing):** new papers as they're published; periodic QA passes; revisit syntheses when the field moves.

### Writing & citing from the wiki

Because the point is to support scientific writing, every ingest also updates **`refman/references.bib`** — a BibTeX database (citekeys like `mimeau2018reading`) you can `\cite{}` directly in a manuscript. It's regenerated from each source page's DOI, so it never drifts from the wiki. BibTeX imports natively into Zotero, Mendeley, Papers, and EndNote.

### Publishing the wiki as a website (optional)

You can turn the wiki into a **website** — browsable pages with working links, full-text search, and a visual map of how everything connects — either privately on your own machine or shared publicly with collaborators, students, or the world. You don't need this day to day (Obsidian or any Markdown editor reads the wiki fine); it's for comfortable reading and for sharing with people who shouldn't need special software. Under the hood it uses Quartz, a static-site generator built for exactly this kind of vault, and the wiki is compatible with it by design — nothing about your files changes. Run `scripts/add-html.sh` for a local live-updating site, or publish a knowledge-pages-only public site (the raw paper text is excluded from the build for copyright safety; source links resolve to DOIs instead). You don't have to decide up front — turn it on whenever you want it. See bootstrap §10.

## What's in this template

<!--selfcheck: external ingest-clippings.py -->

- **`llm-wiki-bootstrap.md`** — the bootstrap prompt to paste into Claude.
- **`scripts/`** — tested Python tooling that ships with the template; the **core is stdlib-only** (all built on a shared `wikilib.py`, so they can't drift apart in how they parse the same files), with one clearly-marked optional extra (`text-intake.py`, see `requirements-optional.txt`):
  - `floor.sh` — **the verification floor as one command**: preflight → `verify-page.py` → `reconcile-page.py --write-status` → report the resulting rung. Idempotent; `--all` for the corpus. Prefer this to hand-assembling the underlying calls.
  - `verify-page.py` — the decorrelated second pass: **CHECK A** deterministic verbatim-anchor match against the raw source (no LLM) + **CHECK B** a *different-vendor* model re-reading the raw source against the page's finished claims. Records which model verified, so the result can be attested to.
  - `reconcile-page.py` — the frozen, LLM-free classifier that resolves each flag to auto-close / heal work-order / escalate, and (with `--write-status`) stamps `verification:` + `verified_by:`. Exits non-zero if it was expected to stamp something and stamped nothing.
  - `heal-page.py` — re-anchors a near-miss quote or splits a bundled claim, validating every proposed quote verbatim-in-source before writing it.
  - `verify-method.py` — the same floor for method/concept pages.
  - `preflight.py` — refuses to start the floor unless it can work: right interpreter, `.env` loaded, key non-placeholder, verifier model reachable.
  - `status.py` — **run this at the start of every session.** The corpus ledger: pages, ladder rungs, what the floor actually did, and every place those disagree. Stdlib-only, any interpreter.
  - `selfcheck.py` — makes the operating documents unable to lie about the code: every script they name must exist, anything they describe as not-yet-existing must in fact not exist, and the ladder rungs they offer must match the schema QA enforces.
  - `qa.sh` — **the single QA entry point**; exits non-zero on errors (missing frontmatter, unanchored statistics, duplicate citekeys, missing disclosures), so it can gate a commit or an end-of-batch checklist.
  - `source-intake.py` — the keystone source-intake step (successor to the retired `ingest-clippings.py`): finalizes clipped/downloaded source text in `raw/txt/`, renames to the filename convention, appends to `raw/manifest.jsonl` and regenerates `manifest.md` (CrossRef fallback for missing fields; body-scanned DOIs are title-verified before trust). `--dry-run` first on a manual folder.
  - `fetch-fulltext.py` — Unpaywall open-access PDF retrieval into `raw/pdf/`, with classified status rows (downloaded / bot-blocked / not-OA).
  - `check-fulltext.py` — flags thin or abstract-only clips as a re-clip TODO (informational).
  - `build-refman.py` — (re)builds `refman/references.bib` from each source page's `doi:` frontmatter, retrieving publisher-clean BibTeX from CrossRef. Refuses to write if two pages claim the same citekey, and every rebuild doubles as a **retraction sweep** (Retraction Watch data via Crossref): retracted papers' entries are withheld with a non-zero exit until the source page is dealt with. Derived; run after each ingest.
  - `wiki-stats.py` — the enforcing structural QA behind `qa.sh`: page counts, error/warning classification, claim-anchor checking, and the stub-promotion backlog (≥3 inbound refs).
  - `add-source-links.py` — idempotent backfill of the `Source file:` back-link into source pages; `--check` mode for QA.
  - `fix-clipping-authors.py` — fallback author repair, usually made unnecessary by the DOI + CrossRef self-heal.
  - `add-html.sh` — optional: installs a Quartz v5 HTML layer over the wiki for reading/sharing (the wiki is Quartz-compatible by design; install only when you want HTML).
  - `foundation-finder.py` — Layer-1 seminal-foundation finder (OpenAlex backward-co-citation + forward snowball + age-normalized citations); surfaces the enforced anchor recall check. Pairs with `validation/foundation-ui/`.
  - `search-openalex.py` — OpenAlex `/works` search over direct, identified HTTP: exact hit totals (`meta.count`) for PRISMA accounting, cursor paging, reconstructed abstracts, filter syntax for date bounds and `cites:` chasing. Needs only `WIKI_CONTACT_EMAIL` in `.env` — which is also what keeps it out of the anonymous pool that 429s (bootstrap §7, *Identified API access*).
  - `search-semanticscholar.py` — Semantic Scholar `/paper/search` over identified HTTP (`x-api-key` **header**, so a URL-only fetch tool cannot use the key). Attribution required wherever its data is used; do not redistribute.
  - `search-scopus.py` — optional Scopus (Elsevier) search wrapper; needs a keyed API in `.env`. One of the multi-source search entry points (bootstrap §7).
  - `export-okf.py` — on-demand, read-only export of the wiki as an OKF-conformant bundle (never modifies the wiki); see `export-okf.README.md`.
  - `text-intake.py` — **optional (not stdlib):** best-effort full-text extraction (PMC JATS-XML → pandoc, publisher HTML → trafilatura, PDF → marker) for when a clean clip isn't available; needs `requirements-optional.txt` + `pandoc` on PATH.
- **pre-built folder structure** (the project root is the Obsidian vault root):
  - `retrieve-ui/` — local UI that matches Web-Clipper downloads (in `~/Downloads`) to screened survivors and moves them into `raw/txt/` (source intake; no `Clippings/` staging),
  - `raw/{pdf,txt,html,xml,epub}/` for source materials, plus `raw/search-rounds/` (ephemeral search memos), `raw/manifest.jsonl` (append-only ingest record; `manifest.md` is generated from it), and `raw/to-clip.md`,
  - `wiki/{sources,methods,concepts,syntheses}/` for the wiki pages, plus `index.md` / `log.md` / `overview.md`,
  - `refman/references.bib` — generated BibTeX database for citing the curated literature in your own writing.
  - `validation/` — **optional** opt-in lab-QA layer (human fidelity audit + literature-screening trail) for the *defensible* regime; a convenience-regime wiki can ignore it. Field-agnostic, with no dependency on any specific ingest engine. The only *required* QA is `scripts/qa.sh`.
- **`docs/page-building.md`** — the page-building methodology: the pipeline, the verification ladder, how to choose a verifier model, and the guardrails that keep the documents and the code from drifting apart. **The methodology and the tooling ship together** — `selfcheck.py` enforces it.
- **`CLAUDE.md`** — placeholder operating instructions at the project root; the bootstrap overwrites this with project-specific content during initialization.
- **`README.md`** — this file.
- **`LICENSE`** — MIT.
- **`.gitignore`** — sensible defaults, including **default-deny for full-text source material** (`raw/txt/`, `raw/pdf/`, etc.): the wiki cites sources by DOI so the repo works without them, and committing paywalled full text to a shared repo redistributes publisher content (and stays in git history even after deletion). Narrow the rules only for a verified open-access corpus in a private repo.

## Goals you can target

The intake interview lets you select any combination of these goals (which then shape the wiki's structure):

- **Research-knowledge base** (the basic LLM-wiki)
- **Experimental design** (the wiki as a foundation for new study ideas)
- **Data analysis support** (interpreting findings against methodological precedents)
- **Literature review for a paper** (first-pass Background section)
- **Teaching materials / student orientation** (lecture sequences, readings, concept hierarchies, onboarding reading lists)
- **Grant preparation** (Specific Aims, Background, Innovation, drafted from wiki gaps)

## Disciplines and generalization

Designed first for **human research** — biomedical, neuroscience, clinical, psychology, cognitive science, social sciences. But the search layer is mostly domain-general: the recommended multi-source MCP fronts OpenAlex, Semantic Scholar, Crossref, Europe PMC and ~20 other open, documented APIs that span all fields. During intake, Claude proposes databases to fit *your* topic rather than assuming a fixed set — PubMed/Europe PMC for biomedical, PsycINFO for psychology (institutional access), ERIC for education, arXiv/IEEE/ACM for methods-adjacent CS and stats, SSRN for economics and policy, JSTOR/Project MUSE for humanities-adjacent work.

**A note on Google Scholar.** Tempting as a catch-all, but a poor *primary* source for the defensible regime: its ranking is citation-weighted and opaque (recent and contrarian work sinks), results aren't reproducible (they vary by user, session, and time), there is no API, and you can't page deep enough to outrun the ranking bias — which conflicts with exactly the transparency the RAISE guidance asks for, and amplifies the popularity bias that LLM triage is already prone to. Use Scholar as a supplementary recall net in the convenience regime; when a search needs to be defensible, document your queries against the open APIs instead.

**What generalizes — and what to check first.** Beyond database choice, a few structural assumptions are worth checking before pointing this template at a different kind of literature:

- **Unit of knowledge.** The workflow assumes one peer-reviewed *article* per source page. Book-dominated fields (humanities monographs), preprint-dominated fields (ML, physics), and gray-literature-heavy fields (policy) can work, but conventions need adapting at intake. The schema supports DOI-less items; the tooling is happiest with DOIs.
- **DOI/CrossRef-centric tooling.** The reference database, retraction sweep, and journal-name shortening all ride on CrossRef. Coverage is excellent for STEM journals, weaker for older work, books, law, and some non-English literatures — expect more manual metadata entry there.
- **The claim-anchor checks are tuned to quantitative papers.** Automated QA detects unanchored *statistics* (Ns, p-values, effect sizes). Qualitative and theoretical literatures still benefit from quote anchors — the convention applies to any load-bearing claim — but the automated detector won't notice when they're missing, so the human fidelity audit carries more of the weight.
- **Page types assume empirical-science structure.** "Methods" and "concepts" map cleanly onto instruments/paradigms and phenomena/frameworks. Other fields should rename or extend the page types at intake (primary sources, arguments, schools of thought…) — the wikilink graph doesn't care what the types are called.

## Pilot projects

The patterns in this template were developed and refined on pilot wikis built at NCIL. The first covered ~150 papers spanning three decades of a methods-focused literature; it produces submission-quality syntheses, surfaces methodological controversies, and supports new experimental design. Lab members and collaborators can ask the maintainers for access to a pilot wiki as a worked example.

## Versioning and contributions

This template will evolve as the patterns get refined. If you find an improvement, open a PR or tell Aaron. Tag releases when the schema or workflow changes meaningfully so existing projects can decide whether to adopt.

## License

MIT — see `LICENSE`. The template itself is freely reusable; the wikis you build with it are yours.
