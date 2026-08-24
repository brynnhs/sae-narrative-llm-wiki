#!/usr/bin/env python3
"""
verify-page.py — decorrelated second-pass floor for an assembled wiki SOURCE PAGE.

Step 4 of the page-building pipeline (docs/page-building.md §4): the automated floor
that lets a page be trusted WITHOUT a human reading it against the paper. Structural
qa.sh only checks that *a* quote follows each statistic — not that the quote is real or
that it supports the claim. This catches those two failure classes:

  CHECK A — verbatim-anchor check (deterministic, no LLM). Every `> "quote"` anchor's
    core text must appear in the raw source (raw/txt/<stem>.md), after stripping HTML and
    the writer's `[...]` truncation/completion brackets and normalizing. A quote whose
    core is NOT in the source is fabricated / garbled / stitched → flagged.

  CHECK B — cross-family claim verification (LLM, a different model FAMILY from the
    Claude writer). A verifier reads the RAW SOURCE and, for each page claim + its quote,
    judges (1) whether the source supports the claim's specific value, and (2) whether the
    attached quote actually supports the claim. Catches wrong numbers and "near-miss"
    anchors (a quote on the right topic that doesn't contain the claim's value).

Decorrelation ladder (strongest first): different family (OpenAI verifying a Claude-
written page) > different Claude tier > fresh-context same model. Defaults to OpenAI;
keys from .env. The verifier never sees the draft or the writer's reasoning — only the
raw source and the finished claims — so it is an independent re-read, not a rubber stamp.

Output per page: PASS (all anchors verbatim + all claims source-supported and well-
anchored) or FLAG with the specific offending claims. Exit code 0 always (it reports;
escalation/reconciliation is a separate decision), unless --strict (exit 1 if any flag).

Usage:
    python scripts/verify-page.py wiki/sources/<stem>.md [--source raw/txt/<stem>.md]
        [--verifier-model gpt-4o] [--json OUT.json] [--strict] [--no-llm]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import wikilib as W  # noqa: E402

SOURCES = REPO / "wiki" / "sources"
TXT = REPO / "raw" / "txt"


def load_env() -> None:
    env = REPO / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _norm(s: str) -> str:
    """Aggressive normalize for verbatim matching: strip HTML tags + [..] brackets,
    ascii-fold, keep only [a-z0-9 ], collapse whitespace."""
    # Only real tags (`<` + letter or `/`) — a bare math `<` ("p < .01") must NOT be treated
    # as a tag, or `<[^>]+>` deletes the whole span up to the next `>` and corrupts the source
    # (false verbatim failures on stats-heavy papers).
    s = re.sub(r"</?[a-zA-Z][^>]*>", " ", s)  # HTML/XML tags (raw source carries them)
    s = re.sub(r"\[[^\]]*\]", " ", s)         # writer's [..] truncation/completion marks
    s = W.ascii_fold(s).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# a claim bullet, optionally followed by a `> "quote" (locator)` and/or a derived marker
CLAIM_RE = re.compile(r"^\s*-\s+(?P<text>.*\S)\s*$")
QUOTE_RE = re.compile(r'^\s*>\s*"?(?P<quote>.*\S)\s*$')
DERIVED_RE = re.compile(r"<!--\s*derived\b", re.I)


# Sections that are BOOKKEEPING, not assertions about the paper. Their bullets are
# wikilinks and editorial notes ("Created [[n400]]", "[[2017-Kinreich-SciRep]] — the
# paradigm this paper argues past"), and sending them to the verifier asks it whether the
# source paper supports a statement about this wiki's own structure. It has no way to say
# anything but "no", and the reconciler then reads that as a synthesis claim the source
# CONTRADICTS and escalates it. Found on the first real ingest: 12 of one page's 12 flags
# and 5 of the other's were this, drowning two genuine content errors in the same list.
# A verifier's attention is a budget; do not spend it on the table of contents.
NON_CLAIM_SECTIONS = {"pages updated by this ingest", "cross-references"}


def parse_claims(body: str) -> list[dict]:
    """Pull (section, claim text, quote, has_derived) tuples from an assembled page body."""
    claims: list[dict] = []
    section = ""
    lines = body.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        h = re.match(r"^##\s+(.*\S)", line)
        if h:
            section = h.group(1).strip()
            i += 1
            continue
        if section.strip().lower() in NON_CLAIM_SECTIONS:
            i += 1
            continue
        m = CLAIM_RE.match(line)
        if m and not line.lstrip().startswith("> "):
            text = m.group("text")
            derived = bool(DERIVED_RE.search(text))
            quote = ""
            # the quote (if any) is on the next non-blank line, as `  > "..."`
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                q = QUOTE_RE.match(lines[j])
                if q:
                    raw = q.group("quote")
                    # drop a trailing locator "(p. 5)" / "(... lines 1-2)" and closing quote
                    raw = re.sub(r'"\s*\([^)]*\)\s*$', "", raw)
                    raw = raw.rstrip('"').strip()
                    quote = raw
            claims.append({"section": section, "text": re.sub(r"<!--.*?-->", "", text).strip(),
                           "quote": quote, "derived": derived})
        i += 1
    return claims


def check_verbatim(claims: list[dict], source_norm: str) -> list[dict]:
    """CHECK A: each quote's normalized core must be a substring of the normalized source."""
    issues = []
    for n, c in enumerate(claims):
        if not c["quote"]:
            continue
        qn = _norm(c["quote"])
        if len(qn) < 12:                      # too short to verify meaningfully
            continue
        if qn not in source_norm:
            # try the longest 12-word window, to tolerate a stray edge token
            words = qn.split()
            hit = any(" ".join(words[k:k + 12]) in source_norm
                      for k in range(0, max(1, len(words) - 11)))
            if not hit:
                issues.append({"id": n, "type": "quote-not-in-source",
                               "section": c["section"], "claim": c["text"][:120],
                               "quote": c["quote"][:160]})
    return issues


VERIFY_SYS = """You are an adversarial fact-checker for a research-paper wiki. You are given
the RAW TEXT of one source paper and a list of CLAIMS extracted onto its wiki page, each with
the verbatim QUOTE the page attached as its evidence. You did NOT write the page; check it
skeptically against the raw text only.

For EACH claim return a verdict object:
  "id": the claim's id,
  "source_supports": "yes" | "partial" | "no"   -- does the RAW TEXT support the claim's
      SPECIFIC value/fact? "partial" = the gist is supported but a stated number/detail is
      not found or differs; "no" = unsupported or contradicted by the source.
  "quote_supports": "yes" | "no" | "na"   -- does the attached QUOTE itself contain/support
      the claim's specific value? "no" = the quote is about the right topic but does NOT
      contain the number/fact the claim asserts (a near-miss anchor). "na" = no quote (derived).
  "note": <=20 words, only if not ("yes"/"yes"/"na"); name the missing/wrong value.

Be strict about NUMBERS: if the claim says "27.15 bits/min" or "N=13" or "5,7,9,11,13,15 Hz",
the support must be that exact value, not merely the same topic. Return ONLY JSON:
{"verdicts":[ ... ]}"""


def _retry_429(fn, tries: int = 5):
    """Retry on rate-limit (429) with escalating waits so sequential whole-paper calls
    pace under a low tokens/min tier. A request that is ITSELF larger than the TPM limit
    can't be fixed by waiting — surface it so the caller picks a higher-TPM model."""
    import time
    for attempt in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            msg = str(e).lower()
            too_large = "request too large" in msg or "must be reduced" in msg
            is_rl = ("429" in msg or "rate_limit" in msg or "ratelimit" in type(e).__name__.lower())
            if too_large or not is_rl or attempt == tries - 1:
                raise
            time.sleep(min(60, 15 * (attempt + 1)))


def _chunk_source(source: str, size: int, overlap: int) -> list[str]:
    """Overlapping windows. Whole-paper-in-one-prompt under-recalls (the verifier misses a
    value that is plainly in the text) AND silently truncated anything past ~120k chars;
    bounded windows fix both — each window is small enough to scan carefully, and every
    window is seen."""
    if len(source) <= size:
        return [source]
    chunks, start = [], 0
    while start < len(source):
        chunks.append(source[start:start + size])
        if start + size >= len(source):
            break
        start += max(1, size - overlap)
    return chunks


def _openai_json_chat(client, model: str, system: str, user: str):
    """One JSON-mode chat call, tolerant of the two OpenAI generations we may be pointed at.

    GPT-4.x-class models honour `temperature=0`, which is what we want: a verifier's verdict
    should not wobble between runs. GPT-5-class reasoning models REJECT any temperature but
    the default (hard 400, not a warning), so a hardcoded `temperature=0` silently locks the
    floor to the older generation. Ask for determinism, and fall back to the model's default
    rather than failing when the model refuses it."""
    kw = dict(model=model, response_format={"type": "json_object"},
              messages=[{"role": "system", "content": system},
                        {"role": "user", "content": user}])
    try:
        return _retry_429(lambda: client.chat.completions.create(temperature=0, **kw))
    except Exception as e:  # noqa: BLE001
        if "temperature" not in str(e):
            raise
        return _retry_429(lambda: client.chat.completions.create(**kw))


def _verify_call(payload_claims: list[dict], src: str, model: str, provider: str) -> list[dict]:
    user = (f"RAW SOURCE TEXT:\n\"\"\"\n{src}\n\"\"\"\n\n"
            f"CLAIMS (JSON):\n{json.dumps(payload_claims, ensure_ascii=False)}")
    if provider == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        resp = _openai_json_chat(client, model, VERIFY_SYS, user)
        txt = resp.choices[0].message.content
    else:  # anthropic (different-tier fallback)
        import anthropic
        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        msg = _retry_429(lambda: client.messages.create(
            model=model, max_tokens=4096, temperature=0,
            system=VERIFY_SYS + "\nReturn ONLY the JSON object, no prose.",
            messages=[{"role": "user", "content": user}]))
        txt = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    txt = re.sub(r"^```[a-z]*\n|\n```$", "", txt.strip())
    try:
        return json.loads(txt).get("verdicts", [])
    except Exception:  # noqa: BLE001
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0)).get("verdicts", []) if m else []


_S_RANK = {"yes": 2, "partial": 1, "no": 0}
_Q_RANK = {"yes": 2, "no": 1, "na": 0}


def verify_llm(claims: list[dict], source: str, model: str, provider: str,
               chunk_chars: int = 50_000, overlap: int = 5_000) -> list[dict]:
    """Verify every claim against each source window, then merge by BEST support: a claim is
    supported if ANY window supports it (a window that lacks the relevant passage correctly
    returns 'no' — we must not let that veto a window that found it)."""
    payload_claims = [{"id": n, "claim": c["text"],
                       "quote": c["quote"] or "(none — derived/unanchored)"}
                      for n, c in enumerate(claims)]
    chunks = _chunk_source(source, chunk_chars, overlap)
    if len(chunks) == 1:
        return _verify_call(payload_claims, chunks[0], model, provider)

    merged: dict[int, dict] = {}
    for ci, ch in enumerate(chunks):
        for v in _verify_call(payload_claims, ch, model, provider):
            cid = v.get("id")
            if not isinstance(cid, int):
                continue
            cur = merged.get(cid)
            if cur is None:
                merged[cid] = dict(v)
                continue
            if _S_RANK.get(v.get("source_supports"), -1) > _S_RANK.get(cur.get("source_supports"), -1):
                cur["source_supports"] = v.get("source_supports")
                if v.get("note"):
                    cur["note"] = v.get("note")
            if _Q_RANK.get(v.get("quote_supports"), -1) > _Q_RANK.get(cur.get("quote_supports"), -1):
                cur["quote_supports"] = v.get("quote_supports")
    # drop a stale note once the merged verdict is fully clean
    for v in merged.values():
        if v.get("source_supports") == "yes" and v.get("quote_supports") in ("yes", "na"):
            v["note"] = ""
    return [merged[k] for k in sorted(merged)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", type=Path, help="wiki/sources/<stem>.md")
    ap.add_argument("--source", type=Path, help="raw/txt/<stem>.md (default by stem)")
    ap.add_argument("--verifier-model", default="gpt-5.4-mini",
                    help="cross-family verifier model. Default gpt-5.4-mini (set 2026-08-01, "
                         "measured — see docs/page-building.md §4 for the bake-off): "
                         "current-generation, and the only current-generation model tested "
                         "that still honours temperature=0, so a verdict that functions as an "
                         "attestation stays reproducible. gpt-5.5 rejects temperature and is "
                         "~7x the price for no measured accuracy gain on the fixture; "
                         "gpt-5.6-luna is cheaper still but was not run-to-run stable. The "
                         "previous default, gpt-4.1-mini, was chosen for a 30k-TPM tier that "
                         "no longer applies (now 200k-500k).")
    ap.add_argument("--provider", default="openai", choices=["openai", "anthropic"])
    ap.add_argument("--chunk-chars", type=int, default=50_000,
                    help="verify against overlapping source windows of this size (long papers "
                         "in one prompt under-recall + truncate); merged by best support")
    ap.add_argument("--overlap", type=int, default=5_000, help="window overlap in chars")
    ap.add_argument("--no-llm", action="store_true", help="run only the deterministic anchor check")
    ap.add_argument("--json", type=Path, help="write the full result as JSON")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any claim is flagged")
    args = ap.parse_args()
    load_env()

    if not args.page.is_file():
        print(f"! no page: {args.page}", file=sys.stderr)
        return 2
    stem = args.page.stem
    source_path = args.source or TXT / f"{stem}.md"
    if not source_path.is_file():
        print(f"! no source: {source_path}", file=sys.stderr)
        return 2

    _, body = W.read_page(args.page)
    source = source_path.read_text(encoding="utf-8", errors="replace")
    source_norm = _norm(source)
    claims = parse_claims(body)
    anchored = sum(1 for c in claims if c["quote"])

    verbatim_issues = check_verbatim(claims, source_norm)
    bad_ids = {i["id"] for i in verbatim_issues}

    llm_flags: list[dict] = []
    if not args.no_llm and claims:
        if args.provider == "openai" and not os.environ.get("OPENAI_API_KEY"):
            print("! OPENAI_API_KEY not set", file=sys.stderr)
            return 2
        for v in verify_llm(claims, source, args.verifier_model, args.provider,
                            args.chunk_chars, args.overlap):
            cid = v.get("id")
            ss, qs = v.get("source_supports"), v.get("quote_supports")
            if ss != "yes" or qs == "no":
                c = claims[cid] if isinstance(cid, int) and 0 <= cid < len(claims) else {}
                llm_flags.append({"id": cid, "section": c.get("section", ""),
                                  "claim": (c.get("text", "") or "")[:120],
                                  "source_supports": ss, "quote_supports": qs,
                                  "note": v.get("note", "")})

    total_flags = len(bad_ids | {f["id"] for f in llm_flags})
    status = "PASS" if total_flags == 0 else "FLAG"
    print(f"{status}  {stem}  · {len(claims)} claims ({anchored} anchored) · "
          f"{len(verbatim_issues)} non-verbatim · {len(llm_flags)} unsupported/near-miss")
    for i in verbatim_issues:
        print(f"   ✗ [verbatim] «{i['claim']}»\n       quote not found in source: \"{i['quote']}\"")
    for f in llm_flags:
        tag = []
        if f["source_supports"] != "yes":
            tag.append(f"source={f['source_supports']}")
        if f["quote_supports"] == "no":
            tag.append("quote≠claim")
        print(f"   ✗ [{', '.join(tag)}] «{f['claim']}»  — {f['note']}")

    if args.json:
        args.json.write_text(json.dumps(
            # verifier_model/provider/date are the PROVENANCE of the second pass —
            # reconcile-page.py --write-status copies them into the page's
            # `verified_by:`, and wiki-stats.py refuses a `second-pass` claim whose
            # verifier shares a vendor with the writer. Without them recorded here
            # the floor can run but can never be attested to (the exact drift that
            # left one wiki built from this template with 82 verified pages all reading
            # `verification: none`).
            {"stem": stem, "status": status, "n_claims": len(claims), "n_anchored": anchored,
             "verifier_model": ("(deterministic-only)" if args.no_llm else args.verifier_model),
             "verifier_provider": ("none" if args.no_llm else args.provider),
             "verified_date": _dt.date.today().isoformat(),
             "verbatim_issues": verbatim_issues, "llm_flags": llm_flags}, indent=2), encoding="utf-8")
    return 1 if (args.strict and total_flags) else 0


if __name__ == "__main__":
    raise SystemExit(main())
