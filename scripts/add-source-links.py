#!/usr/bin/env python3
"""Backfill / repair the **Source file:** link in wiki source pages.

Every page in wiki/sources/ should carry a clickable relative link to its raw
source (raw/txt, raw/pdf, or raw/epub), placed right after the one-liner, so a
reader can open and verify the source. The link is derived from the page's
`source_md` / `source_pdf` frontmatter fields.

Idempotent: skips a page that already has a `**Source file:**` line. URLs are
wrapped in angle brackets so filenames with spaces work.

Usage:
    python3 scripts/add-source-links.py [--dry-run | --check]

--check reports pages missing the link and exits 1 if any (for qa.sh);
it never edits. Run from the project root.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W

ROOT = Path(__file__).resolve().parent.parent

MARKER = "**Source file:**"


def resolve_link(raw_dir: Path, md_name: str, pdf_name: str):
    """Return list of (label, relpath) for whichever raw files are declared."""
    links = []
    if md_name:
        links.append((f"raw/txt/{md_name}", f"../../raw/txt/{md_name}"))
    if pdf_name:
        # chapters / epub-folder items live in raw/epub/, everything else in raw/pdf/
        if (raw_dir / "epub" / pdf_name).exists():
            links.append((f"raw/epub/{pdf_name}", f"../../raw/epub/{pdf_name}"))
        else:
            links.append((f"raw/pdf/{pdf_name}", f"../../raw/pdf/{pdf_name}"))
    return links


def build_line(links):
    parts = [f"[{label}](<{rel}>)" for label, rel in links]
    return f"{MARKER} " + " · ".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would be added; edit nothing.")
    parser.add_argument("--check", action="store_true",
                        help="Report-only mode for QA: exit 1 if any source "
                             "page lacks the link.")
    parser.add_argument("--project-root", type=Path, default=ROOT)
    args = parser.parse_args()

    src_dir = args.project_root / "wiki" / "sources"
    raw_dir = args.project_root / "raw"
    if not src_dir.is_dir():
        print(f"No source directory at {src_dir}", file=sys.stderr)
        return 1

    changed = skipped = noinfo = 0
    for f in sorted(src_dir.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        if MARKER in text:
            skipped += 1
            continue
        fm, _ = W.parse_frontmatter(text)
        md_name = (fm.get("source_md") or "").strip() if isinstance(fm.get("source_md"), str) else ""
        pdf_name = (fm.get("source_pdf") or "").strip() if isinstance(fm.get("source_pdf"), str) else ""
        links = resolve_link(raw_dir, md_name, pdf_name)
        if not links:
            print(f"NO SOURCE INFO: {f.name}")
            noinfo += 1
            continue
        if args.check:
            print(f"MISSING LINK: {f.name}")
            changed += 1
            continue
        line = build_line(links)
        lines = text.split("\n")
        # insert right after the one-liner (or the H1 as a fallback)
        idx = next((i for i, ln in enumerate(lines) if ln.startswith("**One-liner.**")), None)
        if idx is None:
            idx = next((i for i, ln in enumerate(lines) if ln.startswith("# ")), None)
        if idx is None:
            print(f"NO ANCHOR (no one-liner or H1): {f.name}")
            noinfo += 1
            continue
        new_lines = lines[:idx + 1] + ["", line] + lines[idx + 1:]
        if args.dry_run:
            print(f"DRY: {f.name}\n      {line}")
        else:
            f.write_text("\n".join(new_lines), encoding="utf-8")
            print(f"ADDED: {f.name}")
        changed += 1

    if args.check:
        print(f"\nCheck: {changed} page(s) missing the Source-file link, "
              f"{noinfo} with no source info, {skipped} OK.")
        return 1 if (changed or noinfo) else 0

    verb = "would add" if args.dry_run else "added"
    print(f"\nDone: {verb} {changed}, skipped {skipped} (already had link), "
          f"{noinfo} with no source info."
          + (" (DRY RUN — no files written.)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
