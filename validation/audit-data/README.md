# audit-data/

The collected page-verification dataset — one `audit-<rater>.csv` per rater, in the `audit-form-template.csv` schema. **This directory is committed** (unlike the tool's scratch `output/`): the per-rater files are the lab-QA record and sync via GitHub like the rest of the project.

## How it syncs

- Each rater runs the audit tool with `--out …/validation/audit-data --sync`. The tool commits and pushes **only their own** `audit-<rater>.csv`, on **their own branch** `audit/<rater>`, after every page. Two layers of insulation (per-rater branch + per-rater file) mean raters never conflict. (See `../audit-ui/README.md` → "Syncing".)
- The PI aggregates by merging the `audit/*` branches (conflict-free) and reconciles any claim the raters scored differently. The running extraction-error rate this yields is the wiki's measured fidelity (track it in `wiki/overview.md`).

Demo/scratch runs (the default `--out output/`) are gitignored and do not land here.
