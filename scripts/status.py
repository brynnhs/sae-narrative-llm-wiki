#!/usr/bin/env python3
"""
status.py — what state is this wiki ACTUALLY in? Run this first, every session.

WHY THIS EXISTS. This wiki is operated by an assistant reading CLAUDE.md and then acting.
That works right up until the prose and the repository disagree — and prose has no way to
notice it has gone stale. A sibling wiki built from this template spent a month in a state
where 82 pages had passed the verification floor and every one of them still read
`verification: none`; nothing was wrong with the pages and nothing was wrong with the
docs in isolation, but no command existed that would say so out loud.

This is that command. It reads the repository, not the documentation, and reports the
ledger: how many pages exist, where each sits on the verification ladder, what the floor
has actually done, and — most importantly — every place those two disagree.

Deliberately STDLIB-ONLY and runnable under any interpreter, including the system
python3. A session-start ritual that first requires activating a conda environment is a
ritual that gets skipped.

Usage:
    python3 scripts/status.py                # full ledger
    python3 scripts/status.py --floor-only   # just the verification section
Exit 0 always — this reports, it does not gate. `scripts/qa.sh` is the gate.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W  # noqa: E402  (stdlib-only; safe under any interpreter)

SOURCES = ROOT / "wiki" / "sources"
VERIFY_DIR = ROOT / "validation" / "qa-data" / "verify"
LADDER = ["none", "second-pass", "audited"]


def _pages(sub: str) -> list[Path]:
    d = ROOT / "wiki" / sub
    return sorted(d.glob("*.md")) if d.is_dir() else []


def _record(stem: str):
    p = VERIFY_DIR / f"{stem}.json"
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None



# ---------------------------------------------------------------- per-paper pipeline
# A paper moves queued -> retrieved -> text -> paged -> floored -> verified. Each state is
# READ FROM DISK, never remembered: the next legal step is computed, so a session does not
# have to reconstruct the workflow order from CLAUDE.md and get it wrong. This is the same
# move as floor.sh (collapse an ordered recipe into one command) applied to the whole
# ingest chain.
PIPELINE = [
    ("verified", "nothing — done"),
    ("floored",  "resolve flags: scripts/reconcile-page.py --all  (then --heal)"),
    ("paged",    "run the floor: scripts/floor.sh <stem>"),
    ("text",     "write the source page (schema in CLAUDE.md), then scripts/floor.sh <stem>"),
    ("retrieved", "convert to markdown: scripts/text-intake.py --survivors <csv> --id-col doi --all"),
    ("queued",   "retrieve: confirm VPN, then scripts/fetch-fulltext.py --survivors <csv>"),
]


def paper_states() -> dict:
    """stem -> (state, next action). Derived entirely from what is on disk."""
    txt = ROOT / "raw" / "txt"
    pdf = ROOT / "raw" / "pdf"
    stems = set()
    for d, pat in ((txt, "*.md"), (pdf, "*.pdf"), (SOURCES, "*.md")):
        if d.is_dir():
            stems |= {p.stem for p in d.glob(pat)}
    out = {}
    for s in sorted(stems):
        has_txt = (txt / f"{s}.md").is_file()
        has_pdf = (pdf / f"{s}.pdf").is_file()
        page = SOURCES / f"{s}.md"
        rec = _record(s)
        if page.is_file():
            fm, _ = W.read_page(page)
            ver = str(fm.get("verification", "none") or "none")
            if ver in ("second-pass", "audited"):
                state = "verified"
            elif rec is not None:
                state = "floored"
            else:
                state = "paged"
        elif has_txt:
            state = "text"
        elif has_pdf:
            state = "retrieved"
        else:
            state = "queued"
        nxt = dict(PIPELINE)[state]
        out[s] = (state, nxt)
    return out


def pipeline_section() -> list[str]:
    st = paper_states()
    out = ["## Per-paper pipeline", ""]
    if not st:
        out += ["Nothing retrieved yet.", ""]
        return out
    order = [k for k, _ in PIPELINE]
    for s, (state, nxt) in sorted(st.items(), key=lambda kv: order.index(kv[1][0])):
        out.append(f"  {state:10s} {s}")
    out.append("")
    stuck = [(s, n) for s, (st_, n) in st.items() if st_ != "verified"]
    if stuck:
        out.append("Next legal step per paper (computed from disk, not from memory):")
        seen = set()
        for s, n in stuck:
            if n not in seen:
                seen.add(n)
                out.append(f"  → {n}")
    out.append("")
    return out


def floor_section() -> list[str]:
    out: list[str] = ["## Verification floor", ""]
    pages = _pages("sources")
    if not pages:
        out += ["No source pages yet — the floor has nothing to run on.", ""]
        return out

    rungs: Counter = Counter()
    no_record, unstamped, unattestable, claimed_no_record = [], [], [], []
    flagged = []

    for p in pages:
        fm, _ = W.read_page(p)
        ver = str(fm.get("verification", "none") or "none")
        rungs[ver] += 1
        rec = _record(p.stem)
        if rec is None:
            no_record.append(p.stem)
            if ver in ("second-pass", "audited"):
                claimed_no_record.append(p.stem)
            continue
        if rec.get("status") == "PASS" and ver == "none":
            unstamped.append(p.stem)
        if rec.get("status") == "FLAG":
            flagged.append(p.stem)
        if not str(rec.get("verifier_model", "")).strip():
            unattestable.append(p.stem)

    out.append(f"{len(pages)} source page(s) · ladder: " +
               " · ".join(f"{r} {rungs.get(r, 0)}" for r in LADDER) +
               (f" · other {sum(v for k, v in rungs.items() if k not in LADDER)}"
                if any(k not in LADDER for k in rungs) else ""))
    out.append(f"{len(list(VERIFY_DIR.glob('*.json')))} verify record(s) on disk · "
               f"{len(no_record)} page(s) the floor has never run on · "
               f"{len(flagged)} page(s) currently FLAGged")
    out.append("")

    # The disagreements. These are the whole point of the file.
    problems = False
    if unstamped:
        problems = True
        out.append(f"!! {len(unstamped)} page(s) PASSED the floor but still read "
                   f"`verification: none` — the floor ran and nothing recorded it:")
        out += [f"     {s}" for s in unstamped[:10]]
        if len(unstamped) > 10:
            out.append(f"     … and {len(unstamped) - 10} more")
        out.append("   → fix: scripts/reconcile-page.py --all --write-status")
        out.append("")
    if claimed_no_record:
        problems = True
        out.append(f"!! {len(claimed_no_record)} page(s) CLAIM a verified rung with no "
                   f"verify record at all (hand-set ladder?):")
        out += [f"     {s}" for s in claimed_no_record[:10]]
        out.append("   → fix: run the floor for them, or reset them to `none`")
        out.append("")
    if unattestable:
        problems = True
        out.append(f"!! {len(unattestable)} verify record(s) name no verifier, so the "
                   f"pages they cover can never be attested to:")
        out += [f"     {s}" for s in unattestable[:10]]
        if len(unattestable) > 10:
            out.append(f"     … and {len(unattestable) - 10} more")
        out.append("   → fix: re-run the floor for them (scripts/floor.sh <stem>). Do NOT "
                   "backfill provenance from file timestamps — that asserts a check "
                   "nobody made.")
        out.append("")
    if not problems:
        out.append("✓ ledger and pages agree — no page claims more or less than the "
                   "floor actually did.")
        out.append("")

    # Next action, stated rather than left to be inferred.
    if no_record:
        out.append(f"NEXT: {len(no_record)} page(s) unverified → scripts/floor.sh --all")
    elif flagged:
        out.append(f"NEXT: {len(flagged)} FLAGged page(s) → scripts/reconcile-page.py "
                   f"--all  (then --heal for HEAL work-orders; ESCALATEs go to the "
                   f"third-vendor adjudicator)")
    elif unstamped or unattestable or claimed_no_record:
        out.append("NEXT: resolve the disagreements listed above.")
    else:
        out.append("NEXT: nothing outstanding on the floor.")
    out.append("")
    return out


def corpus_section() -> list[str]:
    out = ["## Corpus", ""]
    for sub, label in (("sources", "source"), ("methods", "method"),
                       ("concepts", "concept"), ("syntheses", "synthesis")):
        out.append(f"{len(_pages(sub)):4d}  {label} page(s)")
    raw_txt = ROOT / "raw" / "txt"
    raw_pdf = ROOT / "raw" / "pdf"
    out.append(f"{len(list(raw_txt.glob('*.md'))) if raw_txt.is_dir() else 0:4d}  "
               f"raw text file(s) · "
               f"{len(list(raw_pdf.glob('*.pdf'))) if raw_pdf.is_dir() else 0} PDF(s)")
    # Ingested-but-unpaged and paged-but-unsourced are both real drift; report the gap.
    stems_pages = {p.stem for p in _pages("sources")}
    stems_raw = {p.stem for p in raw_txt.glob("*.md")} if raw_txt.is_dir() else set()
    orphan_raw = sorted(stems_raw - stems_pages)
    if orphan_raw:
        out += ["", f"{len(orphan_raw)} raw source(s) with no wiki page yet:"]
        out += [f"     {s}" for s in orphan_raw[:10]]
        if len(orphan_raw) > 10:
            out.append(f"     … and {len(orphan_raw) - 10} more")
    out.append("")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--floor-only", action="store_true",
                    help="print only the verification-floor section")
    args = ap.parse_args()

    lines = [f"# Wiki status — {ROOT.name}", ""]
    if not args.floor_only:
        lines += corpus_section()
        lines += pipeline_section()
    lines += floor_section()
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
