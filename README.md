# Hidden Ledgers in the Open Khipu Repository

**Live Research Monograph:** https://almmaasoglu.github.io/khipu-accounting-study/  
**Repository:** https://github.com/almmaasoglu/khipu-accounting-study  
**Directed by:** [Alim Maasoglu](https://x.com/almmaasoglu) · **Agents:** Gemini 4 Neon & GPT-6.3-Astra

An open, reproducible computational archaeology study and editorial monograph examining 619 Andean knotted-cord records (*khipus*) from the [Open Khipu Repository](https://github.com/khipulab/open-khipu-repository) (`4039ca5`) against 3,722 colonial Peruvian census/tribute views and across all 364,212 directed inter-khipu pairs.

## Headline Findings & Prior-Art Credits

1. **Berlin Pachacamac Pair (`KH0118` / `VA42527` ↔ `KH0471` / `VA 66837` — independently recovered; prior reports Oct–Nov 2026):** Two physically distinct khipus in Berlin’s Ethnologisches Museum align across ten consecutive cluster headers (`Bonferroni p ≤ 2.28 × 10⁻¹⁵`) and a ten-cord tail mirror (`Clusters 11–12`). First reported by Dario Morales (`dariodemh/quipus`, Report 33, Oct 2026; Zenodo `10.5281/zenodo.24600101`) and independently by David Alberto Bonilla Celis et al. (Nov 2026; Zenodo `10.5281/zenodo.24641027`, including the tail mirror). Our audit adds non-degenerate 4-digit head null proofs and confirms from raw centimeter knot heights (`#82 @ 18.5 cm`, `#87 @ 19.0 cm`) that **Karen Thompson’s Dec 2025 KFG fixes (`2100 → 2010`, `2806 → 2086`)** have not yet propagated into OKR SQLite v2.1.0 (`4039ca5`).
2. **Inkawasi Unit 20N Three-Tier Ledger & `KH0514` Subsidiary Structure (`KH0517` → `KH0502` & `KH0514`):** Independently recovering the `KH0517` alignment first reported by Morales (Oct 2026), Bonilla Celis et al. (Nov 2026), and Ricardo Yrupailla Meza (`stg101/quipu-brothers`, Nov 2026), we verify all 21 consecutive groups (`Bonferroni p ≤ 5.78 × 10⁻¹⁵`; 200,000-shuffle boundary randomization max `3/17` vs. `11/17`). Auditing all 25 non-zero clusters and all 13 Level-2 subsidiaries on `KH0514` reveals a strict attachment split: **11 attach to followers**—preserving all 10 Level-1-balanced clusters, closing `Cl 3` & `Cl 4` to zero (**12 of 25**), moving `Cl 2` to `+1`, and placing broken `KB` stubs on Equipo Kiwicha’s `-10` gaps (`Cl 5`, `Cl 6`)—whereas **`70` (`Cl 21`, `#94`) and `110` (`Cl 25`, `#106`) are the only two subsidiaries attached directly to Position-1 white leader cords**. Three intact-L1 clusters (`Cl 1`, `Cl 9`, `Cl 14`) remain unclosed.
3. **287-Million-Hypothesis Colonial Census Baseline (`KHP-06A`):** Across 604 eligible khipus, 78 multi-khipu bundles, and 3,722 colonial views (1532–1694), no new physical khipu ↔ Spanish *visita* match survives multiple-testing and round-number controls (`0` Bonferroni/BH survivors).

## Live Site & Local Preview

The editorial research monograph is published via GitHub Pages at **https://almmaasoglu.github.io/khipu-accounting-study/**. To preview [`site/`](site/) locally without any build step:

```bash
python3 -m http.server -d site 8080
# Open http://localhost:8080
```

## Reproduce All Tests & Audits

```bash
# Run all 70 regression tests against the tracked canonical OKR gzip
python3 -m pytest -q tests/

# Verify Santa Valley 1670 benchmark reconciliation (0 conflicts)
python3 -m src.matcher.audit

# Run 5-mode calibration (Santa Valley + 12/12 inter-khipu controls + 512 adversarial decoys)
python3 -m src.matcher.calibrate --seed 1670 --decoys 512 --trials 3999999
```

## Repository Structure

```text
khipu-accounting-study/
├── site/                # Zero-build editorial research monograph + interactive SVG figures & MP4s
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── data/figures_data.json
│   └── assets/          # 1280×720 H.264 reconstruction animations (.mp4 & .gif)
├── src/                 # OKR ingestion, 5-mode matcher, inter-khipu sweep, figure & data exporters
├── tests/               # 70 passing pytest tests
├── data/                # Canonical OKR gzip, Santa Valley 1670 benchmark, 118 parsed colonial JSONs
├── reports/             # Full technical reports (KHP-01, KHP-05, KHP-06A, KHP-06B, KHP-07B)
├── timeline/            # MISSION_TIMELINE.md (complete 180-event multi-agent provenance log)
└── outreach/            # Researcher & museum verification inquiries + OKR GitHub errata draft
```

## Data Attribution & License

Code in this repository is MIT-licensed. Primary khipu measurements derive from the [Open Khipu Repository](https://github.com/khipulab/open-khipu-repository) (`4039ca5`); see [`data/processed/okr_licenses.txt`](data/processed/okr_licenses.txt) for original repository licensing and attribution requirements.
