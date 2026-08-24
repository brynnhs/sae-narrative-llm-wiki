# screen-ui — abstract-screening tool (prototype)

A zero-dependency local web app for the **screening** stage of the defensible
literature search (`../../raw/search-rounds/literature-search-plan.md` §5–§6):
the PI confirms/overrides a reproducibly-sampled set of the LLM's triage
decisions. Sibling to `../audit-ui/`; same look, same git-sync model, same
"single-source-of-truth schema" discipline. (An optional `--blind` recall
self-check survives from the shelved validation study's "Module B"; it is no
longer a registered measure — use it ad hoc for a recall sanity-check if wanted.)

It exists so the human-in-the-loop screening is **fast and logged in a consistent
schema** instead of being done by hand-editing CSVs.

## Two modes (one tool)

| Mode | Queue | LLM decision shown? | Used for |
|---|---|---|---|
| **spot-check** (default) | a seeded **25%** sample of the LLM's **excludes** + every **borderline** record + a seeded **20%** sample of its **includes** | yes — confirm or override | the PI's screening QA (§5) |
| **`--blind`** | **every** record in the file | **no** (hidden) | Module-B blind recall screen (§5.6) |

**Why those proportions:** a wrongly-**excluded** relevant paper is the dangerous,
irreversible error, so excludes are sampled at a **higher** rate than includes (and
any record the triage flags `borderline` is always reviewed). The samples are a
**deterministic hash** of each record id + a fixed `--seed` (independent draws for
includes vs excludes), so re-running picks the same records — reproducible and
pre-registerable. The **formal** recall estimate comes from `--blind` (Module B),
which is why the spot-check can be a *bounded* sample rather than 100% of excludes;
the search plan (§5) sets a pre-committed **escalation trigger** — if the sampled
false-exclude rate exceeds a threshold, the review is expanded. Record the seed,
`--exclude-pct`, `--include-pct`, and the threshold in the plan before freezing.

## Input — a JSONL candidates file

One JSON object per line (produced by the LLM triage step):

```json
{"id": "10.1167/15.6.4", "title": "…", "abstract": "…",
 "source": "OpenAlex", "year": 2015, "nets": ["reviews","bci"],
 "llm_decision": "include", "llm_reason": "core SSVEP methods review",
 "borderline": false}
```

`id` is a stable identifier (DOI/PMID/…). `llm_decision` is `include` or
`exclude`. `nets` lists the §4 query nets the record matched. Optional
`borderline: true` flags a low-confidence call, which is **always** reviewed
regardless of sampling.

## Output

Appends one row per reviewed record to `<out>/screening-<reviewer>.csv`, in the
**canonical schema** defined by `../screening-form-template.csv` (the tool reads
that header at startup — it cannot drift from it; `scripts/qa.sh` enforces this).
Columns include `human_decision`, `agree` (1 if it matched the LLM, blank in
blind mode), `queued_because`, `mode`, `minutes`, and `note`.

## Usage

```bash
# PI spot-check of a round's LLM triage:
python3 validation/screen-ui/server.py --reviewer AN \
    --candidates raw/search-rounds/candidates-round1.jsonl \
    --out validation/audit-data --sync

# Module-B blind recall screen of the ~100-abstract sample:
python3 validation/screen-ui/server.py --reviewer AN --blind \
    --candidates raw/search-rounds/moduleB-sample.jsonl \
    --out validation/audit-data --sync
```

Then open <http://localhost:8766>. No flags → the bundled `demo/candidates.jsonl`.

- `--sync` commits + pushes branch `screen/<reviewer>` every `--sync-every`
  records (default 25) and at the end — so screening many abstracts doesn't make
  one commit per abstract. Off by default (e.g. for the demo).
- `--seed` / `--include-pct` / `--exclude-pct` control the reproducible samples
  (defaults `ssvep-round1` / `20` / `25`).
- Different default port (8766) from the audit tool (8765), so both can run.

**Prototype status:** the claim-set/UI mirror the audit tool and are a first cut
to finalize before the search plan is frozen (the seed and sample-pct become part
of the frozen record).
