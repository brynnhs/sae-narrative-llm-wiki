# `export-okf.py` — OKF interop export

Emit a conformant **Open Knowledge Format (OKF) v0.1** bundle from the wiki,
without ever modifying the wiki. The Markdown+frontmatter wiki stays the source
of truth; the OKF bundle is a generated, throwaway artifact (like
`refman/references.bib` or the Quartz site). See
[`design-notes/okf-assessment-2026-06-18.md`](../design-notes/okf-assessment-2026-06-18.md)
for *why* this is interop-only and not a migration.

## Run it

```bash
python3 scripts/export-okf.py                      # wiki/  ->  build/okf/
python3 scripts/export-okf.py --dry-run            # report only, write nothing
python3 scripts/export-okf.py --wiki path/to/wiki --out path/to/bundle
python3 scripts/export-okf.py --no-sidecar         # OKF .md files only, no .json sidecars
```

`build/okf/` is a generated artifact — **don't commit it** (it's under the
gitignored `build/`). Regenerate it whenever you want to hand an OKF-compatible
copy to an OKF consumer (Google's enrichment agent, the OKF graph visualizer,
another lab's agent). Stdlib-only; reuses `scripts/wikilib.py` for the
frontmatter parser and wikilink regex so it can't drift from the rest of the
toolchain.

## What the bundle looks like

```
build/okf/
├── index.md                     # reserved file (no frontmatter), grouped link list
├── log.md                       # reserved file (no frontmatter), date-grouped
├── sources/   <page>.md  +  <page>.okf-sidecar.json   # one OKF concept per wiki page
├── methods/   ...
├── concepts/  ...
└── syntheses/ ...
```

Each `<page>.md` is a UTF-8 Markdown OKF *concept*: YAML frontmatter + body.
Each `<page>.okf-sidecar.json` is a lossless companion (see below).

## What maps 1:1 (OKF has a native slot)

OKF v0.1 requires exactly one field — `type` — and *recommends* five more
(`title`, `description`, `resource`, `tags`, `timestamp`). The mapping:

| wiki | OKF frontmatter | how |
|---|---|---|
| `type:` (`source`/`method`/`concept`/`synthesis`) | **`type`** (required) | verbatim |
| body H1 (`# Title`), or `canonical_name`/`question` fallback | `title` | extracted |
| `**One-liner.**` lead (or first prose sentence) | `description` | one flattened sentence |
| `doi:` | `resource` | `https://doi.org/<doi>` |
| `tags:` | `tags` | verbatim list |
| `date_modified:` (or `date_added:`) | `timestamp` | verbatim |
| wiki subdir (`sources/` …) | OKF subdir of the same name | concept ID = `<dir>/<name>` |
| `index.md`, `log.md` | OKF reserved `index.md`, `log.md` | **regenerated** in OKF's shapes (not copied — the wiki's are richer and carry frontmatter, which OKF reserved files must not) |
| `[[wikilink]]` / `[[target\|alias]]` in the body | standard OKF Markdown link `[label](/dir/target.md)` | resolved against the bundle; label = alias or page name |

The body — including **every verbatim quote anchor and its locator** — is
carried through unchanged except for the wikilink rewrite. The anchors are just
blockquotes, so fidelity is preserved *in band*; OKF imposes nothing on body
structure.

## What's carried as extensions (OKF has no slot — but mustn't be dropped)

OKF is deliberately minimal and has no concept of extraction fidelity,
verification, or evidence-synthesis disclosure — which is exactly what makes
this wiki *defensible*. The OKF spec orders consumers to **preserve unknown
frontmatter keys** and **tolerate unknown sections/types**, so we keep all of it
two ways (belt and suspenders):

1. **`x-academic-llm-wiki:` frontmatter block** in each OKF `.md`. Everything
   without a native OKF home rides here, round-trippable: `verification`,
   `human_signoff`, `ingested_by`, `bootstrap_version`, `citekey`,
   `first_author`, `journal`, `year`, `source_md`, `introduces`,
   `related_methods`, `related_concepts`, `regime`, `confidence`, `based_on`,
   plus `quote_anchor_count`, `source_dir`, `wiki_page`, and (for syntheses) the
   `disclosure_coverage` / `disclosure_disagreements` surfaces lifted from the
   body. Frontmatter wikilink lists are re-wrapped to `[[name]]` form here so
   the relationship text survives.

2. **`<page>.okf-sidecar.json`** — a full lossless companion: the original
   frontmatter (wikilinks intact), the OKF fields we computed, and **every
   wikilink with its resolution** (`wikilink`, `target`, `alias`, `resolved`,
   `okf_link`). This is what lets an OKF round-trip reconstruct the source page
   exactly. Skip it with `--no-sidecar` if a consumer only wants the `.md`s.

Net: **nothing academically load-bearing is dropped.** A generic OKF tool sees
a clean, conformant bundle; a tool that understands our extension keys (or reads
the sidecar) recovers the full provenance/verification model.

## Conformance & validation

OKF v0.1 ships **no JSON Schema, no official validator, and no CLI** — the spec
is explicit: *"There is no schema registry, no central authority, and no
required tooling."* So the exporter self-checks the only two hard-conformance
rules itself, on every run:

1. every emitted concept's frontmatter parses, and
2. every concept has a non-empty `type`.

A failure prints `CONFORMANCE PROBLEMS` and exits non-zero. The reserved
`index.md`/`log.md` are generated to match the spec's shapes (no frontmatter;
`* [Title](url) - desc` entries; `## YYYY-MM-DD` date groups). Cross-reference
links use the recommended bundle-absolute form (`/dir/name.md`); links to
pages that aren't in the bundle yet (deferred stubs) are emitted anyway and are
**tolerated-broken by design**, which OKF explicitly permits.

## Spec ambiguities / decisions I made

- **Deferred-stub link target directory.** The wiki doesn't record the *type* of
  an unwritten `[[page]]`, so a link to a not-yet-created page can't know whether
  it belongs in `methods/` or `concepts/`. I default deferred stubs to
  `/concepts/<name>.md`. OKF tolerates the broken link either way; if/when the
  page is written, a re-export resolves it to the correct directory.
- **`resource` is single-valued and asset-centric.** OKF's `resource` is "a URI
  for the underlying asset" — modeled for data catalogs (a table, an API), not
  papers. A source page has DOI + raw `.md` + PDF + citekey; I map `resource` to
  the DOI URL (the stable canonical identifier) and keep `source_md`/`citekey`
  in the extension block. Slightly lossy *for that one OKF field only* — nothing
  is actually dropped.
- **Reserved files are regenerated, not copied.** The wiki's `index.md`/`log.md`
  carry frontmatter and richer structure; OKF reserved files must carry none. I
  emit fresh OKF-shaped versions rather than risk a non-conformant copy.
- **`description` flattening.** `description` must be one line, so wikilinks in
  the one-liner are de-bracketed; a method/concept one-liner that leans on a
  page-name token can read a little flatly in `index.md` (e.g. a filename slug
  becomes spaced words). Cosmetic, and only in the generated `description` —
  the body keeps the real wikilinks.
- **`type` values are passed through verbatim.** OKF puts no constraint on the
  `type` string and registers nothing centrally, so `source`/`method`/
  `concept`/`synthesis` are emitted as-is; an OKF consumer treats unknown types
  as generic concepts, per spec.

## Source of truth, restated

This script only ever **reads** `wiki/` and **writes** to the output dir. It
does not touch any wiki page, `refman/`, `raw/`, or manifests. If the export and
the wiki ever disagree, the wiki wins — re-run the export.
