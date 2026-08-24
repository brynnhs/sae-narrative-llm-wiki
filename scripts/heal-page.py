#!/usr/bin/env python3
"""
heal-page.py — the HEAL executor (page-building step 4½, the generation half).

reconcile-page.py (the frozen classifier) decides which second-pass FLAGs are near-miss
anchors that CAN self-heal: a claim whose value IS in the source, but whose attached quote
doesn't carry it (source_supports∈{yes,partial} AND quote_supports=no — reconcile's HEAL/SPLIT).
This script executes that heal: for each such claim it asks a model to find a CONTIGUOUS
VERBATIM span from the raw source that contains the claim's value, and swaps it in —
  - **reanchor**: replace the insufficient quote with a better one;
  - **split**: when a bullet bundles ≥2 values no single span covers, partition the bullet into
    per-value bullets, each with its own contiguous quote (the claim TEXT is only partitioned,
    never invented);
  - **cannot**: when no single contiguous span supports the claim (it genuinely stitches
    non-adjacent sentences, exactly what the PI's audit flags) — leave the bullet UNCHANGED so it
    demotes to ESCALATE on re-verify. Honest non-heal, not a forced bad anchor.

Every proposed quote is validated **verbatim-in-source deterministically** (the assembler's
invariant, mirrored from verify-page CHECK A) BEFORE it is written; a quote that isn't verbatim
is rejected and the bullet left unchanged. Decorrelation is preserved by the caller: after this
writes, reconcile-page.py --heal re-runs verify-page.py (cross-family) on the result, so the
writer never grades its own re-anchor.

Selects flags itself from the page's verify JSON (validation/qa-data/verify/<stem>.json): heals
exactly the quote_supports=="no" AND source_supports∈{yes,partial} claims (never source=no —
those are ESCALATE, a source-fidelity problem no re-quote can fix).

Usage:
    python scripts/heal-page.py wiki/sources/<stem>.md [--dry-run] [--model claude-sonnet-4-6]
        [--verify-json validation/qa-data/verify/<stem>.json]
--dry-run prints the proposed changes (with a verbatim ✓/✗ per quote) and writes nothing.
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
VERIFY_DIR = REPO / "validation" / "qa-data" / "verify"

_USAGE = {"calls": 0, "input": 0, "output": 0, "cache_write": 0, "cache_read": 0}


def load_env() -> None:
    env = REPO / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _norm(s: str) -> str:
    """Verbatim-match normalize — mirror of verify-page._norm (strip tags + [..] marks, fold)."""
    s = re.sub(r"</?[a-zA-Z][^>]*>", " ", s)
    s = re.sub(r"\[[^\]]*\]", " ", s)
    s = W.ascii_fold(s).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_verbatim(quote: str, source_norm: str) -> bool:
    """A healed quote must be (a) SINGLE-LINE — the corpus anchor convention is one span per
    `> "…"` line; a multi-line quote (a table or display formula) breaks the parsers, so it is
    rejected and the claim escalates for adjudication — and (b) verbatim-in-source: its
    normalized core is a source substring (mirror of verify-page CHECK A, with a 12-word window
    to tolerate a stray edge token)."""
    if "\n" in quote.strip():
        return False
    # Reject raw HTML table markup: a JATS/HTML table row IS verbatim-in-source (normalization
    # strips tags) but is a garbled anchor — a value that lives in a table should ESCALATE for
    # adjudication, not be dumped as `<td colspan=…>` soup.
    if re.search(r"</?(td|tr|table|thead|tbody|th)[\s>]|(col|row)span=", quote, re.I):
        return False
    qn = _norm(quote)
    if len(qn) < 12:
        return False
    if qn in source_norm:
        return True
    words = qn.split()
    return any(" ".join(words[k:k + 12]) in source_norm
               for k in range(0, max(1, len(words) - 11)))


# ---- page parsing (mirror verify-page.parse_claims id order; also track line indices) --------
def parse_claims(body: str):
    lines = body.split("\n")
    claims = []
    section = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        h = re.match(r"^##\s+(.*\S)", line)
        if h:
            section = h.group(1).strip()
            i += 1
            continue
        m = re.match(r"^(?P<ind>\s*)-\s+(?P<text>.*\S)\s*$", line)
        if m and not line.lstrip().startswith("> "):
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            qidx = qind = None
            quote = ""
            if j < len(lines):
                qm = re.match(r'^(?P<qind>\s*)>\s*"?(?P<q>.*\S)\s*$', lines[j])
                if qm:
                    qidx, qind = j, qm.group("qind")
                    raw = re.sub(r'"\s*\([^)]*\)\s*$', "", qm.group("q")).rstrip('"').strip()
                    quote = raw
            claims.append({"id": len(claims), "section": section, "text": m.group("text"),
                           "quote": quote, "indent": m.group("ind"), "bullet_idx": i, "quote_idx": qidx,
                           "quote_indent": qind if qind is not None else m.group("ind") + "  "})
        i += 1
    return claims, lines


HEAL_SYS = """You re-anchor a claim on a verified research-paper wiki page. You are given the
RAW SOURCE TEXT of the paper, one CLAIM bullet, the QUOTE currently attached to it, and a
verifier NOTE explaining why the quote does not fully support the claim. The claim's fact IS in
the source; the quote just doesn't carry it.

Return ONE JSON object:
- {"action":"reanchor","quote":"<a SINGLE CONTIGUOUS span copied EXACTLY from the RAW SOURCE that
     contains the claim's value(s)>"}
- {"action":"split","bullets":[{"claim":"<one piece of the original claim>","quote":"<contiguous
     verbatim span for THAT piece>"}, ...]}   -- use when the claim bundles ≥2 values that no
     single contiguous span covers; partition the ORIGINAL claim's wording, do not add new facts.
- {"action":"cannot","reason":"<why no single contiguous source span supports the claim>"}   --
     use when the claim genuinely combines non-adjacent sentences; better an honest non-heal than
     a stitched or approximate quote.

HARD RULES:
- Every quote MUST be copied character-for-character from the RAW SOURCE TEXT — contiguous, no
  ellipsis, no stitching two spans, no paraphrase, no inserted words. If you cannot find such a
  span, use "cannot".
- Never change what the claim asserts. "split" only partitions the existing claim; "reanchor"
  leaves the claim text untouched.
Return ONLY the JSON object."""


def _heal_call(source: str, claim: str, quote: str, note: str, model: str) -> dict:
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    task = (f"CLAIM: {claim}\n\nCURRENT QUOTE (insufficient): \"{quote}\"\n\n"
            f"VERIFIER NOTE: {note}\n\nReturn the JSON now.")
    msg = client.messages.create(
        model=model, max_tokens=1500, temperature=0.0,
        system=[{"type": "text", "text": f"RAW SOURCE TEXT:\n\"\"\"\n{source}\n\"\"\"",
                 "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": HEAL_SYS}],
        messages=[{"role": "user", "content": task}])
    u = getattr(msg, "usage", None)
    if u:
        _USAGE["calls"] += 1
        _USAGE["input"] += getattr(u, "input_tokens", 0) or 0
        _USAGE["output"] += getattr(u, "output_tokens", 0) or 0
        _USAGE["cache_write"] += getattr(u, "cache_creation_input_tokens", 0) or 0
        _USAGE["cache_read"] += getattr(u, "cache_read_input_tokens", 0) or 0
    txt = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
    txt = re.sub(r"^```[a-z]*\n|\n```$", "", txt).strip()
    try:
        return json.loads(txt)
    except Exception:  # noqa: BLE001 — tolerate prose/trailing data: take the first complete object
        idx = txt.find("{")
        if idx >= 0:
            try:
                return json.JSONDecoder().raw_decode(txt[idx:])[0]
            except Exception:  # noqa: BLE001
                pass
        return {"action": "cannot", "reason": "unparseable model reply"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", type=Path)
    ap.add_argument("--verify-json", type=Path)
    ap.add_argument("--model", default="claude-sonnet-4-6")
    ap.add_argument("--dry-run", action="store_true", help="print proposed changes; write nothing")
    args = ap.parse_args()
    load_env()

    stem = args.page.stem
    vj = args.verify_json or VERIFY_DIR / f"{stem}.json"
    if not args.page.is_file() or not vj.is_file():
        print(f"! missing page or verify JSON for {stem}", file=sys.stderr)
        return 2
    verify = json.loads(vj.read_text(encoding="utf-8"))
    source = (TXT / f"{stem}.md").read_text(encoding="utf-8", errors="replace")
    source_norm = _norm(source)
    raw = args.page.read_text(encoding="utf-8")
    fmm = re.match(r"^(---\n.*?\n---\n)(.*)$", raw, re.S)   # keep frontmatter block verbatim
    fm_block, body = (fmm.group(1), fmm.group(2)) if fmm else ("", raw)
    claims, lines = parse_claims(body)

    # heal exactly reconcile's HEAL/SPLIT set: quote_supports=no AND source_supports in {yes,partial}
    targets = [f for f in verify.get("llm_flags", [])
               if f.get("quote_supports") == "no" and f.get("source_supports") in ("yes", "partial")]
    if not targets:
        print(f"{stem}: no HEAL/SPLIT flags — nothing to do")
        return 0

    by_id = {c["id"]: c for c in claims}
    edits = []          # (start_idx, end_idx_inclusive, new_lines) applied bottom-up
    healed = split = cannot = rejected = 0

    for f in targets:
        cid = f.get("id")
        c = by_id.get(cid)
        if not c:
            print(f"  · id {cid}: not on page — skip"); cannot += 1; continue
        res = _heal_call(source, c["text"], c["quote"], f.get("note", "") or "", args.model)
        act = res.get("action")
        ind, qind = c["indent"], c["quote_indent"]
        # lines to replace: bullet..quote if a quote exists, else just the bullet (we INSERT a quote)
        end = c["quote_idx"] if c["quote_idx"] is not None else c["bullet_idx"]
        head = lines[c["bullet_idx"]:c["quote_idx"]] if c["quote_idx"] is not None else [lines[c["bullet_idx"]]]
        anchored = "replace" if c["quote_idx"] is not None else "add-quote"

        if act == "reanchor":
            q = (res.get("quote") or "").strip().strip('"')
            ok = is_verbatim(q, source_norm)
            print(f"  · id {cid} REANCHOR ({anchored}) {'✓verbatim' if ok else '✗NOT-VERBATIM (rejected)'}")
            print(f"      claim: {c['text'][:90]}")
            print(f"      quote: \"{q[:104]}\"")
            if ok:
                edits.append((c["bullet_idx"], end, head + [f'{qind}> "{q}"'])); healed += 1
            else:
                rejected += 1
        elif act == "split":
            bs = res.get("bullets") or []
            quotes_ok = [is_verbatim((b.get("quote") or "").strip().strip('"'), source_norm) for b in bs]
            ok = len(bs) >= 2 and all(quotes_ok)
            print(f"  · id {cid} SPLIT into {len(bs)} {'✓all-verbatim' if ok else '✗(rejected)'}")
            for b, qok in zip(bs, quotes_ok):
                print(f"      - {(b.get('claim') or '')[:78]}  [{'✓' if qok else '✗'}]")
            if ok:
                block = []
                for b in bs:
                    block.append(f'{ind}- {b["claim"].strip()}')
                    block.append(f'{qind}> "{(b["quote"]).strip().strip(chr(34))}"')
                edits.append((c["bullet_idx"], end, block)); split += 1
            else:
                rejected += 1
        else:
            print(f"  · id {cid} CANNOT — {res.get('reason','')[:100]}  (left unchanged → escalate)")
            cannot += 1

    # apply bottom-up so earlier line indices stay valid
    if edits and not args.dry_run:
        for start, end, new_lines in sorted(edits, key=lambda e: e[0], reverse=True):
            lines[start:end + 1] = new_lines
        args.page.write_text(fm_block + "\n".join(lines), encoding="utf-8")

    tag = "DRY-RUN (no write)" if args.dry_run else "written"
    cost = ((_USAGE["input"] + _USAGE["cache_write"] * 1.25 + _USAGE["cache_read"] * 0.1) * 3
            + _USAGE["output"] * 15) / 1_000_000
    print(f"{stem}: {healed} reanchored · {split} split · {cannot} cannot · {rejected} rejected "
          f"({tag}) · {_USAGE['calls']} calls ~${cost:.3f}")
    print(f"USAGE calls={_USAGE['calls']} input={_USAGE['input']} output={_USAGE['output']} "
          f"cache_write={_USAGE['cache_write']} cache_read={_USAGE['cache_read']} cost={cost:.4f}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
