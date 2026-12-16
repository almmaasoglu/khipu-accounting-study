"""Regression, falsification and calibration tests for the pinned KHP-01/02 data."""

import itertools
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.matcher import DATA, census, engines, features, stats
from src.matcher.audit import santa_audit
from src.matcher.calibrate import moieties, order_sensitivity, synthetic
from src.matcher.census import Document, Vector
from src.matcher.controls import controls, lluta
from src.matcher.features import Tree
from src.matcher.sweep import scan


@pytest.fixture(scope="module")
def records():
    return features.catalog()


@pytest.fixture(scope="module")
def fixture():
    return json.loads((DATA / "benchmarks/santa_valley_1670.json").read_text())


@pytest.fixture(scope="module")
def santa(records, fixture):
    return records["+".join(fixture["khipu_bundle"]["bundle_summary"]["okr_nums"])]


def test_catalog_hygiene_and_lots(records):
    singles = [f for f in records.values() if len(f.ids) == 1]
    assert len(singles) == 604
    assert sum(len(f.trees) for f in singles) == 1067 + 1358
    assert sum(len(f.nested) for f in singles) == 89
    assert all(
        f"KH{i:04d}" not in f.ids
        for f in records.values()
        for i in [146, *range(593, 600), *range(601, 608)]
    )
    assert records["KH0242"].excluded
    assert "association" in records["KH0503+KH0504"].evidence
    assert "database" in records["KH0503+KH0504"].evidence
    assert len(records["KH0082"].values) == 1403  # strict empty string, not SQL NULL
    assert records["KH0323"].tops[0].value == 15
    assert len(records["KH0323"].markers) == 5
    assert len(records["KH0325"].markers) == 2
    assert sum(x is None for x in records["KH0323"].values) > 0
    assert sum(records["KH0323"].mask) >= sum(x is None for x in records["KH0323"].values)


def test_dual_readings(records, fixture, santa):
    check = santa_audit(records, fixture)
    assert check["same_starts"] and not check["first_conflicts"]
    assert check["full"] == 133 and check["period"] == 6
    assert check["partial"] == [[63, 4]]
    assert check["spacers"] == [(31, ("RL",), None), (38, ("RB",), 172)]
    assert check["canonical_columns"] == (360, 5377, 709, 10001, 1875, 2056)
    assert check["canonical_first_including_partial"] == 364
    assert check["canonical_VR"] == (69, 64)
    assert check["canonical_first_holes"] == 13
    assert (check["turns_full"], check["turns_with_partial"], check["turns_holes"]) == (
        354,
        358,
        14,
    )
    assert santa.excluded and len(santa.pendants) == 804
    assert [len(records[k].bands[0].rows) for k in santa.ids] == [48, 9, 34, 17, 15, 10]
    assert "santa" in santa.geo


@pytest.mark.parametrize("m", range(2, 13))
def test_periods_need_evidence(records, m):
    c = records["KH0323"].pendants[0]
    seq = tuple(
        replace(c, ordinal=i + 1, group=None, spacing=None, color=(str(i % m),), family=str(i % m))
        for i in range(5 * m)
    )
    assert features.detect_period(seq) == m
    rows, short, skip = features.segment(seq, m)
    assert len(rows) == 5 and not short and not skip
    assert features.detect_period((c,) * (5 * m)) is None


def test_cluster_and_spacing_evidence(records):
    c = records["KH0323"].pendants[0]
    seq = tuple(replace(c, group=None, spacing=i // 5 + 1) for i in range(20))
    assert features.detect_period(seq) == 5
    assert features.detect_period(tuple(replace(c, group=str(i // 4)) for i in range(20))) == 4


def test_all_census_inputs():
    parsed = list(census.load())
    assert len({d.name for d in parsed}) == len(parsed)
    observed = {d.source["path"] for d in parsed}
    for path in census.files():
        data = json.loads(path.read_text())
        if isinstance(data, dict) and ("units" in data or "vectors" in data):
            assert str(path.relative_to(DATA)) in observed
    for d in parsed:
        assert d.source["source_citation"]
        assert all(len(v.values) == len(v.labels) for v in d.vectors)
    assert any("row" in [v.name for v in d.vectors] for d in parsed)
    assert any(
        len(t.children) >= 2 and any(x.children for x in t.children)
        for d in parsed
        for t in d.trees
    )


def test_granular_input_cites_and_does_not_mix_epochs():
    def item(name, unit, names):
        return {
            "label": name,
            "unit": unit,
            "values": [{"name": x, "value": i + 10, "notes": "f. 3"} for i, x in enumerate(names)],
            "stated_total": 21,
        }

    obj = {
        "visita_id": "row",
        "year": 1600,
        "valley_cluster": "Cañete",
        "vectors": [
            item("parts_1575", "tributarios", "ab"),
            item("payments_1575", "pesos", "ab"),
            item("payments_1600", "pesos", "ab"),
            item("payments_1575", "pesos", "ac"),
        ],
    }
    d, *rest = census.parse(obj)
    assert d.source["notes"] == ["f. 3", "f. 3"]
    assert d.year == "1575" and len(d.rolls) == 1 and d.rolls[0].tribute == 21
    assert d.geo == features.tags("Incahuasi")
    assert len(rest) == 3
    with pytest.raises(ValueError):
        list(census.parse({"something_else": []}))


def test_observations_and_uncertainty():
    row = {
        "name": "town",
        "tributarios": 15,
        "total_pop": 90,
        "tribute_items": {"foo_raw": "12", "salt": 2.5},
        "sub_units": [
            {
                "name": "town",
                "category": "census_observation",
                "year": y,
                "tributarios": 15,
                "total_pop": 90,
            }
            for y in [1570, 1610]
        ],
    }
    docs = list(census.parse({"visita_id": "one", "units": [row]}))
    assert len(docs) == 3
    assert not any(d.rolls for d in docs)
    assert docs[0].vectors[-1].values == (15, 90, 2.5)
    assert census.number("[UNCERTAIN: 3]") is None
    assert census.number(True) is None
    assert not features.tags("Santa María")
    assert "lurín" not in features.tags("Ica")
    assert features.tags("Lurín") == features.tags("Pachacamac")


def test_a_gaps_windows_and_information():
    a = engines.vector([22, None, 0, 123, 53], [22, 123, 53], method="ordered")
    assert a.pairs == ((0, 0), (3, 1), (4, 2))
    assert engines.vector([3], [4], "exact").score == 0
    assert engines.vector([3], [4], "one").score > 0
    assert engines.vector([3], [5], "one").score == 0
    assert engines.vector([3], [5], "two").score > 0
    assert engines.vector([970], [1000], "attrition").score > 0
    assert engines.vector([969], [1000], "attrition").score == 0
    assert engines.vector([200], [200]).score > engines.vector([2], [2]).score
    assert not engines.vector([None, 0], [0, None]).score
    assert engines.vector([30, 60, 90], [90, 30, 60], "exact").method == "assignment"


@pytest.mark.parametrize("shape", [(3, 4), (4, 3), (4, 4)])
def test_hungarian_matches_brute_force(shape):
    rng = np.random.default_rng(42)
    for _ in range(30):
        w = rng.integers(0, 10, shape)
        a = engines.align(w, "assignment")
        m = w if shape[0] <= shape[1] else w.T
        opt = max(
            sum(m[i, j] for i, j in enumerate(p))
            for p in itertools.permutations(range(m.shape[1]), m.shape[0])
        )
        assert a.score == opt
        assert len({i for i, j in a.pairs}) == len(a.pairs) == len({j for i, j in a.pairs})


def test_subset_and_alternation(santa, fixture):
    roll = census.santa(fixture).rolls[0]
    target, models = moieties(fixture, roll)
    assert target == (70, 63)
    assert list(models.values()) == [((68, 62), 3, (0, 2, 4)), ((71, 59), 5, (1, 3, 4))]
    assert engines.partition(roll.parts, target) == (3, (68, 62), (0, 2, 4))
    a = next(engines.accounts(santa))
    assert order_sensitivity(a, roll) == (144, 720)
    assert order_sensitivity(replace(a, splits=(target,)), roll) == (72, 720)
    rng = np.random.default_rng(1)
    for _ in range(50):
        parts = tuple(map(int, rng.integers(1, 100, 7)))
        loss, split, idx = engines.partition(parts, target)
        assert split[0] == sum(parts[i] for i in idx)
        assert loss == engines.split_errors(np.array([parts]), target)[1][0]


def test_nested_requires_matching_children():
    feeders = [Vector("v1", (12, 21)), Vector("v2", (34, 89))]
    tree = engines.feeder_tree(feeders, Tree("summary", 156))
    assert engines.hierarchy(tree, tree).score > 0
    wrong = engines.feeder_tree(
        [Vector("v1", (16, 17)), Vector("v2", (53, 70))], Tree("summary", 156)
    )
    assert engines.hierarchy(tree, wrong).score == 0
    assert engines.hierarchy(tree, replace(tree, total=196)).score == 0
    d = stats.tree_decoy(tree, np.random.default_rng(1))
    assert d.total == sum(t.total for t in d.children)
    assert all(t.total == sum(c.total for c in t.children) for t in d.children)


def test_columns_and_color_views(records):
    for kh, mode, key in [
        ("KH0031", "D", "family/sum"),
        ("KH0033", "E", "columns"),
        ("KH0022", "A", "clusters"),
    ]:
        f = records[kh]
        v = next(x for m, x in engines.vectors(f) if m == mode and x.name == key)
        doc = Document("injected", 1670, frozenset(), {}, (v,))
        rows, counts, _ = scan({kh: f}, [doc], mode, n=99)
        got = next(x for x in rows if x["left"] == key)
        assert got["p_numeric"] == 0.01
        assert got["family_size"] == counts[mode]
        assert got["status"] != "HIGH_CONFIDENCE"
    assert sum(n for n, _, _ in records["KH0323"].partitions["rv"].values()) <= 288


def test_stats_finite_and_full_grid():
    assert stats.empirical(0, 999_999) == 1e-6
    q, bon = stats.adjust([0.02, 0.01, 0.5], size=8)
    np.testing.assert_allclose(q, [0.08, 0.08, 1.0])
    np.testing.assert_allclose(bon, [0.16, 0.08, 1.0])
    assert stats.test_draws(lambda n: [False] * n, 99, True) == (0.01, 99)
    assert stats.test_draws(lambda n: [False, False, True] + [False] * (n - 3), 99, True) == (
        1 / 3,
        3,
    )
    assert stats.empirical(2, 9) == 0.3
    assert stats.status(1e-6, 0.01, True, True, True, True, True, True) == "SCREEN_ONLY"
    assert stats.status(1e-7, 0.01, True, True, None, True, True, True) == "REVIEW_REQUIRED"
    assert stats.status(1e-7, 0.01, True, True, True, False, True, True) == "REVIEW_REQUIRED"
    assert stats.status(1e-7, 0.01, True, True, True, True, False, True) == "KNOWN_CONTROL"
    assert stats.status(1e-7, 0.01, True, True, True, True, True, True) == "HIGH_CONFIDENCE"


def test_null_replays_search_and_preserves_bins():
    rng = np.random.default_rng(4)
    draws = stats.matched_values((0, 1, 7, 9, 19, 80, None), 50, rng)
    assert (draws[:, 0] == 0).all() and np.isnan(draws[:, -1]).all()
    assert (np.sort(np.floor(np.log2(draws[:, 1:-1])), axis=1) == [0, 2, 3, 4, 6]).all()
    assert stats.vector_null([1, 1], [1, 1], 2, 49, rng) == (1.0, 49)
    score, pairs, hits, p = stats.ordered_null([10, 20, 30], [10, 20, 30], 999, rng)
    assert score > 0 and pairs == 3 and 0.12 < p < 0.22 and p == (hits + 1) / 1000


def test_geography_never_changes_numeric_p(santa, fixture):
    d = census.santa(fixture)

    def run(place):
        return scan({santa.name: santa}, [replace(d, geo=place)], "B", n=499)[0][0]

    hit, miss = run(d.geo), run(frozenset(["ica"]))
    assert hit["geo_match"] and not miss["geo_match"]
    assert hit["splits"]["VR"]["alternating"] == (68, 62)
    assert hit["splits"]["VR"]["alternating_l1"] == 3
    assert hit["column_ordinal"] == 1 and hit["raw_residual"] == -7
    assert hit["p_numeric"] == miss["p_numeric"] and not hit["novel"]


def test_real_accounting_controls(records):
    tests = controls(records, 1999, 1670)
    assert len(tests) == 12 and all(t.p_numeric < 0.01 and t.pairs >= 10 for t in tests)
    a, b = lluta(records["KH0082"], records["KH0083"])
    assert a.shape == b.shape == (7, 10)
    assert (a[3].sum(), b[3].sum()) == (813, 812)


def test_blinded_pool_and_null_resolution(records, fixture, santa):
    target = census.santa(fixture)
    decoy = list(synthetic(target.rolls[0], 512, 1670))
    docs = [*census.load(), target, *decoy]
    np.random.default_rng(1670).shuffle(docs)
    rows, counts, _ = scan(records, docs, "B", 1_000_000, 1670, True)
    winner = max(rows, key=lambda x: x["score"])
    assert (winner["khipu"], winner["document"]) == (santa.name, target.name)
    assert counts["B"] >= len(records) * len(docs)
    assert all(x["p_numeric"] >= 1e-6 for x in rows if x["document"].startswith("decoy/"))
    # Size and value conditioned against shuffled censuses, with and without
    # row rotations. A low phase p must never overwrite p_numeric.
    test = stats.b_null(
        next(engines.accounts(santa)),
        target.rolls[0],
        1_000_000,
        np.random.default_rng(1671),
        santa.bands[0],
    )
    assert 0.001 < test.p_numeric < 0.003
    assert test.p_rotation < 1e-6


def test_deep_schema_keeps_views_and_unknowns():
    data = {
        "visita_id": "test",
        "year": 1625,
        "valley": "Ica",
        "verification_tier": "ocr",
        "vectors": [
            {
                "label": "livestock_1631",
                "unit": "heads",
                "stated_total": 745,
                "values": [
                    {"name": "A", "value": 690},
                    {"name": "B", "value": None, "uncertain_raw": ">"},
                ],
            }
        ],
        "units": [
            {
                "name": "town",
                "tributarios": 20,
                "viejos": 10,
                "muchachos": 15,
                "mujeres": 55,
                "total_pop": 100,
            }
        ],
    }
    herd, town = census.parse(data)
    assert herd.source["uncertain"] == {1: ">"}
    assert herd.vectors[0].values == (690, None)
    assert not herd.trees
    assert town.vectors[0].derived_total == 4 and town.trees[0].total == 100
    assert town.source["verification_tier"] == "ocr"
    x = town.vectors[0].values
    p, _ = stats.vector_null(
        x, x, engines.vector(x, x).score, 99, np.random.default_rng(42), derived_total=4
    )
    assert 0 < p <= 0.05


def test_sweep_cli_preserves_existing_output(tmp_path, monkeypatch):
    from src.matcher import sweep

    path = tmp_path / "test.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "matcher",
            "--trials",
            "31",
            "--output",
            str(path),
            str(DATA / "benchmarks/santa_valley_1670.json"),
        ],
    )
    sweep.main()
    obj = json.loads(path.read_text())
    assert set(obj["grid"]) == set("ABCDE")
    assert obj["results"] and all(
        r["family_size"] == sum(obj["grid"].values()) for r in obj["results"]
    )
    assert all(r["p_numeric"] > 0 and r["q"] >= r["p_numeric"] for r in obj["results"])
    with pytest.raises(FileExistsError):
        sweep.main()


def test_adversarial_full_grid(records, fixture):
    # This gate could fail even before a provenance, audit or q-value check.
    decoy = list(synthetic(census.santa(fixture).rolls[0], 512, 1670))
    rows, counts, _ = scan(records, decoy, "ABCDE", 1_000_000, 1670, True)
    assert set(counts) == set("ABCDE") == {row["mode"] for row in rows}
    assert all(row["p_numeric"] >= stats.ALPHA for row in rows)
    assert not any(row["status"] == "HIGH_CONFIDENCE" for row in rows)
