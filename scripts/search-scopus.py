#!/usr/bin/env python3
"""search-scopus.py — run a Scopus (Elsevier) query via the Scopus Search API.

Scopus is fully documentable (exact query + total hit count), so unlike Google
Scholar it belongs in the *defensible-regime* search (see the search plan §3).
Output is raw search hits — dedupe by DOI against the other databases and run
LLM triage before screening.

Credentials come from the ENVIRONMENT, never the command line or the repo:
  ELSEVIER_API_KEY    required — your Scopus API key (https://dev.elsevier.com)
  ELSEVIER_INSTTOKEN  optional — institutional token for off-campus full access
                      (otherwise run on the institution network / VPN)
Put them in a gitignored `.env` (see `.env.example`) and load before running:

    set -a; source .env; set +a
    python3 scripts/search-scopus.py \\
        --query 'TITLE-ABS-KEY("steady-state visual evoked potential")' \\
        --max 50 --out raw/search-rounds/scopus-round1.jsonl

`--query` uses Scopus query syntax (TITLE-ABS-KEY(...), AND/OR, etc.). Full
results (and the COMPLETE view) require your institution's Scopus subscription.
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
    ap.add_argument("--query", required=True, help="Scopus query string")
    ap.add_argument("--max", type=int, default=25, help="max records to fetch (default 25)")
    ap.add_argument("--view", default="STANDARD", choices=["STANDARD", "COMPLETE"],
                    help="COMPLETE needs a subscription; adds author lists/abstracts")
    ap.add_argument("--out", type=Path, help="write hits as JSONL to this path")
    args = ap.parse_args()

    try:
        res = W.search_scopus(args.query, max_results=args.max, view=args.view)
    except RuntimeError as e:  # missing key — actionable message
        print(e, file=sys.stderr)
        return 2

    recs, total = res["records"], res["total"]
    total_str = "unknown" if total is None else f"{total:,}"
    print(f"Scopus — query: {args.query}")
    print(f"  {total_str} total results; fetched {len(recs)}")
    for r in recs[:10]:
        print(f"  {r['year'] or '----'}  {(r['doi'] or r['eid'] or '?'):<38}  {r['title'][:68]}")
    if len(recs) > 10:
        print(f"  … and {len(recs) - 10} more")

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
