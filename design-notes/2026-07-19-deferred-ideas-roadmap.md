# Deferred ideas — roadmap (parked, not built)

**Date:** 2026-07-19. Companion to `2026-07-19-v0.4-propagation-from-ssvep.md`.
These are captured so they aren't lost, but are **deliberately not in the
template** — each is either unvalidated or still under test in `ssvep-bci-wiki`.
Do not implement without a decision to promote.

## 1. Omission / completeness-recall check  (candidate: v0.5)

**What:** a check for what a page *left out*, orthogonal to fidelity (which asks
whether what's on the page is faithful). Pipeline: an LLM proposes the
must-include claims for a paper (seeded by a paper-type "prior"); an expert vets
the list on a **sample**; coverage is matched automatically (deterministic span
overlap against the page's existing anchors, then a semantic LLM match over the
whole page); humans validate the matcher on a small benchmark. Two layers — a
soft per-page production flag, and a sampled *measured* omission-recall rate.

**Source:** `llm-wiki-pilot/notes/omission-sweep-spec.md` (the pilot's strongest
salvageable idea; the newer projects have no omission machinery).

**Why parked:** discipline generality is *asserted, not measured* (validated only
on an SSVEP-tuned prior), and it carries a human go/no-go benchmark gate. It also
exploits the anchors the template already produces, so it slots in cleanly once
validated. Revisit as a v0.5 build item, likely after the SSVEP fidelity study.

## 2. Paper-type-aware page templates  (organizing concept — partly landed)

The review split shipped in v0.4 (`review_type: systematic|narrative`) is the
**first instance** of a more general idea: each paper type (empirical / methods /
review / theory) has its own claim taxonomy, must-include prior, and applicable
fidelity checks. The pilot's paper-type-aware ingest and the omission spec's
"tunable prior" are the same idea. Generalize deliberately (not per-field
hardcoding): domain knowledge enters only as a tunable prior that shapes
candidate generation, never as a baked-in list.

## 3. The layer-3 automated QA/verification stack  (promote only post-validation)

The automated verifier/reconciler stack lives only in `ssvep-bci-wiki` and stays
there until the summer fidelity study measures its error rate:
`verify-page.py` / `verify-method.py` (decorrelated second-pass floor),
`reconcile-page.py` + `heal-page.py` (frozen reconciliation + HEAL executor),
`build-audit-queue.py` (blind fidelity-audit sampler), and the paperQA2 ingest
(`paperqa_extract.py`, `compose-page.py`, `assemble-*`). **`build-audit-queue.py`
is the least-entangled** (stdlib, no paperQA2, pairs with the template's own
`validation/audit-ui`) and is the natural first candidate to promote.

The template already carries the field-agnostic *doctrine* these implement
(second-pass re-extraction, reconcile-against-anchors, adversarial reader) as
tool-free prose — that stays; only the *scripts* wait for validation.

## 4. Lesson worth banking (not a feature)

For **coverage**, prompt scope is the lever, not model tier — upgrading the
checker model did not recover missed/omitted claims (pilot
`notes/llm2-model-comparison.md`: two frontier checkers skipped the same claims).
When the completeness check underperforms, widen the prompt's scope before
reaching for a bigger model.
