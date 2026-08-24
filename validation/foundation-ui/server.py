#!/usr/bin/env python3
"""
foundation-ui — screen the foundation candidates (co-citation + forward-snowball)
down to the seminal spine, with a first-pass keep/exclude + page tag pre-loaded.

Reads raw/search-rounds/foundation-firstpass.jsonl (rank, doi, title, year, cites,
cites_per_yr, votes, is_anchor, firstpass, page, reason). The PI confirms or
overrides each keep/exclude, edits the concept/method page, and adds a note.
Decisions are written to <out>/foundation-curation-<reviewer>.csv (upsert by rank).

Usage:
    python3 validation/foundation-ui/server.py [--reviewer AN]
        [--items raw/search-rounds/foundation-firstpass.jsonl]
        [--out validation/audit-data] [--port 8768]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

# Concept/method pages for the dropdown — loaded from pages.json (shared with
# scripts/foundation-finder.py). Replace pages.json with your field's taxonomy.
DEFAULT_PAGES = ["Concept", "Method", "Dataset/Benchmark", "Review/Synthesis", "Application/Context"]


def load_pages() -> list:
    p = HERE / "pages.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8")).get("pages") or DEFAULT_PAGES
        except Exception:
            pass
    return DEFAULT_PAGES


PAGES = load_pages()

COLS = ["rank", "doi", "title", "year", "votes", "cites", "is_anchor",
        "firstpass", "human_decision", "page", "reason", "note"]


class Handler(BaseHTTPRequestHandler):
    items: list = []
    by_rank: dict = {}
    saved: dict = {}          # rank -> {human_decision, page, note}
    out: Path = REPO / "validation" / "audit-data"
    reviewer: str = "AN"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _csv_path(self):
        return self.out / f"foundation-curation-{self.reviewer}.csv"

    def _write_csv(self):
        self.out.mkdir(parents=True, exist_ok=True)
        with self._csv_path().open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS)
            w.writeheader()
            for it in self.items:
                s = self.saved.get(it["rank"], {})
                row = {
                    "rank": it["rank"], "doi": it["doi"], "title": it["title"], "year": it["year"],
                    "votes": it["votes"], "cites": it["cites"], "is_anchor": it["is_anchor"],
                    "firstpass": it["firstpass"],
                    "human_decision": s.get("human_decision", it["firstpass"]),
                    "page": s.get("page", it["page"]),
                    "reason": it["reason"], "note": s.get("note", ""),
                }
                w.writerow(row)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            return self._send(200, (HERE / "index.html").read_text(), "text/html; charset=utf-8")
        if path == "/api/items":
            merged = []
            for it in self.items:
                s = self.saved.get(it["rank"], {})
                merged.append({**it,
                               "human_decision": s.get("human_decision", it["firstpass"]),
                               "page": s.get("page", it["page"]),
                               "note": s.get("note", "")})
            n_keep = sum(1 for m in merged if m["human_decision"] == "keep")
            return self._send(200, {"items": merged, "pages": PAGES, "reviewer": self.reviewer,
                                    "n_keep": n_keep, "total": len(merged),
                                    "n_overridden": sum(1 for m in merged if m["human_decision"] != m["firstpass"])})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        if path != "/api/save":
            return self._send(404, {"error": "not found"})
        try:
            rank = int(data.get("rank"))
            if rank not in self.by_rank:
                return self._send(400, {"ok": False, "error": "bad rank"})
            cur = self.saved.get(rank, {})
            for k in ("human_decision", "page", "note"):
                if k in data:
                    cur[k] = data[k]
            self.saved[rank] = cur
            self._write_csv()
            return self._send(200, {"ok": True})
        except Exception as e:
            return self._send(500, {"ok": False, "error": str(e)})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reviewer", default="AN")
    ap.add_argument("--items", type=Path, default=REPO / "raw" / "search-rounds" / "foundation-firstpass.jsonl")
    ap.add_argument("--out", type=Path, default=REPO / "validation" / "audit-data")
    ap.add_argument("--port", type=int, default=8768)
    args = ap.parse_args()

    if not args.items.is_file():
        print(f"! no items at {args.items} — run scripts/foundation-finder.py + the curation pass first", file=sys.stderr)
        return 2
    items = [json.loads(l) for l in args.items.read_text().splitlines() if l.strip()]
    Handler.items = items
    Handler.by_rank = {it["rank"]: it for it in items}
    Handler.out = args.out
    Handler.reviewer = args.reviewer

    # resume: load any prior decisions for this reviewer
    csvp = args.out / f"foundation-curation-{args.reviewer}.csv"
    if csvp.is_file():
        for r in csv.DictReader(csvp.open()):
            try:
                Handler.saved[int(r["rank"])] = {"human_decision": r.get("human_decision", ""),
                                                 "page": r.get("page", ""), "note": r.get("note", "")}
            except Exception:
                pass
        print(f"  resumed {len(Handler.saved)} prior decisions from {csvp}")

    print(f"foundation-ui — reviewer {args.reviewer} · {len(items)} candidates")
    print(f"  open  http://localhost:{args.port}   (Ctrl-C to stop) · saves → {csvp}")
    srv = HTTPServer(("127.0.0.1", args.port), Handler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
