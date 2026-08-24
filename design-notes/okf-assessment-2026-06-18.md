# Should academic-llm-wiki adopt Google's Open Knowledge Format (OKF)?

*Assessment date: 2026-06-18. Author: research subagent. Status: recommendation for the PI.*

## 1. TL;DR / recommendation

**Recommendation: interop-only, leaning toward a dual-export option later — do NOT migrate the source-of-truth, and do NOT adopt OKF as the authoring format.** Confidence: **high** on the facts about OKF and the structural fit; **medium** on whether anyone will actually consume an OKF export of this wiki in the near term (the ecosystem is days old).

Two-sentence justification: OKF is, almost eerily, the *same idea* as this project — both are "a directory of Markdown files with YAML frontmatter, cross-linked, readable by humans and agents, living in git" — and Google explicitly describes OKF as formalizing the very Karpathy "LLM-wiki" pattern this template is built on. But OKF is deliberately minimal (one required field, `type`) and has **no place for the things that make this project defensible** — quote anchors, the verification ladder, human sign-off, regime labels, retraction sweeps — so adopting it as the native format would be a strict *downgrade* in rigor for zero current benefit; the right move is to keep Markdown-as-source-of-truth and treat OKF as a cheap, optional *export* the day an OKF consumer matters.

## 2. What OKF actually is (verified)

All of the following is corroborated from the spec text itself plus Google's official announcement; I flag the one inference at the end.

- **What:** the **Open Knowledge Format (OKF)**, "a universal, vendor-neutral format" for representing knowledge as **plain Markdown files with YAML frontmatter**, organized hierarchically in directories. Google's own framing: it "formalizes the LLM-wiki pattern into a portable, interoperable format" and codifies patterns "emerging across tools like Obsidian, Notion, and Hugo." It cites Karpathy's LLM-wiki insight directly.
- **Who/when:** published by **Google Cloud** (Data Analytics team — Sam McVeety and Amir Hormati), announced **2026-06-12** (days before this assessment). Repo: `GoogleCloudPlatform/knowledge-catalog`, directory `okf/`. The repo carries the standard GCP disclaimer that it is **not an official Google product**.
- **Maturity / status:** **v0.1, explicitly "Draft"** and "a starting point." Three proof-of-concept artifacts ship alongside it (a BigQuery "enrichment agent," a static-HTML force-directed-graph visualizer, and three sample bundles: GA4, Stack Overflow, Bitcoin). Google calls these "proofs of concept, deliberately."
- **License:** **Apache 2.0** (verified from `okf/LICENSE.md`). Permissive; compatible with this project's MIT license for an export path.
- **Governance:** an open spec on GitHub that "explicitly welcomes contributions, alternative implementations, and adoption beyond Google products." No formal standards body, no schema registry — by design (see below).

### Data model (verified from `okf/SPEC.md`)

| OKF term | Definition |
|---|---|
| **Knowledge Bundle** | "A self-contained, hierarchical collection of knowledge documents. The unit of distribution." (a directory; ship as a tarball / git repo) |
| **Concept** | "A single unit of knowledge within a bundle. Represented as one Markdown document." |
| **Concept ID** | the file's path within the bundle, minus the `.md` suffix |
| **Document** | UTF-8 Markdown: `---`-delimited YAML frontmatter + Markdown body |

- **Frontmatter — required:** **only `type`** (a short string naming the kind of concept). That is the *entire* hard requirement.
- **Frontmatter — recommended (not required):** `title`, `description` (one sentence), `resource` (a URI for the underlying asset), `tags` (YAML list), `timestamp` (ISO 8601). Producers may add **arbitrary custom fields**; consumers **must preserve unknown keys**.
- **Cross-references:** **standard Markdown links** `[text](/path/to/concept.md)` — bundle-relative absolute (recommended) or relative. A link asserts "a relationship"; consumers **MUST tolerate broken links**. *Note: OKF uses normal Markdown links, NOT Obsidian `[[wikilinks]]`.*
- **Citations:** *optional* — when a body makes externally-sourced claims, they "SHOULD be listed under a `# Citations` heading at the bottom, numbered." This is a prose convention, **not** structured metadata, and **not** verified/anchored.
- **Reserved files:** `index.md` (optional, no frontmatter — a directory listing of `* [Title](url) - description`) and `log.md` (optional — date-grouped update history, newest first). These names cannot be concept documents.
- **Validation / conformance:** intentionally almost none. "There is no schema registry, no central authority, and no required tooling." Conformance = every non-reserved `.md` parses as YAML frontmatter + has a non-empty `type`; reserved files follow their shapes. Consumers "MUST NOT reject a bundle" for missing optional fields or unknown types. **No JSON Schema, no official validator.**
- **Vendor neutrality:** genuine. "Format, not platform... It will never require a proprietary account or SDK to read, write, or serve." Google integrated it into its Knowledge Catalog product, but the format itself needs nothing Google. *(Inference, low-stakes: "vendor-neutral" is Google's own characterization of a Google-published spec; true on the technical merits I can see, but governance is currently Google-led.)*

**Sources:** [SPEC.md](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md) · [Google Cloud blog announcement](https://cloud.google.com/blog/products/data-analytics/how-the-open-knowledge-format-can-improve-data-sharing/) · [Google Cloud Tech announcement (X)](https://x.com/GoogleCloudTech/status/2067012903337664886) · [MarkTechPost coverage](https://www.marktechpost.com/2026/06/16/google-cloud-introduces-open-knowledge-format-okf-a-vendor-neutral-markdown-spec-for-giving-ai-agents-curated-context/)

## 3. How it maps to academic-llm-wiki

The two designs are **independently convergent** — this template arrived at OKF's core shape from the same Karpathy starting point. The mapping is close enough to be quietly validating, and the *gaps* are precisely this project's value-add.

| academic-llm-wiki | OKF v0.1 | Fit |
|---|---|---|
| The `wiki/` directory | a **Bundle** | direct |
| A page (source / method / concept / synthesis) | a **Concept** | direct |
| `type: source` / `method` / `concept` / `synthesis` | `type` (the one required field) | **exact** — even the field name matches |
| Markdown body with `##` sections | Markdown body (unconstrained) | direct |
| `tags`, `date_modified`, page title, one-liner | `tags`, `timestamp`, `title`, `description` | near-direct (rename/derive) |
| `doi:` / `source_md:` / `Source file:` link | `resource` (a URI for the underlying asset) | partial — `resource` is single-valued; this project has DOI + raw file + PDF |
| `index.md`, `log.md` | reserved `index.md`, `log.md` | **same names, same role** (this project's are richer) |
| `[[wikilinks]]` (Obsidian) | `[text](/path.md)` standard Markdown links | **format mismatch** — semantically the same graph, different syntax |
| **Quote anchors + locators** under every statistic | *nothing* (optional `# Citations` prose only) | **no equivalent** |
| `verification:` / `human_signoff:` / `ingested_by:` / `bootstrap_version:` ladder | *nothing* (would be arbitrary custom keys OKF ignores) | **no equivalent** |
| Synthesis `regime:` / `**Coverage.**` / `## Disagreements` / derived `confidence:` | *nothing* | **no equivalent** |
| `refman/references.bib`, retraction sweep, `manifest.jsonl` | out of scope for OKF | n/a |

**What would have to change to be OKF-conformant** (for an *export*, not the source):

1. **Links:** rewrite `[[page-name]]` → `[page-name](/sources/2019-….md)` (or relative). Mechanical and scriptable; the resolver already knows the filename↔page mapping. (Migrating the *authoring* format off wikilinks would break the Obsidian experience — don't.)
2. **`resource`:** populate from `doi:` (e.g. `https://doi.org/...`). Easy.
3. **Reserved-file shapes:** this project's `index.md`/`log.md` are *more* structured than OKF's; an export would need to conform them (or accept they're "extended"). Minor.
4. **Everything else stays:** OKF permits arbitrary extra frontmatter and sections and orders consumers to preserve them, so `verification:`, quote anchors, `regime:`, `human_signoff:` etc. **survive an OKF export untouched** — they just become invisible to generic OKF tooling. That is the key fact: **this wiki is already ~90% an OKF bundle.** A conformant export is a transform, not a rewrite.

## 4. Pros vs cons

### Pros of engaging with OKF
- **Validation of the core bet.** A major vendor independently shipped this project's exact architecture and is evangelizing it. That de-risks the "is Markdown-in-git the right substrate?" question and is useful rhetorical cover when explaining the design to collaborators/reviewers.
- **Cheap interop.** Because the formats nearly coincide, an OKF export is a small, well-scoped script — not a migration. Low cost to *option-value*.
- **Future tooling for free (maybe).** If an OKF ecosystem materializes (visualizers, agent loaders, cross-bundle search), a conformant export plugs in with no authoring changes. Google already ships a graph visualizer; this project already ships a Quartz HTML layer, so the overlap is partial.
- **Shared vocabulary.** "It's an OKF-compatible bundle" is a one-line way to describe the wiki to an outside audience.

### Cons / risks of *adopting* (as source-of-truth or authoring format)
- **Strict rigor downgrade.** OKF has **no notion of provenance fidelity** — no quote anchors, no locators, no verification ladder, no human sign-off, no `regime`/coverage/disagreement disclosure, no retraction sweep. These are not incidental; they are the entire reason this project can call its output a *defensible documented rapid review* and align with RAISE. Adopting OKF's minimalism as the standard would invite drift away from exactly the discipline that distinguishes this template from "an LLM dumped some Markdown."
- **The fidelity study depends on the extras.** There is an active extraction-fidelity validation effort whose whole subject is the anchored-statistic + second-pass + audit machinery. None of that is expressible in OKF's required surface; conforming the *authoring* format to OKF would either delete the study's instrumentation or relegate it to "custom fields" that no OKF tool understands.
- **Wikilink loss.** Migrating off `[[wikilinks]]` to Markdown links would degrade the Obsidian-native authoring experience (backlinks, graph view, autocomplete) that the workflow leans on. Not worth it.
- **Immaturity / lock-in-by-momentum.** v0.1 *draft*, days old, Google-led governance, "not an official Google product." The spec could churn; conforming now risks chasing a moving target. There is **no adoption to interoperate *with* yet** — the only consumers today are Google's own PoCs (BigQuery-flavored). Building real workflow around it now is speculative.
- **`resource` is single-valued and asset-centric.** OKF's model ("a concept describes a table, an API, a metric") is shaped for *data catalogs*, not *papers*. A paper page has DOI + raw text + PDF + citekey; OKF's one `resource` URI is a lossy fit. Minor, but a reminder the model wasn't built for bibliographic provenance.

## 5. Options

1. **Full adoption (OKF as source-of-truth / authoring format)** — **reject.** Downgrades rigor, breaks Obsidian wikilinks, conforms to a 6-day-old draft, buys nothing today.
2. **Interop-only / dual-export (recommended posture)** — keep Markdown+frontmatter+`[[wikilinks]]` as the single source of truth; add (when warranted) a `scripts/export-okf.py` that emits an OKF-conformant *copy* of `wiki/` (rewrite links, map `doi:`→`resource`, conform reserved files, preserve all extra fields as custom frontmatter). The wiki *is the truth*; OKF is a generated artifact like `references.bib` or the Quartz site. **Build the exporter only when a concrete OKF consumer appears** — until then, just record that we're export-ready.
3. **Borrow-ideas-only** — adopt nothing, but (a) note in design docs that the format is OKF-aligned, and (b) consider cherry-picking any genuinely good OKF convention. Honestly, the influence runs the other way here — OKF is *less* developed than this template on every axis that matters to academic provenance — so there's little to borrow. The one small thing worth a glance is OKF's `resource` field as a clean single-URI canonical-asset pointer.
4. **Ignore** — defensible too, given v0.1 immaturity. The only reason not to fully ignore it is that export is so cheap and the validation/marketing value of "OKF-compatible" is real.

## 6. Concrete next steps (if the PI wants to explore)

1. **Record the stance** (1 paragraph in `README.md` or a design note): "The wiki is structurally an OKF-compatible bundle (Markdown + YAML frontmatter, cross-linked, git-native); we keep Obsidian wikilinks + our provenance/verification fields as source-of-truth and can emit a conformant OKF export on demand." Low effort, high clarity, captures the validation.
2. **Spike the exporter (~half a day, only if curious or if a consumer appears):** a `scripts/export-okf.py` that walks `wiki/`, rewrites `[[link]]`→Markdown links via the existing filename map, sets `type`/`title`/`description`/`tags`/`timestamp`/`resource`, conforms `index.md`/`log.md`, and leaves every other field intact. Validate by loading the output in Google's HTML visualizer to see the wiki as a force-directed graph (a genuinely nice side benefit, and a sanity check on the link graph).
3. **Watch, don't commit:** revisit when OKF hits a stable >=v1.0, gains a real validator, or an actual consumer this lab cares about emerges. Subscribe to the repo; re-evaluate in ~6 months.
4. **Do NOT** change the authoring format, the wikilink convention, or the frontmatter schema to chase conformance now.

---

**Could not verify:** I read the spec, README, and license via fetched/rendered GitHub text and the official Google blog — I did **not** clone the repo or run its tooling, so I have not byte-checked the full SPEC.md, inspected the actual sample bundles, or confirmed exact section numbering/wording beyond the quoted fragments. I could not assess real-world adoption (the spec is ~6 days old; the only consumers I could confirm are Google's own proof-of-concept agent and visualizer). The "vendor-neutral" claim is Google's own and is technically supported by what I read, but governance is currently Google-led — treat long-term neutrality as unproven.
