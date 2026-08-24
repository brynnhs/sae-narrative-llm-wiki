#!/usr/bin/env python3
"""
fetch-fulltext.py — best-effort open-access PDF retrieval for a screened set.

For every DOI in a survivors CSV this queries Unpaywall for the best OA location,
downloads the OA PDF into raw/pdf/ named YYYY-Surname-Venue.pdf (the same
convention source-intake.py gives the clipped .md, so each .pdf pairs with its
future .md), and records a status row. The point is a precise manual queue: every
paper is classified so a human only chases what automation genuinely cannot get.

Result classes:
  - downloaded     : OA PDF saved to raw/pdf/
  - bot-blocked-oa : Unpaywall says is_oa, but the PDF host refused the automated
                     download (publisher bot-protection, e.g. MDPI/Akamai) — needs
                     a real browser / Obsidian Web Clipper. Landing URL recorded.
  - not-oa         : no OA copy found — institutional/library access. DOI link recorded.
  - error          : lookup/network failure.

PDFs are gitignored (raw/pdf/*.pdf): this is a LOCAL reference archive (we hold no
redistribution rights). The text basis for ingestion still comes from the Web
Clipper; this just guarantees every paper also has its PDF on disk.

Status written to <out> as CSV + JSONL (default raw/search-rounds/fulltext-status-round1.*).

Usage:
    python scripts/fetch-fulltext.py \
        --survivors raw/search-rounds/gate1-survivors-round1.csv \
        --email you@example.org [--limit N] [--sleep 1.0] [--id-col id]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import ipaddress
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import wikilib as W  # noqa: E402

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def stem_for(doi: str, repo: Path = REPO) -> str:
    """Source-file stem for a DOI, via the shared naming logic in wikilib
    (year-surname-venue from CrossRef, collision-disambiguated and stable per
    DOI). DOI slug fallback when CrossRef can't supply year/surname/venue."""
    msg = W.fetch_crossref(doi)
    year = surname = venue = None
    if msg:
        issued = (msg.get("issued") or {}).get("date-parts") or [[None]]
        if issued and issued[0] and issued[0][0]:
            year = str(issued[0][0])
        authors = msg.get("author") or []
        if authors:
            surname = re.sub(r"[^A-Za-z]", "", W.ascii_fold(authors[0].get("family", "")))
        venue = W.venue_for(msg)
    if year and surname and venue:
        return W.resolve_stem(doi, year, surname, venue, repo)
    return "doi-" + re.sub(r"[^A-Za-z0-9]+", "_", doi).strip("_")


def unpaywall(doi: str, email: str, timeout: float = 20.0) -> dict | None:
    url = f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={urllib.parse.quote(email)}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def pdf_candidates(uw: dict) -> list[str]:
    """OA PDF URLs to try, best first; de-duplicated, url_for_pdf preferred."""
    locs = []
    best = uw.get("best_oa_location")
    if best:
        locs.append(best)
    locs += [l for l in (uw.get("oa_locations") or []) if l is not best]
    urls: list[str] = []
    for l in locs:
        for key in ("url_for_pdf", "url"):
            u = (l or {}).get(key)
            if u and u not in urls:
                urls.append(u)
    return urls


def try_download(url: str, dest: Path, timeout: float = 40.0) -> bool:
    """Download iff the response is really a PDF. Returns True on success."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/pdf,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ctype = (r.headers.get("Content-Type") or "").lower()
            data = r.read()
    except Exception:
        return False
    if data[:5] == b"%PDF-" or "application/pdf" in ctype:
        dest.write_bytes(data)
        return True
    return False


def landing_url(uw: dict, doi: str) -> str:
    best = uw.get("best_oa_location") or {}
    return best.get("url") or f"https://doi.org/{doi}"


def institutional_access() -> tuple[bool, str]:
    """Do we currently hold an institutional IP? Returns (yes, description).

    Publisher access to subscription content is granted by **IP address**, so the only
    question that matters is what address we present — not which VPN client is running.
    An earlier version of this asked `scutil --nc list`, which only knows about macOS-native
    VPN configurations; it reported "no connected VPN" while a Cisco/GlobalProtect tunnel
    was up and the machine was plainly on the university network. A gate that blocks
    legitimate work is as bad as one that lets bad work through, so this now tests the
    substance directly.

    Method: read every local interface address and check it against the institution's
    netblocks, configured as WIKI_INSTITUTIONAL_NETS (comma-separated CIDRs) in `.env`.
    Purely local — no external IP-echo service, so no network call and nothing leaked.
    With no netblocks configured we cannot judge, and say so rather than guessing."""
    nets_raw = os.environ.get("WIKI_INSTITUTIONAL_NETS", "").strip()
    if not nets_raw:
        return False, ("WIKI_INSTITUTIONAL_NETS not set — cannot tell whether this "
                       "connection has institutional access")
    try:
        nets = [ipaddress.ip_network(n.strip(), strict=False)
                for n in nets_raw.split(",") if n.strip()]
    except ValueError as e:
        return False, f"WIKI_INSTITUTIONAL_NETS is malformed ({e})"

    addrs: list[tuple[str, str]] = []
    try:
        out = subprocess.run(["ifconfig"], capture_output=True, text=True, timeout=10).stdout
        iface = ""
        for line in out.splitlines():
            if line and not line[0].isspace():
                iface = line.split(":")[0]
            m = re.search(r"\binet (\d+\.\d+\.\d+\.\d+)", line)
            if m:
                addrs.append((iface, m.group(1)))
    except Exception:  # noqa: BLE001
        return False, "could not enumerate local interfaces"

    for iface, a in addrs:
        try:
            ip = ipaddress.ip_address(a)
        except ValueError:
            continue
        for n in nets:
            if ip in n:
                return True, f"institutional IP {a} on {iface} (matches {n})"
    return False, (f"no interface holds an address in {nets_raw} "
                   f"(checked {len(addrs)} local address(es))")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--survivors", type=Path, default=REPO / "raw/search-rounds/gate1-survivors-round1.csv")
    ap.add_argument("--id-col", default="id", help="column holding the DOI")
    ap.add_argument("--email", default="you@example.org",
                    help="your contact email for the Unpaywall API (use a real address)")
    ap.add_argument("--out", type=Path, default=REPO / "raw/search-rounds/fulltext-status-round1")
    ap.add_argument("--pdf-dir", type=Path, default=REPO / "raw/pdf")
    ap.add_argument("--sleep", type=float, default=1.0, help="seconds between DOIs (be polite)")
    ap.add_argument("--limit", type=int, default=0, help="process only the first N (0 = all)")
    ap.add_argument("--off-network-ok", action="store_true",
                    help="proceed without institutional access. Every not-oa row will be "
                         "stamped off-network, because it is then a fact about this "
                         "connection and not about the paper.")
    args = ap.parse_args()


    # NETWORK GATE. Publisher-hosted subscription content resolves by institutional IP, so
    # running this off-network silently converts "we have a subscription" into "not-oa".
    # Refuse rather than produce a status file whose verdicts cannot be trusted.
    on_net, why = institutional_access()
    if not on_net and not args.off_network_ok:
        print(f"! institutional access not detected ({why}).", file=sys.stderr)
        print("  Publisher-hosted subscription content resolves by institutional IP, so a "
              "run from here\n  will report subscribed papers as `not-oa` — a fact about "
              "this connection, not the paper.", file=sys.stderr)
        print("  Connect the institutional VPN (or move on-campus) and re-run, or pass "
              "--off-network-ok\n  to proceed anyway with every verdict stamped "
              "off-network.", file=sys.stderr)
        return 2
    net_state = "institutional" if on_net else "off-network"
    print(f"fetch-fulltext: network = {net_state} ({why})")


    rows = list(csv.DictReader(args.survivors.open()))
    if args.limit:
        rows = rows[: args.limit]
    args.pdf_dir.mkdir(parents=True, exist_ok=True)

    # `network` is part of every row on purpose: a status file must carry the conditions
    # under which it was produced, so a later session cannot read an off-network `not-oa`
    # as evidence the paper is unavailable.
    cols = ["doi", "stem", "title", "result", "network", "is_oa", "oa_status", "host_type",
            "pdf_url", "landing_url", "pdf_path", "note"]
    csv_path = args.out.with_suffix(".csv")
    jsonl_path = args.out.with_suffix(".jsonl")
    # Snapshot the DOI->stem registry now: opening csv_path in "w" mode (below)
    # truncates it, and when --out is the default registry CSV that would erase
    # the very stems resolve_stem() reuses. Stash the snapshot where wikilib
    # reads it so naming stays stable across a default run.
    W.STEM_REGISTRY_OVERRIDE = W.stem_registry(REPO)
    fcsv = csv_path.open("w", newline="")
    w = csv.DictWriter(fcsv, fieldnames=cols)
    w.writeheader()
    fjson = jsonl_path.open("w")

    tally = {"downloaded": 0, "bot-blocked-oa": 0, "not-oa": 0, "error": 0, "exists": 0}
    n = len(rows)
    print(f"fetch-fulltext: {n} DOIs · pdf -> {args.pdf_dir} · status -> {csv_path}", flush=True)

    for i, row in enumerate(rows, 1):
        doi = W.clean_doi(str(row.get(args.id_col, "")).strip())
        title = (row.get("title") or "").strip()
        rec = {c: "" for c in cols}
        rec.update(doi=doi, title=title, network=net_state)
        if not doi:
            rec.update(result="error", note="no DOI")
            tally["error"] += 1
        else:
            # Shared, deterministic naming: stem_for -> wikilib.resolve_stem
            # reuses a DOI's recorded stem and disambiguates a
            # same-(year,author,venue) collision with a DOI tail, so one paper's
            # PDF never overwrites another's (e.g. two Wang 2026 IEEE-JBHI papers).
            stem = stem_for(doi, REPO)
            rec["stem"] = stem
            dest = args.pdf_dir / f"{stem}.pdf"
            if dest.exists():
                rec.update(result="downloaded", pdf_path=str(dest.relative_to(REPO)), note="already on disk")
                tally["exists"] += 1
            else:
                uw = unpaywall(doi, args.email)
                if uw is None:
                    rec.update(result="error", note="unpaywall lookup failed")
                    tally["error"] += 1
                else:
                    rec["is_oa"] = "Y" if uw.get("is_oa") else "N"
                    rec["oa_status"] = uw.get("oa_status") or ""
                    best = uw.get("best_oa_location") or {}
                    rec["host_type"] = best.get("host_type") or ""
                    rec["landing_url"] = landing_url(uw, doi)
                    if uw.get("is_oa"):
                        got = False
                        for url in pdf_candidates(uw):
                            rec["pdf_url"] = url
                            if try_download(url, dest):
                                got = True
                                break
                        if got:
                            rec.update(result="downloaded", pdf_path=str(dest.relative_to(REPO)))
                            tally["downloaded"] += 1
                        else:
                            rec.update(result="bot-blocked-oa",
                                       note="is_oa but PDF host refused automated download — use Web Clipper")
                            tally["bot-blocked-oa"] += 1
                    else:
                        rec.update(result="not-oa", note="no OA copy — institutional/library access")
                        tally["not-oa"] += 1
        w.writerow(rec); fcsv.flush()
        fjson.write(json.dumps(rec) + "\n"); fjson.flush()
        print(f"  [{i}/{n}] {rec['result']:14} {doi}", flush=True)
        if i < n and doi:
            time.sleep(args.sleep)

    fcsv.close(); fjson.close()
    dl = tally["downloaded"] + tally["exists"]
    print("\n=== summary ===", flush=True)
    print(f"  PDF on disk:     {dl}  (downloaded {tally['downloaded']}, already had {tally['exists']})")
    print(f"  bot-blocked-OA:  {tally['bot-blocked-oa']}  (Web Clipper)")
    print(f"  not-OA:          {tally['not-oa']}  (library access)")
    print(f"  error:           {tally['error']}")
    print(f"  status: {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
