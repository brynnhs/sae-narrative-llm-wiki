#!/usr/bin/env python3
"""
foundation-finder.py — surface the field's seminal/foundational papers by letting
the literature vote, instead of recency or raw citation count.

Method (the "find the foundation first" approach, made reproducible):
  * SEED = the anchor papers (raw/anchor-papers.bib) + major reviews
    (raw/search-rounds/foundation-voters.txt).
  * BACKWARD co-citation: tally how many seeds reference each work (OpenAlex
    referenced_works). Referenced by many independent seeds = foundational by
    field consensus — robust to citation-count's age/field/review biases.
  * FORWARD snowball: for each anchor, the most-cited works that CITE it, tallied —
    catches recent foundations the (older) anchors can't cite.
  * Age-normalized citations (cites / years-since-publication) as a cross-check, so
    recent seminal methods aren't under-rated vs. decades-old classics.

Output: a ranked candidate-foundation list (md + csv) for human curation down to the
seminal ~50-60, each taggable to its concept/method page. This is Layer 1 (the
spine); the broad defensible search is Layer 2 (breadth), run separately.

The page taxonomy (concept/method pages a candidate can map to) + keyword hints are
read from validation/foundation-ui/pages.json, shared with foundation-ui — edit that
file for your field.

Usage:
    python3 scripts/foundation-finder.py [--anchors raw/anchor-papers.bib]
        [--voters raw/search-rounds/foundation-voters.txt] [--pages validation/foundation-ui/pages.json]
        [--out raw/search-rounds/foundation-candidates] [--year 2026]
        [--citers-per-anchor 25] [--min-back 2] [--top 120] [--email you@example.org]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

OA = "https://api.openalex.org/works"


def oa_get(url: str, email: str, tries: int = 3):
    req = urllib.request.Request(url, headers={"User-Agent": f"ncil-foundation-finder/1.0 (mailto:{email})"})
    for _ in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:
            time.sleep(1.0)
    return None


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


# Page taxonomy + keyword hints are loaded from pages.json (shared with foundation-ui)
# so the two stay in sync. Generic defaults below; replace with your field's pages.
DEFAULT_PAGES = ["Concept", "Method", "Dataset/Benchmark", "Review/Synthesis", "Application/Context"]
DEFAULT_HINTS = {
    "Review/Synthesis": ["review", "survey", "tutorial", "meta-analysis", "systematic"],
    "Dataset/Benchmark": ["dataset", "benchmark", "corpus"],
    "Method": ["method", "algorithm", "model", "framework", "approach"],
    "Concept": ["theory", "mechanism", "principle"],
}


def load_hints(pages_path: Path) -> dict:
    """Page -> keyword-hints map from pages.json (key 'hints'); generic default."""
    if pages_path and pages_path.is_file():
        try:
            return json.loads(pages_path.read_text(encoding="utf-8")).get("hints") or DEFAULT_HINTS
        except Exception:
            pass
    return DEFAULT_HINTS


def suggest_page(title: str, hints: dict) -> str:
    low = (title or "").lower()
    for page, kws in hints.items():
        if any(k in low for k in kws):
            return page
    return ""


def load_seed_dois(anchors: Path, voters: Path) -> tuple[set, set]:
    anchor_dois = set()
    if anchors.is_file():
        bib = anchors.read_text(encoding="utf-8", errors="replace")
        anchor_dois = {d.lower().replace("https://doi.org/", "").strip()
                       for d in re.findall(r'doi\s*=\s*[{"]([^}"]+)', bib, re.I)}
    voter_dois = set()
    if voters.is_file():
        for line in voters.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                voter_dois.add(line.lower().replace("https://doi.org/", "").strip())
    return anchor_dois, voter_dois


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    repo = Path(__file__).resolve().parent.parent
    ap.add_argument("--anchors", type=Path, default=repo / "raw" / "anchor-papers.bib")
    ap.add_argument("--voters", type=Path, default=repo / "raw" / "search-rounds" / "foundation-voters.txt")
    ap.add_argument("--pages", type=Path, default=repo / "validation" / "foundation-ui" / "pages.json",
                    help="page taxonomy + keyword hints (shared with foundation-ui)")
    ap.add_argument("--out", type=Path, default=repo / "raw" / "search-rounds" / "foundation-candidates")
    ap.add_argument("--year", type=int, default=date.today().year,
                    help="reference year for age-normalized cites/yr (default: current year)")
    ap.add_argument("--citers-per-anchor", type=int, default=25)
    ap.add_argument("--min-back", type=int, default=2, help="min backward votes to resolve a candidate")
    ap.add_argument("--top", type=int, default=120)
    ap.add_argument("--email", default="you@example.org", help="contact email for the OpenAlex polite pool")
    args = ap.parse_args()
    email = args.email
    hints = load_hints(args.pages)

    anchor_dois, voter_dois = load_seed_dois(args.anchors, args.voters)
    voter_dois -= anchor_dois
    seed = [("anchor", d) for d in sorted(anchor_dois)] + [("review", d) for d in sorted(voter_dois)]
    print(f"seed: {len(anchor_dois)} anchors + {len(voter_dois)} reviews = {len(seed)} voters", file=sys.stderr)

    anchor_oaids: set = set()
    back = Counter()                       # OA id -> # seeds referencing it
    fwd = Counter()                        # OA id -> # anchors it cites (forward)
    meta: dict = {}                        # OA id -> {title, year, cites, doi}
    resolved_voters = 0

    # --- resolve voters, collect their reference lists (backward co-citation) ---
    for kind, doi in seed:
        d = oa_get(f"{OA}?filter=doi:{urllib.parse.quote(doi)}&select=id,referenced_works&mailto={email}", email)
        res = (d or {}).get("results") or []
        if not res:
            continue
        resolved_voters += 1
        wid = res[0]["id"]
        if kind == "anchor":
            anchor_oaids.add(wid)
        for rw in res[0].get("referenced_works") or []:
            back[rw] += 1
        time.sleep(0.12)
    print(f"voters resolved: {resolved_voters}/{len(seed)} | distinct cited works: {len(back)}", file=sys.stderr)

    # --- forward snowball: top citers of each anchor ---
    for wid in sorted(anchor_oaids):
        short = wid.split("/")[-1]
        d = oa_get(f"{OA}?filter=cites:{short}&sort=cited_by_count:desc&per-page={args.citers_per_anchor}"
                   f"&select=id,title,publication_year,cited_by_count,doi&mailto={email}", email)
        for w in (d or {}).get("results") or []:
            fwd[w["id"]] += 1
            meta.setdefault(w["id"], {"title": w.get("title") or "", "year": w.get("publication_year") or 0,
                                      "cites": w.get("cited_by_count") or 0,
                                      "doi": (w.get("doi") or "").replace("https://doi.org/", "")})
        time.sleep(0.12)
    print(f"forward citers collected: {len(fwd)}", file=sys.stderr)

    # --- candidate pool: backward (>=min) + all forward; resolve missing metadata ---
    cand = {wid for wid, v in back.items() if v >= args.min_back} | set(fwd)
    cand -= set()  # keep anchors/voters too (they're legitimately foundational)
    to_resolve = [wid for wid in cand if wid not in meta]
    # resolve the most-promising first, cap to keep it quick
    to_resolve.sort(key=lambda w: back[w] + fwd[w], reverse=True)
    for wid in to_resolve[: args.top * 2]:
        m = oa_get(f"{OA}/{wid.split('/')[-1]}?select=title,publication_year,cited_by_count,doi&mailto={email}", email)
        if m:
            meta[wid] = {"title": m.get("title") or "", "year": m.get("publication_year") or 0,
                         "cites": m.get("cited_by_count") or 0,
                         "doi": (m.get("doi") or "").replace("https://doi.org/", "")}
        time.sleep(0.10)

    # --- dedup by normalized title (OpenAlex has dup works); merge votes ---
    merged: dict = {}
    for wid in cand:
        if wid not in meta:
            continue
        m = meta[wid]
        key = norm_title(m["title"]) or wid
        row = merged.get(key)
        b, f = back[wid], fwd[wid]
        if not row:
            merged[key] = {"title": m["title"], "year": m["year"], "cites": m["cites"],
                           "doi": m["doi"], "back": b, "fwd": f,
                           "is_anchor": wid in anchor_oaids}
        else:
            row["back"] += b
            row["fwd"] += f
            row["cites"] = max(row["cites"], m["cites"])
            row["year"] = row["year"] or m["year"]
            row["doi"] = row["doi"] or m["doi"]
            row["is_anchor"] = row["is_anchor"] or (wid in anchor_oaids)

    rows = list(merged.values())
    for r in rows:
        yr = r["year"] or 0
        r["cpy"] = r["cites"] / max(1, args.year - yr + 1) if yr else 0
        r["votes"] = r["back"] + r["fwd"]
        r["page"] = suggest_page(r["title"], hints)
    # rank by consensus connectivity (votes), then age-normalized citations
    rows.sort(key=lambda r: (r["votes"], r["cpy"]), reverse=True)
    rows = rows[: args.top]

    # --- write CSV + curation markdown ---
    csv_path = args.out.with_suffix(".csv")
    with csv_path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "votes", "back", "fwd", "year", "cites", "cites_per_yr",
                    "is_anchor", "suggested_page", "title", "doi"])
        for i, r in enumerate(rows, 1):
            w.writerow([i, r["votes"], r["back"], r["fwd"], r["year"], r["cites"],
                        f"{r['cpy']:.0f}", "Y" if r["is_anchor"] else "", r["page"], r["title"], r["doi"]])

    md = args.out.with_suffix(".md")
    L = ["# Foundation candidates — co-citation + forward-snowball (Round 2 spine)", "",
         f"_Seed: {len(anchor_dois)} anchors + {len(voter_dois)} reviews ({resolved_voters} resolved). "
         f"Ranked by **votes** (how many seeds connect to a paper: backward references + forward citers), "
         f"with **cites/yr** (age-normalized) as cross-check. ★ = a PI anchor._", "",
         "Curate down to the seminal ~50–60; fill the **page** column (concept/method page each anchors). "
         "`votes` resists citation-count's age/field/review biases; `cites/yr` keeps recent foundations fair.", "",
         "| # | votes | b/f | year | cites | c/yr | page? | title | DOI |",
         "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        star = "★" if r["is_anchor"] else ""
        doi = f"[{r['doi']}](https://doi.org/{r['doi']})" if r["doi"] else ""
        title = (r["title"] or "").replace("|", "/")[:80]
        L.append(f"| {i} | {r['votes']} | {r['back']}/{r['fwd']} | {r['year']} | {r['cites']} | "
                 f"{r['cpy']:.0f} | {r['page']} | {star}{title} | {doi} |")
    md.write_text("\n".join(L) + "\n")

    # --- anchor recall sanity ---
    titles_present = {norm_title(r["title"]) for r in rows}
    print(f"\nwrote {md} and {csv_path} ({len(rows)} candidates)")
    print(f"anchors surfaced in the ranked list: "
          f"{sum(1 for r in rows if r['is_anchor'])}/{len(anchor_oaids)} resolved anchors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
