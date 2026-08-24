#!/usr/bin/env python3
"""screen-ui — a zero-dependency local web app for abstract screening QA.

PROTOTYPE (2026-06). Sibling to validation/audit-ui. Purpose: let a reviewer
(usually the PI) confirm or override an LLM's title/abstract screening decisions
quickly, and to run the Module-B blind recall screen — instead of editing CSVs.
See ../../raw/search-rounds/literature-search-plan.md §5–§6 and ../protocol.md
§3.2 (Stage 1) / §5.6 (Module B).

Two modes (one tool, so the effort is reusable):
- **spot-check** (default): the review queue is a **seeded sample of the LLM's
  *excludes*** (default 25% — a higher rate than includes, since a wrongly-excluded
  paper is the dangerous, irreversible error) **plus every record flagged
  *borderline* plus a seeded 20% sample of its *includes***. The LLM's decision +
  reason are shown; the reviewer confirms or overrides. Samples are chosen by a
  stable hash of each record id + a fixed seed, so they are reproducible and
  pre-registerable. The formal recall estimate comes from --blind (Module B), so
  this operational pass can be a bounded sample (search plan §5).
- **--blind** (Module B): the queue is *every* record in the candidates file (the
  ~100-abstract sample), and the LLM's decision/reason are **hidden**, so the
  human screen is independent. Used to measure LLM-screening recall.

Design commitments (kept even in the prototype), mirroring audit-ui:
- **Zero dependencies** — Python standard library + one HTML file.
- **Same data schema, one source of truth** — columns are read from
  validation/screening-form-template.csv at startup; rows are appended in that
  exact format. scripts/qa.sh asserts the tool can't drift from the template.
- **Reproducible sampling** — the 20% include-sample is a deterministic hash, not
  a random draw, so re-running the tool yields the same spot-check set.
- **Auto-timed** — seconds per record are recorded automatically.

Usage:
    python3 validation/screen-ui/server.py --reviewer AN \\
        --candidates raw/search-rounds/candidates-round1.jsonl [--blind] \\
        [--out validation/audit-data] [--sync] [--port 8766]

The candidates file is JSONL — one record per line:
    {"id": "10.1167/15.6.4", "title": "...", "abstract": "...",
     "source": "OpenAlex", "year": 2015, "nets": ["reviews","bci"],
     "llm_decision": "include", "llm_reason": "...", "borderline": false}
Output is appended to <out>/screening-<reviewer>.csv. Defaults to the bundled
demo/candidates.jsonl.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent

# Single source of truth for the screening schema: the template's header row
# (validation/screening-form-template.csv). The tool reads it so its output can
# never silently drift from the schema. validation/check-schema.py (run by
# scripts/qa.sh) asserts the two agree.
TEMPLATE_CSV = HERE.parent / "screening-form-template.csv"

_FALLBACK_COLUMNS = ["id", "title", "source", "year", "nets", "llm_decision",
                     "llm_reason", "human_decision", "agree", "queued_because",
                     "mode", "minutes", "note"]


def load_schema(template: Path = TEMPLATE_CSV) -> list:
    """Read the screening form's column names from the template's header row.
    Fall back to the literal list if the file is unavailable, warning so any
    drift is visible."""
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


# ---------------------------------------------------------------- candidates

def load_candidates(path: Path) -> list:
    """Read a JSONL candidates file into a list of dicts (blank lines skipped)."""
    out = []
    with path.open(encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            out.append(json.loads(ln))
    return out


def sampled(rec_id: str, seed: str, pct: int, salt: str = "") -> bool:
    """Deterministic, order-independent membership in a seeded sample: True for
    ~pct% of ids. A stable hash, so re-runs select the same records. `salt` makes
    the include- and exclude-samples independent draws over the same ids."""
    h = hashlib.sha256(f"{seed}:{salt}:{rec_id}".encode("utf-8")).hexdigest()
    return (int(h, 16) % 100) < pct


def is_borderline(r: dict) -> bool:
    """An optional `borderline` flag from the LLM triage (always reviewed)."""
    v = r.get("borderline", False)
    return v if isinstance(v, bool) else str(v).strip().lower() in ("1", "true", "yes")


def build_queue(records: list, blind: bool, seed: str,
                include_pct: int, exclude_pct: int) -> list:
    """The review queue. Blind (Module B): every record. Spot-check: a seeded
    exclude_pct% sample of the LLM's excludes + every record flagged `borderline`
    + a seeded include_pct% sample of its includes. Each queued record is tagged
    with why it was queued. Excludes are sampled at a higher rate than includes
    because a wrongly-excluded paper is the dangerous, irreversible error; the
    formal recall estimate comes from --blind (Module B), so this operational
    pass can be bounded (search plan §5)."""
    queue = []
    for r in records:
        rid = str(r.get("id", "")).strip()
        decision = str(r.get("llm_decision", "")).strip().lower()
        if blind:
            queue.append({**r, "_queued_because": "blind-sample"})
        elif is_borderline(r):
            queue.append({**r, "_queued_because": "borderline"})
        elif decision == "exclude" and rid and sampled(rid, seed, exclude_pct, "excl"):
            queue.append({**r, "_queued_because": "exclude-sampled"})
        elif decision == "include" and rid and sampled(rid, seed, include_pct, "incl"):
            queue.append({**r, "_queued_because": "include-sampled"})
    return queue


# ------------------------------------------------------------------ git sync
# Mirrors audit-ui: each reviewer works on branch screen/<reviewer> with their
# own file (screening-<reviewer>.csv). To avoid one commit per abstract, sync
# (commit + push) runs every --sync-every records and once at the end.

def _git(repo: Path, *args, timeout=30):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, env=env, timeout=timeout)


def git_repo_root(start: Path):
    try:
        r = _git(start, "rev-parse", "--show-toplevel")
        return Path(r.stdout.strip()) if r.returncode == 0 else None
    except Exception:
        return None


def ensure_branch(repo: Path, reviewer: str) -> str:
    target = f"screen/{reviewer}"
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


def git_sync(repo: Path, outfile: Path, reviewer: str, n: int) -> dict:
    _git(repo, "add", str(outfile))
    c = _git(repo, "commit", "-m", f"screen {reviewer}: {n} records")
    committed = c.returncode == 0
    nothing = "nothing to commit" in (c.stdout + c.stderr)
    pushed = False
    if committed:
        pushed = _git(repo, "push", "origin", "HEAD").returncode == 0
    if committed and pushed:
        msg = "committed & pushed ✓"
    elif committed:
        msg = "committed locally — push failed (check git auth/network); will retry"
    elif nothing:
        msg = "no new changes to sync"
    else:
        msg = "git error: " + (c.stderr.strip()[:160] or "see console")
    return {"committed": committed, "pushed": pushed, "message": msg}


# ---------------------------------------------------------------- HTTP handler

class ScreenHandler(BaseHTTPRequestHandler):
    queue: list = []
    idx: int = 0
    reviewer: str = "??"
    blind: bool = False
    out_dir: Path = HERE / "output"
    sync: bool = False
    sync_every: int = 25
    repo: Path = None
    done_count: int = 0

    def log_message(self, *a):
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
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/save":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        try:
            self._send(200, {"ok": True, **self._save(data)})
        except Exception as e:
            self._send(500, {"ok": False, "error": str(e)})

    def _cur(self):
        return self.queue[self.idx] if self.idx < len(self.queue) else None

    def _task(self):
        cur = self._cur()
        if cur is None:
            return {"done": True, "reviewer": self.reviewer, "total": len(self.queue),
                    "blind": self.blind}
        nets = cur.get("nets", [])
        if isinstance(nets, list):
            nets = "; ".join(str(n) for n in nets)
        out = {
            "reviewer": self.reviewer,
            "index": self.idx + 1,
            "total": len(self.queue),
            "blind": self.blind,
            "sync": self.sync,
            "id": str(cur.get("id", "")),
            "title": cur.get("title", "(no title)"),
            "abstract": cur.get("abstract", "(no abstract provided)"),
            "source": cur.get("source", ""),
            "year": cur.get("year", ""),
            "nets": nets,
            "queued_because": cur.get("_queued_because", ""),
        }
        if not self.blind:  # spot-check shows the LLM's call; blind hides it
            out["llm_decision"] = str(cur.get("llm_decision", "")).strip().lower()
            out["llm_reason"] = cur.get("llm_reason", "")
        return out

    def _save(self, data) -> dict:
        cur = self._cur() or {}
        self.out_dir.mkdir(parents=True, exist_ok=True)
        out = self.out_dir / f"screening-{self.reviewer}.csv"
        new = not out.exists()
        human = str(data.get("human_decision", "")).strip().lower()
        llm = str(cur.get("llm_decision", "")).strip().lower()
        nets = cur.get("nets", [])
        if isinstance(nets, list):
            nets = ";".join(str(n) for n in nets)
        row = {
            "id": str(cur.get("id", "")),
            "title": cur.get("title", ""),
            "source": cur.get("source", ""),
            "year": cur.get("year", ""),
            "nets": nets,
            "llm_decision": llm,        # stored even in blind mode, for recall analysis
            "llm_reason": cur.get("llm_reason", ""),
            "human_decision": human,
            "agree": "" if self.blind else ("1" if human == llm else "0"),
            "queued_because": cur.get("_queued_because", ""),
            "mode": "blind" if self.blind else "spotcheck",
            "minutes": data.get("minutes", ""),
            "note": data.get("note", ""),
        }
        with out.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
            if new:
                w.writeheader()
            w.writerow({c: row.get(c, "") for c in CSV_COLUMNS})

        type(self).idx += 1
        type(self).done_count += 1
        sync = None
        last = self.idx >= len(self.queue)
        if self.sync and self.repo and (self.done_count % self.sync_every == 0 or last):
            try:
                sync = git_sync(self.repo, out, self.reviewer, self.done_count)
            except Exception as e:
                sync = {"committed": False, "pushed": False, "message": f"sync error: {e}"}
        return {"saved": 1, "sync": sync}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reviewer", required=True, help="reviewer initials, e.g. AN")
    ap.add_argument("--candidates", type=Path, default=HERE / "demo" / "candidates.jsonl",
                    help="JSONL of candidate records (see module docstring)")
    ap.add_argument("--blind", action="store_true",
                    help="Module-B mode: queue every record, hide the LLM decision")
    ap.add_argument("--include-pct", type=int, default=20,
                    help="spot-check: %% of LLM *includes* to sample (default 20)")
    ap.add_argument("--exclude-pct", type=int, default=25,
                    help="spot-check: %% of LLM *excludes* to sample (default 25; higher "
                         "than includes — a wrongly-excluded paper is the dangerous error). "
                         "Records flagged 'borderline' are always queued regardless.")
    ap.add_argument("--seed", default="screen-round1",
                    help="seed for the reproducible include/exclude samples (record in the plan)")
    ap.add_argument("--out", type=Path, default=HERE / "output",
                    help="where to write screening-<reviewer>.csv. For real runs point "
                         "at the committed data dir (validation/audit-data) so it syncs.")
    ap.add_argument("--sync", action="store_true",
                    help="commit+push branch screen/<reviewer> every --sync-every records")
    ap.add_argument("--sync-every", type=int, default=25)
    ap.add_argument("--port", type=int, default=8766)
    args = ap.parse_args()

    records = load_candidates(args.candidates)
    queue = build_queue(records, args.blind, args.seed, args.include_pct, args.exclude_pct)

    ScreenHandler.queue = queue
    ScreenHandler.idx = 0
    ScreenHandler.reviewer = args.reviewer
    ScreenHandler.blind = args.blind
    ScreenHandler.out_dir = args.out.resolve()
    ScreenHandler.sync_every = max(1, args.sync_every)

    mode = ("BLIND (Module B)" if args.blind
            else f"spot-check ({args.exclude_pct}% of excludes + borderline + {args.include_pct}% of includes)")
    n_excl = sum(1 for r in records if str(r.get("llm_decision", "")).lower() == "exclude")
    n_incl = sum(1 for r in records if str(r.get("llm_decision", "")).lower() == "include")
    n_bord = sum(1 for r in records if is_borderline(r))
    print(f"screen-ui (prototype) — reviewer {args.reviewer}, mode: {mode}")
    print(f"  {len(records)} candidates ({n_incl} include / {n_excl} exclude / {n_bord} borderline) "
          f"→ {len(queue)} queued for review")
    if not args.blind:
        print(f"  sample seed: {args.seed!r} (record seed + percentages in the search plan for reproducibility)")
    if args.sync:
        repo = git_repo_root(ScreenHandler.out_dir)
        if repo is None:
            print("  ! --sync requested but the output dir isn't in a git repo; sync disabled.")
        else:
            ScreenHandler.repo = repo
            ScreenHandler.sync = True
            ensure_branch(repo, args.reviewer)
            _git(repo, "pull", "--rebase", "--autostash")
            print(f"  auto-sync ON → pushes screen/{args.reviewer} every {ScreenHandler.sync_every} records")
    print(f"  open  http://localhost:{args.port}   (Ctrl-C to stop)")
    print(f"  saves → {ScreenHandler.out_dir / f'screening-{args.reviewer}.csv'}")
    srv = HTTPServer(("127.0.0.1", args.port), ScreenHandler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
