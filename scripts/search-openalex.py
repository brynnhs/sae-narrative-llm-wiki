#!/usr/bin/env python3
"""search-openalex.py — run an OpenAlex /works query over direct, identified HTTP.

Why a script and not the search MCP. Two reasons, both load-bearing:

  1. **You get a denominator.** The MCP returns a ranked top-N with no total;
     OpenAlex's `meta.count` is the exact number of matching works — the PRISMA
     "records identified" figure the defensible regime needs (bootstrap §7).
  2. **You get quota.** The MCP calls anonymously from a shared address, which
     lands in OpenAlex's contended common pool — the one whose *search* endpoint
     429s while single-DOI lookups keep working off cache. Sending `mailto=`
     moves the same query to the polite pool (100k requests/day, 10/s). The fix
     is identification, not pacing.

Setup — one line in your gitignored `.env` (see `.env.example`):

    WIKI_CONTACT_EMAIL=you@university.edu     # required; your polite-pool ticket
    OPENALEX_API_KEY=                         # optional, high-volume/premium only

    set -a; source .env; set +a
    python3 scripts/search-openalex.py --query '"steady-state visual evoked potential"' \\
        --max 200 --out raw/search-rounds/openalex-round1.jsonl

Examples:

    # full-text search, exact total reported for the round file
    --query 'SSVEP brain-computer interface'

    # add OpenAlex filters (comma = AND); works with or without --query
    --query 'SSVEP speller' --filter 'from_publication_date:2015-01-01,type:article'

    # a pure-filter net: everything citing a seed work (forward-citation chasing)
    --filter 'cites:W2100837269' --sort 'publication_year:desc'

    # count-only reconnaissance: how big is this net before you fetch it?
    --query 'neural entrainment' --count-only

Query syntax is OpenAlex's, not Scopus's: `--query` is a full-text search over
title/abstract/fulltext (quote phrases), and structured constraints go in
`--filter` (https://docs.openalex.org/api-entities/works/filter-works).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib as W  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", help="full-text search string (OpenAlex `search=`)")
    ap.add_argument("--filter", dest="filters",
                    help="OpenAlex filter expression, comma-joined AND "
                         "(e.g. 'from_publication_date:2015-01-01,type:article')")
    ap.add_argument("--max", type=int, default=100,
                    help="max records to fetch, paged 200/request (default 100)")
    ap.add_argument("--sort", help="e.g. 'cited_by_count:desc', 'publication_year:desc'. "
                                   "Omit to let OpenAlex relevance-rank a --query.")
    ap.add_argument("--count-only", action="store_true",
                    help="report the exact hit count and stop (cheap net-sizing)")
    ap.add_argument("--email", help="override WIKI_CONTACT_EMAIL for this run")
    ap.add_argument("--out", type=Path, help="write hits as JSONL to this path")
    args = ap.parse_args()

    if not args.query and not args.filters:
        ap.error("give --query, --filter, or both")

    try:
        res = W.search_openalex(query=args.query, filters=args.filters,
                                max_results=1 if args.count_only else args.max,
                                email=args.email, sort=args.sort)
    except RuntimeError as e:  # missing email, or rate-limited past the budget
        print(e, file=sys.stderr)
        return 2

    recs, total = res["records"], res["total"]
    total_str = "unknown" if total is None else f"{total:,}"
    print("OpenAlex — "
          + " ".join(filter(None, [f"query: {args.query}" if args.query else "",
                                   f"filter: {args.filters}" if args.filters else ""])))
    print(f"  {total_str} total results (exact — log this as records identified)"
          + ("" if args.count_only else f"; fetched {len(recs)}"))
    if args.count_only:
        return 0

    for r in recs[:10]:
        print(f"  {r['year'] or '----'}  {(r['doi'] or r['openalex_id'] or '?'):<38}  {r['title'][:68]}")
    if len(recs) > 10:
        print(f"  … and {len(recs) - 10} more")
    with_abs = sum(1 for r in recs if r["abstract"])
    print(f"  abstracts recovered: {with_abs}/{len(recs)}")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as fh:
            for r in recs:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"  wrote {len(recs)} records → {args.out}")
    if total and len(recs) < total:
        print(f"  (raise --max to fetch more than {len(recs)} of {total_str})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
