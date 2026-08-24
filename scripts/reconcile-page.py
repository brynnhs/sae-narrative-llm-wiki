#!/usr/bin/env python3
"""
reconcile-page.py — the FROZEN reconciliation procedure for second-pass diffs (step 4½).

Between verify-page.py (step 4, which *reports* FLAGs) and adjudication (step 5) sits
one gap the pipeline named as "to build": a precise, frozen rule that resolves each second-pass
FLAG *without a per-page human decision* — so a flagged page either self-heals or escalates on
objective signals, not anyone's importance judgment. This is that rule, and its classifier.

    verify-page.py  →  reconcile-page.py  →  { auto-close | heal work-order | adjudicator escalation }

It is DETERMINISTIC and LLM-FREE: it reads verify-page's JSON only and classifies. The decision
layer must be frozen and reproducible; only the HEAL *executor* (re-anchoring, a generation step)
needs a model, and that is a separate, spec'd follow-on (see "HEAL executor" below and the design
note). Running this never mutates a page unless you pass --write-status.

──────────────────────────────────────────────────────────────────────────────────────────────
THE FROZEN POLICY (design-notes/2026-07-01-reconciliation-spec.md has the rationale + evidence)
──────────────────────────────────────────────────────────────────────────────────────────────
verify-page emits, per flagged claim, two signals plus a note:
  source_supports ∈ {yes, partial, no}  — does the RAW SOURCE support the claim's specific value?
  quote_supports  ∈ {yes, no, na}        — does the ATTACHED QUOTE contain that value? (na = derived,
                                            no quote). A claim is FLAGGED iff ss≠yes OR qs==no.
and CHECK A (deterministic) emits verbatim_issues: a quote whose core is not in the source at all.

Each flag maps to exactly one ACTION. The map is frozen; the ONLY reliable signals are CHECK A and
`quote_supports` — `source_supports=partial/no` is weighed, never acted on blindly, because the
cross-family verifier over-reports `partial/no` on COMPOUND claims (several facts, one quote) and
cannot adjudicate a NEGATIVE (an absence claim). Hence the two guards below.

  CHECK A verbatim-issue (any)            → ESCALATE   fabricated/garbled/stitched quote; never auto-heal
  derived (qs=na) + absence-phrasing      → KEEP       verifier can't validate a negative; absence≠inference
                                                        guard already governs it (§CLAUDE.md prior)
  derived (qs=na), positive, ss≠no        → KEEP       synthesis bullet the source doesn't contradict
  derived (qs=na), positive, ss=no        → ESCALATE   a synthesis claim the source CONTRADICTS (real error)
  quote_supports=yes  (so ss=partial)     → KEEP       quote DOES contain the value; ss=partial is the
                                                        compound-claim artifact (calibration caveat, §4)
  ss=no  (quote present)                  → ESCALATE   value not in source AND not in quote → wrong/unsupported
  ss=yes, qs=no, ≥2 distinct values       → SPLIT      bundle: value is in the source, quote covers only part;
                                                        split into per-value bullets, re-anchor each
  ss=yes, qs=no, single value             → HEAL       near-miss anchor: value in source, re-anchor the quote
  ss=partial, qs=no                       → HEAL       re-anchor to the passage that carries the value

PAGE VERDICT = the join over its flags:
  PASS         no flags (verify-page said PASS)
  RECONCILED   every flag is KEEP           → auto-close (benign; record the reason, no page change)
  HEAL         some HEAL/SPLIT, no ESCALATE → self-heal work-order (re-anchor; then re-verify)
  ESCALATE     any ESCALATE (incl. CHECK A) → adversarial adjudicator (step 5)

WHY KEEP is safe and ESCALATE is conservative: KEEP fires only when the QUOTE already supports the
claim (qs=yes) or the flag is an unadjudicable/uncontradicted negative — never on a source=no. Every
"the source may be wrong" case (ss=no on a positive claim, or a non-verbatim quote) is adjudicated.
The policy's job is to remove the BENIGN majority from the adjudication queue, not to overrule the source.

HEAL executor (`--heal`, implemented in heal-page.py): for each HEAL/SPLIT work-order, a model finds
a CONTIGUOUS VERBATIM source span containing the claim's value and swaps it in (SPLIT first fans a
bundle into per-value bullets; an unanchored bullet gets a quote inserted). Every proposed quote is
validated verbatim-in-source before it is written; a claim with no contiguous span is left unchanged.
`--heal` then re-runs verify-page on the whole page (cross-family) and re-reconciles — so a genuinely
un-healable near-miss comes back and demotes to ESCALATE, and the writer never grades its own
re-anchor (decorrelation preserved).

Usage:
    python scripts/reconcile-page.py --all                 # every verify/*.json → report
    python scripts/reconcile-page.py wiki/sources/<stem>.md
    python scripts/reconcile-page.py validation/qa-data/verify/<stem>.json
        [--verify-dir DIR] [--csv OUT.csv] [--json OUT.json]
        [--write-status]     # set `reconciliation:` frontmatter on RECONCILED (all-KEEP) pages
        [--heal]             # run the HEAL executor (heal-page.py) on every HEAL page, re-verify,
                             # re-reconcile; needs the anthropic+openai env
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SOURCES = REPO / "wiki" / "sources"
VERIFY_DIR = REPO / "validation" / "qa-data" / "verify"

# An absence/negative assertion the cross-family verifier cannot adjudicate (it can't positively
# support a "not reported"). Kept deliberately broad; a false KEEP here only means a true absence
# claim stays on the page — the sampled fidelity audit is the backstop for those.
ABSENCE_RE = re.compile(
    r"\b(not\s+(reported|mentioned|described|specified|stated|provided|available|reproduc\w*)"
    r"|no\s+\w+[^.]*\b(is|are|was|were|reported|described|provided|specified|available)"
    r"|neither\b|is\s+not\s+report|are\s+not\s+report|absent\b|unavailable\b|"
    r"not\s+made\s+explicit|no\s+formal\b)", re.I)

# Frozen action + page-verdict vocab
KEEP, HEAL, SPLIT, ESCALATE = "KEEP", "HEAL", "SPLIT", "ESCALATE"


def classify_flag(source_supports: str, quote_supports: str, claim_text: str) -> str:
    """Map one verify-page llm_flag to its frozen action. See the module docstring for the table.
    (CHECK A verbatim issues are handled at the page level, not here — they always ESCALATE.)"""
    derived = quote_supports == "na"           # no quote attached → derived/synthesis bullet
    if derived:
        if ABSENCE_RE.search(claim_text):
            return KEEP                        # can't adjudicate a negative; absence≠inference guard
        return ESCALATE if source_supports == "no" else KEEP
    if source_supports == "no":
        return ESCALATE                        # value in neither source nor quote → wrong/unsupported
    if quote_supports == "yes":
        return KEEP                            # quote contains the value; ss=partial is the artifact
    # quote_supports == "no": value is (yes) or arguably (partial) in the source, just not the quote
    if source_supports == "yes":
        distinct = {n for n in re.findall(r"\d[\d.,]*", claim_text)}
        return SPLIT if len(distinct) >= 2 else HEAL
    return HEAL                                # ss=partial, qs=no → re-anchor


def reconcile(verify: dict) -> dict:
    """Apply the frozen policy to one verify-page result → page verdict + per-flag actions."""
    verbatim = verify.get("verbatim_issues", []) or []
    llm_flags = verify.get("llm_flags", []) or []
    flag_actions = []
    for f in llm_flags:
        act = classify_flag(f.get("source_supports", ""), f.get("quote_supports", ""),
                            f.get("claim", "") or "")
        flag_actions.append({**{k: f.get(k) for k in
                                ("id", "section", "claim", "source_supports", "quote_supports", "note")},
                             "action": act})

    # CHECK A always escalates; then join over CHECK B actions.
    acts = [fa["action"] for fa in flag_actions]
    if verbatim:
        verdict = "ESCALATE"
    elif not acts:
        verdict = "PASS"
    elif any(a == ESCALATE for a in acts):
        verdict = "ESCALATE"
    elif all(a == KEEP for a in acts):
        verdict = "RECONCILED"
    else:
        verdict = "HEAL"
    return {"stem": verify.get("stem", ""), "verify_status": verify.get("status", ""),
            "verdict": verdict, "n_claims": verify.get("n_claims", 0),
            "n_verbatim": len(verbatim), "flags": flag_actions,
            "counts": {a: sum(x == a for x in acts) for a in (KEEP, HEAL, SPLIT, ESCALATE)}}


def _load_verify_for(arg: str, verify_dir: Path) -> dict | None:
    """Accept a page path, a stem, or a verify JSON path → the parsed verify JSON."""
    p = Path(arg)
    if p.suffix == ".json" and p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    stem = p.stem if p.suffix else arg
    j = verify_dir / f"{stem}.json"
    if not j.is_file():
        print(f"! no verify JSON for {stem} ({j})", file=sys.stderr)
        return None
    return json.loads(j.read_text(encoding="utf-8"))


def _write_status(stem: str, verdict: str, reason: str) -> str:
    """Stamp a floor-passed page's frontmatter (idempotent). Only ever touches PASS/all-KEEP
    pages — HEAL/ESCALATE pages must not be auto-stamped as resolved.

    Returns WHAT ACTUALLY HAPPENED, not merely whether a file was touched:
      "promoted"      — `verification: second-pass` + `verified_by:` written. The real outcome.
      "recorded-only" — a `reconciliation:` line was written but the ladder was NOT promoted,
                        because the verify record names no verifier (see _verifier_provenance).
                        This is the dangerous case: a file changed, so a boolean return read as
                        success, while the thing that matters silently did not happen.
      "no-page"       — no such source page, or it has no frontmatter block.
    The caller turns these into a non-zero exit rather than a cheerful log line."""
    page = SOURCES / f"{stem}.md"
    if not page.is_file():
        return "no-page"
    text = page.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return "no-page"
    fm = m.group(1)
    line = f"reconciliation: {verdict.lower()} — {reason}"
    if "reconciliation:" in fm:
        fm2 = re.sub(r"reconciliation:.*", line, fm)
    else:
        fm2 = fm + "\n" + line

    # Promote the page up the verification ladder and record WHO verified it.
    # Only reached for all-KEEP pages (the caller guards this), so the floor has
    # genuinely passed. Without this the floor runs but never attests — which is
    # how one wiki built from this template ended up with 82 floor-passed pages all still reading
    # `verification: none`. wiki-stats.py enforces the pairing: a `second-pass`
    # claim with an empty `verified_by`, or a verifier sharing a vendor with
    # `ingested_by`, is an error.
    vinfo = _verifier_provenance(stem)
    if vinfo:
        for key, val in (("verification", "second-pass"), ("verified_by", vinfo)):
            kline = f"{key}: {val}" if key == "verification" else f'{key}: "{val}"'
            if re.search(rf"^{key}:.*$", fm2, re.M):
                fm2 = re.sub(rf"^{key}:.*$", kline, fm2, count=1, flags=re.M)
            else:
                fm2 = fm2 + "\n" + kline

    page.write_text(f"---\n{fm2}\n---\n" + text[m.end():], encoding="utf-8")
    return "promoted" if vinfo else "recorded-only"


def _demote(stem: str, verdict: str) -> bool:
    """Strip a stale ladder stamp from a page the floor no longer vouches for.

    Returns True only if something was actually removed, so the caller can report it. The
    page is reset to `verification: none` with an empty `verified_by:` — never to a lower
    non-zero rung, because there is no evidence for any rung once the current run flagged
    it. The `reconciliation:` line records why, so the demotion is not silent either."""
    page = SOURCES / f"{stem}.md"
    if not page.is_file():
        return False
    text = page.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return False
    fm = m.group(1)
    if re.search(r"^verification:\s*(none|\s*$)", fm, re.M) or "verification:" not in fm:
        return False                      # already unstamped — nothing to take back
    fm2 = re.sub(r"^verification:.*$", "verification: none", fm, count=1, flags=re.M)
    fm2 = re.sub(r"^verified_by:.*$", 'verified_by: ""', fm2, count=1, flags=re.M)
    line = (f"reconciliation: demoted — re-verification returned {verdict}; the previous "
            f"second-pass stamp no longer applies")
    if "reconciliation:" in fm2:
        fm2 = re.sub(r"reconciliation:.*", line, fm2)
    else:
        fm2 = fm2 + "\n" + line
    page.write_text(f"---\n{fm2}\n---\n" + text[m.end():], encoding="utf-8")
    return True


def _verifier_provenance(stem: str) -> str:
    """'<model> <YYYY-MM-DD>' for the page's second pass, read from its verify JSON.
    Returns '' when the JSON predates provenance recording or was deterministic-only —
    better to leave `verified_by` empty (and let wiki-stats.py complain) than to
    assert a verifier we cannot name."""
    jp = VERIFY_DIR / f"{stem}.json"
    if not jp.is_file():
        return ""
    try:
        d = json.loads(jp.read_text(encoding="utf-8"))
    except Exception:
        return ""
    model = str(d.get("verifier_model", "") or "").strip()
    date = str(d.get("verified_date", "") or "").strip()
    if not model or not date or d.get("verifier_provider") in ("none", None):
        return ""
    return f"{model} {date}"


def _heal_and_reverify(stem: str, verify_dir: Path, model: str) -> tuple[dict | None, str]:
    """Run the HEAL executor on one page, re-verify it (cross-family, overwriting its verify JSON
    so decorrelation is preserved), and return the fresh verify dict + heal-page's summary line."""
    page = SOURCES / f"{stem}.md"
    heal = subprocess.run([sys.executable, str(HERE / "heal-page.py"), str(page), "--model", model],
                          capture_output=True, text=True)
    summary = next((ln for ln in reversed((heal.stdout or "").splitlines())
                    if "reanchored" in ln or "cannot" in ln), "").strip()
    vj = verify_dir / f"{stem}.json"
    subprocess.run([sys.executable, str(HERE / "verify-page.py"), str(page), "--json", str(vj)],
                   capture_output=True, text=True)
    try:
        return json.loads(vj.read_text(encoding="utf-8")), summary
    except Exception:  # noqa: BLE001
        return None, summary + " [re-verify failed]"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="*", help="page paths, stems, or verify JSON paths")
    ap.add_argument("--all", action="store_true", help="reconcile every verify/*.json")
    ap.add_argument("--verify-dir", type=Path, default=VERIFY_DIR)
    ap.add_argument("--csv", type=Path, help="write one row per page")
    ap.add_argument("--json", type=Path, help="write the full reconciliation result")
    ap.add_argument("--write-status", action="store_true",
                    help="stamp `reconciliation:` frontmatter on RECONCILED (all-KEEP) pages")
    ap.add_argument("--heal", action="store_true",
                    help="run the HEAL executor on every HEAL-verdict page (re-anchor via heal-page.py), "
                         "re-verify, and re-reconcile; needs the anthropic+openai env")
    ap.add_argument("--model", default="claude-sonnet-4-6", help="model for the HEAL executor")
    args = ap.parse_args()

    if args.all:
        verifies = [json.loads(Path(p).read_text(encoding="utf-8"))
                    for p in sorted(glob.glob(str(args.verify_dir / "*.json")))]
    elif args.targets:
        verifies = [v for v in (_load_verify_for(t, args.verify_dir) for t in args.targets) if v]
    else:
        ap.error("give targets or --all")

    results = [reconcile(v) for v in verifies]
    order = {"ESCALATE": 0, "HEAL": 1, "RECONCILED": 2, "PASS": 3}
    results.sort(key=lambda r: (order.get(r["verdict"], 9), r["stem"]))

    if args.heal:
        heal_pages = [r for r in results if r["verdict"] == "HEAL"]
        print(f"=== HEAL executor: re-anchoring {len(heal_pages)} HEAL page(s), then re-verifying ===")
        for r in heal_pages:
            newv, summary = _heal_and_reverify(r["stem"], args.verify_dir, args.model)
            if newv is None:
                print(f"  {r['stem']}: {summary or 'error'} — left HEAL"); continue
            before = r["verdict"]
            r.clear(); r.update(reconcile(newv))
            arrow = "✓ cleared" if r["verdict"] in ("PASS", "RECONCILED") else \
                    ("still HEAL" if r["verdict"] == "HEAL" else "→ ESCALATE")
            print(f"  {r['stem']}: {before} → {r['verdict']} ({arrow})   {summary}")
        results.sort(key=lambda r: (order.get(r["verdict"], 9), r["stem"]))
        print("=== post-heal reconciliation ===")

    tally = {"PASS": 0, "RECONCILED": 0, "HEAL": 0, "ESCALATE": 0}
    for r in results:
        tally[r["verdict"]] = tally.get(r["verdict"], 0) + 1
        if r["verdict"] == "PASS":
            continue
        c = r["counts"]
        badge = {"RECONCILED": "✓ auto-close", "HEAL": "→ re-anchor", "ESCALATE": "✗ ADJUDICATE"}[r["verdict"]]
        extra = f"  A={r['n_verbatim']}" if r["n_verbatim"] else ""
        print(f"{badge:14} {r['stem']:46} "
              f"KEEP={c[KEEP]} HEAL={c[HEAL]} SPLIT={c[SPLIT]} ESC={c[ESCALATE]}{extra}")
        if r["verdict"] in ("HEAL", "ESCALATE"):
            for fa in r["flags"]:
                if fa["action"] in (HEAL, SPLIT, ESCALATE):
                    print(f"     {fa['action']:9} [{fa['source_supports']}/{fa['quote_supports']}] "
                          f"{(fa['claim'] or '')[:78]}  — {(fa.get('note') or '')[:90]}")

    print(f"\n{len(results)} pages · PASS {tally['PASS']} · RECONCILED {tally['RECONCILED']} "
          f"(auto-close) · HEAL {tally['HEAL']} (re-anchor) · ESCALATE {tally['ESCALATE']} (adjudicate)")

    exit_code = 0
    outcomes: dict[str, list[str]] = {"promoted": [], "recorded-only": [], "no-page": [],
                                      "demoted": []}
    if args.write_status:
        for r in results:
            # PASS and RECONCILED both mean "the floor is satisfied" and both earn
            # `verification: second-pass`. Upstream only stamped RECONCILED, so a page
            # that passed CLEANLY — the common case — was never recorded as verified at
            # all; that is why one wiki built from this template showed 82 floor-passed pages still sitting
            # at `verification: none`. HEAL/ESCALATE are still never stamped.
            if r["verdict"] == "PASS":
                outcomes[_write_status(r["stem"], "pass", "clean second pass, no flags")].append(r["stem"])
            elif r["verdict"] == "RECONCILED":
                reason = "; ".join(sorted({(fa.get("note") or "compound/derived near-miss")[:60]
                                           for fa in r["flags"]})) or "benign near-miss"
                outcomes[_write_status(r["stem"], "reconciled", reason)].append(r["stem"])
            else:
                # HEAL / ESCALATE: the floor does NOT vouch for this page right now. If it
                # carries a stamp from an earlier run, that stamp is stale and must come
                # off — otherwise the ladder ratchets up but never down, and editing a
                # verified page silently preserves an attestation that no longer holds.
                # Found on a downstream wiki's first real ingest: a page was verified, edited,
                # re-verified to HEAL, and kept reading `second-pass` throughout.
                if _demote(r["stem"], r["verdict"]):
                    outcomes["demoted"].append(r["stem"])

        eligible = tally["PASS"] + tally["RECONCILED"]
        print(f"stamped verification: second-pass on {len(outcomes['promoted'])} "
              f"of {eligible} floor-passed page(s)")
        for stem in outcomes["recorded-only"]:
            print(f"   ! {stem} — NOT promoted: its verify record names no verifier "
                  f"(pre-provenance or --no-llm). Re-run the floor for this page.")
        for stem in outcomes["no-page"]:
            print(f"   ! {stem} — NOT stamped: no source page / no frontmatter block.")
        for stem in outcomes["demoted"]:
            print(f"   ↓ {stem} — DEMOTED to verification: none; it was stamped, but the "
                  f"floor no longer passes it.")
        # A write-back that writes nothing is the failure mode this whole pipeline was
        # bitten by: `stamped ... on 0 page(s)`, exit 0, nobody notices for a month.
        # Silence is not success — if there was work to do and none got done, say so.
        if eligible and not outcomes["promoted"]:
            print(f"\n! --write-status promoted NOTHING despite {eligible} floor-passed "
                  f"page(s). Nothing was recorded as verified. This is an error, not a "
                  f"no-op.", file=sys.stderr)
            exit_code = 1

    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["stem", "verdict", "n_claims", "n_verbatim", "keep", "heal", "split", "escalate"])
            for r in results:
                c = r["counts"]
                w.writerow([r["stem"], r["verdict"], r["n_claims"], r["n_verbatim"],
                            c[KEEP], c[HEAL], c[SPLIT], c[ESCALATE]])
    if args.json:
        args.json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
