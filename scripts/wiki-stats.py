#!/usr/bin/env python3
"""
wiki-stats.py — structural QA + health report for the wiki. ENFORCING.

Scans wiki/**/*.md and reports page counts, broken wikilinks, orphans, missing
frontmatter, missing Source-file back-links, duplicate citekeys, unanchored
statistics in `## Key results`, missing synthesis-page disclosures, and the
stub-promotion backlog.

Findings are classified:
- ERRORS  — schema violations that make the wiki unreliable (missing required
  frontmatter, missing Source-file link, duplicate citekeys, unanchored
  statistics, missing synthesis Coverage/Disagreements disclosures).
  The script exits 1 when any exist.
- WARNINGS — expected-during-growth signals (deferred/broken wikilinks, orphan
  pages, stub backlog, case-mismatched wikilinks, source pages without a DOI).
  Exit 0, unless --strict.

This is the scriptable *structural* half of the QA pass (the *deep content*
QA and the fidelity audit are critical reads — see the bootstrap §6). Prints
a Markdown report to stdout; pass --write to also save it to wiki/stats.md.

Claim-anchor rule (see bootstrap §6): every statistic-bearing line in
`## Key results` must sit next to a verbatim-quote blockquote anchor
(`> "…" (p. X)`) — on the line before it or within the two lines after.
Numbers you computed yourself carry `<!--derived: how-->` instead; genuinely
unanchored lines can be suppressed with `<!--no-anchor: reason-->`.

Usage:
    python3 scripts/wiki-stats.py [--write] [--strict] [--project-root PATH]
Run from the project root. Or use scripts/qa.sh, the single entry point.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W

ROOT = Path(__file__).resolve().parent.parent

# Hub pages: maintained views of the whole wiki. They are not expected to have
# inbound links, and — critically — they don't COUNT as inbound-link sources
# (index.md links every page by design, which would make orphan detection
# vacuous).
HUB_PAGES = {"index", "log", "overview", "stats"}
STUB_PROMOTION_THRESHOLD = 3

DIR_TYPE = {"sources": "source", "methods": "method",
            "concepts": "concept", "syntheses": "synthesis"}

REQUIRED_FM = {
    "source": ["type", "year", "first_author", "journal", "citekey",
               "source_md", "date_added", "ingested_by", "verification",
               "verified_by"],
    "method": ["type", "canonical_name", "date_added"],
    "concept": ["type", "date_added"],
    # verified_by must be PRESENT on syntheses (its value may be empty until a
    # cross-provider reader has checked it) — a standing reminder that synthesis
    # pages carry a verification obligation before external use.
    "synthesis": ["type", "based_on", "regime", "date_added", "verified_by"],
}

# Valid values for the source-page verification: field (provenance ladder).
# NOTE (v0.4.1, 2026-07-31): the second pass is a CROSS-VENDOR AI re-read, so
# there is deliberately no "human-verified" rung — a human sign-off is optional
# and recorded in the separate `human_signoff:` field. See bootstrap §6
# "Verification levels (RAISE alignment)".
VERIFICATION_VALUES = {"none", "second-pass", "audited"}

# Model-name fragments -> provider, for the cross-provider decorrelation check.
# Only needs to catch the families this project actually routes to; an unknown
# name yields None and the check passes rather than guessing.
_PROVIDERS = {
    "anthropic": ("claude", "opus", "sonnet", "haiku", "fable"),
    "openai": ("gpt", "o1", "o3", "o4", "chatgpt", "openai"),
    "google": ("gemini", "palm", "bard"),
    "meta": ("llama",),
    "mistral": ("mistral", "mixtral"),
}


def _provider_of(model: str):
    m = (model or "").lower()
    for prov, frags in _PROVIDERS.items():
        if any(f in m for f in frags):
            return prov
    return None


def _same_provider(writer: str, verifier: str) -> bool:
    """True only when both resolve to the SAME known provider. Unknown names are
    not flagged — better a missed warning than a false accusation."""
    a, b = _provider_of(writer), _provider_of(verifier)
    return a is not None and a == b


# Where verify-page.py writes its result files. The LEDGER-vs-PAGE cross-check below is
# the single most important structural check in this file; see _verify_record for why.
VERIFY_DIR = ROOT / "validation" / "qa-data" / "verify"


def _verify_record(stem: str):
    """The floor's own result file for a page, or None if it never ran.

    This exists because of a real month-long failure in a wiki built from this template:
    82 pages were run through the verification floor, 51 of them passed cleanly, and every
    one of them still read `verification: none` because the write-back step silently
    stamped nothing. Nothing in QA compared what the floor had DONE against what the pages
    CLAIMED, so the two drifted apart invisibly. Prose in an operating document is advisory
    to a future session; a failing QA line is not."""
    p = VERIFY_DIR / f"{stem}.json"
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 — a corrupt record is "no usable record"
        return None


# What counts as a "statistic" for the claim-anchor rule. Conservative by
# design: sample sizes, p-values, common effect/test statistics, percentages,
# counted humans.
STAT_RE = re.compile(
    r"(\b[Nn]\s*=\s*\d)"
    r"|(\bp\s*[<=>]\s*0?\.\d)"
    r"|(\b(?:M|SD|SE|CI|OR|HR|RR)\s*[=:<>]\s*[-−]?\d)"
    r"|(\b(?:d|g|r|t|F|β|η2|ηp2|R2|χ2)\s*=\s*[-−]?\d?\.?\d)"
    r"|(\b\d+(?:\.\d+)?\s*%)"
    r"|(\b\d+\s+(?:participants|children|adults|infants|patients|subjects)\b)"
)
ANCHOR_SUPPRESS_RE = re.compile(r"<!--\s*(derived|no-anchor)\b")


def get_section(body: str, heading: str) -> str:
    """Return the text of a `## <heading>` section (up to the next ## or EOF)."""
    m = re.search(rf"^##\s+{re.escape(heading)}\s*$(.*?)(?=^##\s|\Z)",
                  body, flags=re.M | re.S)
    return m.group(1) if m else ""


def unanchored_stats(section_text: str) -> list:
    """Statistic-bearing lines in a section that lack an adjacent blockquote
    anchor and carry no suppression comment."""
    lines = section_text.splitlines()
    issues = []
    for i, line in enumerate(lines):
        s = line.strip()
        if not s or s.startswith(">"):
            continue
        if ANCHOR_SUPPRESS_RE.search(line):
            continue
        if not STAT_RE.search(line):
            continue
        window = ([lines[i - 1]] if i > 0 else []) + lines[i + 1:i + 3]
        if any(w.strip().startswith(">") for w in window):
            continue
        issues.append(s[:90])
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Structural QA for the wiki.")
    parser.add_argument("--write", action="store_true", help="Also write wiki/stats.md")
    parser.add_argument("--strict", action="store_true",
                        help="Exit non-zero on warnings too, not just errors")
    parser.add_argument("--project-root", type=Path, default=ROOT)
    args = parser.parse_args()

    wiki = args.project_root / "wiki"
    if not wiki.is_dir():
        print(f"No wiki directory at {wiki}", file=sys.stderr)
        return 1

    pages = sorted(p for p in wiki.rglob("*.md") if not p.name.startswith("."))
    names = {p.stem for p in pages}
    canon_by_lower = {n.lower(): n for n in names}
    # Synthesis pages are terminal documents — they cite, nothing cites them —
    # so they are exempt from orphan flagging.
    synth_stems = {p.stem for p in pages if p.parent.name == "syntheses"}

    counts = Counter()
    inbound = Counter()                # canonical page name -> inbound count
    broken = Counter()                 # missing target -> inbound count
    errors: list[str] = []
    warnings: list[str] = []
    citekey_owner: dict = {}

    for page in pages:
        text = page.read_text(encoding="utf-8")
        fm, body = W.parse_frontmatter(text)
        expected_type = DIR_TYPE.get(page.parent.name)
        ptype = fm.get("type") or expected_type or page.parent.name
        counts[ptype] += 1

        if expected_type and fm.get("type") and fm["type"] != expected_type:
            warnings.append(f"`{page.stem}` — frontmatter type `{fm['type']}` "
                            f"but lives in `{page.parent.name}/`")

        # --- wikilinks (skip hub pages as link *sources*, and self-links) ---
        if page.stem.lower() not in HUB_PAGES:
            for m in W.WIKILINK.finditer(text):
                target = W.link_target(m.group(1))
                if not target or target == page.stem:
                    continue
                canon = canon_by_lower.get(target.lower())
                if canon:
                    inbound[canon] += 1
                    if canon != target:
                        warnings.append(f"`{page.stem}` — case-mismatched wikilink "
                                        f"`[[{target}]]` (page is `{canon}`)")
                else:
                    broken[target] += 1

        # --- required frontmatter by page type ---
        if expected_type:
            absent = [f for f in REQUIRED_FM[expected_type] if f not in fm]
            if absent:
                errors.append(f"`{page.stem}` ({expected_type}) — missing "
                              f"frontmatter: {', '.join(absent)}")

        # --- source-page checks ---
        if expected_type == "source":
            if "**Source file:**" not in text:
                errors.append(f"`{page.stem}` — missing **Source file:** back-link")
            if not fm.get("doi"):
                warnings.append(f"`{page.stem}` — no DOI (fine for gray "
                                f"literature; verify it really has none)")
            ver = fm.get("verification")
            if isinstance(ver, str) and ver not in VERIFICATION_VALUES:
                errors.append(f"`{page.stem}` — verification: `{ver}` is not one "
                              f"of {sorted(VERIFICATION_VALUES)}")
            # A verified page must name the model that verified it, and that
            # model must not share a provider with the writer — cross-provider
            # decorrelation is the whole mechanism (CLAUDE.md).
            vby = str(fm.get("verified_by", "") or "").strip()
            if isinstance(ver, str) and ver in {"second-pass", "audited"}:
                if not vby:
                    errors.append(f"`{page.stem}` — verification: `{ver}` but "
                                  f"verified_by is empty; name the cross-provider "
                                  f"model and date that checked it")
                elif _same_provider(str(fm.get("ingested_by", "")), vby):
                    errors.append(f"`{page.stem}` — verified_by `{vby}` shares a "
                                  f"provider with ingested_by "
                                  f"`{fm.get('ingested_by')}`; the second pass "
                                  f"must be cross-provider")

            # --- LEDGER vs PAGE: what the floor did vs what the page claims ---
            # Three ways these can disagree, all of them silent without this check.
            rec = _verify_record(page.stem)
            if rec is not None and rec.get("status") == "PASS" and ver == "none":
                errors.append(f"`{page.stem}` — the floor PASSED this page "
                              f"(validation/qa-data/verify/{page.stem}.json) but it "
                              f"still reads verification: none. Run "
                              f"`scripts/reconcile-page.py {page.stem} --write-status`")
            if isinstance(ver, str) and ver in {"second-pass", "audited"} and rec is None:
                errors.append(f"`{page.stem}` — claims verification: `{ver}` but no "
                              f"result file exists in validation/qa-data/verify/. "
                              f"Never hand-set the ladder; only the floor may stamp it")
            if rec is not None and not str(rec.get("verifier_model", "")).strip():
                warnings.append(f"`{page.stem}` — its verify record predates "
                                f"provenance recording (no verifier_model), so it can "
                                f"never be attested to; re-run the floor to replace it")
            if "bootstrap_version" not in fm:
                warnings.append(f"`{page.stem}` — no bootstrap_version (which "
                                f"schema/protocol version ingested this?)")
            if str(fm.get("retracted", "")).lower() == "true":
                warnings.append(f"`{page.stem}` — marked retracted: confirm "
                                f"syntheses citing it have been updated")
            ck = (fm.get("citekey") or "").strip()
            if ck:
                if ck in citekey_owner:
                    errors.append(f"duplicate citekey `{ck}` — "
                                  f"`{citekey_owner[ck]}` and `{page.stem}`")
                else:
                    citekey_owner[ck] = page.stem
            for issue in unanchored_stats(get_section(body, "Key results")):
                errors.append(f"`{page.stem}` — unanchored statistic in "
                              f"Key results: “{issue}”")

        # --- synthesis-page disclosures ---
        if expected_type == "synthesis":
            if "**Coverage.**" not in body:
                errors.append(f"`{page.stem}` — synthesis missing the "
                              f"**Coverage.** disclosure line")
            if not re.search(r"^##\s+Disagreements", body, flags=re.M):
                errors.append(f"`{page.stem}` — synthesis missing the "
                              f"`## Disagreements and contested points` section")

    orphans = sorted(
        n for n in names
        if n.lower() not in HUB_PAGES and n not in synth_stems
        and inbound.get(n, 0) == 0
    )
    for n in orphans:
        warnings.append(f"`{n}` — orphan (no inbound links from content pages)")

    stub_promote = sorted(
        ((t, c) for t, c in broken.items() if c >= STUB_PROMOTION_THRESHOLD),
        key=lambda x: -x[1],
    )

    # ---------------------------------------------------------------- report
    lines = ["# Wiki health\n"]
    lines.append("## Counts")
    for t in sorted(counts):
        lines.append(f"- {t}: {counts[t]}")
    lines.append(f"- **total pages**: {len(pages)}\n")

    lines.append(f"## ERRORS ({len(errors)}) — must fix; QA exits 1")
    lines += [f"- {e}" for e in errors] or ["- none ✓"]
    lines.append("")

    lines.append(f"## Warnings ({len(warnings)})")
    lines += [f"- {w}" for w in warnings] or ["- none ✓"]
    lines.append("")

    lines.append(f"## Stub-promotion backlog (≥{STUB_PROMOTION_THRESHOLD} inbound refs)")
    lines += [f"- `[[{t}]]` — {c} inbound" for t, c in stub_promote] or ["- none ✓"]
    lines.append("")

    lines.append(f"## Deferred / broken links (all {len(broken)} missing targets)")
    lines += [f"- `[[{t}]]` — {c} ref(s)"
              for t, c in sorted(broken.items(), key=lambda x: -x[1])] or ["- none ✓"]
    lines.append("")

    report = "\n".join(lines)
    print(report)
    if args.write:
        (wiki / "stats.md").write_text(report + "\n", encoding="utf-8")
        print(f"(wrote {wiki / 'stats.md'})", file=sys.stderr)

    print(f"\nQA: {len(errors)} error(s), {len(warnings)} warning(s).",
          file=sys.stderr)
    if errors:
        return 1
    if args.strict and warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
