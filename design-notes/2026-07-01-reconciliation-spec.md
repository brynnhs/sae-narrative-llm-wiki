# Frozen reconciliation spec — resolving second-pass diffs without a per-page human decision — 1 July 2026

**Status:** adopted + implemented (2026-07-01). The frozen decision policy is `scripts/reconcile-page.py`
(deterministic, LLM-free classifier over `verify-page.py`'s JSON) and this note; `docs/page-building.md`
§4½/§6 point here. Validated against all 59 verify JSONs on disk. **Document discipline:** snapshot;
corrections go in a dated **Addenda** section.
**Provenance:** the source-page corpus reached 82/82 on 2026-07-01. Second-pass FLAGs had accumulated
as an undifferentiated queue read by hand at QA — the pipeline's one named "to build" item
(`docs/page-building.md` §6.1). This freezes the rule that empties that queue objectively.

---

## 1. The gap

`verify-page.py` (step 4, the decorrelated second pass) *reports* per-claim FLAGs; it does not decide
what to do about them. Someone still had to read every FLAG and judge correct-it / it's-fine /
escalate. That is exactly the per-page human judgment the "trusted by measurement" principle
(`docs/page-building.md` §1) is meant to remove from the steady state. The reconciliation spec is the
frozen procedure between the verifier and human adjudication:

    assemble (+self-repair) → verify-page (report) → **reconcile-page (decide)** → { auto-close | heal | human }

The decision layer must be **frozen and reproducible** — the same FLAGs must always resolve the same
way, on objective signals, not importance. So it is deterministic and LLM-free: it reads only the
verifier's JSON. The one part that needs a model — re-anchoring a page (HEAL) — is a *generation* step
and is deliberately kept separate (§5).

## 2. The signals we have (and which to trust)

Per flagged claim `verify-page.py` emits two verdicts from the cross-family (OpenAI) verifier, plus
the deterministic CHECK A:

- **CHECK A — verbatim** (no LLM): the quote's core is / isn't in the raw source. **Fully reliable.**
  Corpus-wide it fires **0 times** — the assembler's anchor self-check + floor (2026-06-29) eliminates
  fabricated quotes *before* verify runs. So CHECK A is a rare-but-serious path, never the common case.
- **`quote_supports` ∈ {yes, no, na}** — does the attached quote contain the claim's value? **Reliable.**
  `na` = derived (no quote).
- **`source_supports` ∈ {yes, partial, no}** — does the raw source support the value? **Weigh, don't
  act on blindly.** The verifier over-reports `partial`/`no` in two known ways (the §4 calibration
  caveat): (a) **compound claims** — several facts on one bullet, the quote covers only some → reads as
  `partial`; (b) **absence claims** — it cannot positively support a *negative* ("X not reported") → reads
  as `no`. Both are verifier artifacts, not page errors.

Design rule that follows directly: **KEEP fires only on `quote_supports=yes` or an unadjudicable/
uncontradicted negative; every `source_supports=no` on a positive claim goes to a human.** The policy
removes the benign majority from the queue; it never overrules the source.

## 3. The frozen decision table

CHECK A verbatim issue (any) ⟹ **ESCALATE** (overrides everything — never auto-heal a bad quote).
Otherwise, per CHECK-B flag:

| source_supports | quote_supports | claim shape | action | why |
|---|---|---|---|---|
| — | na (derived) | absence-phrased | **KEEP** | verifier can't adjudicate a negative; absence≠inference guard governs |
| ≠ no | na (derived) | positive synthesis | **KEEP** | source doesn't contradict a derived bullet |
| no | na (derived) | positive synthesis | **ESCALATE** | source *contradicts* a synthesis claim → real error |
| partial | yes | any | **KEEP** | the quote already contains the value; `partial` is the compound artifact |
| no | yes / no | any | **ESCALATE** | value in neither source nor quote → wrong / unsupported |
| yes | no | ≥2 distinct values | **SPLIT** | bundle; value is in the source, split into per-value bullets + re-anchor |
| yes | no | single value | **HEAL** | near-miss anchor; value in source, re-anchor the quote |
| partial | no | any | **HEAL** | re-anchor to the passage that carries the value |

**Page verdict** = join over its flags: **PASS** (none) · **RECONCILED** (all KEEP → auto-close) ·
**HEAL** (some HEAL/SPLIT, no escalate → self-heal work-order) · **ESCALATE** (any ESCALATE or CHECK A
→ step 5 human). Absence detection is a broad regex (`ABSENCE_RE` in the script); a false KEEP there only
lets a *true* absence claim stand — the sampled fidelity audit is the backstop.

## 4. Validation — the whole corpus under the policy

Ran `reconcile-page.py --all` over all 59 verify JSONs:

| verdict | pages | |
|---|---|---|
| PASS (no flags) | 33 | verifier already clean |
| **RECONCILED** (auto-close) | **12** | all flags benign (compound false-partial / derived / absence) |
| **HEAL** (re-anchor work-order) | **12** | value is in the source, quote just doesn't carry it |
| **ESCALATE** (human) | **2** | genuine — see below |

So of **26 FLAG pages, 24 auto-resolve** and **2 reach a human** — and both escalations are correct:

- **2013-Li-IEEETransBiomedEng** — the verifier caught a **real wrong value**: the page said "Experiment 2
  online performance was evaluated on only two subjects" where the source says 8. Escalated (not healed) —
  the spec earning its keep by refusing to auto-paper-over a factual error. (Its two absence flags KEEP;
  the page still escalates on the one real one.)
- **2010-Allison-…** — two value bullets (sampling rate, analysis-epoch length) whose quotes the source
  doesn't support: either an unreported value asserted or a malformed empty bullet. A human should look.

**Podmore** (reproducibility "no code/models reported") and Li's field-absence flags correctly auto-close
under the absence rule — earlier drafts of the policy over-escalated these true negatives.

The 12 HEAL work-orders are concrete: each names the claim and where the value lives ("in Table 1, not in
quote"; "SNR formula present in source but not in quote"; bundled ITR/accuracy rows). The 3 newest FLAGs
land where expected — Luo → auto-close (benign bundle the quote already covers), Deng + icnic-2005 → HEAL/SPLIT.

## 5. HEAL executor — the spec'd next increment (not yet built)

`reconcile-page.py` freezes the **decision**; it does not yet execute HEAL/SPLIT (re-anchoring is a
generation step and must not be conflated with the frozen classifier). Frozen interface: `--heal`
(currently errors with a pointer here). Contract when built:

1. For each HEAL/SPLIT flag, locate a **verbatim** source span containing the claim's value (reuse
   `assemble-page.py`'s anchor machinery + its verbatim-in-source AND contains-the-value invariant).
   SPLIT first fans the bundle into one bullet per value, then re-anchors each.
2. Swap the quote in; re-run `verify-page.py` on **just that claim**.
3. Resolved iff it returns `source_supports ∈ {yes, partial}` and `quote_supports ∈ {yes, na}`;
   otherwise the flag **demotes to ESCALATE** (the value isn't quotably in the source → the near-miss
   is real). The re-verify preserves decorrelation — the writer never grades its own re-anchor.

Until then, HEAL pages carry a machine-readable work-order (`--json`/`--csv`); a human or a later
automated pass re-anchors them. `--write-status` stamps `reconciliation:` frontmatter on RECONCILED
(all-KEEP) pages only — **not run yet**; gated on PI sign-off since it mutates committed pages.

## 6. What stays a human job (unchanged, `docs/page-building.md` §5)

Escalations (this note's ESCALATE queue) are adjudicated by a person. The sampled fidelity audit still
scores max(3,15%) of each wave blind — reconciliation narrows the *flagged* queue; it does not replace
the measured error rate. A RECONCILED auto-close is "no page change, reason recorded," not "verified
correct by a human" — that title is still earned only by *use* (§5).

---

## Addenda

### 2026-07-16 — HEAL executor built (`heal-page.py` + `reconcile-page.py --heal`)

The executor spec'd in §5 is implemented. `scripts/heal-page.py` heals one page's HEAL/SPLIT flags
(quote_supports=no AND source_supports∈{yes,partial}); `reconcile-page.py --heal` orchestrates it
over every HEAL-verdict page then re-verifies + re-reconciles. Two safety invariants a re-anchor
must pass before it is written, both deterministic:

1. **Verbatim-in-source** (mirror of CHECK A) — a proposed quote not found in the source is rejected;
   the model's paraphrases are caught here (validated: a Lalor "2 targets" re-anchor was rejected as
   non-verbatim and left to escalate rather than written).
2. **Single-line** — the quote must be one line (the corpus anchor convention; multi-line quotes break
   the one-span-per-`> "…"`-line parsers). This means genuinely multi-line source values — **tables and
   display formulas** — are *rejected and escalate for human handling* rather than force-fit. (Validated
   on icnic-2005: the Table-I accuracies + the SNR/ITR LaTeX formulas all correctly escalate.)
3. **No raw table markup** — a JATS/HTML table row is verbatim-in-source (normalization strips tags) but
   is a garbled `<td colspan=…>` anchor; such quotes are rejected too. (Caught on the first full run:
   the Deng ITR table row healed to tag-soup; the guard now sends table-bound values to the heal/escalate
   queue for a human to anchor with a `<!--derived: from Table N-->` note.)

**First full run (2026-07-16, all 82):** the flagged queue went **35 → post-heal**: PASS 47→51,
RECONCILED 13→17, **HEAL 19→11** (8 pages cleared), ESCALATE steady at 3. The 11 remaining HEALs are
table/formula/derived — genuinely un-single-line-anchorable, correctly left for a human. 0 structural
errors, 0 verbatim failures after the run; ~$1.2 total.

A flag heals two ways: **replace** an insufficient quote, or **add** a quote to an *unanchored* bullet
(the second was a surprise — many HEAL flags are load-bearing bullets the assembler left with no quote,
which the verifier reported as qs=no, not na). Un-healable flags survive the re-verify and demote to
ESCALATE — the near-miss was real. Decorrelation preserved: the re-verify is the cross-family
verify-page, so the writer never grades its own re-anchor. Dry-run (`--dry-run`) prints proposed
changes with a per-quote verbatim ✓/✗ and writes nothing. Cost ≈ $0.01–0.06/page (source cached).
