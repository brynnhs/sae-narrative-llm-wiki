#!/usr/bin/env python3
"""
verify-method.py — decorrelated second-pass floor for a METHOD / CONCEPT page.

The multi-doc analog of verify-page.py. A method page's claims cite `[[source-page]]`s and attach
anchors of the form `> "quote" — [[stem]]`. This checks three things:

  CITE  — resolution (deterministic): every `[[stem]]` on the page is a real wiki/sources/<stem>.md.
          A dangling citation is a broken provenance chain → flagged.
  CHECK A — verbatim (deterministic, no LLM): each `> "quote" — [[stem]]` quote must appear in the
          CITED source's raw text (raw/txt/<stem>.md), after normalization. A quote not in the source
          it names is fabricated / mis-attributed → flagged.
  CHECK B — citation support (LLM, a different model FAMILY from the writer): for each anchored claim,
          a verifier reads ONLY the cited source's raw text and judges whether that source supports
          the claim's specific value and whether the quote supports it. Catches a claim attributed to
          a source that doesn't actually back it (the derived-page contamination check, note §II.6).

Decorrelation: OpenAI verifies a Claude-written page, reading only the raw sources. PASS (all cites
resolve, all quotes verbatim-in-cited-source, all claims source-supported) or FLAG with specifics.

Usage:
    python scripts/verify-method.py wiki/methods/<slug>.md [--verifier-model gpt-4.1-mini]
        [--json OUT.json] [--no-llm] [--strict]
"""
from __future__ import annotations

import argparse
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
    s = re.sub(r"</?[a-zA-Z][^>]*>", " ", s)
    s = re.sub(r"\[[^\]]*\]", " ", s)
    s = W.ascii_fold(s).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_verbatim(quote: str, source_norm: str) -> bool:
    qn = _norm(quote)
    if len(qn) < 12:
        return len(qn) > 0 and qn in source_norm
    if qn in source_norm:
        return True
    ws = qn.split()
    return any(" ".join(ws[k:k + 12]) in source_norm for k in range(0, max(1, len(ws) - 11)))


ANCHOR_RE = re.compile(r'^\s*>\s*"(?P<quote>.+?)"\s*[—–-]+\s*\[\[(?P<stem>[^\]]+)\]\]\s*$')
WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def parse(body: str):
    """Return (anchored_claims, all_cited_stems). An anchored claim = the nearest preceding
    non-blank text line (the sentence being anchored) + its quote + cited stem."""
    lines = body.split("\n")
    claims = []
    for i, line in enumerate(lines):
        m = ANCHOR_RE.match(line)
        if not m:
            continue
        # walk back to the claim sentence (skip blanks; stop at a heading)
        claim = ""
        j = i - 1
        while j >= 0:
            s = lines[j].strip()
            if not s:
                j -= 1
                continue
            if s.startswith("#") or ANCHOR_RE.match(lines[j]):
                break
            claim = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)   # strip wikilink markup for the claim text
            break
        claims.append({"claim": claim[:400], "quote": m.group("quote"), "stem": m.group("stem")})
    cited = set(WIKILINK_RE.findall(body))
    return claims, cited


# ---- CHECK B (cross-family, per cited source) — mirrors verify-page.VERIFY_SYS -----------------
VERIFY_SYS = """You are an adversarial fact-checker for a research-method wiki. You are given the
RAW TEXT of ONE source paper and a list of CLAIMS that a method page attributed to THAT paper, each
with the verbatim QUOTE the page attached. Check skeptically against the raw text only.

For EACH claim return a verdict object:
  "id": the claim's id,
  "source_supports": "yes" | "partial" | "no"   -- does THIS paper's raw text support the claim's
      specific value/fact? "no" = unsupported or contradicted by this paper.
  "quote_supports": "yes" | "no"   -- does the attached QUOTE contain/support the claim's specific value?
  "note": <=20 words, only if not ("yes"/"yes"); name the problem.
Be strict about NUMBERS and attributions. Return ONLY JSON: {"verdicts":[ ... ]}"""


def _retry_429(fn, tries: int = 5):
    import time
    for attempt in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            msg = str(e).lower()
            too_large = "request too large" in msg or "must be reduced" in msg
            is_rl = "429" in msg or "rate_limit" in msg or "ratelimit" in type(e).__name__.lower()
            if too_large or not is_rl or attempt == tries - 1:
                raise
            time.sleep(min(60, 15 * (attempt + 1)))


def _verify_source(claims_for_src: list[dict], src_text: str, model: str) -> list[dict]:
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    src = src_text[:200_000]
    user = (f"RAW SOURCE TEXT:\n\"\"\"\n{src}\n\"\"\"\n\nCLAIMS (JSON):\n"
            f"{json.dumps(claims_for_src, ensure_ascii=False)}")
    # GPT-4.x honours temperature=0 (a verifier should not wobble between runs); GPT-5-class
    # reasoning models hard-reject any non-default temperature. Ask, then fall back — a
    # hardcoded 0 silently pins the floor to the older generation. Mirrors verify-page.py.
    kw = dict(model=model, response_format={"type": "json_object"},
              messages=[{"role": "system", "content": VERIFY_SYS}, {"role": "user", "content": user}])
    try:
        resp = _retry_429(lambda: client.chat.completions.create(temperature=0, **kw))
    except Exception as e:  # noqa: BLE001
        if "temperature" not in str(e):
            raise
        resp = _retry_429(lambda: client.chat.completions.create(**kw))
    txt = resp.choices[0].message.content
    txt = re.sub(r"^```[a-z]*\n|\n```$", "", txt.strip())
    try:
        return json.loads(txt).get("verdicts", [])
    except Exception:  # noqa: BLE001
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0)).get("verdicts", []) if m else []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", type=Path)
    # Kept in step with verify-page.py's default — see its --verifier-model help for the
    # measured rationale (gpt-5.4-mini, set 2026-08-01).
    ap.add_argument("--verifier-model", default="gpt-5.4-mini")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--no-llm", action="store_true", help="CITE + CHECK A only (deterministic)")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    load_env()

    if not args.page.is_file():
        print(f"! no page: {args.page}", file=sys.stderr)
        return 2
    _, body = W.read_page(args.page)
    claims, cited = parse(body)

    # CITE — resolution
    unresolved = sorted(s for s in cited if not (SOURCES / f"{s}.md").is_file())

    # CHECK A — verbatim in the cited source
    src_norm_cache: dict[str, str] = {}
    def snorm(stem: str) -> str:
        if stem not in src_norm_cache:
            p = TXT / f"{stem}.md"
            src_norm_cache[stem] = _norm(p.read_text(encoding="utf-8", errors="replace")) if p.is_file() else ""
        return src_norm_cache[stem]

    verbatim_issues = []
    for n, c in enumerate(claims):
        if not is_verbatim(c["quote"], snorm(c["stem"])):
            verbatim_issues.append({"id": n, "stem": c["stem"],
                                    "claim": c["claim"][:120], "quote": c["quote"][:160]})

    # CHECK B — per cited source, does it support the claims attributed to it?
    llm_flags = []
    if not args.no_llm and claims:
        if not os.environ.get("OPENAI_API_KEY"):
            print("! OPENAI_API_KEY not set", file=sys.stderr)
            return 2
        by_src: dict[str, list[dict]] = {}
        for n, c in enumerate(claims):
            by_src.setdefault(c["stem"], []).append({"id": n, "claim": c["claim"], "quote": c["quote"]})
        for stem, cl in by_src.items():
            p = TXT / f"{stem}.md"
            if not p.is_file():
                continue
            for v in _verify_source(cl, p.read_text(encoding="utf-8", errors="replace"), args.verifier_model):
                cid = v.get("id")
                ss, qs = v.get("source_supports"), v.get("quote_supports")
                if ss != "yes" or qs == "no":
                    c = claims[cid] if isinstance(cid, int) and 0 <= cid < len(claims) else {}
                    llm_flags.append({"id": cid, "stem": c.get("stem", stem),
                                      "claim": (c.get("claim", "") or "")[:120],
                                      "source_supports": ss, "quote_supports": qs, "note": v.get("note", "")})

    n_bad = len(unresolved) + len({i["id"] for i in verbatim_issues} | {f["id"] for f in llm_flags})
    status = "PASS" if n_bad == 0 else "FLAG"
    print(f"{status}  {args.page.stem}  · {len(claims)} anchored claims · {len(cited)} cites "
          f"({len(unresolved)} unresolved) · {len(verbatim_issues)} non-verbatim · {len(llm_flags)} unsupported")
    for u in unresolved:
        print(f"   ✗ [cite] [[{u}]] does not resolve to a source page")
    for i in verbatim_issues:
        print(f"   ✗ [verbatim] «{i['claim']}» → [[{i['stem']}]]\n       quote not in that source: \"{i['quote']}\"")
    for f in llm_flags:
        tag = ("source=" + str(f["source_supports"])) + (" quote≠claim" if f["quote_supports"] == "no" else "")
        print(f"   ✗ [{tag}] «{f['claim']}» → [[{f['stem']}]]  — {f['note']}")

    if args.json:
        args.json.write_text(json.dumps(
            {"page": args.page.stem, "status": status, "n_claims": len(claims), "n_cited": len(cited),
             "unresolved_cites": unresolved, "verbatim_issues": verbatim_issues, "llm_flags": llm_flags},
            indent=2), encoding="utf-8")
    return 1 if (args.strict and n_bad) else 0


if __name__ == "__main__":
    raise SystemExit(main())
