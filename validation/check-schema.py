#!/usr/bin/env python3
"""check-schema.py — guard the audit/screening forms' single sources of truth.

Each human-in-the-loop form has its columns defined once, in a template CSV. The
tool that writes the data reads its columns from that template at startup, and
(where one exists) the analysis consumes them by name. This check fails if any of
those drift apart:

  audit form     — audit-ui/server.py must load exactly audit-form-template.csv,
                   and (if you add a validation/analysis/analyze.py) its
                   REQUIRED_COLUMNS must all be in it.
  screening form — screen-ui/server.py must load exactly screening-form-template.csv.

Run by scripts/qa.sh, so a schema change in one place that isn't reflected in the
others fails QA before it can reach a freeze. Stdlib-only, like the rest of the
packet.
"""
from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent          # validation/


def header(path: Path) -> list:
    with path.open(encoding="utf-8") as fh:
        return [c.strip() for c in next(csv.reader(fh)) if c.strip()]


def load_module(path: Path, name: str):
    """Import a .py file by path under a unique name (so audit-ui/server.py and
    screen-ui/server.py don't clash). Executing the module runs its load_schema(),
    which also confirms the template parses."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    problems = []

    # ---- audit form ----
    audit_tmpl = HERE / "audit-form-template.csv"
    audit_server = HERE / "audit-ui" / "server.py"
    analyze_py = HERE / "analysis" / "analyze.py"
    if not audit_tmpl.is_file():
        problems.append(f"missing audit template: {audit_tmpl}")
    else:
        cols = header(audit_tmpl)
        if audit_server.is_file():
            srv = load_module(audit_server, "audit_server")
            if srv.CSV_COLUMNS != cols:
                problems.append("audit tool columns differ from the template:\n"
                                f"      template: {cols}\n      tool:     {srv.CSV_COLUMNS}")
        if analyze_py.is_file():
            ana = load_module(analyze_py, "analyze_mod")
            missing = [c for c in ana.REQUIRED_COLUMNS if c not in cols]
            if missing:
                problems.append(f"analyze.py requires columns absent from the audit "
                                f"template: {missing}")

    # ---- screening form ----
    screen_tmpl = HERE / "screening-form-template.csv"
    screen_server = HERE / "screen-ui" / "server.py"
    if screen_tmpl.is_file() and screen_server.is_file():
        cols = header(screen_tmpl)
        srv = load_module(screen_server, "screen_server")
        if srv.CSV_COLUMNS != cols:
            problems.append("screening tool columns differ from the template:\n"
                            f"      template: {cols}\n      tool:     {srv.CSV_COLUMNS}")

    if problems:
        print("✗ form-schema drift:")
        for p in problems:
            print("  - " + p)
        print("  Fix: the template header is canonical — reconcile the others to it.")
        return 1

    print("✓ form schemas consistent — audit and screening tools agree with their "
          "templates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
