#!/usr/bin/env python3
"""
source-intake.py — take Obsidian Web Clipper outputs into raw/txt/ with project naming.

This is the "source intake" step (getting raw source text onto disk), NOT
"ingest" — "ingest" is reserved for the later wiki-page creation step that
reads these source texts and drafts wiki pages.

Operates IN PLACE on raw/txt/ by default (there is no Clippings/ staging dir):
the retrieve-ui moves each Web-Clipper .md straight into raw/txt/ under its
canonical <stem>.md, and this finalizes them — parsing YAML frontmatter,
renaming any non-canonically-named clip to YYYY-FirstAuthor-ShortVenue.md,
appending a record to raw/manifest.jsonl (the append-only record), and
regenerating raw/manifest.md (a derived, human-readable view). Recording is
idempotent, so a repeated pass is a no-op. Point --src at another folder of
clips to move them in instead.

Frontmatter from Obsidian Web Clipper is often incomplete or polluted (especially
from ScienceDirect, where the `author:` field can be filled with abstract text).
The script falls back to CrossRef metadata when a DOI can be found. Pass
--no-crossref to disable the network fallback.

DOI trust rules:
- A DOI from frontmatter or the source URL is treated as the paper's own
  (a CrossRef title mismatch still prints a warning — it may be a mis-clip).
- A DOI scavenged from the body text may belong to a *cited* paper (reference
  lists), so it is accepted ONLY if the CrossRef title matches the clipping
  title. Unverifiable body DOIs (no network, no title) are rejected.

Usage:
    python3 scripts/source-intake.py [--dry-run] [--no-crossref]
                                        [--project-root PATH]

Exits 0 on success, 1 if any clipping could not be processed.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W

# Venue abbreviation overrides and venue/stem naming now live in wikilib (the
# single source of truth shared with fetch-fulltext.py): W.VENUE_ABBREV,
# W.venue_for, W.resolve_stem.

# Heuristic: an "author" entry is suspicious if it looks like a sentence
# (lots of words, contains common prose connectives, or runs > 8 words).
AUTHOR_PROSE_HINTS = re.compile(
    r"\b(however|thus|whereas|conversely|results showed|abstract|in this|"
    r"we investigated|specifically|moreover|the present study|"
    r"event related potential|n170|n400|n=)\b",
    re.IGNORECASE,
)


def looks_like_real_author(name: str) -> bool:
    """Heuristic: real author names are short, capitalized tokens free of prose."""
    if not name or len(name) > 80:
        return False
    if AUTHOR_PROSE_HINTS.search(name):
        return False
    tokens = name.split()
    # Real names usually have 2-5 tokens (e.g. "First Last", "F. M. Last")
    if not (2 <= len(tokens) <= 5):
        return False
    # Each token should start with an uppercase letter (allows initials like "M.")
    for tok in tokens:
        first_alpha = next((c for c in tok if c.isalpha()), None)
        if first_alpha is None or not first_alpha.isupper():
            return False
    return True


def first_author_surname(authors: list[str]) -> Optional[str]:
    """Return the surname of the first real-looking author, or None."""
    for author in authors:
        if looks_like_real_author(author):
            tokens = author.split()
            if not tokens:
                continue
            surname = re.sub(r"[^A-Za-z]", "", W.ascii_fold(tokens[-1]))
            if surname:
                return surname
    return None


def first_h1(body: str) -> str:
    m = re.search(r"^#\s+(.+)$", body, flags=re.M)
    return m.group(1).strip() if m else ""


def derive_fields(meta: dict, body: str, use_crossref: bool) -> dict:
    """Return a dict with year, surname, venue, citation, doi, doi_origin.
    None values where data could not be derived; caller decides whether to
    proceed."""
    doi, doi_origin = W.extract_doi(meta, body)
    clip_title = (meta.get("title") or "").strip() if isinstance(meta.get("title"), str) else ""
    if not clip_title:
        clip_title = first_h1(body)

    fm_year: Optional[str] = None
    if meta.get("published"):
        y = re.match(r"(\d{4})", str(meta["published"]))
        if y:
            fm_year = y.group(1)

    fm_authors = [a for a in (meta.get("author") or []) if isinstance(a, str)]
    fm_surname = first_author_surname(fm_authors)

    # CrossRef fallback + DOI verification
    msg = None
    if doi and use_crossref:
        msg = W.fetch_crossref(doi)

    if doi and doi_origin == "body":
        # A body-scan DOI is guilty until proven innocent: it must title-match.
        cr_title = (msg.get("title") or [""])[0] if msg else ""
        if not (clip_title and cr_title and W.title_match(clip_title, cr_title)):
            reason = (
                "no CrossRef metadata to verify against" if not msg
                else "CrossRef title does not match the clipping title"
            )
            print(f"  REJECTED body-scan DOI {doi} — {reason} "
                  f"(body DOIs can belong to cited papers). Add a doi: line to "
                  f"the clipping frontmatter if you know the right one.")
            doi, doi_origin, msg = None, "", None
    elif doi and msg and clip_title:
        cr_title = (msg.get("title") or [""])[0]
        if cr_title and not W.title_match(clip_title, cr_title):
            print(f"  WARNING: CrossRef title for {doi} doesn't match the clipping "
                  f"title — check this isn't a mis-clip.\n"
                  f"    clipping: {clip_title[:80]}\n"
                  f"    crossref: {cr_title[:80]}")

    cr_year = cr_surname = cr_container = cr_title_s = None
    cr_authors_full: Optional[list[str]] = None
    cr_volume = cr_pages = ""
    venue: Optional[str] = None
    if msg:
        issued = (msg.get("issued") or {}).get("date-parts") or [[None]]
        if issued and issued[0] and issued[0][0]:
            cr_year = str(issued[0][0])
        authors = msg.get("author") or []
        if authors:
            cr_surname = re.sub(r"[^A-Za-z]", "", W.ascii_fold(authors[0].get("family", "")))
            cr_authors_full = [
                f"{a.get('given','').strip()} {a.get('family','').strip()}".strip()
                for a in authors
            ]
        containers = msg.get("container-title") or []
        if containers:
            cr_container = containers[0]
        venue = W.venue_for(msg)
        titles = msg.get("title") or []
        if titles:
            cr_title_s = titles[0]
        cr_volume = str(msg.get("volume", "") or "")
        cr_pages = str(msg.get("page", "") or "")

    citation = None
    if cr_authors_full and cr_year and cr_title_s:
        author_str = ", ".join(cr_authors_full[:3])
        if len(cr_authors_full) > 3:
            author_str += " et al."
        vol_pages = ""
        if cr_volume:
            vol_pages = f" {cr_volume}"
            if cr_pages:
                vol_pages += f":{cr_pages}"
        citation = f"{author_str} ({cr_year}). {cr_title_s}. *{cr_container}*{vol_pages}."

    return {
        "year": fm_year or cr_year,
        "surname": fm_surname or cr_surname,
        "venue": venue,
        "citation": citation,
        "doi": doi,
        "doi_origin": doi_origin,
    }


def process_clipping(
    clip_path: Path,
    dest_dir: Path,
    manifest_jsonl: Path,
    manifest_md: Path,
    use_crossref: bool,
    dry_run: bool,
    overwrite: bool = False,
) -> bool:
    """Return True on success, False on skip/error."""
    meta, body = W.read_page(clip_path)
    name = clip_path.name

    # Cheap early-exit (no CrossRef): a clip already sitting in raw/txt under a name
    # that's recorded in the manifest with the same DOI + text_status is finalized —
    # skip before the network call. This keeps the UI's per-clip finalize pass O(1)
    # instead of re-CrossRef-ing every source text each time a new clip lands.
    in_dest = clip_path.parent.resolve() == dest_dir.resolve()
    if in_dest and not overwrite:
        doi0, _ = W.extract_doi(meta, body)
        st0 = W.assess_text(body)["status"]
        prior0 = {r.get("file"): r for r in W.load_manifest(manifest_jsonl)}.get(name)
        if prior0 and prior0.get("text_status") == st0 and prior0.get("doi", "") == (doi0 or ""):
            return True  # already taken in

    d = derive_fields(meta, body, use_crossref=use_crossref)
    missing = [k for k in ("year", "surname", "venue") if not d[k]]
    if missing:
        print(
            f"SKIP: {name} — missing {', '.join(missing)} "
            f"(have year={d['year']}, surname={d['surname']}, "
            f"venue={d['venue']}, doi={d['doi']})"
        )
        return False

    # Single source of truth for the stem, shared with fetch-fulltext.py: reuses
    # a DOI's existing stem (so .pdf/.md pair) and disambiguates a same
    # (year, surname, venue) collision with a DOI tail instead of clobbering.
    repo = dest_dir.parent.parent
    stem = W.resolve_stem(d["doi"], d["year"], d["surname"], d["venue"], repo)
    target_name = f"{stem}.md"
    target_path = dest_dir / target_name
    # Source intake operates IN PLACE on raw/txt (no Clippings staging dir): a clip
    # the retrieve-ui already moved here under its canonical <stem>.md just needs a
    # manifest record; a manually-dropped, oddly-named clip gets renamed first.
    in_place = clip_path.resolve() == target_path.resolve()
    if not in_place and target_path.exists() and not overwrite:
        # A DIFFERENT file already occupies this canonical name — a real duplicate
        # (same DOI / derived name). Re-clipping to replace a partial is --overwrite.
        print(f"SKIP: {name} → {target_name} already exists in raw/txt/ (use --overwrite to replace)")
        return False

    assess = W.assess_text(body)
    # Idempotent recording: skip re-appending if this file is already in the
    # manifest with the same DOI + text_status (so a repeated finalize pass — the
    # retrieve-ui runs one after every clip — doesn't pile up duplicate rows).
    prior = {r.get("file"): r for r in W.load_manifest(manifest_jsonl)}.get(target_name)
    unchanged = bool(prior) and prior.get("text_status") == assess["status"] \
        and prior.get("doi", "") == (d["doi"] or "")
    if in_place and unchanged and not overwrite:
        return True  # already taken in, nothing to do

    action = "DRY-RUN" if dry_run else ("RENAME" if not in_place else "RECORD")
    print(f"{action}: {name}")
    print(f"        → raw/txt/{target_name}")
    print(f"        citation: {d['citation'] or '(none derived)'}")
    print(f"        doi: {d['doi'] or '(none)'}"
          + (f" [{d['doi_origin']}]" if d['doi_origin'] else ""))

    if dry_run:
        return True

    dest_dir.mkdir(parents=True, exist_ok=True)
    if not in_place:
        clip_path.replace(target_path)
    if assess["status"] == "partial":
        print(f"        ⚠ PARTIAL clip ({assess['reason']}) — the full text may not have "
              f"made it into the clip; re-clip and re-intake (same stem overwrites). "
              f"Run scripts/check-fulltext.py to flag/track.")
    W.append_manifest_record(manifest_jsonl, {
        "file": target_name,
        "kind": "txt",
        "citation": d["citation"] or "",
        "doi": d["doi"] or "",
        "doi_origin": d["doi_origin"],
        "retrieved_via": "Obsidian Web Clipper",
        "text_status": assess["status"],
        "text_words": assess["words"],
    })
    W.render_manifest_md(manifest_jsonl, manifest_md)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Project root (default: parent of scripts/)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--overwrite", action="store_true",
        help="replace an existing raw/txt/<stem>.md (e.g. re-clipping to fix a "
             "partial/abstract-only source); the manifest view supersedes the old record",
    )
    parser.add_argument(
        "--no-crossref",
        action="store_true",
        help="Disable CrossRef fallback; use only frontmatter "
             "(body-scan DOIs are rejected — they can't be verified offline)",
    )
    parser.add_argument(
        "--src", type=Path, default=None,
        help="Directory of .md clips to take in (default: raw/txt itself — "
             "finalize in place). Point at another folder of clips to move them in.",
    )
    args = parser.parse_args()

    dest_dir = args.project_root / "raw" / "txt"
    src_dir = args.src or dest_dir
    manifest_jsonl = args.project_root / "raw" / "manifest.jsonl"
    manifest_md = args.project_root / "raw" / "manifest.md"

    if not src_dir.is_dir():
        print(f"No source directory at {src_dir}", file=sys.stderr)
        return 1

    clippings = sorted(p for p in src_dir.glob("*.md") if not p.name.startswith("."))
    if not clippings:
        print(f"No clips to take in from {src_dir}")
        return 0

    print(f"Source intake: {len(clippings)} clip(s) from {src_dir}\n")
    successes = failures = 0
    for clip in clippings:
        ok = process_clipping(
            clip, dest_dir, manifest_jsonl, manifest_md,
            use_crossref=not args.no_crossref,
            dry_run=args.dry_run,
            overwrite=args.overwrite,
        )
        if ok:
            successes += 1
        else:
            failures += 1
        print()

    summary = f"Done: {successes} processed, {failures} skipped."
    if args.dry_run:
        summary += " (DRY RUN — no files moved or manifest updated.)"
    print(summary)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
