#!/usr/bin/env python3
"""search-semanticscholar.py — run a Semantic Scholar /paper/search over direct,
identified HTTP. The S2 counterpart to search-openalex.py, same output shape.

Why a script and not a search MCP / WebFetch. Three reasons:

  1. **You get a denominator.** `total` is S2's match count — the PRISMA
     "records identified" figure the defensible regime needs (bootstrap §7).
     Flag it as *approximate*: unlike OpenAlex's exact `meta.count`, S2's total
     is a relevance-search estimate.
  2. **You get quota.** S2 identifies callers by an `x-api-key` **HTTP header**.
     A URL-only fetch tool (WebFetch) physically cannot send it — there is no
     query-string alternative — so it stays in the single global bucket every
     unauthenticated caller on earth shares, which is the one that 429s. The
     fix is identification, not pacing.
  3. **You control what gets persisted.** S2 data requires attribution and may
     not be redistributed — so abstracts are fetched for screening but stripped
     from the JSONL unless you pass --keep-abstracts (see LICENSING below).

Setup — in your gitignored `.env` (see `.env.example`):

    SEMANTIC_SCHOLAR_API_KEY=...     # header-authenticated; unkeyed runs are flagged
    WIKI_CONTACT_EMAIL=you@university.edu

    set -a; source .env; set +a
    python3 scripts/search-semanticscholar.py --query 'EEG hyperscanning conversation' \\
        --max 25 --out raw/search-rounds/s2-round2/net-2a.jsonl

Examples:

    # relevance-ranked search, exact-ish total reported for the round file
    --query 'EEG representational alignment large language model'

    # count-only reconnaissance: how big is this net before you fetch it?
    --query 'EEG foundation model' --count-only

    # narrow by year range (S2 syntax) or field of study
    --query 'N400 surprisal' --year '2018-' --fields-of-study 'Medicine,Computer Science'

LICENSING: Semantic Scholar content is not CC0. Attribution is required
wherever S2-derived data is used, and the data may not be redistributed or
repackaged — so round files must carry paraphrased relevance notes, never
verbatim abstract text. This script therefore drops the `abstract` field on
write by default; --keep-abstracts is an explicit, deliberate override for
local screening scratch only, not for anything committed. Record the
attribution obligation in `wiki/attributions.md` the first time S2 data is kept.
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
    ap.add_argument("--query", required=True,
                    help="relevance search string (S2 `query=`)")
    ap.add_argument("--max", type=int, default=100,
                    help="max records to fetch, paged 100/request (default 100)")
    ap.add_argument("--year", help="S2 year range, e.g. '2015-' or '2015-2020'")
    ap.add_argument("--fields-of-study", dest="fields_of_study",
                    help="comma-joined, e.g. 'Medicine,Computer Science'")
    ap.add_argument("--count-only", action="store_true",
                    help="report the hit count and stop (cheap net-sizing)")
    ap.add_argument("--api-key", help="override SEMANTIC_SCHOLAR_API_KEY for this run")
    ap.add_argument("--keep-abstracts", action="store_true",
                    help="write S2 abstracts to --out (local scratch only — they are "
                         "publisher/S2-restricted and must not be committed)")
    ap.add_argument("--out", type=Path, help="write hits as JSONL to this path")
    args = ap.parse_args()

    try:
        res = W.search_semanticscholar(
            query=args.query, max_results=1 if args.count_only else args.max,
            api_key=args.api_key, year=args.year,
            fields_of_study=args.fields_of_study)
    except RuntimeError as e:  # rate-limited past the budget, or a bad request
        print(e, file=sys.stderr)
        return 2

    recs, total = res["records"], res["total"]
    total_str = "unknown" if total is None else f"{total:,}"
    print(f"Semantic Scholar — query: {args.query}"
          + ("" if res["keyed"] else "   [UNKEYED — shared anonymous bucket]"))
    print(f"  {total_str} total results (approximate — log as records identified, "
          "flagged approximate)" + ("" if args.count_only else f"; fetched {len(recs)}"))
    if args.count_only:
        return 0

    for r in recs[:10]:
        print(f"  {r['year'] or '----'}  {(r['doi'] or r['s2_id'] or '?'):<38}  {r['title'][:68]}")
    if len(recs) > 10:
        print(f"  … and {len(recs) - 10} more")
    with_abs = sum(1 for r in recs if r["abstract"])
    print(f"  abstracts recovered: {with_abs}/{len(recs)}")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as fh:
            for r in recs:
                out = r if args.keep_abstracts else {k: v for k, v in r.items()
                                                     if k != "abstract"}
                fh.write(json.dumps(out, ensure_ascii=False) + "\n")
        note = "" if args.keep_abstracts else " (abstracts stripped — S2 licensing)"
        print(f"  wrote {len(recs)} records → {args.out}{note}")
    if total and len(recs) < total:
        print(f"  (raise --max to fetch more than {len(recs)} of {total_str})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
