"""Small adversarial fixtures plus a real round trip with the two pinned checkouts."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import ingest_okr as okr


def cord(cid, value, group=1, color="W", level=1, parent=1000, code=""):
    c = {
        "cord_id": cid,
        "value": value,
        "group": group,
        "color_strings": [color],
        "flags": [],
        "cord_level": level,
        "pendant_from": parent,
        "cord_ordinal": cid,
        "cord_classification": code,
        "termination": "K",
        "subsidiaries": [],
    }
    c["role"] = okr.role(c)
    return c


def calc(*seq):
    cords = {c["cord_id"]: c for c in seq}
    roots, _ = okr.link_cords(cords)
    return okr.arithmetic(roots, cords)


class ArithmeticTests(unittest.TestCase):
    def test_exact_and_both_signed_near_sums(self):
        for delta in (-1, 0, 1, 2):
            with self.subTest(delta=delta):
                r = calc(cord(1, 2), cord(2, 5), cord(3, 6), cord(4, 13 + delta, code="T"))
                hits = [h for h in r["relations"] if h["target"] == 4]
                if delta == 2:
                    self.assertEqual(hits, [])
                    continue
                (hit,) = hits
                self.assertEqual(hit["delta"], delta)
                self.assertEqual(hit["terms"], [1, 2, 3])
                self.assertEqual(set(hit["kinds"]), {"adjacent_color_band", "top_group"})
                self.assertEqual(hit["structured"], delta == 0)
                self.assertEqual(r["group_sums"][0]["sum"], 13)

    def test_markers_and_missing_readings_break_ranges(self):
        for barrier in (cord(2, 0), cord(2, None), cord(2, 5, code="M")):
            r = calc(cord(1, 4), barrier, cord(3, 6), cord(4, 10, level=-1))
            self.assertFalse(any(h["target"] == 4 for h in r["relations"]))
        g = calc(cord(1, 4), cord(2, None))["group_sums"][0]
        self.assertEqual(g["known_sum"], 4)
        self.assertIsNone(g["sum"])
        flagged = cord(1, 4)
        flagged["flags"].append("zero_coded_knot")
        self.assertFalse(calc(flagged, cord(2, 6), cord(3, 10))["relations"])

    def test_sums_in_both_directions_across_whole_groups(self):
        for values in ([11, 3, 4, 4], [4, 4, 3, 11]):
            data = [cord(i, v, group=i, color=str(i)) for i, v in enumerate(values, 1)]
            (hit,) = [h for h in calc(*data)["relations"] if h["target_value"] == 11]
            self.assertEqual(hit["kinds"], ["multiple_groups"])
            self.assertEqual(hit["terms"], sorted(hit["terms"]))
            self.assertTrue(hit["structured"])

    def test_subtotal_and_balances(self):
        r = calc(cord(1, 11), cord(2, 3), cord(3, 8), cord(4, 6))
        self.assertIn("contiguous_subtotal", r["relations"][0]["kinds"])
        self.assertFalse(r["relations"][0]["structured"])
        self.assertEqual(r["group_half_balances"][0]["delta"], 0)
        self.assertEqual(r["color_band_sums"][0]["sum"], 28)
        self.assertEqual(
            calc(cord(1, 5), cord(2, 5), cord(3, 2), cord(4, 9))["group_half_balances"][0]["delta"], -1
        )

    def test_nested_subsidiaries_and_near_trees(self):
        for value in (10, 11):
            a = calc(
                cord(1, value + 7, level=-1),
                cord(2, value, level=-2, parent=1),
                cord(3, 7, level=-2, parent=1),
                cord(4, 4, level=-3, parent=2),
                cord(5, 6, level=-3, parent=2),
            )
            (t,) = a["sum_trees"]
            self.assertEqual((t["root"], t["depth"], t["leaf_count"], t["leaf_sum"]), (1, 2, 3, 17))
            self.assertEqual(t["delta"], value - 10)
            self.assertEqual(t["all_exact"], value == 10)
            self.assertEqual(t["branches"][0]["root"], 2)

    def test_overlap_cannot_reuse_a_leaf(self):
        edges = [
            {"target": 3, "target_value": 7, "terms": [1, 2], "terms_sum": 7, "delta": 0},
            {"target": 4, "target_value": 10, "terms": [1, 3], "terms_sum": 10, "delta": 0},
        ]
        self.assertEqual(okr.sum_trees(edges), [])

    def test_no_degenerate_near_relations(self):
        self.assertFalse(calc(cord(1, 10), cord(2, 10), cord(3, 1))["relations"])
        self.assertFalse(calc(cord(1, 4), cord(2, 4))["relations"])


class SourceTests(unittest.TestCase):
    def test_detached_subtree_and_ordinals(self):
        a, b = cord(2, 50), cord(1, 40)
        a["cord_ordinal"] = b["cord_ordinal"]
        c, d = cord(3, 8, level=2, parent=99), cord(4, 5, level=3, parent=3)
        roots, detached = okr.link_cords({2: a, 1: b, 4: d, 3: c})
        self.assertEqual(roots, [b, a])
        self.assertEqual(detached, [c])
        self.assertEqual(c["subsidiaries"], [d])
        with self.assertRaisesRegex(ValueError, "level or cycle"):
            okr.link_cords({1: cord(1, 3, level=2, parent=1)})

    def test_aliases_and_bad_lots(self):
        self.assertEqual(
            okr.aliases("AS031/UR1031/UR044", "AS031", "AS031,\n UR1031"), ["AS031", "UR044", "UR1031"]
        )
        for bad in ("s/n", "", "unnumbered", None):
            self.assertIsNone(okr.lot_key("Museum", bad))

    def test_numeric_zero_null_and_quality(self):
        rows = [cord(1, 0), cord(2, None), cord(3, 5), cord(4, 5)]
        stats = okr.stats(rows, None)
        self.assertEqual(
            (
                stats["numeric_pendant_count"],
                stats["unique_nonzero_values"],
                stats["zero_count"],
                stats["unread_count"],
                stats["sum_pendants"],
            ),
            (3, [5], 1, 1, 10),
        )
        self.assertIsNone(okr.stats([], None)["sum_pendants"])
        self.assertFalse(stats["rich"])
        data = [cord(i, i) for i in range(1, 13)]
        self.assertTrue(okr.stats(data, None)["rich"])
        self.assertFalse(okr.stats(data, "Fragmentary")["rich"])
        for c in data[:8]:
            c["termination"] = "B"
        self.assertFalse(okr.stats(data, None)["rich"])

    def test_safe_stream_parser(self):
        with tempfile.TemporaryDirectory(prefix="KHP-01-") as tmp:
            path = Path(tmp) / okr.CANON
            path.write_text('[\n{"x":1},\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Truncated"):
                list(okr.iter_canonical(path))

    def test_document_exclusions_without_and_with_registry(self):
        with tempfile.TemporaryDirectory(prefix="KHP-01-") as tmp:
            path = Path(tmp) / "registry.json"
            baseline = okr.SANTA | {"KH0242"}
            self.assertEqual(okr.document_exclusions(path), baseline)
            key = "exclude_from_novel_khipu_document_discovery_okr_nums"
            path.write_text(json.dumps({"automated_exclusion_lists": {key: ["KH0011"]}}), encoding="utf-8")
            self.assertEqual(okr.document_exclusions(path), baseline | {"KH0011"})

    def test_colors_preserve_order_and_direction(self):
        row = {f"operator_{i}": "" for i in range(1, 6)}
        colors = [
            dict(row, _row=2, color_range=2, full_color="W:B", color_cd_1="W", operator_1=":"),
            dict(row, _row=1, color_range=1, full_color="B-W", color_cd_1="B", operator_1="-"),
        ]
        ops = {"-": {"operator_descr": "barber pole"}, ":": {"operator_descr": "mottled"}}
        result = okr.textiles({"twist": "Z"}, colors, ops)
        self.assertEqual(result["color_strings"], ["B-W", "W:B"])
        self.assertEqual(result["color_operators"], ["barber pole", "mottled"])
        self.assertEqual(result["ply"], "Z")
        self.assertIsNone(result["spin"])
        self.assertEqual(
            okr.textiles({"twist": "S", "cord_notes": "z-spin/s-ply/v-attach"}, [], ops)["spin"], "Z"
        )


@unittest.skipUnless(
    (okr.RAW / "open-khipu-repository/data/khipu.db").exists()
    and (okr.RAW / "renaming/renaming.csv").exists(),
    "Requires pinned OKR and renaming clones",
)
class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="KHP-01-")
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name)
        report = cls.out / okr.REPORT
        with okr.snapshot(okr.RAW) as (db, current, old):
            if db.execute("PRAGMA query_only").fetchone()[0] != 1:
                raise AssertionError("SQLite was not opened read-only")
            okr.build(db, cls.out, report, okr.describe(db), current, old)
        cls.summary = json.loads((cls.out / okr.SUMMARY).read_text(encoding="utf-8"))
        cls.profiles = cls.summary["profiles"]
        cls.examples = {
            r["kh_number"]: r
            for r in okr.iter_canonical(cls.out / okr.CANON)
            if r["kh_number"] in {"KH0248", "KH0251", "KH0255", "KH0323", "KH0607"}
        }

    def test_release_conservation(self):
        a = self.summary["audit"]
        self.assertEqual(len(a["table_rows_verified"]), 26)
        self.assertEqual(a["sql_profiles_verified"], 619)
        self.assertEqual(
            a["unlinked"],
            {"ascher_cord_color": 412, "canuto_cluster": 26, "knot": 526, "knot_cluster": 248},
        )
        self.assertEqual((a["linked_knot_value"], a["unlinked_knot_value"]), (8563030, 22332))
        self.assertEqual(len(self.summary["registry_only"]), 83)
        self.assertEqual(len(self.summary["cords_without_knot_or_color_data"]), 8)
        self.assertEqual(self.summary["cords_without_knot_or_color_data"]["KH0146"], 195)
        self.assertEqual(self.examples["KH0607"]["pendants"], [])
        self.assertEqual(len(self.examples["KH0251"]["primary_cord"]["records"]), 2)
        self.assertEqual(self.summary["totals"]["cord_count"], 54403)
        self.assertEqual(self.summary["totals"]["sum_pendants"], 7818551)
        self.assertEqual(self.summary["totals"]["pendant_count"], 38142)
        self.assertEqual(self.summary["totals"]["numeric_pendant_count"], 25779)
        self.assertEqual(self.summary["totals"]["tree_count"], 89)

    def test_actual_knots_and_top(self):
        c = self.examples["KH0255"]["pendants"][2]
        self.assertEqual((c["cord_id"], c["value"]), (3000003, 18))
        self.assertEqual([k["knot_value_type"] for k in c["knots"]], [10, 8])
        santa = self.examples["KH0323"]
        self.assertEqual(len(santa["root_order"]), 306)
        self.assertEqual(len(santa["top_cords"]), 13)
        self.assertEqual(santa["top_cords"][0]["cord_id"], 3021354)
        self.assertEqual(
            sorted(r["delta"] for r in santa["arithmetic"]["relations"] if r["target"] == 3021354), [-1, 0]
        )
        self.assertEqual(self.profiles["KH0033"]["aliases"], ["AS031", "UR044", "UR1031"])
        self.assertIn("UR224", self.profiles["KH0118"]["aliases"])

    def test_archives_and_targets(self):
        selections = self.summary["coverage"]
        self.assertEqual(set(selections["Santa Valley"]["ids"]), okr.SANTA)
        self.assertEqual(
            [self.profiles[k]["sum_pendants"] for k in sorted(okr.SANTA)],
            [954, 2022, 2410, 14953, 852, 175],
        )
        for name, count in {
            "Puruchuco": 23,
            "Incahuasi / Inkawasi": 52,
            "Leymebamba / Chachapoyas": 22,
            "Pachacamac": 90,
            "Nazca": 13,
            "Atarco": 6,
            "Ica": 49,
            "Arica": 5,
        }.items():
            self.assertEqual(selections[name]["count"], count)
        self.assertEqual(len(self.summary["archive_targets"]), 15)
        self.assertEqual(self.summary["top_20_rich"][0], "Pachacamac")
        self.assertEqual(self.summary["top_20_structured"][0], "Ica")
        excluded = set(self.summary["document_exclusions"])
        self.assertIn("KH0242", self.summary["coverage"]["Leymebamba / Chachapoyas"]["rich_ids"])
        self.assertFalse(excluded.intersection(self.summary["eligible_rich_ids"]))
        for r in self.summary["archive_targets"]:
            self.assertFalse(set(r["ids"]) & excluded)
            self.assertTrue(all(self.profiles[k]["rich"] for k in r["ids"]))

    def test_committed_manifest_reproduces(self):
        reference = okr.PROCESSED / okr.SUMMARY
        if reference.exists():
            expected = json.loads(reference.read_text(encoding="utf-8"))
            self.assertEqual(self.summary["audit"]["sha256"], expected["audit"]["sha256"])


if __name__ == "__main__":
    unittest.main()
