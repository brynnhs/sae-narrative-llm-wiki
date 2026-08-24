#!/usr/bin/env python3
"""
text-intake.py — fetch clean full text for spine papers whose source text is
missing or partial, walking a best→fallback chain so we extract from the best
available form of each paper rather than fighting the Web Clipper or a PDF.

Per DOI it tries, in order, and keeps the first result that passes
`wikilib.assess_text` (status == "full"); otherwise it keeps the richest partial:

  Tier 1  PMC / EuropePMC JATS XML  → pandoc → markdown   (GOLD: structured, complete)
  Tier 2  publisher HTML            → trafilatura → markdown  (HTML full text the clipper mangled)
  Tier 3  local raw/pdf/<stem>.pdf  → marker → markdown   (PDF-only papers / when 1–2 fail)

Output is the same as source intake: `raw/txt/<stem>.md` (frontmatter with the DOI
+ which tier it came from) and a `raw/manifest.jsonl` record. This is still *source
intake* (raw text on disk), NOT *ingest* (drafting wiki pages).

Run under an env with the optional deps installed (`trafilatura` + `marker-pdf`
from scripts/requirements-optional.txt; `pandoc` must also be on PATH). Tiers 1–2
are cheap; Tier 3 loads marker's ML models once and converts all remaining PDFs
in a batch.

Usage:
    python3 scripts/text-intake.py \
        [--survivors CSV] [--id-col doi] [--tiers xml,html,pdf] \
        [--all] [--limit N] [--overwrite] [--email you@example.org]

Defaults: --survivors raw/search-rounds/fulltext-status-foundation.csv (has
doi,stem,title); processes only papers whose raw/txt is missing or partial
(pass --all to (re)do every row). A per-run report is written to
raw/search-rounds/text-intake-status.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import wikilib as W  # noqa: E402

TXT = REPO / "raw" / "txt"
PDF = REPO / "raw" / "pdf"
MANIFEST_JSONL = REPO / "raw" / "manifest.jsonl"
MANIFEST_MD = REPO / "raw" / "manifest.md"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


# --------------------------------------------------------------- helpers
def _get(url: str, timeout: float = 30.0) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except Exception:
        return None


def text_status(body: str) -> tuple[str, int]:
    a = W.assess_text(body)
    return a["status"], a["words"]


def citation_for(doi: str) -> str:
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
    vol = str(msg.get("volume", "") or "")
    page = str(msg.get("page", "") or "")
    vp = (f" {vol}" + (f":{page}" if page else "")) if vol else ""
    if astr and year and title:
        return f"{astr} ({year}). {title}. *{container}*{vp}."
    return ""


# --------------------------------------------------------------- tiers
def tier_xml(doi: str) -> tuple[str | None, str]:
    """EuropePMC JATS XML → markdown via pandoc. Returns (markdown|None, source)."""
    q = urllib.parse.quote(f'DOI:"{doi}"')
    meta = _get(f"{EPMC}/search?query={q}&format=json&pageSize=1&resultType=lite")
    if not meta:
        return None, ""
    try:
        res = (json.loads(meta).get("resultList") or {}).get("result") or []
    except Exception:
        return None, ""
    if not res:
        return None, ""
    r0 = res[0]
    pmcid = r0.get("pmcid")
    if not pmcid or r0.get("inEPMC") != "Y":
        return None, ""
    # Full-text endpoint is /rest/<PMCID>/fullTextXML (PMCID keeps its 'PMC' prefix,
    # no /PMC/ path segment — the other forms 404).
    xml = _get(f"{EPMC}/{pmcid}/fullTextXML")
    if not xml or b"<article" not in xml[:5000]:
        return None, ""
    try:
        p = subprocess.run(["pandoc", "-f", "jats", "-t", "gfm", "--wrap=none"],
                           input=xml, capture_output=True, timeout=120)
    except Exception:
        return None, ""
    md = p.stdout.decode("utf-8", "replace").strip()
    if p.returncode != 0 or len(md) < 200:
        return None, ""
    return md, f"EuropePMC {pmcid} (JATS XML)"


def tier_html(doi: str, email: str) -> tuple[str | None, str]:
    """Publisher HTML article page → markdown via trafilatura. Returns (markdown|None,
    source). Targets the DOI resolver (the publisher's HTML article), NOT the Unpaywall
    OA URL — that's often a PDF, which an HTML extractor can't read. A paywalled page
    yields only the abstract → assess_text flags it partial → the PDF tier takes over."""
    try:
        import trafilatura
    except Exception:
        return None, ""
    url = f"https://doi.org/{doi}"
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return None, ""
    md = trafilatura.extract(downloaded, output_format="markdown", include_tables=True,
                             include_comments=False, favor_recall=True) or ""
    if len(md.strip()) < 400:
        return None, ""
    return md.strip(), f"{url} (HTML via trafilatura)"


def tier_pdf_batch(stems: list[str]) -> dict[str, tuple[str, str]]:
    """Convert each raw/pdf/<stem>.pdf with marker, loading models ONCE.
    Returns {stem: (markdown, source)} for those that produced text."""
    out: dict[str, tuple[str, str]] = {}
    targets = [(s, PDF / f"{s}.pdf") for s in stems if (PDF / f"{s}.pdf").is_file()]
    if not targets:
        return out
    print(f"  Tier 3 (marker): loading models, converting {len(targets)} PDF(s)…", flush=True)
    try:
        from marker.converters.pdf import PdfConverter
        from marker.models import create_model_dict
        from marker.output import text_from_rendered
        converter = PdfConverter(artifact_dict=create_model_dict())
    except Exception as e:
        print(f"  Tier 3 unavailable (marker import/init failed: {e})", flush=True)
        return out
    for stem, pdf in targets:
        try:
            rendered = converter(str(pdf))
            md, _, _ = text_from_rendered(rendered)
        except Exception as e:
            print(f"    marker failed on {stem}: {e}", flush=True)
            continue
        if md and len(md.strip()) >= 200:
            out[stem] = (md.strip(), f"{pdf.name} (marker)")
    return out


# --------------------------------------------------------------- write
def write_source_text(stem: str, doi: str, title: str, source: str, tier: str, body: str) -> dict:
    """Write raw/txt/<stem>.md (frontmatter + body) and append a manifest record."""
    TXT.mkdir(parents=True, exist_ok=True)
    title_clean = (title or "").replace('"', "'")
    fm = (f'---\ndoi: "{doi}"\ntitle: "{title_clean}"\n'
          f'source: "{source}"\nretrieved_via: "{tier}"\n---\n\n')
    (TXT / f"{stem}.md").write_text(fm + body, encoding="utf-8")
    status, words = text_status(body)
    W.append_manifest_record(MANIFEST_JSONL, {
        "file": f"{stem}.md", "kind": "txt", "citation": citation_for(doi),
        "doi": doi, "doi_origin": "frontmatter", "retrieved_via": tier,
        "text_status": status, "text_words": words,
    })
    W.render_manifest_md(MANIFEST_JSONL, MANIFEST_MD)
    return {"status": status, "words": words}


def needs_text(stem: str) -> str:
    """'' if full text already present, else 'missing' or 'partial'."""
    p = TXT / f"{stem}.md"
    if not p.is_file():
        return "missing"
    status, _ = text_status(p.read_text(encoding="utf-8", errors="replace"))
    return "" if status == "full" else "partial"


# --------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--survivors", type=Path,
                    default=REPO / "raw/search-rounds/fulltext-status-foundation.csv")
    ap.add_argument("--id-col", default="doi", help="column holding the DOI")
    ap.add_argument("--tiers", default="xml,html,pdf",
                    help="comma-separated subset of xml,html,pdf to try (in this order)")
    ap.add_argument("--all", action="store_true",
                    help="process every row, not just papers missing/partial text")
    ap.add_argument("--overwrite", action="store_true",
                    help="replace existing source text even if already full")
    ap.add_argument("--limit", type=int, default=0, help="process only the first N (0 = all)")
    ap.add_argument("--email", default="you@example.org",
                    help="your contact email for the Unpaywall API (use a real address)")
    args = ap.parse_args()

    tiers = [t.strip() for t in args.tiers.split(",") if t.strip()]
    rows = list(csv.DictReader(args.survivors.open()))

    # Build the work list: (doi, stem, title) for papers that still need text.
    work = []
    for r in rows:
        doi = W.clean_doi(str(r.get(args.id_col, "")).strip())
        stem = (r.get("stem") or "").strip()
        if not doi or not stem:
            continue
        gap = needs_text(stem)
        if args.overwrite or args.all or gap:
            work.append({"doi": doi, "stem": stem, "title": (r.get("title") or "").strip(),
                         "gap": gap or ("forced" if (args.all or args.overwrite) else "")})
    if args.limit:
        work = work[: args.limit]
    if not work:
        print("Nothing to do — every paper already has full source text.")
        return 0

    print(f"text-intake: {len(work)} paper(s) need text · tiers={tiers}\n", flush=True)
    results = {w["stem"]: {"doi": w["doi"], "title": w["title"], "gap": w["gap"],
                           "tier": "", "status": "none", "words": 0, "source": ""}
               for w in work}

    # Tiers 1–2 inline; collect leftovers for the batched PDF tier.
    need_pdf = []
    for w in work:
        doi, stem, title = w["doi"], w["stem"], w["title"]
        best = None  # (markdown, source, tier, words)
        for t in tiers:
            if t == "pdf":
                continue  # handled in the batch pass
            md, source = (tier_xml(doi) if t == "xml" else tier_html(doi, args.email))
            if not md:
                continue
            status, words = text_status(md)
            if status == "full":
                best = (md, source, t, words)
                break
            if best is None or words > best[3]:
                best = (md, source, t, words)
        if best and best[2] and text_status(best[0])[0] == "full":
            md, source, t, _ = best
            res = write_source_text(stem, doi, title, source, f"text-intake:{t}", md)
            results[stem].update(tier=t, status=res["status"], words=res["words"], source=source)
            print(f"  ✓ {stem:48} ← {t} ({res['status']}, {res['words']}w)", flush=True)
        elif "pdf" in tiers:
            need_pdf.append((stem, best))  # carry the best partial so far (may be None)
        elif best:  # no pdf tier; accept the partial we have
            md, source, t, _ = best
            res = write_source_text(stem, doi, title, source, f"text-intake:{t}", md)
            results[stem].update(tier=t, status=res["status"], words=res["words"], source=source)
            print(f"  ~ {stem:48} ← {t} ({res['status']}, {res['words']}w, partial)", flush=True)

    # Tier 3 (batch): marker over the remaining PDFs.
    if need_pdf:
        pdf_md = tier_pdf_batch([s for s, _ in need_pdf])
        for stem, partial in need_pdf:
            w = next(x for x in work if x["stem"] == stem)
            cand = []  # (markdown, source, tier, words)
            if stem in pdf_md:
                md, source = pdf_md[stem]
                cand.append((md, source, "pdf", text_status(md)[1]))
            if partial:  # the best XML/HTML partial from above
                cand.append((partial[0], partial[1], partial[2], partial[3]))
            if not cand:
                print(f"  ✗ {stem:48} ← no text from any tier", flush=True)
                continue
            # prefer a 'full', else the most words
            full = [c for c in cand if text_status(c[0])[0] == "full"]
            md, source, t, words = (full[0] if full else max(cand, key=lambda c: c[3]))
            res = write_source_text(stem, w["doi"], w["title"], source, f"text-intake:{t}", md)
            mark = "✓" if res["status"] == "full" else "~"
            results[stem].update(tier=t, status=res["status"], words=res["words"], source=source)
            print(f"  {mark} {stem:48} ← {t} ({res['status']}, {res['words']}w)", flush=True)

    # Per-run report.
    report = REPO / "raw/search-rounds/text-intake-status.csv"
    with report.open("w", newline="") as fh:
        wri = csv.DictWriter(fh, fieldnames=["stem", "doi", "gap", "tier", "status", "words", "source", "title"])
        wri.writeheader()
        for stem, d in results.items():
            wri.writerow({"stem": stem, **d})

    full = sum(1 for d in results.values() if d["status"] == "full")
    partial = sum(1 for d in results.values() if d["status"] == "partial")
    none = sum(1 for d in results.values() if d["status"] == "none")
    by_tier = {}
    for d in results.values():
        if d["tier"]:
            by_tier[d["tier"]] = by_tier.get(d["tier"], 0) + 1
    print("\n=== summary ===", flush=True)
    print(f"  full: {full} · partial: {partial} · no text: {none}")
    print(f"  by tier: {by_tier}")
    print(f"  report: {report.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
