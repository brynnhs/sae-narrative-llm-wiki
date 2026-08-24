# Anchor self-check (assembler) + chunked decorrelated verifier — 29 June 2026

**Status:** adopted + implemented (2026-06-29). Both fixes are live in
`scripts/assemble-page.py` and `scripts/verify-page.py`; the 8-paper round-1 sample was
re-assembled + re-verified to validate them. **Document discipline:** snapshot; corrections
go in a dated **Addenda** section.
**Provenance:** the prior session (which built `verify-page.py`, tightened `assemble-page.py`,
and committed the first 8 sample source pages as `ff173a5`) died mid-loop without committing
its in-progress re-assembly. Resuming, Claude (Opus 4.8) ran the never-yet-exercised
decorrelated second pass (`verify-page.py` CHECK B) over those 8 pages for the first time,
which surfaced two systemic problems — one in the assembler, one in the verifier — both fixed
here. The PI chose "fix the pipeline, then re-run the sample" over hand-patching the 8 pages.

---

## 1. What CHECK B surfaced on the round-1 sample

First real run of the cross-family second pass over the 8 committed pages: **48 flagged
claims across all 8 pages** (1 deterministic verbatim failure + 47 LLM flags). Triaged by
reliability, two distinct causes:

### 1a. Assembler — systemic *near-miss anchoring* (the dominant, genuine defect)
The assembler attached quotes that are on the right topic but **do not contain the claim's
specific value** ("quote≠claim"), and in one case quoted PaperQA2's **synthesis prose** rather
than the source — that prose bracket-completes the source ("the use of multiple channels
creat[ing]…"), so it is not verbatim in the paper and failed CHECK A. Root cause, confirmed by
reading the Lin draft + source: the correct verbatim spans were available (in the candidates
and certainly in `raw/txt/`); the assembler simply chose poorly and was only ever shown the
draft, not the raw source. A prompt-only tightening (the prior session's uncommitted edit) did
**not** fix it — even the re-tightened prompt still produced a forbidden `"…" and "…"` splice
and value-lacking quotes.

### 1b. Verifier — unsound on long papers, and pedantic-but-correct on compound claims
- **Truncation:** `verify_llm` cut the source at 120k chars, so the verifier never saw the
  last ~16% of the 142k-char Wolpaw review — claims supported only in the tail were false-flagged.
- **Within-window under-recall:** even inside 120k, one whole-paper-in-one-prompt call judging
  ~24 claims missed values plainly present (e.g. flagged "10–25 bits/min" as `source=no` though
  it is verbatim in Wolpaw's abstract).
- **Compound-claim behaviour (not a bug):** many `source=no/partial` verdicts were the verifier
  correctly noticing that a *compound* bullet ("Current BCIs achieve only 10–25 bits/min,
  limiting applications to environmental control, yes/no questions…") bundles facts the attached
  quote only partly covers. That is a real assembler defect (over-bundling), not verifier noise —
  the initial instinct to dismiss these as false positives was wrong. **Reliable signals:
  CHECK A (deterministic) and `quote≠claim`; weigh `source=no/partial` as a split/re-anchor
  prompt, confirm against the source before deleting a claim.**

## 2. The fixes (implemented 2026-06-29)

### 2a. `assemble-page.py` — anchor to the raw source + a self-check/repair loop
- **Anchor from the raw source.** The assembler is now given `raw/txt/<stem>.md` alongside the
  draft and instructed that every quote must be copyable **verbatim from the raw source** (the
  draft's candidates only locate the region + carry the `(p. N)` locator). This kills the
  "quoted the paraphrased synthesis" failure class.
- **Deterministic near-miss detector + repair loop.** After generation, every anchored bullet
  is checked for (a) verbatim-in-source and (b) a load-bearing number in the claim that the
  quote lacks (numbers carrying a unit / `N=` / `%` / range / comma-list — **digits *or*
  spelled-out**, so "thirteen" satisfies "13"; bare numbers like citation marks, `O1/O2`,
  `10-20 system`, figure refs are ignored for precision). Flagged bullets + the raw source go
  back to the model to re-anchor / split / mark `<!--derived-->`, up to `--max-repairs` (default
  2). Residuals are printed and left for the floor — never silently shipped. Repair replies that
  open with a preamble are trimmed to the first heading rather than discarded.

### 2b. `verify-page.py` — chunked verification merged by best support
The whole-paper-in-one-prompt call is replaced by verification over **overlapping windows
(`--chunk-chars` default 50k, `--overlap` 5k) merged by BEST support** per claim: a claim is
supported if **any** window supports it (a window lacking the passage correctly returns "no" and
must not veto a window that found it). This removes the truncation blind spot and improves recall
(smaller windows are scanned more carefully), and — because merge only ever raises support — it
**cannot introduce false positives**, only remove false negatives.

## 3. Result — round-1 sample re-assembled + re-verified

Same 8 pages, rebuilt by the improved assembler and re-checked by the chunked verifier:

| Page | Before | After |
|---|---|---|
| 2001-Herrmann | 2 | ✅ PASS |
| 2002-MingCheng | 5 | 2 (minor) |
| 2002-Wolpaw | 10 | ✅ PASS |
| 2007-Friman | 8 | ✅ PASS |
| 2007-Lin | 11 (1 verbatim) | 2 (minor) |
| 2010-Vialatte | 5 | ✅ PASS¹ |
| 2010-Zhu | 5 | 1 (minor) |
| 2021-Zhang | 2 | 2 (minor) |
| **Total** | **48 flags, 1 verbatim** | **7 minor flags, 0 verbatim, 0 structural errors** |

¹ Vialatte's one residual was a CHECK A verbatim failure on a Fig. 1 panel-caption list
(fragmented across lines with `<sub>` tags + panel labels b, c1–c7 → no single contiguous
verbatim span). Per the hard rules it was hand-resolved to a `<!--derived-->` bullet anchored
to the list's lead-in sentence — legitimate adjudication of a floor-flagged page.

The remaining **7 minor flags** are near-miss / compound / mild-overstatement on defensible
claims (e.g. a frequency list written with an ellipsis; "8 channels per patch" implicit in the
quote; a compound "three tasks" bullet whose quote covers task 1). They are **not** polished
away: per `docs/page-building.md` §1, fidelity is *measured and reported*, not faked to zero —
this is the round-1 measured residual on a validation sample, and hand-polishing every page
would undercut the demonstration that the *automated* pipeline produces good pages.

## 4. Scope / what this does NOT change

- Search regime, intake ladder, paper-type templates, routing — untouched.
- The verifier model default stays `gpt-4.1-mini` (chunking, not a bigger model, fixed recall).
- The **reconciliation spec** (frozen rules for auto-resolving second-pass diffs) is still the
  remaining floor item — `verify-page.py` *reports*; the assembler self-heals the mechanical
  subset; the rest is read at QA / the sampled audit.

## 5. Files changed
- `scripts/assemble-page.py` — raw-source input; `find_near_misses` + `_value_numbers`
  (+ spelled-number map) + `assemble_body` repair loop; robust repair-output parsing;
  `--max-repairs`; prompt rules updated to "quote the raw source".
- `scripts/verify-page.py` — `_chunk_source` + `_verify_call` + merge-by-best `verify_llm`;
  `--chunk-chars`/`--overlap`; 120k truncation removed.
- `docs/page-building.md` — §3 (self-check loop), §4 (second-pass built + compound-claim
  caveat), §6 (built vs to-build), pipeline table.
- `wiki/sources/*.md` — 8 round-1 pages re-assembled; Vialatte panel-list bullet hand-resolved.

---

## Addenda

**2026-06-29 — PI review of the 7 residual flags.** The PI reviewed each residual and
adjudicated: #1 (MingCheng 55.69 bits/min) accept as-is; #2 (MingCheng "three tasks" bundle)
split into per-task anchored bullets; #3 (Lin frequency-list ellipsis) accept — the ellipsis
is in the original paper and faithfully implies the full odd-Hz sequence 27–43; #4 (Lin "8
channels per patch") re-anchored — the body text drops the parameter value ("we empirically
set the two parameters as and ."), so the method is anchored to its verbatim span and the value
8 to the verbatim Fig. 1 caption ("are signals from 8 EEG channels"), with a note that the body
omits it; #5 (Zhu historical dates) split into four separately-anchored facts (1996 / screens
since 1999 / LEDs since 2003 / pattern reversal since 2004); #6 (Zhang ELM) re-anchored — the
source *does* state it ("the ELM shows more promising classification capacity in the context of
SSVEP"), it was a near-miss anchor, not an unsupported claim; #7 (Zhang LED bit-rate + color)
split into three claims (LED bit rate; red/orange better SSVEP; green most user-friendly), each
anchored. After: **7 of 8 pages PASS; Lin retains 2 accepted residuals** (the faithful ellipsis
and the figure-sourced "8", whose `source=partial` reflects the body's omission that the bullet
itself discloses). Structural QA: 0 errors. The general lesson — several "source=no/partial"
flags were *near-miss anchors over true claims*, fixed by re-anchoring or splitting, not by
weakening the claim.

**2026-06-29 — Wave 2 (8 more papers) + a floor bug it surfaced.** Ran a second validation
wave (3 empirical incl. the 1988-Farwell P300 speller, 3 methods incl. 2015-Chen-PNAS, 2
narrative reviews incl. 2015-Norcia). The first pass showed 7 "verbatim failures" clustered on
the two stats-heavy papers (Allison, Nakanishi) — which turned out to be a **bug in the floor
itself**: CHECK A's `_norm` (and the assembler's mirror `_norm_match`) stripped HTML with
`<[^>]+>`, treating a mathematical `<` ("p < .01") plus any later `>` as a tag and **deleting
the whole span between them**, corrupting the normalized source → false "quote not verbatim"
failures, and making the assembler's repair loop chase phantoms. Fixed to strip only real tags
(`</?[a-zA-Z][^>]*>`; commit `07ae402`); the bug can only cause false *failures*, never false
*passes*, so prior pages stay valid. After re-assembling wave 2 with the fixed pipeline: **0
verbatim failures, 0 structural errors, 12 minor near-miss flags across ~241 claims** (Farwell
PASS; the rest 1–3 near-misses each, all minor numeric near-misses in Methods on
parameter-dense papers). Two hard defects were hand-resolved: a Farwell Table III "Mean"-row
stat (anchored to the table row + `derived` note) and a Nakanishi data-availability URL (the
source wraps it in a markdown link, so anchored to the verbatim prose fragment). Lesson:
**running the decorrelated floor surfaced a flaw in the floor** — exactly the value of a
deterministic CHECK A next to the LLM CHECK B. Two follow-ups noted, not yet done: (a) the
assembler self-check should also flag a Key-results bullet that carries a number but *no* quote
(qa.sh caught the Farwell one, the self-check didn't); (b) consider bumping `--max-repairs` for
parameter-dense methods papers, where most residual near-misses cluster.

**2026-06-29 — both follow-ups implemented + wave 3 (commit `4648062`).**
(a) `find_near_misses` now flags a Key-results bullet carrying a load-bearing number but no
quote and no `derived`/`no-anchor` marker, so it is repaired in-pipeline rather than only at
qa.sh; `parse_anchored_bullets` treats `no-anchor` as a suppressor alongside `derived`.
(b) The repair loop is adaptive: default `--max-repairs` 3 (was 2), it **returns the best
(fewest-residual) body seen** (repair is non-deterministic — a later pass can regress), and it
**stops early on no progress**. Validated on wave 3 (8 new papers — 3 dense methods incl. the
TRCA 2018-Nakanishi + filter-bank 2015-Chen-JNeuralEng + 2016-Wang benchmark, 3 empirical, 2
narrative reviews): **5/8 PASS — including all three dense methods papers — 0 verbatim
failures, 0 structural errors, 3 minor near-misses** (all `source=partial` defensible scope
calls). The early-stop fired on the stuck dense papers (kept best, didn't burn passes); the 3rd
pass let Hwang reach clean (6→2→1→0). Residual-rate trend across waves: **48→7→~2 (w1) ·
12 (w2) · 3 (w3)** — the floor bug fix + these two follow-ups drove the per-wave residual down
roughly an order of magnitude. Pipeline now validated across 24 source pages.

**2026-06-29 — scope-tightening pass (third hardening).** The 3 wave-3 residuals shared one
nature: *the claim asserts more than its single quote supports*. Two sub-types: (i) a
**qualitative over-claim** — a design label the source never states (Hwang asserted
"within-subjects"; zero occurrences in the source) — which the numeric detector is blind to;
(ii) **bundling** — several true facts on one bullet where the quote covers only the headline
value (Lee's N=54 bullet also asserting "25 females / 38 naive"; the support sits in a
demographics table / another sentence). Added `_scope_body` + `SCOPE_SYS`: after the
deterministic repair loop, one LLM self-audit pass trims or splits any bullet whose claim
exceeds its quote, never touching `derived`/`no-anchor` bullets, and **accepted only if it does
not worsen the deterministic count** (guards against over-trim / numeric regressions).
On-by-default (`--no-scope-pass` to disable). Re-running wave 3 with it: **Hwang's qualitative
over-claim fixed (now PASS, label removed), all 5 already-clean pages stayed PASS (no
over-trim), 0 structural errors.** It does NOT eliminate the **bundling** sub-type, by design:
the verifier confirms those facts are source-supported (`source=yes/partial`), so the pass
keeps them rather than drop true content — the residual is a true-but-not-every-sub-value-
anchored claim, the lowest-severity kind. Verdict: the qualitative-over-claim subtype is now
caught automatically; the bundling subtype is partly irreducible without either dropping true
facts or over-splitting, and is left as honest measured residual.

**2026-06-30 — `assemble-batch.py` + the deterministic anchor-floor safety net.** Built a
resumable batch wrapper (assemble → verify → per-paper residual counts to
`validation/qa-data/assemble-results.csv`) and ran a first **20-paper chunk** to validate at
scale before committing to the full run. The chunk surfaced a cluster the per-paper waves had
mostly hidden: **5/21 pages with a verbatim failure**, all of the same nature — content with
*no contiguous prose span* (a figure-ref + degree-as-`"` (Sutter); a list restructured into
parentheticals (Parini); a reformatted formula (Bin); table cells spliced with `…` (Diez); a
reworded sentence (Guo)). In each, repair+scope couldn't produce a verbatim span and the page
shipped the non-verbatim quote. Fix — `enforce_anchor_floor`, a final DETERMINISTIC pass that
guarantees both automated gates: (a) any quote still failing CHECK A is removed and the bullet
marked derived (a non-verbatim "quote" must never ship); (b) any `## Key results` bullet with a
load-bearing number but no quote/marker is marked derived (else qa.sh rejects it — caught a
Parini per-time-window error the self-check's repair had left bare). The value is preserved and
disclosed; CHECK B + the sampled audit stay the content backstop. It's surgical — applied to all
45 existing pages it touched only the 5 non-verbatim quotes + 3 genuinely-unanchored table
stats (per-subject ITRs, amplitude ± SD), no-op on the other 40. After: **0 verbatim failures,
0 structural errors** across the chunk (13 PASS / 8 FLAG / 16 soft near-misses). The safety net
now runs at the end of every assembly, so the hard CHECK-A/qa.sh failure classes can no longer
ship — only soft (bundling / source-partial) near-misses remain as measured residual.
