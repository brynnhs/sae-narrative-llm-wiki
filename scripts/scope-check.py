#!/usr/bin/env python3
"""
scope-check.py — catch claims broader than the corpus can support.

WHY THIS EXISTS. On 2026-08-02, with exactly two source pages ingested, a wiki built from this template asserted
that "every conversational coupling measure in this literature is content-blind" and that
"the field's measure is content-blind." Neither is supportable from two papers. A human reviewer
caught it; nothing in the pipeline did.

Nothing *could* have, because the verification floor is the wrong instrument for this
failure. It works per source page, per claim, against that one paper's raw text — it asks
"does this paper say that?" A universal quantifier over a literature is not a claim about
any one paper, so it is invisible to a per-paper verifier by construction. Worse, the
overreach lived mostly in `overview.md` and a concept page, which the floor never reads at
all. `CLAUDE.md` does carry the rule ("scope superlatives precisely"), and the rule was
simply not followed — which is the exact failure mode this project keeps rediscovering:
**a paragraph that instructs is not a check that fails.**

WHAT IT CHECKS. Totalising language — universal quantifiers, superlatives, and appeals to
"the literature" / "the field" — in wiki pages, weighed against the number of source pages
actually ingested. The corpus size is the denominator: "every study" over 2 sources is
absurd on its face; over 80 it is merely a claim that needs a coverage statement.

Every hit is an ERROR unless the sentence carries an explicit scope marker. Three ways to
clear one, in descending order of preference:

  1. **Rewrite it to be true.** "In the one study ingested here, X" beats "all studies X".
  2. **Attribute it.** A totalising statement that is *reported from a source* rather than
     asserted by the wiki is fine — put the citation in the same sentence:
     "[[2023-Douglas-Methodsx]] states that most hyperscanning studies ...". A sentence
     containing a [[wikilink]] plus a reporting verb is treated as attributed.
  3. **Declare the scope.** `<!--scope: n=25 sources, Wave-1 batch, see syntheses/x.md-->`
     for a claim a synthesis page genuinely supports.

Usage:  python3 scripts/scope-check.py [--strict] [--paths wiki/overview.md ...]
Exit 1 if any unscoped totalising claim is found.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "wiki" / "sources"

# Totalising constructions. Deliberately targeted at claims about a BODY OF WORK, not at
# ordinary universals — "every epoch was baseline-corrected" is a fine sentence about one
# paper's methods, and matching it would make this check noise.
BODY = r"(?:stud(?:y|ies)|paper|work|research|literature|measure|result|finding|" \
       r"analys[ei]s|approach|method|model|experiment|review)\b"
PATTERNS = [
    # "any"/"each" are deliberately NOT here. They read as universals but overwhelmingly
    # appear in benign prose — "as in any ERP analysis", "not a shortcoming of any
    # particular study", "any coupling analysis on the lab's dyads must ..." (a prescription
    # about our own work, not a claim about a literature). Including them produced seven
    # false positives and zero true ones on the first run.
    (re.compile(rf"\b(every|all|none of the)\s+(?:\w+\s+){{0,3}}{BODY}", re.I),
     "universal quantifier over a body of work"),
    # The verb may sit several words after the noun ("No study of conversational EEG
    # has modelled ..."), so allow a gap — but still REQUIRE a verb, or this fires on
    # every "no measured error rate" in ordinary prose.
    (re.compile(rf"\bno\s+(?:\w+\s+){{0,2}}{BODY}(?:\s+\w+){{0,5}}\s+"
                rf"(?:is|are|was|were|has|have|does|do)\b", re.I),
     "universal negative over a body of work"),
    (re.compile(r"\bthe (?:whole |entire |existing |published )?literature\b", re.I),
     "appeal to 'the literature'"),
    (re.compile(r"\bthe field(?:'s)?\b", re.I), "appeal to 'the field'"),
    # Superlative must directly modify the body noun; a wider window matched things like
    # "met for the first time during the experiment".
    (re.compile(rf"\b(?:the )?(?:only|landmark|canonical|seminal|definitive)\s+"
                rf"(?:\w+\s+){{0,2}}{BODY}", re.I), "superlative claim"),
    (re.compile(rf"\bfirst\s+(?:\w+\s+){{0,1}}{BODY}\b", re.I), "priority claim"),
    (re.compile(r"\b(?:always|never|invariably|universally|without exception)\b", re.I),
     "absolute frequency claim"),
    (re.compile(rf"\b(?:most|the majority of)\s+(?:\w+\s+){{0,2}}{BODY}", re.I),
     "generalisation across a body of work"),
]

# A sentence that says we have NOT established something is the fix, not the failure. It
# necessarily names the thing it is declining to claim, so it will always trip the patterns
# above unless exempted.
HEDGE = re.compile(r"\b(not yet established|not established|open question|has not|have not|"
                   r"untested|unsurveyed|not a survey|do not upgrade|remains? to be|"
                   r"is not yet|are not yet|this wiki has not|no measured|not independently)\b",
                   re.I)
# "the literature on X" names a topic; it does not assert anything about that literature's
# contents. Distinct from "the literature is content-blind".
TOPIC_USE = re.compile(r"\bliterature\s+(?:on|about|for)\b", re.I)

# THE CORPUS QUALIFIER — the preferred fix for a totalising claim, and the only one that
# keeps the claim while making it true. A superlative bounded to what has actually been
# read is honest at any corpus size: "the only EEG hyperscanning study of X **in this
# wiki**" survives the wiki growing, whereas the unqualified form is a claim about the
# world that only a systematic review can make.
QUALIFIER = re.compile(
    r"\b(?:in|among|of|within|across)\s+(?:the\s+)?"
    r"(?:sources?|papers?|studies|literature|work|corpus|material)?\s*"
    r"(?:reviewed|ingested|surveyed|read|covered|screened|included)?\s*"
    r"(?:here|in this wiki|for this wiki|in this corpus|so far)\b"
    r"|\bin this wiki\b|\bin this corpus\b|\bingested here\b|\breviewed here\b"
    r"|\bof the (?:sources|papers|studies) (?:ingested|reviewed|covered)\b"
    r"|\bamong (?:the )?(?:sources|papers|studies) (?:ingested|reviewed|covered)\b"
    r"|\bin the literature reviewed\b|\bso far ingested\b", re.I)

# A page that IS a systematic review may make claims about a literature, because it has
# surveyed one. That is the sole carve-out, and it is deliberately narrow: the page must
# declare `regime: defensible` in its frontmatter, which per the bootstrap requires a
# frozen search plan with PRISMA-style accounting behind it. `regime: convenience` does
# not qualify — a convenience search is exactly the thing that cannot support "the only".
DEFENSIBLE_FM = re.compile(r"^regime:\s*defensible\s*$", re.M)

SCOPE_MARKER = re.compile(r"<!--\s*scope:[^>]*-->", re.I)
WIKILINK = re.compile(r"\[\[[^\]]+\]\]")
# A reporting verb turns a totalising sentence into an attributed one: the wiki is
# describing what a source says, not asserting it.
REPORTING = re.compile(r"\b(states?|reports?|claims?|describes?|notes?|argues?|found|"
                       r"characteris|self-described|according to|writes?|asserts?)\b", re.I)


# The eight sentences a human reviewer caught, plus eight benign ones an earlier, looser version of
# this check falsely flagged. Both halves matter: a check that catches everything by
# flagging everything is worse than none, because it gets switched off. Run with
# --self-test; qa.sh runs it on every pass so a future tightening cannot silently blind it.
SELF_TEST: list[tuple[bool, str]] = [
    (True,  "But every conversational coupling measure in this literature is content-blind by construction."),
    (True,  "But the field's measure is content-blind."),
    (True,  'But every published conversational coupling result stops at "the brains are related".'),
    (True,  "The landmark EEG hyperscanning study of unconstrained face-to-face conversation."),
    (True,  "This is the fault line running through the whole literature."),
    (True,  "Most studies of speech tracking use continuous encoding models."),
    (True,  "Coupling measures are always content-blind."),
    (True,  "No study of conversational EEG has modelled linguistic content."),
    (False, "Any coupling analysis on the lab's dyads must record and model the partners' relationship."),
    (False, "Epoch, baseline-correct, and average as in any ERP analysis."),
    (False, "Strangers met for the first time during the experiment."),
    (False, "No sampled fidelity audit yet, so there is no measured error rate to report."),
    (False, "Mapping the literature on bidirectional alignment between EEG and speech."),
    (False, "How widely that assumption holds across the literature is not yet established here."),
    (False, "[[2023-Douglas-Methodsx]] states that the majority of EEG hyperscanning studies focused on oscillatory measures."),
    (False, "That is a property of the measure, not a shortcoming of any particular study."),
    # The superlative rule, both ways round: unqualified is a claim about the world;
    # qualified to the corpus it is a claim about what we have read, and allowed.
    (True,  "This is the only EEG hyperscanning study of conversational N400 effects."),
    (False, "This is the only EEG hyperscanning study of conversational N400 effects in this wiki."),
    (False, "Among the sources reviewed here, this is the only study to model linguistic content."),
    (True,  "This is the first study to align LLM embeddings to conversational EEG."),
    (False, "Of the papers ingested so far, this is the first to align LLM embeddings to conversational EEG."),
]


def flagged(sent: str) -> str | None:
    """The label of the first pattern this sentence trips, or None if it is clean."""
    if SCOPE_MARKER.search(sent):
        return None
    if WIKILINK.search(sent) and REPORTING.search(sent):
        return None
    if HEDGE.search(sent) or TOPIC_USE.search(sent):
        return None
    if QUALIFIER.search(sent):
        return None          # bounded to what has actually been read — the preferred fix
    for rx, label in PATTERNS:
        if rx.search(sent):
            return label
    return None


def self_test() -> int:
    bad = 0
    for expect, sent in SELF_TEST:
        got = flagged(sent) is not None
        if got != expect:
            bad += 1
            kind = "MISSED (should flag)" if expect else "FALSE POSITIVE"
            print(f"  {kind}: {sent[:100]}")
    n_pos = sum(1 for e, _ in SELF_TEST if e)
    print(f"scope-check self-test: {len(SELF_TEST) - bad}/{len(SELF_TEST)} "
          f"({n_pos} must-flag, {len(SELF_TEST) - n_pos} must-not-flag)")
    return 1 if bad else 0


def corpus_size() -> int:
    return len(list(SOURCES.glob("*.md"))) if SOURCES.is_dir() else 0


def sentences(block: str):
    """Rough sentence split, good enough to localise a claim. Keeps the offset so the
    reported line number points at the paragraph the sentence lives in."""
    for s in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"*\[])", block):
        if s.strip():
            yield s.strip()


def targets(explicit: list[str] | None) -> list[Path]:
    if explicit:
        return [Path(p) if Path(p).is_absolute() else ROOT / p for p in explicit]
    out: list[Path] = []
    for sub in ("sources", "methods", "concepts", "syntheses"):
        d = ROOT / "wiki" / sub
        if d.is_dir():
            out += sorted(d.glob("*.md"))
    for name in ("overview.md", "index.md"):
        p = ROOT / "wiki" / name
        if p.is_file():
            out.append(p)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--paths", nargs="*", default=None, help="specific files to check")
    ap.add_argument("--strict", action="store_true", help="reserved; all hits are errors")
    ap.add_argument("--self-test", action="store_true",
                    help="check the patterns against known offenders and known-benign prose")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    n = corpus_size()
    errors: list[str] = []

    for page in targets(args.paths):
        if not page.is_file():
            continue
        try:
            rel = page.relative_to(ROOT)
        except ValueError:
            rel = page          # an out-of-tree file, e.g. a test fixture
        text = page.read_text(encoding="utf-8")
        if DEFENSIBLE_FM.search(text):
            continue          # a declared systematic review may characterise a literature
        for lineno, line in enumerate(text.split("\n"), 1):
            if not line.strip() or line.lstrip().startswith(">"):
                continue          # quote anchors are the SOURCE's words, not the wiki's
            if SCOPE_MARKER.search(line):
                continue
            for sent in sentences(line):
                label = flagged(sent)
                if label:
                    hit = next(rx.search(sent).group(0).strip()
                               for rx, lb in PATTERNS if lb == label and rx.search(sent))
                    errors.append(
                        f"{rel}:{lineno} — {label}: “{hit}” "
                        f"(corpus is {n} source page(s))\n"
                        f"        in: {sent[:150]}")

    for e in errors:
        print(f"  ERROR  {e}")
    print(f"\nscope-check: {len(errors)} unscoped totalising claim(s) "
          f"against a corpus of {n} source page(s).")
    if errors:
        print("Fix, in order of preference:")
        print("  1. Add a corpus qualifier — 'the only EEG hyperscanning study of X "
              "IN THIS WIKI', 'among the sources reviewed here'. Keeps the claim and "
              "makes it true; stays true as the corpus grows.")
        print("  2. Attribute it to a named source in the same sentence "
              "('[[page]] states that most ...') — then it is reporting, not asserting.")
        print("  3. Narrow it to what was actually read ('in the one study ingested here').")
        print("  4. <!--scope: ...--> only where a synthesis page genuinely supports it.")
        print("An UNQUALIFIED superlative is a claim about the world, and only a "
              "systematic review (a page declaring `regime: defensible`) can make one.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
