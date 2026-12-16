# KHP-06A · Colonial accounts against the OKR catalog

**Decision for KHP-07 — no new physical khipu and document pairing qualifies for promotion.** The most informative follow-ups are the Huacho accession records and the Pacllas demographic table. Both failed checks beyond their first numerical alignment.

The search covered **604 individual khipus, 78 bundles and 3,722 document views**. It counted **286,927,281 numerical hypotheses**, including subsections, fiscal variants, offsets, order panels and 15 follow-up tests. Every fixed-stage BH q and Bonferroni-adjusted p is 1. This is a negative result at the available resolution. It does not exclude historical connections.

[Baseline output](khp06a_screen_base.json) · [30 raw leaders with cord-level evidence](khp06a_top_candidates.json) · [Regional tests, control results, input hashes and additional leads](khp06a_diagnostics.json)

## Tier 1 · Red-team candidates

**None.** All 30 leading comparisons required the permutation-invariant assignment. Eighteen gave a fixed-budget nominal p below 0.000001, including 15 with zero simulated exceedances. Only one of the 30 had a shared geographic tag. Nineteen had disjoint tags, ten lacked sufficient tags, and all 30 lacked a confirmed date overlap. No independent audit of both primary Spanish documents and original knot records has occurred.

Three safeguards change the interpretation.

- **Precision.** The 5,000,000-draw floor is 1/5,000,001. Zero hits give a one-sided 95% upper limit of about 5.99 × 10⁻⁷. The grid requires p ≤ 1.743 × 10⁻¹⁰ for Bonferroni at 5%. Even the deepest simulations cannot resolve that threshold. A zero-hit result cannot certify a discovery here.
- **Rounding and repetition.** A second null kept repeated amounts tied and preserved decimal rounding. Its smallest p across all 30 was 39/100,001. The 114-pair KH0192 alignment against half of the 1575 Cuzco maize column had 0/2,000,000 exceedances under the octave model and 6,756/100,000 under this check. It also links Pachacamac to a Cuzco-wide table.
- **Order.** With the exact amounts preserved, 100,000 permutations per leader produced a minimum p of 208/100,001 on KH0128 against Ilabaya. Even a correction for these 30 checks alone gives 0.0624. Ranks 22 and 23 reuse the same matched cords and quantities, as do 26 and 27. Overlapping windows, editions and repeated catalog entries cannot supply independent replication.

## Tier 2 · Exploratory archival leads

### Huacho and Andajes, 1549

**KH0469, Berlin VA63038(B), against the [Andajes tribute and service table](../data/processed/visitas_granular/andajes_huaura_tasa_la_gasca_1549.json), vector 0.** The 119-pendant section beginning at the first pendant yielded 30 of 36 pairs, 23 exact, at half the stated amounts. The assignment score was 85.224246, with 5/2,000,000 exceedances and **p = 0.00000300**. Only 13 pairs remained in the optimal ordered alignment. Its order p was 0.510. The rounding-aware p was 0.01187. The link is regional, from Huacho to the upper Huaura catchment. The object's date is unknown.

**KH0470, Berlin VA 63038 b**, had 32 pairs in its first 120 pendants, 18 exact, score 86.364365, p = 7/200,001 and rounding-aware p = 0.06047. The museum-number fields normalize to the same string, but the collection-number fields distinguish VA63038(A) on KH0469 from VA63038(B) on KH0470. Their readings differ. [KHP-06B](khp06b_interkhipu_report.md) also flags a published KH0192–KH0469 accounting relationship. A Berlin register check is essential before treating the catalog labels as physical evidence. All 125 pendants of KH0469 are Verso, and all 126 on KH0470 are Recto. Both have S ply throughout. Constant attributes cannot partition commodities within either object. Same-unit color concordance gave p = 0.78645 and 0.86916 respectively.

**Test of the payment basis.** Rostworowski, *Revista Histórica* XXXIV, pp. 87–88, ff. 20v–21v, distinguishes annual goods from weekly eggs and seasonal labor. The [local OCR](../data/raw/visitas/rostworowski_tasa_la_gasca_1549/rostworowski_tasa_la_gasca_1549_pymupdf.txt) has “Y cada un año giento y tres ovejas y tres corderos” at L1907 and “cada semana gient huevos” at L1913. Half of 103 remains 51.5. We have no textual confirmation that the entire basket was halved.

- Removing persons, cultivation, weekly eggs and labor left 30 goods. The KH0469 section had 25 pairs at half-scale, p = 8/200,001, rounding-aware p = 0.02794. At annual scale p rose to 0.01920. The KH0470 half-scale section gave p = 0.00205 and rounding-aware p = 0.13144.
- A post-selection joint test used both **whole** objects and the smaller of their two scores, drawing the same randomized schedule for both. At half-scale, neither the mixed nor goods-only panel had an exceedance in 200,000 octave trials. Preserving ties and rounding gave p = 0.004475 and p = 0.018915 respectively. The two objects cannot be treated as independent successes.

**Archival priority.** Check the Berlin accession ledger, physical relationship and recording conventions for VA63038 before interpreting the R/V contrast. Look for an actual payment schedule assigning the same goods to two payers or terms. The aggregate table does not identify such a division.

### Leymebamba and Pacllas

**KH0238** matched five entries in order within an adjacent-cluster section, with intervening gaps. The physical ordinals are 7, 15, 21, 36 and 37. The OKR IDs are 3001074, 3001082, 3001088, 3001103 and 3001104. The readings **10, 23, 140, 22, 45** align with **10, 23, 139, 22, 45**. Score 23.391313, p = 11/200,001, rounding-aware p = 314/100,001. Only five cells of the 42-row column are populated.

I checked the printed *Mozos* column in Cook (2010), [Apéndice, pp. 344–345](../data/raw/visitas/cook_2010_catastrofe_demografica/cook_2010_catastrofe_demografica.pdf), PDF pages 345–346. Bagua de Roxas, Culquimangla, Comacocha, Bagua de Díaz C. and Guancas are all dated 1575. The printed Culquimangla row reads 27, 23, 1, 45, 96 despite damaged OCR. The [processed table](../data/processed/visitas/cook_2010_corregimientos/cook_2010_pacllas.json) correctly retains 23.

Six of the 120 possible orders scored at least as well. Using the matched *Mozos* positions as anchors, the four other columns gave **zero** neighboring matches in either orientation, after dropping overlapping slots and anchors. All 120 permutations tied that score. The five anchors give no support to a contiguous five-field layout. KH0238 has no firm date and its notes flag revisions to knot place values. Any further check should start with the original cord notes and the tied group recorded at Laguna de los Cóndores.

The catalog has 22 Leymebamba records. The scan included the 18 rich, non-control objects identified by KHP-01, smaller objects, the control and the tied bundle. KH0258 offers no positive ordinary pendant readings. The dated priorities gave the following results.

| Object | Best retained section or representation | Fixed p | Interpretation |
|---|---|---:|---|
| KH0237, 1600–1630 | 602, 199, 6 against 600, 200, 6 for Cochabamba | 0.000335 | Three values. The listed chronology ends before 1600. |
| KH0240, 1600 | 52, 15, 97, 70 against half of 104, 30, 200, 140 at Yapa | 0.001250 | The 1591 date conflicts. A demographic row has no established half-payment basis. |
| KH0248 + KH0249 + KH0251 | Color-family counts 8, 3, 10, 27 against half of 17, 8, 19, 50 at Goparas in 1602 | 0.368773 | No exact pair. Dates unknown. |

**Discarded geographic lead.** KH0435 at Pachacamac reached p = 2/2,000,001 against the Hanan-Ica land inventory of 1618. The file-level tag came from *Lurin-Ica*, which does not locate the inventory in the Lurín valley. The comparison also gave p = 0.04760 under the rounding-aware model. The JSON preserves the original `geo_match` and the separate geographic review. Similar caution applies to Arequipa's multi-valley headers, the pan-Peru La Gasca table and Parinacocha's headwater description.

## Tier 3 · Search results and controls

### Baseline and additional searches

The three census directories yielded 3,722 views from 118 numeric files, including repeated sources and parent and child views. They contain 5,580 vectors. Of **204 explicitly labeled archive vectors**, 71 have at least six slots and 104 meet the length and diversity cutoff for fiscal tests. Across all representations 3,534 meet it. The view count includes duplicates and overlapping sub-tables.

| Baseline mode | Charged cells | Retained | Best screen p | Fixed p for first screening lead |
|---|---:|---:|---:|---:|
| A · vectors | 12,677,760 | 5,033 | 1.00 × 10⁻⁶ | 0.000000200 |
| B · rolls and bundles | 3,646,962 | 11 | 0.01333 | 0.037020 |
| C · nested sums | 6,579,138 | 752 | 0.0005435 | 0.002445 |
| D · category aggregates | 15,757,920 | 3,233 | 0.00007799 | 0.000180 |
| E · repeated columns | 4,062,240 | 469 | 0.0003054 | 0.000655 |
| **Baseline** | **42,724,020** | **9,498** | | |

**Known controls.** All registry exclusions carry `novel=false`. Corongo 1670 resides in the [benchmark fixture](../data/benchmarks/santa_valley_1670.json), outside the 3,722 views. The separate replay on KH0323–KH0328 returned 133 full rows, 69V/64R, first-column sum 360 and score 0.299782266. It reproduced 7,099/3,999,999 exceedances, p = 0.001775. The phase-rotation p = 0.00000025 tests a different hypothesis. The published 70/63 split and alternate 358 reading are documented in the [calibration audit](calibration_report.md). KH0242's [published comparison](../data/benchmarks/known_published_matches.json) uses 3,005 against 3,000 in 1535/1572. This isolated aggregate remains a control with no fabricated vector p.

| Additional family | Charged cells | Retained | Design |
|---|---:|---:|---|
| Physical sections | 74,409,300 | 196,676 | Individual clusters, unions of up to three adjacent clusters, ordinal gaps, spacing outliers and blank delimiters |
| Scaling and direct subsidiaries | 142,877,034 | 310,306 | 4,019 whole representations, 1,781 subsidiary variants and 13,335 sections |
| Targeted pendant starts | 23,743,868 | 874 | All in-bounds offsets, literal positions |
| Targeted cluster starts | 2,465,180 | 89 | All in-bounds offsets of the subtotal sequence |
| Targeted gapped order | 707,864 | 45 | Unrestricted ordered alignment of whole accounts, including bundles |
| Huacho and Pacllas checks | 15 | 15 | Twelve fiscal, two shared-schedule and one neighboring-column test |

**Sections.** The deep alignment pass applies the length ratio to whole and subsidiary representations. Sections are formed before comparison and never filtered by parent length. Positive spacing above 2.5 times the object's median positive spacing is one boundary hypothesis. An unbroken zero or missing value may delimit a second version. These boundaries are hypotheses about possible breaks. Both literal offset scans stay within a single object. A blank earns no points.

**Scaling.** Multiply the document by ½ or 2 after generating each null table. Preserve fractions. Use at least five slots and three distinct values above 15, plus explicit shorter Nazca/Angaraes probes. Angaraes also receives ×⅓ and ×3. The separate subsidiary representations use the immediate child stream, child sums per parent or cluster, and those same sums including parent values. No grandchildren enter. Applying a fiscal scale to population counts is a stress test with no presumption of a historical payment basis. The precise charge for each multiplier and encoding is in `metadata.grid`.

**Retention.** Section and scaled alignments require at least three pairs and coverage of 80% of positive document slots. Fixed positions require 60% and at least three pairs. Require three distinct original values above one on nontrivial matched cords and either one above 15 or five distinct values. Rich scaled tests require two matched values above 15. Ordered panels allow a two-value diagnostic. Every screened-out cell, including an impossible upper bound, has p = 1 for correction. Exhaustiveness applies to these specified families. It does not cover arbitrary subdivisions, arbitrary bundle composition, or every possible unit conversion.

### The ten strongest raw screens

The first ten all tied at 1/1,000,001 in screening. The table gives independent fixed results. Each p is (hits + 1)/5,000,001. Rounding checks used 100,000 fresh draws. “Exact” counts exact values among assigned pairs before any tolerance credit.

| Rank | Object and document field | Score | Exact / pairs | Hits | Fixed p | Rounding p | Order p |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | KH0447 + 0464 + 0465 · Cuzco livestock | 117.5236 | 26/27 | 0 | 2.0e−7 | 0.000390 | 0.1754 |
| 2 | KH0347 · Angaraes 1572 mixed goods | 78.2076 | 27/40 | 27 | 5.6e−6 | 0.018400 | 0.3358 |
| 3 | KH0465 blocks · Arequipa maize | 73.7879 | 14/17 | 0 | 2.0e−7 | 0.003830 | 0.6947 |
| 4 | KH0465 clusters · Arequipa maize | 73.7879 | 14/17 | 0 | 2.0e−7 | 0.000870 | 0.6460 |
| 5 | KH0583 pendants · Cuzco potatoes | 67.6836 | 15/19 | 0 | 2.0e−7 | 0.069429 | 0.2977 |
| 6 | KH0465 blocks · Arequipa wheat | 66.8280 | 15/15 | 0 | 2.0e−7 | 0.027760 | 0.4032 |
| 7 | KH0583 clusters · Cuzco potatoes | 65.4447 | 15/18 | 0 | 2.0e−7 | 0.065439 | 0.4056 |
| 8 | KH0111 · Ilabaya 1549 mixed goods | 64.5922 | 19/24 | 1 | 4.0e−7 | 1.000000 | 0.8908 |
| 9 | KH0116 · Cuzco potatoes | 55.9718 | 12/16 | 0 | 2.0e−7 | 0.019020 | 0.0438 |
| 10 | KH0583 clusters · La Gasca eggs | 55.8706 | 14/14 | 2 | 6.0e−7 | 0.268147 | 0.3774 |

### Material and document audit

Each leader's JSON records every contributing cord ID, ordinal, full color string, attachment, ply, condition, cluster, reading and museum metadata. The table lists primary-color counts for the most common colors. R/V/U means Recto, Verso and unknown. S/Z refers to recorded ply. No missing ply was inferred from knot direction.

| Rank | Cords | Leading primary colors | R/V/U | Ply | First matched example, cord ID at ordinal |
|---|---:|---|---|---|---|
| 1 | 53 | BG 25, MB 21, AB 6 | 19/34/0 | S 53 | 3044827 at 1 |
| 2 | 40 | AB 18, GG 9, W 8 | 39/1/0 | S 40 | 3031808 at 3 |
| 3 | 34 | MB 15, BG 14, AB 4 | 18/16/0 | S 34 | 3046412 at 3 |
| 4 | 34 | BG 15, MB 13, AB 5 | 18/16/0 | S 34 | 3046412 at 3 |
| 5 | 19 | W 18, YB 1 | 9/6/4 | unknown | 3051257 at 1 |
| 6 | 30 | BG 13, MB 11, AB 5 | 12/18/0 | S 30 | 3046441 at 32 |
| 7 | 22 | W 20, YB 2 | 13/5/4 | unknown | 3051257 at 1 |
| 8 | 24 | LB 12, W 8, GG 4 | 0/0/24 | S 24 | 3005815 at 10 |
| 9 | 16 | W 15, B 1 | 0/0/16 | S 16 | 3006440 at 2 |
| 10 | 20 | W 19, YB 1 | 10/8/2 | unknown | 3051261 at 5 |

- The Pisco grouping at rank 1 is a site-and-museum grouping, without a demonstrated physical tie. KH0465 alone recurs at ranks 3, 4 and 6. KH0347 has many broken strings. KH0111 is recorded between Ica and Pisco. None of these objects has a confirming archaeological date.
- **Reading risk.** KH0583's cataloger explicitly says the place values cannot be read. KH0116's isolated knot groups were assigned to the tens position. Both choices can produce attractive matches to round quotas. The [canonical records](../data/processed/khipus_canonical.json.gz) preserve the notes.
- For each numeric alignment, the attribute test used a strict majority per physical group. It counted agreement within explicitly repeated unit suffixes, and separately across adjacent matched rows in document order. Unknown, invariant and circular attributes were ineligible. Color used to define a band cannot independently validate it. There were 16 usable tests among the ten and 37 including geographic follow-ups, with 99,999 label shuffles per test. The minimum p among the ten was 0.22363. All 180 potential checks were charged. No moieties were inferred from alternating positions alone.
- **Source checks.** Exact OCR snippets and line references for each of the ten are stored in `ocr_spot_check`. Cook's Toledo transcription gives “Cinco cabezas de ganado de la tierra” at L31060 and “Noventa fanegas de maiz” at L38353. The Angaraes transcript at L14804 gives “Yten cada un año veinte e cinco magueyes”. The Calca egg obligation at L1027–1028 changes with Lent. [UNCERTAIN: OCR spot checks are partial. Full primary-folio readings and an independent raw-knot audit are outstanding.]

### Regional and paper-khipu panels

The table below reports the highest **ordered score** in each source panel, selected before permutation testing. Each test used 200,000 shuffles of the actual positive amounts. Physical and document lengths, repeated values and gaps stay fixed. A long museum grouping can align many entries by chance. For example, the 95-entry Toledo result joins a central-coast grouping to the Cuzco-wide *viejos* column. It supplies no local provenance. Group sizes count all member records. Full identities, citations, physical values, document labels and matched indices are in `diagnostics.order`.

| Panel | First OKR ID and group size | Pairs | Score | Exceedances | Order p |
|---|---|---:|---:|---:|---:|
| KH0237 | KH0237 | 7 | 38.9499 | 80,591 | 0.4029580 |
| KH0240 | KH0240 | 17 | 58.3362 | 126,263 | 0.6313168 |
| KH0248+KH0249+KH0251 | KH0248 · 3 records | 12 | 43.6200 | 159,410 | 0.7970510 |
| KH0238 | KH0238 | 12 | 50.0636 | 1,260 | 0.0063050 |
| Schjellerup | KH0237 · 22 records | 15 | 44.0191 | 157,405 | 0.7870261 |
| Miranda | KH0237 · 22 records | 14 | 73.5992 | 150,714 | 0.7535712 |
| Chachapoyas 1549 | KH0237 · 22 records | 13 | 64.5029 | 161,850 | 0.8092510 |
| Chachapoyas Vázquez | KH0237 · 22 records | 21 | 96.4678 | 39,571 | 0.1978590 |
| Ica Vázquez | KH0113 · 37 records | 6 | 32.9720 | 20,060 | 0.1003045 |
| Nasca Acarí Gasca | KH0113 · 27 records | 18 | 82.4990 | 133,761 | 0.6688067 |
| Nasca 1632 | KH0113 · 27 records | 9 | 40.2313 | 114,335 | 0.5716771 |
| Hanan Ica 1618 | KH0111 · 8 records | 12 | 36.3726 | 183,865 | 0.9193254 |
| Lima Vázquez | KH0110 · 29 records | 13 | 54.3625 | 94,762 | 0.4738126 |
| Lima Andajes Gasca | KH0118 · 22 records | 29 | 130.5985 | 136,045 | 0.6802266 |
| Lima Toledo | KH0118 · 22 records | 95 | 343.4470 | 1,065 | 0.0053300 |
| Cañete Chincha | KH0492 · 48 records | 17 | 81.7170 | 115,205 | 0.5760271 |
| Arica Lluta | KH0082 | 27 | 87.2782 | 3,788 | 0.0189449 |
| Chucuito 1567 | KH0492 · 48 records | 12 | 63.1426 | 73,248 | 0.3662432 |
| Parinacocha 1545–50 | KH0492 · 48 records | 36 | 179.4825 | 72,869 | 0.3643482 |
| Angaraes 1571–72 | KH0492 · 48 records | 41 | 117.9313 | 10,409 | 0.0520497 |
| Lucanas 1577–81 | KH0492 · 48 records | 6 | 42.4749 | 8,272 | 0.0413648 |
| Canta 1593 | KH0492 · 48 records | 9 | 59.2363 | 103,992 | 0.5199624 |
| Jauja 1570 | KH0506 | 2 | 22.5177 | 200,000 | 1.0000000 |
| Astuya maize 1606–26 | KH0492 · 48 records | 8 | 46.8115 | 64,590 | 0.3229534 |
| Tulpo / Yamobamba 1611–31 | KH0492 · 48 records | 25 | 140.4177 | 4,512 | 0.0225649 |

The additional literal-window search charged 504,462 starts for Chachapoyas, 1,979,395 for Ica, 14,135,761 for the broad Lima/Toledo panel, 525,890 for Cañete and 523,550 for Lluta. The eight paper collections were tested against the catalog regardless of provenance. Panels can overlap. The grid counts the union of their eligible offsets once. The broad screening files include related accounts such as Calca in 1644. The named Astuya maize test above excludes them.

Among fixed follow-ups, the KH0047 span at zero-based positions 41–50 matched six *carneros padres* values in Tulpo 1611 with p = 4/200,001 and no usable location prior. KH0369 against VIRAGO gave 68/2,000,001, but the Arica tag comes from the Arequipa file header. KH0349 against Parinacocha camelids gave 17/2,000,001 and rounding p = 0.12419. The Nazca tag refers to the relation of the headwaters to the coast. All remain exploratory.

## Inference and reproducibility

**Primary null.** Hold the entire artifact fixed, including cord count, absent readings, block boundaries and selected scale. Resample positive document amounts uniformly within each original power-of-two interval, preserve fractions, and randomize positions among positive slots. Rebuild dependent demographic totals. Repeat the same gaps, exact/±1/±2/3% windows and the maximum of ordered versus 0.8 times assignment score on each draw. Zero and unknown readings earn zero credit. A larger exact value carries more information. Fixed-position offsets use only the diagonal. Mode B preserves the stated-minus-named residual and per-head fiscal scale. Mode C reconstructs parent sums with the original discrepancy. Geography and age never enter the numeric score.

**Selection and correction.** The baseline stopped at the first simulated tie or improvement, with a 1,000,000-draw cap. The three expansion screens used 100,000. Their ranking p was 1/T at first exceedance or 1/(cap+1) if censored. The latter tied 58 section, 135 scale/subsidiary and 8 literal-window results. Ranking uses ascending screen p, descending score and stable identifiers. Unequal caps favor the baseline at the extreme, so the top 30 are a reproducible shortlist, not a census of all equally sharp tails. The ordered panels have a separate, fixed conditional permutation test.

There were **517,443 retained screen rows**. Independent fixed seeds were used for 72 comparisons, including the first 30, the twelve leading geographic flags and additional regional, mode and structural leaders. The first ten received 5,000,000 draws each. Ranks 11–30 and the additional leading geographic flags received 2,000,000 each. Others received 200,000 each. Total **118,200,000 fixed primary draws**. Forty-five order-panel winners received 9,000,000 more. Assign p = 1 to all unverified cells and correct the fixed results over the full grid with BH and Bonferroni. No choice among early and fixed p-values was made. Overlapping hypotheses make the BH independence assumptions uncertain. The post-selection checks are falsification exercises only.

**Sensitivity.** The rounding null redraws each unique amount once within its octave on the original final-digit grid. Multiples of 50 and 100 remain on those grids. Ties stay tied and values may coalesce. It ran 100,000 draws each for the top 30 and 19 further geographic rows. This is intentionally stringent for small numbers. The real-table check used other files with the same positive count and totals within a factor of two, excluding exact positive-vector copies. Nineteen of the first thirty had no eligible peer and the others only one to six. An empty peer sample is missing evidence. The two stress tests cannot overcome sparse independent comparators.

**Runtime.** On this host the baseline took 261.9 seconds of mode time, about 163,000 charged cells per second. The accelerated replay took 79.0 seconds and reproduced all 9,498 rows and both adjustments exactly. Sections took 160.4 seconds, scaled runs 534.1 summed worker-seconds across three shards, offsets 5.3 seconds, ordered panels 1,598.1 seconds with the original NumPy kernel, and fixed primary verification 373.0 seconds. These timings overlap and exclude data loading. The optional compiled ordered kernel is checked against the reference on identical permutations.

### Replay from `projects/inca-khipu`

The baseline CLI protects existing files. When the archived baseline is present, start at phase `a` or use a fresh working copy for a complete replay. Supply the three processed census directories and both benchmark fixtures from the archive and calibration tasks. At run time they were present locally and still outside this commit. Python 3.14, NumPy 2.4.3, SciPy 1.18.1 and Numba 0.68.1 were used. SciPy and Numba accelerate the same decisions. The default NumPy implementation is slower. Inputs are fingerprinted in `khp06a_diagnostics.json`. On a rerun, retain exactly three shards for phase `b` to reproduce its random streams.

```sh
run_matcher() {
  uv run --no-project --python python3 --with numpy==2.4.3 --with scipy==1.18.1 --with numba==0.68.1 python -m "$@"
}
run_matcher src.matcher --modes ABCDE --seed 1670 --fast --sequential --trials 1000000 --output reports/khp06a_screen_base.json
run_matcher src.matcher.deep_sweep a
for shard in 0 1 2
do
  run_matcher src.matcher.deep_sweep b --workers 3 --shard "$shard"
done
run_matcher src.matcher.deep_sweep combine --workers 3
for phase in c order plan fixed order-checks sensitivity andajes huacho controls publish check
do
  run_matcher src.matcher.deep_sweep "$phase"
done
python3 -m pytest -q tests/test_matcher.py tests/test_ingest_okr.py
```

The [screening kernels](../src/matcher/sweep.py) and [deep sweep](../src/matcher/deep_sweep.py) use deterministic seeds. The fixed stage resumes matching jobs by hash. The two named test modules passed 49 tests and four subtests. The full project suite including KHP-06B passed 70 tests and four subtests. The additional `check` command validates assignment decisions, ordered permutation counts, bounds, derived totals, fractional multipliers, input digests and cord reconstruction. Paths under `source.path` are relative to `data/`. Document and vector indices are zero-based. Physical cord ordinals are the catalog's own numbers. The primary JSON's `p_numeric`, `q` and `bonferroni` are fixed-budget results. `screen_p` is retained for selection audit only.
