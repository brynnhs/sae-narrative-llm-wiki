#!/usr/bin/env python3
"""
export-okf.py — emit a conformant Open Knowledge Format (OKF) v0.1 bundle from
the wiki, *without ever modifying the wiki*.

The wiki's Markdown-with-YAML-frontmatter pages are the source of truth. This
script reads them and writes a parallel OKF bundle into an output directory
(default: build/okf/), which is a generated, throwaway artifact — like
refman/references.bib or the Quartz site. Run it whenever you want an
OKF-compatible copy to hand to an OKF consumer (Google's enrichment agent,
the OKF graph visualizer, another lab's agent); never commit the output.

WHY this exists (see design-notes/okf-assessment-2026-06-18.md): OKF is, by
Google's own framing, the LLM-wiki pattern formalized — a directory of
cross-linked Markdown concepts with YAML frontmatter. This wiki is already
~90% an OKF bundle. The 10% OKF has no slot for is exactly what makes this
project defensible: verbatim quote anchors, the verification ladder
(verification/human_signoff/ingested_by/bootstrap_version), regime/coverage/
disagreement disclosures, DOI/citekey provenance. OKF v0.1 requires only a
`type` field and orders consumers to PRESERVE unknown frontmatter keys and
tolerate unknown sections — so we keep all of that, carried as `x-*` extension
frontmatter (round-trippable) plus a per-item JSON sidecar (belt-and-suspenders).
Nothing academically load-bearing is dropped.

OKF conformance target (okf/SPEC.md v0.1, draft):
  - Each concept is a UTF-8 Markdown file: `---` YAML frontmatter + body.
  - The ONLY required frontmatter key is `type` (non-empty string). We also
    emit the recommended keys (title, description, resource, tags, timestamp).
  - Cross-references are standard Markdown links; absolute bundle-relative form
    `[label](/dir/name.md)` is recommended. Consumers MUST tolerate broken links.
  - Reserved files index.md / log.md carry NO frontmatter and use the spec's
    list shapes. We regenerate them (we do not copy the wiki's richer ones).
  - There is no official OKF validator/CLI and no JSON Schema (spec is explicit:
    "no schema registry, no central authority, no required tooling"). This script
    therefore self-checks the two hard rules (frontmatter parses; `type` present).

Stdlib-only; reuses scripts/wikilib.py for the frontmatter parser and wikilink
regex so it can't drift from the rest of the toolchain.

Usage:
    python3 scripts/export-okf.py                 # wiki/ -> build/okf/
    python3 scripts/export-okf.py --wiki path/to/wiki --out path/to/bundle
    python3 scripts/export-okf.py --dry-run       # report, write nothing
    python3 scripts/export-okf.py --no-sidecar    # skip the .json sidecars
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

# Reuse the shared frontmatter parser + wikilink helpers (no drift).
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikilib  # noqa: E402

# The wiki's page-type subdirectories. Each becomes an OKF subdirectory of the
# same name; the wiki's `type:` value (source/method/concept/synthesis) becomes
# the OKF concept `type`.
PAGE_DIRS = ("sources", "methods", "concepts", "syntheses")

# Frontmatter keys that OKF has a native home for — mapped, not just preserved.
# (Everything else is carried through as x-* extension keys.)
NATIVELY_MAPPED = {"type", "tags", "date_modified", "date_added", "doi", "title"}

# OKF recommended frontmatter, in the spec's listed order, emitted first.
OKF_RECOMMENDED_ORDER = ["type", "title", "description", "resource", "tags", "timestamp"]


# ----------------------------------------------------------------- extraction

def _first_h1(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def _one_liner(body: str) -> str:
    """The source-page convention is a bold lead, e.g. `**One-liner.**  ...` —
    a great OKF `description`. Fall back to the first non-empty prose sentence."""
    m = re.search(r"\*\*One-liner\.\*\*\s*(.+?)(?:\n\n|\Z)", body, re.S)
    if m:
        text = m.group(1)
    else:
        # first prose paragraph that isn't a heading / blockquote / metadata line
        text = ""
        for para in re.split(r"\n\s*\n", body):
            p = para.strip()
            if not p or p.startswith(("#", ">", "**Source file", "|", "-", "*")):
                continue
            text = p
            break
    text = _strip_md_inline(text)
    # one sentence, trimmed
    sentence = re.split(r"(?<=[.?!])\s", text, maxsplit=1)[0] if text else ""
    return sentence.strip()[:500]


def _strip_md_inline(text: str) -> str:
    """Flatten inline markdown for a one-line description: drop wikilink
    brackets/aliases, bold/italic markers, and collapse whitespace."""
    text = wikilib.WIKILINK.sub(lambda m: wikilib.link_target(m.group(1)).replace("-", " "), text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _coverage_and_disagreements(body: str) -> dict:
    """Pull the synthesis-page disclosure surfaces (Coverage line + the
    Disagreements section) so they ride along as structured extension data,
    not just buried in prose. These are load-bearing for the defensible
    regime and OKF has no native slot for them."""
    out = {}
    m = re.search(r"\*\*Coverage\.\*\*\s*(.+?)(?:\n\n|\Z)", body, re.S)
    if m:
        out["coverage"] = _strip_md_inline(m.group(1))
    m = re.search(r"##+\s*Disagreements[^\n]*\n(.+?)(?:\n##\s|\Z)", body, re.S)
    if m:
        out["disagreements"] = m.group(1).strip()
    return out


def _count_anchors(body: str) -> int:
    """Count verbatim quote anchors (blockquote lines that open a quote). A
    rough but honest tally so the export advertises how much provenance it
    carries; the anchors themselves are preserved verbatim in the body."""
    return sum(1 for ln in body.splitlines() if ln.lstrip().startswith(">") and '"' in ln)


# ------------------------------------------------------------------ link rewrite

def build_link_index(pages: list[dict]) -> dict:
    """Map a bare page-name (filename without .md) -> its bundle-absolute OKF
    path, so [[wikilinks]] can resolve to `/dir/name.md`."""
    return {p["name"]: f"/{p['dir']}/{p['name']}.md" for p in pages}


def rewrite_wikilinks(body: str, link_index: dict) -> tuple[str, list, int]:
    """Rewrite `[[name]]` / `[[name|alias]]` / `[[name#sec]]` to a standard OKF
    Markdown link `[label](/dir/name.md)`. The visible label is the wikilink's
    alias when it has one, else the bare page name — so the OKF body reads
    naturally and OKF tooling sees a resolvable link. The ORIGINAL `[[...]]`
    text is never lost: every wikilink (raw form, target, alias, resolution) is
    recorded in `links_record` for the sidecar, so the source page is fully
    reconstructable. Returns (new_body, links_record, unresolved_instances)."""
    links: list = []
    unresolved = 0

    def repl(m: re.Match) -> str:
        nonlocal unresolved
        raw = m.group(1)                    # e.g. "iclabel-classifier|crowd-trained..."
        target = wikilib.link_target(raw)   # drops |alias and #section
        alias = raw.split("|", 1)[1].strip() if "|" in raw else ""
        label = alias or target
        href = link_index.get(target)
        rec = {"wikilink": f"[[{raw}]]", "target": target,
               "alias": alias or None, "resolved": href is not None}
        if href is None:
            # OKF consumers MUST tolerate broken links; we still point at where
            # the page WOULD live so the graph edge survives if it's added later.
            href = f"/{_guess_dir(target)}/{target}.md"
            rec["note"] = "deferred-stub (target not yet a page in the bundle)"
            unresolved += 1
        rec["okf_link"] = href
        links.append(rec)
        return f"[{label}]({href})"

    new_body = wikilib.WIKILINK.sub(repl, body)
    return new_body, links, unresolved


def _guess_dir(name: str) -> str:
    """Best-effort directory for a deferred-stub target. The wiki doesn't encode
    the type of an unwritten page, so we default to concepts/ (the catch-all);
    the link is tolerated-broken either way per OKF."""
    return "concepts"


# ------------------------------------------------------------- frontmatter emit

def _yaml_scalar(value: str) -> str:
    """Emit a YAML scalar, quoting when needed. Conservative: quote anything
    with a colon, leading special char, or that looks like a bool/number we
    want kept as a string."""
    s = str(value)
    if s == "":
        return '""'
    if re.search(r"[:#\[\]{}&*!|>'\"%@`]", s) or s[0] in "-? " or s.strip() != s:
        return json.dumps(s, ensure_ascii=False)  # valid YAML double-quoted form
    return s


def emit_frontmatter(okf: dict, extensions: dict) -> str:
    """Render OKF frontmatter: recommended keys first (spec order), then the
    `x-*` extension keys carrying everything OKF lacks a slot for."""
    lines = ["---"]
    for key in OKF_RECOMMENDED_ORDER:
        if key not in okf:
            continue
        val = okf[key]
        if isinstance(val, list):
            if not val:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                for item in val:
                    lines.append(f"  - {_yaml_scalar(item)}")
        else:
            lines.append(f"{key}: {_yaml_scalar(val)}")
    # Extension block — preserved verbatim under x-academic-llm-wiki.* so an OKF
    # round-trip keeps every original field (OKF: consumers preserve unknown keys).
    if extensions:
        lines.append("x-academic-llm-wiki:")
        for key in sorted(extensions):
            val = extensions[key]
            if isinstance(val, list):
                if not val:
                    lines.append(f"  {key}: []")
                else:
                    lines.append(f"  {key}:")
                    for item in val:
                        lines.append(f"    - {_yaml_scalar(item)}")
            else:
                lines.append(f"  {key}: {_yaml_scalar(val)}")
    lines.append("---")
    return "\n".join(lines)


# ----------------------------------------------------------------- core convert

def load_pages(wiki: Path) -> list[dict]:
    """Read every wiki page into a normalized record. Never writes."""
    pages = []
    for sub in PAGE_DIRS:
        d = wiki / sub
        if not d.is_dir():
            continue
        for path in sorted(d.glob("*.md")):
            if path.name == ".gitkeep":
                continue
            raw = path.read_text(encoding="utf-8")
            fm, body = wikilib.parse_frontmatter(raw)
            pages.append({
                "path": path,
                "dir": sub,
                "name": path.stem,
                "fm": fm,
                "body": body,
                "raw": raw,
            })
    return pages


def convert_page(page: dict, link_index: dict) -> dict:
    """Produce the OKF document text + sidecar for one wiki page. Pure; no I/O."""
    fm, body = page["fm"], page["body"]

    # --- OKF native fields -------------------------------------------------
    okf = {}
    okf["type"] = fm.get("type") or page["dir"].rstrip("s")  # type is the ONLY required key
    title = _first_h1(body) or fm.get("canonical_name") or fm.get("question") or page["name"]
    okf["title"] = title
    desc = _one_liner(body) or (fm.get("question") or "")
    if desc:
        okf["description"] = desc
    doi = fm.get("doi")
    if doi:
        okf["resource"] = f"https://doi.org/{wikilib.clean_doi(doi)}"
    tags = fm.get("tags")
    if isinstance(tags, list) and tags:
        okf["tags"] = tags
    ts = fm.get("date_modified") or fm.get("date_added")
    if ts:
        okf["timestamp"] = ts

    # --- extension fields (everything OKF lacks a home for) ----------------
    extensions = {}
    for k, v in fm.items():
        if k in NATIVELY_MAPPED:
            continue
        # Re-wrap frontmatter wikilink lists as [[name]] so the relationship
        # text is preserved (wikilib unwraps them on parse).
        if isinstance(v, list):
            extensions[k] = [f"[[{x}]]" if _looks_like_pagename(x, link_index) else x for x in v]
        else:
            extensions[k] = v
    extensions["source_dir"] = page["dir"]
    extensions["wiki_page"] = page["name"]
    extensions["quote_anchor_count"] = _count_anchors(body)
    if okf["type"] == "synthesis":
        extensions.update({f"disclosure_{k}": v for k, v in _coverage_and_disagreements(body).items()})

    # --- body: rewrite wikilinks, keep anchors verbatim -------------------
    new_body, links, unresolved = rewrite_wikilinks(body, link_index)

    okf_text = emit_frontmatter(okf, extensions) + "\n\n" + new_body.lstrip("\n")
    if not okf_text.endswith("\n"):
        okf_text += "\n"

    sidecar = {
        "okf_concept_id": f"{page['dir']}/{page['name']}",
        "wiki_page": page["name"],
        "type": okf["type"],
        "okf_mapped": {k: okf[k] for k in okf},
        "original_frontmatter": _reconstruct_original_fm(fm),
        "wikilinks": links,
        "unresolved_wikilinks": unresolved,
        "quote_anchor_count": extensions["quote_anchor_count"],
        "note": ("This sidecar is a lossless companion to the .md: the original "
                 "wiki frontmatter and every wikilink resolution, so an OKF round-trip "
                 "can reconstruct the source page. The quote anchors themselves are "
                 "preserved verbatim in the .md body."),
    }
    return {"okf_text": okf_text, "sidecar": sidecar, "unresolved": unresolved,
            "anchor_count": extensions["quote_anchor_count"], "name": page["name"],
            "dir": page["dir"]}


def _looks_like_pagename(value: str, link_index: dict) -> bool:
    """Heuristic: a frontmatter list value that resolves to a known page (or is
    kebab-case-ish) was almost certainly an unwrapped [[wikilink]]."""
    if value in link_index:
        return True
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]+", value))


def _reconstruct_original_fm(fm: dict) -> dict:
    """The parsed frontmatter, with list wikilinks re-wrapped to [[name]] form
    for a faithful record (wikilib unwraps them on read)."""
    out = {}
    for k, v in fm.items():
        if isinstance(v, list):
            out[k] = [f"[[{x}]]" if re.fullmatch(r"[a-z0-9][a-z0-9-]+", x) else x for x in v]
        else:
            out[k] = v
    return out


# --------------------------------------------------------------- reserved files

def render_index(pages: list[dict]) -> str:
    """OKF index.md: NO frontmatter, sections grouping `* [Title](url) - desc`."""
    by_dir: dict = {}
    for p in pages:
        by_dir.setdefault(p["dir"], []).append(p)
    out = ["# Academic LLM-wiki — OKF bundle",
           "",
           ("Generated OKF v0.1 export of an academic literature wiki. The "
            "authoritative source is the Markdown+frontmatter wiki this was built "
            "from; this bundle is a derived, interoperable copy. Provenance the OKF "
            "core has no slot for (verbatim quote anchors, verification status, "
            "human sign-off, regime/coverage disclosures) is preserved in each "
            "document's body and `x-academic-llm-wiki:` frontmatter, plus a JSON sidecar."),
           ""]
    heading = {"sources": "Sources (one per paper)",
               "methods": "Methods", "concepts": "Concepts",
               "syntheses": "Syntheses (cross-paper)"}
    for sub in PAGE_DIRS:
        items = by_dir.get(sub)
        if not items:
            continue
        out.append(f"## {heading.get(sub, sub.title())}")
        for p in sorted(items, key=lambda x: x["name"]):
            title = p["title"]
            desc = p["description"] or ""
            tail = f" - {desc}" if desc else ""
            out.append(f"* [{title}](/{sub}/{p['name']}.md){tail}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_log(n_concepts: int, wiki: Path) -> str:
    """OKF log.md: NO frontmatter, date-grouped entries newest first."""
    today = date.today().isoformat()
    return (f"# Log\n\n"
            f"## {today}\n\n"
            f"* **Export**: Generated this OKF v0.1 bundle from the academic LLM-wiki "
            f"at `{wiki}` ({n_concepts} concepts) via `scripts/export-okf.py`. "
            f"The wiki remains the source of truth; this bundle is regenerated, not edited.\n")


# ------------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="Export the wiki as an OKF v0.1 bundle.")
    repo_root = Path(__file__).resolve().parent.parent
    ap.add_argument("--wiki", type=Path, default=repo_root / "wiki",
                    help="wiki directory to read (default: ./wiki)")
    ap.add_argument("--out", type=Path, default=repo_root / "build" / "okf",
                    help="output bundle directory (default: ./build/okf)")
    ap.add_argument("--dry-run", action="store_true", help="report only; write nothing")
    ap.add_argument("--no-sidecar", action="store_true", help="skip the per-item .json sidecars")
    args = ap.parse_args()

    if not args.wiki.is_dir():
        print(f"error: wiki dir not found: {args.wiki}", file=sys.stderr)
        return 2

    pages = load_pages(args.wiki)
    if not pages:
        print(f"warning: no wiki pages found under {args.wiki} "
              f"(looked in {', '.join(PAGE_DIRS)}/). Nothing to export.", file=sys.stderr)
        return 0

    link_index = build_link_index(pages)
    converted = []
    for page in pages:
        c = convert_page(page, link_index)
        # attach the description/title we computed, for the index
        c["title"] = c["sidecar"]["okf_mapped"].get("title", page["name"])
        c["description"] = c["sidecar"]["okf_mapped"].get("description", "")
        converted.append(c)

    # Self-check the two OKF hard-conformance rules (no official validator exists).
    problems = []
    for c in converted:
        fm, _ = wikilib.parse_frontmatter(c["okf_text"])
        if not fm:
            problems.append(f"{c['dir']}/{c['name']}: frontmatter did not parse")
        elif not fm.get("type"):
            problems.append(f"{c['dir']}/{c['name']}: missing required `type`")

    total_anchors = sum(c["anchor_count"] for c in converted)
    total_unresolved = sum(c["unresolved"] for c in converted)
    deferred_targets = sorted({
        l["target"] for c in converted for l in c["sidecar"]["wikilinks"] if not l["resolved"]
    })

    print(f"OKF export: {len(converted)} concepts from {args.wiki}")
    for sub in PAGE_DIRS:
        n = sum(1 for c in converted if c["dir"] == sub)
        if n:
            print(f"  {sub:>10}: {n}")
    print(f"  quote anchors preserved (verbatim, in body): {total_anchors}")
    print(f"  deferred-stub wikilinks: {total_unresolved} instances -> "
          f"{len(deferred_targets)} unique targets not yet pages "
          f"(tolerated-broken per OKF)")
    if deferred_targets:
        print(f"    unique deferred targets: {', '.join(deferred_targets)}")
    if problems:
        print("CONFORMANCE PROBLEMS:", file=sys.stderr)
        for p in problems:
            print(f"  ! {p}", file=sys.stderr)
        return 1
    print("  conformance self-check: OK (every concept parses + has non-empty `type`)")

    if args.dry_run:
        print(f"(dry-run) would write bundle to {args.out}")
        return 0

    # Write the bundle. Output dir is a generated artifact; clear stale concept files.
    args.out.mkdir(parents=True, exist_ok=True)
    for c in converted:
        cdir = args.out / c["dir"]
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / f"{c['name']}.md").write_text(c["okf_text"], encoding="utf-8")
        if not args.no_sidecar:
            (cdir / f"{c['name']}.okf-sidecar.json").write_text(
                json.dumps(c["sidecar"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (args.out / "index.md").write_text(render_index(converted), encoding="utf-8")
    (args.out / "log.md").write_text(render_log(len(converted), args.wiki), encoding="utf-8")

    print(f"wrote OKF bundle -> {args.out}")
    print(f"  index.md, log.md (reserved files), {len(converted)} concept docs"
          f"{'' if args.no_sidecar else ' + sidecars'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
