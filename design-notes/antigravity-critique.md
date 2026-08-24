# Critique of academic-llm-wiki (v0.3.0)

This document provides an independent critique of the **academic-llm-wiki** project, specifically focusing on the validation protocol (`validation/protocol.md`), the scoring rubric (`validation/rubric.md`), and the python scripts designed to enforce QA and analyze the results.

---

## 1. Protocol Critique & Aims Achievement

The validation phase protocol ([protocol.md](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/protocol.md)) is exceptionally rigorous, well-designed, and borrows best practices from evidence-synthesis evaluations (aligning with the RAISE guidelines). Specifically, the randomized A/B design (Arm V vs. Arm U), the double-blind coding structure (RAs blind to arms and each other), the calibration/onboarding step, and the inclusion of selection-bias tracking (Module B) are excellent safeguards.

However, several methodological issues could affect how well the protocol achieves its stated aims:

### A. Statistical Power and Base Rate Constraints
As noted in §3.4 of the protocol, the experiment's power is highly dependent on the true base error rate. If the default ingest pipeline (Arm U) is already highly accurate (e.g., < 5% error rate), a sample of 50–60 papers (~500–1200 claims) will be severely underpowered to detect a halving of that error rate. 
* **Critique:** While pooling the summer (SSVEP) and fall (reading development) datasets is the pre-committed solution, there is still a risk of a null result due to low statistical power. The project must be prepared to frame a low baseline error rate as a success of the tool itself, rather than spinning a non-significant A/B difference as a "failure of verification."

### B. Decorrelation Realism
The protocol emphasizes the "decorrelation ladder" (e.g., using a different provider or different model tier for the second pass).
* **Critique:** In real-world lab settings, users may only have a single API key or a fixed subscription (e.g., Claude Pro). If a researcher is forced to run both the first ingest and the second-pass check using the same model tier in the same session, the verification quality will degrade. The protocol does not measure this "real-world" single-model constraint, as the validation testbeds will be built under optimal multi-tier/multi-agent conditions.

### C. Generalizability to Qualitative/Theoretical Literature
While the SSVEP testbed is highly quantitative (relying on sample sizes, electrode counts, and numerical statistics), the fall reading development testbed is much more theoretical and qualitative.
* **Critique:** The claim-anchor rule in [wiki-stats.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py) is heavily optimized for quantitative assertions (regex matching numbers, p-values, percentages, etc.). When applied to qualitative claims (which are common in reading development), the automated QA check cannot enforce quote anchors as effectively, shifting almost the entire verification burden onto the human auditors.

---

## 2. Inconsistencies & Logical Discrepancies

A detailed review of the codebase and protocol files revealed several inconsistencies, logic flaws, and bugs:

### A. Critical Inconsistency: Pre-registered Analysis Code vs. Protocol
This is the most significant issue in the project:
* **The Protocol Promise:** In [protocol.md](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/protocol.md) §5.1, it is explicitly pre-registered that the primary statistical model for testing the second-pass effect (Q2) is a **logistic regression with page-clustered (cluster-robust) standard errors** (and a fixed effect for testbed when pooling datasets). Clustered standard errors are necessary because claims are nested within pages, meaning observations are not independent.
* **The Script Reality:** The pre-registered analysis script [analyze.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/analysis/analyze.py) has **no logistic regression** and **no clustering adjustments**.
* **The Formula Used:** In [analyze.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/analysis/analyze.py#L95-L115), the [risk_contrast](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/analysis/analyze.py#L95) function calculates standard errors assuming all claims are independent:
  ```python
  se_rd = math.sqrt(pV * (1 - pV) / nV + pU * (1 - pU) / nU)
  ```
* **Why this is a problem:** Running a logistic regression with cluster-robust standard errors in pure Python (standard library only, no `statsmodels`, `scipy`, or `numpy`) is extremely complex and requires writing custom Newton-Raphson solvers and sandwich estimator matrix algebra from scratch. By pretending the script implements a clustered logistic regression while actually running a standard unclustered risk-difference calculation, the project's pre-registration is inconsistent. Ignoring clustering will artificially narrow the confidence intervals and increase the Type I error rate (false positives).

### B. Bug in Enforcing Claim-Anchor Rule ([wiki-stats.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py))
The [unanchored_stats](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py#L89-L106) function is responsible for ensuring every statistic in the `## Key results` section has an adjacent quote anchor. However, it contains a logical windowing flaw:
* **The Code:**
  ```python
  window = ([lines[i - 1]] if i > 0 else []) + lines[i + 1:i + 3]
  if any(w.strip().startswith(">") for w in window):
      continue
  ```
* **The Flaw:** The window looks at `lines[i+1]` and `lines[i+2]`. If two statistics are adjacent to each other, and only the second one has a blockquote anchor:
  * *Line 1:* `Statistic 1 (N = 50)`
  * *Line 2:* `Statistic 2 (p < 0.05)`
  * *Line 3:* `> "the effect was significant (p < 0.05; n = 50)" (p. 2)`
  
  When evaluating Line 1 (Statistic 1), the window contains Line 2 and Line 3. Since Line 3 starts with `>`, the check succeeds and Statistic 1 is **silently marked as anchored**, even though it has no quote anchor of its own. This allows unanchored statistics to slip past the automated QA check.

### C. Name Parsing and Ingest Bugs ([ingest-clippings.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/ingest-clippings.py))
The script [ingest-clippings.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/ingest-clippings.py) is used to clean up Obsidian Web Clipper output. It has two significant name-parsing issues:

1. **Lowercase Particle Rejection:** The [looks_like_real_author](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/ingest-clippings.py#L59-L74) helper requires that *every* token in an author's name must start with an uppercase letter:
   ```python
   for tok in tokens:
       first_alpha = next((c for c in tok if c.isalpha()), None)
       if first_alpha is None or not first_alpha.isupper():
           return False
   ```
   If a paper is authored by someone with a lowercase particle (e.g., "Johannes van Dijk" or "Hermann von Helmholtz"), the token `"van"` or `"von"` starts with a lowercase letter. The helper returns `False`, causing the author to be skipped and rejected.
   
2. **Incorrect Surname Extraction in "Family, Given" Format:** In [first_author_surname](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/ingest-clippings.py#L77-L87), the script naively assumes the last token is the surname:
   ```python
   surname = re.sub(r"[^A-Za-z]", "", W.ascii_fold(tokens[-1]))
   ```
   If the frontmatter contains authors in `"Family, Given"` format (e.g., `"Newman, Aaron J."`), the last token is `"J."`, resulting in `"J"` being extracted as the surname instead of `"Newman"`. This causes incorrect filenames (e.g., `2026-J-JExpPsychol.md` instead of `2026-Newman-JExpPsychol.md`) if CrossRef is offline or `--no-crossref` is used. Similarly, suffixes like `"Jr."` or `"III"` will result in `"Jr"` or `"III"` being extracted as the surname.

### D. Section Detection Discrepancy ([wiki-stats.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py) vs. [server.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/audit-ui/server.py))
* **The QA script** uses a strict regex to find headings in [wiki-stats.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py#L82-L86):
  ```python
  re.search(rf"^##\s+{re.escape(heading)}\s*$"...)
  ```
  This only matches headings that are exactly `## Key results` (with optional trailing spaces).
* **The Audit UI server** uses a looser prefix match in [audit-ui/server.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/audit-ui/server.py#L140-L154):
  ```python
  if heading.lower().startswith("key results"):
  ```
  If a source page has a heading like `## Key results (quantitative)`, the Audit UI will extract its claims, but the QA script will fail to find the section and skip check-anchoring validation. This can cause discrepancies where pages pass automated QA but have different sets of claims loaded in the Audit UI.

---

## 3. Recommended Remediation Plan & PI Decisions

The following remediation roadmap incorporates decisions made by the PI (Aaron Newman) on 2026-06-13:

### A. Resolve the Analysis Clustered Model (PI Decision: Relax zero-dependency)
* **Decision:** Relax the "zero-dependency" constraint for the validation analysis script [analyze.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/analysis/analyze.py).
* **Action:** Re-write [analyze.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/analysis/analyze.py) using `pandas`, `statsmodels`, and `scipy` to implement the pre-registered logistic regression with page-clustered (cluster-robust) standard errors. This aligns the execution with [protocol.md](file:///Users/aaronjnewman/_science/academic-llm-wiki/validation/protocol.md) and prevents inflated Type I error rates. The main package code (ingest/QA/refman) remains zero-dependency.

### B. Enhance Name Parsing in Ingest (PI Decision: Enhance author check)
* **Decision:** Enhance the author check in [ingest-clippings.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/ingest-clippings.py) to support complex surname formats.
* **Action:** Update [looks_like_real_author](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/ingest-clippings.py#L59) to recognize lowercase particles (`van`, `von`, `de`, `di`, `du`, `der`, `le`, `la`). Update [first_author_surname](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/ingest-clippings.py#L77) to parse `"Family, Given"` formatted strings (using comma detection) and to handle suffixes like `"Jr."` or `"III"` appropriately, ensuring robust offline/fallback filename and BibTeX citekey generation.

### C. Fix the Anchor Windowing Bug in [wiki-stats.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py)
* **Action:** Modify [unanchored_stats](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py#L89) to evaluate only the *immediate next line* or the *lines belonging to the same list item* for a blockquote anchor, rather than using a loose sliding line-window that sweeps across adjacent statistics.

### D. Align Section Headings
* **Action:** Update [wiki-stats.py](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py)'s [get_section](file:///Users/aaronjnewman/_science/academic-llm-wiki/scripts/wiki-stats.py#L82) function to match the Audit UI's looser `.startswith()` logic, ensuring consistent claim extraction.

---

## 4. Decisions Log

| Date | Decision | Rationale |
|---|---|---|
| 2026-06-13 | Relax zero-dependency for validation | Allows the use of scientific libraries (`pandas`, `statsmodels`) in `validation/analysis/` so that the pre-registered page-clustered logistic regression can be calculated accurately, avoiding Type I errors. |
| 2026-06-13 | Enhance the author check in ingest | Prevents parsing failures for authors with lowercase particles (e.g., "van", "von") and incorrect surname extraction when names are in "Family, Given" format or have suffixes. |
