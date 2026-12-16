"""Reproducible KHP-05 calibration and human-readable audit."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from collections import Counter
from dataclasses import replace
from time import perf_counter

import numpy as np

from . import DATA, PROJECT, census
from .audit import santa_audit
from .census import Document, Roll, Vector
from .controls import controls, lluta
from .engines import accounts, mode_b, partition
from .features import Tree, catalog
from .stats import ALPHA, adjust, b_null, decoys
from .sweep import scan


def synthetic(roll, size, seed):
    """Adversarial six-unit tables. Each also exposes a vector and a tree."""
    values, counts, tribute = decoys(roll, size, np.random.default_rng(seed))
    for j, (row, n, t) in enumerate(zip(values, counts, tribute)):
        parts = tuple(map(int, row))
        yield Document(
            f"decoy/{j}",
            None,
            frozenset(),
            {},
            (Vector("parts", parts),),
            (Roll(parts, int(n), int(t)),),
            (Tree("stated", int(n), tuple(Tree(str(i), v) for i, v in enumerate(parts))),),
        )


def timed(label, func, *args, **kwargs):
    s = perf_counter()
    result = func(*args, **kwargs)
    print(f"{label} {perf_counter() - s:.3f}s", flush=True)
    return result


def moieties(fixture, roll):
    units = fixture["spanish_colonial_document"]["pachacas"]
    observed = fixture["moiety_alignments_compared"]["khipu_bundle_published_six_cord_group_split"]
    target = observed["verso_groups"], observed["recto_groups"]
    out = {}
    for key in ("fitzpatrick_2024_moiety", "medrano_urton_2018_moiety"):
        sel = [i for i, row in enumerate(units) if row[key].startswith("verso")]
        v = sum(roll.parts[i] for i in sel)
        split = (v, sum(roll.parts) - v)
        out[key] = (split, sum(abs(x - y) for x, y in zip(split, target)), tuple(sel))
    return target, out


def order_sensitivity(account, roll):
    permutations = np.array(list(itertools.permutations(roll.parts)))
    score = mode_b(
        account,
        permutations,
        np.full(len(permutations), roll.stated),
        np.full(len(permutations), roll.tribute),
    )[0]
    return int(np.sum(score >= score[0] - 1e-10)), len(score)


def phase_sensitivity(f, records, roll):
    """Exhaust all per-object cyclic phase choices without disrupting periodicity.
    Freeze the attachment evidence and the roll. Rotate sums and holes together.
    """
    bands = [records[k].bands[0] for k in f.ids]
    m = bands[0].m
    phases = np.indices([m] * len(bands)).reshape(len(bands), -1)
    j = np.arange(m)[None, :]
    sums = sum(np.array(b.columns)[(offset[:, None] + j) % m] for b, offset in zip(bands, phases))
    holes = sum(np.array(b.holes)[(offset[:, None] + j) % m] for b, offset in zip(bands, phases))
    scores = (1 - holes / len(f.bands[0].rows)) / (
        1 + abs(sums - roll.tribute) / max(1, 0.03 * roll.tribute)
    )
    scores[:, 1:] *= 0.8
    best = scores.max(axis=1)
    return int(np.sum(best >= best[0] - 1e-10)), len(best)


def prepare(seed, size, inputs=None):
    records = timed("OKR", catalog)
    fixture = json.loads((DATA / "benchmarks/santa_valley_1670.json").read_text())
    target = census.santa(fixture)
    real = timed("Census loader", list, census.load(inputs))
    null = list(synthetic(target.rolls[0], size, seed))
    return records, fixture, target, real, null


def evaluate(records, fixture, target, real, null, n, control_n, seed):
    # The bundle was generated with every other site + museum cell from OKR.
    # No census identifiers enter the scorer or the screen.
    pool = [*null, *real, target]
    np.random.default_rng(seed).shuffle(pool)
    rows, grid, timing = timed("Mixed B scan", scan, records, pool, "B", 199, seed)
    summary = fixture["khipu_bundle"]["bundle_summary"]
    f = records["+".join(summary["okr_nums"])]
    audit = santa_audit(records, fixture)
    account = next(accounts(f))
    roll = target.rolls[0]
    known = next(
        x
        for x in rows
        if x["document"] == target.name and x["khipu"] == f.name and x["left"] == "band"
    )
    test = timed(
        "Santa, fixed object and phase nulls",
        b_null,
        account,
        roll,
        n,
        np.random.default_rng(seed + 1),
        f.bands[0],
    )
    published, models = moieties(fixture, roll)
    legacy = replace(
        account,
        splits=(published, account.splits[1]),
        columns=(audit["turns_with_partial"],) + account.columns[1:],
        holes=(audit["turns_holes"],) + account.holes[1:],
    )
    alt = timed("Alternate reading", b_null, legacy, roll, n, np.random.default_rng(seed + 2))
    print("Fixed object", test, flush=True)
    print("Alternate", alt, flush=True)
    # This control, specified before scoring, always gets the deep fixed budget.
    known["p_numeric"] = test.p_numeric
    q, bon = adjust([r["p_numeric"] for r in rows], grid["B"])
    i = rows.index(known)
    beats = [x for x in rows if x["score"] >= test.score - 1e-10 and x is not known]
    rank = 1 + sum(x["score"] > test.score + 1e-10 for x in rows)
    comp = {x["document"] for x in beats if x["document"].startswith("decoy/")}
    print("Rank", rank, "decoys tying/beating", len(comp), "of", len(null), flush=True)
    inter = timed("Published accounting tests", controls, records, control_n, seed)
    for result in inter:
        print(result, flush=True)
    negatives, cells, times = timed(
        "Adversarial grid", scan, records, null, "ABCDE", 1_000_000, seed, True
    )
    violators = {x["document"] for x in negatives if x["p_numeric"] < ALPHA}
    promoted = {x["document"] for x in negatives if x["status"] == "HIGH_CONFIDENCE"}
    print(
        f"Numeric false positives {len(violators)}/{len(null)}, promoted {len(promoted)}/{len(null)}"
    )
    if len(null) < 500 or n < 1_000_000 or control_n < 999:
        raise ValueError("insufficient calibration budget")
    if not (
        audit["same_starts"]
        and not audit["first_conflicts"]
        and audit["canonical_VR"] == (69, 64)
        and audit["canonical_columns"][0] == 360
        and audit["full"] == 133
        and audit["turns_with_partial"] == 358
        and audit["turns_holes"] == 14
    ):
        raise ValueError(f"source reconciliation changed: {audit}")
    if not (
        rank == 1
        and not beats
        and test.p_rotation < ALPHA
        and max(x.p_numeric for x in inter) < 0.01
        and not promoted
    ):
        print("ATTENTION: replication or adversarial separation failed.", flush=True)
    return {
        "records": records,
        "fixture": fixture,
        "target": target,
        "real": real,
        "null": null,
        "rows": rows,
        "grid": grid,
        "f": f,
        "audit": audit,
        "account": account,
        "test": test,
        "legacy": legacy,
        "alt": alt,
        "models": models,
        "published": published,
        "known": known,
        "q": q[i],
        "bon": bon[i],
        "beats": beats,
        "rank": rank,
        "comp": comp,
        "inter": inter,
        "negatives": negatives,
        "cells": cells,
        "times": times,
        "violators": violators,
        "promoted": promoted,
        "control_n": control_n,
        "seed": seed,
        "timing": timing,
    }


def data_digest(paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(str(path.relative_to(DATA)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def probes(records, n, seed):
    """Injected copies for modes lacking a published Spanish correspondence."""
    from .engines import vector, vectors
    from .stats import vector_null

    rng = np.random.default_rng(seed)
    for mode, name in (("A", "clusters"), ("D", "family/sum"), ("E", "columns")):
        f, v = next(
            (f, x)
            for f in records.values()
            for m, x in vectors(f)
            if m == mode
            and x.name == name
            and 6 <= len(x.values) <= 12
            and min(x.values) > 15
            and len(set(x.values)) == len(x.values)
        )
        score = vector(v.values, v.values).score
        p, _ = vector_null(v.values, v.values, score, n, rng)
        yield mode, f.name, v.name, len(v.values), score, p


def report(v, inputs, elapsed, probes):
    records = v["records"]
    real = v["real"]
    target = v["target"]
    test, alt = v["test"], v["alt"]
    account, legacy = v["account"], v["legacy"]
    f = v["f"]
    audit = v["audit"]
    roll = target.rolls[0]
    control_n = v["control_n"]
    size = len(v["null"])
    rejected = len(v["violators"])
    grid = v["grid"]["B"]
    cells = v["cells"]
    times = v["times"]
    inter = v["inter"]
    published = v["published"]
    nrolls = sum(bool(d.rolls) for d in real)
    complete = sum(any(x.tribute for x in d.rolls) for d in real)
    active = len({d.source["path"] for d in real if "path" in d.source})
    folders = Counter(p.parent.name for p in inputs)
    files_by_schema = Counter()
    for path in inputs:
        x = json.loads(path.read_text())
        if "vectors" in x or "units" in x:
            files_by_schema[path.relative_to(DATA / "processed").parts[0]] += 1
    checksum = data_digest(inputs)
    exact = order_sensitivity(account, roll)
    old = order_sensitivity(legacy, roll)
    phase = phase_sensitivity(f, records, roll)
    left, right = lluta(records["KH0082"], records["KH0083"])
    fitz, med = v["models"].values()
    parts = partition(roll.parts, published)
    total = sum(cells.values())
    singles = sum(len(f.ids) == 1 for f in records.values())
    bands = sum(bool(f.bands) for f in records.values())
    with_geo = sum(bool(x["geo_match"]) for x in v["rows"])
    passed = (
        test.p_numeric < ALPHA
        and v["q"] <= 0.05
        and not v["beats"]
        and not rejected
        and max(x.p_numeric for x in inter) < 0.01
    )
    state = "PASS" if passed else "HOLD"
    result = [
        f"""# KHP-05 calibration · {state}

**The Santa bundle ranks #{v["rank"]} by Mode B score.** {len(v["comp"])} of {size} matched synthetic rolls tied or beat it. The fixed-artifact test gives **p_numeric = {test.p_numeric:.9g}** ({test.hits:,} exceedances in {test.n:,} draws), BH q = {v["q"]:.6g} and Bonferroni = {v["bon"]:.6g}. The board requires p < 10⁻⁶. {"The numeric control passed." if passed else "Keep discovery promotion on hold."} No new document correspondence is claimed.

**Changing the weights cannot close the gap for these features.** In {test.dominating:,} of {test.n:,} matched draws ({test.dominating / test.n:.6%}), a decoy equaled or exceeded Corongo on count, split and tribute simultaneously. Every score that increases with each of these three component fits must count at least those ties or improvements on this draw set. This bounds the observed tail fraction from below. More draws refine its estimate. An independently transcribed breakdown by pachaca or person would add information.

The observed alignment is much rarer if the null also breaks the column positions within each block (p = {test.p_rotation:.9g}). That tests the organization of the khipus as well as roll agreement. A coherent but unrelated khipu can have strong columns. Only the fixed-artifact result governs document specificity.

## Santa Valley, 1670

The extractor recovered KH0323–KH0328 from the same site and museum rule used throughout the catalog. No census values, group boundaries or published partitions enter extraction. This is a replication of known data. The expected answer was available during development.

| OKR record | Full rows | Identifier V | Identifier R | First column | Blank or zero | Tops | Markers |
|---|---:|---:|---:|---:|---:|---:|---:|"""
    ]
    for k in f.ids:
        member = records[k]
        (b,) = member.bands
        r, s = b.split()
        result.append(
            f"| {k} | {len(b.rows)} | {r} | {s} | {b.columns[0]} | {b.holes[0]} | {len(member.tops)} | {len(member.markers)} |"
        )
    result.append(f"""| **Full bundle** | **{account.count}** | **{account.splits[0][0]}** | **{account.splits[0][1]}** | **{account.columns[0]}** | **{account.holes[0]}** | **{len(f.tops)}** | **{len(f.markers)}** |

All {audit["full"]} block starts agree with the [KHP-02 fixture](../data/benchmarks/santa_valley_1670.json) v{v["fixture"]["schema_version"]}. The full column sums are {list(account.columns)}. The identifier is the first cord. One unknown at KH0328 ordinal 7 uses the unique within-row majority. A gap or a coded zero cannot earn a numeric match.

- KH0326 ordinals 31 (RL, no knot) and 38 (RB, 172) remain in the vector as spacers outside the matrix. Ordinals 63–66 form a short brown row. [FitzPatrick, 2024, discussion preceding Table 2](https://www.researchgate.net/publication/385250715_New_Insights_on_Cord_Attachment_and_Social_Hierarchy_in_Six_Khipus_from_the_Santa_Valley_Peru) sets this tail aside. Including it gives {audit["canonical_first_including_partial"]} on 134 rows.
- At KH0326 ordinal 73, cord 3021791, the long knot has value 6 and zero recorded turns. Replacing long-knot values with turn counts gives {audit["turns_full"]} on full rows and **{audit["turns_with_partial"]} with {audit["turns_holes"]} zero or blank entries** including the short row. This is a sensitivity analysis. The primary calculation uses KHP-01 knot values. A blank alone does not establish breakage.
- At KH0326 ordinal 91, cord 3021809, OKR has R and the published identifier sequence has V. Published {published[0]}V/{published[1]}R and OKR {account.splits[0][0]}V/{account.splits[0][1]}R are distinct observations.

### Source and chronology

*Padrón de indios tributarios recuayes, Conchucos 1670*, San Pedro de Corongo, in Zevallos Quiñones and Castañeda Murga (1991), pp. 61–65. The fixture supplies “lo ponga por quipo”. [UNCERTAIN: the full Spanish lines for the counts, amounts, names and fractional currency have not been independently transcribed here.] The roll states {roll.stated} tributaries, names {sum(roll.parts)} across Namus, Corongo, Cuyuchin, Cusca, Guauyan and Ucore {list(roll.parts)}, and assesses {roll.tribute} whole pesos. No fractional currency or individual allocations were inferred. See [Medrano & Urton, 2018, pp. 1–23](https://doi.org/10.1215/00141801-4260638).

The Santa valley search tag overlaps (geo_match = {v["known"]["geo_match"]}). Geography affects no score or p. OKR lacks secure coeval dates for the six. The benchmark reports earlier radiocarbon dates and possible reuse. Chronology remains unresolved. The B screen retained {len(v["rows"])} comparisons, including {with_geo} with overlapping geographic tags. Synthetic rows have no geography.

### Evidence by component

| Reading | Joint score | Count p | Split p | Tribute p | Joint hits | p_numeric |
|---|---:|---:|---:|---:|---:|---:|""")
    for label, t in (("OKR full rows", test), ("Published split + 358 sensitivity", alt)):
        result.append(
            f"| {label} | {t.score:.9f} | {t.p_count:.9g} | {t.p_split:.9g} | {t.p_tribute:.9g} | {t.hits:,} | {t.p_numeric:.9g} |"
        )
    result.append(f"""
The sensitivity row substitutes the published split and the legacy first-column amount with 14 holes while holding the 133-entity count and other columns fixed. These are deliberately mixed conventions. They are never searched as competing discovery hypotheses.

- FitzPatrick’s alternating positions 1, 3 and 5 give {fitz[0][0]}/{fitz[0][1]} (published L1 error {fitz[1]}). Medrano & Urton’s positions 2, 4 and 5 give {med[0][0]}/{med[0][1]} (error {med[1]}). The best free subset gives {parts[1]} with error {parts[0]}. The two moiety counts share the same named total as the six parts.
- Conditioning on the six exact amounts and totals, **{exact[0]}/{exact[1]} = {exact[0] / exact[1]:.6g}** of all orders tie or improve OKR agreement. For the published split this is {old[0]}/{old[1]} = {old[0] / old[1]:.6g}. Unrestricted subset fit alone is invariant under reordering (p = 1). The split p in the table also reflects changes in total size.
- Holding the document and attachments fixed, cyclically rephasing each whole khipu independently gives {phase[0]:,}/{phase[1]:,} = {phase[0] / phase[1]:.9g} for the tribute statistic. Rephasing each complete row independently among its positive slots and drawing matched censuses gives {test.rotation_hits:,}/{test.n:,} exceedances, add-one p = {test.p_rotation:.9g}. The latter destroys within-object column consistency. It cannot replace p_numeric.

### Search and null design

The mixed pool contains {len(real):,} real views from {active} numeric files ({files_by_schema["visitas"]} KHP-03, {files_by_schema["visitas_granular"]} KHP-04/04B and {files_by_schema["visitas_deep"]} KHP-03B), {size} synthetic six-part rolls and the control, in seeded random order. {nrolls} real views have usable subunit counts and {complete} have a peso assessment as well. Repeated editions, administrative levels and dates are correlated. They do not constitute independent censuses. {len(v["beats"])} other object–view cells tie or exceed the control. The finite decoy-only tail is ({len(v["comp"])} + 1)/({size} + 1) = {(1 + len(v["comp"])) / (size + 1):.9g}. The deeper simulation resolves that tail.

There are {singles} eligible objects and {len(records) - singles} distinct multi-object sets. Across the two, {bands} catalog entries have a shared or individual period. Starting from 619, omit KH0146, KH0593–0599 and KH0601–0607. Only level-one, empty-classification pendants enter observations. Tops, markers, masks and missing values stay separate. Duplicate membership sets share one test, retaining their evidence types. A site, archive or museum lot is a grouping hypothesis. It need not be an excavated bundle. Clusters and bands are separate hypotheses. The B family includes {grid:,} cells counting inapplicable or screened tests at p = 1. Other B candidates have 199 fixed draws each. The named positive control always gets {test.n:,}. Runtime for the mixed B screen and initial tests was {v["timing"]["B"]:.3f} s.

1. Periods 2–12 require repeated run support or excess lag agreement. Segmentation optimizes cluster, spacing and color boundaries with penalties for partial rows and spacers. Never infer a band from length divisibility alone.
2. Count agreement uses inverse loss at 1.5% scale, minimum one, allowing a short row to explain a shortfall. Split fit weights the better alternating orientation 70% and the best unrestricted partition 30%, with a 3% scale and coverage penalty. Take the better of R/V and S/Z. Tribute uses 3% scale, positive coverage and a 20% discount beyond the leading column. The joint score is count × (0.25 + 0.75 × split) × (0.25 + 0.75 × tribute). No component p-values are multiplied.
3. Keep the entire artifact fixed, including cord count, cataloger, missingness and distribution. For each positive census cell draw an integer uniformly within its power-of-two bin, retaining any fractional part. Reorder the new values, preserve the stated-minus-named residual and sample the per-head rate uniformly within its original octave. The generator conditions on these bins. Colonial frequencies remain unknown. For exact demographic rows, recompute the total from the simulated components. Each trial repeats the same column, split, tolerance and assignment searches. Fixed p = (1 + scores at least as large)/(1 + draws).
4. Screens are conservative for multiplicity. A requires at least three alignments. D and E can score two as diagnostics. Vector screens require up to six hits at 80% of document size, half coverage on both sides and two distinct nontrivial values. D/E allow a one-slot length difference. C requires a matched parent and at least two children with half coverage. B requires joint score ≥ 0.05. Within a mode, each distinct representation counts in the grid. The CLI adjusts BH and Bonferroni across the combined requested grid. BH dependence assumptions are unverified for overlapping records, so consult Bonferroni too.

## Published accounting controls

A scores information-weighted ordered subsequences with gaps. Its null permutes the observed nonzero target values and reruns the alignment. Indexed C uses a sum of log₂(1 + smaller value) discounted by absolute residual at a one-count or 3% scale, without gaps. Its null shuffles complete target positions, keeping co-indexed rows together. Zeros earn nothing. All tests below use {control_n:,} permutations each. The comparisons are prespecified and correlated.

| Test | Score | Positive pairs | Hits | p_numeric | Bonferroni over {len(inter)} |
|---|---:|---:|---:|---:|---:|""")
    for x in inter:
        result.append(
            f"| {x.name} | {x.score:.9f} | {x.pairs} | {x.hits} | {x.p_numeric:.9g} | {min(1, x.p_numeric * len(inter)):.9g} |"
        )
    result.append(f"""
- Puruchuco uses white color starts and the sector layout in [Urton & Brezine, 2005, figs. 2–3](https://www.academia.edu/37553065/Urton). The incomplete last local sector keeps the terminal triad at the end. KH0300 feeds the central sector. Fragmentary KH0310 is tested against its local counterpart to avoid double counting. Intermediate sectors feed each summary separately. For example, the first slot of the terminal tetrad on KH0305 sums to 2,908 versus 2,904 on KH0303. These are approximate links. The missing Mackey #9 has no asserted OKR assignment.
- Inkawasi KH0491/KH0503 and KH0492/KH0504 are the duplicate and partial pair in the [KHP-02 registry](../data/benchmarks/known_published_matches.json), MATCH-K2K-02. Permutations retain frequent 15s and 10s.
- Lluta/Mollepampa uses the ten marker intervals of KH0082 and seven marked rows of KH0083, including descendant readings. The 7 × 10 matrices give row sums {left.sum(1).tolist()} and {right.sum(1).tolist()}. [Thompson’s published account](https://khipufieldguide.ghost.io/a-numerical-connection-between-two-khipus-an-informal-description/) gives 303/335 and 813/823 at positions 1 and 4. Different readings, extra positions and reallocation remain unresolved. No numbers were changed to force agreement. KH0083 has conflicting findspot notes.

## Adversarial controls and throughput

The {size} synthetic rolls also expose their six parts as vector entries and as children of a stated total. Each goes through all five modes against the complete catalog. Each trial stops on its first tie or improvement at draw T and reports 1/T, or 1/1,000,001 with no hit by one million. Under exchangeability, surviving to draw T has probability at most 1/T by rank symmetry. This rule allows a threshold crossing without continuing easy negatives. It is separate from the fixed-budget positive controls.

| Mode | Grid cells | Empirically tested | Smallest p | Time (s) | Grid cells/s |
|---|---:|---:|---:|---:|---:|""")
    for m in "ABCDE":
        ps = [x["p_numeric"] for x in v["negatives"] if x["mode"] == m]
        result.append(
            f"| {m} | {cells[m]:,} | {len(ps):,} | {min(ps, default=1):.9g} | {times[m]:.3f} | {cells[m] / times[m]:,.0f} |"
        )
    result.append(f"""
Across {total:,} cells, **{rejected}/{size} rolls** crossed the raw p threshold ({rejected / size:.3%}) and **{len(v["promoted"])}/{size}** reached HIGH_CONFIDENCE. {"With zero events the one-sided 95% binomial upper limit is " + format(1 - 0.05 ** (1 / size), ".3%") + " per roll under this generator." if not rejected else ""} A zero count cannot establish a one-in-a-million error rate. The preliminary screen includes sparse-index rejections. Throughput on real censuses depends on vector length, missingness, candidate density and simulation budget.

### Injected numerical controls

The first eligible catalog representation of each type with 6–12 distinct totals above 15 was copied into a synthetic row. Each used {control_n:,} matched-table draws. These exercise positive paths for modes without an independently paired Spanish document.

| Mode | Source | Representation | Entries | Score | p_numeric |
|---|---|---|---:|---:|---:|""")
    for mode, k, name, width, score, p in probes:
        result.append(f"| {mode} | {k} | {name} | {width} | {score:.9f} | {p:.9g} |")
    result.append(f"""
A, D and E compare gapped order and 80%-weighted Hungarian assignment. Exact, ±1, ±2 and ±3% use the best information reward after charging for the width of the window. D tests counts and sums by complete color, primary color, attachment and ply. E tests column sums alone and prefixed by block count. The injections measure ideal copying only. Their small permutation budget cannot resolve the promotion threshold. C supports nested totals and feeder bundles. The Puruchuco layout follows the published structural interpretation. B has one known documentary example. Sensitivity to transcription errors and generalization to other periods remain unknown.

## Reproduction and KHP-06

Run from `projects/inca-khipu` with Python 3.10+ and NumPy ≥ 1.22. The tracked gzip works without a raw database. The calibration wall time was {elapsed:.2f} s with NumPy {np.__version__}. The {len(inputs)} processed JSON files including manifests have combined SHA-256 `{checksum}` (relative path followed by bytes, sorted). The scan includes {", ".join(f"{n} in `{k}`" for k, n in sorted(folders.items()))}.

```sh
python3 -m src.matcher.audit
python3 -m src.matcher.calibrate --seed {v["seed"]} --decoys {size} --trials {test.n} --control-trials {control_n}
python3 -m pytest -q tests/test_matcher.py
python3 -m src.matcher --help
```

For a separate exploratory sweep, use `python3 -m src.matcher --modes ABCDE --sequential --trials 1000000 --output reports/khp06_screen.json`. This is a screening budget. Resolving a Bonferroni tail of 0.05/M would require at least 20M − 1 fixed draws for M tests. Use `--require-pass` on the calibration command for a nonzero exit on HOLD. The sweep keeps KH0323–KH0328 and KH0242 flagged as known. Before any new claim, require multi-level structure, a sufficiently resolved numeric test, corrected evidence, an independently verified folio and transcription, compatible provenance and dates, and a separate raw-data audit. The scanner cannot confer independent review.
""")
    return "\n".join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1670)
    parser.add_argument("--decoys", type=int, default=512)
    parser.add_argument("--trials", type=int, default=3_999_999)
    parser.add_argument("--control-trials", type=int, default=19_999)
    parser.add_argument(
        "--require-pass", action="store_true", help="exit nonzero on a calibration hold"
    )
    args = parser.parse_args()
    if args.decoys < 500 or args.trials < 1_000_000 or args.control_trials < 999:
        parser.error("minimum budgets are 500 decoys, 1000000 trials and 999 control trials")
    start = perf_counter()
    inputs = census.files()
    result = evaluate(
        *prepare(args.seed, args.decoys, inputs), args.trials, args.control_trials, args.seed
    )
    copies = list(probes(result["records"], args.control_trials, args.seed))
    text = report(result, inputs, perf_counter() - start, copies)
    path = PROJECT / "reports/calibration_report.md"
    path.write_text(text)
    print(path, text.splitlines()[0])
    if args.require_pass and "HOLD" in text.splitlines()[0]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
