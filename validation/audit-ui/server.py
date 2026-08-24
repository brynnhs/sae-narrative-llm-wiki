#!/usr/bin/env python3
"""
audit-ui — a zero-dependency local web app for the extraction-fidelity audit.

PROTOTYPE (2026-06). Purpose: let a rater score a wiki page against its source
paper through a structured form instead of hand-editing CSV. The claim-extraction
rules and UI are a first cut, refined as RAs hit real pages.

Design commitments (kept even in the prototype):
- **Zero dependencies** — Python standard library + one HTML file. Anyone can run it.
- **Shows only page + source** — the server only ever loads the page (as
  displayed) and the source; no build-pipeline bookkeeping leaks into the rater's
  view. Each rater works their own queue on their own branch (independence).
- **Deterministic claim set** — claims are extracted from the page the same way
  every time, so both raters score an identical list (the unit of analysis is fixed).
- **Same data schema, one source of truth** — the column layout is read from
  audit-form-template.csv (the canonical schema) at startup, and rows are
  appended in that exact format, which an optional analysis script also consumes — so the
  template, this tool, and the analysis can't silently drift apart.
- **Auto-timed** — elapsed time per page is recorded automatically (the effort
  measure), so raters don't log minutes by hand.

Usage:
    python3 validation/audit-ui/server.py --rater MB [--task DIR] [--port 8765]

A task DIR contains `page.md` (the wiki page under audit) and the source paper
as `source.pdf` (embedded) and/or `source.txt` (text fallback). Defaults to the
bundled `demo/` task. Output is appended to `output/audit-<rater>.csv`.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent

# The audit form's column schema has a SINGLE SOURCE OF TRUTH: the header row of
# validation/audit-form-template.csv. The webui reads it here, so the data it
# writes can never silently drift from the template (or from analyze.py, which
# consumes the same columns). validation/check-schema.py — run by scripts/qa.sh —
# asserts the tool, the template, and the analysis stay in agreement.
TEMPLATE_CSV = HERE.parent / "audit-form-template.csv"

# Used only if the template is missing/unreadable (kept identical to its header);
# the loader prefers the file, so the template stays canonical.
_FALLBACK_COLUMNS = ["page", "claim_id", "rater", "quote_ok", "number_ok",
                     "direction_ok", "scope_ok", "fabrication", "severity",
                     "minutes", "notes"]


def load_schema(template: Path = TEMPLATE_CSV) -> list:
    """Read the audit form's column names from the template's header row (the
    single source of truth). Fall back to the literal list if the file is
    unavailable, warning so any drift is visible."""
    try:
        with template.open(encoding="utf-8") as fh:
            header = next(csv.reader(fh))
        cols = [c.strip() for c in header if c.strip()]
        if cols:
            return cols
    except (OSError, StopIteration) as exc:
        print(f"  ! could not read schema from {template} ({exc}); "
              f"using built-in fallback columns")
    return list(_FALLBACK_COLUMNS)


CSV_COLUMNS = load_schema()

# ---------------------------------------------------------------- claim parsing

PAGE_RE = re.compile(r"pp?\.\s*\d+(?:\s*,\s*\d+)*", re.I)
FIGTBL_RE = re.compile(r"(?:Table|Fig(?:ure)?\.?)\s*\d+[A-Za-z]?", re.I)

def make_locator(anchor_text: str) -> str:
    """Concise 'go here' pointer from an anchor: optional Table/Fig + page(s),
    e.g. 'Table 1, p. 187' or 'p. 184'. Finds the page token ANYWHERE in the
    anchor (not only when a parenthetical starts with 'p.'), so table/figure-
    anchored claims (the headline kr's) still get a locator."""
    pg = PAGE_RE.search(anchor_text)
    ft = FIGTBL_RE.search(anchor_text)
    return ", ".join(p for p in (ft.group(0) if ft else "", pg.group(0) if pg else "") if p)


def split_sections(md: str) -> dict:
    """Return {heading: body} for each `## Heading` section."""
    out, cur, buf = {}, None, []
    for line in md.splitlines():
        m = re.match(r"^##\s+(.*)$", line)
        if m:
            if cur is not None:
                out[cur] = "\n".join(buf)
            cur, buf = m.group(1).strip(), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf)
    return out


def extract_bullets(text: str, prefix: str, require_digit: bool) -> list:
    """Extract list-item claims with their quote anchors. Deterministic:
    numbers items in document order. An item's anchor is the blockquote
    line(s) that follow it before the next bullet."""
    claims, lines, n, i = [], text.splitlines(), 0, 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^\s*[-*]\s+", line):
            ctext = re.sub(r"^\s*[-*]\s+", "", line).strip()
            anchor, j = [], i + 1
            while j < len(lines):
                nxt = lines[j]
                if re.match(r"^\s*[-*]\s+", nxt):
                    break
                s = nxt.strip()
                if s.startswith(">"):
                    anchor.append(s.lstrip(">").strip().strip('"'))
                elif s and not s.startswith("<!--"):
                    ctext += " " + s
                j += 1
            i = j
            if require_digit and not re.search(r"\d", ctext):
                continue
            derived = "<!--derived" in ctext.lower() or "<!--derived" in " ".join(anchor).lower()
            # strip HTML comments and any explicit "kr1:"-style label the page carries
            ctext = re.sub(r"<!--.*?-->", "", ctext).strip()
            ctext = re.sub(r"^[A-Za-z]+\d+:\s*", "", ctext)
            anchor_text = re.sub(r"<!--.*?-->", "", " ".join(anchor)).strip()
            n += 1
            claims.append({
                "id": f"{prefix}{n}",
                "text": ctext,
                "anchor": anchor_text,
                "locator": make_locator(anchor_text),
                "derived": derived,
            })
        else:
            i += 1
    return claims


def extract_claims(md: str) -> list:
    """Page → ordered claim list. Key-results bullets (kr#) + methods bullets
    that carry a number (m#). Superlatives and missed assertions are caught by
    the page-level sweep and the 'add a claim' control, not auto-extracted in
    this prototype."""
    secs = split_sections(md)
    claims = []
    for heading, body in secs.items():
        if heading.lower().startswith("key results"):
            claims += extract_bullets(body, "kr", require_digit=False)
    for heading, body in secs.items():
        if heading.lower().startswith("methods"):
            claims += extract_bullets(body, "m", require_digit=True)
    return claims


def page_title(md: str) -> str:
    m = re.search(r"^#\s+(.+)$", md, flags=re.M)
    return m.group(1).strip() if m else "(untitled page)"


def frontmatter_doi(md: str) -> str:
    m = re.search(r"^doi:\s*(.+)$", md, flags=re.M)
    return m.group(1).strip().strip("\"'") if m else ""


# ------------------------------------------------------------------ git sync
#
# Auto-sync runs on EVERY page submit (not end-of-session), so a rater cannot
# forget to commit or lose work between pages. Each rater works on their own
# branch (audit/<rater>) with their own file (audit-<rater>.csv), so commits
# and pushes never touch another rater's work — two layers of insulation.

def _git(repo: Path, *args, timeout=30):
    """Run a git command in `repo`, never prompting (fails fast if auth is
    missing rather than hanging the server)."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, env=env, timeout=timeout)


def git_repo_root(start: Path):
    try:
        r = _git(start, "rev-parse", "--show-toplevel")
        return Path(r.stdout.strip()) if r.returncode == 0 else None
    except Exception:
        return None


def ensure_branch(repo: Path, rater: str) -> str:
    """Put the rater's clone on branch audit/<rater> (create if needed). Returns
    the branch actually checked out (the current one if the switch fails, e.g.
    a dirty tree)."""
    target = f"audit/{rater}"
    cur = _git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if cur == target:
        return target
    exists = _git(repo, "rev-parse", "--verify", target).returncode == 0
    co = _git(repo, "checkout", target) if exists else _git(repo, "checkout", "-b", target)
    if co.returncode != 0:
        print(f"  ! could not switch to {target} (staying on '{cur}'): "
              f"{co.stderr.strip()[:160]}")
        return cur
    print(f"  branch: {target}")
    return target


def git_sync(repo: Path, outfile: Path, rater: str, page: str) -> dict:
    """Commit the rater's file and push their branch. Commit always (local
    safety); push best-effort (a network/auth failure is reported but the work
    is safely committed and will go up on the next page)."""
    _git(repo, "add", str(outfile))
    c = _git(repo, "commit", "-m", f"audit {rater}: {page}")
    committed = c.returncode == 0
    nothing = "nothing to commit" in (c.stdout + c.stderr)
    pushed, detail = False, ""
    if committed:
        p = _git(repo, "push", "origin", "HEAD")
        pushed = p.returncode == 0
        detail = p.stderr.strip()[:200]
    if committed and pushed:
        msg = "committed & pushed ✓"
    elif committed:
        msg = "committed locally — push failed (check git auth/network); will retry next page"
    elif nothing:
        msg = "no new changes to sync"
    else:
        msg = "git error: " + (c.stderr.strip()[:160] or "see console")
    return {"committed": committed, "pushed": pushed, "message": msg, "detail": detail}


# ---------------------------------------------------------------- HTTP handler


class AuditHandler(BaseHTTPRequestHandler):
    # set by the server factory. `tasks` is this rater's assigned queue; each
    # rater runs their own server with their own queue and output file, so a
    # rater only ever sees their own assigned pages and never another rater's
    # scores.
    tasks: list = [HERE / "demo"]
    idx: int = 0
    rater: str = "??"
    out_dir: Path = HERE / "output"
    sync: bool = False
    repo: Path = None

    def log_message(self, *a):  # quieter console
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self._send(200, (HERE / "index.html").read_text(encoding="utf-8"),
                       "text/html; charset=utf-8")
        elif path == "/api/task":
            self._send(200, self._task())
        elif path == "/pdf":
            cur = self._cur()
            pdf = (cur / "source.pdf") if cur else None
            if pdf and pdf.is_file():
                self._send(200, pdf.read_bytes(), "application/pdf")
            else:
                self._send(404, {"error": "no source.pdf"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/save":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        try:
            result = self._save(data)
            self._send(200, {"ok": True, **result})
        except Exception as e:  # prototype: surface the error to the UI
            self._send(500, {"ok": False, "error": str(e)})

    # ---- task queue + save ----

    def _cur(self):
        return self.tasks[self.idx] if self.idx < len(self.tasks) else None

    def _task(self):
        cur = self._cur()
        if cur is None:  # queue exhausted
            return {"done": True, "rater": self.rater, "total": len(self.tasks)}
        md = (cur / "page.md").read_text(encoding="utf-8")
        src_txt = cur / "source.txt"
        return {
            "rater": self.rater,
            "index": self.idx + 1,
            "total": len(self.tasks),
            "page": (cur / "page.md").name,
            "page_title": page_title(md),
            "doi": frontmatter_doi(md),
            "claims": extract_claims(md),
            "has_pdf": (cur / "source.pdf").is_file(),
            "source_text": src_txt.read_text(encoding="utf-8") if src_txt.is_file()
                           else "(no local copy of this source — open the published paper via the DOI link above)",
            "sync": self.sync,
        }

    def _save(self, data) -> dict:
        cur = self._cur()
        page_name = (cur / "page.md").name if cur else "(page)"
        out_dir = self.out_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"audit-{self.rater}.csv"
        new = not out.exists()
        rows = data.get("rows", [])
        with out.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
            if new:
                w.writeheader()
            for r in rows:
                w.writerow({c: r.get(c, "") for c in CSV_COLUMNS})
        sync = None
        if self.sync and self.repo:
            try:
                sync = git_sync(self.repo, out, self.rater, page_name)
            except Exception as e:
                sync = {"committed": False, "pushed": False,
                        "message": f"sync error: {e}", "detail": ""}
        type(self).idx += 1  # advance the rater's queue
        return {"rows": len(rows), "sync": sync}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rater", required=True, help="rater initials, e.g. MB")
    ap.add_argument("--task", type=Path, default=HERE / "demo",
                    help="a single task dir (page.md + source.pdf/.txt)")
    ap.add_argument("--queue", type=Path,
                    help="a text file listing one task dir per line — this "
                         "rater's assigned pages, served in order")
    ap.add_argument("--out", type=Path, default=HERE / "output",
                    help="where to write audit-<rater>.csv. For real audits, "
                         "point at the committed data dir (validation/audit-data) "
                         "so it syncs via git; the default output/ is gitignored "
                         "scratch for the demo.")
    ap.add_argument("--sync", action="store_true",
                    help="on every page submit, commit the rater's file and push "
                         "their branch (audit/<rater>). Needs git auth configured "
                         "on this machine. Off by default (e.g. for the demo).")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()

    if args.queue:
        tasks = [Path(ln.strip()) for ln in args.queue.read_text().splitlines()
                 if ln.strip() and not ln.lstrip().startswith("#")]
    else:
        tasks = [args.task]
    AuditHandler.tasks = [t.resolve() for t in tasks]
    AuditHandler.idx = 0
    AuditHandler.rater = args.rater
    AuditHandler.out_dir = args.out.resolve()

    print(f"audit-ui (prototype) — rater {args.rater}, {len(tasks)} page(s) queued")
    if args.sync:
        repo = git_repo_root(AuditHandler.out_dir)
        if repo is None:
            print("  ! --sync requested but the output dir isn't in a git repo; "
                  "sync disabled.")
        else:
            AuditHandler.repo = repo
            AuditHandler.sync = True
            ensure_branch(repo, args.rater)
            _git(repo, "pull", "--rebase", "--autostash")  # start from latest
            print(f"  auto-sync ON → pushes audit/{args.rater} on every submit")
    print(f"  open  http://localhost:{args.port}   (Ctrl-C to stop)")
    print(f"  saves → {AuditHandler.out_dir / f'audit-{args.rater}.csv'}")
    srv = HTTPServer(("127.0.0.1", args.port), AuditHandler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
