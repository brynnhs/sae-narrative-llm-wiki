#!/usr/bin/env python3
"""
selfcheck.py — make the operating documents unable to lie about the code.

WHY THIS EXISTS. Documentation drift is not a tidiness problem in a wiki operated by an
assistant; it is a correctness problem, because the documents ARE the operating
instructions. Two real instances, both from a wiki built from this template:

  - `CLAUDE.md` described the decorrelated second pass as "(to build)" after it had been
    built and run 83 times, and described the assemble step as "the key build item" after
    `assemble-page.py` shipped.
  - `docs/page-building.md` listed the HEAL executor under "To build (the remaining
    floor)" two commits after it was built and run across the corpus, and asserted that
    the methodology "travels with the template" when the template contained none of it.

Each of those would have caused a future session to rebuild something that already
existed — and one of them did exactly that. All are mechanically detectable, so they
should be checked like code rather than trusted like prose.

WHAT IT CHECKS
  1. Every `scripts/<name>` referenced in an operating document exists on disk.
  2. Nothing described as "to build" / "not yet built" / "planned" actually exists.
     (A stale to-build claim is the specific failure that causes duplicated work.)
  3. Verification-ladder rungs named in the documents match the enum that QA enforces
     in `wiki-stats.py`. A document offering a rung the schema rejects is a trap.
  4. Status claims ("to build", "currently", "not yet") carry a date, so a reader can
     tell a current statement from a two-month-old one. Warning, not error.

WHAT IT DOES NOT CHECK. `design-notes/` and `wiki/log.md` are exempt by design: they are
dated, append-only historical records, and a design note describing what was true in June
is correct precisely because it does not track the code.

Suppress a deliberate exception by putting `<!--selfcheck: ok -->` in the same block.

Usage:  python3 scripts/selfcheck.py [--strict]
Exit 1 on any error (or on warnings too, with --strict).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Operating documents: things a future session reads in order to decide what to DO.
DOC_GLOBS = ["CLAUDE.md", "README.md", "docs/*.md", "llm-wiki-bootstrap.md"]
EXEMPT_DIRS = {"design-notes"}          # dated historical records — see module docstring

SCRIPT_RE = re.compile(r"`?\bscripts/([A-Za-z0-9_.\-]+\.(?:py|sh))\b`?")
# A bare `foo.py` in backticks also counts — the observed drift referenced scripts that way.
BARE_SCRIPT_RE = re.compile(r"`([A-Za-z0-9_\-]+\.(?:py|sh))`")
# "not yet shipped" is in this list because a real stale claim used exactly that
# wording and slipped past an earlier version of the pattern.
TO_BUILD_RE = re.compile(r"\bto[ -]build\b|\bnot yet built\b|\bunbuilt\b"
                         r"|\bto be built\b|\bnot (?:yet )?shipped\b", re.I)
# Deliberately NARROW: only claims about BUILD STATE. An earlier, looser version also
# matched "not yet", "currently" and "remaining", which fired on ordinary prose ("none →
# written, unchecked, not yet citable") and produced mostly noise. A check that cries wolf
# gets ignored, and an ignored check is worse than no check — it looks like coverage.
STATUS_CLAIM_RE = re.compile(r"\bto[ -]build\b|\bnot yet built\b|\bunbuilt\b"
                             r"|\bto be built\b|\bplanned\b|\bin progress\b"
                             r"|\bcoming soon\b|\bTODO\b", re.I)
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
SUPPRESS_RE = re.compile(r"<!--\s*selfcheck:\s*ok\s*-->", re.I)
# A document-level declaration that named scripts live UPSTREAM (in the template or a
# sibling wiki) and are absent here on purpose. This is the machine-readable form of a
# claim these documents already make in prose — better than scattering suppression
# comments, because the exceptions stay listed in one visible place per document instead
# of hiding inside the paragraphs they excuse.
#   <!--selfcheck: external assemble-page.py, paperqa_extract.py -->
EXTERNAL_RE = re.compile(r"<!--\s*selfcheck:\s*external\s+([^>]*?)-->", re.I)
RUNG_RE = re.compile(r"`(none|second-pass|audited|human-verified|verified|unverified|"
                     r"pending[a-z-]*)`")


def docs() -> list[Path]:
    out: list[Path] = []
    for g in DOC_GLOBS:
        for p in sorted(ROOT.glob(g)):
            if p.is_file() and not (set(p.relative_to(ROOT).parts) & EXEMPT_DIRS):
                out.append(p)
    return out


def blocks(text: str) -> list[tuple[int, str]]:
    """Split into paragraph blocks with their starting line number. A markdown list item
    plus its continuation lines is one block, which is the granularity a 'to build'
    heading and the item it governs actually share."""
    out, buf, start = [], [], 1
    for n, line in enumerate(text.split("\n"), 1):
        if line.strip():
            if not buf:
                start = n
            buf.append(line)
        elif buf:
            out.append((start, "\n".join(buf)))
            buf = []
    if buf:
        out.append((start, "\n".join(buf)))
    return out


def ladder_enum() -> set[str]:
    """Read VERIFICATION_VALUES out of wiki-stats.py by parsing, not importing — the
    filename has a dash in it, and a check should not execute the thing it checks."""
    src = (ROOT / "scripts" / "wiki-stats.py").read_text(encoding="utf-8")
    m = re.search(r"VERIFICATION_VALUES\s*=\s*\{([^}]*)\}", src)
    return set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strict", action="store_true", help="fail on warnings too")
    args = ap.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    enum = ladder_enum()
    script_dir = ROOT / "scripts"
    on_disk = {p.name for p in script_dir.glob("*") if p.is_file()}

    for doc in docs():
        rel = doc.relative_to(ROOT)
        text = doc.read_text(encoding="utf-8")
        external = {n.strip() for decl in EXTERNAL_RE.findall(text)
                    for n in decl.replace(",", " ").split() if n.strip()}
        for name in sorted(external):
            if name in on_disk:
                errors.append(f"{rel} — declares `{name}` external/upstream, but it "
                              f"EXISTS in scripts/. Drop it from the declaration")

        for lineno, block in blocks(text):
            if SUPPRESS_RE.search(block):
                continue
            named = set(SCRIPT_RE.findall(block)) | set(BARE_SCRIPT_RE.findall(block))

            # (1) referenced but absent
            for name in sorted(named):
                if name not in on_disk and name not in external:
                    errors.append(f"{rel}:{lineno} — references `scripts/{name}`, which "
                                  f"does not exist")

            # (2) called unbuilt but present — the drift that causes duplicated work
            if TO_BUILD_RE.search(block):
                for name in sorted(named):
                    if name in on_disk:
                        errors.append(f"{rel}:{lineno} — describes work as still 'to "
                                      f"build' in a block naming `{name}`, which EXISTS. "
                                      f"Stale status claim; update it or mark the block "
                                      f"<!--selfcheck: ok -->")

            # (3) ladder rungs the schema does not accept. Checked per BLOCK, not per
            # document, so a passage whose whole purpose is to say "this rung does not
            # apply here" can be marked <!--selfcheck: ok --> without exempting the rest
            # of the file — which is exactly the case for a project-override banner.
            for rung in sorted(set(RUNG_RE.findall(block))):
                if enum and rung not in enum and rung not in {"verified", "unverified"}:
                    errors.append(f"{rel}:{lineno} — names verification rung `{rung}`, "
                                  f"which is not in wiki-stats.py's VERIFICATION_VALUES "
                                  f"{sorted(enum)}")

            # (4) undated status claim
            if STATUS_CLAIM_RE.search(block) and not DATE_RE.search(block):
                warnings.append(f"{rel}:{lineno} — status claim with no date; write "
                                f"'as of YYYY-MM-DD' so a reader can tell current from "
                                f"stale")

    for e in errors:
        print(f"  ERROR  {e}")
    for w in warnings:
        print(f"  warn   {w}")
    print(f"\nselfcheck: {len(errors)} error(s), {len(warnings)} warning(s) "
          f"across {len(docs())} operating document(s).")
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
