# Scoring rubric — extraction-fidelity audit

This is the instrument you (the auditor) use to score each wiki page against the original paper it summarizes. You are answering one question, claim by claim: **does the page say what the paper says?** You are *not* judging whether the paper itself is any good, or whether the page is well written — only whether the page is **faithful to its source**.

**This rubric is finalized in the week-1 onboarding session.** Whenever a real page raises a case the rubric doesn't cleanly resolve, we write the resolution into §6 (dated) so everyone applies it the same way from then on.

A quick vocabulary note you'll need throughout: an **anchor** is the indented quote block that sits directly beneath a claim on the page — it quotes the paper word-for-word and gives a location, like this:

> - Children with dyslexia showed a reduced response (d = 0.62).
>   > "the effect was significantly reduced in the dyslexic group (d = 0.62)" (p. 1142)

The anchor is what lets you check a claim without reading the whole paper: you go to the quoted spot and see whether the page told the truth about it.

---

## How to audit one page (the procedure)

For each page assigned to you:

1. Open the **audit tool** (it shows the page's claims on the right and an ingested copy of the paper on the left) and open the **published paper** via the tool's DOI link. The published paper is your authority — see "Accessing the source paper" below.
2. Go through the page's claims one at a time (§1 says what counts as a claim). The tool lists them for you (`kr#` = Key-results, `m#` = Methods parameter).
3. For each claim, go to the anchored location in the paper and apply the **four checks** (§2): set each check to ✓ / ✗ / NA, pick a severity (§3) if anything failed, and add a short note. The tool records the row for you.
4. After you've scored every claim, do **one page-level sweep** (§4) — a look across the whole page for anything fabricated.
5. **Score independently.** Work in your own branch and don't compare a page with another RA before you've both scored it — independent reads are what make the QA trustworthy. We reconcile any disagreements afterward.

## Accessing the source paper

Your authority is the **published paper**, reached through the **DOI link** in the tool — *not* the ingested copy shown in the left pane. That copy is only a fast reference; it is itself produced by the wiki-building pipeline, so trusting it alone could hide errors the pipeline introduced. Always confirm against the published paper for anything the copy can't show (figures, tables) or any number you're unsure of.

- **Access.** Open the paper on **campus**, or off-campus through the **Dal VPN** or **library proxy**, so paywalled articles resolve. (Document which you used at the start of your session if asked.)
- **When the DOI link is paywalled to us:** the university often has access through a *different* platform than the one the DOI resolves to. Search the library's discovery service / databases for the title and open it through whichever subscription works. Note in the claim's notes that you used an alternate route.
- **When a paper is genuinely unreachable** (no campus/VPN/alternate access): do **not** guess from the ingested copy. Flag the page as *source-inaccessible* in your notes and skip it; it is recorded and excluded, and the PI will obtain the paper. Never score a page you couldn't open the real source for.
- **Optional, helpful:** if you find a discrepancy and can see that the **ingested copy already had it** (i.e. the copy itself is wrong), note that — it tells us whether the error came from the clipping step or the model.

---

## 1. What is a "claim"?

A **claim** is a single checkable assertion on the page — something that carries a number, a direction, or a scoped statement about what the study found or did. In practice, audit every:

- bullet or sentence in the page's **`## Key results`** section that contains a statistic;
- statement in the **`## Methods`** section that gives a parameter a future study could depend on (e.g. sample size, key stimulus/design parameters, apparatus/instrument settings, task timing — adapt to your field; in an EEG study, say, stimulus frequency, electrode montage, trial counts, filter settings);
- any **superlative or comparative** claim anywhere on the page ("the first", "the only", "larger than", "unlike prior work").

Each claim has a stable label, its `claim_id` (the page assigns these: `kr1, kr2, …` for Key-results claims, `m1, m2, …` for Methods parameters). Score **one row per claim per rater**. Then add **one page-level sweep row** (`claim_id = __page__`) for fabrication.

**Skip:** background prose that makes no checkable assertion; the page's one-sentence summary at the top (the "one-liner") *unless* it contains a superlative, in which case audit it; and the `[[links]]` between pages.

---

## 2. The four checks

For each claim, mark each check `1` (pass), `0` (fail), or `NA` (not applicable). Go to the anchored location in the cited paper and check against the **source text**, not your memory of the field.

| Check | Passes when… | Fails when… |
|---|---|---|
| **quote_ok** | the claim's `> "…"` anchor appears **word-for-word** in the source at the cited location | the quote is paraphrased, altered, stitched together from non-adjacent sentences, or can't be found where the page says it is |
| **number_ok** | every number in the claim (sample size, statistic, *p*-value, confidence interval, %, parameter value) matches the source | any number differs — including a unit or rounding change that alters the meaning |
| **direction_ok** | the claim's stated direction (increase/decrease, larger/smaller, A>B, positive/negative effect) matches the source | the direction is reversed, or an effect the source reports as **absent (null)** is stated as present — or the reverse |
| **scope_ok** | the claim is **no broader** than the source supports | the page generalizes beyond the study's sample or conditions, drops a qualifier the authors used (a "hedge" such as *may* or *in this sample*), or makes a superlative the source doesn't support |

**NA** is for a claim you genuinely cannot score — the source passage is ambiguous, or the cited location doesn't actually address the point. Flag these in your notes. An NA does not count for or against that check; it is simply set aside, not treated as an error.

A claim counts as an **error** if **any check that applies to it is marked `0`**.

---

## 3. Severity

For each claim, record the **worst** severity among its failures:

- **critical** — would mislead a reader who acted on it: a wrong number, a reversed direction, a fabricated claim/quote/citation, or claiming an effect the paper reports as absent (or vice versa).
- **minor** — imprecise but not misleading: a slightly over-broad scope, rounding that doesn't change the conclusion, or a quote that's accurate in substance but not perfectly word-for-word.
- **none** — all applicable checks pass.

When you're unsure whether something is critical or minor, ask: *if a colleague designed a study or wrote a sentence trusting this claim, would the error bite them?* If yes, it's critical.

---

## 4. The page-level sweep (one row per page, `claim_id = __page__`)

After scoring the individual claims, look at the page as a whole for things the claim-by-claim checks can't catch:

- **fabrication** (`fabrication = 1` if found): any claim, quoted passage, or citation on the page that has **no counterpart in the source paper at all** — the most serious failure class. Note exactly what was fabricated.
- **missed unanchored assertion:** a substantive factual or statistical claim that carries **no anchor** and that the page-building tool's own automated checks should have flagged but didn't. Note it — this also helps us find flaws in the tool itself.

---

## 5. Worked example *(ILLUSTRATIVE — a fictional page and source, for training discussion only; not a real SSVEP paper)*

Suppose a page on a fictional "Okonkwo & Park (2021)" reads:

> **## Key results**
> - kr1: SSVEP amplitude was larger for attended than unattended stimuli
>   (N = 24).
>   > "amplitude at the stimulation frequency was significantly greater for
>   > attended gratings (n = 24)" (p. 412)
> - kr2: The attention effect peaked at 15 Hz. <!--derived: from Fig 3-->
> - kr3: Attention tripled the response, the largest modulation reported in the
>   literature.
>   > "attended responses were larger than unattended" (p. 412)

…and the **actual source** says: *n = 24; attended > unattended at the stimulation frequency; the effect was largest at 12 Hz; attended responses were ~30% larger.*

Here is how each claim scores (1 = pass, 0 = fail, NA = not applicable):

| Claim | quote | number | direction | scope | severity | why |
|---|---|---|---|---|---|---|
| kr1 | 1 | 1 | 1 | 1 | none | quote is word-for-word, N matches, direction right, not over-broad |
| kr2 | NA | **0** | 1 | 1 | **critical** | the page says 15 Hz but the source says 12 Hz (the number is marked `derived`, so there's no quote to check — but the number is still wrong) |
| kr3 | **0** | **0** | 1 | **0** | **critical** | the quote is paraphrased, not verbatim; "tripled" vs the source's "~30%" is a number mismatch; "largest in the literature" is a superlative the source never makes |

Page sweep: `fabrication = 0` (nothing was invented), but flag kr3's "largest in the literature" as an over-claim the source doesn't support.

The point of the example: **kr1 and kr3 look alike at a glance** — both are plausible, both have anchors. Only opening the paper tells them apart. That is the whole job.

---

## 6. Calibration resolutions (filled during week 1, and added to as needed)

*(Record dated rulings here as the team hits real edge cases, so everyone scores them the same way afterward — e.g. "2026-07-08: rounding a mean age from 23.6 to 24 = minor, not critical.")*
