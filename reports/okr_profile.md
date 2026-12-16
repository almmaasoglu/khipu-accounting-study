# Open Khipu Repository · numeric and provenance profile

**619 database records · 54,403 cords · 38,142 ordinary pendants.** 375 records pass the richness screen. 244 of those have a usable provenance label. 41 records have a qualifying internal sum and 38 pass both screens. Pachacamac leads by number of rich records. Ica leads by number with qualifying sums.

**Scope.** This is a catalogue and arithmetic audit. It makes no new document identifications. Exact and near sums can occur by chance. No statistical significance is assigned to them. Any proposed correspondence still requires the Santa replication, geography and period checks, folio-level transcription, decoy testing, correction for search volume and independent review.

The [SQL release](https://github.com/khipulab/open-khipu-repository/tree/4039ca51f4de661d80d0160596309c983a62a9c7/data) contains 619 of the KH registry's 702 entries. The summary inventories the other 83 under `registry_only`, including KH0002–0010 with their separate AS1-AS9.db. No supplemental readings are mixed into these totals. Seven metadata-only records were preserved (KH0601, KH0602, KH0603, KH0604, KH0605, KH0606, KH0607).

## Archive priorities for KHP-03 and KHP-04

These are the leading localities among 225 rich records eligible for archive searches. The [KHP-02 document exclusions](../data/benchmarks/known_published_matches.json) set aside the six Santa records and Leymebamba KH0242 (UR006), the subject of [Urton's demographic hypothesis](https://doi.org/10.2307/972052). The search list also omits ambiguous Ica–Pisco ranges and the uncertain Pachacmac spelling. Verify publication status before claiming novelty. Ties use structured count among eligible records, then label. The example is the highest-scoring eligible record in each group.

| Rank | SQL provenance | Rich | Both | Example | Investigator |
| --- | --- | --- | --- | --- | --- |
| 1 | Pachacamac | 59 | 3 | KH0192 | UR1175 |
| 2 | Ica | 29 | 4 | KH0123 | UR1109 |
| 3 | Incahuasi | 27 | 1 | KH0517 | UR278 |
| 4 | Leymebamba | 18 | 3 | KH0240 | UR004 |
| 5 | Huaquerones | 11 | 0 | KH0309 | UR072 |
| 6 | Nazca | 10 | 2 | KH0349 | UR113 |
| 7 | Huacho | 6 | 1 | KH0470 | UR233 |
| 8 | Armatambo, Huaca San Pedro | 6 | 0 | KH0529 | UR291A |
| 9 | Lluta Valley | 4 | 0 | KH0082 | AS069 |
| 10 | Ocucaje | 4 | 0 | KH0165 | UR1149 |
| 11 | Valle de Ica Hacienda Callango Ocucaje | 4 | 0 | KH0394 | UR154 |
| 12 | Paracas | 3 | 2 | KH0358 | UR118 |
| 13 | Huaca Perez, Lima (a.k.a Hda. Infantas and Tambo Inca) | 3 | 1 | KH0428 | UR190 |
| 14 | Pisco | 3 | 1 | KH0447 | UR209 |
| 15 | Chuquitanta | 3 | 0 | KH0001 | LL01/UR176 |

**Check dates first.** Only 20 records have a populated age. The only named, rich examples with ages are Leymebamba KH0237 (1600–1630) and KH0240 (1600), as entered in OKR. Verify the dating basis before using the years. Incahuasi is an [Inka storage context in Cañete](https://doi.org/10.7183/1045-6635.26.4.512). Investigate survival into the colonial period before comparing any colonial roll. The search crosswalk also uses [Pachacamac in lower Lurín](https://pachacamac.cultura.pe/sites/default/files/item4/archivos/Plan%20de%20manejo%20del%20santuario%20arqueologico%20de%20Pachacamac%202012.pdf#page=9) and [Huaquerones in the Rímac basin](https://mnaahp.cultura.pe/sites/default/files/arqueologicas31_2022.pdf#page=327). These geographic hints imply no colonial jurisdiction. Other valley entries reflect explicit labels or Santa.

## Two rankings of the top 20 provenances

The left ranking sorts by rich count, then structured count. The right reverses those priorities. Further ties use the intersection and alphabetical label. Zero counts at the end of the right ranking are ties. Exact labels preserve variants such as the two word orders for Armatambo. Blank, broad, unknown and non-geographic labels are itemized in the JSON. Archive-only associations are considered separately.

| Rank | By richness | All | Rich | Structured | Both | By structure | Structured | Rich |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Pachacamac | 90 | 59 | 3 | 3 | Ica | 4 | 29 |
| 2 | Ica | 49 | 29 | 4 | 4 | Pachacamac | 3 | 59 |
| 3 | Incahuasi | 52 | 27 | 1 | 1 | Leymebamba | 3 | 19 |
| 4 | Leymebamba | 22 | 19 | 3 | 3 | Nazca | 2 | 10 |
| 5 | Huaquerones | 19 | 11 | 0 | 0 | Paracas | 2 | 3 |
| 6 | Nazca | 13 | 10 | 2 | 2 | Incahuasi | 1 | 27 |
| 7 | Between Ica and Pisco | 8 | 8 | 1 | 1 | Between Ica and Pisco | 1 | 8 |
| 8 | Huacho | 6 | 6 | 1 | 1 | Huacho | 1 | 6 |
| 9 | Santa | 6 | 6 | 1 | 1 | Santa | 1 | 6 |
| 10 | Armatambo, Huaca San Pedro | 11 | 6 | 0 | 0 | Huaca Perez, Lima (a.k.a Hda. Infantas and Tambo Inca) | 1 | 3 |
| 11 | Lluta Valley | 4 | 4 | 0 | 0 | Pisco | 1 | 3 |
| 12 | Ocucaje | 4 | 4 | 0 | 0 | Ica Valley, near Callango | 1 | 2 |
| 13 | Valle de Ica Hacienda Callango Ocucaje | 8 | 4 | 0 | 0 | Acari | 1 | 1 |
| 14 | Paracas | 7 | 3 | 2 | 2 | Hda. Huando, Chancay | 1 | 1 |
| 15 | Huaca Perez, Lima (a.k.a Hda. Infantas and Tambo Inca) | 3 | 3 | 1 | 1 | Huando, Chancay, Peru (Gaffron Collection) | 1 | 1 |
| 16 | Pisco | 3 | 3 | 1 | 1 | Huari | 1 | 1 |
| 17 | Chuquitanta | 4 | 3 | 0 | 0 | Pueblo Libre, Lima, Peru | 1 | 1 |
| 18 | Hacienda Ullujalla y Callengo | 7 | 3 | 0 | 0 | Huaquerones | 0 | 11 |
| 19 | Ica/Pisco | 3 | 3 | 0 | 0 | Armatambo, Huaca San Pedro | 0 | 6 |
| 20 | Marquez | 6 | 3 | 0 | 0 | Lluta Valley | 0 | 4 |

**Rich** requires 12 or more positive pendants, six distinct positives and six readings above one. Exclude conditions marked Fragmentary and records with at least 60% broken pendant terminations. Score = positive count squared × log₂(1 + distinct positives) / pendant count. Empty or flagged fragments score zero. This heuristic rewards both size and coverage. It does not infer a record's function.

**Structured** requires an exact target of at least 10 with three or more positive terms and at least two distinct term values in a group, band or parent–child rule. Arbitrary local subranges alone do not qualify. The wider inventory has 1,067 exact and 1,358 off-by-one relations and 89 nested trees. The cutoffs are descriptive choices.

## Published groups and regional coverage

These are catalogue checks. A locality can include records outside an excavated archive. The archive number often covers only part of a series. Each row below has a full ID list and numeric profile here or in the appendix. The JSON `profiles` index adds aliases and accession data.

| Selection | Basis | Present | Rich | Structured | Both |
| --- | --- | --- | --- | --- | --- |
| Santa Valley | Santa provenance and the six published KH identifiers | 6 | 6 | 1 | 1 |
| Puruchuco | UR060–UR082 in the Puruchuco region, including four blank provenances | 23 | 14 | 0 | 0 |
| Puruchuco region only | La Molina, outside the UR060–082 series | 1 | 1 | 0 | 0 |
| Incahuasi / Inkawasi | Incahuasi provenance | 52 | 27 | 1 | 1 |
| Leymebamba / Chachapoyas | Leymebamba provenance | 22 | 19 | 3 | 3 |
| Pachacamac | Exact Pachacamac provenance | 90 | 59 | 3 | 3 |
| Pachacamac spelling lead | Separate Fundort spelling, unconfirmed | 1 | 1 | 0 | 0 |
| Nazca | Exact Nazca provenance | 13 | 10 | 2 | 2 |
| Atarco | Atarco provenance, Nazca region | 6 | 2 | 0 | 0 |
| Other named Nazca localities | Explicit Nazca in provenance | 3 | 3 | 0 | 0 |
| Ica | Exact Ica provenance | 49 | 29 | 4 | 4 |
| Other Ica and Circum-Ica labels | Valley, estate and ambiguous Ica–Pisco records | 36 | 26 | 2 | 2 |
| Arica | Explicit Arica provenance | 5 | 2 | 0 | 0 |
| Lluta / Mollepampa | Separate regional leads, KH0083 has conflicting notes | 5 | 5 | 0 | 0 |
| Arica collection only | Arica custody with blank provenance, see KH0295 notes | 2 | 2 | 0 | 0 |

### Santa Valley calibration set

All six entries in [Medrano & Urton (2018)](https://doi.org/10.1215/00141801-4260638) are present under the [published KH crosswalk, entry 560](https://www.khipufieldguide.com/guidebook/bibliography/by_article_bibliography.html). Their Temple Radicati museum numbers in KH order are 6, 1, 5, 3, 2 and 4. The paper reports 133 color groups. The exported ordinary pendants total 804, so dividing the sequence into sixes would give 134 blocks. See the [KHP-02 benchmark](../data/benchmarks/santa_valley_1670.json) for the exceptional boundaries on KH0326. In cluster 1006937, ordinal 31 has color RL and no knot row. Ordinal 38 is RB with value 172. Both remain in order. The database by itself supplies neither a census alignment nor calibration.

**Reading the tables.** P counts ordinary pendants, N those with recorded knots and U distinct positive values. Sum and Max refer to known pendant readings. Top counts separately classified top cords. Exact, ±1 and Trees count internal relations or trees across all cord levels. R marks rich and S structured. A dash denotes a missing reading, unassigned locality or absent flag.

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0323 | 1000273 | UR087 | Santa | 288 | 257 | 21 | 954 | 26 | 1022.7 | 13 | 8 | 10 | 0 | RS |
| KH0324 | 1000270 | UR088 | Santa | 54 | 47 | 23 | 2,022 | 184 | 187.6 | 0 | 0 | 2 | 0 | R |
| KH0325 | 1000275 | UR089 | Santa | 204 | 172 | 40 | 2,410 | 71 | 767.9 | 0 | 6 | 12 | 2 | R |
| KH0326 | 1000274 | UR090 | Santa | 108 | 106 | 35 | 14,953 | 900 | 537.9 | 0 | 1 | 0 | 0 | R |
| KH0327 | 1000271 | UR091 | Santa | 90 | 54 | 21 | 852 | 73 | 144.5 | 0 | 1 | 5 | 0 | R |
| KH0328 | 1000272 | UR092 | Santa | 60 | 49 | 8 | 175 | 9 | 126.8 | 0 | 5 | 7 | 0 | R |

### Scope of the other archive names

The [archive index, Appendix A, pp. 151–152](https://dash.harvard.edu/server/api/core/bitstreams/4d1a7a66-75ac-404e-b344-92cc8cfe6497/content#page=162) supports UR060–082 for Puruchuco and 52 recordings for Inkawasi. The [bibliography, entries 368 and 392](https://www.khipufieldguide.com/guidebook/bibliography/by_article_bibliography.html) indexes six Puruchuco records here (KH0300, KH0301, KH0303, KH0304, KH0305, KH0310) and [CM009](https://www.khipufieldguide.com/catalog/CM009.html), which has no exact alias in this database. KH0304 falls outside archive 301. KH0404 is La Molina in the same region. The two historical investigator numbers UR115 and UR126 share KH0351 at Pachacamac.

The 22 Leymebamba records include KH0258 outside archive 100. Its dictionary describes Laguna de los Condores. KH0087's investigator note cites competing Nazca and Ancón labels for a basket. Do not assign blank records from that basket to Nazca. Arica custody alone leaves KH0084 and KH0295 unresolved. KH0295 may be a second part of KH0294 according to its note. Keep Lluta and Mollepampa separate.

## Bundles, lots and grouping evidence

The SQL archive codes cover 133 records. The site ranking groups exact cleaned labels. The summary also lists 43 repeated site and museum pairs, 23 repeated database lots and 23 repeated registry lots. A shared place or accession can represent different objects or separate parts of one object. Primary attachment IDs are preserved as raw leads because their target key is undeclared.

| Archive codebook group | Members | Rich | Structured | Both |
| --- | --- | --- | --- | --- |
| Circum-Ica | 15 | 12 | 1 | 1 |
| Ica | 37 | 21 | 2 | 2 |
| Leymebamba | 21 | 18 | 3 | 3 |
| Nazca | 8 | 6 | 1 | 1 |
| Pachacamac | 30 | 17 | 1 | 1 |
| Puruchuco | 22 | 13 | 0 | 0 |

### Selected associations explicit in investigator notes

Each excerpt is checked against `khipu_main.NOTES` for the cited source. Acquisition, wrapping and attachment describe different evidence.

| Source KH | Verbatim excerpt | Members |
| --- | --- | --- |
| KH0027 | AS026A and AS026B are joined | KH0027, KH0028 |
| KH0143 | loosely tied together | KH0142, KH0143 |
| KH0205 | AS187-189 were acquired together | KH0205, KH0206, KH0207 |
| KH0249 | unites khipu 257D/UR13 with 257C/UR12 and 257F/UR15 | KH0248, KH0249, KH0251 |
| KH0266 | UR033 is linked to UR032 | KH0265, KH0266 |
| KH0283 | group of four others that are attached | KH0283, KH0284, KH0285, KH0286, KH0287 |
| KH0290 | three tied together | KH0290, KH0291, KH0292 |
| KH0304 | UR66 and UR67 were wrapped together | KH0303, KH0304 |
| KH0370 | linked khipu, UR131A-C | KH0370, KH0371, KH0372 |
| KH0500 | tied to a short complete khipu | KH0500, KH0501 |
| KH0503 | 267A is tied to 267B | KH0503, KH0504 |
| KH0510 | Two Khipus tied to each other | KH0510, KH0511 |
| KH0512 | Two khipus tied to each other | KH0512, KH0513 |
| KH0609 | single khipu bundle with JC003 | KH0609, KH0610 |
| KH0612 | JC004 physically attached | KH0611, KH0612 |
| KH0618 | same bundle of khipus as JC012 and JC013 | KH0618, KH0619, KH0620 |

### Shared database accessions

Keys use the exact museum and number after stripping outer quotes and spaces. Empty and unnumbered lots are excluded. The independent registry grouping is in `collections.exact_lots.registry`.

| Museum | Number | Members |
| --- | --- | --- |
| Banco Central de la Reserva | ATE 3517 | KH0283, KH0284, KH0285, KH0286, KH0287 |
| Brooklyn Museum | X591a | KH0043, KH0044, KH0045, KH0046 |
| Hood Museum of Art, Dartmouth College, Hanover, New Hampshire | 55-32-13302 | KH0235, KH0236 |
| Lowie Museum, University of California, Berkeley | TK 4/5419 | KH0219, KH0220, KH0221 |
| Museo Chileno de Arte Precolombino | 21163 | KH0370, KH0371, KH0372 |
| Museum for World Culture, Goteborg | 1929.26.0157a-b | KH0352, KH0353 |
| Museum for World Culture, Goteborg | 32.7.3 | KH0354, KH0355, KH0356, KH0357 |
| Museum für Völkerkunde, Berlin | VA24371 | KH0138, KH0139 |
| Museum für Völkerkunde, Berlin | VA42528 | KH0114, KH0115 |
| Museum für Völkerkunde, Berlin | VA47106B | KH0178, KH0179 |
| Museum of Science, Buffalo, New York | C14459 | KH0225, KH0226, KH0227 |
| O. Nunez del Prado, Cuzco | 7B | KH0074, KH0075 |
| Peabody Museum, Harvard University | 41.52.30/293B | KH0035, KH0036, KH0037, KH0038, KH0039, KH0040, KH0041 |
| Proyecto Incahuasi | 12703-2014 | KH0500, KH0501 |
| Proyecto Incahuasi | 13092 | KH0503, KH0504 |
| Proyecto Incahuasi | 13831-2014 | KH0510, KH0511 |
| Proyecto Incahuasi | 9228-13 | KH0492, KH0494 |
| Proyecto Incahuasi | PAI-003-2016 | KH0609, KH0610 |
| Proyecto Incahuasi | PAI-005-2016 | KH0611, KH0612 |
| Proyecto Incahuasi | PAI-008-2016 | KH0618, KH0619, KH0620 |
| Rijksmuseum fur Volkerkunde, Leiden, Holland | 3344-1 | KH0290, KH0291, KH0292 |
| University Museum, University of Pennsylvania | SA4030 | KH0027, KH0028 |
| University Museum, University of Pennsylvania | SA4034 | KH0019, KH0021 |

## Reading and auditing the export

The canonical JSON array is ordered by KH. Raw fields use lowercase SQL names and `_row` retains SQLite rowid. The original khipu metadata is in `main`. Registry and historical names are retained alongside investigator aliases. Three root arrays contain pendants, top cords and other attachments. `root_order` interleaves them. Siblings sort by CORD_ORDINAL, then CORD_ID. Cluster order, within-cluster ordinal, investigator numbers, attachment positions, spacing and original notes remain available. No missing position was interpolated.

Ordinary pendants are level 1 excluding T, TPA, K, M and X. Top roots include level −1, T and TPA. K, M and X are other attachments. The per-cord classification takes precedence over conflicting group codes. Of 39,008 roots, 252 are tops. The 15,395 subsidiaries extend to absolute level 6. There are 8 tied root positions, 291 root parent discrepancies and 16 subsidiaries without parents. The latter retain their descendants in `detached`.

Per-cord value is the sum of knot.knot_value_type, including the recorded place contribution. Never multiply by NUM_TURNS or use knot_cluster.TOTAL_VALUE, which contains only zero or NULL. All knots sum to 8,585,362, of which 8,563,030 links to cords and 22,332 remains unlinked. 25,779 pendants have knot records, including 64 with a coded sum of zero. 12,363 have no knot rows and stay null. The observed pendant sum is 7,818,551. It can count both subtotals and their terms and has no implied fiscal unit.

The [final twist convention, figs. 11–12](https://www.academia.edu/144275210/Khipus_English_edition_) informs the S/Z ply field. TWIST and TWIST_ANGLE remain raw. There is no separate spin column. Only 1 cord has the explicit spin/ply/attachment shorthand parsed here. No reverse spin is inferred. R and V mean recto and verso. Unknown codes remain raw. Knot DIRECTION and AXIS_ORIENTATION are independent. The first Ascher component is primary color. Ranges retain FULL_COLOR, all components, operators and pigmentation. Hyphen means barber pole and colon means mottled. 1,497 cords have no Ascher color row. Five flag-zero colors resolve only to their own primary ID.

The 56,306 Ascher rows contain 1,065 distinct strings, including the empty string on 107 rows. Across all operator positions, 2,682 rows use barber pole and 10,737 use mottling. DB occurs 145 times across component fields but is absent from the 64-entry codebook. Its spelling is preserved without assigning a color description.

| Field | First code | Rows | Second code | Rows | Other or missing |
| --- | --- | --- | --- | --- | --- |
| primary_cord.twist | S | 366 | Z | 36 | 231 |
| cord.twist | S | 41,569 | Z | 3,402 | 9,432 |
| cord.attachment_type | R | 14,328 | V | 13,704 | 26,371 |
| knot.direction | S | 32,082 | Z | 66,028 | 12,567 |

### Arithmetic rules

For a group or color band, `known_sum` totals recorded values and `sum` requires complete coverage. Group runs use a local cluster or canuto and stop at non-pendants. Color bands are contiguous runs of at least two matching ordered FULL_COLOR sequences. For even groups of length four or more we also compare equal-size halves, inspired by the [Ascher sum overview](https://www.khipufieldguide.com/notebook/analyses/ascher_sums_overview.html). Half balances include 52 exact and 57 off by one, counted separately.

Relations compare adjacent groups and bands with their neighbors or edge cords, consecutive whole groups, contiguous ranges within groups or sibling lists, and parents with all direct subsidiaries. At least two positive terms are required. The target must exceed each term. Null and zero-coded readings cannot supply terms or targets. Delta is target minus term sum. The two near cases are ±1 and signal review only. No missing or damaged knot is reconstructed. The same target and ordered terms count once across rules.

For example, on KH0323, top cord 3021354 records 15. The preceding six cords 3021348–3021353 sum to 15 and the following six sum to 16. Both are retained, with deltas 0 and −1. The neighboring group and color band tests overlap here.

| Rule (overlapping) | Exact | Off by one |
| --- | --- | --- |
| adjacent_color_band | 93 | 54 |
| adjacent_group | 20 | 30 |
| color_band_edge | 16 | 27 |
| contiguous_subtotal | 752 | 1,035 |
| group_edge | 97 | 39 |
| multiple_groups | 14 | 22 |
| subsidiary_subtotal | 175 | 202 |
| subsidiary_sum | 53 | 49 |
| top_group | 38 | 9 |

Each tree references zero-based relation indexes. It expands one or more terms without reusing any cord. There are 17 wholly exact and 72 partly near trees. The deterministic search chooses one expansion per root, preferring nested explanations, exactness, depth and leaf count in that order. All local alternatives remain available. A tree's net delta can mask offsetting errors.

### SQLite coverage

The following records have cord rows but no associated knot or Ascher cord-color data. They remain in the export with unknown values. KH0146 has an LB color on the primary alone. Its investigator note refers to the description after AS130 on pages 850–851.

| KH | Cord rows without readings |
| --- | --- |
| KH0146 | 195 |
| KH0593 | 57 |
| KH0594 | 18 |
| KH0595 | 89 |
| KH0596 | 21 |
| KH0597 | 160 |
| KH0598 | 45 |
| KH0599 | 120 |

SQLite integrity check passed. Every source field and row, including codebooks and exceptions, was checked on read-back. 619 independent SQL aggregations agree on pendant counts, recorded counts, positive counts, positive diversity, sums and maxima. There are no declared foreign keys. The [schema inventory](../data/processed/okr_schema.json) includes DDL, indexes, column coverage, frequencies and dictionaries.

| Table | Rows | Unlinked | Columns | Primary key | FKs |
| --- | --- | --- | --- | --- | --- |
| archive_dc | 6 | 0 | 3 | — | 0 |
| ascher_canutito_color | 465 | 0 | 14 | — | 0 |
| ascher_canuto_color | 994 | 0 | 13 | — | 0 |
| ascher_color_dc | 64 | 0 | 8 | AS_COLOR_CD | 0 |
| ascher_cord_color | 56,306 | 412 | 28 | — | 0 |
| attachment_dc | 3 | 0 | 3 | — | 0 |
| beginning_dc | 9 | 0 | 3 | — | 0 |
| canutito | 493 | 0 | 11 | — | 0 |
| canuto | 236 | 0 | 18 | — | 0 |
| canuto_cluster | 70 | 26 | 15 | — | 0 |
| color_operator_dc | 6 | 0 | 3 | — | 0 |
| cord | 54,403 | 0 | 25 | CORD_ID | 0 |
| cord_classification_dc | 0 | 0 | 4 | — | 0 |
| cord_cluster | 14,847 | 0 | 18 | CLUSTER_ID | 0 |
| fiber_dc | 11 | 0 | 3 | — | 0 |
| grouping_class_dc | 12 | 0 | 3 | — | 0 |
| khipu_main | 619 | 0 | 24 | — | 0 |
| knot | 110,677 | 526 | 14 | — | 0 |
| knot_cluster | 60,169 | 248 | 12 | CLUSTER_ID | 0 |
| knot_type_dc | 8 | 0 | 4 | — | 0 |
| pigmentation_dc | 1 | 0 | 3 | — | 0 |
| primary_cord | 633 | 0 | 16 | — | 0 |
| regions_dc | 53 | 0 | 3 | provenance | 0 |
| sqlite_sequence | 0 | 0 | 2 | — | 0 |
| structure_dc | 3 | 0 | 3 | — | 0 |
| termination_dc | 7 | 0 | 3 | — | 0 |

The 1,212 unresolved rows reside in [okr_unlinked.json](../data/processed/okr_unlinked.json). All 493 canutitos use a zero khipu key and are linked through their cord instead. Repeated primary rows are retained for 8 primary IDs. 986 knot clusters have a NUM_KNOTS discrepancy. 2,421 cord references lead to another khipu's cluster and 1,495 lack a matching cluster ID, including zero IDs. Only local clusters are used. A conflicting root parent can use a cluster explicitly linked to its own primary. Per-cord flags preserve the conflicts. Treat empty strings, zeros and U codes according to field context.

## Reproduction

From `projects/inca-khipu`, use Python 3.10+ and Git. Clone the two pinned sources once in a new checkout. The program opens SQLite read-only and checks the SHA-256 of the database and both crosswalks. It retains the seven document exclusions in a standalone checkout and adds any further IDs in the local KHP-02 registry when present. The summary records the effective list in `document_exclusions`.

```sh
git clone https://github.com/khipulab/open-khipu-repository.git data/raw/open-khipu-repository
git -C data/raw/open-khipu-repository checkout --detach 4039ca51f4de661d80d0160596309c983a62a9c7
git clone https://github.com/khipulab/renaming.git data/raw/renaming
git -C data/raw/renaming checkout --detach d7b620886c8b4253efeb35ab892c65f6210e97d8
python3 src/ingest_okr.py
python3 src/ingest_okr.py --verify
python3 -m unittest discover -s tests -p 'test_ingest_okr.py' -v
```

The [summary](../data/processed/provenance_summary.json) records input and output checksums. The full JSON is generated locally. A [gzip copy](../data/processed/khipus_canonical.json.gz) is verified byte for byte after expansion. To read one khipu at a time use `iter_canonical(PROCESSED / CANON)` from `src.ingest_okr`. Use `--inspect` to regenerate the schema by itself.

Sources include the [OKR release](https://doi.org/10.5281/zenodo.18025748) and [historical alias crosswalk](https://github.com/khipulab/renaming/blob/d7b620886c8b4253efeb35ab892c65f6210e97d8/renaming.csv). See the [source licenses](../data/processed/okr_licenses.txt). A KH number identifies a catalogue record. Neither aliases nor multiple readings increase the count.

## Appendix of archive profiles

Column definitions appear above the Santa table.

### Puruchuco (23)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0297 | 1000264 | UR060 | Huaquerones | 112 | 83 | 7 | 169 | 16 | 184.5 | 0 | 6 | 9 | 0 | R |
| KH0298 | 1000246 | UR061 | Huaquerones | 41 | 31 | 22 | 1,182 | 148 | 106.0 | 0 | 0 | 0 | 0 | R |
| KH0299 | 1000243 | UR062 | Huaquerones | 22 | 21 | 20 | 3,242 | 620 | 88.0 | 0 | 0 | 0 | 0 | R |
| KH0300 | 1000259 | UR063 | — | 111 | 57 | 17 | 1,439 | 367 | 122.1 | 0 | 0 | 0 | 0 | R |
| KH0301 | 1000263 | UR064 | Huaquerones | 71 | 47 | 19 | 3,475 | 1,236 | 134.5 | 0 | 0 | 2 | 0 | R |
| KH0302 | 1000242 | UR065 | Huaquerones | 6 | 4 | 2 | 10 | 4 | 4.2 | 0 | 0 | 0 | 0 | — |
| KH0303 | 1000261 | UR066 | Huaquerones | 32 | 19 | 15 | 3,335 | 2,904 | 45.1 | 0 | 0 | 0 | 0 | R |
| KH0304 | 1000260 | UR067 | Huaquerones | 32 | 19 | 14 | 3,485 | 2,904 | 39.6 | 0 | 0 | 0 | 0 | R |
| KH0305 | 1000262 | UR068 | — | 73 | 51 | 21 | 3,501 | 1,236 | 158.9 | 0 | 1 | 2 | 0 | R |
| KH0306 | 1000245 | UR069 | Huaquerones | 32 | 23 | 15 | 519 | 140 | 66.1 | 0 | 0 | 1 | 0 | R |
| KH0307 | 1000247 | UR070 | Huaquerones | 26 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0308 | 1000248 | UR071 | Huaquerones | 26 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0309 | 1000249 | UR072 | Huaquerones | 61 | 59 | 17 | 468 | 100 | 238.0 | 0 | 6 | 4 | 1 | R |
| KH0310 | 1000250 | UR073 | — | 69 | 36 | 15 | 1,139 | 368 | 75.1 | 0 | 0 | 0 | 0 | R |
| KH0311 | 1000251 | UR074 | Huaquerones | 66 | 58 | 10 | 758 | 160 | 176.3 | 0 | 0 | 1 | 0 | R |
| KH0312 | 1000252 | UR075 | Huaquerones | 13 | 12 | 3 | 42 | 4 | 22.2 | 0 | 0 | 0 | 0 | — |
| KH0313 | 1000253 | UR076 | Huaquerones | 24 | 24 | 8 | 83 | 9 | 76.1 | 0 | 4 | 3 | 1 | R |
| KH0314 | 1000244 | UR077 | — | 12 | 3 | 3 | 1,006 | 1,000 | 1.5 | 0 | 1 | 0 | 0 | — |
| KH0315 | 1000254 | UR078 | Huaquerones | 11 | 7 | 5 | 249 | 219 | 11.5 | 0 | 0 | 0 | 0 | — |
| KH0316 | 1000255 | UR079 | Huaquerones | 30 | 25 | 11 | 236 | 50 | 74.7 | 0 | 1 | 0 | 0 | R |
| KH0317 | 1000256 | UR080 | Huaquerones | 14 | 7 | 4 | 47 | 23 | 8.1 | 0 | 0 | 0 | 0 | — |
| KH0318 | 1000257 | UR081 | Huaquerones | 6 | 2 | 2 | 6 | 4 | 1.1 | 0 | 0 | 0 | 0 | — |
| KH0319 | 1000258 | UR082 | Huaquerones | 44 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |

### Puruchuco region only (1)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0404 | 1000472 | UR165 | La Molina | 84 | 48 | 45 | 716,160 | 245,811 | 151.5 | 0 | 1 | 1 | 0 | R |

### Incahuasi / Inkawasi (52)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0491 | 1000597 | UR255 | Incahuasi | 84 | 62 | 34 | 4,886 | 238 | 234.7 | 2 | 8 | 0 | 0 | R |
| KH0492 | 1000598 | UR256 | Incahuasi | 118 | 99 | 74 | 24,438 | 2,002 | 517.4 | 0 | 8 | 0 | 0 | R |
| KH0493 | 1000595 | UR257 | Incahuasi | 10 | 10 | 10 | 263,246 | 98,718 | 34.6 | 0 | 0 | 0 | 0 | — |
| KH0494 | 1000599 | UR258 | Incahuasi | 41 | 41 | 27 | 1,993 | 347 | 197.1 | 0 | 0 | 0 | 0 | R |
| KH0495 | 1000600 | UR259 | Incahuasi | 13 | 11 | 4 | 31 | 4 | 21.6 | 0 | 0 | 3 | 0 | — |
| KH0496 | 1000601 | UR260 | Incahuasi | 24 | 24 | 14 | 694 | 116 | 93.8 | 0 | 5 | 6 | 1 | R |
| KH0497 | 1000602 | UR261 | Incahuasi | 12 | 7 | 7 | 338 | 116 | 12.2 | 0 | 0 | 0 | 0 | — |
| KH0498 | 1000603 | UR262 | Incahuasi | 138 | 98 | 79 | 25,282 | 3,088 | 440.0 | 0 | 2 | 4 | 1 | R |
| KH0499 | 1000604 | UR263 | Incahuasi | 236 | 121 | 14 | 448 | 14 | 242.4 | 0 | 1 | 0 | 0 | R |
| KH0500 | 1000605 | UR264 | Incahuasi | 210 | 148 | 61 | 4,677 | 180 | 621.1 | 0 | 0 | 1 | 0 | R |
| KH0501 | 1000606 | UR265 | Incahuasi | 14 | 13 | 4 | 30 | 7 | 28.0 | 0 | 1 | 2 | 0 | — |
| KH0502 | 1000607 | UR266 | Incahuasi | 129 | 90 | 64 | 93,841 | 4,273 | 378.1 | 0 | 2 | 0 | 0 | R |
| KH0503 | 1000608 | UR267A | Incahuasi | 79 | 75 | 47 | 6,412 | 239 | 397.7 | 0 | 15 | 0 | 0 | R |
| KH0504 | 1000609 | UR267B | Incahuasi | 103 | 93 | 63 | 23,969 | 1,411 | 503.8 | 0 | 13 | 2 | 0 | R |
| KH0505 | 1000610 | UR268 | Incahuasi | 128 | 112 | 91 | 556,242 | 15,039 | 639.3 | 0 | 1 | 0 | 0 | R |
| KH0506 | 1000611 | UR269 | Incahuasi | 273 | 190 | 119 | 219,464 | 2,853 | 903.7 | 0 | 18 | 3 | 0 | R |
| KH0507 | 1000612 | UR270 | Incahuasi | 158 | 144 | 89 | 23,656 | 1,720 | 852.0 | 0 | 5 | 1 | 0 | R |
| KH0508 | 1000613 | UR271 | Incahuasi | 32 | 32 | 10 | 8,736 | 1,760 | 110.7 | 0 | 2 | 5 | 0 | R |
| KH0509 | 1000614 | UR272 | Incahuasi | 173 | 105 | 24 | 790 | 54 | 295.9 | 0 | 5 | 7 | 0 | R |
| KH0510 | 1000615 | UR273A | Incahuasi | 78 | 22 | 21 | 9,377 | 891 | 27.7 | 0 | 0 | 0 | 0 | R |
| KH0511 | 1000616 | UR273B | Incahuasi | 109 | 32 | 28 | 33,828 | 3,991 | 45.6 | 0 | 1 | 0 | 0 | R |
| KH0512 | 1000617 | UR274A | Incahuasi | 88 | 50 | 31 | 12,408 | 1,020 | 142.0 | 0 | 1 | 0 | 0 | R |
| KH0513 | 1000618 | UR274B | Incahuasi | 95 | 65 | 44 | 49,698 | 3,900 | 0.0 | 0 | 2 | 0 | 0 | — |
| KH0514 | 1000619 | UR275 | Incahuasi | 112 | 107 | 83 | 110,776 | 4,273 | 653.4 | 0 | 10 | 1 | 0 | RS |
| KH0515 | 1000620 | UR276 | Incahuasi | 5 | 5 | 5 | 69 | 24 | 12.9 | 0 | 1 | 0 | 0 | — |
| KH0516 | 1000622 | UR277 | Incahuasi | 150 | 124 | 43 | 5,533 | 1,167 | 559.6 | 0 | 1 | 1 | 0 | R |
| KH0517 | 1000623 | UR278 | Incahuasi | 297 | 269 | 177 | 68,403 | 1,918 | 1821.4 | 0 | 0 | 0 | 0 | R |
| KH0518 | 1000621 | UR279 | Incahuasi | 12 | 12 | 11 | 893 | 160 | 43.0 | 0 | 0 | 0 | 0 | R |
| KH0519 | 1000624 | UR280 | Incahuasi | 37 | 24 | 22 | 2,230 | 280 | 0.0 | 0 | 0 | 1 | 0 | — |
| KH0608 | 1000625 | JC001 | Incahuasi | 36 | 36 | 14 | 732 | 80 | 140.6 | 0 | 2 | 7 | 0 | R |
| KH0609 | 1000626 | JC002 | Incahuasi | 4 | 4 | 3 | 8 | 3 | 8.0 | 0 | 0 | 1 | 0 | — |
| KH0610 | 1000627 | JC003 | Incahuasi | 8 | 8 | 5 | 71 | 11 | 20.7 | 0 | 0 | 0 | 0 | — |
| KH0611 | 1000628 | JC004 | Incahuasi | 18 | 13 | 6 | 63 | 9 | 26.4 | 0 | 1 | 1 | 0 | R |
| KH0612 | 1000629 | JC005 | Incahuasi | 149 | 100 | 44 | 3,155 | 913 | 368.6 | 0 | 3 | 5 | 0 | R |
| KH0613 | 1000630 | JC006 | Incahuasi | 12 | 12 | 7 | 198 | 98 | 36.0 | 0 | 0 | 0 | 0 | R |
| KH0614 | 1000631 | JC007 | Incahuasi | 3 | 3 | 3 | 18,892 | 8,153 | 6.0 | 0 | 0 | 0 | 0 | — |
| KH0615 | 1000632 | JC008 | Incahuasi | 6 | 6 | 4 | 22 | 6 | 13.9 | 0 | 2 | 0 | 0 | — |
| KH0616 | 1000633 | JC009 | Incahuasi | 76 | 70 | 25 | 827 | 62 | 303.1 | 0 | 5 | 8 | 0 | R |
| KH0617 | 1000634 | JC010 | Incahuasi | 160 | 78 | 23 | 887 | 50 | 0.0 | 0 | 2 | 0 | 0 | — |
| KH0618 | 1000635 | JC011 | Incahuasi | 87 | 64 | 14 | 310 | 23 | 0.0 | 0 | 8 | 11 | 0 | — |
| KH0619 | 1000636 | JC012 | Incahuasi | 30 | 22 | 3 | 36 | 3 | 32.3 | 0 | 1 | 1 | 0 | — |
| KH0620 | 1000637 | JC013 | Incahuasi | 59 | 45 | 18 | 513 | 76 | 0.0 | 0 | 3 | 2 | 0 | — |
| KH0621 | 1000638 | JC014 | Incahuasi | 10 | 10 | 1 | 20 | 2 | 10.0 | 0 | 12 | 8 | 0 | — |
| KH0622 | 1000639 | JC015 | Incahuasi | 10 | 7 | 3 | 22 | 4 | 9.8 | 0 | 0 | 0 | 0 | — |
| KH0623 | 1000640 | JC016 | Incahuasi | 9 | 8 | 1 | 8 | 1 | 7.1 | 0 | 0 | 0 | 0 | — |
| KH0624 | 1000641 | JC017 | Incahuasi | 5 | 5 | 3 | 302 | 69 | 10.0 | 0 | 0 | 0 | 0 | — |
| KH0625 | 1000642 | JC018 | Incahuasi | 10 | 4 | 4 | 1,289 | 569 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0626 | 1000643 | JC019 | Incahuasi | 3 | 3 | 3 | 65 | 32 | 6.0 | 0 | 0 | 1 | 0 | — |
| KH0627 | 1000644 | JC020 | Incahuasi | 3 | 3 | 1 | 1,890 | 630 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0628 | 1000645 | JC021 | Incahuasi | 4 | 2 | 2 | 1,357 | 757 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0629 | 1000646 | JC022 | Incahuasi | 12 | 7 | 4 | 17 | 7 | 9.5 | 0 | 0 | 1 | 0 | — |
| KH0630 | 1000647 | JC023 | Incahuasi | 33 | 20 | 8 | 188 | 12 | 0.0 | 0 | 0 | 1 | 0 | — |

### Leymebamba / Chachapoyas (22)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0237 | 1000023 | UR001 | Leymebamba | 388 | 178 | 86 | 75,787 | 8,308 | 526.1 | 1 | 5 | 10 | 0 | R |
| KH0238 | 1000012 | UR002 | Leymebamba | 69 | 69 | 55 | 34,756 | 8,817 | 400.7 | 0 | 1 | 3 | 0 | R |
| KH0239 | 1000020 | UR003 | Leymebamba | 279 | 139 | 8 | 263 | 11 | 216.4 | 0 | 20 | 19 | 0 | R |
| KH0240 | 1000024 | UR004 | Leymebamba | 442 | 335 | 78 | 11,161 | 2,230 | 1600.5 | 10 | 14 | 25 | 0 | RS |
| KH0241 | 1000005 | UR005 | Leymebamba | 47 | 36 | 27 | 1,486 | 135 | 132.6 | 0 | 0 | 2 | 0 | R |
| KH0242 | 1000025 | UR006 | Leymebamba | 561 | 307 | 19 | 1,050 | 21 | 721.4 | 3 | 39 | 44 | 3 | R |
| KH0243 | 1000006 | UR007 | Leymebamba | 45 | 29 | 4 | 52 | 10 | 43.4 | 0 | 0 | 2 | 0 | — |
| KH0244 | 1000001 | UR008 | Leymebamba | 6 | 6 | 6 | 502 | 200 | 16.8 | 0 | 0 | 0 | 0 | — |
| KH0245 | 1000019 | UR009 | Leymebamba | 143 | 91 | 15 | 390 | 61 | 231.6 | 0 | 10 | 11 | 3 | R |
| KH0246 | 1000004 | UR010 | Leymebamba | 157 | 142 | 45 | 2,930 | 153 | 709.4 | 0 | 3 | 7 | 0 | RS |
| KH0247 | 1000007 | UR011 | Leymebamba | 176 | 132 | 114 | 235,373 | 15,746 | 677.7 | 0 | 2 | 4 | 0 | R |
| KH0248 | 1000009 | UR012 | Leymebamba | 47 | 39 | 28 | 2,019 | 1,059 | 157.2 | 0 | 2 | 2 | 0 | RS |
| KH0249 | 1000008 | UR013 | Leymebamba | 22 | 17 | 12 | 451 | 90 | 43.1 | 0 | 1 | 3 | 0 | R |
| KH0250 | 1000011 | UR014 | Leymebamba | 20 | 13 | 11 | 224 | 65 | 30.3 | 0 | 1 | 1 | 0 | R |
| KH0251 | 1000010 | UR015 | Leymebamba | 62 | 56 | 50 | 27,438 | 2,565 | 286.9 | 0 | 1 | 0 | 0 | R |
| KH0252 | 1000018 | UR016 | Leymebamba | 220 | 163 | 40 | 2,292 | 99 | 647.0 | 0 | 16 | 15 | 3 | R |
| KH0253 | 1000021 | UR017 | Leymebamba | 84 | 77 | 31 | 1,161 | 211 | 352.9 | 2 | 8 | 6 | 0 | R |
| KH0254 | 1000003 | UR018 | Leymebamba | 27 | 27 | 25 | 26,473 | 9,018 | 126.9 | 0 | 0 | 0 | 0 | R |
| KH0255 | 1000000 | UR019 | Leymebamba | 13 | 6 | 5 | 78 | 28 | 7.2 | 0 | 0 | 0 | 0 | — |
| KH0256 | 1000002 | UR020 | Leymebamba | 22 | 22 | 21 | 25,545 | 5,004 | 98.1 | 0 | 0 | 0 | 0 | R |
| KH0257 | 1000022 | UR021 | Leymebamba | 134 | 119 | 15 | 465 | 61 | 422.7 | 0 | 14 | 12 | 1 | R |
| KH0258 | 1000045 | UR022 | Leymebamba | 266 | 164 | 70 | 6,418 | 572 | 621.8 | 0 | 2 | 4 | 0 | R |

### Pachacamac (90)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0042 | 1000333 | UR1034 | Pachacamac | 108 | 95 | 28 | 2,217 | 248 | 406.0 | 0 | 4 | 6 | 0 | R |
| KH0088 | 1000342 | AS075 | Pachacamac | 181 | 96 | 16 | 573 | 111 | 203.8 | 0 | 4 | 5 | 0 | R |
| KH0108 | 1000314 | UR1095 | Pachacamac | 146 | 141 | 42 | 5,976 | 2,113 | 738.9 | 0 | 4 | 5 | 0 | R |
| KH0109 | 1000315 | UR1096 | Pachacamac | 66 | 45 | 12 | 217 | 40 | 113.5 | 11 | 2 | 0 | 0 | RS |
| KH0110 | 1000039 | UR1097 | Pachacamac | 64 | 47 | 4 | 131 | 5 | 80.1 | 0 | 0 | 0 | 0 | — |
| KH0112 | 1000041 | UR1099 | Pachacamac | 48 | 48 | 41 | 15,505 | 755 | 258.8 | 0 | 0 | 0 | 0 | R |
| KH0114 | 1000043 | AS101 - Part 1 | Pachacamac | 9 | 9 | 4 | 700 | 180 | 20.9 | 0 | 0 | 0 | 0 | — |
| KH0115 | 1000044 | AS101 - Part 2 | Pachacamac | 16 | 16 | 5 | 920 | 120 | 41.4 | 0 | 1 | 0 | 0 | — |
| KH0116 | 1000046 | UR1102 | Pachacamac | 18 | 18 | 8 | 641 | 60 | 57.1 | 0 | 0 | 1 | 0 | R |
| KH0118 | 1000048 | UR1104 | Pachacamac | 21 | 21 | 21 | 205,515 | 37,076 | 93.6 | 0 | 0 | 0 | 0 | R |
| KH0124 | 1000054 | AS110 | Pachacamac | 20 | 19 | 16 | 424 | 167 | 73.8 | 0 | 0 | 4 | 0 | R |
| KH0125 | 1000055 | AS111 | Pachacamac | 7 | 7 | 5 | 975 | 675 | 18.1 | 0 | 0 | 0 | 0 | — |
| KH0126 | 1000056 | AS112 | Pachacamac | 39 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0132 | 1000074 | UR1118 | Pachacamac | 15 | 11 | 11 | 5,566 | 935 | 28.9 | 0 | 0 | 0 | 0 | — |
| KH0133 | 1000075 | UR1119 | Pachacamac | 7 | 6 | 6 | 105,087 | 49,676 | 14.4 | 0 | 0 | 0 | 0 | — |
| KH0135 | 1000077 | UR1121 | Pachacamac | 280 | 20 | 10 | 120 | 20 | 4.9 | 0 | 0 | 0 | 0 | R |
| KH0140 | 1000082 | AS125 | Pachacamac | 16 | 15 | 15 | 48,362 | 6,323 | 56.2 | 0 | 0 | 0 | 0 | R |
| KH0147 | 1000089 | UR1131 | Pachacamac | 146 | 124 | 66 | 6,646 | 343 | 638.9 | 0 | 0 | 0 | 0 | R |
| KH0150 | 1000092 | AS134 | Pachacamac | 13 | 8 | 6 | 239 | 94 | 13.8 | 0 | 0 | 0 | 0 | — |
| KH0155 | 1000114 | AS139 | Pachacamac | 12 | 9 | 6 | 3,977 | 3,800 | 18.9 | 0 | 0 | 0 | 0 | — |
| KH0160 | 1000119 | UR1144 | Pachacamac | 60 | 56 | 45 | 8,148 | 832 | 288.7 | 0 | 0 | 0 | 0 | R |
| KH0161 | 1000120 | UR1145 | Pachacamac | 88 | 73 | 43 | 19,077 | 1,630 | 330.6 | 0 | 2 | 3 | 0 | R |
| KH0167 | 1000126 | UR1151 | Pachacamac | 23 | 18 | 8 | 146 | 26 | 44.7 | 0 | 4 | 2 | 1 | RS |
| KH0172 | 1000131 | AS156 | Pachacamac | 64 | 61 | 11 | 3,846 | 360 | 208.4 | 0 | 0 | 0 | 0 | R |
| KH0174 | 1000133 | AS158 | Pachacamac | 18 | 12 | 5 | 149 | 77 | 20.7 | 0 | 0 | 0 | 0 | — |
| KH0180 | 1000137 | UR1163 | Pachacamac | 26 | 22 | 12 | 269 | 105 | 68.9 | 0 | 1 | 3 | 1 | R |
| KH0182 | 1000139 | UR1165 | Pachacamac | 19 | 13 | 11 | 444 | 157 | 31.9 | 0 | 0 | 0 | 0 | R |
| KH0184 | 1000141 | UR1167 | Pachacamac | 9 | 8 | 7 | 1,275 | 227 | 21.3 | 0 | 0 | 0 | 0 | — |
| KH0187 | 1000144 | AS170 | Pachacamac | 100 | 59 | 48 | 33,659 | 11,544 | 195.4 | 0 | 1 | 0 | 0 | R |
| KH0189 | 1000146 | AS172 | Pachacamac | 32 | 31 | 21 | 51,114 | 23,500 | 133.9 | 0 | 1 | 0 | 0 | R |
| KH0192 | 1000147 | UR1175 | Pachacamac | 224 | 185 | 75 | 9,685 | 445 | 954.6 | 0 | 0 | 2 | 0 | R |
| KH0205 | 1000160 | AS187 | Pachacamac | 3 | 3 | 3 | 302 | 132 | 6.0 | 0 | 0 | 0 | 0 | — |
| KH0206 | 1000161 | AS188 | Pachacamac | 12 | 11 | 11 | 593 | 134 | 36.1 | 0 | 0 | 0 | 0 | — |
| KH0207 | 1000162 | AS189 | Pachacamac | 23 | 20 | 14 | 227 | 40 | 67.9 | 0 | 1 | 3 | 0 | R |
| KH0351 | 1000327 | UR115/UR126 | Pachacamac | 28 | 11 | 8 | 140 | 60 | 13.7 | 0 | 0 | 0 | 0 | — |
| KH0363 | 1000324 | UR123 | Pachacamac | 59 | 45 | 18 | 1,160 | 340 | 145.8 | 0 | 2 | 2 | 0 | R |
| KH0364 | 1000325 | UR124 | Pachacamac | 43 | 9 | 7 | 739 | 620 | 5.7 | 0 | 0 | 0 | 0 | — |
| KH0434 | 1000507 | UR196 | Pachacamac | 78 | 46 | 16 | 359 | 61 | 110.9 | 0 | 4 | 5 | 1 | R |
| KH0435 | 1000508 | UR197 | Pachacamac | 215 | 157 | 47 | 23,155 | 4,657 | 640.3 | 0 | 1 | 3 | 0 | R |
| KH0437 | 1000510 | UR199 | Pachacamac | 126 | 98 | 23 | 1,627 | 78 | 349.5 | 0 | 0 | 0 | 0 | R |
| KH0438 | 1000511 | UR200 | Pachacamac | 79 | 64 | 59 | 23,902 | 1,445 | 306.3 | 7 | 0 | 0 | 0 | R |
| KH0439 | 1000512 | UR201 | Pachacamac | 101 | 75 | 63 | 32,446 | 1,490 | 334.2 | 9 | 1 | 0 | 0 | R |
| KH0440 | 1000513 | UR202 | Pachacamac | 77 | 58 | 26 | 4,225 | 700 | 207.7 | 0 | 3 | 0 | 0 | R |
| KH0446 | 1000519 | UR208 | Pachacamac | 148 | 101 | 34 | 6,388 | 600 | 0.0 | 0 | 0 | 2 | 0 | — |
| KH0450 | 1000523 | UR212 | Pachacamac | 195 | 161 | 61 | 6,511 | 479 | 791.5 | 0 | 9 | 20 | 2 | R |
| KH0451 | 1000524 | UR213 | Pachacamac | 99 | 82 | 47 | 6,301 | 1,486 | 379.3 | 0 | 1 | 8 | 1 | R |
| KH0452 | 1000525 | UR214 | Pachacamac | 16 | 15 | 8 | 73 | 15 | 44.6 | 0 | 1 | 3 | 0 | R |
| KH0454 | 1000527 | UR216 | Pachacamac | 32 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0456 | 1000529 | UR218 | Pachacamac | 62 | 62 | 36 | 8,810 | 932 | 323.0 | 0 | 1 | 2 | 0 | R |
| KH0463 | 1000536 | UR226 | Pachacamac | 36 | 32 | 31 | 10,773 | 2,529 | 142.2 | 0 | 0 | 1 | 0 | R |
| KH0467 | 1000540 | UR230 | Pachacamac | 35 | 29 | 20 | 753 | 171 | 105.5 | 0 | 3 | 2 | 0 | R |
| KH0479 | 1000548 | UR243 | Pachacamac | 28 | 26 | 14 | 439 | 201 | 94.3 | 0 | 0 | 0 | 0 | R |
| KH0480 | 1000555 | UR244 | Pachacamac | 72 | 67 | 16 | 401 | 48 | 254.8 | 0 | 2 | 8 | 1 | R |
| KH0481 | 1000550 | UR245 | Pachacamac | 7 | 7 | 5 | 36 | 11 | 18.1 | 0 | 0 | 0 | 0 | — |
| KH0482 | 1000556 | UR246 | Pachacamac | 30 | 30 | 16 | 1,104 | 151 | 122.6 | 4 | 2 | 0 | 0 | RS |
| KH0483 | 1000558 | UR247 | Pachacamac | 15 | 15 | 15 | 76,343 | 31,111 | 60.0 | 0 | 0 | 0 | 0 | R |
| KH0484 | 1000559 | UR248 | Pachacamac | 21 | 19 | 18 | 43,096 | 20,090 | 73.0 | 0 | 0 | 0 | 0 | R |
| KH0485 | 1000560 | UR249 | Pachacamac | 14 | 13 | 13 | 47,751 | 11,077 | 46.0 | 0 | 0 | 0 | 0 | R |
| KH0489 | 1000591 | UR253 | Pachacamac | 57 | 47 | 21 | 630 | 106 | 172.8 | 0 | 2 | 3 | 0 | R |
| KH0490 | 1000592 | UR254 | Pachacamac | 16 | 9 | 5 | 145 | 30 | 13.1 | 0 | 1 | 0 | 0 | — |
| KH0533 | 1000420 | HP001 | Pachacamac | 14 | 14 | 14 | 28,040 | 2,973 | 54.7 | 0 | 0 | 0 | 0 | R |
| KH0534 | 1000421 | HP002 | Pachacamac | 30 | 29 | 28 | 28,980 | 5,340 | 136.2 | 0 | 0 | 0 | 0 | R |
| KH0535 | 1000422 | HP003 | Pachacamac | 80 | 61 | 42 | 4,931 | 355 | 252.4 | 0 | 0 | 0 | 0 | R |
| KH0536 | 1000423 | HP004 | Pachacamac | 13 | 13 | 10 | 501 | 302 | 45.0 | 0 | 1 | 0 | 0 | R |
| KH0537 | 1000424 | HP005 | Pachacamac | 21 | 16 | 11 | 895 | 608 | 43.7 | 0 | 0 | 0 | 0 | R |
| KH0538 | 1000425 | HP006 | Pachacamac | 8 | 6 | 6 | 1,921 | 568 | 12.6 | 0 | 0 | 0 | 0 | — |
| KH0539 | 1000426 | HP007 | Pachacamac | 24 | 17 | 17 | 6,718 | 1,743 | 50.2 | 0 | 0 | 0 | 0 | R |
| KH0540 | 1000427 | HP008 | Pachacamac | 12 | 11 | 11 | 2,540 | 433 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0541 | 1000428 | HP009 | Pachacamac | 9 | 8 | 7 | 471 | 243 | 21.3 | 0 | 1 | 3 | 0 | — |
| KH0542 | 1000429 | HP010 | Pachacamac | 27 | 25 | 25 | 63,409 | 11,540 | 108.8 | 0 | 0 | 0 | 0 | R |
| KH0543 | 1000430 | HP011 | Pachacamac | 28 | 20 | 19 | 10,462 | 2,000 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0544 | 1000431 | HP012 | Pachacamac | 51 | 28 | 18 | 3,355 | 200 | 65.3 | 0 | 0 | 0 | 0 | R |
| KH0545 | 1000432 | HP013 | Pachacamac | 12 | 7 | 6 | 413 | 90 | 11.5 | 0 | 0 | 0 | 0 | — |
| KH0546 | 1000433 | HP014 | Pachacamac | 58 | 40 | 21 | 1,102 | 272 | 123.0 | 0 | 2 | 3 | 0 | R |
| KH0549 | 1000436 | HP017 | Pachacamac | 100 | 79 | 40 | 3,855 | 155 | 334.4 | 0 | 0 | 2 | 0 | R |
| KH0550 | 1000437 | HP018 | Pachacamac | 28 | 24 | 18 | 434 | 88 | 87.4 | 0 | 0 | 1 | 0 | R |
| KH0551 | 1000438 | HP019 | Pachacamac | 22 | 10 | 5 | 31 | 6 | 11.7 | 0 | 0 | 2 | 0 | — |
| KH0552 | 1000439 | HP020 | Pachacamac | 26 | 22 | 8 | 87 | 12 | 59.0 | 0 | 0 | 1 | 0 | R |
| KH0553 | 1000440 | HP021 | Pachacamac | 8 | 8 | 6 | 3,494 | 3,236 | 22.5 | 0 | 0 | 1 | 0 | — |
| KH0554 | 1000441 | HP022 | Pachacamac | 18 | 18 | 13 | 314 | 83 | 68.5 | 0 | 1 | 1 | 0 | R |
| KH0555 | 1000442 | HP023 | Pachacamac | 20 | 14 | 12 | 1,218 | 400 | 36.3 | 0 | 0 | 1 | 0 | R |
| KH0556 | 1000443 | HP024 | Pachacamac | 4 | 3 | 3 | 1,249 | 460 | 4.5 | 0 | 0 | 0 | 0 | — |
| KH0557 | 1000444 | HP025 | Pachacamac | 55 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0558 | 1000445 | HP026 | Pachacamac | 17 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0559 | 1000446 | HP027 | Pachacamac | 53 | 43 | 41 | 155,164 | 39,263 | 188.1 | 0 | 0 | 0 | 0 | R |
| KH0560 | 1000447 | HP028 | Pachacamac | 10 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0561 | 1000448 | HP029 | Pachacamac | 63 | 43 | 36 | 16,394 | 2,963 | 152.9 | 0 | 0 | 3 | 0 | R |
| KH0562 | 1000449 | HP030 | Pachacamac | 107 | 102 | 90 | 52,473 | 2,783 | 632.8 | 0 | 0 | 0 | 0 | R |
| KH0563 | 1000450 | HP031 | Pachacamac | 43 | 37 | 6 | 71 | 8 | 89.4 | 0 | 2 | 7 | 1 | R |
| KH0564 | 1000451 | HP032 | Pachacamac | 15 | 10 | 7 | 149 | 72 | 20.0 | 0 | 0 | 0 | 0 | — |

### Pachacamac spelling lead (1)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0431 | 1000504 | UR193 | Peru, Fundort: Pachacmac | 96 | 95 | 47 | 3,040 | 120 | 525.0 | 0 | 1 | 3 | 0 | R |

### Nazca (13)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0034 | 1000103 | UR1032 | Nazca | 410 | 149 | 7 | 257 | 11 | 162.4 | 0 | 5 | 3 | 0 | R |
| KH0142 | 1000084 | UR1127 | Nazca | 6 | 5 | 5 | 350 | 175 | 10.8 | 0 | 1 | 0 | 0 | — |
| KH0143 | 1000085 | AS128 | Nazca | 269 | 130 | 38 | 11,788 | 2,968 | 332.1 | 0 | 7 | 12 | 0 | R |
| KH0152 | 1000094 | UR1136 | Nazca | 180 | 162 | 61 | 5,258 | 180 | 868.1 | 0 | 1 | 4 | 0 | R |
| KH0156 | 1000115 | UR1140 | Nazca | 180 | 180 | 53 | 4,238 | 114 | 1035.9 | 0 | 5 | 9 | 0 | R |
| KH0193 | 1000148 | UR1176 | Nazca | 219 | 91 | 54 | 5,451 | 554 | 218.6 | 0 | 5 | 9 | 0 | R |
| KH0235 | 1000037 | AS215 | Nazca | 27 | 27 | 10 | 146 | 37 | 93.4 | 1 | 3 | 2 | 1 | RS |
| KH0236 | 1000038 | AS215F | Nazca | 2 | 1 | 1 | 1 | 1 | 0.5 | 0 | 0 | 0 | 0 | — |
| KH0272 | 1000098 | UR040 | Nazca | 33 | 9 | 6 | 45 | 21 | 6.9 | 0 | 0 | 0 | 0 | — |
| KH0349 | 1000292 | UR113 | Nazca | 332 | 268 | 67 | 9,146 | 620 | 1316.9 | 0 | 68 | 62 | 7 | RS |
| KH0350 | 1000287 | UR114 | Nazca | 219 | 85 | 13 | 374 | 20 | 125.6 | 0 | 2 | 2 | 0 | R |
| KH0361 | 1000322 | UR121 | Nazca | 23 | 16 | 13 | 1,112 | 856 | 42.4 | 0 | 2 | 3 | 0 | R |
| KH0362 | 1000323 | UR122 | Nazca | 72 | 51 | 49 | 86,434 | 15,652 | 203.9 | 0 | 1 | 0 | 0 | R |

### Atarco (6)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0259 | 1000307 | UR023 | Atarco | 10 | 9 | 4 | 20 | 4 | 18.8 | 0 | 1 | 0 | 0 | — |
| KH0260 | 1000306 | UR024 | Atarco | 10 | 9 | 2 | 23 | 3 | 12.8 | 0 | 0 | 3 | 0 | — |
| KH0262 | 1000303 | UR027 | Atarco | 14 | 14 | 2 | 16 | 2 | 19.1 | 0 | 3 | 2 | 0 | — |
| KH0263 | 1000304 | UR028 | Atarco | 74 | 58 | 9 | 256 | 102 | 145.9 | 0 | 4 | 10 | 1 | R |
| KH0264 | 1000305 | UR029 | Atarco | 35 | 31 | 6 | 64 | 7 | 77.1 | 0 | 3 | 6 | 0 | R |
| KH0293 | 1000309 | UR057 | Atarco | 21 | 21 | 5 | 102 | 20 | 54.3 | 0 | 0 | 0 | 0 | — |

### Other named Nazca localities (3)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0081 | 1000648 | AS068/UR281 | Monte de Cacatilla, Valle de Nazca | 215 | 200 | 126 | 53,093 | 5,928 | 1300.2 | 0 | 2 | 2 | 0 | R |
| KH0091 | 1000172 | AS078 | Hacienda Copara, Nazca | 27 | 23 | 9 | 101 | 10 | 59.5 | 0 | 0 | 3 | 0 | R |
| KH0436 | 1000509 | UR198 | Santa Clara, Nazca | 257 | 196 | 24 | 966 | 38 | 694.2 | 0 | 18 | 19 | 1 | R |

### Ica (49)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0113 | 1000042 | UR1100 | Ica | 66 | 62 | 19 | 787 | 259 | 251.7 | 0 | 6 | 19 | 1 | RS |
| KH0117 | 1000047 | UR1103 | Ica | 43 | 42 | 38 | 15,196 | 3,561 | 216.8 | 0 | 0 | 0 | 0 | R |
| KH0119 | 1000049 | UR1105 | Ica | 12 | 10 | 9 | 290 | 65 | 27.7 | 0 | 0 | 0 | 0 | — |
| KH0123 | 1000053 | UR1109 | Ica | 287 | 227 | 46 | 27,854 | 400 | 997.3 | 0 | 5 | 1 | 0 | R |
| KH0129 | 1000071 | AS115 | Ica | 48 | 42 | 33 | 12,045 | 663 | 187.0 | 7 | 0 | 0 | 0 | R |
| KH0130 | 1000072 | UR1116 | Ica | 13 | 12 | 10 | 556 | 170 | 38.3 | 0 | 0 | 1 | 0 | R |
| KH0131 | 1000073 | UR1117 | Ica | 11 | 11 | 7 | 4,793 | 4,230 | 33.0 | 0 | 0 | 1 | 0 | — |
| KH0134 | 1000076 | UR1120 | Ica | 32 | 32 | 32 | 292,175 | 43,372 | 161.4 | 0 | 0 | 0 | 0 | R |
| KH0137 | 1000079 | UR1123 | Ica | 70 | 58 | 46 | 15,647 | 1,575 | 266.9 | 0 | 1 | 0 | 0 | R |
| KH0141 | 1000083 | UR1126 | Ica | 93 | 91 | 20 | 2,875 | 214 | 391.1 | 0 | 1 | 0 | 0 | R |
| KH0144 | 1000086 | AS129 | Ica | 14 | 14 | 14 | 26,807 | 4,778 | 54.7 | 0 | 0 | 0 | 0 | R |
| KH0151 | 1000093 | UR1135 | Ica | 22 | 20 | 18 | 1,961 | 503 | 77.2 | 0 | 2 | 1 | 0 | R |
| KH0154 | 1000113 | UR1138 | Ica | 35 | 35 | 18 | 4,354 | 450 | 148.7 | 0 | 0 | 0 | 0 | R |
| KH0157 | 1000116 | UR1141 | Ica | 20 | 20 | 4 | 440 | 24 | 46.4 | 0 | 0 | 0 | 0 | — |
| KH0158 | 1000117 | AS142 | Ica | 12 | 11 | 7 | 127 | 15 | 30.2 | 0 | 0 | 1 | 0 | — |
| KH0159 | 1000118 | UR1143 | Ica | 30 | 30 | 28 | 362,158 | 97,357 | 145.7 | 0 | 0 | 0 | 0 | R |
| KH0162 | 1000121 | UR1146 | Ica | 108 | 95 | 18 | 624 | 64 | 355.0 | 0 | 12 | 11 | 0 | R |
| KH0166 | 1000125 | UR1150 | Ica | 27 | 26 | 23 | 2,118 | 475 | 114.8 | 0 | 1 | 0 | 0 | R |
| KH0168 | 1000127 | UR1152 | Ica | 80 | 69 | 53 | 12,286 | 853 | 342.5 | 0 | 5 | 1 | 0 | RS |
| KH0177 | 1000134 | UR1161 | Ica | 8 | 8 | 3 | 200 | 50 | 16.0 | 0 | 0 | 1 | 0 | — |
| KH0178 | 1000135 | UR1162A | Ica | 16 | 15 | 6 | 73 | 8 | 39.5 | 0 | 1 | 1 | 0 | R |
| KH0179 | 1000136 | UR1162B | Ica | 5 | 4 | 4 | 419 | 218 | 7.4 | 0 | 0 | 0 | 0 | — |
| KH0181 | 1000138 | AS164 | Ica | 22 | 22 | 16 | 325 | 55 | 89.9 | 0 | 1 | 2 | 0 | R |
| KH0183 | 1000140 | UR1166 | Ica | 222 | 67 | 29 | 981 | 65 | 99.2 | 0 | 2 | 8 | 0 | R |
| KH0188 | 1000145 | AS171 | Ica | 23 | 23 | 18 | 400 | 42 | 97.7 | 0 | 0 | 1 | 0 | R |
| KH0196 | 1000151 | UR1179 | Ica | 27 | 21 | 21 | 23,333 | 4,000 | 72.8 | 0 | 0 | 0 | 0 | R |
| KH0197 | 1000152 | UR1180 | Ica | 27 | 25 | 23 | 23,461 | 4,100 | 106.1 | 0 | 0 | 0 | 0 | R |
| KH0208 | 1000065 | AS190 | Ica | 101 | 0 | 0 | — | — | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0209 | 1000066 | AS191 | Ica | 7 | 6 | 4 | 64 | 30 | 11.9 | 0 | 1 | 0 | 0 | — |
| KH0210 | 1000067 | AS192 | Ica | 10 | 10 | 8 | 255 | 110 | 31.7 | 0 | 0 | 2 | 0 | — |
| KH0211 | 1000068 | AS193 | Ica | 8 | 7 | 5 | 18 | 5 | 15.8 | 0 | 0 | 0 | 0 | — |
| KH0212 | 1000061 | AS194 | Ica | 2 | 1 | 1 | 120 | 120 | 0.5 | 0 | 0 | 0 | 0 | — |
| KH0213 | 1000062 | AS195 | Ica | 1 | 1 | 1 | 120 | 120 | 1.0 | 0 | 0 | 0 | 0 | — |
| KH0214 | 1000069 | AS196 | Ica | 5 | 5 | 5 | 243 | 80 | 12.9 | 0 | 0 | 0 | 0 | — |
| KH0215 | 1000070 | AS197 | Ica | 9 | 9 | 9 | 12,602 | 5,726 | 29.9 | 0 | 0 | 0 | 0 | — |
| KH0219 | 1000026 | AS201 | Ica | 10 | 10 | 7 | 89 | 17 | 30.0 | 0 | 1 | 0 | 0 | — |
| KH0222 | 1000027 | AS204 | Ica | 11 | 6 | 1 | 6 | 1 | 3.3 | 0 | 0 | 0 | 0 | — |
| KH0406 | 1000474 | UR167 | Ica | 37 | 23 | 5 | 105 | 35 | 37.0 | 0 | 0 | 0 | 0 | — |
| KH0407 | 1000475 | UR168 | Ica | 17 | 14 | 8 | 182 | 34 | 36.5 | 0 | 0 | 2 | 0 | R |
| KH0432 | 1000505 | UR194 | Ica | 35 | 34 | 19 | 743 | 80 | 142.7 | 0 | 1 | 4 | 0 | R |
| KH0457 | 1000530 | UR219 | Ica | 65 | 58 | 7 | 4,260 | 650 | 155.3 | 0 | 0 | 0 | 0 | R |
| KH0458 | 1000531 | UR220 | Ica | 9 | 8 | 5 | 187 | 50 | 18.4 | 0 | 0 | 0 | 0 | — |
| KH0459 | 1000532 | UR221 | Ica | 10 | 8 | 4 | 705 | 307 | 14.9 | 0 | 0 | 0 | 0 | — |
| KH0460 | 1000533 | UR222 | Ica | 44 | 39 | 18 | 562 | 110 | 146.8 | 0 | 5 | 7 | 1 | RS |
| KH0461 | 1000534 | UR223 | Ica | 80 | 71 | 27 | 1,667 | 115 | 302.9 | 0 | 0 | 1 | 0 | R |
| KH0466 | 1000539 | UR229 | Ica | 189 | 97 | 51 | 3,123 | 153 | 283.8 | 0 | 3 | 2 | 0 | R |
| KH0474 | 1000552 | UR238 | Ica | 38 | 29 | 15 | 1,269 | 700 | 88.5 | 0 | 7 | 3 | 0 | R |
| KH0478 | 1000547 | UR242 | Ica | 205 | 177 | 39 | 2,219 | 170 | 813.3 | 0 | 13 | 9 | 0 | RS |
| KH0486 | 1000561 | UR250 | Ica | 19 | 18 | 4 | 59 | 10 | 0.0 | 0 | 3 | 1 | 0 | — |

### Other Ica and Circum-Ica labels (36)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0062 | 1000214 | UR1051 | Hacienda Ullujalla y Callengo | 30 | 27 | 20 | 922 | 225 | 106.7 | 5 | 0 | 0 | 0 | R |
| KH0063 | 1000170 | UR1052 | Hacienda Ullujalla y Callengo | 20 | 12 | 2 | 18 | 2 | 11.4 | 0 | 0 | 0 | 0 | — |
| KH0064 | 1000169 | UR1053 | Hacienda Ullujalla y Callengo | 20 | 12 | 5 | 33 | 10 | 18.6 | 0 | 0 | 2 | 0 | — |
| KH0065 | 1000179 | AS054 | Hacienda Ullujalla y Callengo | 21 | 19 | 15 | 2,456 | 451 | 68.8 | 0 | 1 | 0 | 0 | R |
| KH0066 | 1000182 | AS055 | Hacienda Ullujalla y Callengo | 3 | 3 | 3 | 4,582 | 2,427 | 6.0 | 0 | 0 | 0 | 0 | — |
| KH0085 | 1000367 | AS072 | Rancho San Juan, Ica Valley | 0 | 0 | 0 | — | — | 0.0 | 8 | 0 | 0 | 0 | — |
| KH0086 | 1000174 | AS073 | Rancho San Juan, Ica Valley | 25 | 6 | 6 | 698 | 490 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0111 | 1000040 | UR1098 | Between Ica and Pisco | 80 | 36 | 19 | 1,171 | 129 | 70.0 | 0 | 0 | 1 | 0 | R |
| KH0122 | 1000052 | UR1108 | Between Ica and Pisco | 34 | 23 | 6 | 72 | 17 | 43.7 | 0 | 1 | 2 | 1 | R |
| KH0127 | 1000057 | UR1113 | Between Ica and Pisco | 161 | 111 | 67 | 6,703 | 405 | 465.9 | 0 | 2 | 1 | 0 | R |
| KH0128 | 1000063 | UR1114 | Between Ica and Pisco | 339 | 157 | 69 | 8,758 | 703 | 445.7 | 0 | 9 | 11 | 1 | R |
| KH0163 | 1000122 | UR1147 | Ocucaje | 18 | 18 | 12 | 1,308 | 385 | 66.6 | 0 | 0 | 0 | 0 | R |
| KH0164 | 1000123 | UR1148 | Ocucaje | 20 | 20 | 20 | 12,336 | 2,060 | 87.8 | 0 | 0 | 0 | 0 | R |
| KH0165 | 1000124 | UR1149 | Ocucaje | 112 | 106 | 62 | 162,446 | 21,243 | 599.6 | 0 | 0 | 0 | 0 | R |
| KH0175 | 1000058 | AS159 | Between Ica and Pisco | 35 | 35 | 18 | 483 | 79 | 148.7 | 0 | 1 | 2 | 0 | RS |
| KH0176 | 1000064 | AS160 | Between Ica and Pisco | 23 | 19 | 11 | 211 | 30 | 56.3 | 0 | 0 | 0 | 0 | R |
| KH0190 | 1000059 | AS173 | Between Ica and Pisco | 13 | 13 | 10 | 249 | 66 | 45.0 | 0 | 0 | 0 | 0 | R |
| KH0191 | 1000060 | AS174 | Between Ica and Pisco | 13 | 13 | 10 | 205 | 95 | 45.0 | 0 | 1 | 1 | 1 | R |
| KH0379 | 1000407 | UR139 | Valle de Ica Hacienda Callango Ocucaje | 102 | 21 | 12 | 489 | 211 | 16.0 | 0 | 1 | 4 | 0 | R |
| KH0380 | 1000408 | UR140 | Valle de Ica Hacienda Callango Ocucaje | 38 | 24 | 4 | 38 | 4 | 35.2 | 0 | 3 | 1 | 0 | — |
| KH0382 | 1000406 | UR142 | Valle de Ica Hacienda Callango Ocucaje | 21 | 19 | 18 | 6,051 | 2,941 | 65.5 | 0 | 0 | 0 | 0 | R |
| KH0383 | 1000401 | UR143 | Valle de Ica Hacienda Callango Ocucaje | 22 | 18 | 18 | 5,216 | 2,889 | 62.6 | 0 | 1 | 1 | 0 | R |
| KH0389 | 1000413 | UR149 | Hacienda Ullujalla y Callengo | 131 | 85 | 44 | 3,438 | 234 | 302.9 | 17 | 0 | 6 | 0 | R |
| KH0391 | 1000404 | UR151 | Valle de Ica Hacienda Callango Ocucaje | 12 | 11 | 9 | 2,130 | 930 | 33.5 | 0 | 0 | 0 | 0 | — |
| KH0392 | 1000402 | UR152 | Hacienda Ullujalla y Callengo | 24 | 15 | 9 | 2,444 | 1,465 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0394 | 1000399 | UR154 | Valle de Ica Hacienda Callango Ocucaje | 20 | 18 | 17 | 3,696 | 346 | 67.6 | 0 | 0 | 0 | 0 | R |
| KH0395 | 1000398 | UR155 | Valle de Ica Hacienda Callango Ocucaje | 30 | 20 | 11 | 446 | 120 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0402 | 1000393 | UR162 | Valle de Ica Hacienda Callango Ocucaje | 17 | 14 | 12 | 28,410 | 9,980 | 0.0 | 0 | 0 | 0 | 0 | — |
| KH0408 | 1000477 | UR169 | Ica Valley, near Callango | 41 | 41 | 18 | 504 | 75 | 174.2 | 0 | 10 | 12 | 2 | RS |
| KH0425 | 1000495 | UR187 | Ica Valley, near Callango | 54 | 53 | 50 | 46,522 | 7,444 | 295.1 | 0 | 0 | 1 | 0 | R |
| KH0448 | 1000521 | UR210 | Ica/Pisco | 69 | 26 | 10 | 1,719 | 438 | 33.9 | 0 | 0 | 0 | 0 | R |
| KH0449 | 1000522 | UR211 | Ica/Pisco | 95 | 83 | 11 | 9,381 | 1,120 | 260.0 | 0 | 1 | 0 | 0 | R |
| KH0455 | 1000528 | UR217 | Ocucaje | 86 | 60 | 43 | 10,723 | 2,000 | 228.5 | 0 | 1 | 0 | 0 | R |
| KH0468 | 1000541 | UR231 | Ica/Pisco | 864 | 226 | 126 | 26,237 | 898 | 413.1 | 0 | 1 | 4 | 0 | R |
| KH0565 | 1000562 | HP033 | Ullujaya, Ocucaje, Ica | 24 | 23 | 10 | 118 | 16 | 76.3 | 0 | 0 | 0 | 0 | R |
| KH0566 | 1000563 | HP034 | Ullujaya, Ocucaje, Ica | 82 | 56 | 40 | 22,824 | 1,436 | 204.9 | 0 | 3 | 6 | 0 | R |

### Arica (5)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0268 | 1000318 | UR036/UR133 | Playa Miller #6, Arica, Chile | 7 | 7 | 4 | 18 | 4 | 16.3 | 0 | 0 | 1 | 0 | — |
| KH0294 | 1000298 | UR058A | Playa Miller #6, Arica, Chile | 58 | 41 | 7 | 81 | 7 | 86.9 | 0 | 6 | 7 | 0 | R |
| KH0320 | 1000319 | UR084 | Playa Miller #6, Arica, Chile | 6 | 4 | 2 | 8 | 5 | 4.2 | 0 | 0 | 0 | 0 | — |
| KH0369 | 1000316 | UR130 | Playa Miller #6, Arica, Chile | 56 | 31 | 19 | 1,050 | 108 | 74.2 | 0 | 1 | 2 | 0 | R |
| KH0373 | 1000317 | UR132 | Playa Miller #6, Arica, Chile | 9 | 9 | 8 | 114 | 25 | 28.5 | 0 | 0 | 0 | 0 | — |

### Lluta / Mollepampa (5)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0082 | 1000096 | AS069 | Lluta Valley | 1,404 | 270 | 80 | 10,888 | 585 | 329.2 | 0 | 1 | 1 | 0 | R |
| KH0083 | 1000279 | AS070/UR035 | Mollepampa | 88 | 32 | 26 | 4,125 | 748 | 55.3 | 0 | 0 | 0 | 0 | R |
| KH0370 | 1000300 | UR131A | Lluta Valley | 55 | 40 | 28 | 5,914 | 748 | 141.3 | 0 | 0 | 1 | 0 | R |
| KH0371 | 1000301 | UR131B | Lluta Valley | 64 | 42 | 30 | 5,870 | 1,152 | 136.6 | 0 | 0 | 0 | 0 | R |
| KH0372 | 1000302 | UR131C | Lluta Valley | 59 | 38 | 28 | 4,588 | 766 | 118.9 | 0 | 0 | 0 | 0 | R |

### Arica collection only (2)

| KH | SQLite ID | Investigator | Provenance | P | N | U | Sum | Max | Score | Top | Exact | ±1 | Trees | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KH0084 | 1000368 | AS071 | — | 251 | 19 | 6 | 58 | 11 | 4.0 | 0 | 7 | 7 | 1 | R |
| KH0295 | 1000299 | UR058B | — | 48 | 14 | 7 | 85 | 21 | 12.2 | 0 | 3 | 2 | 0 | R |
