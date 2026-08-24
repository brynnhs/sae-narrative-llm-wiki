# Human-validation phase — plan (summer + fall 2026)

**Status:** draft for PI review; becomes the basis of the OSF pre-registration.
**Document discipline:** living until pre-registration freezes the protocol;
after that, changes go in dated addenda only.

**Decided 2026-06-12 (PI):**
- **Summer testbed = SSVEP design & analysis** (quantitative, mature, directly
  relevant to the lab's applied SSVEP-BCI work; Maddy & Hamang already know the domain).
- **Fall testbed = reading development in children** (varied/theoretical
  contrast literature), run as a student project; re-ingested under v0.3.0
  (prior pre-enhancement work is a search/triage head start, not reusable
  pages).
- **EEG–LLM alignment is NOT a validation testbed** — too new/emerging for a
  stable error-rate measurement. Build it separately as a convenience-regime
  wiki to support the fall NSERC application; it gets the v0.3.0 tooling
  without the experimental burden.
- New OSF project for the pre-registration. Screening-recall module: **in**.
- Staffing (see §8): 2 paid full-time RAs (**Maddy, Sachin**, ~4 h/day each on
  this project), 1 volunteer (**Isabela**) for third-coding/overflow, 1
  domain-expert volunteer (**Hamang**, a few h/week), occasional other lab
  members. Adjudicator = PI; grad student TBD.
- Dates (assumed, pending confirmation): **6 Jul – 28 Aug 2026** (8 weeks).

**Open slots (PI to fill):** confirm RA start/end dates · OSF project home URL
· final SSVEP corpus size target (§3).

---

## 1. What this phase is for

The template (v0.3.0) claims that its verification machinery makes LLM
extraction *measurably* trustworthy. This phase tests that claim with humans,
producing: (a) a measured extraction error rate with human inter-rater
context, (b) a test of whether the second-pass verification step actually
reduces errors, (c) a production SSVEP wiki the lab needs anyway, and (d) the
empirical core of a methods paper, reported against RAISE 2's evaluation
framework. The fall reading-development testbed extends generalization and —
importantly — supplies the statistical power the single summer testbed lacks
for the second-pass comparison (§6).

## 2. Claims under test

- **Q1 (primary): What is the extraction error rate?** Page-level and
  claim-level, scored on the fidelity rubric (numbers · directions · scope ·
  fabrication).
- **Q2 (primary): Does second-pass verification reduce errors?** Within each
  wiki, source pages are randomized: ~half receive the full verification
  ladder (independent second-pass extraction + reconciliation), half receive
  only structural QA. Auditors are blind to arm. **Powered by pooling the
  summer (SSVEP) and fall (reading-dev) testbeds** — see §6 for the honest
  power analysis; the summer alone gives a first estimate that may be
  underpowered if the base error rate is low.
- **Q3: What is the human ceiling?** Inter-rater agreement between paired RA
  auditors (Cohen's κ; Gwet's AC1 as the prevalence-robust check) — the
  reference against which "the LLM was X% accurate" means anything.
- **Q4 (fall): Does the error rate generalize across literature types?**
  SSVEP (quantitative) vs reading-development (theoretical) — descriptive
  cross-literature comparison once both testbeds exist.

## 3. Testbeds

Both wikis are built with the standard v0.3.0 workflow, on literatures **the
lab needs anyway** — the audit work is identical either way, so validation
leaves behind real research instruments.

- **Testbed A — SSVEP design & analysis (summer).** Quantitative-heavy and
  mature: exercises the claim-anchor machinery where it is strongest
  (statistics detected and enforced by automated QA), and the literature is
  settled enough to have real ground truth for an error-rate measurement.
  **Target size: 50–60 source pages** (≈60–75 papers ingested incl. those
  triaged out), with a stretch to ~70 if audit pace allows (more claims =
  more Q2 power). Construction is Claude-paced and front-loadable, so the
  rate-limiter is audit labor, not ingest.
- **Testbed B — reading development in children (fall, student project).**
  Varied/theoretical contrast literature; re-ingested under v0.3.0 (prior work
  seeds search/triage only). Supplies Q4 and the pooled Q2 power.

**Not a testbed: EEG–LLM alignment.** Built separately as a convenience-regime
wiki for the NSERC application. Emerging, preprint-heavy literatures make a
poor validation substrate (unstable ground truth, contested claims) — kept out
of the experiment by design, but a first-class beneficiary of the tooling.

## 4. Design (summer testbed)

**Randomized verification arms.** At ingest, each source page is randomly
assigned (1:1, stratified by batch) to:

- **Arm V (verified):** full ladder — claim anchors + independent second-pass
  extraction of load-bearing fields, diff, reconciliation.
- **Arm U (unverified):** claim anchors + structural QA only; no second pass.

Assignment is recorded in a sealed mapping file **outside the wiki**
(`validation/arm-assignments.csv`, kept out of any shared view). The
`verification:` frontmatter would reveal the arm, so during the audit period
**both arms display `verification: none`** on the page and the true ladder
state lives only in the sealed file. After the audit: true values restored,
**every discovered error fixed, and Arm U pages given their second pass — the
wiki ends fully verified.** No deliberately-unverified page survives into lab
use.

**Dual-RA blinded audit.** Each page is audited independently by the two paid
RAs (**Maddy & Sachin**), who read the raw paper and score the page on the
rubric, blind to arm and to each other. With only two primary auditors the
pair is fixed — so κ measures *Maddy–Sachin* agreement specifically, not
generic RA agreement; to check that estimate isn't idiosyncratic, a **random
~20% subset is third-coded** by a volunteer (Isabela / Hamang / lab member),
giving a triple-coded subsample for a robustness check on agreement.

**Coverage:** full census of the SSVEP wiki (both arms, every page) — feasible
within the labor budget (§8). No sampling needed at summer scale.

**Adjudication.** RA disagreements go to the PI (grad student if available),
still blind to arm. Adjudicated score is the page's final score;
pre-adjudication scores feed Q3.

## 5. Instruments

**Scoring unit = claim.** For each anchored claim on the page: quote present
and verbatim in source · number matches · direction matches · scope no broader
than source. Plus a page-level sweep: any fabricated claim/citation, any
substantive unanchored assertion missed by QA. Severity per error: **critical**
(wrong number/direction/fabrication — would mislead a reader acting on it) vs
**minor** (imprecise scope, formatting, trivial rounding).

**Scoring form:** one structured CSV row per claim (page, claim-id, RA,
quote-ok, number-ok, direction-ok, scope-ok, severity, notes) — machine-
readable from day one. Template at `validation/audit-form-template.csv` (to be
created with the protocol).

**Calibration set (verification-as-onboarding).** Week 1: all auditors score
the same 4–5 SSVEP pages seeded with known errors of each rubric type (planted
by the PI), then compare and discuss; rubric ambiguities are resolved and
written into the rubric. Calibration pages are excluded from analysis. This
*is* the onboarding — by end of week 1 each RA has read several SSVEP papers
with an error-hunter's eye and is oriented to the literature.

**Time logging.** RAs log minutes per audit — cost-per-verified-page is a
result the methods paper needs and nobody else reports.

## 6. Analysis plan (frozen at pre-registration)

- **Q1:** claim-level and page-level error proportions with Wilson 95% CIs, by
  severity. Claim-level is the powered endpoint (hundreds of claims);
  page-level is descriptive.
- **Q2 — and an honest power note.** Arm V vs Arm U at claim level (risk
  difference, risk ratio; logistic regression with pages as clusters as a
  robustness check). **Power is contingent on the true base error rate:** a
  50–60-page wiki yields ~25–30 pages/arm ≈ 250–600 claims/arm. Detecting a
  *halving* of a **15%** first-pass error rate needs ≈280 claims/arm — feasible
  in the summer alone. Detecting a halving of a **5%** rate needs ≈900
  claims/arm — *not* feasible in one testbed. Therefore: the summer gives a
  first Q2 estimate; the **definitive Q2 test pools SSVEP + reading-dev
  claims** (the second-pass mechanism should behave alike across literatures).
  A low observed base rate is itself a headline result (the template is
  accurate) even when it leaves the arm contrast underpowered — we report the
  rate and CI regardless, and do not spin an underpowered null as "no effect."
- **Q3:** κ and AC1 between Maddy & Sachin at claim level; Fleiss κ on the
  triple-coded subset; disagreement taxonomy.
- **Q4 (fall):** SSVEP vs reading-dev error rates, descriptive (n=2 literatures
  — a generalization probe, not a test).
- All flagged errors feed a **qualitative error taxonomy** → template defect
  list → v0.4 changes.

**Module B — screening recall (included).** RAs independently screen a random
~100-abstract sample from the SSVEP search results; compare against the LLM
triage decisions (recall, and what categories of paper the LLM dropped). Tests
the *selection-bias* half of the trust story — cheap, since abstracts read
fast — and feeds the screening-disclosure claims in the README/bootstrap.

## 7. Pre-registration & reporting

- **OSF pre-registration** (new lab OSF project — `[PI: URL]`) before any
  analyzable audit begins. Wiki construction may start earlier, but the arm-
  randomization rules must be frozen first (randomization happens at ingest).
  Contents: this protocol, the rubric + scoring form, the analysis plan
  (including the Q2 pooling decision and the contingent power analysis),
  coverage rules. Pre-committing the pooling plan now is what makes the fall
  pooling legitimate rather than post-hoc.
- **Reporting** structured against **RAISE 2** (building and evaluating AI
  evidence-synthesis tools): tool description, evaluation design, performance
  metrics, error analysis, limitations. The framework reviewers in the
  evidence-synthesis space will recognize.
- AI-use disclosure: the study uses the template's own boilerplate.

## 8. Roles, timeline, budget

**Roles.** *Builders* — Claude sessions supervised by PI (wiki construction).
*Primary auditors* — Maddy & Sachin (paid, ~4 h/day on this project). *Third
coder / overflow* — Isabela (volunteer) and Hamang (domain-expert volunteer, a
few h/week), plus occasional lab members; Hamang's SSVEP expertise also
valuable for Module B. *Adjudicator* — PI (→ grad student if one joins).
*Analyst* — PI + Claude (analysis code versioned in `validation/`).

**Labor budget (the binding constraint).**
- Paid auditors: 2 × ~4 h/day × 5 d × 8 wk ≈ **320 h**, less week-1 calibration
  and other-task slippage → call **~270 usable audit-hours**.
- Census of 60 pages, dual-coded = 120 audits × ~2 h (read paper + score) ≈
  **240 h** — fits, with margin for the triple-coded 20% subset (~25 audits)
  and Module B (~100 fast abstract screens) covered by the volunteers.
- Verdict: a **50–60-page SSVEP census is comfortably feasible**; 70 is the
  stretch ceiling. Construction (Claude) is not the bottleneck.

**Skeleton** (6 Jul – 28 Aug; construction front-loaded because it's
Claude-paced):
- **Wk 1 (Jul 6–10):** RA onboarding = calibration set; finalize & freeze
  rubric + scoring form; submit OSF prereg. SSVEP search → triage → first
  ingest batch (randomized arms, sealed assignments).
- **Wk 2–3 (Jul 13–24):** bulk construction in batches with PI review; audits
  begin on completed/sealed batches.
- **Wk 4–6 (Jul 27–Aug 14):** construction completes; audits at full pace;
  Module B screening sample mid-window; triple-coded subset.
- **Wk 7 (Aug 17–21):** audits finish; PI adjudication (blind to arm).
- **Wk 8 (Aug 24–28):** analysis; fix all flagged pages + second-pass Arm U
  (wiki ends fully verified); draft RAISE-2 report sections; RA retro (their
  friction notes are usability data). *Note:* the writeup likely runs past
  Aug 28 on PI time — but everything RA-dependent (audits, adjudication input,
  retro) must finish by week 8.

## 9. Deliverables (summer)

1. A production SSVEP wiki, fully verified, in lab use.
2. The validation dataset (claim-level CSV) + analysis code, in `validation/`.
3. Measured SSVEP error rate (by arm, severity) + first Q2 estimate + the
   Maddy–Sachin κ ceiling + Module B screening-recall result.
4. OSF pre-registration + first RAISE-2-structured report draft.
5. Template v0.4 change list driven by the error taxonomy.
6. Two RAs trained in SSVEP and the critical-audit skill; a parallel
   convenience-regime EEG–LLM wiki seeded for the NSERC application.

**Carried to fall (reading-dev testbed):** Q4 generalization; pooled,
adequately-powered Q2.

---

## Addenda

*(Dated changes after pre-registration go here.)*
