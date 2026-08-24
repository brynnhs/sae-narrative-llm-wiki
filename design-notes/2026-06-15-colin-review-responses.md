# Responses to Colin's protocol review + protocol changes

**Date:** 2026-06-15. **Reviewer:** Colin Conrad (co-author, adjudicator).
**Source:** `validation/protocol_CDC.docx` — 7 comments, no tracked text edits.
**Outcome:** replies drafted into the docx (threaded under each comment); the
master `validation/protocol.md` updated per PI decisions of 2026-06-15. Nothing
is frozen/registered yet, so edits are in place; this note is the history.

Each item: Colin's point → decision → protocol change.

---

## #8 (§2.3) — "Same model as the first? Sonnet twice = same bias. State a different model."
**Decision (PI):** the second pass is a **different provider** (strongest
decorrelation rung). State it explicitly; note results are specific to that
first-/second-pass pairing.
**Change:** §2.3 Arm V and §3.2 Stage 3 now say LLM2 is "a second model from a
different provider"; §2.1 arm typo fixed (`L`→`U`). Generalization caveat already
added via §1.1 (below) and §5.6 model note.

## #9 (§2.3) — "The second pass can change the *number* of claims by purging uncertain ones, so we compare different fact-sets; U could be higher-error but more complete." ⟵ the substantive one
**Clarification surfaced to PI:** per protocol + bootstrap, LLM2 does **not**
audit LLM1's draft — it **independently re-extracts** from the paper (blind to
the draft), then the two are diffed and reconciled against the paper. That
independence is the point (a draft-reading checker inherits LLM1's framing).
**Decisions (PI):**
- **#9.1 yes** — add claim-yield metrics.
- **#9.2 yes — flag-not-delete:** for the experiment the second pass corrects or
  flags values but does **not add or remove claims**. (Not the tool's eventual
  operational behavior — but here we study *how the tool builds a page*, not the
  pruned wiki it would ship, so we hold the claim set constant.)
- **#9.3 yes** — log every second-pass action.
**Why it matters:** flag-not-delete keeps Arm V and Arm U claim **inventories
comparable**, so Q2's error-*rate* contrast is like-for-like and isn't confounded
by V purging its denominator. The "what V would have purged" concern is captured
descriptively instead of hidden.
**Change:** new **§2.6 "Holding the claim set constant across arms"** (states the
confound, the flag-not-delete constraint, the rationale, the logging); §2.3/§3.2
add the constraint; §4.3 adds three descriptive indices — **claim yield**,
**flagged-unconfirmable count**, **correct claims per page** (yield × (1−error
rate)); §5.1 adds a "Descriptive arm comparisons" bullet reporting them by arm.

## #15 (§3.2) — "SSVEP is an easy (quantitative) test set; mind-wandering would be harder (hedged claims). Not asking to add MW here; I'll build it informally."
**Decision (PI):** hedge rather than claim "best case" (we can't know); frame
SSVEP as a *deliberate* quantitative choice; note reading-development was already
planned as a theory-heavier future testbed; flag that an *informal* MW build now
means MW can't later serve as a blank-slate registered testbed (fine — Colin
wants it for current work, just noting).
**Change:** §1.1 rewritten — SSVEP as a deliberately tractable, quantitatively
dense domain; explicit "no claim it transfers to interpretive/hedged
literatures"; reading-development named as a planned future testbed. (Also fixes
the earlier "settled facts = ground truth" conflation: the audit measures
fidelity-to-paper, not truth.) The MW blank-slate caveat lives in the docx reply,
not the protocol.

## #18 (§3.4) — "Constrained by resources, not power. Assume we can register a second study if needed."
**Decision (PI):** exactly the reframe already adopted. Sample is labor-set;
**Q1 primary & well-powered; Q2 a first estimate**; adequately-powered Q2 = a
separate future registration, pooled later.
**Change:** §3.4 reframed (labor-set, Q1-primary/Q2-first-estimate, future
registration instead of in-this-reg pooling); §2.5 updated (replication, not
"pooled summer+fall"); §5.1 replaces the "definitive pooled test (pre-committed)"
bullet with "adequately-powered Q2 — a separate, future registration" using a
**random-effects meta-analysis with testbed as a moderator** (drops the
arm-effect-homogeneity assumption the old pooled-fixed-effect bullet smuggled in).

## #23 (§4.2) + #27 (§5.1) — severity is vague; how does it enter the hypotheses?
**Decision (PI):** clarify the two-level structure **and add a pre-registered
secondary H2 on critical errors**.
**Change:**
- §1.2: H2 explicitly = **binary** claim error (any check fails, severity-agnostic)
  is the primary outcome; **new H2b** = secondary arm contrast on the
  **critical-error rate**.
- §4.2: severity *classifies* an error, doesn't *decide* whether it's one (the
  four checks do); assigned by raters (blind to arm), adjudicated on disagreement
  — clears up Colin's "V said critical / U said minor" (he conflated arms with
  raters; the arms don't score).
- §4.3: indices relabeled — binary claim error = PRIMARY (feeds H1/H2);
  critical-error rate = secondary (feeds H2b); page rate descriptive.
- §5.1/§5.3: Q2b added as supporting (no multiplicity-corrected inference).

## #33 (§5.6) — "Surprised we won't dig into specific models… worthwhile re: what level of AI is really needed."
**Decision (PI):** fix one pairing for a clean Q2; document the models used; a
model-tier comparison is a separate future study. Be explicit the contribution is
the **method** — providing tools to validate future wikis, and testing whether
**second-pass QA by a different model is a valid safeguard** — which is also what
keeps it from going obsolete.
**Change:** §5.6 new bullet "Models documented, not compared (a future study)."

---

## Net protocol changes (sections touched)
§1.1 (testbed framing/limitation) · §1.2 (H2 binary-primary + new H2b) · §2.1
(L→U, confirmatory wording) · §2.3 (different provider, LLM1/LLM2, flag-not-delete)
· §2.5 (replication not pooling) · **§2.6 new** (claim set held constant) · §3.2
(Stage 3 wording) · §3.4 (resource-set, Q1-primary/Q2-estimate, future study) ·
§4.2 (severity classifies, not defines) · §4.3 (primary/secondary indices + yield
metrics) · §5.1 (binary primary, Q2b, descriptive arm comparisons, future-reg
replication) · §5.3 (one test reframed, H2b supporting) · §5.6 (model note).

## Open / not changed here
- **Primary Q2 model** (page-clustered logistic regression vs risk-difference) —
  still flagged as a decision to settle before freeze; not part of Colin's review.
  `analyze.py` still implements the unclustered risk-difference (separate fix on
  the pre-freeze checklist, `2026-06-13` note).
- **Second-pass build instrumentation:** flag-not-delete + action logging is now a
  v0.4 build requirement (the pipeline must support "correct/flag, don't
  delete/add", and emit a per-page log of corrected/flagged claims). Add to the
  pre-freeze checklist.
- If the PI in fact wanted LLM2 to *audit LLM1's draft* rather than re-extract
  independently, that's a design change — not assumed here.
