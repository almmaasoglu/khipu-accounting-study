# Outreach 01 — Dr. Jon Clindaniel & Open Khipu Repository (GitHub Errata Issue)

---

## Part A: Direct Email to Dr. Jon Clindaniel

**To:** Dr. Jon Clindaniel, Director, Open Khipu Research Lab, University of Chicago  
**Subject:** Two candidate inter-khipu accounting links & minor `khipu.db` errata (`KH0471`, `KH0326`, `KH0049`)

Dear Dr. Clindaniel,

First, thank you and the Open Khipu Research Lab team for maintaining the Open Khipu Repository (`khipu.db`, v2.1.0 / commit `4039ca5`, DOI `10.5281/zenodo.18025748`). Having a clean, versioned relational corpus made it possible to run a systematic computational audit without relying on ad hoc transcriptions.

Using an automated inter-khipu alignment and auditing pipeline over OKR `khipu.db`, we surfaced two numerical correspondences that we could not locate in published catalogs, KFG bibliographies, or recent computational sweeps (including Contreras, Dec. 2026):

1. **Berlin Pair — `KH0118` (`AS104` / `N11` / `UR1104` / `UR224`, `VA42527`, Pachacamac) ↔ `KH0471` (`UR234`, `VA 66837`, Berlin unprovenanced).** These are two physically distinct artifacts (`21` monochrome white cords on a `55.5 cm` Z-twist primary vs. `98` multicolored cords in `14` clusters on a `78.0 cm` S-twist primary). All `14` four-digit cords of `KH0118` (`ord 8–21`) map directly onto `KH0471`: first across the `10` headers of Clusters 1–10 (`7` exact matches: `2007, 2080, 2247, 2578, 3419, 3159, 1407`; `1` single-tier shift `3102/3012`; `2` broken stubs `#41` and `#73`), and then mirrored position-for-position across Clusters 11–12 (`5+5` white cords matching `KH0118` Groups 3–4, adding exact matches `3159, 1407, 1385`, exact surviving prefixes on broken cords, and two vertical-height decimal-tier misreadings in OKR). Under a conservative empirical leave-out 4-digit cluster-head null, Clusters 1–10 alone clear a `53.17M` Bonferroni correction (`p ≤ 2.28 × 10⁻¹⁵`).
2. **Inkawasi Triad — `KH0517` (`UR278`, `#13833-2014`, Unit 20N UE 16) → `KH0502` (`UR266`, UE 12) & `KH0514` (`UR275`, UE 19).** All `21` consecutive data groups of `KH0517` (`G1–G20` and `G22`, separated by the single-cord divider `G21`) sum in strict sequence to the cluster leaders of the published `UR266`/`UR275` pair (`11` exact matches; all `10` remaining groups accounted for by physical `L+E(1)` compound knots, recorded breaks, explicit `CORD_NOTES='untied'`, or exact hundreds offsets; `p ≤ 6.40 × 10⁻¹³` for `k=10` heads / `≤ 5.78 × 10⁻¹⁵` for `k=11` under a leave-out 4-digit head null after `53.17M` Bonferroni). Including `KH0514`'s `13` Level-2 subsidiaries closes the intact clusters to exact zero.

Before we finalize a public preprint, I wanted to ask whether either correspondence already appears in unpublished OKR notes, works in progress, or upcoming database releases that we should cite or defer to.

In parallel, our raw SQLite checks turned up two apparent decimal-tier coding slips on `KH0471` (`#82` and `#87`, corroborated by vertical knot `START_POS` cm heights and `KH0118`), along with two minor schema/coding observations on `KH0326` (`ord 73`) and `KH0049` (`CORD_CLASSIFICATION`). I have prepared a concise, reproducible GitHub issue for `khipulab/open-khipu-repository` (summary attached / linked below) in case those notes are helpful for future data curation.

Full reproducible verification scripts and audit tables are available here: [Link to live research essay / GitHub repo].

Thank you for your time and for making this dataset openly available to the field.

Best regards,  
Alim Maasoglu  
[Affiliation / Independent Researcher]  
[Contact Email]

---

## Part B: Copy-Pasteable GitHub Issue for `khipulab/open-khipu-repository`

**Suggested Title:** `Data errata: KH0471 (#82, #87) decimal-tier coding via START_POS, plus minor coding notes on KH0326 (ord 73) and KH0049 (CORD_CLASSIFICATION)`  
**Suggested Labels:** `data-quality`, `errata`

```markdown
### Summary

During a read-only audit of `data/khipu.db` (pinned at commit `4039ca51f4de661d80d0160596309c983a62a9c7` / release `v2.1.0`, DOI `10.5281/zenodo.18025748`), we identified:

1. **Two apparent decimal-tier (`knot_value_type`) coding errors on `KH0471` (`UR234`, `VA 66837`)**, where single-knot clusters physically positioned at `18.5–19.0 cm` (the tens tier of Clusters 11–12) are coded as `100` instead of `10` because the hundreds tier is empty — independently corroborated by an inter-khipu alignment with `KH0118` (`AS104`, `VA42527`).
2. **Two minor coding/schema nuances** observed on **`KH0326` (`UR090`, ord 73)** and **`KH0049` (`AS038/HP036`)** that may be useful to document or verify against original recording sheets.

*(All database checks below are read-only observations; physical confirmation against original field sheets or museum photographs should precede any database modification.)*

---

### 1. `KH0471` (`KHIPU_ID = 1000544`, `UR234`, `VA 66837`): Two `knot_value_type` Tier Shifts in Clusters 11–12

Across Clusters 11 and 12 of `KH0471` (`CORD_ORDINAL` `81–90`, two `5`-cord all-white clusters, `CLUSTER_ID` `1018069` and `1018070`), vertical decimal register heights (`knot_cluster.START_POS`) are highly consistent:

- **Thousands (`1000`):** `5.5–6.5 cm`
- **Hundreds (`100`):** `11.0–12.5 cm`
- **Tens (`10`):** `18.0–19.0 cm`
- **Units (`1–9`):** `24.0–25.0 cm`

Two cords in this section have an empty hundreds register (`11.0–12.5 cm`) and knots sitting at `18.5–19.0 cm`, but those knots are currently coded `knot_value_type = 100`:

#### (a) `KH0471` ord `82` (`CORD_ID = 3048051`, `CLUSTER_ID = 1018069`, `CORD_LENGTH = 24 cm`, `TERMINATION = 'B'`)
- `KNOT_ID = 1092028, 1092029` (`knot_cluster.CLUSTER_ID = 1051146`, `START_POS = 5.5 cm`, `TYPE_CODE = 'S'`, `knot_value_type = 1000`) → `2000`
- **`KNOT_ID = 1092030`** (`knot_cluster.CLUSTER_ID = 1051147`, **`START_POS = 18.5 cm`**, `TYPE_CODE = 'S'`, `DIRECTION = 'Z'`, `NUM_TURNS = 0.0`):
  - **Currently coded:** `knot_value_type = 100` → cord sum **`2100`**
  - **Height-implied reading:** `18.5 cm` falls cleanly in the tens tier (`18.0–19.0 cm`; compare neighboring intact cords `#84` at `18.0 cm = 50` and `#89` at `18.0 cm = 80`), with the cord broken at `24.0 cm` (the units tier). Reassigning `KNOT_ID = 1092030` to `knot_value_type = 10` yields **`201[x]`**.
  - **Cross-khipu corroboration:** Clusters 11–12 (`ord 81–90`) mirror `KH0118` (`VA42527`) Groups 3–4 (`ord 12–21`) position-for-position across all 10 cords (exact intact matches on `#84 = 3159`, `#85 = 1407`, `#89 = 1385`, and exact surviving leading digits on broken cords `#81, #83, #86, #88`). The counterpart cord `KH0118 #13` (`CORD_ID = 3006542`) reads **`2016`**.

#### (b) `KH0471` ord `87` (`CORD_ID = 3048056`, `CLUSTER_ID = 1018070`, `CORD_LENGTH = 35.5 cm`, `TERMINATION = 'K'`)
- `KNOT_ID = 1092052, 1092053` (`knot_cluster.CLUSTER_ID = 1051157`, `START_POS = 6.0 cm`, `TYPE_CODE = 'S'`, `knot_value_type = 1000`) → `2000`
- **`KNOT_ID = 1092054`–`1092061`** (`8` knots in `knot_cluster.CLUSTER_ID = 1051158`, **`START_POS = 19.0 cm`**, `TYPE_CODE = 'S'`, `DIRECTION = 'Z'`, `NUM_TURNS = 0.0`):
  - **Currently coded:** `knot_value_type = 100` → cord sum **`2806`** (with `KNOT_ID = 1092062`, `L(6)` at `25.0 cm`)
  - **Height-implied reading:** `19.0 cm` falls squarely in the tens tier (`18.0–19.0 cm`), leaving the hundreds tier (`11.0–12.5 cm`) empty. Reassigning `KNOT_ID = 1092054`–`1092061` to `knot_value_type = 10` yields **`2086`**.
  - **Cross-khipu corroboration:** The counterpart cord `KH0118 #18` (`CORD_ID = 3006547`) reads **`2085`** (identical `2`, `0`, `8` leading digits, differing by a single turn in the units long knot).

#### Full Cluster 11–12 Reference Table (`KH0471` vs. `KH0118`)

| `KH0471` ord (`CORD_ID`) | Len / Term | `1000s` (`@cm`) | `100s` (`@cm`) | `10s` (`@cm`) | `1s` (`@cm`) | OKR Sum | `cm`-Implied | `KH0118` Pair (`CORD_ID`) |
| --- | --- | --- | --- | --- | --- | ---: | --- | --- |
| `#81` (`3048050`) | `18 cm`, `K` | `2` (`@6.0`) | `5` (`@11.5`) | — | — | `2500` | `2500` *(ends at 18 cm)* | `#12` (`3006541`): `2578` |
| **`#82` (`3048051`)** | `24 cm`, `B` | `2` (`@5.5`) | *(empty)* | **`1` (`@18.5`, coded `100`)** | *(broken)* | **`2100`** | **`201[x]`** | `#13` (`3006542`): `2016` |
| `#83` (`3048052`) | `6.5 cm`, `B` | `3` (`@5.5`) | *(broken)* | — | — | `3000` | `3[xxx]` | `#14` (`3006543`): `3419` |
| `#84` (`3048053`) | `44 cm`, `K` | `3` (`@6.0`) | `1` (`@12.0`) | `5` (`@18.0`) | `L(9)` (`@24.0`) | `3159` | `3159` | `#15` (`3006544`): `3159` |
| `#85` (`3048054`) | `46 cm`, `K` | `1` (`@6.5`) | `4` (`@12.5`) | *(empty)* | `L(7)` (`@25.0`) | `1407` | `1407` | `#16` (`3006545`): `1407` |
| `#86` (`3048055`) | `6.5 cm`, `B` | `2` (`@5.5`) | *(broken)* | — | — | `2000` | `2[xxx]` | `#17` (`3006546`): `2178` |
| **`#87` (`3048056`)** | `35.5 cm`, `K` | `2` (`@6.0`) | *(empty)* | **`8` (`@19.0`, coded `100`)** | `L(6)` (`@25.0`) | **`2806`** | **`2086`** | `#18` (`3006547`): `2085` |
| `#88` (`3048057`) | `16 cm`, `B` | `2` (`@5.5`) | `3` (`@11.0`) | *(broken)* | — | `2300` | `23[xx]` | `#19` (`3006548`): `2329` |
| `#89` (`3048058`) | `41 cm`, `K` | `1` (`@6.0`) | `3` (`@11.5`) | `8` (`@18.0`) | `L(5)` (`@25.0`) | `1385` | `1385` | `#20` (`3006549`): `1385` |
| `#90` (`3048059`) | `3 cm`, `B` | *(broken)* | — | — | — | `NULL` | `[broken]` | `#21` (`3006550`): `1501` |

#### Reproducible SQLite Query

```sql
SELECT c.CORD_ORDINAL, c.CORD_ID, c.CORD_LENGTH, c.TERMINATION,
       k.KNOT_ID, k.CLUSTER_ID AS KNOT_CLUSTER_ID, kc.START_POS,
       k.TYPE_CODE, k.NUM_TURNS, k.DIRECTION, k.knot_value_type
FROM cord c
JOIN khipu_main m ON c.KHIPU_ID = m.KHIPU_ID
LEFT JOIN knot k ON c.CORD_ID = k.CORD_ID
LEFT JOIN knot_cluster kc ON k.CLUSTER_ID = kc.CLUSTER_ID
WHERE m.OKR_NUM = 'KH0471' AND c.CORD_LEVEL = 1 AND c.CORD_ORDINAL BETWEEN 81 AND 90
ORDER BY c.CORD_ORDINAL, kc.START_POS, k.KNOT_ID;
```

---

### 2. Additional Minor Coding / Schema Notes

#### (a) `KH0326` (`UR090`, Santa Valley) — ord `73` (`CORD_ID = 3021791`)
- `KNOT_ID = 1040939` (`START_POS = 20.0 cm`) is recorded with `TYPE_CODE = 'L'`, **`NUM_TURNS = 0.0`**, `DIRECTION = 'U'`, and **`knot_value_type = 6`**.
- Summing `knot_value_type` gives `6` (leading to a `360` first-column sum across the `133` full Santa Valley rows), whereas reading `NUM_TURNS` for long knots yields `0` (and `354` on full rows, or `358` including the short row). Checking the original recording sheet for `UR090` cord `73` would clarify whether `NUM_TURNS = 0.0` is a missing turn entry for a 6-turn long knot or whether `knot_value_type = 6` needs review.
- *(Related minor note on `KH0326`: ord `91`, `CORD_ID = 3021809`, has `ATTACHMENT_TYPE = 'R'` in `khipu.db`, yielding a `69V/64R` identifier split across the 133 Santa rows vs. the `70V/63R` split reported in Medrano & Urton 2018.)*

#### (b) `KH0049` (`AS038/HP036`, `MNAAHP3550`) & `cord.CORD_CLASSIFICATION` Handling
- On `KH0049` (`KHIPU_ID = 1000565`), all `108` Level-1 cords (and all `367` cords across all levels) have `CORD_CLASSIFICATION IS NULL` rather than the empty string `''` used on `37,208` other Level-1 pendants (across the corpus, `565` Level-1 cords in `29` khipus—largely `HP*` entries—use `NULL`).
- Separately, `cord_classification_dc` currently has `0` rows, while Level-1 cords carry both structural codes (`T`, `TPA`, `M`, `K`, `X`) and non-structural/local classification letters on ordinary pendants (e.g., `KH0258` with `A`/`B`/`C`, `KH0242` with `PA`, `KH0288` with `Z`/`S`, plus `F` and `U`).
- Documenting the distinction between `NULL`, `''`, structural exclusions (`T`, `TPA`, `M`, `K`, `X`), and ordinary non-empty codes in `cord_classification_dc` or the README would help downstream analysts avoid silently filtering out valid records such as `KH0049` (which forms a published pair with `KH0362`).

---

### Context / Reference
Write-up and verification scripts: [Link to live research essay / GitHub repo]
```
