# Outreach 02 — Manuel (Manny) Medrano & Ashok Khosla

**To:** Manuel Medrano (Harvard University) & Ashok Khosla (The Khipu Field Guide)  
**Subject:** Berlin `VA42527` ↔ `VA 66837`, Inkawasi `UR278` → `UR266`/`UR275`, and a colonial *visita* null sweep

Dear Manny and Ashok,

I hope this note finds you both well. Your *Latin American Antiquity* (2024) paper on computational khipu analysis—particularly the mathematical rejoining of Berlin specimens—and the curated bibliographies and sketchbooks in *The Khipu Field Guide* were essential benchmarks for a computational audit we recently completed over the Open Khipu Repository (`khipu.db`, v2.1.0 / commit `4039ca5`).

Before finalizing a public preprint, I wanted to share two inter-khipu numerical correspondences from our sweep—along with a clean null result on colonial documents—and ask whether either pairing is already documented in unpublished KFG notebooks, Berlin notes, or works in progress.

### 1. Berlin Pair: `KH0118` (`AS104` / `N11` / `UR1104` / `UR224`, `VA42527`, Pachacamac) ↔ `KH0471` (`UR234`, `VA 66837`, unprovenanced)

- **Two distinct physical artifacts:** Raw `khipu.db` metadata rules out a duplicate entry (`KH0118`: `21` monochrome white cords in `(7, 4, 5, 5)`, `55.5 cm` Z-twist primary; `KH0471`: `98` multicolored cords in `14` clusters `(8×10, 5, 5, 6, 2)`, `78.0 cm` S-twist primary, uniformly Z-tied knots).
- **Clusters 1–10 headers (`ord 1, 9, …, 73`):** `KH0118` cords `#8–#17` align sequentially to the `10` cluster headers of `KH0471`: **`7` exact four-digit matches** (`2007, 2080, 2247, 2578, 3419, 3159, 1407`), `1` physical single-register shift (`3102` at `17.5 cm` vs. `3012` at `21.5 cm`), and `2` broken header stubs (`#41`, `6.5 cm`; `#73`, `8.0 cm`). Six of those seven exact 4-digit values appear zero times as cluster headers anywhere else in the `604`-khipu OKR corpus.
- **Clusters 11–12 (`ord 81–90`, two `5`-cord white clusters):** Immediately following the ten 8-cord clusters, `KH0471` mirrors **`KH0118` Groups 3 & 4 (`ord 12–21`, `5+5` cords)** across all `10` positions—adding exact intact matches on **`3159`**, **`1407`**, and **`1385`**, exact surviving prefixes on the broken cords (`2500`, `3[xxx]`, `2[xxx]`, `23[xx]`), and exposing two OKR decimal-tier coding slips where knots physically sitting on the `18.5–19.0 cm` tens tier were coded as `100`s (`#82`: `2100 → 201[x]` vs. `2016`; `#87`: `2806 → 2086` vs. `2085`).
- **Calibration & open questions:** Under a leave-out empirical 4-digit cluster-head null, Clusters 1–10 alone clear a `53.17M` full Bonferroni correction (`p ≤ 2.28 × 10⁻¹⁵`). If `VA 66837`'s Berlin *Eingangsbuch* entry confirms a Pachacamac/Central Coast or Gretzer-era lot, it would anchor an unprovenanced Berlin khipu directly to Pachacamac. Intriguingly, the `7` follower cords per cluster on `KH0471` do *not* sum to the header (already exceeding it in `5` of `8` intact-header clusters despite broken `KB:MB` cords at position 4), so the accounting relationship between the header and its `7` followers remains open.

### 2. Inkawasi Triad: `KH0517` (`UR278`, `#13833-2014`, Unit 20N UE 16) → `KH0502` (`UR266`, UE 12) & `KH0514` (`UR275`, UE 19)

- In Urton & Chu (2015, Appendix I), `UR278` (`#13833`) is noted only as 9-cord sets of low three-digit values, without linking it to the `UR266 ↔ UR275` pair from the same 14-khipu peanut cache.
- In `khipu.db`, **all `21` consecutive data groups of `KH0517` (`G1–G20` and `G22`, separated by the single-cord divider `G21`, `ord 179`)** sum in strict order to the cluster leaders of `KH0502` (and from `G5` onward, `KH0514`): **`11` exact matches** (`3618, 1506, 1384, 2919, 2089, 1842, 1876, 2229, 4273, 2950, 1278`), `4` groups off by `±1` directly tied to physical `L+E(1)` compound knots (`G14: 3095` vs. `3095+E(1)=3096`; `G18: 2115` with `L(5)+E(1)` vs. `KH0502 #86 = 2114`, whose `YB` subsidiary `3053821 = 94` reconciles `KH0514 #66 = 2020`; `G20: 2105/2106`; `G22: 1654/1653`), `4` shortfalls matched by broken stubs or explicit `CORD_NOTES='untied'` (`G5, G9, G11, G16`), and `2` exact hundreds-place offsets (`G13: −100`, `G19: +300`).
- Under a leave-out empirical 4-digit head null, `KH0517 → KH0502` clears full `53.17M` Bonferroni at `p ≤ 6.40 × 10⁻¹³` (`k=10` heads) / `≤ 5.78 × 10⁻¹⁵` (`k=11`). Including `KH0514`'s `13` Level-2 subsidiaries closes its intact clusters (`KH0514` Clusters `3, 4, 8, 10, 16, 17`) to exact zero, showing a 3-tier hierarchy (with a fourth peanut-cache khipu, `KH0506` / `UR269` / UE 11, also sharing `6` exact 4-digit numbers and `46/47` deductions out of sequence).

### 3. Transparent Null Result on Colonial *Visitas*

Separately, we tested `604` OKR khipus and `78` multi-khipu bundles against `3,722` structured views from `118` colonial census and tribute files (**`286,927,281` numerical hypotheses**, calibrated against Santa Valley 1670 `KH0323–KH0328`). After applying multiplicity, rounding/heaping, and order-preservation safeguards, **zero** new khipu–document pairings qualified for promotion—leaving the Santa Valley 1670 identification as the sole extant verified archival match in our test corpus.

Could you let me know if either `VA42527 ↔ VA 66837` or `UR278 → UR266/UR275` is already known from your KFG work or ongoing research? We want to be careful about attribution and prior notes before sharing anything publicly.

The full audit write-up and reproducible scripts are here: [Link to live research essay / GitHub repo].

Warm regards,  
Alim Maasoglu  
[Affiliation / Independent Researcher]  
[Contact Email]
