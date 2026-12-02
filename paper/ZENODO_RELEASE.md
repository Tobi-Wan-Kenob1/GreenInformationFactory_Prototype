# Policy & Grant Finder back-test: results, analysis code and case dossiers

Results release ({VERSION}) of a pre-registered back-test of the Policy & Grant
Finder, an open-source policy–funding topic tool. It is the companion to the
registered material.

- Pre-registration: OSF, doi:10.17605/OSF.IO/QC2SP
- Registered material (corpora, query selections, recorded tool output):
  Zenodo, doi:10.5281/zenodo.24392976, identical to tag `prereg-v1`
- This release, all versions: doi:10.5281/zenodo.24727998 (version {VERSION}; results-v1 is
  doi:10.5281/zenodo.24727999)
- Source repository: https://github.com/Tobi-Wan-Kenob1/GreenInformationFactory_Prototype

## Files

| File | Contents |
|---|---|
| `PROTOCOL.md` | The study protocol, including every post-registration appendix: A.5, B.1–B.12, C.1–C.4. **Read this first.** |
| `PREREGISTRATION.md` | The registered text. |
| `study-{STUDY_SHORT}.zip` | Branch `claude/validation-paper` at commit `{STUDY_COMMIT}`, limited to `paper/` and `.github/`. |
| `tool-8ff0b35.zip` | The tool as registered: commit `8ff0b3537e5b9e1d938b2e90abc392811ac2c35e`, named in both corpus manifests. |
| `tool-{TOOL2_SHORT}.zip` | The tool at commit `{TOOL2_COMMIT}`, used to record the documents returned per query for the relevance check. It includes the post-registration stopword fix (protocol B.5). |
| `SHA256SUMS` | Checksums of every file above. |

The tool archives leave out `notebooks/` (pickled models unrelated to this
study). Everything else is as committed.

## What is in the study archive

| Path | Contents |
|---|---|
| `paper/data/frozen-A1/`, `frozen-A2/` | Frozen corpora at *T* = 2009-12-31 and 2013-12-31: corpus files, manifest, query selections and the tool's recorded output. |
| `paper/results/outcomes-*.json`, `analysis-*.json`, `RESULTS.md` | Outcome data retrieved after registration, and the registered analysis (H1–H4), run once. Protocol B.3 has the run record. |
| `paper/results/exploratory/` | Exploratory analyses, specified before they were run: the frequency control (protocol C.1), the funding-side control (C.2), whole-word matching (C.3, in `wholeword/`) and the ranking tests by list type (C.4). |
| `paper/results/ARM_OVERLAP.md` | How much the two arms share in input and outcome data. |
| `paper/results/figures/` | Figures of the main results, drawn from committed files by `paper/analysis/figures.py`. |
| `paper/results/tierb/`, `tierb-scoped/` | Tier B sampling: the first draw and the scoped re-draw (protocol B.4, B.6). |
| `paper/results/relevance/` | Relevance check: the sample, the blank rating sheets, the returned sheets with checksums, the unblinding key and the scores (protocol B.7–B.9). |
| `paper/cases/` | Ten Tier B case dossiers: register data, and case work done on 2026-12-02 with every statement tagged by source (protocol B.12). |
| `paper/results/casework/` | The register and web evidence behind the case work (CORDIS, Eurostat, GLEIF, company register, websites, Wayback Machine), collected by workflow. |
| `paper/analysis/` | Every script that produced the files above, with tests. |
| `.github/workflows/` | The workflows that ran each step. Each one checks out this study and the tool at a pinned commit. The registered steps refuse a second run; the case-work evidence collection can be re-run, and each run is committed. |

## Reproducing the analysis

With Python 3.12, from the unpacked archives, with `tool/` and `study/` side by
side:

```bash
python -m pip install -e tool numpy scipy pytest
cd study
python -m pytest -q paper/analysis/test_wp3.py paper/analysis/test_wp4.py
PYTHONPATH=paper/analysis python paper/analysis/wp3_analysis.py --data paper/data --results paper/results
```

Retrieving the outcomes again (`wp3_outcomes.py`) and the Tier B frame
(`wp4_tierb.py`) needs network access to the CORDIS and EUR-Lex open data
services. The workflows show the exact calls.

## Licences

Code: MIT, see `LICENSE` in each tool archive. Text, results and derived data:
CC BY 4.0. EUR-Lex and CORDIS content © European Union, reused under Commission
Decision 2011/833/EU.

## Funding

European Union, Horizon Europe, grant 101181568 (BioFairNet).
