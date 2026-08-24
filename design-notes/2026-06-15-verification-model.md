# Verification model: drop "high-stakes" as a trigger

**Date:** 2026-06-15. **Decision (PI).** A design conversation surfaced a
circularity in the template's verification ladder; this note records the fix and
the edits made.

## The problem
The bootstrap gated the **adversarial second reader** and the **named human
sign-off** on a page being **"high-stakes"** — defined as "anything feeding a
design decision, manuscript, or gap claim." But that is a property of what you
later *do* with a page, **not knowable at ingest**. So "high-stakes" couldn't be
computed when verification runs, and it was overloaded — doing two different jobs
(allocate extra automated checking *and* allocate human sign-off) with one
undefinable label. Trying to "fix" it with a use-time sign-off was circular: it
just relocated the same "who decides importance?" judgment.

## The resolution — two jobs, each with an objective trigger
**Stop using "high-stakes" as a pipeline trigger.** Split it:

1. **Automated verification effort → floor + escalation by measured signal.**
   - *Floor (every source page):* structural QA + independent second-pass
     re-extraction; disagreements reconciled against the source **via the quote
     anchors** (correct the value, or *flag* if unresolvable).
   - *Escalation (only flagged pages):* an unreconciled disagreement or low
     cross-model agreement escalates to an adversarial reader and/or a human.
     Trigger = **measured uncertainty**, not importance. (Optional manual flag
     allowed.)
2. **Human sign-off → triggered by use, not classification.** Nobody pre-labels
   papers. Whoever *relies on* a page (cites it, builds a design on it) verifies
   the claims they use — standard authorship responsibility. The user of the
   page is the verifier, so there is no separate "who decides high-stakes" step.

**Three human touchpoints, each objective:** sampled fidelity audit (random) ·
uncertainty-flag review (the flag) · use-time sign-off (the act of relying on a
page).

**Honest residual:** the floor misses *correlated* errors (both models share a
misreading → nothing flags). Mitigate with model diversity (different provider);
the sampled audit measures the residual; use-time sign-off catches it on pages
relied on. Production accepts a **measured** residual rate, not zero.

## Files changed
- **`llm-wiki-bootstrap.md`** — added Verification-principle #3 (allocate effort
  by objective signal); rewrote "Verification levels and human sign-off"
  (floor/escalation/use-time + three-touchpoint table, removed the high-stakes
  table row); rewrote "Load-bearing-field verification" (concrete
  reconcile-against-anchors + escalate-on-uncertainty, not high-stakes); fixed
  the manuscript-bound-claims line.
- **`README.md`** — "What this is/isn't" verification sentence reworded to the
  objective-trigger framing; model-tier guidance "high-stakes pages" →
  "flagged or contested pages."
- **`validation/protocol.md`** §2.6 — note that the study applies the *floor*
  uniformly to every Arm V page and deliberately does **not** manipulate the
  production escalation / use-time model.
- **`presentation/lab-meeting-2026-06-17.html`** slide 10 — note distinguishing
  the study's full dual-human audit (the *measurement*) from the production
  human-in-the-loop (objective triggers).
- Scripts unchanged — they reference the `human_signoff` *field* (kept), not the
  high-stakes *trigger* (policy/prose only).

## Relationship to the registered study
The study is unaffected: Arm V already applies the floor (mode-1 second pass)
**uniformly**, with humans auditing everything as ground truth. The high-stakes
fix is a **production / operating-manual** change. The human audit is what
*calibrates* the automated floor so production can later run with a thin,
objectively-triggered human-in-the-loop at a known error rate.

## Still open (from the same conversation)
- **Reconciliation spec** still needs pinning to a precise, frozen procedure
  (the correct/keep/flag-against-anchor logic) — a v0.4 build item.
- **Pilot first.** Run the floor end-to-end on one paper from the existing
  EEG-preprocessing wiki (then 3–5), fix bugs, and decide mode-1 vs mode-1+2 and
  2- vs 3-extractor configs **before** freezing/registering. Keep pilot pages out
  of the SSVEP corpus.
- **Config exploration** (2 vs 3 extractors, provider pairings, modes) is best
  done as **offline replay against the human-audited benchmark**, plus a later
  registered study — not added to this pre-registration.
