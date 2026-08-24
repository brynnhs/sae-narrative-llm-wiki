# Page-building methodology — how a paper becomes a verified wiki page

This is the human-oriented companion to the mechanics in `llm-wiki-bootstrap.md` §6. It states the **division of labour**, the **end-to-end pipeline**, and the **guardrails** that keep the two from drifting apart. It is also the repeatable instruction set the assistant follows.

**This document and the tooling it describes travel with the template.** That sentence used to be aspirational: an earlier version of this methodology asserted it while the template shipped none of the code, and a downstream wiki consequently began rebuilding a verifier that already existed elsewhere. `scripts/selfcheck.py` now enforces the claim mechanically — if this document names a script that is not in `scripts/`, QA fails.

---

## 1. The principle

Two rules, and everything below is machinery for them.

**A writer never checks its own work.** The second reader must come from a **different vendor** than the writer — different training data, different failure modes. That is the whole mechanism. A fresh-context agent from the same model family is *not* a second pass; it shares the writer's blind spots, which is exactly what decorrelation exists to break. `scripts/wiki-stats.py` enforces this: a page whose `verified_by:` resolves to the same provider as its `ingested_by:` is a QA error.

**Accuracy is measured, not assumed.** A page is trusted because a specific check ran and is recorded — not because it looks careful. Every rung of the ladder corresponds to a check that produced an artifact on disk.

---

## 2. The pipeline

| # | Step | Who/what | Output |
|---|---|---|---|
| 1 | **Source intake** | `source-intake.py` / `text-intake.py` | `raw/txt/<stem>.md` (clean full text) |
| 2 | **Author the page** | the assistant, following `CLAUDE.md`'s ingest workflow and the schema in bootstrap §6 | `wiki/sources/<stem>.md`, one verbatim anchor per load-bearing claim |
| 3 | **Structural QA** | `qa.sh` | schema violations, unanchored statistics, duplicate citekeys, broken links |
| 4 | **The floor** | `verify-page.py` (CHECK A + CHECK B) | `validation/qa-data/verify/<stem>.json` |
| 4½ | **Reconcile** | `reconcile-page.py` | per-flag verdict: auto-close / heal work-order / escalate; stamps the ladder |
| 4½b | **Heal** | `heal-page.py` (via `reconcile-page.py --heal`) | re-anchored quotes, split bundled claims |
| 5 | **Adjudicate** | whoever `CLAUDE.md` designates — a third-vendor model, or a human reader | rewrite or removal |

Steps 4–4½b run as **one command**:

```bash
scripts/floor.sh <stem>      # one page, end to end
scripts/floor.sh --all       # the whole corpus
```

`floor.sh` resolves the interpreter, sources `.env`, runs preflight, verifies, reconciles, stamps, and reports the resulting rung. It is idempotent. **Prefer it to hand-assembling the underlying calls** — see §5.

---

## 3. The verification ladder

`verification:` frontmatter, written **only** by `reconcile-page.py --write-status`:

- `none` — written, unchecked, not yet citable.
- `second-pass` — a cross-vendor re-extraction passed. The floor, and the normal steady state for a reliable page.
- `audited` — additionally included in a sampled fidelity audit that produced a measured error rate.

**The ladder moves in both directions.** `reconcile-page.py --write-status` promotes a page that passes, and **demotes** one that no longer does: if a stamped page is edited and re-verification comes back HEAL or ESCALATE, its stamp is stripped back to `none` and the reason recorded. Without this the ladder only ratchets up, and editing a verified page silently preserves an attestation that no longer holds.

**Bookkeeping sections are not claims.** `## Pages updated by this ingest` and `## Cross-references` are excluded from claim extraction — their bullets are wikilinks, and asking a verifier whether the source paper supports a statement about this wiki's own structure produces guaranteed false flags that bury the real ones.

**Never hand-set `verification:` or `verified_by:`.** The stamp is an attestation that a specific model checked this page on a specific date; writing it by hand asserts a check nobody made. QA rejects a page that claims a rung with no result file behind it.

---

## 4. The floor in detail

**CHECK A — verbatim anchors (deterministic, no LLM).** Every `> "quote"` anchor's core text must appear in `raw/txt/<stem>.md` after normalization. A quote whose core is not in the source is fabricated, garbled, or stitched together from two passages. No model is involved and no model can talk it out of a mismatch.

**CHECK B — claim re-read (LLM, different vendor).** A verifier reads the **raw source** and, for each claim plus its attached quote, judges (1) whether the source supports the claim's *specific value* and (2) whether the attached quote actually contains that value. It catches wrong numbers, reversed findings, and near-miss anchors — a quote on the right topic that does not carry the claimed figure. The verifier never sees the draft or the writer's reasoning, only the raw source and the finished claims, so it is an independent re-read rather than a rubber stamp.

Long sources are verified against overlapping windows and merged by best support: whole-paper prompts both under-recall and silently truncate.

**Choosing the verifier model.** Requirements, in priority order: (1) a **different vendor** from the writer — non-negotiable; (2) reproducible verdicts, which in practice means a model that still accepts `temperature=0`; (3) enough context and TPM headroom for one source window per call; (4) cost, last.

Measure rather than assume. The method that produced the current default: build a fixture — a short synthetic paper plus a page carrying several correct claims and a handful of deliberate defects (a fabricated quote, a wrong number whose own quote contradicts it, a near-miss anchor, a reversed finding) — then run each candidate three times and compare which defects are caught, whether clean claims are falsely flagged, and whether the flag set is identical across repeats. As of 2026-08-01 this selected `gpt-5.4-mini`: every current candidate caught every planted defect, so the decision turned on reproducibility and cost rather than accuracy. Re-run the fixture before trusting that default in a later year — model lineups age out, and a hardcoded `temperature=0` already silently locked one generation of this pipeline to a retired model family.

---

## 5. The guardrails, and why they exist

A wiki built this way is operated by an assistant running scripts, not by a person who remembers last week. That makes every implicit precondition a live hazard and every undated status claim a trap, because the failure modes are quiet:

| Command | Kind | Answers |
|---|---|---|
| `python3 scripts/status.py` | report | What state is the wiki in? What next? |
| `scripts/qa.sh` | **gate** | Does the wiki satisfy its own schema *and its own ledger*? |
| `python3 scripts/selfcheck.py` | **gate** (inside `qa.sh`) | Do the operating documents still describe the code that exists? |
| `python3 scripts/scope-check.py` | **gate** (inside `qa.sh`) | Does any claim reach further than the corpus can support? |
| `python3 scripts/rule-inventory.py` | **ratchet** (inside `qa.sh`) | How much policy is enforced by code, and how much is prose someone must remember? |
| `.githooks/pre-commit` | **gate** (automatic) | Runs `qa.sh` on every commit, so no guardrail depends on being chosen. |
| `python3 scripts/preflight.py --ping <model>` | **gate** (inside `floor.sh`) | Can the floor actually run — interpreter, keys, model? |

Each was written against a failure that actually happened:

- **`status.py`** — a wiki spent a month with 82 pages that had passed the floor and not one that recorded it. No command existed that would say so out loud. Run it at the **start of every session**: begin from what the repository reports, not from what an operating document claims.
- **The ledger cross-check in `wiki-stats.py`** — the same failure, made into an error. A page that passed but is unstamped, a page that claims a rung with no result file, and a result file that names no verifier are all now QA failures.
- **`reconcile-page.py` exits non-zero when it stamps nothing.** The original bug printed `stamped ... on 0 page(s)`, exited 0, and looked like success. **Any script that writes back should fail when it was expected to change something and did not.** Silence is not success.
- **`selfcheck.py`** — operating documents described built, running code as "to build", and named scripts that did not exist. Both are mechanically detectable, so they are checked like code. <!--selfcheck: ok --> (this list quotes the phrases the check hunts for, which is why the block is exempt from it)
- **`scope-check.py`** — at two source pages ingested, a wiki asserted what "every study" and "the field" do. The verification floor could not have caught it: it asks whether *one paper* supports a claim, and a universal quantifier over a literature is not a claim about any single paper — it is invisible to a per-paper verifier by construction. Most of the overreach also sat in `overview.md`, which the floor never reads. The check weighs totalising language against the corpus denominator, and carries a self-test of real offenders **and** real benign prose, because its first draft was almost all false positives.
- **`preflight.py`** — the floor needs a specific interpreter and a sourced `.env`; forgetting either failed confusingly and late.
- **`floor.sh`** — reconstructing "which interpreter, which flags, which order" from `CLAUDE.md` every session is a decision surface, and decision surfaces eventually get decided wrong.

**The general lesson, worth applying to anything added later: prefer adding a check that fails to adding a paragraph that instructs.** Prose is advisory to a future session and cannot notice when it has gone stale.

### Reducing the stochastic surface

An assistant generating prose is stochastic: the same instruction produces the right behaviour most times and the wrong one sometimes. Writing the instruction more forcefully does not fix that. What reduces it is moving judgement **out of generation and into verification** — anything decidable by rule is decided by a script that fails, leaving the assistant only work that genuinely requires generation.

Four mechanisms, in rough order of power:

1. **Run the gates without anyone choosing to.** `.githooks/pre-commit` runs `qa.sh` on every commit (`git config core.hooksPath .githooks`). A gate that must be remembered is a gate that will eventually be skipped.
2. **Refuse rather than warn.** `preflight.py` refuses to start the floor; `fetch-fulltext.py` refuses to run without institutional network access. A warning is advice; a non-zero exit is a constraint.
3. **Make artifacts self-describing.** `fetch-fulltext.py` stamps `network=institutional|off-network` on every status row, so a later reader cannot mistake "this connection could not reach it" for "the paper is unavailable" — the failure that produced a spurious "blocked" report. Provenance belongs in the artifact, recorded at the moment of the act.
4. **Compute the next step instead of recalling it.** `status.py` derives each paper's pipeline state from disk and prints the next legal action, so no session reconstructs the workflow order from prose and gets it wrong. `floor.sh` does the same for the verification steps.

And measure what is left: `rule-inventory.py` extracts every normative statement from the operating documents and reports how many have an enforcing check. `qa.sh` ratchets on the unenforced count, so a new prose rule fails QA until a check exists or the ceiling is raised deliberately. Some rules genuinely cannot be mechanised; the point is to know which, and to keep them few.

Two conventions that keep `selfcheck.py` honest rather than noisy:

- `<!--selfcheck: external foo.py, bar.py -->` — a document-level declaration that named scripts live upstream and are absent here on purpose. Fails if one of them ever appears in `scripts/`.
- `<!--selfcheck: ok -->` — suppress one block, e.g. a passage whose whole purpose is to say a ladder rung does *not* apply.

And: **date-stamp status claims.** "as of 2026-08-01, to build" invites a check; "to build" reads as current forever.

---

## 6. Provenance is recorded at the moment of the act

`verify-page.py` records `verifier_model`, `verifier_provider` and `verified_date` into its result file at the time it runs, and `reconcile-page.py` copies them into `verified_by:`.

This is not bookkeeping. An earlier version recorded no verifier identity, and the result was 83 result files that could never be attested to — the checks genuinely ran, but nothing could honestly say *what* had run them. The only correct fix was to run them all again; reconstructing provenance from file timestamps would have asserted a specific model on a specific date that nobody had recorded, which is indistinguishable afterwards from a real record. **Anything that will later be used to attest something must record who, what and when at creation.**

---

## 7. For new wikis

Inherit this document, `llm-wiki-bootstrap.md`, and `scripts/`. The **discipline-specific layer** — the extraction prior, the page-type taxonomy, and the choice of who adjudicates escalations — lives in each wiki's `CLAUDE.md`. A new wiki is "built the same way" by inheriting this doc plus the bootstrap and writing only its prior and page types.

When a downstream wiki improves the pipeline, **port the improvement back here**. The failure this document opens with happened because the methodology and the code lived in different repositories with nothing checking that they agreed.
