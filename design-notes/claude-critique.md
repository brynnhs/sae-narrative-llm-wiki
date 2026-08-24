# Critique of academic-llm-wiki (v0.3.0) — validation protocol & project

**Reviewer:** Claude (Opus 4.8), independent read with full repo access, 2026-06-13.
**Scope of review:** primarily `validation/protocol.md` (the pre-registration), read against the project's stated aims (`README.md`), the measurement instrument (`validation/rubric.md`), the pre-registered analysis code (`validation/analysis/analyze.py`), the audit schema, the two design notes, and the git history / `v0.3.0` tag state. Code-bug findings were checked by reading the source.
**Relationship to `antigravity-critique.md`:** I verified antigravity's findings against the code (its central `analyze.py` finding and the two `wiki-stats.py` bugs are real — see Part D) and then went deeper on the **research-design and pre-registration-integrity** questions, which is where I think the larger risks to the stated aims live. Where I confirm, extend, or diverge from antigravity, I say so.

---

## 0. Verdict up front

This is a genuinely strong protocol — better-designed than the large majority of LLM-evaluation studies, and unusually honest about its own power limits. The core scientific instincts are right: claim as the unit, human auditors against the *published* source, blinding to arm, a census rather than a convenience sample, a pre-committed refusal to spin an underpowered null as "no effect," and a parallel selection-bias probe (Module B). If the only question were "is the experimental logic sound?" the answer is largely yes.

But three things stand between the protocol and its stated aims, in descending order of severity:

1. **The "freeze" does not yet exist, and the named tag is wrong.** The protocol repeatedly claims it is "frozen against tag `v0.3.0`," but that tag predates the *entire* validation apparatus and even the `qa.sh` rename. As registered today it would point a reader at a commit that contains none of the materials. (Part B1 — **Major**)
2. **The pre-registered analysis script implements roughly 40% of the registered analysis plan.** antigravity caught the headline case (no clustered logistic regression); the gap is actually wider, and includes the data-flow for adjudicated scores, which has no defined artifact at all. For a study whose credibility rests on "the analysis could not have been tuned to the result," this is the load-bearing crack. (Part B2–B3 — **Major**)
3. **Two design assumptions that the headline results depend on are unstated and partly unverifiable:** the *decorrelation rung* of the second pass (which single-handedly determines what Q2 even measures), and the *cross-literature homogeneity* of the arm effect (which the "definitive pooled Q2" silently requires but the study is structurally unable to check). (Part A2–A3 — **Major**)

None of these is fatal; all are fixable before the Week-1 registration. But they should be fixed *before* freezing, not logged as deviations after.

---

## Part A — Will the protocol achieve its stated aims?

### A1. What it gets right (so the criticism below is calibrated)

- **Q1 is well-posed and answerable.** A human census against the published paper, scored claim-by-claim on a concrete four-check rubric, is the right way to turn "the wiki is accurate" into a measured quantity. Wilson CIs are the correct choice for rates near zero.
- **Blinding is taken seriously** (metadata scrubbed, sealed key, blind adjudicator, a tool that never reads the key). The *intent* is right even where the *mechanism* leaks (A5).
- **The power analysis is honest** in a way most preregistrations are not: it states the base-rate contingency out loud, names the claim counts needed at 15% vs 5%, and pre-commits to treating a low error rate as a positive result rather than a failed test (§3.4, §5.3). This is exactly the right epistemics.
- **Module B** addresses the *other* half of the trust story (did the LLM silently drop relevant papers?), which most fidelity studies ignore.
- **The DOI-authority rule and flag-and-skip** (rubric "Accessing the source paper") correctly refuse to let the pipeline-under-test (the ingested copy) become its own ground truth.
- **The triple-purpose framing** (validation + real lab wikis + RA onboarding) is efficient and means the work survives even if the statistics disappoint.

### A2. The treatment is under-specified in the one dimension that decides what Q2 measures — [new, extends antigravity §B] — **Major**

Q2's entire interpretation hinges on a parameter the protocol never fixes: **how decorrelated is the second pass from the first?** The project's own roadmap is explicit that this is a *spectrum*, not a binary — "different model family > different Claude tier > fresh-context same model," and "Opus-verifies-Sonnet is real but *partial* decorrelation" (`design-notes/2026-06-11` §5, "Decorrelate verification"). The README repeats the ladder. Yet `protocol.md` §2.3/§3.3 say only "an independent second-LLM extraction" / "a decorrelated model pass" without committing to a rung.

This is not a footnote. The measured Q2 effect is a *different quantity* depending on the rung:

- If the validation build uses a **different provider** for the second pass, Q2 estimates the best-case efficacy — which *overstates* what the typical single-subscription Claude user (the README's own modal user, who is told "if you only have one model, pick Sonnet") will get.
- If it uses **same-model fresh context**, the second pass shares the first pass's blind spots (the roadmap's own hard question 2.5.2: "same model family → shared priors → shared blind spots"), so Q2 estimates a *lower bound* and may look like "verification barely helps" for reasons that have nothing to do with the safeguard's real ceiling.

Either way, a Q2 number with no decorrelation-rung label is uninterpretable and ungeneralizable. **Fix:** pin the rung in the protocol, justify it as the rung a real defensible-regime user would run, and report it as the headline caveat on Q2. (antigravity's point B — "real-world single-model constraint" — is the same observation from the user's end; the deeper issue is that the *internal validity of the registered estimate* depends on this, not just its external validity.)

### A3. The "definitive, adequately-powered Q2" rests on an assumption the study cannot test — [new] — **Major**

The protocol leans hard on a future move: the summer SSVEP testbed is admittedly maybe-underpowered, so "the definitive, adequately-powered Q2 test **pools** these claims with the fall reading-development testbed" with "testbed included as a fixed effect" (§3.4, §5.1). Declaring this now is what is supposed to make it confirmatory rather than post-hoc. Two problems:

1. **A single arm coefficient across two literatures assumes a homogeneous treatment effect.** A testbed fixed effect lets the two literatures have different *baseline* error rates; it does **not** license a common *arm* effect. The protocol's own justification — "the second-pass mechanism is expected to behave alike across literatures" — is precisely the thing that is doubtful here, because the design note picked the fall testbed *specifically as a "varied/theoretical contrast"* to the quantitative SSVEP one (`2026-06-12` §3). The second pass re-extracts numbers, directions, and headline statistics — machinery that is far more biting on a quantitative literature than a theoretical one. So the most likely world is *effect heterogeneity*, which is exactly the world in which pooling into one coefficient is misleading.
2. **The study is structurally unable to verify the assumption it depends on.** Q4 (cross-literature comparison) is pre-declared as "descriptive (n=2 literatures — a generalization probe, **not a test**)" (`2026-06-12` §6). So the protocol will pool for the confirmatory Q2 on a homogeneity premise that Q4 simultaneously declares untestable. At minimum the pooled model must include an **arm × testbed interaction** and pre-commit to reporting it; a "definitive" common-effect estimate should not be the headline if the interaction is non-trivial.

Add to this that the pooled power is **asserted, not shown**: if the base rate is ~5%, detection needs ~900 claims/arm (§3.4); two ~50–60-page testbeds yield perhaps ~500–1200 claims/arm pooled, which clears 900/arm only at the optimistic end. "Adequately-powered" is a hope conditioned on a base rate the study hasn't measured yet. The honest framing is "*possibly* adequately powered, contingent on base rate."

### A4. The treatment dose is diluted by the audit's wider scope — biasing Q2 toward null — [new] — **Moderate→Major**

The registered endpoint is the **claim-level** error rate, pooled over *all* audited claims. But the second pass only touches a *subset* of those claims: §2.3 says Arm V re-extracts "load-bearing values (sample sizes, effect directions, headline statistics, critical method parameters)." The audit, by contrast, scores a *superset*: every Key-results statistic, every methods parameter "a future study could depend on," **and every superlative/comparative/scope claim anywhere on the page** (rubric §1).

So for a large class of audited claims — scope claims, over-generalizations, superlatives, secondary parameters — **Arm V and Arm U are treated identically** (neither gets a second read of *those* claims). Those claims carry no arm signal but sit in the denominator of the registered claim-level contrast, mechanically dragging the V−U difference toward zero. This compounds the base-rate power problem in A3.

Worse for the science: **scope/over-generalization is plausibly the dominant and most insidious LLM extraction error** (the rubric and roadmap both treat it as first-class), and it is precisely the class the number-and-direction-focused second pass is *least* likely to catch. So even a "successful" Q2 (V < U) may be a success at fixing the *easy, mechanically-checkable* errors while leaving the *hard, judgment-level* ones — which is the opposite of reassuring for the use cases the roadmap ranks as costliest (experimental design, manuscripts, student orientation). **Recommend:** pre-register a secondary Q2 restricted to the *claim types the second pass actually targets* (numbers/directions/headline stats), reported alongside the all-claims endpoint, so the safeguard is judged on the claims it can affect and the all-claims dilution is visible.

### A5. Blinding is more fragile than "by construction" implies — [new] — **Moderate→Major**

§2.2 and `validation/README.md` present blinding as near-automatic: "every page displays `verification: none` … regardless of its true arm" and the tool "never reads the sealed arm key." But the bootstrap shows the standard v0.3.0 workflow **auto-stamps `verification: second-pass`** the moment a clean diff comes back (`llm-wiki-bootstrap.md` line 450), and **records verification/audit state in `log.md` and `overview.md`** as living files (line 492: append to `log.md`, update the error rate in `overview.md`'s header, flip `verification:`). Implications:

1. **Blinding is a manual masking step layered over the tool, not a property of it.** Someone must overwrite `verification: second-pass → none` on every Arm V page. One missed page = one unblinded auditor for that page. Calling it "blind by construction" understates the operational discipline required and the failure mode.
2. **The protocol scrubs one field but the workflow writes arm-correlated state to at least three places.** §2.2 commits to masking the page-level `verification:` field. It says nothing about `log.md` / `overview.md` / the manifest, which the standard workflow populates with second-pass and audit status. If auditors can see the wiki tree (they run a tool that reads it), those files are an unblinding side-channel the protocol never closes.
3. **The builder is also the adjudicator (the PI).** §2.4 has the *builder* create and seal `arm-assignments.csv` (knows the seed and the procedure); §3.4 has the *PI* adjudicate "blind to arm." For a 50–60-page corpus, the person who generated the assignments adjudicating the disagreements is a single point where blinding rests entirely on self-discipline, and where a conflict of interest (the PI wants verification to work) meets the subjective calls (critical vs minor, error vs NA) that *directly* set the Q1 rate and the Q2 contrast. This is worth an explicit mitigation: ideally a different person adjudicates, or adjudication decisions are themselves logged and a sample re-checked.

### A6. Reconciliation can *introduce* errors, and the second-pass mechanism is under-described for a frozen pipeline — [new] — **Moderate**

§2.3 says discrepancies are "reconciled against the paper before the page is finalized," but who/what reconciles, and with what inputs, is left vague. Reconciliation necessarily compares draft-vs-second-extraction, so *something* sees both — and that step can "correct" a right value to a wrong one. The audit catches this (it scores final pages), so it is *measured* — good — but it means Arm V is not strictly "first pass + safety net"; it is "first pass + an edit step with its own error rate," and Q2 is the *net* of catches minus introductions. The protocol should say so, and the frozen pipeline should specify the reconciliation step precisely (it is the part most able to surprise you).

### A7. Statistical-rigor asymmetry between Q1 and Q2 — [new] — **Moderate**

The protocol is careful about claim-clustering for Q2 (cluster-robust SEs, §5.1) but computes Q1's error-rate CI with a plain **Wilson interval on pooled claims** (§5.1), which assumes independent claims. Claims are clustered in pages for Q1 *and* Q2 — the dependence structure is identical — so correcting it in one and not the other is inconsistent, and the Q1 CI as specified is anticonservative (too narrow). Since Q1 (the error rate with its CI) is the deliverable most likely to be quoted out of context, its CI should carry the clustering too (cluster bootstrap or a design-effect inflation). As written, *and* as coded, both Q1 and the unclustered Q2 SEs understate uncertainty.

### A8. A clean Q1/Q2 will not validate the project's *broader* aims — make the scope boundary explicit — [new] — **Moderate**

This is the most important point connecting the protocol back to "the project's stated aims." The README sells the wiki as support for **syntheses, manuscript Background sections, grant Specific Aims, experiment design, and student orientation** — and the roadmap's own diagnosis (`2026-06-11` §2.2–2.3) is that the *central* risks are the **compression cascade** (paper → page → synthesis, two lossy steps), **training-knowledge contamination** in syntheses, and **triage selection bias**. The validation protocol, by design, tests **none of these**: §3.2 scopes the unit to "a single source page's fidelity to its own paper" and explicitly puts synthesis fidelity out of scope.

That is a legitimate scoping choice, but it means the headline result — even a great one — speaks only to **single-page extraction fidelity**, the *first* compression step. It does not license claims about synthesis trustworthiness, contamination, or the consensus-vs-artifact question, which are where the costliest downstream errors (per the roadmap's own use-case ranking) actually live. Module B partially covers triage bias. The risk is that a clean "X% error rate, verification halves it" gets reported (and read) as "the wiki is validated," over-generalizing past what one source-page census can support. **Recommend** a one-paragraph "what this validates and what it does not" in the protocol's Description and in the eventual report, naming syntheses/contamination/cascade as explicitly out of scope and as the subject of future validation.

### A9. Feasibility margins are thin, and the stop-rule fallback doesn't match how auditing actually proceeds — [new] — **Moderate**

- **Margin.** §3.4 / `2026-06-12` §8: ~270 usable audit-hours vs ~240 needed for a 60-page dual census — an ~11% margin before the triple-coded subset and Module B, with Week 1 consumed by calibration and onboarding, and added latency every time a paywalled paper has to flag-and-skip and route through the PI. This is tight for an 8-week undergraduate term; the protocol's own census-or-term-end stop rule (§3.5) implicitly anticipates not finishing.
- **Fallback mechanics.** §3.5's fallback — "a stratified random sample of ≥40 pages … selected by the pre-registered analysis script's fixed random seed" — does not cohere with the data-collection model. Auditing proceeds **batch by batch in ingest order** (§3.2, §3.5: "auditors receive each batch as it is completed"). If the term ends early, the pages that *got* audited are the early-ingested ones, not a random draw — so a seeded "random sample" cannot be drawn over the audited set after the fact to recover representativeness, and drawing it over the *full* corpus would include unaudited pages with no scores. The fallback needs to be specified as "analyze whatever complete, dual-coded batches exist, with batch as a covariate," or auditing order needs to be randomized rather than ingest-ordered. As written it reads rigorous but is not executable as described.

---

## Part B — The pre-registration integrity problem

This is the cluster that most threatens the stated aim, because the *whole value* of preregistration is the guarantee in §5: "committing it before any data exist is what guarantees the analysis was not tuned to the result."

### B1. The `v0.3.0` tag does not contain the registered materials — the freeze is asserted, not real — [new] — **Major**

The protocol's integrity story is built on one sentence repeated throughout: "frozen against a tagged commit of this repository … a specific, inspectable repository state" (header; also §2.4, §7: "Template version under test: academic-llm-wiki v0.3.0 (git tag `v0.3.0`)"). I checked the tag:

- `v0.3.0` → commit `cf88f24`, dated **2026-06-12 08:47**.
- At that commit, `validation/` contains **0 files** (HEAD has 20). There is **no** `protocol.md`, `rubric.md`, `analyze.py`, audit tool, or screening tool at the tag.
- `scripts/qa.sh` **does not exist** at the tag — it was still `lint.sh`; the rename landed at `9ca7764` (2026-06-12 10:14), *after* the tag. Yet the protocol and README reference `scripts/qa.sh` as the frozen QA entry point.
- The build-pipeline scripts the experiment depends on (`wiki-stats.py`, `wikilib.py`, `add-source-links.py`) were also modified after the tag.

So a reader who checks out `v0.3.0` to inspect "the v0.3.0 workflow this protocol refers to" finds neither the workflow's current form nor any of the registration packet. The bootstrap stamps every page with `bootstrap_version: v0.3.0`, but the artifacts have drifted well past that tag. **This is not a freeze; it is a label on a pre-freeze commit.** Before registering, cut a *new* tag (e.g. `v0.3.1` or `validation-freeze-2026-07`) at the true frozen state — after the analysis-code and protocol fixes below — and repoint every "v0.3.0" reference at it. Otherwise the registration's central claim ("inspectable, frozen") is false on its face, which is the kind of thing a sharp reviewer of an AI-fidelity methods paper will check.

*(Mitigating context: the design note makes clear registration is planned for Week 1, July, so "frozen" is genuinely a future state — the documents just describe it in the present tense as if already done. The fix is to make the tag real before the present tense becomes true.)*

### B2. `analyze.py` implements ~40% of the registered §5 analysis plan — [confirms + substantially extends antigravity §2A] — **Major**

antigravity correctly flagged that the script computes an **unclustered risk difference** (`analyze.py:102`, `se_rd = math.sqrt(pV*(1-pV)/nV + pU*(1-pU)/nU)`) rather than the §5.1 "primary model: logistic regression … with page-clustered standard errors." Verified. But the gap is wider than the clustering, and it matters because §5.1 asserts the script "computes **every** statistic specified below":

| §5 specifies | In `analyze.py`? |
|---|---|
| Q2 primary: page-clustered **logistic regression** | ❌ absent |
| Q2 pooled: testbed fixed-effect logistic | ❌ absent (defer-able to fall, but still "every statistic") |
| Q1 claim-level + critical error rates, Wilson CIs | ✅ present |
| Q1/§4.3 **page-level error rate** (pages w/ ≥1 critical / pages) | ❌ absent (only a fabrication-page count) |
| Risk difference / risk ratio (95% CI) | ✅ present (but unclustered) |
| Cohen's κ | ✅ present |
| **Gwet's AC1** (the prevalence-robust cross-check) | ❌ absent |
| **Fleiss κ** on triple-coded subset | ❌ absent (only prints a reminder) |
| §5.4 inclusion/exclusion (drop calibration pages, blinding-compromised pages) | ❌ no mechanism — relies on hand-filtered input |

Note the AC1 omission is self-undermining: §5.1 adds AC1 *because* κ is unreliable when one outcome is rare, which is exactly the low-base-rate world the power section says is likely — so the one IRR statistic most likely to be needed is the one not implemented.

There is also a subtlety antigravity's framing missed that *helps* explain the drift: the **design note (`2026-06-12` §6) calls the clustered logistic regression a "robustness check,"** with risk difference/ratio as primary — and `analyze.py` matches *that*. It is `protocol.md` §5.1 that silently **promoted** the robustness check to "primary model" without anyone updating the code. So the inconsistency is really *protocol ↔ design-note ↔ code* three-way drift, and the cleanest fix may be to decide which is true (is the clustered GLM primary or a robustness check?) and make all three agree.

On antigravity's remediation (relax zero-dependency; rewrite with `statsmodels`/`pandas`): reasonable, **but** it must happen *before* the freeze/registration and the new tag (B1), not after — a pre-registered analysis script rewritten post-registration defeats the purpose. And the rewrite should close the AC1/Fleiss/page-rate/exclusion gaps too, not only the clustering.

### B3. There is no data path for the adjudicated scores the primary analyses require — [new] — **Major**

§5.1 mandates that Q1/Q2 use **post-adjudication** scores ("after the PI has resolved any disagreement") and only the IRR uses pre-adjudication scores. But:

- The audit schema (`audit-form-template.csv`) is **purely per-rater**: `page, claim_id, rater, quote_ok, …`, "one row per claim per rater." There is **no adjudication column, no adjudicated-row convention, no post-adjudication file format.** Adjudicated scores have nowhere to live.
- `analyze.py` has **no notion of adjudication.** Its docstring says "Pass every rater's file; rows are pooled" (lines 12–13), and Q1/Q2 pool *all* `--audit` rows indiscriminately. So running it as documented produces **pre-adjudication, claim-double-counted** Q1/Q2 (each co-rated claim contributes both raters' rows to the denominator) — the *opposite* of what §5.1 requires, on data the protocol says must be single-and-adjudicated.

To do what §5.1 says, the operator would have to hand-produce a reconciled one-row-per-claim file and pass *only* that for Q1/Q2 while passing the two rater files for κ — a workflow that exists nowhere in the docs, isn't enforced by the script (pass all three and Q1 triple-counts), and has no defined `rater`-column value for "adjudicated." **This is a genuine, consequential gap between `protocol.md`, the schema, and the code** — and it is more central than the clustering issue, because it determines *which numbers* feed the headline results, not just their confidence intervals. Fix: define an adjudicated-scores artifact in the schema and an explicit mode in `analyze.py` (e.g. `--adjudicated FILE` for Q1/Q2, `--raters A.csv B.csv` for IRR), and make `check-schema.py` enforce it.

---

## Part C — Cross-file inconsistencies (concrete catalog)

The user specifically asked for "inconsistencies between files or things that don't make sense." Beyond the analysis-code drift (B2), here is the catalog, each verified:

| # | Inconsistency | Where | Severity |
|---|---|---|---|
| C1 | **Sealed arm key: "held under version control" / "committed to the repository" vs "gitignored / Never commit."** Protocol §2.2 ("sealed — held under version control") and §2.4 ("committed to the version-controlled project repository … its cryptographic hash is posted") directly contradict `.gitignore` (lines 47–48: "Never commit. `validation/arm-assignments.csv`"), `validation/README.md` ("**gitignored** — it would unblind auditors"), and the design note (`2026-06-12` §4: "sealed mapping file **outside the wiki** … kept out of any shared view"). You cannot `git commit` a gitignored file, so §2.4's timestamping-by-commit integrity mechanism is incompatible with the actual setup. The conflation is real: the *file* should stay gitignored, and only a **hash** of it committed (the hash is what timestamps without unblinding). Three documents say "sealed/out-of-repo"; only the protocol says "committed." | protocol §2.2/§2.4 vs `.gitignore` / `validation/README.md` / design note | **Major** (it is the central blinding safeguard) |
| C2 | **Arm named "L" in one place, "U" everywhere else.** §2.1: "verification arm (V = second-pass verified vs **L** = QA-only)." Every other reference (§2.3, §3.3, §4.1, §5, `analyze.py`, the schema, both design notes) uses **U**. "L" is a vestige of the "ladder" naming. | protocol §2.1 | Minor (but it is in the Study-Type field that goes verbatim into OSF) |
| C3 | **Clustered logistic regression is "primary" (protocol) but a "robustness check" (design note), and is absent (code).** | protocol §5.1 vs `2026-06-12` §6 vs `analyze.py` | Major (see B2) |
| C4 | **`scripts/qa.sh` referenced as frozen, but it is `lint.sh` at the `v0.3.0` tag.** | protocol/README vs `git` (B1) | Major (see B1) |
| C5 | **"All analyses run via the pre-registered analysis script … computes every statistic specified below" is materially false** — the script computes a minority of §5. | protocol §5 vs `analyze.py` | Major (see B2) |
| C6 | **Post-adjudication scores required, but no adjudicated artifact or code path exists.** | protocol §5.1 vs schema vs `analyze.py` | Major (see B3) |
| C7 | **"Blind by construction" vs a workflow that auto-stamps `verification: second-pass` and logs verification state to `log.md`/`overview.md`.** Blinding is a manual override of the tool, and side-channels (log/overview) are unaddressed. | protocol §2.2 vs `llm-wiki-bootstrap.md` lines 450/492 | Moderate→Major (see A5) |
| C8 | **"SSVEP facts are settled enough to serve as ground truth for the audit" conflates two ground truths.** The audit measures *fidelity to the paper* (rubric: "does the page say what the paper says," explicitly **not** whether the paper is correct). A literature's *settledness* is largely irrelevant to a fidelity audit — you can audit fidelity to any paper. (Settledness *does* help auditors judge **scope/over-generalization** claims, which is the real reason a mature quantitative literature is a good testbed — so the justification is right but the stated rationale is the wrong one.) | protocol §1.1 vs rubric §intro | Minor |
| C9 | **`audit-form-template.csv` header vs the design note's enumerated columns.** Design note §5 lists "(page, claim-id, RA, quote-ok, number-ok, direction-ok, scope-ok, severity, notes)" — omitting `fabrication` and `minutes`, which the canonical CSV includes. The CSV is canonical, so this is drift in the prose, not the instrument. | `2026-06-12` §5 vs `audit-form-template.csv` | Minor |
| C10 | **Heading detection: exact-match QA vs prefix-match audit UI** (antigravity §D, confirmed). `wiki-stats.py:84` requires `^##\s+Key results\s*$` (exact), while the audit UI matches `startswith("key results")` — so a page titled `## Key results (quantitative)` would have its claims enumerated for auditing but skipped by anchor-QA. Means a page can pass structural QA yet present claims the QA never validated — which matters because "structural QA only" is the *definition* of Arm U. | `scripts/wiki-stats.py` vs `validation/audit-ui/server.py` | Moderate |

---

## Part D — On the antigravity critique (for side-by-side reading)

Since both critiques will sit in the repo, here is my read of antigravity's, having verified its claims in the code:

- **§2A (no clustered logistic regression in `analyze.py`)** — **Correct and important.** I extend it in B2/B3: the gap is wider than clustering, the protocol↔design-note↔code drift explains *how* it happened, and the adjudication-data-path gap (B3) is arguably a bigger problem than the clustering itself.
- **§1A (power / base rate)** — Correct and already the protocol's own stated position; I'd add the *dilution* mechanism (A4) and the *decorrelation-rung* dependence (A2), which are the parts the protocol hasn't internalized.
- **§1C / §2B (quantitative-tuned anchor QA; `wiki-stats.py` windowing bug)** — **Confirmed.** `unanchored_stats` (`wiki-stats.py:102`) builds `window = [i-1] + lines[i+1:i+3]`, so an unanchored statistic adjacent to an anchored one borrows its neighbor's `>` line and is silently passed. Real, bounded (the human page-sweep is a backstop), and relevant because it weakens the very "structural QA" that *is* Arm U.
- **§2C (name parsing: lowercase particles; "Family, Given" surname; suffixes)** — Plausible and worth fixing, but lower-stakes than antigravity implies: per the script's design these paths are the **offline / `--no-crossref` fallback**; the live workflow self-heals names from CrossRef via DOI (`2026-06-11` addendum). It is a robustness nit, not a data-integrity threat to the validation.
- **§2D (section-detection divergence)** — Confirmed (my C10).
- **Where I diverge:** antigravity frames the project as "exceptionally rigorous" with a few code bugs to patch. I agree on rigor, but I think the **bigger risks are at the protocol/registration layer** (B1 freeze-not-real, B3 adjudication-path, A2 decorrelation-rung, A3 pooling-homogeneity) rather than in the scripts — and those won't be caught by code review because they are design and document-consistency issues. antigravity's remediation list is sound but should be *gated before the freeze and the re-tag*, which its plan doesn't emphasize.

---

## Part E — Prioritized fixes before Week-1 registration

**Must-fix before freezing (they touch the registration's validity):**

1. **Make the freeze real (B1/C4).** Apply the fixes below, then cut a new tag at the true frozen state and repoint every "v0.3.0 / git tag v0.3.0 / qa.sh" reference. Verify `git ls-tree <newtag> validation/` is non-empty.
2. **Reconcile the analysis plan with the code (B2/C3/C5).** Decide whether the clustered logistic GLM is primary or a robustness check; implement *that* plus AC1, Fleiss, the §4.3 page-level rate, and the §5.4 exclusion logic; rewrite `analyze.py` (the `statsmodels` route is fine) *before* registration. Then re-assert §5's "computes every statistic" only if true.
3. **Define the adjudicated-data path (B3/C6).** Add an adjudicated-scores artifact to the schema and explicit `--adjudicated` / `--raters` modes; have `check-schema.py` enforce it; fix the docstring so the documented invocation matches the §5.1 post-adjudication rule.
4. **Fix the sealed-key contradiction (C1).** Pick one mechanism — gitignore the file, commit only its SHA-256 — and make protocol §2.2/§2.4, `validation/README.md`, and `.gitignore` say the same thing.
5. **Pin the decorrelation rung (A2)** in §2.3/§3.3 and label Q2 with it.
6. **Pre-commit the pooled Q2 to include an arm × testbed interaction (A3)** and reframe "definitive, adequately-powered" as base-rate-contingent.

**Should-fix (strengthen the result / prevent over-reading):**

7. Pre-register the targeted-claims secondary Q2 (A4); add clustering to Q1's CI (A7).
8. Close the blinding side-channels (A5): commit to scrubbing `log.md`/`overview.md`/manifest too, state who scrubs and how it's verified, and ideally separate builder from adjudicator (or log + spot-check adjudication).
9. Make the stop-rule fallback executable (A9): randomize audit order *or* re-specify the fallback as "complete batches, batch as covariate."
10. Add the "what this validates / what it does not" scope paragraph (A8); fix "L"→"U" (C2) and the ground-truth framing (C8).

**Nice-to-have:** the `wiki-stats.py` windowing fix and heading alignment (C10, antigravity §B/§D); the name-parsing robustness (antigravity §2C); a stated rater-qualification gate coming out of Week-1 calibration (the protocol mentions calibration but never says what happens if a rater fails it).

---

## Open questions for the PI — RESOLVED 2026-06-13

PI answered these on 2026-06-13; resolutions drive the revision plan in
`design-notes/2026-06-13-protocol-revisions-and-restructuring.md`. Summary:

1. **Decorrelation rung (A2):** **different *provider*** for the second pass
   (strongest rung). Protocol will state results do **not** generalize to other
   first/second-pass model pairings. *(Build wrinkle: a cross-provider second
   pass likely needs a small API-call step the Claude-only workflow lacks — see
   plan §7.)*
2. **Adjudication (B3, A5):** gaps are real → patch the data path/schema (plan
   §4). **Adjudicator = Colin** (co-author, *not* the builder) → breaks
   builder=adjudicator; residual co-author COI handled by arm-blinding (protects
   Q2 structurally) + a re-adjudication audit on a ~15–20% sample.
3. **Freeze timing (B1):** **nothing is frozen yet**; freeze after Wed
   2026-06-17 lab meeting + Colin input. **Increment to v0.4.0** and cut the
   real tag at the true frozen state — "v0.3.0" labeling is stale.
4. **Auditor environment (A5/C7):** prior plan was per-RA branches; hardened to
   a **one-way, history-free, scrubbed audit distribution** (no build history /
   sealed key / `log.md`/`overview.md`) + a blinding self-test (plan §5).
5. **Scope (A8):** **yes — single-page extraction fidelity is the intended
   ceiling.** Plus a larger structural decision: **separate the product
   (template) from the research (per-study repos)**, and treat the SSVEP wiki as
   its own study/paper (reading-dev separate). This **decouples Q2 from the
   fall-pooling power fix → Q2 reframed** (Q1 primary-confirmatory; Q2
   secondary-estimation; confirmatory pooled Q2 → later cross-study
   meta-analysis). See plan §2–§3.
