# Outreach 01: Dr. Jon Clindaniel & Open Khipu Repository GitHub Issue

## Part A: Short Email to Dr. Jon Clindaniel

**To:** Dr. Jon Clindaniel (Director, Open Khipu Research Lab, University of Chicago)  
**Subject:** Two quick `khipu.db` errata on KH0471 (#82, #87) + two unlinked khipu pairs

Hi Dr. Clindaniel,

First, thank you for maintaining the Open Khipu Repository (`khipu.db`, v2.1.0). Having a clean relational database made it possible for an outsider like me to run systematic checks on the corpus.

I directed an automated multi-agent sweep (Gemini and Codex) over `khipu.db` and wanted to flag two things before sharing this more widely:

1. Two likely decimal-tier coding slips on KH0471 (VA 66837, UR234): in Clusters 11 and 12, cords #82 (START_POS 18.5 cm) and #87 (START_POS 19.0 cm) sit squarely in the 18 to 19 cm tens band with empty hundreds tiers, yet are coded as 100s (2100 and 2806 instead of 201[x] and 2086). I wrote up a concise GitHub issue with the exact CORD_IDs and SQL query for `khipulab/open-khipu-repository`.
2. Two inter-khipu accounting links we could not locate in published catalogs or recent sweeps: Berlin KH0118 (VA42527, Pachacamac) matching KH0471 (VA 66837) across 10 headers plus a 10-cord tail mirror, and Inkawasi KH0517 (UR278, UE 16) whose 9-cord group sums match 11 exact 4-digit headers on KH0502 (and 7 on KH0514), with KH0514's Level-2 subsidiaries closing the intact clusters to zero.

Before sharing this more widely, I wanted to ask if either link is already noted in unpublished OKR notes or work in progress, or if I am missing something obvious. The interactive write-up is here: https://almmaasoglu.github.io/khipu-accounting-study/ and the code and raw SQLite audit tables are on GitHub: https://github.com/almmaasoglu/khipu-accounting-study.

No rush at all, and thanks again for making OKR open.

Best,  
Alim Maasoglu

---

## Part B: Copy-Pasteable GitHub Issue for `khipulab/open-khipu-repository`

**Title:** `Data errata: KH0471 (#82, #87) decimal-tier coding via START_POS, plus minor notes on KH0326 (ord 73) and KH0049`

```markdown
### Summary

During a read-only audit of `data/khipu.db` (commit `4039ca51f4de661d80d0160596309c983a62a9c7` / v2.1.0), we noticed two apparent decimal-tier (`knot_value_type`) coding slips on `KH0471` (`UR234`, `VA 66837`) supported by vertical knot positions (`knot_cluster.START_POS`), plus two minor schema/coding notes on `KH0326` and `KH0049`.

*(All observations below are read-only database findings; physical confirmation from original recording sheets or museum photos should precede any edit.)*

### 1. `KH0471` (`KHIPU_ID = 1000544`, `UR234`, `VA 66837`): Clusters 11 and 12 `START_POS` tier shifts

Across Clusters 11 and 12 (`CORD_ORDINAL` 81 to 90, two 5-cord all-white clusters, `CLUSTER_ID` 1018069 and 1018070), vertical decimal tiers (`START_POS`) fall in four consistent bands:
- Thousands (1000s): `5.5 to 6.5 cm`
- Hundreds (100s): `11.0 to 12.5 cm`
- Tens (10s): `18.0 to 19.0 cm`
- Units (1s): `24.0 to 25.0 cm`

Two cords have empty hundreds bands (`11.0 to 12.5 cm`) and knots sitting at `18.5 to 19.0 cm` (tens band), but are currently coded `knot_value_type = 100`:

1. **Ordinal 82 (`CORD_ID = 3048051`, broken at `24.0 cm`):**
   - `KNOT_ID = 1092028, 1092029` (`START_POS = 5.5 cm`, `S`, `1000`) -> `2000`
   - `KNOT_ID = 1092030` (`START_POS = 18.5 cm`, `S`, coded `100`) -> currently sums to **`2100`**, while physical placement implies **`201[x]`** (matching `KH0118` ordinal 13 = `2016`).
2. **Ordinal 87 (`CORD_ID = 3048056`, intact `35.5 cm`):**
   - `KNOT_ID = 1092052, 1092053` (`START_POS = 6.0 cm`, `S`, `1000`) -> `2000`
   - `KNOT_ID = 1092054..1092061` (`START_POS = 19.0 cm`, `S` x 8, coded `100`) -> currently sums to **`2806`** with `L(6)` at `25.0 cm`, while physical placement implies **`2086`** (matching `KH0118` ordinal 18 = `2085` within 1 long-knot turn).

Reproducible SQLite check:
```sql
SELECT c.CORD_ORDINAL, c.CORD_ID, c.CORD_LENGTH, c.TERMINATION,
       kc.START_POS, k.TYPE_CODE, COUNT(*) AS n_knots, SUM(k.knot_value_type) AS val
FROM cord c
LEFT JOIN knot k ON k.CORD_ID = c.CORD_ID
LEFT JOIN knot_cluster kc ON kc.CLUSTER_ID = k.CLUSTER_ID AND kc.CORD_ID = k.CORD_ID
WHERE c.KHIPU_ID = 1000544 AND c.CORD_ORDINAL BETWEEN 81 AND 90
GROUP BY c.CORD_ORDINAL, kc.START_POS, k.TYPE_CODE
ORDER BY c.CORD_ORDINAL, kc.START_POS;
```

### 2. Two minor schema / coding notes for downstream parsers

- **`KH0326` (`UR090`, Santa Valley) ordinal 73 (`CORD_ID = 3021791`, `KNOT_ID = 1040939`):** `TYPE_CODE = 'L'` has `NUM_TURNS = 0.0` alongside `knot_value_type = 6` (`CHANGED_BY = 'gurton'`, `2020-04-15`). Parsers summing `NUM_TURNS` instead of `knot_value_type` lose 6 pesos on the Santa Valley first-column sum (354 vs. 360 across the 133 full groups). Also, ordinal 91 (`CORD_ID = 3021809`) carries `ATTACHMENT_TYPE = 'R'` across its 6 cords in SQLite (giving `69V / 64R` vs. published `70V / 63R`).
- **`KH0049` (`AS038/HP036`, `MNAAHP3550`):** All 108 Level-1 pendants (367 cords total; 565 L1 cords across 29 khipus) carry `SQL NULL` in `CORD_CLASSIFICATION` rather than an empty string `''`, which can cause strict `CORD_CLASSIFICATION = ''` filters to silently drop ordinary pendants.

### Reference
- Interactive summary: https://almmaasoglu.github.io/khipu-accounting-study/
- Reproducible code and audit tables: https://github.com/almmaasoglu/khipu-accounting-study
```
