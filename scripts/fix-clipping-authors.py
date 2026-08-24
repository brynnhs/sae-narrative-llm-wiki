#!/usr/bin/env python3
"""Repair abstract-as-author pollution in raw/txt clippings.

The Obsidian Web Clipper, on ScienceDirect/Elsevier pages, chops the abstract
into fake `author:` entries. This rewrites the `author:` frontmatter block with
the authoritative author list from CrossRef, using each file's own DOI (from
frontmatter, source URL, or — title-verified — body text).

Scans all of raw/txt/*.md; only touches files whose author block looks
polluted (an entry with >5 words). Idempotent: clean author blocks are left
untouched. Usually unnecessary — source-intake.py self-heals via CrossRef
when a DOI is present at ingest time.

Usage: python3 scripts/fix-clipping-authors.py [--dry-run]
Run from project root.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W

ROOT = Path(__file__).resolve().parent.parent

KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*:")


def crossref_authors(doi):
    msg = W.fetch_crossref(doi, timeout=30)
    if not msg:
        return [], ""
    out = []
    for a in msg.get("author", []):
        name = f"{a.get('given','').strip()} {a.get('family','').strip()}".strip()
        if name:
            out.append(name)
    title = (msg.get("title") or [""])[0]
    return out, title


def block_is_polluted(entries):
    for e in entries:
        inner = e.strip().lstrip("-").strip().strip('"').strip("[]")
        if len(inner.split()) > 5:
            return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--project-root", type=Path, default=ROOT)
    args = parser.parse_args()

    txt_dir = args.project_root / "raw" / "txt"
    if not txt_dir.is_dir():
        print(f"No raw/txt directory at {txt_dir}", file=sys.stderr)
        return 1

    changed = 0
    for f in sorted(txt_dir.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        lines = text.split("\n")
        try:
            ia = next(i for i, ln in enumerate(lines) if ln.strip() == "author:")
        except StopIteration:
            continue
        ie = next((j for j in range(ia + 1, len(lines)) if KEY_RE.match(lines[j])), None)
        if ie is None:
            print(f"could not find end of author block in {f.name}")
            continue
        entries = lines[ia + 1:ie]
        if not block_is_polluted(entries):
            continue

        meta, body = W.parse_frontmatter(text)
        doi, origin = W.extract_doi(meta, body)
        if not doi:
            print(f"POLLUTED but no DOI found: {f.name} — add a doi: line to "
                  f"its frontmatter and re-run")
            continue

        authors, cr_title = crossref_authors(doi)
        if not authors:
            print(f"NO CrossRef authors for {f.name} ({doi})")
            continue

        # A body-scan DOI may belong to a cited paper — require a title match.
        if origin == "body":
            clip_title = (meta.get("title") or "") if isinstance(meta.get("title"), str) else ""
            if not clip_title:
                m = re.search(r"^#\s+(.+)$", body, flags=re.M)
                clip_title = m.group(1).strip() if m else ""
            if not (clip_title and cr_title and W.title_match(clip_title, cr_title)):
                print(f"SKIP {f.name}: DOI {doi} came from body text and its "
                      f"CrossRef title doesn't match the clipping — add an "
                      f"explicit doi: line instead")
                continue

        new_block = [f'  - "[[{a}]]"' for a in authors]
        new_lines = lines[:ia + 1] + new_block + lines[ie:]
        print(f"{'DRY' if args.dry_run else 'FIX'}: {f.name}  "
              f"({len(entries)} polluted → {len(authors)} authors, doi {doi} [{origin}])")
        for a in authors:
            print(f"      {a}")
        if not args.dry_run:
            f.write_text("\n".join(new_lines), encoding="utf-8")
        changed += 1

    print(f"\nDone: {'would fix' if args.dry_run else 'fixed'} {changed} file(s)."
          + (" (DRY RUN)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
