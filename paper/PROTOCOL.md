# Validation study — protocol

**Status:** draft for co-author review · **Version:** 0.1 · **Date:** 2026-10-30
**Conducted in the open — see §11.**
**Tool under study:** the Policy & Grant Finder (`docs/finder/`) in the public
repository `Tobi-Wan-Kenob1/GreenInformationFactory_Prototype`. Every path
below of the form `docs/…` or `src/…` refers to that repository; paths without
a prefix are in this one.
**Pre-registration:** filed 2026-11-20 on OSF, public —
[doi:10.17605/OSF.IO/QC2SP](https://doi.org/10.17605/OSF.IO/QC2SP); registered material at
tag `prereg-v1`. Changes after filing are in Appendix B.

---

## 1. Purpose

The Policy & Grant Finder produces, from a keyword query, a ranked set of
topics bridging EU policy and EU research funding, plus scenarios combining
them and indicative metrics. The narrative and the method are in place; what
is missing is evidence that the tool's output has merit — that its rankings
carry signal rather than restating keyword frequency.

This protocol specifies how that is tested, what is deliberately **not**
claimed, and in what order the work happens so the result is credible rather
than merely favourable.

## 2. What is under test

The tool's claims, separated so each can be tested or explicitly set aside:

| # | Claim | Tested here |
|---|-------|-------------|
| C1 | Retrieval: returned documents are topically relevant to the query | Yes (§5.3) |
| C2 | Topic extraction: extracted topics match what domain sources treat as central | Yes (§5.3) |
| C3 | **Prospective signal: topics ranked highly at time *T* are disproportionately those that attracted policy and funding attention after *T*** | **Yes — the core test (§5.1)** |
| C4 | Gap detection: codes flagged as blind spots were genuinely under-addressed | Yes (§5.1, H4) |
| C5 | The CO₂ and cost-saving figures estimate real quantities | **No — see §9.1** |

C3 is the claim the tool actually makes, and the only one that supports a
merit argument. It is deliberately **not** a claim about firm performance: the
tool does not predict whether an organisation prospers, so testing it against
company trajectories would be a construct mismatch.

## 3. Research questions

- **RQ1** Does the tool's topic ranking, computed from a corpus frozen at *T*,
  predict where EU policy and funding subsequently went?
- **RQ2** Does the bridging construct (topics present in *both* the policy and
  the funding corpus) outperform single-corpus topics? This tests the tool's
  central conceptual move rather than the tool as a whole.
- **RQ3** Does the pipeline beat naive keyword frequency? If not, the analytics
  add nothing and the paper should say so.
- **RQ4** What did organisations that took up the highly-ranked topics actually
  do, and how did they fare? (Illustrative — see §5.2 and §9.2.)

## 4. Design in brief

Two tiers. The validation claim rests entirely on Tier A; Tier B is
illustrative and is labelled as such throughout the paper.

- **Tier A — back-test (quantitative).** Freeze the corpus at *T*, run the tool
  blind, record its ranked output, *then* measure subsequent uptake. Unit of
  analysis is the **topic** (expected n ≈ 50–150), not the organisation, which
  is where the statistical power comes from.
- **Tier B — case studies (qualitative).** From a complete register of
  organisations funded under the top-ranked topics, sample by a stated rule and
  trace what they did. Mechanism evidence, not validation evidence.

### 4.1 Two freeze points

| Arm | *T* | Input corpus at *T* | Outcome window |
|-----|-----|---------------------|----------------|
| **A1** | 2009-12-31 | EU policies ≤ 2009 (CELLAR reaches 2004; the current snapshot holds 50 pre-2010 acts) **plus** FP6 and FP7 projects started ≤ 2009 | 2010–2026 (FP7 remainder, H2020, Horizon Europe) |
| **A2** | 2013-12-31 | Policies ≤ 2013 **plus** FP6 and FP7 projects started ≤ 2013 | 2014–2026 (H2020, Horizon Europe) |

Two freeze points give an internal replication. A1 is the stronger test — a
sixteen-year outcome window against A2's thirteen — and A2 is nearly free once
the CORDIS adapter exists.

**A1 was specified as policy-only until WP0 corrected it.** The reasoning was
that the Funding & Tenders API indexes Horizon 2020 onward, so no pre-2010 call
topics are retrievable, and substituting CORDIS projects would leak (§4.2).
What that overlooked is that CORDIS publishes every framework programme back to
FP1: FP6 ran 2002–2006 and FP7 from 2007, so by the end of 2009 those awards
were long public. Projects already funded are legitimate available-at-*T*
information — exactly the "what is already being financed in this area"
signal the tool is meant to surface. A1 therefore runs on both corpora, which
removes the asymmetry between the arms and makes the replication a genuine one.
Running A1 policy-only as well is cheap and is retained as a robustness check,
reported alongside.

**What "the frozen corpus" means.** The corpus must not be defined by the study
queries, or query selection (§5.1 step 2) would be circular. It is instead
built from the **scope keywords already committed** in
`docs/finder/data/snapshot_config.json` — agriculture, mining, bioeconomy,
biomass, soil, circular economy, carbon farming, raw materials, land use, just
transition — which predate this study and define the tool's declared sector
scope, with the arm's upper date bound applied:

```bash
gif finder-data --since 1990-01-01 --until 2009-12-31 --out data/frozen-A1
```

Query selection then measures document frequency *within* that fixed corpus,
and the selected queries are run against the same corpus. Corpus first,
queries second, outcomes last.

**Tooling defect that would breach this (found while drafting).** In
`gif finder-data`, `--since`/`--until` bound the **policy** fetch only;
`fetch_grants()` receives no date arguments. So the command above writes a
`grants.json` containing 2014+ call topics regardless of `--until`. The app is
unaffected (it filters by window client-side), but a frozen corpus directory
would contain post-*T* documents — leakage introduced by tooling rather than
design.

Two consequences:

- **WP1 must fix it** by bounding the grant fetch to the window inside
  `build_snapshot`, with tests. This also fixes the benchmark feature for
  ordinary users, whose historical snapshots currently carry an
  entirely out-of-window grants file.
- **Until it is fixed, WP2 must verify** each frozen corpus before use: assert
  that no document in `policies.json` or `grants.json` carries a date after the
  arm's *T*, and record the assertion output in §8. For A1 the SEDIA-sourced
  `grants.json` is expected to be **empty** after filtering, since that API
  indexes Horizon 2020 onward; A1's grant corpus comes from the CORDIS adapter
  instead, and is asserted against *T* the same way.

Note that tool fixes belong in the public prototype repository, not here; this
repository carries the study, not the instrument.

### 4.2 Leakage — the trap to design out

It is tempting to feed CORDIS **projects** into the tool as the historical
"grant" corpus. That would invalidate the back-test: projects are awarded
*after* the call, so a corpus of projects started after *T* contains outcome
information the tool could not have had at *T*. The ranking would then partly
restate the answer.

The rule that follows is a single one, applied identically in both arms:

> A CORDIS project may enter the input corpus if and only if it **started on or
> before *T***. Projects starting after *T* are outcome data and are excluded
> from the input by the adapter, in code, not by hand.

**Why `startDate` and not the signature date.** The obvious field is
`ecSignatureDate` — a project is knowable once its grant agreement is signed —
and the column exists in both programmes' `project.csv`. WP0 measured it as
**0.0 % populated** in FP6 and FP7 alike (§6.1): present but empty, a trap that
would have turned the rule into a silent no-op had the adapter trusted the
column's existence. `startDate` is populated for 99.1 % of FP6 and 99.6 % of
FP7 projects and is strictly **conservative** for this purpose: signature
always precedes start, so a project starting on or before *T* was certainly
awarded by *T*, while a project signed before *T* but starting after it is
excluded. The filter can therefore drop information the tool could have had,
but it can never admit information the tool could not. Erring that way is the
correct direction for a back-test. Projects with no `startDate` at all —
0.9 % of FP6, 0.4 % of FP7 — are excluded, and the count is reported.

The leak the design must still avoid is the subtler one: measuring outcomes on
the same projects that were fed in. Outcome uptake is therefore computed
**only over projects starting after *T***, so the input and outcome sets are
disjoint by construction.

Note that `startDate` reaching 2018-06-18 in FP7 (§6.1) is not an anomaly —
late FP7 grants and extensions genuinely ran that long — and it means the
filter does real work rather than merely restating the programme's dates.

## 5. Methods

### 5.1 Tier A — back-test

**Query selection (pre-specified).** The ten query sets are derived by rule,
not chosen ad hoc, so that neither the tool's author nor the analyst picks
queries that flatter the result.

The codebook of the BioFairNet WP1/D1.2 literature review supplies the
candidate pool — it is machine-readable at
`docs/finder/data/wp1_codebook.json` and, importantly, was produced
independently of this tool. Its codes are ranked by the number of reviewed
papers in which they appear.

Ranking by paper count alone does not work, and this was tested during
drafting rather than discovered after freezing: the top codes are bare generic
words — `land` (99 papers), `water` (90), `demand` (43), `efficiency` (24) —
and a term like *water* matches EU acts across drinking water, bathing water,
maritime policy and much else. Nor can the query be narrowed by adding
`agriculture`/`mining` as anchors: the tool's multi-keyword semantics are a
**union**, so extra keywords widen the corpus rather than focus it.

The rule is therefore:

1. Take every code in the barriers and drivers dimensions of the codebook.
2. Compute each code's document frequency in the **frozen input corpus** for
   that arm (defined in §4.1 — built from the committed scope keywords, not
   from these codes), **separately for the policy side and the funding side**.
   Discard any code matching more than **20 %** of *either* side — a term that
   broad is not a topic on that side. This filter uses input data only, so it
   introduces no leakage.
3. Discard codes absent from the corpus, and collapse codes whose term sets
   coincide, keeping the higher paper count.
4. Of those remaining, take the **ten with the highest codebook paper count**.
   Each becomes a single-keyword query set.
5. Ties broken alphabetically. The resulting queries, the thresholds and the
   computed per-side document frequencies are recorded verbatim in §8.

**Two seed sets, each matched to the hypotheses it can test.** Step 2 above is
applied in two variants, both fixed before any outcome data is retrieved:

| Variant | Rule | Serves |
|---|---|---|
| **Broad** | as steps 1–5 | H1, H2 |
| **Bridging** | as above, plus: keep only codes present in **both** the policy and the funding corpus | H3, H4 |

The reason is structural rather than convenient. H1 and H2 rank topics by
subsequent uptake and want the widest defensible seed set — ten queries
yielding roughly 150 topics, which is the *n* §4 assumes. H3 and H4 compare
bridge topics against single-corpus ones, and a query term that appears in
only one corpus cannot produce a bridge topic at all, so under the broad rule
those hypotheses would be tested on whatever handful of terms happened to span
both sides.

Measured on the frozen corpora, the broad rule yields queries spanning both
sides for 4 of 10 in A1 and 6 of 10 in A2; the bridging rule yields 8 queries
in A1 and a full 10 in A2, all spanning both sides. Registering one rule for
all four hypotheses would therefore mean either accepting that H3 and H4 rest
on four terms, or halving the seed set for H1 and H2. Declaring both in
advance, with their roles, costs nothing in rigour and is reported as two
pre-specified analyses rather than one plus a rescue.

Both selections are computed from the same frozen corpus in the same run, so
neither is chosen after seeing the other's results.

**Circularity caveat.** These codes also drive the tool's own codebook-coverage
panel, so H4 tests that panel against the vocabulary it is built from — which
is intended (H4 asks whether the blind-spot flag tracks reality) but must be
stated. For the query-selection use the shared provenance is a strength: the
queries are what a BioFairNet researcher would plausibly search for, taken
from the project's own review rather than invented for the study. The keyword
thesaurus (`keyword_thesaurus.json`) is **not** used for selection, since it
was written as part of the tool and would make the test self-referential.

**Procedure.**
1. Generate the frozen corpus: `gif finder-data --since … --until …` for each
   arm; archive the exact JSON with a checksum.
2. Run the tool; record ranked topics, bridge/single-corpus labels, scenarios
   and the codebook coverage panel's blind-spot flags.
3. Commit and tag. Only then retrieve §6 outcome data.

**Outcome measures.** Per topic, within the arm's window:
- *Primary:* EC contribution (€) to projects whose title/objective/euroSciVoc
  classification matches the topic, **as a share of total programme
  contribution in that window** — absolute euros are not comparable across
  FP7/H2020/HE, whose budgets differ by multiples.
- *Secondary:* project count; distinct participating organisations; count of
  subsequent EUR-Lex acts matching the topic.

**Hypotheses and baselines.** Each tested against a pre-specified comparator:

| | Hypothesis | Comparator |
|---|---|---|
| H1 | Tool ranking predicts subsequent uptake | Random topic rankings (permutation test, 10 000 draws) |
| H2 | The pipeline beats naive counting | Raw keyword document-frequency ranking |
| H3 | Bridge topics outperform single-corpus topics | Within-run comparison of the two topic classes |
| H4 | Blind-spot codes show lower subsequent uptake than covered codes | Within-run comparison |

**Analysis (pre-specified).** Spearman rank correlation between tool rank and
subsequent-uptake rank, with bootstrap CIs; top-decile vs median uptake ratio
as the effect size reported in the abstract; permutation tests for H1–H2;
Mann–Whitney for H3–H4. Significance is secondary to effect size — with n in
the low hundreds, a small-but-significant correlation would not support a merit
claim, and the paper should not present one as if it did.

### 5.2 Tier B — case studies

**Sampling frame.** All organisations participating in projects funded under
the top-*k* ranked topics in the arm's first three years. This is a **complete
register**, which is the point: searching the web for "who acted on this"
returns survivors with communications departments and silently drops every firm
that tried the same thing and failed. The register includes the failures.

**Fixing *k* (decided, pre-specified).** The frame should hold **200–600
distinct organisations**. *k* is not set directly, because the number of
organisations per topic is not known until the corpus is frozen; it is derived
by rule:

> Take topics in rank order, accumulating their distinct participating
> organisations, and stop at the smallest *k* whose frame reaches **200**. If
> adding the *k*-th topic would carry the frame past **600**, stop at *k* − 1
> and report the frame size reached.

So *k* is whatever the data makes it, within a band chosen in advance rather
than after seeing which value gives a convenient answer. Both the rule and the
resulting *k* and frame size go into §8. If rank order cannot reach 200
organisations even using every topic, that is reported as a finding about
corpus thinness, and Tier B proceeds on the frame available — it is
illustrative, so a smaller frame weakens the case studies without touching the
Tier A validation claim.

**The frame is FP7 onward, not FP6.** WP0 found FP6's organisation register
largely unpopulated — `organisationID` 1.5 %, `activityType` 3.7 %,
`ecContribution` 4.3 %, `nutsCode` 0.7 % — against 99.7 %, 99.2 %, 94.1 % and
78.3 % for FP7 (§6.1). FP6 participants are, in practice, a name and a country.
That is enough for FP6 to serve as **input** corpus in A1, where only titles,
objectives and money matter, and not enough to stratify or trace a sample from.
Tier B therefore draws on projects funded under FP7 onward in both arms, and
says so rather than reporting a sample silently biased toward the programmes
whose metadata happens to be complete.

**Sampling rule (stated before sampling).** Stratify by CORDIS `activityType`
(PRC private for-profit / HES higher education / REC research organisation /
PUB public body / OTH) and by country; take *n* ≈ 10; **include every sampled
entity that has since dissolved or exited**, up to a third of the sample, and
report attrition as a finding rather than a gap.

Stratification deliberately does **not** use the `SME` flag, although the
design would prefer it and the column exists: WP0 measured it at 0.0 % in both
programmes. Enterprise size therefore cannot be a stratum, and the paper must
not imply the sample is balanced on it. Where size matters for a given case it
is established from the organisation's own filings during the case work and
reported per case, not as a sampling property.

**Assessment.** Per organisation, past (*T*) vs present, across the three
dimensions — within the limits in §9.2.

### 5.3 Retrieval and topic validity (C1, C2)

Secondary, and cheap: **two** domain raters score a stratified sample of ~100
returned documents for topical relevance (precision), and the extracted topics
are compared against independently-derived topic lists — ex-post Commission
programme evaluations and euroSciVoc classifications.

**Rating procedure (decided, pre-specified).** Two raters, so agreement is
measurable rather than asserted. Each rates 60 documents, of which 20 are
common to both — a 20 % overlap of the 100. Relevance is scored on a
three-point scale (relevant / marginal / not relevant) against a written
definition fixed before rating begins. **Cohen's κ** is computed on the overlap
and reported with the precision estimate, whatever it comes to; a low κ is a
finding about topical judgement in this domain, not a result to be suppressed
or re-rated until it improves. Disagreements within the overlap are resolved by
discussion, the resolution is recorded, and precision is reported both before
and after resolution. Raters see documents in randomised order and are not told
each document's rank or whether it came from a bridge topic, so the rating
cannot track the hypothesis under test.

## 6. Data sources

Retrieved **only after** §8 is filed.

| Source | Use | Access | Status |
|--------|-----|--------|--------|
| EUR-Lex / CELLAR SPARQL | Policy corpus at *T*; subsequent acts | Open | Working (in tool) |
| EU Funding & Tenders (SEDIA) | Grant corpus, 2014+ | Open | Working (in tool) |
| **CORDIS** project + organisation datasets (FP1–FP7, H2020, Horizon Europe) | Outcome uptake; input corpus at *T*; Tier B sampling frame | Open, data.europa.eu | Confirmed (§6.1); **adapter to build (§7, WP1)** |
| EU ETS / EUTL | Verified installation CO₂, 2005–2025 | Open, EEA public share | Confirmed (§6.1) |
| Eurostat (SBS, agricultural accounts, NUTS-2 employment, GVA) | Sector/region economic and social context | Open | Confirmed, with caveats (§6.1) |
| GLEIF LEI records | Entity status — survival/dissolution for Tier B attrition | Open | Confirmed (§6.1) |

### 6.1 WP0 — data availability, as measured on 2026-10-30

Verified by `paper/analysis/wp0_probe.py`, run on a GitHub Actions runner
because the development sandbox's egress policy denies every EU host. The
probe only reads; it discovers datasets through the `data.europa.eu` catalogue
API rather than assuming URLs, and checks each file column by column. Figures
below are measured, not quoted from documentation.

**CORDIS.** All archives answer HTTP 200 as CSV zips: FP5 13.1 MB, FP6 12.0 MB,
FP7 33.0 MB, H2020 55.2 MB, Horizon Europe 37.5 MB. The catalogue in fact lists
every framework programme back to FP1 (1984). FP6 and FP7 were read in full and
share one 20-column `project.csv` schema; FP6 nests its files under `csv/`,
FP7 does not, which the adapter must handle.

| | FP6 `project.csv` | FP7 `project.csv` |
|---|---|---|
| Rows (well-formed / ragged) | 9 763 / 330 | 25 022 / 763 |
| `ecMaxContribution`, `objective`, `frameworkProgramme` | 99.4 / 98.3 / 100 % | 100 / 100 / 100 % |
| `startDate` | 99.1 %, 2002-05-22 → 2010-07-12 | 99.6 %, 2007-05-01 → 2018-06-18 |
| `ecSignatureDate` | **0.0 %** | **0.0 %** |
| euroSciVoc classification | present, 30 015 rows | present, 66 986 rows |

Organisation registers, the Tier B sampling frame, differ sharply:

| Field | FP6 `organization.csv` (75 213 rows) | FP7 `organization.csv` (140 064 rows) |
|---|---|---|
| `organisationID` | 1.5 % | 99.7 % |
| `activityType` | 3.7 % | 99.2 % |
| `ecContribution` | 4.3 % | 94.1 % |
| `nutsCode` | 0.7 % | 78.3 % |
| `vatNumber` | 0.7 % | 72.1 % |
| `SME` | 0.0 % | 0.0 % |
| `country` | 99.2 % | 99.6 % |

**Eurostat.** Regional GVA (`nama_10r_3gva`) and regional employment
(`nama_10r_3empers`) answer as JSON-stat, but their NACE dimension carries only
15 aggregates — agriculture is `A`, while mining is buried inside `B-E`, so
mining cannot be isolated regionally from these. Structural business statistics
under the current code `sbs_ovw_act` hold **2022 onward only** and are therefore
useless for a 2009 or 2013 baseline; the discontinued `sbs_na_sca_r2` and
`sbs_na_ind_r2` do answer for mining at NACE B08 and span **2005–2020**. The
regional series `sbs_r_nuts06_r2` offers 101 NACE codes including B05–B09 but
only five indicators (`V11210`, `V13320`, `V16110`, `V91290`, `V94310`) and
ends in 2020. Agriculture is excluded from SBS altogether, so the agricultural
half of the scope uses the economic accounts `aact_eaa01` (dimensions `am_item`,
`indic_agr`, `unit`) and farm labour `aact_ali01` (`THS_AWU`), both answering
for 2009.

**GLEIF.** The LEI API returns `entity.status` (ACTIVE/INACTIVE) and
`registration.status` with no credentials, and its fulltext filter searches by
name, which is how CORDIS organisations will be matched in the absence of a
shared identifier.

**EU ETS.** The dataset is *European Union Emissions Trading System (EU ETS)
data from the Union Registry*, EEA, covering 2005–2025. Its advertised
`access_url` is not a file but a Nextcloud share page whose listing is drawn by
JavaScript; the file is reachable without a browser by PROPFIND against
`https://sdi.eea.europa.eu/datashare/public.php/webdav/<folder>/` using the
sharing token embedded in that page. The installation-level table is
`CITL_cube_final_version83_*.xlsx` (3.7 MB), beside an activity-code
translation table and the EEA's own data-quality note. The EEA's GeoNetwork
record API returns HTTP 500 and the old data-viewer URL is dead, so the
WebDAV route is the one the adapter should use — and because the token can
rotate, it must be re-read from the share page rather than hard-coded.

**Consequences for the design** — each worked into the sections named:

1. **Arm A1 is no longer policy-only** (§4.1, §4.2). FP6 and early FP7 awards
   were public knowledge at the end of 2009, so A1 gains a real grant corpus.
2. **The available-at-*T* rule uses `startDate`, not `ecSignatureDate`** (§4.2),
   because the signature column is empty for both old programmes.
3. **Tier B draws on FP7, not FP6** (§5.2), and stratifies by `activityType`
   rather than the SME flag, which is empty everywhere.
4. **Mining cannot be tracked regionally** through the national-accounts series
   (§9.2); it is tracked nationally via `sbs_na_sca_r2`.

### 6.2 How the policy corpus is built

The policy side is not simply "whatever EUR-Lex returns for the scope
keywords". Two construction rules apply, both recorded in every snapshot and
corpus manifest so a corpus states what it was willing to include. Appendix A.2
gives the evidence that made them necessary and what they cost.

**Routine instruments are excluded.** Thirteen title fragments mark the
Commission's standing market administration: *standard import value*, *world
market price*, *export refund*, *import duties*, *import duty*,
*representative price*, *minimum selling price*, *allocation coefficient*,
*import licence*, *export licence*, *production levy*, *invitation to tender*,
and *corrigendum*. Each names an instrument type rather than a subject, so the
rule removes a kind of act and not a topic. It is applied inside the SPARQL
query: these acts are also the most recent, so with `ORDER BY DESC(date) LIMIT
n` they would consume the whole result budget and filtering afterwards would
leave a handful of acts per period.

An act excluded this way is not a policy an organisation can align with, which
is what the tool is for — the entry price of pears is re-published every few
days. A reader who disagrees can see the patterns and re-run without them;
`gif freeze` takes the filter off on request.

**Acts carry an excerpt of their own text.** CELLAR serves the act by CELEX, so
each document gets roughly 600 characters of its opening recitals in addition
to its EuroVoc descriptors. The opening says what an act is for; the operative
articles that follow are long, repetitive and far less discriminating.

Enrichment is best-effort and every outcome is counted. Old acts exist only as
scans, some have no English expression, and CELLAR answers 404 for a few CELEX
numbers that SPARQL hands out — 31 of 148 in arm A1. An act that cannot be
enriched keeps the summary it had. A corpus enriched for only part of its
documents without saying so would be worse than one not enriched at all,
because the thin part would read as an absence of topic rather than an absence
of text.

**Requiring a minimum number of EuroVoc descriptors is available and not
used.** It was measured — 15 acts lost at a threshold of two, 22 at four — and
rejected, because enrichment addresses the same weakness without discarding
real acts.

## 7. Work packages

- **WP0 — feasibility. Done, 2026-10-30.** All four outcome sources confirmed
  reachable without credentials and checked field by field; findings and the
  four design changes they forced are recorded in §6.1. Probe:
  `paper/analysis/wp0_probe.py`, run by `.github/workflows/wp0-probe.yml`.
- **WP1 — tool work (on the public repository's `main`, not here).**
  (a) Fix the date-window defect in `build_snapshot` (§4.1) so a frozen corpus
  cannot contain post-*T* documents, with tests.
  (b) `gif cordis`: ingest FP6/FP7/H2020/HE projects and organisations into the
  finder's document shape, enforcing the available-at-*T* restriction of §4.2
  in code, with tests. Permanently extends the tool's coverage below 2014 — a
  contribution in its own right. WP0 fixes three details in advance: FP6 nests
  its CSVs under `csv/` while FP7 does not; the date filter must key on
  `startDate`, since `ecSignatureDate` is empty; and the loader must tolerate
  ragged rows (330 of 10 093 in FP6, 763 of 25 785 in FP7) rather than assume a
  clean CSV.
- **WP2 — freeze and pre-register.** Generate both corpora, run the tool, commit
  outputs with checksums, file §8, tag the repository.
- **WP3 — outcomes.** Retrieve and link outcome data; compute §5.1.
- **WP4 — Tier B.** Sample and trace case studies.
- **WP5 — write-up.** Paper, figures, FAIR data release (Zenodo, consistent with
  the repo's existing release workflow).

## 8. Pre-registration

Filed on OSF before WP3, and generated from this file so the two cannot drift.
Frozen content: research questions and hypotheses (§3, §5.1); the query
selection rule and the resulting queries; the tool version and commit hash;
the frozen corpora checksums; outcome measures and their normalisation;
comparators; the analysis plan including tests and effect sizes; the Tier B
sampling rule.

**Deviation policy.** Any departure from the frozen plan is recorded in a
dated appendix to this file with its reason, and reported in the paper as a
deviation. Analyses not pre-specified are reported as exploratory.

**The registration is public, not embargoed** (§11). An earlier draft planned
an embargo to reconcile registration with confidentiality; the study is open,
so there is nothing to reconcile and the registration is readable from the day
it is filed.

What that changes is only who can check the dates, and the answer is now
anyone. What it does not change is the ordering, which is the whole point.
**A registration filed after the outcome data has been seen is worthless
however it is dated.** Working in the open makes this easier to verify and no
easier to fudge: the registration, the corpus manifests and the recorded tool
output all carry timestamps a reader can inspect, so the claim that the
ranking preceded the outcomes stands or falls on the record rather than on our
word. The ordering in §4.2 and in `paper/README.md` is not negotiable.

## 9. Limitations — what this study cannot claim

### 9.1 The tool's own metrics are not validated
The indicative CO₂ abatement and cost-saving figures are assumption-based
heuristics with declared parameters (`docs/finder/data/co2_assumptions.json`),
not estimators fitted to data. This study does not validate them and the paper
must not present them as validated. At most their plausibility is bounded
against published ex-post evaluations for a handful of completed projects — a
sanity check, reported as such.

### 9.2 The economic dimension is not firm-level
No ORBIS/Amadeus licence is available, so firm financial accounts are out of
reach. The substitution, and its cost:

| Dimension | What we can measure | What we cannot |
|-----------|--------------------|----------------|
| Economic | Entity survival/status (GLEIF `entity.status`); subsequent EU funding received (CORDIS `ecContribution`); national sector turnover and enterprise counts for mining, NACE B08, 2005–2020 (`sbs_na_sca_r2`); agricultural output (`aact_eaa01`) | Firm revenue, margin, productivity |
| Social | Regional employment by NACE aggregate (`nama_10r_3empers`, NUTS-2); farm labour in annual work units (`aact_ali01`); project-reported social outcomes | Firm-level employment quality, wages |
| Environmental | Verified installation CO₂ 2005–2025 (EEA Union Registry extract) — but only for ETS-covered installations, which excludes most agricultural SMEs | Firm-level footprint for non-ETS entities |

Two further boundaries were established by WP0 rather than assumed:

- **Mining has no regional economic series.** The NUTS-2 national-accounts
  tables resolve NACE only to 15 aggregates, in which mining is absorbed into
  `B-E` alongside all manufacturing, energy and water. Mining is therefore
  reported **nationally**; only agriculture, which is its own aggregate `A`,
  can be reported regionally. Any regional claim in the paper must be confined
  to the agricultural cases.
- **The structural business series ends in 2020** and the current replacement
  starts in 2022. Where a case needs sector context after 2020 there is a
  two-year hole and a break in the series across it, so post-2020 sector
  context is read from the enterprise's own reporting, flagged as such.

Tier B therefore reports **trajectory and survival** rather than profitability.
This is a real limitation; it is arguably also more robust, since survival is
observed rather than self-reported.

### 9.3 No causal attribution at organisation level
2009–2026 contains the financial crisis, COVID, the energy price shock and
CBAM. Organisation-level change over that span is dominated by those events.
Tier B traces mechanisms and describes trajectories; it does not attribute
outcomes to scenario alignment, and the paper says so explicitly.

### 9.4 Scope
Agriculture and mining, EU level, English-language sources only — matching the
tool's scope and the WP1/D1.2 review. National and regional instruments are
outside this study.

## 10. Open decisions

1. Target journal, which affects framing and length. **Deferred by decision**
   until the validations are finished.
2. Author list and contributions. **Deferred by decision**, as above.

Settled since v0.1:

- ***k* for Tier B sampling** — frame target 200–600 distinct organisations,
  *k* derived by the rule in §5.2.
- **Raters for §5.3** — two, with a 20 % overlap and Cohen's κ.
- **Publication of the study material** — see §11.

## 11. Everything is public

**Decision, superseding the one below.** The study is conducted in the open:
protocol, pre-registration, frozen corpora, analysis and results all live in
the public repository as they are produced. Nothing is withheld until
submission.

The consequence worth stating is for §8. An open study does not need an
embargoed registration — the registration can be public from the moment it is
filed — but the **ordering** it enforces matters more here, not less. Working
in the open means the dates are checkable by anyone: the registration, the
corpus manifests and the recorded tool output are all timestamped where a
reader can see them, so a claim that the ranking preceded the outcome data can
be verified rather than taken on trust. The discipline in §4.2 and in
`paper/README.md` is unchanged and is not negotiable.

What this costs, recorded so it is a choice and not an oversight: anyone
reading this can run the same study. The protection against being scooped is
the registration date and the work itself, not secrecy.

### 11.1 The earlier decision, and why it was reversed

For the record, since a reader will find it in the history. Study material was
initially to be kept non-public until submission, on the reasoning that the
protocol, hypotheses, selection rule and frozen corpora describe a result
nobody has published, and that a reader could run the same study faster. The
instrument was to stay public either way — it is a Horizon Europe deliverable
and there was no case for hiding it — so the split was between the tool and the
study built around it.

Two things undid it in practice. The material was already public before the
decision was taken: nine commits from `dd84ea7` to `38c66e4` on 2026-10-30,
plus eight public Actions runs carrying the probe output, and removing them
would have reduced discoverability without retracting anything already
fetched. And the private repository the study would have moved to could not be
reached: the GitHub App serving these sessions is scoped to public
repositories, so every session would have faced the same obstacle while
WP2-WP5 all handle study data.

Rather than keep a confidentiality rule that the setup could not enforce, the
study is open. That is the honest position: priority rests on a public,
timestamped registration, not on material having been secret.

## Appendix A — changes made before pre-registration

Dated record of every change to the plan above, as §8 requires. All of these
predate the filing of §8 and none involved retrieving outcome data, so they are
revisions to a draft rather than deviations from a registered plan. They are
recorded here because the reasoning is part of the method, and because a reader
comparing this file to its history should not have to reconstruct why it moved.

### A.1 2026-10-30 — WP0 findings (§6.1)
Four design changes forced by what the data actually contains: arm A1 gains a
grant corpus because CORDIS reaches back to FP1; the available-at-*T* rule keys
on `startDate` because `ecSignatureDate` is empty in FP6 and FP7; Tier B draws
on FP7 onward because FP6's participant register is unusable; mining is
reported nationally because the regional accounts cannot isolate it.

### A.2 2026-11-20 — the policy corpus was mostly not policy
The first frozen corpus was built, the tool run on it, and the output recorded.
That exercise is what exposed the problem, which is the purpose of running it.

**What was found.** In arm A1, **110 of 148 acts (74 %)** were routine market
administration — standard import values for fruit and vegetables, re-fixed
every few days as a fresh regulation. The term `standard` matched 77 of 148
acts for that reason alone. Searching EUR-Lex for "agriculture" returns these
in overwhelming preference to policy instruments.

A second, compounding problem: a policy document carried only its title and its
EuroVoc descriptors as searchable text, a few dozen words, against a funded
project's objective. Ten codebook query terms matched 679 projects and
essentially no acts, so anything comparing the two corpora was measuring
metadata rather than policy, and H3 and H4 had nothing to test.

**What changed.** Thirteen title fragments now exclude routine instrument types
in the SPARQL query (§6.2); acts carry an excerpt of their own text fetched
from CELLAR; and the specificity filter in §5.1 step 2 is applied per side,
because a corpus-wide ratio diluted by the larger side had let `regulation`
through at 143 of 148 acts.

**Effect, measured.** Corpus size held at 148 acts — the per-period budget
refills with substantive acts rather than shrinking — while routine acts went
to zero and coverage reached back to 1994 instead of starting at the newest
price notice. 117 of 148 acts (79 %) yielded readable text. Queries spanning
both corpora went from 1 of 10 to 4 of 10 in A1, and the bridging seed set from
1 query to 8 in A1 and 10 in A2. `standard` now matches 6 acts rather than 77.

**What it costs.** The filter is a judgement about what counts as policy, and it
is auditable rather than hidden: the patterns are recorded in every snapshot and
corpus manifest. Each fragment names an instrument type and not a subject, so
it removes a kind of act rather than a topic — but a reader who disagrees with
the judgement can see exactly what was dropped and re-run without it. Requiring
a minimum number of EuroVoc descriptors was measured (15 acts lost at ≥2, 22 at
≥4) and **not adopted**: act-text enrichment addresses the same weakness
without discarding real acts.

### A.3 2026-11-20 — two seed sets instead of one (§5.1)
Declared in advance, each matched to the hypotheses it can test, for the reasons
and with the figures given in §5.1.

### A.4 2026-11-20 — the study is public (§8, §11)
Confidentiality until submission was replaced by working in the open. The
registration is public rather than embargoed; the ordering it enforces is
unchanged.

### A.5 2026-11-20 — completed for filing (pre-registration §4, §5, §7.1, §9.1)
Three gaps found while preparing the filing, closed before it:

- **Bridging-set output had not been recorded.** The benchmark run recorded the
  tool on the broad seed set only, so the four bridging-only codes (*storage*,
  *collection*, *monitoring*, *land use*) that seed H3 and H4 had no recorded
  output. Recorded by `.github/workflows/record-bridging.yml` over the archived
  corpora, after verifying them against their manifests, with the tool at the
  manifests' commit. No re-fetch; the input is unchanged.
- **Blind-spot flags were recorded only as displayed.** The codebook panel
  renders 12 codes per dimension; the tool computes all 87, and H4 compares
  exactly those. The recorder now keeps the tool's own full computation
  (recorder change only; the app is at the manifests' commit), and all four
  recordings were re-made by `.github/workflows/record-full-coverage.yml`,
  which commits nothing unless every previously recorded field comes out
  identical.
- **How runs combine into units was unstated.** Pre-registration §7.2 now fixes
  it: ranked lists for H1/H2, distinct topics for H3 and the effect size,
  codebook codes for H4.
- **Inference criteria were unstated.** One-sided tests at α = 0.05,
  Holm–Bonferroni across the four hypotheses within each arm, and the handling
  of topics with no uptake and projects with no recorded contribution, are now
  fixed in pre-registration §7.1.
- **"No outcome data retrieved" overstated it.** The CORDIS files containing the
  post-*T* projects were downloaded and their field completeness inspected in
  WP0; no outcome measure was computed. Pre-registration §9.1 now says exactly
  that.

## Appendix B — after registration

### B.1 2026-11-20 — filed, then the form corrected the same day
Filed on OSF at 2026-11-20T08:27:36Z, public,
[doi:10.17605/OSF.IO/QC2SP](https://doi.org/10.17605/OSF.IO/QC2SP). Read back
through OSF's public API by `.github/workflows/check-registration.yml`, the form
differed from the pre-registration in four places:

- it certified that the authors had not accessed the data, which §9.1 says is
  not so;
- the explanation field was empty;
- the sample size field repeated its rationale;
- four fields were empty;
- no files were attached, although one field said they were.

The cause was a newer template than the filing guide assumed. The correction is
an OSF Update with a stated justification (`paper/OSF_UPDATE.md`), plus a public
deposit of the registered files linked as a resource. No hypothesis, measure,
test, threshold or exclusion changed. Every corrected field matches the
pre-registration at tag `prereg-v1`, and no outcome data had been retrieved
when it was made.

Update 1 was approved at 2026-11-20T09:28:45Z. The registered files were
deposited on Zenodo,
[doi:10.5281/zenodo.24392976](https://doi.org/10.5281/zenodo.24392976),
published 2026-11-20T09:45:28Z and linked as a resource. Read back, the
published files hash exactly as registered, and all 17 files inside the zip are
byte-identical to `paper/data/` at the tag. Update 1 had been submitted from an
earlier draft of the guide, before the deposit moved to Zenodo. It left one
field claiming the files were attached and naming an OSF project, and one field
empty. A second update replaces that field whole (`paper/OSF_UPDATE.md`,
"Second update").

### B.2 2026-11-20 — operational definitions, fixed before outcome retrieval
The registration fixes the measures and tests. It leaves some mechanics open,
and these are fixed here, committed together with the code that implements
them (`paper/analysis/wp3_outcomes.py`, `wp3_analysis.py`, tested in
`test_wp3.py` on synthetic data), before any outcome data was retrieved. The
code was also run once on the real recorded output with **randomly generated**
outcome values, to check that it runs on the real file structure. Those fake
values were not kept, and every test came out null on them, as it should.

**Outcome population.**
- All FP7, H2020 and Horizon Europe projects in the CORDIS bulk archives as
  downloaded at run time, whose `startDate` falls in the arm's window
  (A1 2010-01-01 – 2026-12-31, A2 2014-01-01 – 2026-12-31). Archive SHA-256s are
  recorded.
- No keyword filter: the denominator is total programme contribution in the
  window (registration, "Indices").
- Projects without a start date cannot be placed in a window; they are
  excluded and counted. Repeated project ids are kept once.

**EC contribution.** `ecMaxContribution`. An empty or non-numeric value is
missing, treated as €0 in sums (registration, "Missing data") and counted.

**Matching.**
- The tool's `term_pattern` at commit `8ff0b35`, imported rather than
  reimplemented.
- It is applied to the title, the full objective and the euroSciVoc titles.
- A topic is matched on its own term; a code on its codebook terms.
- The leading-only boundary means *land* also matches *landscape*: that is the
  registered rule, applied as registered.

**Organisations.** Distinct CORDIS `organisationID`, or the case-folded
organisation name where the identifier is empty.

**Acts.**
- Built exactly as the input corpus was: `fetch_policies` with the frozen
  keywords, routine-act exclusion, no EuroVoc threshold, act-text enrichment,
  and the 150-act budget over five-year slices, for the outcome window.
- It is a sample, not a census, and serves only the secondary measure.
- A partial answer from EUR-Lex aborts the run.
- Acts are matched on title and summary.

**Direction.** ρ is computed between the tool's *score* (−rank) and uptake, so a
positive ρ means the tool's top topics took up more funding.

**Undefined lists.**
- A list whose outcome is identical for every topic carries no ranking to
  predict. It is excluded from H1/H2 and counted.
- For H2, a list where either ρ is undefined is excluded and counted.

**p-values.** Permutation and sign-flip p = (1 + #{null ≥ observed}) / (1 + N),
with N = 10 000. Mann–Whitney is SciPy's, one-sided.

**Headline effect size.**
- The *top decile* is every term that holds rank ≤ ⌈0.1 × list length⌉ in at
  least one H1 list.
- The ratio is the median uptake of the top decile over the median uptake of
  all terms in those lists.
- If the latter median is 0, the ratio is undefined: both medians are
  reported, and no substitute measure takes its place in the abstract.
- 95 % CI: percentile bootstrap over terms.

**H3/H4 effect.** P(a > b) + ½ P(a = b) (= U / n_a n_b), with a percentile
bootstrap CI resampling within groups.

**Secondary measures.** Project count, organisations and acts. The mean
within-list ρ is reported descriptively, with no tests.

**Seeds.** A1 20091231, A2 20131231.

**One shot.**
- `.github/workflows/wp3-outcomes.yml` refuses to run if outcome files already
  exist.
- It commits the outcome data, then the analysis, as separate commits.
- If a defect is found afterwards, the fix is a reported deviation, and both
  the original and the corrected results are published.

### B.3 2026-11-20 — the registered run
`wp3-outcomes.yml` ran once, from commit `f91baa6`. The analysis code is
unchanged since the freeze at `6c62356`; the only later change is the
workflow's trigger. Outcome data was retrieved at 2026-11-20T10:34:12Z and
committed (`12d1fcb`) before the analysis was run and committed (`e372d0b`).
There were no deviations from §7 or B.2.

Two properties of the outcome data are recorded here because they bear on
reading the results, not because anything was changed:

- **The A1 act sample starts at 2012-12-10, not 2010-01-01.** The registered
  construction takes the newest 37 acts in each five-year slice, so the first
  slice is cut short. This affects only the secondary act measure.
- **The tool's topic lists include generic words** (*will*, *develop*, *part*,
  *aims*), which match most outcome projects. They are single-corpus topics,
  not bridge topics, and are kept: no topic is removed after outcome data is
  seen (registration, "Data inclusion and exclusion").

## Appendix C — exploratory analyses (after the registered results)

Not registered, and labelled exploratory wherever they are reported. Each is
specified here and committed before it is run, so its method was not chosen
from its output. Its output was not seen when the method was written; the
registered results were.

### C.1 2026-11-20 — do H3 and H4 survive controlling for term frequency?
**Why.** Bridge topics occur in both input corpora, and blind-spot codes occur in
neither. Both properties go with how common a term is, and common terms also
match more later projects. H2 found raw frequency ranking at least as well as
the tool. So the registered H3/H4 effects might measure the persistence of
common vocabulary rather than anything the classification adds.

**Control variable.** Each unit's document frequency in the full frozen corpus
of its arm: policy and funding sides together, all documents. It is computed
with the tool's own `gif.codebook_queries.document_frequency` at `8ff0b35`, the
function that selected the queries. A topic uses its own term; a code uses its
codebook terms. This uses input data only.

**Statistic.**
- Partial Spearman correlation between class and primary uptake, controlling
  for input frequency. Uptake and frequency are rank-transformed (average ranks);
  class is the 0/1 indicator (H3: bridge = 1; H4: blind = 1). Uptake ranks and
  class are each residualised on frequency ranks by least squares; the residuals
  are correlated.
- Expected sign: positive for H3, negative for H4.
- p, one-sided in that direction: permute class within frequency terciles
  (strata by frequency rank), 10 000 draws, p = (1 + #{null at least as
  extreme}) / (1 + N).
- 95 % CI: percentile bootstrap over units, 10 000 resamples.
- Seeds: A1 20091232, A2 20131232.
- Same units as the registered H3/H4: bridging seed set, blind vs covered,
  "neither" left out.

**Also reported, descriptively.**
- Spearman ρ between input frequency and uptake.
- Each class's frequency range, and its count in each tercile.
- P(a > b) within each tercile.

**If the classes do not overlap in frequency** — for example, every blind-spot
code has frequency 0 and every covered code more — the effect cannot be
separated from frequency with these data. That is reported as the finding,
and no other model is tried in its place.

**Result (run 2026-11-20, from `d9a141c`; exploratory).**
`results/exploratory/FREQUENCY_CONTROL.md`:
- Input frequency alone tracks later uptake strongly: ρ 0.69–0.81.
- **H3 keeps a modest effect beyond frequency** in both arms. Partial r =
  0.16 [−0.03, 0.34] in A1 and 0.19 [0.02, 0.36] in A2, one-sided p ≈ 0.04 in
  each. The advantage is largest among rare terms and fades among common ones.
- **H4 cannot be separated from frequency.** Covered codes sit almost entirely
  in the top frequency tercile, and blind spots in the lower two. Partial r is
  near zero, with wide intervals. As specified, that is reported as the
  finding, and no other model replaces it.


### C.2 2026-12-02 — is the bridge advantage more than presence on the funding side?
**Why.** Uptake is measured in CORDIS. A bridge topic must occur on the funding
side of the input corpus, which is also CORDIS-derived, so the H3 advantage
might only show that terms already present in funded projects keep appearing in
them. C.1 controlled for frequency pooled over both sides, so it cannot separate
the two. It was raised in internal review and is
specified here before it is run.

**Groups.** The same units as the registered H3 (distinct topics of the
bridging seed set), split by the lists the tool recorded:
- *bridge*: listed as a bridge topic in any run (as registered);
- *grant-listed*: never a bridge topic, listed in at least one grant list;
- *policy-only*: never a bridge topic, listed only in policy lists.

**Control variables.** Each unit's document frequency on each side of its arm's
frozen corpus, separately: funding side and policy side. Computed with
`gif.codebook_queries` at `8ff0b35`, as in C.1.

**Statistics** (exploratory, one-sided in the H3 direction):
1. Bridge vs grant-listed: P(bridge > grant-listed) and a one-sided
   Mann–Whitney test, with the registered procedure (`wp3_analysis.test_groups`).
2. Bridge vs all non-bridge topics: the C.1 partial Spearman correlation, but
   controlling for **funding-side** frequency instead of pooled frequency.
   Permutation within funding-side frequency terciles, bootstrap 95 % CI.
3. The same partial correlation restricted to bridge vs grant-listed topics.
4. Descriptive only: P(grant-listed > policy-only); group sizes; each group's
   funding-side frequency range and tercile counts.
- 10 000 draws; seeds A1 20091235, A2 20131235.

**Reading the result, fixed in advance.** If statistics 1–3 are near chance
(P near 0.5, partial r intervals spanning zero) in both arms, the bridge
advantage is reported as explained by funding-side presence. If they stay in
the H3 direction, the bridge label is reported as adding information beyond
funding-side presence. Mixed results are reported as mixed. The C.1 rule on
non-overlap applies: if the groups do not overlap in funding-side frequency,
the effect is reported as not separable.

**Result (run 2026-12-02, from `eec855f`; exploratory).**
`results/exploratory/SIDES_CONTROL.md`:
- **Bridge topics did no better than grant-listed topics.** P(bridge >
  grant-listed) = 0.52 [0.38, 0.66] in A1 and 0.54 [0.42, 0.66] in A2;
  one-sided p 0.39 and 0.25. Median uptake shares were 0.093 vs 0.089 and
  0.086 vs 0.067.
- **Controlling for funding-side frequency, no interval excludes zero.**
  - Bridge vs all non-bridge topics: partial r 0.19 [−0.01, 0.37] and
    0.15 [−0.03, 0.32]; p 0.075 and 0.22.
  - Bridge vs grant-listed topics: 0.10 [−0.13, 0.31] and 0.14 [−0.08, 0.34];
    p 0.11 and 0.08.
- **Policy-only topics took up almost nothing** (median share below 0.0002).
  Grant-listed topics beat them 0.92 and 0.85 of the time.
- **Reading, by the rule fixed above:** statistics 1–3 are near chance, with
  every interval spanning zero, in both arms. The H3 advantage is therefore
  reported as explained by funding-side presence. The point estimates of 2 and
  3 lean in the H3 direction, so a small contribution of the bridge label
  cannot be excluded, but these data cannot detect one.

### C.3 2026-12-02 — sensitivity of the registered tests to whole-word matching
**Why.** Uptake is matched with a leading word boundary only (registered), so
*land* also matches *landscape* and *landings*; the relevance check found such
errors (B.9). Raised in internal review.
Specified here before it is run.

**Method.** Recompute the primary and secondary project measures for every
topic and code with `\b` on both sides of each term, everything else as
registered: the same archives (downloaded afresh, checksums recorded), windows,
units and code (`wp3_outcomes.run` with `gif.cordis.term_pattern` replaced by
the whole-word version, acts not refetched). The act counts are copied from the
registered outcome files, so the secondary act measure is unchanged. Then run
`wp3_analysis.analyse_arm` unchanged, with the registered seeds, on the new
outcome files. Report the four registered tests side by side with the
registered ones, and how many projects each topic matches under both rules.

**Reading.** Descriptive robustness only. If a registered conclusion changes
direction or loses support under whole-word matching, that is reported as a
dependence on the matching rule.

**Result (run 2026-12-02 on a GitHub runner, from `0789f8c`; exploratory).**
`results/exploratory/wholeword/WHOLEWORD.md`:
- **Every registered conclusion holds.** H1: mean ρ 0.02 [−0.12, 0.18] and
  −0.01 [−0.14, 0.13], not supported. H2: Δρ −0.10 [−0.19, −0.03] and −0.07
  [−0.22, 0.04], not supported. H3: P(bridge > single) 0.70 [0.61, 0.79] and
  0.71 [0.63, 0.79], supported. H4: P(blind > covered) 0.15 [0.06, 0.27] and
  0.11 [0.03, 0.23], supported. The headline ratio was 1.65 [0.84, 3.13] and
  1.70 [0.92, 4.54].
- **Matching changes short prefixes most.** *land* matched 4 589 projects in
  the A1 window under the registered rule and 1 608 under whole-word matching;
  *transport* 5 738 and 4 576. The median topic's project count is unchanged,
  and 57 (A1) and 58 (A2) topics match exactly the same projects.
- Whole-word matching does not resolve sense: *mining* matches the same 1 020
  A1 projects under both rules.

### C.4 2026-12-02 — the registered ranking tests by list type, and the stop-list fix
**Why.** H1 and H2 pool policy, grant and bridge lists, which the tool orders
by different rules. And the post-registration stop-list fix
(B.5) removed words from the tool's vocabulary; whether any registered unit is
affected should be stated.

**Method, descriptive only.**
1. The registered H1 and H2 statistics (`wp3_analysis.list_rhos`,
   `tool_score`, `frequency_score`, primary measure) computed separately for
   policy, grant and bridge lists of the broad set: number of lists, mean ρ
   (H1) and mean Δρ (H2), with percentile bootstrap 95 % intervals over lists
   (10 000 resamples; seeds A1 20091236, A2 20131236). No p-values.
2. The number of distinct terms in the recorded lists (broad and bridging sets)
   that the stop list at `93b68ff` removes and the one at `8ff0b35` does not,
   with the terms listed. Stop lists are read from `docs/finder/analytics.js`
   at both commits.

**Result (run 2026-12-02, from `0789f8c`; descriptive).**
`results/exploratory/LISTTYPES.md`:
- **No list type shows a reliable ranking signal.** Mean ρ with later uptake:
  policy lists 0.18 [−0.06, 0.46] and 0.12 [−0.14, 0.40] (3 and 4 lists);
  grant lists −0.06 [−0.20, 0.10] and −0.12 [−0.27, 0.02] (10 each); bridge
  lists 0.11 [−0.31, 0.52] and 0.06 [−0.20, 0.50] (2 and 3).
- **The H2 shortfall comes from the policy lists.** There, ranking by two-sided
  frequency beat the tool by Δρ −0.48 [−0.83, −0.12] and −0.53 [−0.89, −0.16];
  in grant and bridge lists the difference is near zero.
- **The stop-list fix touches eight recorded terms per arm** (*will*, *may*,
  *develop*, *aims*, *part*, *research*, *however*, *agriculture research*;
  *one* instead of *may* in A2). Six (A1) and five (A2) are H3 units, none of
  them a bridge topic.
### B.4 2026-11-20 — Tier B frame: a deviation, decided before sampling
**What broke.** Registration §8 builds the frame by accumulating top-ranked
topics until 200–600 organisations. With topics matched on their term alone,
as in Tier A, a single topic already brings thousands of organisations. For
example, *land* matches projects with 12 241 organisations in A1, and only 47
of 162 topics stay under 600 over the whole window. The rule as written stops
at *k* = 0, leaving an empty frame. This was found by reading the registered
outcome counts, before any frame was built or any organisation looked at.

**Decision (by the PI, 2026-11-20).** A Tier B unit is a topic **as the tool
offered it inside a query run**. This is a dated deviation from registration
§8, reported in the paper as one. Tier B was never part of the validation
claim.

- **Units.** (query, topic) pairs from the broad seed set's **bridge** lists,
  the list the tool shows by default. A topic identical to its query is skipped.
- **Order.** By rank within its list. Equal ranks are ordered by the
  registered query order (§5).
- **Matching.** A project belongs to a pair if its title, objective or
  euroSciVoc labels match **both** the query and the topic, by the registered
  rule (`term_pattern` at `8ff0b35`).
- **Projects.** FP7, H2020 and Horizon Europe, starting in the arm's first three
  outcome years: A1 2010-01-01 – 2012-12-31, A2 2014-01-01 – 2016-12-31.
- **Frame.** Distinct organisations (as in B.2) across the pairs, accumulated
  in order until the frame holds at least 200. A pair that would carry it past
  600 stops the accumulation before that pair. If the first pair alone exceeds
  600, it is used alone and its size reported. If every pair together stays
  under 200, the frame is what they give, and that is reported.
- **Sample.** n = 10: five per arm.
  - Within an arm, the five are allocated across CORDIS `activityType` in
    proportion to the frame, by largest remainder.
  - Within a type, organisations are taken in a seeded random order
    (A1 20091233, A2 20131233), skipping a country already in that arm's sample
    while another country is still available.
  - Each organisation's type is the one most often recorded for it in the frame.
  - The complete random order is kept as the **reserve list**.
- **Dissolution.** A sampled organisation that has since dissolved or exited
  stays in the sample. If more than three of the ten turn out to have done so,
  the excess, latest in draw order, is replaced by the next reserve of the same
  type, and the replacement is reported.
- **Data per sampled organisation.** Every CORDIS participation (FP7 onward)
  with its EC contribution; GLEIF records matching its name and country, as
  candidates only. Status is established during the case work, not
  automatically.

`paper/analysis/wp4_tierb.py` implements this and is committed with it.

### B.5 2026-11-20 — a tool change after registration
The registered results showed the tool's topic lists headed by filler words:
*will*, *develop*, *part*, *aims*. The stop list was extended on the tool
branch (`93b68ff`) with modal verbs, connectives and research-proposal
boilerplate, and a browser test now guards it. The change postdates
registration. Every registered result, the exploratory C.1 and the Tier B
frame use the tool at `8ff0b35`, so none of them is affected. The paper reports
the defect as a finding of the validation.

### B.6 2026-11-20 — Tier B re-drawn within scope (a second deviation, after seeing the first draw)
**What the first draw showed** (`results/tierb/`, `05a7eac`).
- In both arms the first (query, topic) pair, *management* within
  *efficiency*, exceeded 600 organisations alone and so formed the whole frame:
  1 883 organisations in A1, 2 171 in A2.
- Neither term is specific to the study's scope. Four of the ten sampled
  organisations work outside agriculture and mining: a wool mill, a boiler
  maker, a space solar-cell maker and a nuclear research institute.
- The A1 sample also contained Universität Bayreuth, the PI's institution.

**Decision (by the PI, 2026-11-20).** This was decided **after** the first draw
had been seen, which is why both draws are published and the paper says so.
Everything else in B.4 is unchanged.
- **Scope.** Frame projects must also match the frozen corpus's own scope
  keywords, the filter that built the input corpus: *agriculture, mining,
  bioeconomy, biomass, soil, circular economy, carbon farming, raw materials,
  land use, just transition*. It is applied with the registered rule to the
  same text (title, objective, euroSciVoc).
- **Authors' institutions** are excluded, matched by name: currently any name
  containing *Bayreuth*. Co-authors' institutions are added before their case
  work starts, and every addition is dated here. An excluded organisation is
  passed over in draw order, so the next of the same type takes its place.
  Exclusions are reported.
- **New seeds:** A1 20091234, A2 20131234.
- **Output:** `results/tierb-scoped/`, drawn once by
  `.github/workflows/wp4-tierb-scoped.yml`.

**What this costs.** The restriction was chosen after the first sample was
seen. It does not touch Tier A, and Tier B is illustrative. Still, a reader is
entitled to weigh the scoped cases knowing that, and the first draw stays in
the record for comparison.

**Result of the second draw** (`results/tierb-scoped/`, `9554d35`).
- The same first pair, *management* within *efficiency*, now reaches the
  minimum inside the band: 260 organisations in A1 and 430 in A2, each with
  *k* = 1.
- No author's institution was in either frame.
- Two pairs of sampled organisations share a frame project (A1-3/A1-4 in
  `fp7:312185`, A2-1/A2-2 in `h2020:690797`), so their cases share a starting
  point.
- Case dossiers are in `paper/cases/`. Their register sections are generated;
  the case work is done by hand and dated.

### B.7 2026-11-21 — the two-rater relevance check (§5.3, registration §11), fixed before sampling
**What is rated.**
- The documents the tool returned for each broad-seed-set query.
- They are captured by re-running the recorder over the archived corpora with
  the app at `8ff0b35`. Only the recorder is updated (tool branch `f7e1d26`),
  and it keeps the document ids passed to the app's own `analyze`. As before,
  the job fails unless every previously recorded field comes out identical.
- **Unit:** a (query, returned document) pair, because relevance is relative to
  the query.

**Sample.**
- **Size:** 50 pairs per arm, 25 from the policy side and 25 from the funding
  side. A side with fewer than 25 pairs contributes all of them, and the
  shortfall comes from the other side.
- **Draw:** seeded, without replacement (A1 20091235, A2 20131235).
- **Assignment:**
  - 20 pairs are rated by **both** raters: 10 per arm, drawn at random.
  - The other 80 go 40 to each rater, 20 per arm each.
  - Each rater sees their 60 in their own random order.
  - The assignment seed is 20261121.

**Blinding.** Raters see the query, and the document's title, summary, date,
type and link. They do not see the arm, the tool's rank, the topic class, or
which documents the other rater has.

**Judgement.** Binary:
> Is this document on-topic for someone who searched for *query* in EU policy
> and funding for agriculture, mining or the bioeconomy?

A free-text note is optional.

**Measures.**
- **Precision:** the share of pairs judged on-topic, per arm and side. A shared
  pair counts as the mean of the two judgements.
- **Agreement:** Cohen's κ on the 20 shared pairs, with a percentile bootstrap
  interval (10 000 resamples, seed 20261121).
- A low κ is reported, and the pairs are not re-rated. Disagreements are listed.

**Raters.** Two people with domain knowledge in agriculture, mining or the
bioeconomy, named in the paper. Neither is the person who built the tool.

**Blinding in an open study.** The sample and its key are deterministic and
public, so blinding cannot be technical. Raters are asked not to open
`results/relevance/` or run the sampling code until they have finished, and the
paper says so.

### B.8 2026-12-01 — three "unclear" judgements sent back, before scoring
Rater 2 returned 57 of 60 judgements. Items 3, 4 and 19 were left blank, each
with the note "Unclear"; item 19 is one of the 20 shared pairs. B.7 requires a
yes-or-no judgement and has no rule for "unclear".

**Decision (by the PI).** The three items go back to Rater 2 with one
instruction: choose the closer of the two answers, and keep the note. This keeps
B.7 as specified, including κ on all 20 shared pairs. The paper reports that
three judgements were marked borderline.

No rating had been read and nothing had been scored when this was decided. The
only parts of either workbook inspected were whether each judgement cell was
filled and the notes on the three empty items.

### B.9 2026-12-01 — relevance check, result
Rater 2's completed workbook returned all 60 judgements. The 57 given earlier
were unchanged. The "Unclear" notes on items 3, 4 and 19 were deleted in that
version; they survive in `results/relevance/returned/rater2-first-return.xlsx`.
All three workbooks were committed (`237f199`) before scoring. Scored with
`relevance_score.py` as committed before the draw (`af7beef`), unchanged.
Results are in `results/relevance/RELEVANCE.md`.

- **Precision 0.67 over 100 pairs.** A1 0.63 (policy 0.68, funding 0.60);
  A2 0.71 (policy 0.63, funding 0.78).
- **Agreement on the 20 shared pairs:** raw 0.80, Cohen's κ = 0.60
  [0.29, 0.90]. That is the top of Landis and Koch's "moderate" band, with a
  wide interval.
- **All four disagreements go one way:** Rater 1 said not on-topic, Rater 2
  on-topic.
- **Two of them trace to matching.** *land* reached a fisheries project through
  "landings", the leading-boundary rule at work. *transport* reached a mercury
  project in its literal sense.

### B.10 2026-12-02 — personal metadata removed from the returned workbooks
The three returned workbooks recorded who last saved them, in
`docProps/core.xml`, and the folder each was saved from, which contains a user
name, in `xl/workbook.xml`. Raters are named in the author contributions, not
in the data, so both fields were removed from all three files. Every other part
of each file is byte for byte unchanged. Ratings and notes read back identical,
and rescoring with `relevance_score.py` reproduces `RELEVANCE.md` and
`relevance-result.json` exactly.

The same day, the branch history was rewritten so that no earlier version of
the files remains in it. Each commit from the one that added the workbooks
(`237f199`) onward now holds the cleaned files and their checksums, and so has
a new hash. Nothing else in those commits changed. `SHA256SUMS` beside the
workbooks is valid in every one of them.

### B.11 2026-12-02 — co-authors' institutions checked before the case work
Under B.6, co-authors' institutions are checked before their case work starts.
The two raters are now co-authors. On 2026-12-02, before any case work, the PI
checked every co-author's institution against the ten sampled organisations.
None matched, so the sample stands as drawn. The institutions are not listed
here; authors and affiliations are given in the paper.

### B.12 2026-12-02 — Tier B case work
Done as desk research on 2026-12-02. The dossiers in `cases/` tag each statement by source:
- a register or open dataset;
- the organisation's own website;
- a web-search result that could not be opened from the study environment, marked for checking.

The register and web evidence was collected on a GitHub runner by
`wp4_casework_sources.py`, because the study environment cannot reach those
hosts. It is in `results/casework/sources.json`, which the workflow commits
after each run, so earlier runs remain in the history.

- **Status.** Eight of the ten organisations are operating; one of them, Boerenverstand, continues under a successor legal form (inferred).
  - One exited by merger: Fundación LEIA into Tecnalia, 2010–11.
  - One is unknown: Doren & Köster's website is online but undated since 2011. It is not counted as dissolved.
  - Attrition is therefore one exit and one unknown, both in A1.
- **The scope filter admitted out-of-scope projects through a literal match.**
  - The B.6 keyword *mining* matched "data mining" or "text mining" in four of the nine frame projects: NRG4Cast, KAP, AEOLIX and PD_manager.
  - Four sampled organisations are in the frame only through that match: LEIA, UNIMORE, OFAE and Biotronics 3D.
  - No sampled organisation works in mining.
  - This is the same literal-match failure the relevance check found (B.9). It is reported as a finding, and the sample is not re-drawn: B.6 was itself a deviation, and a third draw chosen after seeing the second would make the sample a matter of choice.
- **Regional context** is reported only for the agricultural and forestry cases (§9.2): COTR, Boerenverstand, Forstware and CTFC. Eurostat NUTS 2021/2024 codes are used, and are assigned from the CORDIS city where the row has none.
- **ETS check not made.** The EEA Union Registry extract refused access (HTTP 403 on the WebDAV listing) on 2026-12-02. None of the ten operates an industrial installation in the ordinary sense, but that was not verified.
- **No causal attribution** (§9.3). The *Mechanism* sections describe lines of activity, not effects of the tool's topics.

