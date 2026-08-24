#!/usr/bin/env python3
"""
retrieve-ui — a local browser tool that makes manual full-text retrieval painless
and VISIBLE. Goal: every screened paper ends with both raw/pdf/<stem>.pdf
(reference archive) and raw/txt/<stem>.md (clipped text), on the same
YYYY-Author-Venue stem.

Fed by a raw/search-rounds/fulltext-status-*.csv (from scripts/fetch-fulltext.py).

Why this design: a downloaded PDF's text is compressed, so its DOI usually isn't in
the bytes — content-matching PDFs is unreliable, and ~/Downloads holds unrelated
files too (including the user's own personal clippings). So:
  * Obsidian Web Clipper .md files (plain text, DOI in frontmatter) are matched by
    a SURVIVOR DOI and moved straight to raw/txt/<stem>.md (no Clippings staging
    dir), then finalized by scripts/source-intake.py. Files whose DOI isn't in our
    survivor set are never touched — personal clips in ~/Downloads stay put.
  * PDFs are never guessed: the "Downloads to file" panel lists each pending PDF with
    a one-click paper picker, pre-selected to the paper you most recently opened via
    "Open →". Deterministic, safe, batch-friendly.
Every paper stays visible with PDF/text status, so progress is trackable.

Usage:
    python3 retrieve-ui/server.py [--status CSV] [--downloads DIR] [--port 8767]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "scripts"))
import wikilib as W  # noqa: E402

DOI_RE = re.compile(rb"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")


def load_status(path: Path) -> list[dict]:
    return list(csv.DictReader(path.open())) if path.is_file() else []


class Handler(BaseHTTPRequestHandler):
    status_rows: list = []
    by_doi: dict = {}
    doi_set: set = set()
    pdf_dir: Path = REPO / "raw" / "pdf"
    txt_dir: Path = REPO / "raw" / "txt"
    downloads: Path = Path.home() / "Downloads"
    repo: Path = REPO
    last_opened: dict | None = None
    dismissed: set = set()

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
        # The capture bookmarklet POSTs from the publisher's page (a foreign origin,
        # and a "public"→"localhost" request), so allow CORS + Private Network Access.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        # CORS preflight (Chrome's Private Network Access may preflight the capture POST).
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Length", "0")
        self.end_headers()

    # ---------------------------------------------------------------- state
    def _has_pdf(self, stem):  return bool(stem) and (self.pdf_dir / f"{stem}.pdf").is_file()
    def _has_txt(self, stem):  return bool(stem) and (self.txt_dir / f"{stem}.md").is_file()

    def _text_partial(self, stem) -> bool:
        """True when the ingested text looks abstract-only/truncated (re-clip)."""
        p = self.txt_dir / f"{stem}.md"
        if not stem or not p.is_file():
            return False
        try:
            _, body = W.read_page(p)
            return W.assess_text(body)["status"] == "partial"
        except Exception:
            return False

    def _pending(self, ext: str) -> dict:
        out = {}
        if not self.downloads.is_dir():
            return out
        for p in self.downloads.glob(f"*{ext}"):
            if p.name in self.dismissed:
                continue
            if p.with_suffix(p.suffix + ".crdownload").exists() or p.with_suffix(p.suffix + ".part").exists():
                continue
            out[p.name] = p
        return out

    def _survivor_doi(self, path: Path) -> str:
        """A survivor DOI found in the file's bytes (works for .md frontmatter and
        for any PDF that carries its DOI uncompressed in metadata). Only returns a
        DOI that belongs to our set, so a stray file never matches."""
        try:
            data = path.read_bytes()
        except Exception:
            return ""
        low = data.lower()
        for m in DOI_RE.finditer(low):
            d = W.clean_doi(m.group(0).decode("latin-1").rstrip(").,;"))
            if d in self.doi_set:
                return d
        return ""

    def _file_pdf(self, src: Path, stem: str) -> bool:
        try:
            with src.open("rb") as fh:
                if fh.read(5) != b"%PDF-":
                    return False
        except Exception:
            return False
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(self.pdf_dir / f"{stem}.pdf"))
        return True

    @staticmethod
    def _stamp_doi(text: str, doi: str) -> str:
        if not doi or re.search(r"(?im)^doi\s*:", text):
            return text
        if text.startswith("---"):
            lines = text.split("\n")
            lines.insert(1, f'doi: "{doi}"')
            return "\n".join(lines)
        return f'---\ndoi: "{doi}"\n---\n\n{text}'

    def _file_md(self, src: Path, stem: str, doi: str) -> bool:
        """Move a Web-Clipper .md from ~/Downloads straight into raw/txt/<stem>.md
        (stamping the DOI so source-intake can finalize it). No Clippings staging."""
        try:
            text = src.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return False
        self.txt_dir.mkdir(parents=True, exist_ok=True)
        (self.txt_dir / f"{stem}.md").write_text(self._stamp_doi(text, doi), encoding="utf-8")
        try:
            src.unlink()
        except Exception:
            pass
        return True

    def _autofile_clips(self) -> list:
        """Move Web-Clipper .md whose frontmatter DOI matches a survivor still
        missing its text straight into raw/txt/. Clips are plain text, so the DOI
        match is reliable; a clip whose DOI isn't ours is left in ~/Downloads."""
        filed = []
        for name, p in self._pending(".md").items():
            doi = self._survivor_doi(p)
            row = self.by_doi.get(doi) if doi else None
            if row and not self._has_txt(row["stem"]):
                if self._file_md(p, row["stem"], doi):
                    filed.append(row["stem"])
        return filed

    def _state(self) -> dict:
        autofiled = self._autofile_clips()
        # A DOI-matched clip just moved into raw/txt/ still needs its manifest
        # record + partial-check, so finalize once per batch. The next poll finds
        # nothing pending, so autofiled is empty and finalize is skipped.
        if autofiled:
            self._intake()
        papers, need_pdf_opts, need_text_opts = [], [], []
        n_pdf = n_txt = complete = n_partial = 0
        for r in self.status_rows:
            stem = r.get("stem", "")
            hp, ht = self._has_pdf(stem), self._has_txt(stem)
            tp = ht and self._text_partial(stem)
            done = hp and ht and not tp
            n_pdf += hp; n_txt += ht; complete += done; n_partial += bool(tp)
            status = "done" if done else ("progress" if (hp or ht) else "todo")
            papers.append({"doi": r.get("doi", ""), "stem": stem, "title": r.get("title", ""),
                           "result": r.get("result", ""), "has_pdf": hp,
                           "has_txt": ht, "text_partial": bool(tp), "status": status,
                           "doi_url": f"https://doi.org/{r.get('doi','')}" if r.get("doi") else ""})
            if not hp:
                need_pdf_opts.append({"stem": stem, "title": r.get("title", ""), "doi": r.get("doi", "")})
            if (not ht) or tp:   # no text yet, or partial (re-clip target)
                need_text_opts.append({"stem": stem, "title": r.get("title", ""), "doi": r.get("doi", "")})
        order = {"todo": 0, "progress": 1, "done": 2}
        rrank = {"bot-blocked-oa": 0, "not-oa": 1, "error": 2, "downloaded": 3}
        papers.sort(key=lambda x: (order[x["status"]], rrank.get(x["result"], 4), x["title"].lower()))
        # picker options alphabetized by title so a human can scan/type to find one
        # (ignore leading punctuation/brackets, e.g. translated "[...]" titles)
        sortkey = lambda o: re.sub(r"^[^a-z0-9]+", "", o["title"].lower())
        need_pdf_opts.sort(key=sortkey)
        need_text_opts.sort(key=sortkey)

        # pending PDFs to assign (clips already auto-filed above)
        pending = []
        for name, p in self._pending(".pdf").items():
            doi = self._survivor_doi(p)            # usually "" for PDFs (compressed)
            row = self.by_doi.get(doi) if doi else None
            pending.append({"filename": name, "kind": "pdf",
                            "match_stem": row["stem"] if row else "",
                            "match_title": row["title"] if row else ""})
        # .md not auto-filed (no DOI match, or the paper already has text — e.g. a
        # re-clip replacing a partial). Surface with its match so it can be assigned.
        for name, p in self._pending(".md").items():
            doi = self._survivor_doi(p)
            row = self.by_doi.get(doi) if doi else None
            pending.append({"filename": name, "kind": "md",
                            "match_stem": row["stem"] if row else "",
                            "match_title": row["title"] if row else ""})

        return {"total": len(self.status_rows), "n_pdf": n_pdf,
                "n_txt": n_txt, "n_partial": n_partial, "complete": complete, "papers": papers,
                "pending": pending, "need_pdf_opts": need_pdf_opts, "need_text_opts": need_text_opts,
                "last_opened": self.last_opened, "autofiled": autofiled}

    # ---------------------------------------------------------------- routes
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            return self._send(200, (HERE / "index.html").read_text(), "text/html; charset=utf-8")
        if path == "/api/state":
            return self._send(200, self._state())
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        try:
            if path == "/api/open":
                doi = W.clean_doi(str(data.get("doi", "")))
                row = self.by_doi.get(doi)
                type(self).last_opened = {"doi": doi, "stem": row["stem"], "title": row["title"]} if row else None
                return self._send(200, {"ok": True, "url": f"https://doi.org/{doi}"})
            if path == "/api/file":
                return self._send(200, self._file(data))
            if path == "/api/dismiss":
                type(self).dismissed = self.dismissed | {data.get("filename", "")}
                return self._send(200, {"ok": True})
            if path == "/api/intake":
                return self._send(200, self._intake())
            if path == "/api/capture-html":
                return self._send(200, self._capture_html(data))
            if path == "/api/regenerate":
                return self._send(200, {"ok": True, "written": self._regenerate_toclip()})
            return self._send(404, {"error": "not found"})
        except Exception as e:
            return self._send(500, {"ok": False, "error": str(e)})

    def _file(self, data) -> dict:
        stem, fn, kind = data.get("stem", ""), data.get("filename", ""), data.get("kind", "pdf")
        src = self.downloads / fn
        if not stem or not src.is_file():
            return {"ok": False, "error": "missing stem or file"}
        # The DOI to stamp comes from the paper the user assigned this clip to
        # (its survivor row), NOT from scanning the clip — IEEE/ARVO/etc. clips
        # often carry no DOI at all, and source intake keys entirely off a
        # frontmatter DOI. Assigning the stem IS the human telling us the paper.
        doi = data.get("doi", "")
        if not doi:
            row = next((r for r in self.status_rows if r.get("stem") == stem), None)
            doi = (row or {}).get("doi", "") or self._survivor_doi(src)
        ok = self._file_pdf(src, stem) if kind == "pdf" else self._file_md(src, stem, doi)
        return {"ok": ok, "stem": stem, "kind": kind}

    def _intake(self) -> dict:
        """Finalize source text in place: source-intake.py over raw/txt/ records the
        manifest + flags partials for each clip the UI has moved there."""
        try:
            r = subprocess.run([sys.executable, str(self.repo / "scripts" / "source-intake.py")],
                               cwd=str(self.repo), capture_output=True, text=True, timeout=300)
            out = (r.stdout + r.stderr).strip().splitlines()
            return {"ok": r.returncode == 0, "output": "\n".join(out[-25:])}
        except Exception as e:
            return {"ok": False, "output": f"source intake failed: {e}"}

    @staticmethod
    def _citation(doi: str) -> str:
        """Best-effort human citation from CrossRef (informational, for the manifest)."""
        msg = W.fetch_crossref(doi) if doi else None
        if not msg:
            return ""
        authors = msg.get("author") or []
        names = [f"{a.get('given','').strip()} {a.get('family','').strip()}".strip() for a in authors]
        astr = ", ".join(names[:3]) + (" et al." if len(names) > 3 else "")
        issued = (msg.get("issued") or {}).get("date-parts") or [[None]]
        year = issued[0][0] if issued and issued[0] else None
        title = (msg.get("title") or [""])[0]
        container = (msg.get("container-title") or [""])[0]
        if astr and year and title:
            return f"{astr} ({year}). {title}. *{container}*."
        return ""

    def _capture_html(self, data) -> dict:
        """Capture endpoint for the bookmarklet: take the rendered, authenticated DOM
        of an article page (which the human's browser session got past the paywall /
        bot check) and extract clean text with trafilatura → raw/txt/<stem>.md.

        The paper is identified by a survivor DOI found on the page, else by the paper
        last opened via 'Open →'. trafilatura is imported lazily, so the server stays
        stdlib-only unless you actually use capture (then run it under an env that has
        trafilatura — see scripts/requirements-optional.txt)."""
        html = data.get("html", "") or ""
        doi = W.clean_doi(str(data.get("doi", "")))
        if len(html) < 200:
            return {"ok": False, "error": "no HTML received"}
        row = self.by_doi.get(doi) if doi else None
        if not row and self.last_opened:                 # fall back to the last opened paper
            row = self.by_doi.get(self.last_opened.get("doi", ""))
        if not row:
            return {"ok": False, "error": "couldn't match a paper — click 'Open →' for it "
                    "first, or the page carries no survivor DOI"}
        stem, doi = row["stem"], W.clean_doi(row["doi"])
        try:
            import trafilatura
        except ImportError:
            return {"ok": False, "error": "this server has no trafilatura — restart it under "
                    "an env that has it (see scripts/requirements-optional.txt) to use HTML capture"}
        # Two extractors, keep the MORE COMPLETE one: trafilatura on the HTML gives
        # clean markdown, but on sites like IEEE that bury the body/references in
        # awkward markup it can truncate; the page's rendered innerText (sent by the
        # bookmarklet) is a floor that captures exactly what the human sees. Prefer a
        # 'full' result, then the one with more words.
        cands = []
        md = (trafilatura.extract(html, output_format="markdown", include_tables=True,
                                  include_comments=False, favor_recall=True) or "").strip()
        if md:
            cands.append(("trafilatura", md))
        itext = (data.get("text") or "").strip()
        if len(itext) >= 400:
            cands.append(("innerText", itext))
        if not cands:
            return {"ok": False, "error": "extracted no text — page may be JS-gated or not full text"}
        method, body = max(cands, key=lambda c: (W.assess_text(c[1])["status"] == "full",
                                                 W.assess_text(c[1])["words"]))
        if len(body) < 400:
            return {"ok": False, "error": f"extracted too little ({len(body)} chars) — JS-gated?"}
        via = f"retrieve-ui capture ({method})"
        title = (row.get("title") or "").replace('"', "'")
        src = data.get("url", "") or f"https://doi.org/{doi}"
        fm = (f'---\ndoi: "{doi}"\ntitle: "{title}"\nsource: "{src}"\n'
              f'retrieved_via: "{via}"\n---\n\n')
        self.txt_dir.mkdir(parents=True, exist_ok=True)
        (self.txt_dir / f"{stem}.md").write_text(fm + body, encoding="utf-8")
        assess = W.assess_text(body)
        W.append_manifest_record(self.repo / "raw" / "manifest.jsonl", {
            "file": f"{stem}.md", "kind": "txt", "citation": self._citation(doi),
            "doi": doi, "doi_origin": "page", "retrieved_via": via,
            "text_status": assess["status"], "text_words": assess["words"],
        })
        W.render_manifest_md(self.repo / "raw" / "manifest.jsonl", self.repo / "raw" / "manifest.md")
        return {"ok": True, "stem": stem, "status": assess["status"],
                "words": assess["words"], "method": method}

    def _regenerate_toclip(self) -> int:
        st = self._state()
        todo = [p for p in st["papers"] if p["status"] != "done"]
        L = ["# To-clip — full-text retrieval worklist", "",
             f"_PDF {st['n_pdf']}/{st['total']} · text {st['n_txt']}/{st['total']} · "
             f"complete {st['complete']}/{st['total']}._ Generated by retrieve-ui — regenerate, don't hand-edit.", "",
             "Get the **PDF** (→ `raw/pdf/`) and clip the **text** (Web Clipper → `~/Downloads`); a clip whose "
             "DOI matches a survivor is moved into `raw/txt/` automatically. 🟠 OA bot-blocked · 🔴 not OA "
             "(library) · ⚠️ lookup failed.", ""]
        groups = [("bot-blocked-oa", "🟠 Open-access, bot-blocked"), ("not-oa", "🔴 Not open-access (library)"),
                  ("error", "⚠️ Lookup failed"), ("downloaded", "✅ PDF auto-downloaded — needs text clip")]
        for key, head in groups:
            rows = [p for p in todo if p["result"] == key]
            if not rows:
                continue
            L.append(f"## {head} — {len(rows)}"); L.append("")
            for p in rows:
                need = ("PDF " if not p["has_pdf"] else "") + ("text" if not p["has_txt"] else "")
                L.append(f"- [ ] [{p['title']}]({p['doi_url']}) — `{p['stem']}` · need: {need.strip()}")
            L.append("")
        (self.repo / "raw" / "to-clip.md").write_text("\n".join(L))
        return len(todo)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", type=Path, default=REPO / "raw/search-rounds/fulltext-status-round1.csv")
    ap.add_argument("--downloads", type=Path, default=Path.home() / "Downloads")
    ap.add_argument("--pdf-dir", type=Path, default=REPO / "raw/pdf")
    ap.add_argument("--port", type=int, default=8767)
    args = ap.parse_args()

    rows = load_status(args.status)
    if not rows:
        print(f"! no status rows in {args.status} — run scripts/fetch-fulltext.py first", file=sys.stderr)
        return 2
    Handler.status_rows = rows
    Handler.by_doi = {W.clean_doi(r.get("doi", "")): r for r in rows if r.get("doi")}
    Handler.doi_set = set(Handler.by_doi)
    Handler.downloads = args.downloads.expanduser()
    Handler.pdf_dir = args.pdf_dir

    have = sum(1 for r in rows if r.get("stem") and (args.pdf_dir / f"{r['stem']}.pdf").is_file())
    print(f"retrieve-ui — {have}/{len(rows)} PDFs on disk · watching {Handler.downloads}")
    print(f"  clips -> {Handler.txt_dir}  ·  open http://localhost:{args.port}  (Ctrl-C to stop)")
    srv = HTTPServer(("127.0.0.1", args.port), Handler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
