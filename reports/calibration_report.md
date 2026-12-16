# KHP-05 calibration · HOLD

**The Santa bundle ranks #1 by Mode B score.** 0 of 512 matched synthetic rolls tied or beat it. The fixed-artifact test gives **p_numeric = 0.001775** (7,099 exceedances in 3,999,999 draws), BH q = 1 and Bonferroni = 1. The board requires p < 10⁻⁶. Keep discovery promotion on hold. No new document correspondence is claimed.

**Changing the weights cannot close the gap for these features.** In 913 of 3,999,999 matched draws (0.022825%), a decoy equaled or exceeded Corongo on count, split and tribute simultaneously. Every score that increases with each of these three component fits must count at least those ties or improvements on this draw set. This bounds the observed tail fraction from below. More draws refine its estimate. An independently transcribed breakdown by pachaca or person would add information.

The observed alignment is much rarer if the null also breaks the column positions within each block (p = 2.5e-07). That tests the organization of the khipus as well as roll agreement. A coherent but unrelated khipu can have strong columns. Only the fixed-artifact result governs document specificity.

## Santa Valley, 1670

The extractor recovered KH0323–KH0328 from the same site and museum rule used throughout the catalog. No census values, group boundaries or published partitions enter extraction. This is a replication of known data. The expected answer was available during development.

| OKR record | Full rows | Identifier V | Identifier R | First column | Blank or zero | Tops | Markers |
|---|---:|---:|---:|---:|---:|---:|---:|
| KH0323 | 48 | 0 | 48 | 48 | 0 | 13 | 5 |
| KH0324 | 9 | 9 | 0 | 80 | 1 | 0 | 0 |
| KH0325 | 34 | 34 | 0 | 101 | 5 | 0 | 2 |
| KH0326 | 17 | 11 | 6 | 84 | 1 | 0 | 0 |
| KH0327 | 15 | 15 | 0 | 36 | 6 | 0 | 0 |
| KH0328 | 10 | 0 | 10 | 11 | 0 | 0 | 0 |
| **Full bundle** | **133** | **69** | **64** | **360** | **13** | **13** | **7** |

All 133 block starts agree with the [KHP-02 fixture](../data/benchmarks/santa_valley_1670.json) v1.1.0. The full column sums are [360, 5377, 709, 10001, 1875, 2056]. The identifier is the first cord. One unknown at KH0328 ordinal 7 uses the unique within-row majority. A gap or a coded zero cannot earn a numeric match.

- KH0326 ordinals 31 (RL, no knot) and 38 (RB, 172) remain in the vector as spacers outside the matrix. Ordinals 63–66 form a short brown row. [FitzPatrick, 2024, discussion preceding Table 2](https://www.researchgate.net/publication/385250715_New_Insights_on_Cord_Attachment_and_Social_Hierarchy_in_Six_Khipus_from_the_Santa_Valley_Peru) sets this tail aside. Including it gives 364 on 134 rows.
- At KH0326 ordinal 73, cord 3021791, the long knot has value 6 and zero recorded turns. Replacing long-knot values with turn counts gives 354 on full rows and **358 with 14 zero or blank entries** including the short row. This is a sensitivity analysis. The primary calculation uses KHP-01 knot values. A blank alone does not establish breakage.
- At KH0326 ordinal 91, cord 3021809, OKR has R and the published identifier sequence has V. Published 70V/63R and OKR 69V/64R are distinct observations.

### Source and chronology

*Padrón de indios tributarios recuayes, Conchucos 1670*, San Pedro de Corongo, in Zevallos Quiñones and Castañeda Murga (1991), pp. 61–65. The fixture supplies “lo ponga por quipo”. [UNCERTAIN: the full Spanish lines for the counts, amounts, names and fractional currency have not been independently transcribed here.] The roll states 132 tributaries, names 130 across Namus, Corongo, Cuyuchin, Cusca, Guauyan and Ucore [18, 23, 9, 7, 41, 32], and assesses 367 whole pesos. No fractional currency or individual allocations were inferred. See [Medrano & Urton, 2018, pp. 1–23](https://doi.org/10.1215/00141801-4260638).

The Santa valley search tag overlaps (geo_match = True). Geography affects no score or p. OKR lacks secure coeval dates for the six. The benchmark reports earlier radiocarbon dates and possible reuse. Chronology remains unresolved. The B screen retained 676 comparisons, including 1 with overlapping geographic tags. Synthetic rows have no geography.

### Evidence by component

| Reading | Joint score | Count p | Split p | Tribute p | Joint hits | p_numeric |
|---|---:|---:|---:|---:|---:|---:|
| OKR full rows | 0.299782266 | 0.02201725 | 0.008903 | 0.041827 | 7,099 | 0.001775 |
| Published split + 358 sensitivity | 0.279704291 | 0.0219735 | 0.008769 | 0.0549135 | 9,292 | 0.00232325 |

The sensitivity row substitutes the published split and the legacy first-column amount with 14 holes while holding the 133-entity count and other columns fixed. These are deliberately mixed conventions. They are never searched as competing discovery hypotheses.

- FitzPatrick’s alternating positions 1, 3 and 5 give 68/62 (published L1 error 3). Medrano & Urton’s positions 2, 4 and 5 give 71/59 (error 5). The best free subset gives (68, 62) with error 3. The two moiety counts share the same named total as the six parts.
- Conditioning on the six exact amounts and totals, **144/720 = 0.2** of all orders tie or improve OKR agreement. For the published split this is 72/720 = 0.1. Unrestricted subset fit alone is invariant under reordering (p = 1). The split p in the table also reflects changes in total size.
- Holding the document and attachments fixed, cyclically rephasing each whole khipu independently gives 112/46,656 = 0.0024005487 for the tribute statistic. Rephasing each complete row independently among its positive slots and drawing matched censuses gives 0/3,999,999 exceedances, add-one p = 2.5e-07. The latter destroys within-object column consistency. It cannot replace p_numeric.

### Search and null design

The mixed pool contains 3,722 real views from 118 numeric files (80 KHP-03, 25 KHP-04/04B and 13 KHP-03B), 512 synthetic six-part rolls and the control, in seeded random order. 262 real views have usable subunit counts and 26 have a peso assessment as well. Repeated editions, administrative levels and dates are correlated. They do not constitute independent censuses. 0 other object–view cells tie or exceed the control. The finite decoy-only tail is (0 + 1)/(512 + 1) = 0.00194931774. The deeper simulation resolves that tail.

There are 604 eligible objects and 78 distinct multi-object sets. Across the two, 364 catalog entries have a shared or individual period. Starting from 619, omit KH0146, KH0593–0599 and KH0601–0607. Only level-one, empty-classification pendants enter observations. Tops, markers, masks and missing values stay separate. Duplicate membership sets share one test, retaining their evidence types. A site, archive or museum lot is a grouping hypothesis. It need not be an excavated bundle. Clusters and bands are separate hypotheses. The B family includes 4,148,676 cells counting inapplicable or screened tests at p = 1. Other B candidates have 199 fixed draws each. The named positive control always gets 3,999,999. Runtime for the mixed B screen and initial tests was 0.274 s.

1. Periods 2–12 require repeated run support or excess lag agreement. Segmentation optimizes cluster, spacing and color boundaries with penalties for partial rows and spacers. Never infer a band from length divisibility alone.
2. Count agreement uses inverse loss at 1.5% scale, minimum one, allowing a short row to explain a shortfall. Split fit weights the better alternating orientation 70% and the best unrestricted partition 30%, with a 3% scale and coverage penalty. Take the better of R/V and S/Z. Tribute uses 3% scale, positive coverage and a 20% discount beyond the leading column. The joint score is count × (0.25 + 0.75 × split) × (0.25 + 0.75 × tribute). No component p-values are multiplied.
3. Keep the entire artifact fixed, including cord count, cataloger, missingness and distribution. For each positive census cell draw an integer uniformly within its power-of-two bin, retaining any fractional part. Reorder the new values, preserve the stated-minus-named residual and sample the per-head rate uniformly within its original octave. The generator conditions on these bins. Colonial frequencies remain unknown. For exact demographic rows, recompute the total from the simulated components. Each trial repeats the same column, split, tolerance and assignment searches. Fixed p = (1 + scores at least as large)/(1 + draws).
4. Screens are conservative for multiplicity. A requires at least three alignments. D and E can score two as diagnostics. Vector screens require up to six hits at 80% of document size, half coverage on both sides and two distinct nontrivial values. D/E allow a one-slot length difference. C requires a matched parent and at least two children with half coverage. B requires joint score ≥ 0.05. Within a mode, each distinct representation counts in the grid. The CLI adjusts BH and Bonferroni across the combined requested grid. BH dependence assumptions are unverified for overlapping records, so consult Bonferroni too.

## Published accounting controls

A scores information-weighted ordered subsequences with gaps. Its null permutes the observed nonzero target values and reruns the alignment. Indexed C uses a sum of log₂(1 + smaller value) discounted by absolute residual at a one-count or 3% scale, without gaps. Its null shuffles complete target positions, keeping co-indexed rows together. Zeros earn nothing. All tests below use 19,999 permutations each. The comparisons are prespecified and correlated.

| Test | Score | Positive pairs | Hits | p_numeric | Bonferroni over 12 |
|---|---:|---:|---:|---:|---:|
| A KH0300 ↔ KH0310 | 73.249698056 | 33 | 0 | 5e-05 | 0.0006 |
| A KH0301 ↔ KH0305 | 132.206525672 | 47 | 0 | 5e-05 | 0.0006 |
| A KH0303 ↔ KH0304 | 62.804687774 | 17 | 0 | 5e-05 | 0.0006 |
| A KH0491 ↔ KH0503 | 280.841055974 | 50 | 0 | 5e-05 | 0.0006 |
| A KH0492 ↔ KH0504 | 286.377412977 | 49 | 0 | 5e-05 | 0.0006 |
| C KH0300 → KH0301 | 27.544249795 | 17 | 0 | 5e-05 | 0.0006 |
| C KH0301 → KH0303 | 50.095316781 | 16 | 0 | 5e-05 | 0.0006 |
| C KH0301 → KH0304 | 51.799174065 | 15 | 0 | 5e-05 | 0.0006 |
| C KH0300 → KH0305 | 27.645897178 | 17 | 0 | 5e-05 | 0.0006 |
| C KH0305 → KH0303 | 64.691986652 | 16 | 0 | 5e-05 | 0.0006 |
| C KH0305 → KH0304 | 65.380539815 | 15 | 0 | 5e-05 | 0.0006 |
| C KH0082 → KH0083 | 134.091542215 | 58 | 0 | 5e-05 | 0.0006 |

- Puruchuco uses white color starts and the sector layout in [Urton & Brezine, 2005, figs. 2–3](https://www.academia.edu/37553065/Urton). The incomplete last local sector keeps the terminal triad at the end. KH0300 feeds the central sector. Fragmentary KH0310 is tested against its local counterpart to avoid double counting. Intermediate sectors feed each summary separately. For example, the first slot of the terminal tetrad on KH0305 sums to 2,908 versus 2,904 on KH0303. These are approximate links. The missing Mackey #9 has no asserted OKR assignment.
- Inkawasi KH0491/KH0503 and KH0492/KH0504 are the duplicate and partial pair in the [KHP-02 registry](../data/benchmarks/known_published_matches.json), MATCH-K2K-02. Permutations retain frequent 15s and 10s.
- Lluta/Mollepampa uses the ten marker intervals of KH0082 and seven marked rows of KH0083, including descendant readings. The 7 × 10 matrices give row sums [301, 4623, 1343, 813, 4998, 676, 21] and [337, 4678, 1513, 812, 4639, 765, 10]. [Thompson’s published account](https://khipufieldguide.ghost.io/a-numerical-connection-between-two-khipus-an-informal-description/) gives 303/335 and 813/823 at positions 1 and 4. Different readings, extra positions and reallocation remain unresolved. No numbers were changed to force agreement. KH0083 has conflicting findspot notes.

## Adversarial controls and throughput

The 512 synthetic rolls also expose their six parts as vector entries and as children of a stated total. Each goes through all five modes against the complete catalog. Each trial stops on its first tie or improvement at draw T and reports 1/T, or 1/1,000,001 with no hit by one million. Under exchangeability, surviving to draw T has probability at most 1/T by rank symmetry. This rule allows a threshold crossing without continuing easy negatives. It is separate from the fixed-budget positive controls.

| Mode | Grid cells | Empirically tested | Smallest p | Time (s) | Grid cells/s |
|---|---:|---:|---:|---:|---:|
| A | 1,163,264 | 743 | 3.198874e-05 | 2.269 | 512,729 |
| B | 500,736 | 663 | 0.00015211439 | 0.140 | 3,577,038 |
| C | 1,287,168 | 81 | 0.000244021474 | 1.142 | 1,126,783 |
| D | 1,445,888 | 168 | 2.73830061e-05 | 0.287 | 5,034,430 |
| E | 372,736 | 139 | 5.95308965e-05 | 0.190 | 1,964,162 |

Across 4,769,792 cells, **0/512 rolls** crossed the raw p threshold (0.000%) and **0/512** reached HIGH_CONFIDENCE. With zero events the one-sided 95% binomial upper limit is 0.583% per roll under this generator. A zero count cannot establish a one-in-a-million error rate. The preliminary screen includes sparse-index rejections. Throughput on real censuses depends on vector length, missingness, candidate density and simulation budget.

### Injected numerical controls

The first eligible catalog representation of each type with 6–12 distinct totals above 15 was copied into a synthetic row. Each used 19,999 matched-table draws. These exercise positive paths for modes without an independently paired Spanish document.

| Mode | Source | Representation | Entries | Score | p_numeric |
|---|---|---|---:|---:|---:|
| A | KH0022 | clusters | 6 | 39.298140474 | 5e-05 |
| D | KH0031 | family/sum | 6 | 66.808417604 | 5e-05 |
| E | KH0033 | columns | 8 | 56.612185758 | 5e-05 |

A, D and E compare gapped order and 80%-weighted Hungarian assignment. Exact, ±1, ±2 and ±3% use the best information reward after charging for the width of the window. D tests counts and sums by complete color, primary color, attachment and ply. E tests column sums alone and prefixed by block count. The injections measure ideal copying only. Their small permutation budget cannot resolve the promotion threshold. C supports nested totals and feeder bundles. The Puruchuco layout follows the published structural interpretation. B has one known documentary example. Sensitivity to transcription errors and generalization to other periods remain unknown.

## Reproduction and KHP-06

Run from `projects/inca-khipu` with Python 3.10+ and NumPy ≥ 1.22. The tracked gzip works without a raw database. The calibration wall time was 16.16 s with NumPy 2.4.3. The 122 processed JSON files including manifests have combined SHA-256 `b9cbb3c11118a20f50bdd41469a1393e9a954118d5faee0bdb437e56bd70f547` (relative path followed by bytes, sorted). The scan includes 50 in `cook_2010_corregimientos`, 31 in `visitas`, 14 in `visitas_deep`, 27 in `visitas_granular`.

```sh
python3 -m src.matcher.audit
python3 -m src.matcher.calibrate --seed 1670 --decoys 512 --trials 3999999 --control-trials 19999
python3 -m pytest -q tests/test_matcher.py
python3 -m src.matcher --help
```

For a separate exploratory sweep, use `python3 -m src.matcher --modes ABCDE --sequential --trials 1000000 --output reports/khp06_screen.json`. This is a screening budget. Resolving a Bonferroni tail of 0.05/M would require at least 20M − 1 fixed draws for M tests. Use `--require-pass` on the calibration command for a nonzero exit on HOLD. The sweep keeps KH0323–KH0328 and KH0242 flagged as known. Before any new claim, require multi-level structure, a sufficiently resolved numeric test, corrected evidence, an independently verified folio and transcription, compatible provenance and dates, and a separate raw-data audit. The scanner cannot confer independent review.
