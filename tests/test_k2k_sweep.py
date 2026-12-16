"""Independent small-space checks and pinned OKR regression tests for KHP-06B."""

import json
import math
from collections import Counter
from itertools import combinations, permutations
from types import SimpleNamespace

import numpy as np
import pytest

from src.matcher import k2k_sweep as k


@pytest.fixture(scope="module")
def corpus():
    records, strict, meta, summary, registry = k.inputs()
    rows, values = k.make_views(records)
    return records, strict, meta, summary, registry, rows, values


def test_corpus_and_projection(corpus):
    records, strict, _, summary, _, rows, values = corpus
    assert len(records) == 604 and k.GRID == 364212
    assert len(k.BAD) == 15 and not k.BAD.intersection(records)
    assert sum(len(f.pendants) for f in strict.values()) == 36505
    assert sum(len(f.pendants) for f in records.values()) == 37439
    assert not strict["KH0049"].pendants
    assert len(rows["KH0049", "P"]) == 108
    assert values["KH0085", "P"] == ()
    assert k.check_sql(records, summary) in (None, 37439)


def test_published_recovery_by_structure(corpus):
    _, strict, *_, values = corpus
    counts = Counter()
    controls, panels = k.validate(strict, values, counts)
    assert len(controls) == 12 and all(row["hits"] == 0 for row in controls)
    assert len(panels) == 7 and counts["sector comparisons"] == 227
    assert counts["marker comparisons"] == 1
    assert panels[-1][0] == ("KH0082", "KH0083") and panels[-1][3].shape == (7, 10)
    assert k.sectors(strict["KH0300"])[0] == (1, 21, 39, 57, 77, 97)


def test_known_is_pair_specific(corpus):
    _, _, meta, summary, registry, *_ = corpus
    refs = k.references(summary, registry)
    for pair in [
        (128, 137),
        (175, 190),
        (491, 503),
        (142, 143),
        (97, 586),
        (192, 470),
        (502, 514),
        (300, 301),
        (82, 83),
        (121, 473),
        (132, 456),
        (245, 257),
    ]:
        ids = tuple(f"KH{num:04d}" for num in pair)
        assert k.known(SimpleNamespace(ids=ids[::-1]), refs, meta, registry)
    for x in ("KH0323", "KH0328", "KH0468", "KH0242"):
        assert k.known(SimpleNamespace(ids=(x, "KH0001")), refs, meta, registry)
    assert not k.known(SimpleNamespace(ids=("KH0514", "KH0517")), refs, meta, registry)
    assert k.audit_notes(("KH0491", "KH0503"), meta)
    assert not k.audit_notes(("KH0118", "KH0471"), meta)


@pytest.mark.parametrize(
    "arr",
    [
        (1,) * 80,
        (10,) * 20,
        range(1, 81),
        range(80, 0, -1),
        (2, 6, 5, 4, 9, 7, 3, 8),
        (3, 21, 2, 6, 9, 1, 1, 21),
    ],
)
def test_information_gate(arr):
    assert not k.informative(arr)


def test_copy_trace_and_word_tail():
    a = (41, 26, 0, 9, 32, 14, 77, 82)
    b = (5, 82, 77, 14, 32, 9, 26, 41, 0)
    assert k.shared_index({"b": b, "a": a, "c": (0,) * 7}) == [("a", "b")]
    h = k.copy_hit("a", "b", a, b, "P", True)
    assert h and len(h.pairs) == len(h.run) == 7
    assert [b[j] for i, j in h.pairs] == [v for v in a if v]
    assert h.pairs[0] == (0, 7) and h.pairs[-1] == (7, 1)
    assert h.bound == pytest.approx(1 / math.factorial(7))
    assert h.run_p == pytest.approx(2 / math.perm(8, 7))
    assert not k.copy_hit("a", "b", a, b, "P", False)


def simple_order(a, b):
    # Independent DP, including repeated labels.
    row = [0.0] * (len(b) + 1)
    for x in a:
        prev = row
        row = [0.0]
        for j, y in enumerate(b):
            extra = math.log2(1 + x) if x > 1 and x == y else 0
            row.append(max(prev[j + 1], row[-1], prev[j] + extra))
    return row[-1]


def test_injective_bounds_cover_exact_null():
    a = (50, 11, 26, 11, 28, 21, 17)
    b = (50, 11, 26, 11, 28, 21, 17)
    obs = simple_order(a, b)
    bound = k.order_bound(a, b, obs)
    fixed = k.order_bound(a, b, obs, True)
    space = list(permutations(b))
    actual = sum(simple_order(a, z) >= obs - 1e-10 for z in space) / len(space)
    assert actual == pytest.approx(2 / math.factorial(7))
    assert actual <= bound < 0.01 and actual <= fixed < 0.01
    assert k.label_count(Counter(a), Counter(b), 7) == 2
    assert k.label_count(Counter(a), Counter(b), 8) == 0
    assert k.order_bound(a, b, 0) == 1


def brute_offsets(a, b, slots):
    return max(
        len(
            {
                x
                for i, x in enumerate(a)
                if 0 <= i + offset < len(slots) and x > 1 and x == b[slots[i + offset]]
            }
        )
        for offset in range(1 - len(a), len(slots))
    )


@pytest.mark.parametrize("rev", [False, True])
def test_translation_null_and_mask(rev):
    a = (33, 11, 12, 11, 28, 21, 7)
    b = (12, 0, 11, 21, 7, 28, 33, 11)
    slots = (0, 2, 4, 5, 6, 7)[:: (-1 if rev else 1)]
    idx = np.flatnonzero(b)
    pos = np.tile(np.arange(len(b)), (math.factorial(len(idx)), 1))
    pos[:, idx] = np.asarray(list(permutations(idx)))
    shuffled = np.take(np.asarray(b), np.argsort(pos, axis=1))
    assert np.all(shuffled[:, 1] == 0)
    exact = np.array([brute_offsets(a, y, slots) for y in shuffled])
    for n in (3, 5, 6):
        actual = k.placement_extremes(a, b, slots, n, pos)
        assert np.array_equal(actual, exact >= n)
        assert actual.mean() <= k.placement_bound(a, b, slots, n) + 1e-15


def test_indexed_sums_and_zero_handling():
    x = (10, 21, 14, 70, 26, 23, 11, 9)
    y = (15, 22, 32, 19, 17, 14, 19, 21)
    z = (5, 15, 12, 8, 31, 9, 11, 8)
    dst = tuple(sum(r) for r in zip(x, y, z))
    v = {
        (name, "P"): xs
        for name, xs in zip("abcde", (x, y, z, dst, k.add_columns([x, y])))
    }
    assert k.add_columns([(0, 3, 5), (100, 7)]) == (0, 10)
    assert k.indexed_hit(("a", "b", "c", "d"), "P", "P", v).pairs == tuple(
        (j, j) for j in range(8)
    )
    assert k.indexed_hit(("a", "b", "e"), "P", "P", v)
    found = set(k.feeder_cells(list("abcde"), v, "P", "P"))
    assert {("a", "b", "e"), ("a", "b", "c", "d")} <= found
    assert all(len(set(ids)) == len(ids) for ids in found)
    # Lossless index vs exhaustive ordered choice of target.
    exhaustive = set()
    for target in "abcde":
        for arity in (2, 3):
            for src in combinations("abcde".replace(target, ""), arity):
                sums = k.add_columns([v[name, "P"] for name in src])
                if sum(t == s and t >= 10 for t, s in zip(v[target, "P"], sums)) >= 2:
                    exhaustive.add((*src, target))
    assert exhaustive == found


def test_slot_index_and_clusters(corpus):
    records, *_, rows, values = corpus
    a, b = values["KH0517", "G"], values["KH0514", "P"]
    seq = k.slot_indices(records["KH0514"], True, False)
    pairs = k.placement(a, b, seq)
    assert [i + 1 for i, j in pairs] == [6, 7, 8, 10, 12, 15, 17]
    assert all(seq[i - 4] == j for i, j in pairs)
    assert k.placement_bound(a, b, seq, 7) == pytest.approx(
        1.0652633465e-13, rel=1e-9, abs=0
    )
    assert all(len(rows["KH0517", "G"][i]) == 9 for i, j in pairs)
    perms = k.block_perms(records["KH0514"], 64, np.random.default_rng(42))
    assert np.all(np.sort(perms, axis=1) == np.arange(len(b)))
    for i, group in enumerate(records["KH0514"].clusters):
        assert np.all(np.diff(perms[:, seq[i] : seq[i] + len(group)]) == 1)


def test_gapped_feeder_trace_and_berlin(corpus):
    records, *_, values = corpus
    x, y = "KH0517", "KH0502"
    g = k.copy_hit(x, y, values[x, "G"], values[y, "P"], "G", False)
    assert [i + 1 for i, j in g.pairs] == [1, 2, 3, 4, 6, 7, 8, 10, 12, 15, 17]
    assert g.bound == pytest.approx(1 / math.factorial(11))
    a, b = values["KH0118", "P"], values["KH0471", "P"]
    slots = k.slot_indices(records["KH0471"], True, False)
    assert len(k.placement(a, b, slots)) == 7
    assert (a[9], b[16]) == (3102, 3012)
    for j in (40, 72):
        c = records["KH0471"].pendants[j]
        assert c.broken and c.value is None


def test_color_reverse_missing_and_seams(corpus):
    def item(colors):
        return SimpleNamespace(
            pendants=[SimpleNamespace(color=(x,) if x else ()) for x in colors]
        )

    records = {
        "b": item("ZACBCBA"),
        "a": item("ABCBCAZ"),
        "c": item(("A", "B", "C", None, "C", "A", "Z")),
    }
    assert k.color_index(records, Counter()) == {("a", "b"): (7, 0, 6, -1)}
    r, _, m, *_ = corpus
    assert set(k.ends(r, m)) == {("KH0040", "KH0360"), ("KH0360", "KH0412")}


def test_multiplicity_and_fixed_budget():
    with pytest.raises(ValueError):
        k.deep_tests({}, {}, {}, 99999)
    data = {
        "deep": [
            {"hit": {"ids": ids, "bound": p, "run_p": 1, "head_p": 1}, "p_mc": 0.1}
            for ids, p in [
                (("a", "b"), 1e-12),
                (("b", "c"), 1e-12),
                (("a", "b", "c"), 1e-12),
            ]
        ],
        "counts": {"local 2→1 cells per view": 100, "local 3→1 cells per view": 50},
        "auxiliary": [],
        "panels": [],
    }
    k.correct(data)
    a, _, m = data["deep"]
    assert a["p_bonf"] == pytest.approx(1e-12 * 2 * k.VARIANTS * 364212)
    assert a["q_bh"] == pytest.approx(a["p_bonf"] / 2)
    assert m["p_bonf"] == pytest.approx(1e-12 * 2 * 150 * 6)


def test_delivered_queue_and_raw_trace(corpus):
    _, _, _, _, registry, rows, _ = corpus
    doc = json.loads((k.REPORTS / "khp06b_top_candidates.json").read_text())
    assert doc["correction"]["grid"] == k.GRID
    assert doc["correction"]["variants"] == k.VARIANTS
    candidates = doc["candidates"]
    assert (
        len(candidates) == len({frozenset(d["hit"]["ids"]) for d in candidates}) == 30
    )
    assert sum(d["status"] == "RED_TEAM_ONLY" for d in candidates) == 3
    reserved = {
        x for g in registry["known_inter_khipu_published_groups_okr_nums"] for x in g
    }
    for d in candidates:
        assert not d["prior"] and not d["note_mentions"]
        assert not reserved.intersection(d["hit"]["ids"])
        assert d["n"] >= 100000 and d["p_mc"] == (d["hits"] + 1) / (d["n"] + 1)
        assert 0 < d["p_raw"] <= d["grid_bonf"] <= d["p_bonf"] <= 1
        assert d["p_bonf"] == pytest.approx(
            min(1.0, 2 * k.VARIANTS * k.GRID * d["p_raw"])
        )
        assert d["q_bh"] <= d["p_bonf"] + 1e-15
        h = k.from_dict(d["hit"])
        assert d["exact"] == json.loads(json.dumps(k.comparison(h, rows)))
        if d["status"] == "RED_TEAM_ONLY":
            assert d["n"] == 1_000_000 and d["p_bonf"] < 0.01
            assert d["rivals"]["all_others"] == 602
            upper = d.get("roles", {}).get("upper", h.bound)
            assert upper * 2 * k.VARIANTS * k.GRID >= 0.01


def test_inkawasi_level_balance(corpus):
    records = corpus[0]
    rows = k.closure(records)
    assert [row["residual"] for row in rows] == [-20, -11, -34, -10, 0, 21, -14]
    assert sum(row["broken_followers"] > 0 for row in rows) == 3
    assert [row["head"] for row in rows if row["residual"] == 0] == [4273]


def test_short_gapped_heads_bound_under_full_target_permutation():
    # 3 distinct matches in order in 4 specified positions of a 6-item target.
    # Enumerate independently to check the choice-of-heads factor.
    a = (41, 26, 13)
    b = (41, 26, 13, 9, 10, 35)
    labels = k.label_count(Counter(a), Counter(b), 3)
    upper = labels * math.comb(4, 3) / math.perm(6, 3)
    hits = sum(
        any(
            tuple(p[i] for i in triple) == a for triple in combinations([0, 2, 3, 5], 3)
        )
        for p in permutations(b)
    )
    assert hits / math.factorial(6) == pytest.approx(upper)
