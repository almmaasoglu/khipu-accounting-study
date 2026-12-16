# Hidden Ledgers in the Open Khipu Repository

**Live Research Monograph:** https://almmaasoglu.github.io/khipu-accounting-study/  
**Repository:** https://github.com/almmaasoglu/khipu-accounting-study  
**Directed by:** [Alim Maasoglu](https://x.com/almmaasoglu) · **Agents:** Gemini 4 Neon & GPT-6.3-Astra

An open, reproducible computational archaeology study and editorial monograph examining 619 Andean knotted-cord records (*khipus*) from the [Open Khipu Repository](https://github.com/khipulab/open-khipu-repository) (`4039ca5`) against 3,722 colonial Peruvian census/tribute views and across all 364,212 directed inter-khipu pairs.

## Headline Findings

1. **Berlin Pachacamac Pair (`KH0118` / `VA42527` ↔ `KH0471` / `VA 66837`):** Two physically distinct khipus in Berlin’s Ethnologisches Museum align verbatim across ten consecutive cluster headers (`Bonferroni p ≤ 2.28 × 10⁻¹⁵`) and a ten-cord tail mirror (`Clusters 11–12`), anchoring unprovenanced `VA 66837` to Pachacamac, reconstructing two broken stubs (`#41 → 2016`, `#73 → 2178`), and exposing **two decimal-tier coding errors in `khipu.db`** from raw centimeter knot heights (`#82 @ 18.5 cm`, `#87 @ 19.0 cm`).
2. **Inkawasi Unit 20N Three-Tier Storehouse Ledger (`KH0517` → `KH0502` & `KH0514`):** The nine-cord groups of `KH0517` (`UR278`, UE 16) sum into eleven exact four-digit leaders on `KH0502` (`UR266`, UE 12) and seven on `KH0514` (`UR275`, UE 19) (`Bonferroni p ≤ 5.78 × 10⁻¹⁵`; 200,000-shuffle boundary randomization max random `3/17` vs. observed `11/17`). All 21 consecutive data groups reconcile physically, and incorporating `KH0514`’s 13 Level-2 subsidiary cords closes the storehouse accounts to zero.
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
