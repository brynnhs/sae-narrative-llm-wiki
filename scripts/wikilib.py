#!/usr/bin/env python3
"""
wikilib.py — shared helpers for the llm-wiki scripts.

One frontmatter parser, one DOI toolkit, one CrossRef client, one manifest
writer — imported by source-intake.py, build-refman.py, wiki-stats.py,
add-source-links.py, and fix-clipping-authors.py so the scripts cannot drift
apart in how they read the same files.

Stdlib-only (no PyYAML): the parser covers the YAML subset this project
actually writes — scalar fields, one-item-per-line lists, quoted values,
[[wikilink]] entries — and nothing more.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Optional

USER_AGENT = "academic-llm-wiki/0.3 (https://github.com/NeuroCognitiveImagingLab/academic-llm-wiki)"

# ---------------------------------------------------------------- text utils

def ascii_fold(text: str) -> str:
    """Strip diacritics: 'Rämä' -> 'Rama', 'Šoškić' -> 'Soskic'."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def collapse_venue(name: str) -> str:
    """Collapse a (short) container title to a filename slug:
    'Sci Stud Read' -> 'SciStudRead', 'J. Exp. Child Psychol.' ->
    'JExpChildPsychol', 'IEEE Trans. Learn. Technol.' -> 'IEEETransLearnTechnol'.
    All-caps tokens (acronyms) are preserved; others are capitalized."""
    tokens = re.findall(r"[A-Za-z0-9]+", ascii_fold(name))
    out = []
    for tok in tokens:
        out.append(tok if tok.isupper() else tok.capitalize())
    return "".join(out)


# ------------------------------------------------------------- frontmatter

def split_frontmatter(text: str) -> tuple[str, str]:
    """Return (raw_frontmatter_block, body). Empty block if none."""
    if not text.startswith("---\n"):
        return "", text
    closing = text.find("\n---\n", 4)
    if closing == -1:
        return "", text
    return text[4:closing], text[closing + 5:]


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter_dict, body). Lightweight YAML subset: scalar
    fields, one-item-per-line lists (`  - item`), quoted values, and
    [[wikilink]] entries (unwrapped). Unknown structures are skipped, never
    guessed at."""
    fm_text, body = split_frontmatter(text)
    if not fm_text:
        return {}, body

    fm: dict = {}
    current_list_key: Optional[str] = None
    for raw_line in fm_text.splitlines():
        line = raw_line.rstrip()
        if not line:
            current_list_key = None
            continue
        if line.startswith("  - "):
            if current_list_key is None:
                continue
            value = line[4:].strip()
            if (value.startswith('"') and value.endswith('"')) or (
                value.startswith("'") and value.endswith("'")
            ):
                value = value[1:-1]
            value = re.sub(r"^\[\[(.+?)\]\]$", r"\1", value)
            fm.setdefault(current_list_key, []).append(value)
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            if not value:
                current_list_key = key
                fm.setdefault(key, [])
            else:
                current_list_key = None
                if (value.startswith('"') and value.endswith('"')) or (
                    value.startswith("'") and value.endswith("'")
                ):
                    value = value[1:-1]
                fm[key] = value
    return fm, body


def read_page(path: Path) -> tuple[dict, str]:
    """Read a Markdown page and return (frontmatter_dict, body)."""
    return parse_frontmatter(path.read_text(encoding="utf-8"))


# ------------------------------------------------------------------- DOIs

DOI_REGEX = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")

_DOI_URL_SUFFIXES = ("/full", "/abstract", "/pdf", "/epdf", "/meta")


def clean_doi(raw: str) -> str:
    """Normalize a DOI: strip URL prefix, doi: prefix, quotes/brackets,
    trailing punctuation, and publisher URL-path suffixes."""
    doi = raw.strip().strip("'\"<>")
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi, flags=re.I)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.I)
    doi = doi.rstrip(" .,;)")
    for suffix in _DOI_URL_SUFFIXES:
        if doi.endswith(suffix):
            doi = doi[: -len(suffix)]
    return doi


def is_funder_doi(doi: str) -> bool:
    """Crossref funder-registry DOIs (10.13039/...) aren't paper DOIs."""
    return doi.startswith("10.13039/")


def extract_doi(meta: dict, body: str = "") -> tuple[Optional[str], str]:
    """Find the paper's DOI. Returns (doi, origin) where origin is one of
    'frontmatter', 'source-url', 'body', or '' if not found.

    Origin matters: a frontmatter/source-URL DOI belongs to this page with
    high confidence; a body-scan DOI may belong to a *cited* paper (reference
    lists), so callers must cross-check it (see source-intake.py)."""
    explicit = meta.get("doi", "")
    if explicit and isinstance(explicit, str):
        m = DOI_REGEX.search(explicit)
        if m:
            doi = clean_doi(m.group(0))
            if not is_funder_doi(doi):
                return doi, "frontmatter"
    source = meta.get("source", "")
    if source and isinstance(source, str):
        m = DOI_REGEX.search(source)
        if m:
            doi = clean_doi(m.group(0))
            if not is_funder_doi(doi):
                return doi, "source-url"
    if body:
        for m in DOI_REGEX.finditer(body):
            doi = clean_doi(m.group(0))
            if not is_funder_doi(doi):
                return doi, "body"
    return None, ""


# ---------------------------------------------------------------- CrossRef

def fetch_crossref(doi: str, timeout: float = 10.0) -> Optional[dict]:
    """GET https://api.crossref.org/works/<DOI>; return the 'message' dict."""
    url = f"https://api.crossref.org/works/{urllib.request.quote(doi)}"
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp).get("message")
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
        print(f"  CrossRef lookup failed for {doi}: {e}", file=sys.stderr)
        return None


def fetch_bibtex(doi: str, timeout: float = 12.0) -> Optional[str]:
    """BibTeX for a DOI via CrossRef content negotiation, falling back to
    doi.org. Returns raw entry text or None."""
    endpoints = [
        f"https://api.crossref.org/works/{urllib.request.quote(doi)}/transform/application/x-bibtex",
        f"https://doi.org/{doi}",
    ]
    for url in endpoints:
        req = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, "Accept": "application/x-bibtex"}
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                text = resp.read().decode("utf-8", "replace").strip()
            if text.startswith("@"):
                return text
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            print(f"  bibtex fetch failed ({url.split('/')[2]}) for {doi}: {e}",
                  file=sys.stderr)
    return None


def fetch_updates(doi: str, timeout: float = 10.0) -> Optional[list]:
    """Crossref works that declare themselves updates to this DOI —
    retractions, corrections, errata, expressions of concern (Retraction
    Watch data flows through Crossref). Returns a list of dicts
    {type, label, doi, year, title} for updates targeting this DOI
    (empty list = none known), or None if the lookup failed (offline /
    API error — 'unknown', NOT 'clean')."""
    url = (f"https://api.crossref.org/works?filter=updates:{urllib.request.quote(doi)}"
           f"&select=DOI,title,update-to,issued&rows=20")
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            items = json.load(resp).get("message", {}).get("items", [])
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
        print(f"  update lookup failed for {doi}: {e}", file=sys.stderr)
        return None
    out = []
    for item in items:
        for u in item.get("update-to", []):
            if u.get("DOI", "").lower() != doi.lower():
                continue
            issued = (item.get("issued") or {}).get("date-parts") or [[None]]
            out.append({
                "type": (u.get("type") or "").lower().replace(" ", "_"),
                "label": u.get("label") or u.get("type") or "update",
                "doi": item.get("DOI", ""),
                "year": issued[0][0] if issued and issued[0] else None,
                "title": (item.get("title") or [""])[0],
            })
    return out


# ------------------------------------------------------------------ Scopus
#
# Scopus (Elsevier) is queried via the Scopus Search API. Unlike Google Scholar
# it is fully documentable — exact query + hit counts — so it belongs in the
# defensible-regime search. Needs an API key in ELSEVIER_API_KEY (never
# committed; see .env.example) and, for complete results off-campus, an
# institutional token in ELSEVIER_INSTTOKEN (otherwise run on the institution's
# network / VPN). The Search API returns metadata + DOIs, not abstracts.

SCOPUS_SEARCH_URL = "https://api.elsevier.com/content/search/scopus"


def scopus_api_key(explicit: Optional[str] = None) -> str:
    key = explicit or os.environ.get("ELSEVIER_API_KEY")
    if not key:
        raise RuntimeError(
            "ELSEVIER_API_KEY is not set. Put it in a gitignored .env (see "
            ".env.example) and `set -a; source .env; set +a` before running. "
            "Never pass the key on the command line or commit it.")
    return key


def _normalize_scopus(entry: dict) -> dict:
    """One Scopus Search entry -> a normalized hit (DOI-keyed where possible)."""
    doi = clean_doi(entry["prism:doi"]) if entry.get("prism:doi") else ""
    cover = entry.get("prism:coverDate", "") or ""
    scopus_link = next((l.get("@href") for l in entry.get("link", [])
                        if l.get("@ref") == "scopus"), "")
    return {
        "source": "Scopus",
        "id": doi or entry.get("eid", ""),
        "doi": doi,
        "title": (entry.get("dc:title") or "").strip(),
        "venue": entry.get("prism:publicationName", ""),
        "year": cover[:4],
        "first_author": entry.get("dc:creator", ""),
        "type": entry.get("subtypeDescription") or entry.get("prism:aggregationType", ""),
        "cited_by": int(entry.get("citedby-count") or 0),
        "eid": entry.get("eid", ""),
        "abstract": entry.get("dc:description", "") or "",  # COMPLETE view only; often empty
        "url": (f"https://doi.org/{doi}" if doi else scopus_link),
    }


def search_scopus(query: str, max_results: int = 100, view: str = "STANDARD",
                  api_key: Optional[str] = None, insttoken: Optional[str] = None,
                  timeout: float = 20.0) -> dict:
    """Run a Scopus Search API query (cursor-paginated). Returns
    {'query', 'total', 'records'}: total is the full hit count (for
    PRISMA/defensible-regime logging), records is up to max_results normalized
    hits. On an API/HTTP error, prints to stderr and returns what was gathered
    (total may be None)."""
    key = scopus_api_key(api_key)
    insttoken = insttoken or os.environ.get("ELSEVIER_INSTTOKEN")
    headers = {"X-ELS-APIKey": key, "Accept": "application/json", "User-Agent": USER_AGENT}
    if insttoken:
        headers["X-ELS-Insttoken"] = insttoken

    records: list = []
    total: Optional[int] = None
    cursor = "*"
    while len(records) < max_results:
        params = {"query": query, "count": "25", "view": view, "cursor": cursor}
        url = f"{SCOPUS_SEARCH_URL}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            hint = {401: " (invalid API key)",
                    403: " (no entitlement — run on the institution network / VPN, "
                         "or set ELSEVIER_INSTTOKEN)",
                    429: " (weekly quota exceeded)"}.get(e.code, "")
            print(f"  Scopus HTTP {e.code}{hint}: {detail}", file=sys.stderr)
            break
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
            print(f"  Scopus request failed: {e}", file=sys.stderr)
            break
        sr = data.get("search-results", {})
        if total is None:
            try:
                total = int(sr.get("opensearch:totalResults") or 0)
            except (TypeError, ValueError):
                total = None
        entries = sr.get("entry", []) or []
        if len(entries) == 1 and entries[0].get("error"):  # Scopus "no results" sentinel
            break
        for entry in entries:
            records.append(_normalize_scopus(entry))
            if len(records) >= max_results:
                break
        nxt = (sr.get("cursor") or {}).get("@next")
        if not nxt or not entries or (total is not None and len(records) >= total):
            break
        cursor = nxt
    return {"query": query, "total": total, "records": records[:max_results]}


# ------------------------------------------------- identified HTTP (polite pool)
#
# The open scholarly APIs shed *anonymous* traffic hard: OpenAlex puts callers
# who send no `mailto` into a contended common pool, and Semantic Scholar shares
# one global bucket across every unauthenticated caller on earth. Their search
# endpoints are the first thing dropped, while single-record ID lookups keep
# working off cache — so "one DOI fetch worked" proves nothing about search.
# The fix is IDENTIFICATION, not pacing: no amount of backoff earns you quota in
# a pool you never joined. Every request below carries a contact email (and an
# API key where one exists), which is what moves you to the polite lane.

class RateLimited(RuntimeError):
    """Rate-limited past the retry budget — switch source, don't keep waiting."""


def contact_email(explicit: Optional[str] = None) -> str:
    """The address sent as `mailto=` / in the User-Agent — your polite-pool ticket."""
    email = explicit or os.environ.get("WIKI_CONTACT_EMAIL")
    if not email or "@" not in email:
        raise RuntimeError(
            "WIKI_CONTACT_EMAIL is not set to a valid address. The open APIs "
            "(OpenAlex, Crossref, Unpaywall) route identified traffic to a "
            "separate, uncontended pool — without it you are in the anonymous "
            "pool that 429s on search. Put it in .env (see .env.example) and "
            "`set -a; source .env; set +a` before running.")
    return email


def polite_get(url: str, headers: Optional[dict] = None, timeout: float = 30.0,
               tries: int = 4, max_wait: float = 60.0) -> dict:
    """GET + parse JSON, retrying rate-limits with a HARD budget.

    Two 429s are not the same animal, and the difference decides what to do:
      * 429/503 *with* a `Retry-After` — the server is telling you your own
        pacing is off. Wait exactly that long (capped) and retry; this resolves.
      * 429 *without* one, repeatedly — the shared pool is exhausted by other
        callers. Waiting cannot help, because the quota was never yours. After
        `tries` we raise RateLimited so the caller switches source instead of
        burning half an hour in escalating backoff (a real failure mode: two
        agents once spent 19 and 34 minutes backing off into the same wall).
    """
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})}
    waited = 0.0
    for attempt in range(1, tries + 1):
        req = urllib.request.Request(url, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == tries:
                detail = e.read().decode("utf-8", "replace")[:300]
                if e.code in (429, 503):
                    raise RateLimited(
                        f"HTTP {e.code} after {attempt} attempts ({waited:.0f}s waited). "
                        "This is pool exhaustion, not your pacing — retrying longer will "
                        "not fix it. Check that a contact email / API key is actually "
                        "being sent, then fall back to another source (Crossref, Europe "
                        "PMC, Scopus) and log the failure in the round file.") from e
                raise RuntimeError(f"HTTP {e.code} for {url[:120]}: {detail}") from e
            ra = e.headers.get("Retry-After") if e.headers else None
            try:
                wait = min(float(ra), max_wait) if ra else min(2.0 * (2 ** (attempt - 1)), 15.0)
            except ValueError:                      # HTTP-date form; don't parse, back off
                wait = min(2.0 * (2 ** (attempt - 1)), 15.0)
            print(f"  HTTP {e.code}{' (Retry-After: ' + ra + ')' if ra else ' (no Retry-After)'}"
                  f" — waiting {wait:.0f}s, attempt {attempt}/{tries}", file=sys.stderr)
            time.sleep(wait)
            waited += wait
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
            if attempt == tries:
                raise RuntimeError(f"request failed after {tries} attempts: {e}") from e
            time.sleep(1.0 * attempt)
    raise RateLimited(f"exhausted {tries} attempts for {url[:120]}")


# ---------------------------------------------------------------- OpenAlex
#
# OpenAlex is queried over DIRECT HTTP rather than through a search MCP. Two
# reasons, both load-bearing for the defensible regime: an MCP call returns a
# ranked top-N with no denominator, whereas `meta.count` here is the exact
# number of matching works — the PRISMA "records identified" figure; and the
# MCP calls anonymously from a shared address, which is precisely the traffic
# OpenAlex sheds. Same endpoint, different lane.

OPENALEX_WORKS = "https://api.openalex.org/works"

# Everything the normalizer reads. `select` keeps responses small (and fast) —
# add a field here before reading it below.
OPENALEX_SELECT = ("id,doi,display_name,publication_year,publication_date,type,"
                   "cited_by_count,authorships,primary_location,language,"
                   "abstract_inverted_index,referenced_works_count")


def invert_abstract(inverted: Optional[dict]) -> str:
    """OpenAlex ships abstracts as {word: [positions]} (a copyright dodge).
    Rebuild the running text."""
    if not inverted:
        return ""
    positions: list = []
    for word, idxs in inverted.items():
        positions.extend((i, word) for i in idxs)
    return " ".join(w for _, w in sorted(positions))


def _normalize_openalex(work: dict) -> dict:
    """One OpenAlex work -> the same normalized shape as _normalize_scopus, so a
    round's hits from either source dedupe and screen through one path."""
    doi = clean_doi(work["doi"]) if work.get("doi") else ""
    oa_id = (work.get("id") or "").rsplit("/", 1)[-1]
    authorships = work.get("authorships") or []
    first = (authorships[0].get("author") or {}).get("display_name", "") if authorships else ""
    source = ((work.get("primary_location") or {}).get("source") or {})
    return {
        "source": "OpenAlex",
        "id": doi or oa_id,
        "doi": doi,
        "title": (work.get("display_name") or "").strip(),
        "venue": source.get("display_name", "") or "",
        "year": str(work.get("publication_year") or ""),
        "first_author": first,
        "n_authors": len(authorships),
        "type": work.get("type", "") or "",
        "cited_by": int(work.get("cited_by_count") or 0),
        "openalex_id": oa_id,
        "abstract": invert_abstract(work.get("abstract_inverted_index")),
        "url": (f"https://doi.org/{doi}" if doi else work.get("id", "")),
    }


def search_openalex(query: Optional[str] = None, filters: Optional[str] = None,
                    max_results: int = 100, email: Optional[str] = None,
                    sort: Optional[str] = None, timeout: float = 30.0,
                    pause: float = 0.2) -> dict:
    """Run an OpenAlex /works search (cursor-paginated). Returns
    {'query', 'filters', 'total', 'records'} where **total is the exact hit
    count** (`meta.count`) — log it as the defensible-regime denominator.

    `query` is full-text (title/abstract/fulltext) via `search=`; `filters` is
    raw OpenAlex filter syntax, comma-joined AND (e.g.
    'from_publication_date:2015-01-01,type:article'). At least one is required.
    Raises RateLimited if the polite pool itself is unreachable — that is a
    signal to switch source and say so, not to retry the round.
    """
    if not query and not filters:
        raise ValueError("search_openalex needs a query, filters, or both")
    email = contact_email(email)
    api_key = os.environ.get("OPENALEX_API_KEY")  # optional; premium/high-volume

    records: list = []
    total: Optional[int] = None
    cursor = "*"
    while len(records) < max_results:
        params = {
            "per-page": str(min(200, max_results - len(records))),
            "cursor": cursor,
            "select": OPENALEX_SELECT,
            "mailto": email,          # <- the polite pool, in one parameter
        }
        if query:
            params["search"] = query
        if filters:
            params["filter"] = filters
        if sort:                      # omitted -> OpenAlex relevance-ranks a search
            params["sort"] = sort
        if api_key:
            params["api_key"] = api_key
        url = f"{OPENALEX_WORKS}?{urllib.parse.urlencode(params)}"
        data = polite_get(url, headers={"User-Agent": f"{USER_AGENT} (mailto:{email})"},
                          timeout=timeout)
        meta = data.get("meta") or {}
        if total is None:
            total = meta.get("count")
        results = data.get("results") or []
        if not results:
            break
        records.extend(_normalize_openalex(w) for w in results)
        cursor = meta.get("next_cursor")
        if not cursor or (total is not None and len(records) >= total):
            break
        time.sleep(pause)             # polite pool is 10/s; this stays well under
    return {"query": query or "", "filters": filters or "",
            "total": total, "records": records[:max_results]}


# ------------------------------------------------------- Semantic Scholar
#
# Same lane logic as OpenAlex, different ticket: S2 identifies callers by an
# `x-api-key` HTTP *header*, not a URL parameter — which is exactly why a
# URL-only fetch tool (e.g. WebFetch) cannot use the key at all and stays in
# the one global unauthenticated bucket every anonymous caller on earth shares.
# Run this from a shell where `.env` is sourced and the key applies normally.
#
# LICENSING (differs from OpenAlex — read before persisting anything): S2 data
# requires attribution wherever used and may not be redistributed/repackaged.
# So `search_semanticscholar()` fetches abstracts for screening but callers
# should NOT write them to disk — see `keep_abstracts` on the CLI. Record the
# attribution obligation in `wiki/attributions.md` the first time S2 data is
# actually kept.

S2_SEARCH = "https://api.semanticscholar.org/graph/v1/paper/search"
S2_FIELDS = ("paperId,externalIds,title,abstract,year,publicationDate,venue,"
             "publicationTypes,citationCount,authors,openAccessPdf")


def s2_api_key(explicit: Optional[str] = None) -> Optional[str]:
    """The `x-api-key` value, if one is configured. None is legal (S2's
    unauthenticated bucket still answers, unreliably) — but say so in the round
    file rather than letting an unkeyed run pass as an identified one."""
    return explicit or os.environ.get("SEMANTIC_SCHOLAR_API_KEY") or None


def _normalize_s2(paper: dict) -> dict:
    """One S2 paper -> the same normalized shape as _normalize_openalex, so a
    round's hits from either source dedupe and screen through one path."""
    ext = paper.get("externalIds") or {}
    doi = clean_doi(ext["DOI"]) if ext.get("DOI") else ""
    authors = paper.get("authors") or []
    types = paper.get("publicationTypes") or []
    return {
        "source": "SemanticScholar",
        "id": doi or paper.get("paperId", ""),
        "doi": doi,
        "title": (paper.get("title") or "").strip(),
        "venue": paper.get("venue", "") or "",
        "year": str(paper.get("year") or ""),
        "first_author": authors[0].get("name", "") if authors else "",
        "n_authors": len(authors),
        "type": types[0].lower() if types else "",
        "cited_by": int(paper.get("citationCount") or 0),
        "s2_id": paper.get("paperId", ""),
        "arxiv_id": ext.get("ArXiv", "") or "",
        "abstract": paper.get("abstract") or "",
        "url": (f"https://doi.org/{doi}" if doi
                else f"https://www.semanticscholar.org/paper/{paper.get('paperId', '')}"),
    }


def search_semanticscholar(query: str, max_results: int = 100,
                           api_key: Optional[str] = None, year: Optional[str] = None,
                           fields_of_study: Optional[str] = None,
                           timeout: float = 30.0, pause: float = 1.0) -> dict:
    """Run an S2 `/paper/search` (relevance-ranked, offset-paginated). Returns
    {'query', 'total', 'keyed', 'records'} where **total is S2's approximate
    match count** — log it as the defensible-regime denominator, flagged as
    approximate (unlike OpenAlex's exact `meta.count`).

    `year` takes S2 range syntax ('2015-', '2015-2020'); `fields_of_study` is a
    comma-joined list ('Medicine,Computer Science'). Raises RateLimited if the
    bucket is exhausted past the retry budget — switch source and say so.
    """
    if not query:
        raise ValueError("search_semanticscholar needs a query")
    key = s2_api_key(api_key)
    headers = {"x-api-key": key} if key else {}

    records: list = []
    total: Optional[int] = None
    offset = 0
    while len(records) < max_results:
        limit = min(100, max_results - len(records))
        params = {"query": query, "fields": S2_FIELDS,
                  "offset": str(offset), "limit": str(limit)}
        if year:
            params["year"] = year
        if fields_of_study:
            params["fieldsOfStudy"] = fields_of_study
        data = polite_get(f"{S2_SEARCH}?{urllib.parse.urlencode(params)}",
                          headers=headers, timeout=timeout)
        if total is None:
            total = data.get("total")
        results = data.get("data") or []
        if not results:
            break
        records.extend(_normalize_s2(p) for p in results)
        nxt = data.get("next")
        if nxt is None:
            break
        offset = nxt
        time.sleep(pause)             # 1 req/s keyed; unkeyed is far tighter
    return {"query": query, "total": total, "keyed": bool(key),
            "records": records[:max_results]}


_TITLE_STOP = {"a", "an", "the", "of", "in", "on", "and", "for", "to", "with"}


def title_tokens(title: str) -> set:
    return {
        t for t in re.findall(r"[a-z0-9]+", ascii_fold(title).lower())
        if t not in _TITLE_STOP and len(t) > 1
    }


def title_match(title_a: str, title_b: str, threshold: float = 0.6) -> bool:
    """Containment similarity between two titles (intersection over the
    smaller token set, so a missing subtitle doesn't fail the match)."""
    a, b = title_tokens(title_a), title_tokens(title_b)
    if not a or not b:
        return False
    return len(a & b) / min(len(a), len(b)) >= threshold


# ---------------------------------------------------------------- wikilinks

WIKILINK = re.compile(r"(?<!!)\[\[([^\]]+)\]\]")  # [[target]] / [[t|alias]] / [[t#sec]]


def link_target(raw: str) -> str:
    """Normalize a wikilink body to a bare page name (drop alias, heading)."""
    return raw.split("|")[0].split("#")[0].strip()


# ----------------------------------------------------------------- manifest
#
# raw/manifest.jsonl is the SOURCE OF TRUTH: one JSON object per line,
# append-only (a snapshot artifact). raw/manifest.md is a GENERATED, human-
# readable view, fully rebuilt from the JSONL — never hand-edited.

MANIFEST_MD_HEADER = (
    "# Ingest manifest\n\n"
    "<!-- GENERATED from raw/manifest.jsonl by scripts (wikilib.render_manifest_md).\n"
    "     Do not hand-edit: append records to manifest.jsonl instead. -->\n\n"
    "Durable record of every source staged into `raw/`: what it is, where it\n"
    "came from, and when. The JSONL file is the append-only source of truth;\n"
    "this table is a generated view.\n"
)

_KIND_TITLES = {
    "txt": "Markdown clippings (`raw/txt/`)",
    "pdf": "PDFs (`raw/pdf/`)",
    "epub": "Book chapters / epub (`raw/epub/`)",
    "xml": "XML full text (`raw/xml/`)",
    "html": "Archival HTML (`raw/html/`)",
}


def append_manifest_record(jsonl_path: Path, record: dict) -> None:
    """Append one record to raw/manifest.jsonl. Expected keys: file, kind
    (txt/pdf/epub/xml/html), citation, doi, retrieved_via, date (YYYY-MM-DD,
    defaults to today)."""
    record = dict(record)
    record.setdefault("date", date.today().isoformat())
    record.setdefault("kind", "txt")
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_manifest(jsonl_path: Path) -> list[dict]:
    if not jsonl_path.is_file():
        return []
    records = []
    for i, line in enumerate(jsonl_path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as e:
            print(f"  manifest.jsonl line {i} unparseable: {e}", file=sys.stderr)
    return records


def render_manifest_md(jsonl_path: Path, md_path: Path) -> int:
    """Rebuild manifest.md from manifest.jsonl. Returns the record count.
    De-duplicates by file, keeping the latest record (a re-ingest/overwrite of the
    same source supersedes its earlier entry in this generated view)."""
    latest = {}
    for r in load_manifest(jsonl_path):
        latest[r.get("file")] = r
    records = list(latest.values())
    parts = [MANIFEST_MD_HEADER]
    for kind in ("txt", "pdf", "epub", "xml", "html"):
        rows = [r for r in records if r.get("kind", "txt") == kind]
        if not rows:
            continue
        parts.append(f"\n## {_KIND_TITLES[kind]}\n")
        parts.append("| File | Citation | DOI | Retrieved via | Date |")
        parts.append("|---|---|---|---|---|")
        for r in rows:
            doi = r.get("doi", "")
            doi_cell = f"[{doi}](https://doi.org/{doi})" if doi else "(no DOI)"
            parts.append(
                f"| `{r.get('file', '?')}` | {r.get('citation') or '(citation unavailable)'} "
                f"| {doi_cell} | {r.get('retrieved_via', '?')} | {r.get('date', '?')} |"
            )
    parts.append("")
    md_path.write_text("\n".join(parts), encoding="utf-8")
    return len(records)


# --------------------------------------------------------- source-file naming
#
# Source files are named YYYY-FirstAuthor-ShortVenue (e.g.
# 2026-Wang-IEEEJBiomedHealthInform). Both source-intake.py (.md) and
# fetch-fulltext.py (.pdf) MUST land a given paper on the SAME stem so the two
# files pair on the source page. Two different papers that share
# (year, surname, venue) would collapse to one stem, silently losing one — so
# resolve_stem() disambiguates with a DOI tail, deterministically and
# order-independently, and reuses any stem already assigned to a DOI.

# Venue abbreviation overrides (CrossRef container-title -> short slug). Only
# needed where the automatic slug (CrossRef short-container-title collapsed by
# collapse_venue) is wrong or missing; extend as cases appear.
VENUE_ABBREV = {
    "Proceedings of the National Academy of Sciences": "PNAS",
    "The Journal of Deaf Studies and Deaf Education": "JDeafStudDeafEduc",
    "International Journal of Bilingual Education and Bilingualism": "IJBEB",
    "Bilingualism: Language and Cognition": "BilingLangCogn",
}


def venue_for(crossref_msg: dict) -> Optional[str]:
    """Short venue slug from a CrossRef 'message' dict (VENUE_ABBREV lookup on
    container-title / short-container-title, then collapse_venue(...)[:32]).
    Returns None if no container title is present."""
    if not crossref_msg:
        return None
    containers = crossref_msg.get("container-title") or []
    short_containers = crossref_msg.get("short-container-title") or []
    venue: Optional[str] = None
    cr_container = containers[0] if containers else None
    if cr_container:
        venue = VENUE_ABBREV.get(cr_container)
    if not venue and short_containers:
        venue = VENUE_ABBREV.get(short_containers[0]) or collapse_venue(short_containers[0])
    if not venue and cr_container:
        venue = collapse_venue(cr_container)[:32] or None
    return venue


def doi_suffix(doi: str) -> str:
    """Disambiguation tail for a DOI: sanitized last path segment, last 8
    alnum chars (e.g. '10.1109/jbhi.2026.3689883' -> '63689883'). Falls back
    to 'x' if the DOI yields no alnum characters."""
    return re.sub(r"[^A-Za-z0-9]+", "", doi.split("/")[-1])[-8:] or "x"


# Optional in-memory DOI->stem snapshot. A caller that is about to truncate the
# registry CSV it is also reading (fetch-fulltext.py writes the same file it
# names from) stashes the pre-truncation map here so naming stays stable.
STEM_REGISTRY_OVERRIDE: Optional[dict] = None


def stem_registry(repo: Path) -> dict[str, str]:
    """DOI -> stem map: the shared record of stems already assigned to DOIs, so
    a paper's .pdf and .md reuse the same stem. Read-only. Built from EVERY
    raw/search-rounds/fulltext-status-*.csv (columns doi, stem) — one per search
    round (round1, foundation, …) — and raw/manifest.jsonl (entries with a doi
    and a filename, whose stem is the filename minus its extension). Later
    sources override earlier ones for a given DOI: status CSVs are read in
    sorted name order, then the manifest (actual filed files win). Any
    STEM_REGISTRY_OVERRIDE entries are merged in first (lowest precedence), so a
    fresh on-disk row still wins.

    Reading ALL status CSVs (not just round1) is load-bearing: fetch-fulltext.py
    pre-assigns each DOI's canonical stem into its round's status CSV, and
    source-intake.py must reuse that same stem so the .pdf and .md pair. When
    this only read round1, foundation-round DOIs were absent, so resolve_stem
    fell through to a disk-collision suffix and the text never paired."""
    registry: dict[str, str] = dict(STEM_REGISTRY_OVERRIDE or {})
    status_dir = repo / "raw" / "search-rounds"
    for csv_path in sorted(status_dir.glob("fulltext-status-*.csv")):
        with csv_path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                doi = clean_doi(str(row.get("doi") or "").strip())
                stem = (row.get("stem") or "").strip()
                if doi and stem:
                    registry[doi] = stem
    manifest_path = repo / "raw" / "manifest.jsonl"
    for rec in load_manifest(manifest_path):
        doi = clean_doi(str(rec.get("doi") or "").strip())
        fname = (rec.get("file") or "").strip()
        if doi and fname:
            registry[doi] = Path(fname).stem
    return registry


def _stems_on_disk(repo: Path) -> set:
    """All source-file stems already present in raw/pdf/*.pdf and raw/txt/*.md."""
    stems: set = set()
    for sub, ext in (("pdf", ".pdf"), ("txt", ".md")):
        d = repo / "raw" / sub
        if d.is_dir():
            for p in d.glob(f"*{ext}"):
                stems.add(p.stem)
    return stems


def resolve_stem(doi: str, year, surname, venue, repo: Path) -> str:
    """THE source-file naming entry point, shared by source-intake.py and
    fetch-fulltext.py. Deterministic and order-independent.

    If `doi` already has a stem in stem_registry(repo), return it (reuse —
    guarantees a paper's .pdf and .md pair on one stem). Otherwise the base is
    f"{year}-{surname}-{venue}"; if that base is already taken by a DIFFERENT
    DOI (a registry value, or a stem on disk in raw/pdf / raw/txt), append the
    DOI tail: f"{base}-{doi_suffix(doi)}". Else return the base."""
    doi = clean_doi(str(doi or "").strip()) if doi else ""
    registry = stem_registry(repo)
    if doi and doi in registry:
        return registry[doi]

    base = f"{year}-{surname}-{venue}"
    taken = set(_stems_on_disk(repo))
    # Stems claimed by OTHER DOIs in the registry collide; this DOI's own stem
    # (if any) was already returned above, so every registry value here is a
    # different paper.
    taken.update(registry.values())
    if base in taken:
        return f"{base}-{doi_suffix(doi)}"
    return base


# --------------------------------------------------------- clipping completeness
#
# Web Clipper output is sometimes only the abstract or a truncated preview — for
# sites that render full text via JS, or paywalled previews, the body a human sees
# in the browser doesn't make it into the clip. A thin source silently becomes a
# thin (and possibly wrong) wiki page, so flag these for re-clipping. The check is
# a heuristic, deliberately biased toward flagging: a real clipped paper almost
# always carries a reference list, and full papers run to thousands of words.

_REF_RE = re.compile(r"(?im)^[#>\s]*\**\s*(references|bibliography|works cited|literature cited)\b")
_SECTION_RE = re.compile(r"(?im)^[#>\s]*\**\s*(introduction|methods?|materials and methods|results|discussion|conclusions?)\b")


def assess_text(body: str) -> dict:
    """Heuristic completeness of a clipped source body. Returns
    {words, has_refs, has_sections, status, reason}. status is 'partial' when the
    clip looks like an abstract/truncated preview, else 'full'."""
    words = len(re.findall(r"\b[\w-]+\b", body or ""))
    # Strip HTML tags before heading detection: marker (PDF→md) anchors headings
    # with <span id="page-…"></span>, which sits between the '##' and the word and
    # otherwise defeats the line-start regex — false-flagging complete papers.
    clean = re.sub(r"<[^>]+>", "", body or "")
    has_refs = bool(_REF_RE.search(clean))
    has_sections = bool(_SECTION_RE.search(clean))
    reasons = []
    if words < 1200:
        reasons.append(f"only {words} words")
    if not has_refs and words < 4000:
        reasons.append("no reference list")
    status = "partial" if reasons else "full"
    return {"words": words, "has_refs": has_refs, "has_sections": has_sections,
            "status": status, "reason": "; ".join(reasons)}
