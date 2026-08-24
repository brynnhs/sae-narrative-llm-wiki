# Protocol revisions & project restructuring — plan for lab-meeting input

**Status:** working plan, drafted 2026-06-13. **Nothing is frozen or
pre-registered.** Freeze/registration deferred until after (a) lab-meeting
discussion **Wed 2026-06-17** and (b) co-author (Colin) input are integrated.
**Provenance:** PI decisions of 2026-06-13 answering the open questions in
`claude-critique.md`, plus the restructuring proposal worked out in that
conversation. Companion to `claude-critique.md` (the critique) and
`2026-06-12-validation-phase-plan.md` (the phase plan this revises).

---

## 1. Decisions made 2026-06-13 (PI)

1. **Second-pass model = a different *provider*** (not just a different Claude
   tier or fresh context). Rationale: it is the strongest decorrelation rung;
   if dual-pass demonstrably beats the base model, the practical
   recommendation becomes "users need access to ≥2 providers." **The protocol
   must state explicitly that results do not generalize to other first/second-
   pass model pairings** — this study measures one pairing.
2. **Adjudication gaps are real → patch them** (data path + schema; see §4).
   **Adjudicator = Colin** (professor, co-author, *not* the tool builder) —
   this breaks the builder=adjudicator problem. Residual co-author COI is
   handled by arm-blinding + a re-adjudication audit (§4).
3. **Increment the template version** (today's changes already diverge
   materially from where `v0.3.0` was tagged this morning) — likely **v0.4.0**.
   Freeze the template + cut the real tag *after* Wednesday's input.
4. **Blinding mechanism:** per-RA repo branches were the prior plan; this needs
   hardening (branches don't hide history or living-state files) — see §5.
5. **Study scope = single-page extraction fidelity.** Syntheses, the
   compression cascade, contamination, and triage bias are explicitly *out of
   scope* for this project (Module B covers the selection-bias slice only).
6. **Separate the product from the research, and treat each wiki as its own
   study** (this note's central proposal) — see §2. Publish quickly and
   incrementally.

---

## 2. Restructuring: one product, many studies

**Problem (PI, 2026-06-13):** the repo is currently *both* the reusable
`academic-llm-wiki` template *and* one specific research project evaluating it.
At public release, shipping one evaluation project's files (of several likely)
inside the template is confusing; and the SSVEP wiki and the fall reading-dev
wiki are really separate studies.

**Proposed split** — by *audience and lifecycle*, not by topic:

| Artifact | Belongs to | Why |
|---|---|---|
| Bootstrap, `scripts/`, `CLAUDE.md` template, folder schema, README | **Template repo** (`academic-llm-wiki`) — public on release, MIT | The reusable product. |
| **Generic evaluation harness:** `audit-ui/`, `screen-ui/`, `check-schema.py`, `analyze.py`, the **rubric *template***, the calibration *procedure*, schema templates | **Template repo** (e.g. under `evaluation/`) | These are a *feature* of the product — "ships with the tooling to measure your own wiki's fidelity." Generic, no study data. |
| This study's **protocol** (SSVEP-specific), corpus/manifest, **sealed arm key**, audit data, filled rubric resolutions, results | **Study repo #1** (`ssvep-extraction-fidelity`) — own OSF prereg, own release timeline | Research *about* the product. |
| Reading-dev study | **Study repo #2** (later) | Separate study, separate prereg/paper. |
| Cross-study pooled/meta analysis | **Meta repo / paper** (later) | Where "pool across testbeds" actually lives. |

Each **study repo pins the exact template version it used** (git submodule, or a
vendored snapshot + the instruments zip). That makes the freeze claim *literally
true and inspectable*: "built and evaluated under template `v0.4.0`, tag
`v0.4.0`" — fixing the current problem that `v0.3.0` contains none of the
validation materials (critique §B1).

**Development records** (`design-notes/`, this file) stay with the **template
repo** — they document the product's evolution and are the methods-paper trail.

**Migration is low-risk but deferred:** keep one repo through Wednesday; split
after the lab/Colin input, when the v0.4.0 tag is cut.

---

## 3. Consequence: Q2 must be reframed (this is the important one)

The decision to make SSVEP a standalone study **removes the power fix Q2
depended on.** The current protocol concedes the single testbed may be
underpowered for Q2 and answers that *only* by pre-committing to pool with the
fall reading-dev testbed (§3.4, §5.1). A standalone SSVEP paper cannot borrow
that power. Reframe rather than relocate:

- **Q1 (error rate) becomes the primary, confirmatory deliverable.** It is an
  *estimation* aim and is well-powered at this scale (~50 pages × ~15 claims ≈
  750 claims). "Human-audited census measures the extraction-fidelity error
  rate of an LLM-built research wiki, by severity, with a clustered CI" is a
  novel, publishable result on its own.
- **Q2 (second-pass effect) becomes a pre-registered *secondary / estimation*
  result** in this paper: report the risk difference/ratio with CI, explicitly
  flagged as underpowered if the base rate is low; **no confirmatory claim**,
  no "no effect" spin (the protocol's existing §5.3 discipline already covers
  this).
- **The confirmatory, adequately-powered Q2 moves to a later cross-study
  meta-analysis** (≥2 studies), pre-registered when both exist, with an
  **arm × testbed interaction** rather than a single pooled coefficient.

**Why this is *better* than the current plan, not a retreat:**
- It removes the load-bearing, untestable homogeneity assumption from a
  confirmatory test (critique §A3): pooling becomes a deliberate meta-analysis
  that *models* heterogeneity instead of assuming it away.
- It fits "publish quickly and incrementally" — paper 1 (SSVEP) ships on Q1
  without waiting for the fall data.
- Each prereg is honest about what *that* study can support.

---

## 4. Adjudication patch (critique §B3)

**Data path (currently missing).** Add a post-adjudication artifact so the
primary analyses have the single-score-per-claim input §5.1 requires:

- New file `audit-adjudicated.csv`, **same column schema** as
  `audit-form-template.csv`, with a reserved `rater` value (e.g. `adj`), **one
  row per claim** = the agreed value where the two raters agreed + the
  adjudicator's value where they disagreed.
- A tiny `build-adjudicated.py` produces it deterministically from the two
  rater files + the adjudicator's disagreement rulings (pre-registerable).
- `analyze.py` gets explicit modes: **`--adjudicated FILE`** drives Q1/Q2
  (post-adjudication, one row/claim); **`--raters A.csv B.csv`** drives the
  IRR (pre-adjudication). No more "pool every file" (which silently double-
  counted and used pre-adjudication data for Q1/Q2).
- `check-schema.py` enforces the new file + that Q1/Q2 read only it.

**Colin as adjudicator — COI handling.**
- He is *not* the builder and does not know the randomization seed, so he
  cannot reconstruct arms → builder=adjudicator problem solved.
- He is a co-author (wants verification to look good), but **the adjudicator is
  blind to arm**, so he *cannot differentially* bias V vs U → **Q2 is
  structurally protected from his COI regardless.** The only exposure is a
  *uniform* leniency/severity bias on **Q1** (the rate).
- Mitigate the Q1 exposure cheaply: (a) pre-commit adjudication rules in rubric
  §6 (turn discretion into lookup); (b) **log every adjudication decision with
  a reason**; (c) have a blinded third coder **re-adjudicate a random ~15–20%
  sample** and report adjudicator-vs-re-adjudicator agreement — an audit of the
  audit. State (b)+(c) in the protocol as the COI safeguard.

---

## 5. Blinding hardening (critique §A5/§C7)

Per-RA branches alone do **not** enforce blinding — three holes:
1. **Git history is shared across branches.** If any page was ever committed
   with its true `verification: second-pass` before being scrubbed to `none`,
   `git log -p` on *any* branch reveals it.
2. **Living-state files leak arm.** The standard workflow writes verification &
   audit status to `log.md`, `overview.md`, and the manifest
   (`llm-wiki-bootstrap.md` lines 450/492) — the protocol only scrubs the
   page-level `verification:` field.
3. **Second-pass pages may *look* different** (reconciliation edits, cleaner
   anchors) even with metadata scrubbed.

**Why the *current committed* design fails.** It has RAs cloning the **main
project repo** with push access and syncing on a per-rater branch
(`audit/<rater>`, see `audit-ui/README.md`). A git **branch isolates writes,
not reads**: an RA can `git checkout main`, `git log -p` the history, read
`overview.md` (verification/audit tallies), `protocol.md`/`design-notes/` (the
arm structure), and `git fetch origin audit/SG` (the *other* RA's scores). So
the per-branch scheme enforces neither blinding nor rater-independence — it
relies on RAs not looking. The committed `validation/audit-data/`-on-`main`
convention has the same flaw: its README reasons "the scores aren't sensitive,"
which answers the wrong question — the risk is that pushing them *through the
build repo* hands RAs a clone of it.

**Principle:** blinding = **access control + scrub-before-publish**, *not*
history-stripping. A *separate* repo whose history only ever held scrubbed
content is safe to `git pull` normally → full git ergonomics, hard boundary.

**Recommended mechanism — one private repo per auditor:**

```
ssvep-build      (PI/builders only) — real wiki, full history, sealed key
                                      (gitignored, PI only), log/overview/manifest
   │  release-audit-set.sh: scrub → normalize → self-test → publish
   ▼
ssvep-audit-MB   (Maddy + PI)   — audit-ui/ + her scrubbed pages + audit-MB.csv
ssvep-audit-SG   (Sachin + PI)  — audit-ui/ + his scrubbed pages + audit-SG.csv
ssvep-audit-IB   (Isabela + PI) — 20% triple-coded subset
ssvep-audit-CC   (Colin + PI)   — scrubbed pages + disagreement list (adjudication)
```

Each auditor repo holds *only* the tool + their scrubbed+normalized pages +
queue + their own output. **No** build history, sealed key,
`log.md`/`overview.md`/manifest, or arm-describing docs. PI can read all;
auditors only their own.

- **Daily RA loop** (tool barely changes — repoint it at the RA's own repo):
  `git pull` (new batch) → run `audit-ui` with `--sync` (auto-commit+push their
  CSV after every page) → done. They never touch the build repo or each other.
- **PI release loop** (`release-audit-set.sh`, run per batch): take the built,
  arm-sealed batch → **scrub** `verification:`→`none`, drop
  `log.md`/`overview.md`/manifest → **cosmetic-normalize both arms** (so Arm V's
  reconciliation edits don't stand out; second pass leaves **no marker**) →
  **blinding self-test** (grep for `second-pass`, `verification:`≠none,
  reconciliation comments, arm letters; **abort on any hit**) → **publish** into
  each auditor repo (looped push). Both primary RAs get the same pages (census).
- **Cadence:** PI publishes per ingest wave (every few days); RAs pull at
  session start, push continuously. **Batch timing leaks nothing** —
  randomization is 1:1 stratified *within* each batch, so every batch is half
  V/half U.
- **Adjudication is the only join point:** after both RAs lock, PI collects both
  CSVs, runs disagreement detection, gives Colin the same scrubbed pages + the
  disagreement list (**never the key**) → `build-adjudicated.py` →
  `audit-adjudicated.csv`.
- Keep the **incident rule** (§5.4): any page an RA could link to its arm →
  that RA's scores for it excluded and logged.

**Tooling deltas:** move the audit dataset off `main` (per-auditor repos replace
the `audit-data/`-on-`main` + per-rater-branch scheme); add
`release-audit-set.sh`. The tool, `--sync`, `sync.sh`, `--queue`, per-rater file
all stay — just repointed.

### Demo runbook — `release-audit-set.sh` (built & tested 2026-06-13)

Lives at `validation/release-audit-set.sh`; runs against the bundled `audit-ui/`
demo page out of the box. Pipeline: **collect → scrub → normalise → SELF-TEST →
publish**. It **never reads the arm key** — it forces `verification: none`
unconditionally, so it cannot leak arm even by accident (blind by construction,
like the audit tool). Scratch builds go to gitignored `validation/dist/`.

**1 — Clean release (happy path):**
```bash
validation/release-audit-set.sh --auditors "MB SG"
```
Builds a self-contained distribution per auditor (tool + scrubbed pages +
queue), prints `✓ clean`, and emits ready-to-paste commands to launch each
auditor's session on its own port. Optionally run one to show the audit UI on a
scrubbed page:
```bash
python3 validation/dist/MB/audit-ui/server.py --rater MB \
    --queue validation/dist/MB/queue-MB.txt --out validation/dist/MB/out --port 8765
```

**2 — The money shot: plant a leak the scrub can't fix → it refuses to publish.**
```bash
mkdir -p /tmp/leak
awk '1;/^verification: none/{print "arm: V"}' validation/audit-ui/demo/page.md > /tmp/leak/page.md
validation/release-audit-set.sh --task /tmp/leak --forbid-model "gpt-,gemini-"
```
→ `✗ BLINDING SELF-TEST FAILED — release aborted, nothing published`, names the
offending lines (`arm: V`), exit 2.

**The point:** blinding isn't "remember to scrub the V pages" — it's a gate that
**refuses to publish** if anything arm-revealing survives. The scrub self-heals
the common leaks (`verification:`, reconciliation comments) but *keeps*
`derived`/`no-anchor` markers the rubric needs; the self-test is the backstop for
leaks the scrub can't reach (a stray `arm:` field, a verifier-model name in
prose, a reconciliation note hidden inside a `derived` comment).

**For real use (not the demo):** set `--forbid-model` to the actual second-pass
verifier model id; `--push` publishes additively into `../ssvep-audit-<ID>`
repos (never deletes an RA's `audit-<rater>.csv`) — needs those per-auditor repos
to exist first (the §2 restructuring decision). The real guarantee is build-side:
the second pass should log reconciliation to a separate file, never onto the
page — then this script is pure safety net.

---

## 6. Labor estimate (PI asked: are we thin on hours?)

**Short answer: 50 pages dual-coded is comfortably feasible; 60 is the realistic
*ceiling*, not a safe target; 70 needs more hours or faster auditing.** The
phase plan's "60 comfortably feasible" is ~10–20% optimistic — it assumes 270
usable hours *and* 2.0 h/audit *and* calibration absorbed elsewhere.

**Capacity (paid RAs, Maddy + Sachin).** Gross 2 × 4 h/day × 5 d × 8 wk = 320 h.
Realistic *census-auditing* hours after Week-1 calibration, ~1 Aug holiday, and
~85% utilization (meetings/ramp/other duties) ≈ **200–250 h** (base ~220 h).

**Demand (dual-coded census = pages × 2 raters × per-audit time):**

| Per-audit time → | 1.75 h (optimistic) | 2.0 h (base) | 2.5 h (tail-heavy) |
|---|---|---|---|
| **50 pages** (100 audits) | 175 h | 200 h | 250 h |
| **60 pages** (120 audits) | 210 h | 240 h | 300 h |
| **70 pages** (140 audits) | 245 h | 280 h | 350 h |

Against ~220 h base capacity: **50 pages fits with margin; 60 sits at/over the
line** (only comfortable in the optimistic column); 70 is out of reach without
changes. Triple-coding (20% ≈ +24 h) and Module B (~10–15 h) come from
*volunteer* hours (Isabela/Hamang), not the paid pool; adjudication (~15–25 h)
is Colin/PI time.

**Recommendation:**
- **Register 50 pages as the target** (~750 claims, ~375/arm — ample for Q1, a
  real first Q2 estimate). Track **claims, not pages** — claims are the power
  unit; claim-rich SSVEP pages (15–20 each) may hit 750–1000 claims at 50 pages.
- **55–60 = contingent stretch**, decided at the Week-4 midpoint from actual
  pace, not promised up front.
- Keep the existing **≥40-page stratified fallback** as the floor (but fix its
  mechanics — see critique §A9; tie it to *completed dual-coded batches*).
- **Highest-leverage lever is per-audit time, not headcount.** Pre-flight all
  paper access (resolve DOIs, cache PDFs, verify proxy) *before* the audit
  window so RAs never lose ~15 min/page hunting access; pre-locate anchors in
  the tool. Shaving 20 min/audit × 120 audits ≈ **40 h** ≈ a whole extra ~20
  pages of capacity — cheaper than a third RA.
- **For a confident 60–70:** add a third paid RA (~+80–100 h) *or* extend 1–2
  weeks *or* invest in tooling to reach ~1.5 h/audit.

---

## 7. Build-readiness wrinkle from Decision #1

"Different *provider* for the second pass" is the strongest choice but the
current workflow may not support it out of the box: the bootstrap's second pass
(line 450) is a Claude subagent, and §8 routing is Claude-flavored. A
cross-provider second pass likely needs a **small script that calls the second
provider's API** (OpenAI/Gemini) for the independent extraction, wired into the
ingest step. This is a **v0.4.0 build item that must exist in the frozen tag**
before the SSVEP build starts — add to the checklist.

---

## 8. Pre-freeze checklist (must-fix before cutting v0.4.0 + registering)

From `claude-critique.md` Part E, plus the items above:
- [ ] Reconcile analysis plan ↔ code: decide primary Q2 model; implement
      clustered GLM (or demote to robustness check), AC1, Fleiss, page-level
      rate, §5.4 exclusion logic; rewrite `analyze.py` (statsmodels OK) — **then**
      re-assert "computes every statistic" only if true.
- [ ] Add the adjudicated-data path + modes (§4).
- [ ] Fix the sealed-key contradiction: gitignore the file, commit only its
      SHA-256 (critique §C1) — reconcile protocol §2.2/§2.4 ↔ `.gitignore` ↔
      `validation/README.md`.
- [ ] Pin the decorrelation rung (different provider) in §2.3/§3.3 + add the
      "does not generalize to other model pairings" caveat (Decision #1).
- [ ] Reframe Q2 as secondary/estimation; move confirmatory pooled Q2 to a
      future meta-analysis; update §1.2/§3.4/§5 accordingly (§3 above).
- [ ] Build the cross-provider second-pass step (§7).
- [ ] Build the scrubbed audit-distribution + blinding self-test (§5).
- [ ] Fix "L"→"U" (§2.1); fix the "settled ground truth" framing (§C8);
      heading exact-vs-prefix mismatch (§C10); `wiki-stats.py` anchor-window bug.
- [ ] Add the "what this validates / what it does not" scope paragraph (§A8).
- [ ] Decide repo split (§2); cut template **v0.4.0** at the true frozen state;
      point the study repo's prereg at that tag.
- [ ] State a rater-qualification gate coming out of Week-1 calibration.

---

## 9. For Wednesday — decisions to surface

1. **Repo split** (§2): one product repo + per-study repos + generic harness as
   a product feature — agree / adjust?
2. **Q2 reframe** (§3): Q1 primary-confirmatory; Q2 secondary; pooled Q2 → later
   meta-analysis — agree?
3. **Target size** (§6): register 50, stretch 55–60 contingent — agree? Or fund
   a third RA / tooling for 60–70?
4. **Adjudication & blinding** (§4–5): Colin + re-adjudication audit; scrubbed
   one-way audit distribution — agree?
5. Confirm RA dates, OSF project home, and the cross-provider build item owner.
