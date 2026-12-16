#!/usr/bin/env python3
"""Lossless, read-only profiler for the Open Khipu Repository's data/khipu.db.

Python 3.10+ standard library. Run from any directory. Use --inspect for just
the schema and --verify to audit existing outputs against the original rows.
The scope is the SQL release, not all KH numbers issued by the registry.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import itertools
import json
import math
import os
import re
import shutil
import sqlite3
import tempfile
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
RELEASE = "4039ca51f4de661d80d0160596309c983a62a9c7"
RENAMING = "d7b620886c8b4253efeb35ab892c65f6210e97d8"
BASE = "https://github.com/khipulab"
FILES = {
    "khipu.db": "607913034a0f478c5c792025d0c3cab8a9a8f05223ed6bc9c2990122a8c1c4db",
    "okr-kh-numbers.csv": "d0453883762b2511f72bf48672a7c018084d67d59fe12a4a11bc3ab6b9708e5e",
    "renaming.csv": "4870652ebb4045ab36e2c832f3c6ae1eda018f4ffa1bb3003fa834f03def55af",
}
CANON = "khipus_canonical.json"
UNLINKED = "okr_unlinked.json"
SCHEMA = "okr_schema.json"
SUMMARY = "provenance_summary.json"
REPORT = "okr_profile.md"
SANTA = {f"KH{i:04d}" for i in range(323, 329)}
MATCH_REGISTRY = ROOT / "data/benchmarks/known_published_matches.json"
DATA_TABLES = (
    "khipu_main",
    "primary_cord",
    "cord_cluster",
    "cord",
    "knot_cluster",
    "knot",
    "ascher_cord_color",
    "canuto",
    "canuto_cluster",
    "canutito",
    "ascher_canuto_color",
    "ascher_canutito_color",
)
DOMAINS = {
    "cord": "cord_level cord_classification twist attachment_type fiber termination",
    "primary_cord": "twist structure fiber termination beginning",
    "cord_cluster": "grouping_class cluster_level",
    "knot": "type_code direction knot_value_type num_turns axis_orientation",
    "knot_cluster": "total_value",
    "ascher_cord_color": "pcord_flag color_cd_1 operator_1 operator_2 operator_3 operator_4 operator_5",
    "khipu_main": "archive_num region provenance earliest_age latest_age conditionofkhipu",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def rows(db, sql):
    cur = db.execute(sql)
    names = [s[0].lower() for s in cur.description]
    for values in cur:
        yield dict(zip(names, values, strict=True))


def source_rows(db, table):
    # rowid disambiguates even repeated primary records and duplicate COLOR_IDs.
    return rows(db, f'SELECT rowid AS _row, * FROM "{table}" ORDER BY rowid')


def read_csv(path, key):
    with path.open(encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))
    index = {r[key]: r for r in records}
    require(len(index) == len(records), f"Duplicate {key} in {path}")
    return index


def describe(db):
    """Retain the complete schema, observed field coverage and every codebook."""
    integrity = list(db.execute("PRAGMA integrity_check"))
    require(integrity == [("ok",)], integrity)
    tables = {}
    for table, ddl in db.execute("SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name"):
        columns = list(rows(db, f'PRAGMA table_info("{table}")'))
        stats = ", ".join(f'count("{c["name"]}"),count(distinct "{c["name"]}")' for c in columns)
        count, *stats = db.execute(f'SELECT count(*),{stats} FROM "{table}"').fetchone()
        for i, col in enumerate(columns):
            col.update(nulls=count - stats[2 * i], distinct_nonnull=stats[2 * i + 1])
        tables[table] = {
            "rows": count,
            "ddl": ddl,
            "columns": columns,
            "foreign_keys": list(rows(db, f'PRAGMA foreign_key_list("{table}")')),
            "indexes": list(rows(db, f'PRAGMA index_list("{table}")')),
            "domains": {
                col: list(
                    rows(db, f'SELECT "{col}" AS code, count(*) AS n FROM "{table}" GROUP BY 1 ORDER BY 1')
                )
                for col in DOMAINS.get(table, "").split()
            },
        }
        if table not in DATA_TABLES:
            require(table.endswith("_dc") or table == "sqlite_sequence", f"Unmapped table {table}")
            tables[table]["records"] = list(source_rows(db, table))
    require(set(DATA_TABLES) <= tables.keys(), "Missing OKR tables")
    return {
        "source": f"{BASE}/open-khipu-repository/tree/{RELEASE}/data",
        "renaming": f"{BASE}/renaming/blob/{RENAMING}/renaming.csv",
        "sha256": FILES,
        "integrity_check": "ok",
        "tables": tables,
        "indexes": list(rows(db, "SELECT name,sql FROM sqlite_master WHERE type='index' ORDER BY name")),
        "santa": list(
            rows(
                db,
                """SELECT khipu_id,okr_num,investigator_num,museum_num,provenance
            FROM khipu_main WHERE provenance='Santa' ORDER BY okr_num""",
            )
        ),
        "logical_checks": logical_checks(db),
        "color_profile": color_profile(db),
        "cords_without_knot_or_color_data": dict(
            db.execute("""
            SELECT okr_num, count(*) FROM khipu_main JOIN cord USING(khipu_id)
            LEFT JOIN (SELECT DISTINCT cord_id FROM knot) k USING(cord_id)
            LEFT JOIN (SELECT DISTINCT cord_id FROM ascher_cord_color) a USING(cord_id)
            GROUP BY okr_num HAVING count(k.cord_id)=0 AND count(a.cord_id)=0 ORDER BY okr_num
        """)
        ),
    }


def color_profile(db):
    """Audit the five component positions without guessing missing palette entries."""
    pieces = " UNION ALL ".join(f"SELECT color_cd_{i} AS code FROM ascher_cord_color" for i in range(1, 6))
    unknown = dict(
        db.execute(f"""
        SELECT code,count(*) FROM ({pieces})
        WHERE trim(code)!='' AND code NOT IN (SELECT as_color_cd FROM ascher_color_dc)
        GROUP BY code ORDER BY code
    """)
    )
    return {
        "absent_from_codebook": unknown,
        **next(
            rows(
                db,
                """
            SELECT count(distinct full_color) AS distinct_strings,
                   sum(full_color='') AS blank_strings,
                   sum('-' IN (operator_1,operator_2,operator_3,operator_4,operator_5)) AS barber_pole,
                   sum(':' IN (operator_1,operator_2,operator_3,operator_4,operator_5)) AS mottled
            FROM ascher_cord_color
        """,
            )
        ),
    }


def logical_checks(db):
    """Explicit anti-joins since the release declares no foreign keys."""
    queries = {
        "knot_without_cord": "FROM knot LEFT JOIN cord USING(cord_id) WHERE cord.cord_id IS NULL",
        "knot_cluster_without_cord": "FROM knot_cluster LEFT JOIN cord USING(cord_id) WHERE cord.cord_id IS NULL",
        "knot_without_cluster": """FROM knot k LEFT JOIN knot_cluster c USING(cluster_id,cord_id)
            WHERE c.cluster_id IS NULL""",
        "knot_count_discrepancy": """FROM knot_cluster LEFT JOIN
            (SELECT cluster_id,count(*) n FROM knot GROUP BY cluster_id) USING(cluster_id)
            WHERE num_knots != coalesce(n,0)""",
        "cord_missing_cluster_id": """FROM cord c LEFT JOIN cord_cluster g USING(cluster_id)
            WHERE g.cluster_id IS NULL""",
        "cord_cross_khipu_cluster": "FROM cord c JOIN cord_cluster g USING(cluster_id) WHERE c.khipu_id!=g.khipu_id",
        "cord_cluster_wrong_parent_same_khipu": """FROM cord c JOIN cord_cluster g USING(khipu_id,cluster_id)
            WHERE c.pendant_from!=g.cord_id""",
        "detached_subsidiaries": """FROM cord c LEFT JOIN cord p ON p.cord_id=c.pendant_from
            AND c.khipu_id=p.khipu_id WHERE abs(c.cord_level)>1 AND p.cord_id IS NULL""",
        "primary_parent_mismatch": """FROM cord c WHERE abs(cord_level)=1 AND NOT EXISTS
            (SELECT 1 FROM primary_cord p WHERE p.khipu_id=c.khipu_id AND p.pcord_id=c.pendant_from)""",
        "root_ordinal_ties": """FROM (SELECT khipu_id,cord_ordinal FROM cord WHERE abs(cord_level)=1
            GROUP BY 1,2 HAVING count(*)>1)""",
        "empty_khipus": "FROM khipu_main WHERE khipu_id NOT IN (SELECT khipu_id FROM cord)",
        "repeated_primary_rows": "FROM (SELECT pcord_id FROM primary_cord GROUP BY 1 HAVING count(*)>1)",
        "colors_without_either_parent": """FROM ascher_cord_color a
            WHERE NOT EXISTS (SELECT 1 FROM cord c WHERE c.khipu_id=a.khipu_id AND c.cord_id=a.cord_id)
            AND NOT EXISTS (SELECT 1 FROM primary_cord p WHERE p.khipu_id=a.khipu_id AND p.pcord_id=a.cord_id)""",
        "primary_colors_with_flag_zero": """FROM ascher_cord_color a WHERE pcord_flag=0 AND EXISTS
            (SELECT 1 FROM primary_cord p WHERE p.khipu_id=a.khipu_id AND p.pcord_id=a.cord_id)""",
        "canutito_khipu_zero": "FROM canutito WHERE khipu_id=0",
        "age_populated": """FROM khipu_main WHERE earliest_age>'0000-00-00' OR latest_age>'0000-00-00'""",
        "zero_coded_knots": "FROM knot WHERE knot_value_type=0",
        "nonblank_main_notes": "FROM khipu_main WHERE trim(notes)!=''",
        "nonblank_cord_notes": "FROM cord WHERE trim(cord_notes)!=''",
    }
    return {name: db.execute("SELECT count(*) " + sql).fetchone()[0] for name, sql in queries.items()}


@contextmanager
def snapshot(raw):
    directory = raw / "open-khipu-repository/data"
    paths = [directory / "khipu.db", directory / "okr-kh-numbers.csv", raw / "renaming/renaming.csv"]
    for path in paths:
        require(
            path.is_file() and sha(path) == FILES[path.name],
            f"Expected pinned input {path}. See release hashes in {Path(__file__).name}.",
        )
    with closing(sqlite3.connect(paths[0].resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        yield db, read_csv(paths[1], "OKR Number"), read_csv(paths[2], "okr_num")


def by(records, key):
    grouped = defaultdict(list)
    for r in records:
        grouped[r[key]].append(r)
    return grouped


def distribute(db):
    """Bucket by the actual owner. Never join two one-to-many tables together."""
    buckets = defaultdict(lambda: defaultdict(list))
    unlinked = defaultdict(list)
    owners = dict(db.execute("SELECT cord_id,khipu_id FROM cord"))
    primary = set(db.execute("SELECT pcord_id,khipu_id FROM primary_cord"))
    ids = {i for (i,) in db.execute("SELECT khipu_id FROM khipu_main")}
    for table in DATA_TABLES:
        for r in source_rows(db, table):
            owner = r.get("khipu_id")
            if table in ("knot", "knot_cluster", "canutito"):
                owner = owners.get(r["cord_id"])  # CANUTITO.KHIPU_ID is always 0
            elif table == "ascher_cord_color":
                cid = r["cord_id"]
                if owners.get(cid) != owner and (cid, owner) not in primary:
                    owner = None
            if owner in ids:
                buckets[owner][table].append(r)
            else:
                unlinked[table].append(r)
    require(set(buckets) == ids, "Missing main rows")
    return buckets, dict(unlinked)


def clean(text):
    return (text or "").strip().strip('"').strip()


def aliases(*sources):
    return sorted({a.strip() for s in sources if s for a in re.split("[,/]", s) if a.strip()})


# Exact contextual crosswalks. Unresolved/broad labels stay in the export.
BROAD = {
    "",
    "unknown",
    "peru",
    "costa sur",
    "aankoop",
    "donation from the collection belli",
    "probably central coast late period",
    "near lima",
}
VALLEYS = {
    "Pachacamac": "Lurín",
    "Huaquerones": "Rímac",
    "Santa": "Santa",
    "Incahuasi": "Cañete",
    "Lluta Valley": "Lluta",
    "Cieneguilla, Valle de Lurin": "Lurin",
    "Región Sur, Quillagua, Valle de Loa": "Loa",
    "Huaura Valley, near Lima, on Santa Rosalia Hacienda": "Huaura",
    "Valle de Pisco": "Pisco",
    "Monte de Cacatilla, Valle de Nazca": "Nazca",
    "Valle de Ica Hacienda Callango Ocucaje": "Ica",
    "Ica Valley, near Callango": "Ica",
    "Rancho San Juan, Ica Valley": "Ica",
}


def provenance(main, registry, dictionaries):
    label = clean(main["provenance"])
    archive = dictionaries["archive_dc"].get(main["archive_num"])
    region = dictionaries["regions_dc"].get(label)
    site = label if label.casefold() not in BROAD else None

    def age(s):
        return s if s and s != "0000-00-00" else None

    return {
        "label": label,
        "site": site,
        "region": clean(main["region"]) or None,
        "region_codebook": region["region"] if region else None,
        "valley": VALLEYS.get(label),
        "museum": clean(main["museum_name"]) or None,
        "museum_number": clean(main["museum_num"]) or None,
        "collection": registry["Collection / Location"],
        "collection_number": registry["Collection Number"],
        "archive": archive["archive_name"] if archive else None,
        "archive_notes": archive["archive_notes"] if archive else None,
        "earliest_age": age(main["earliest_age"]),
        "latest_age": age(main["latest_age"]),
        "condition": clean(main["conditionofkhipu"]) or None,
        "context_notes": main["notes"],
    }


def lookup(schema):
    result = {}
    for table, field in (
        ("archive_dc", "archive_num"),
        ("regions_dc", "provenance"),
        ("color_operator_dc", "operator"),
    ):
        result[table] = {
            clean(r[field]) if isinstance(r[field], str) else r[field]: r
            for r in schema["tables"][table]["records"]
        }
    return result


def textiles(needle, colors, operators):
    """TWIST is the final twist. Never impute an opposite fiber spin or knot direction."""
    colors.sort(key=lambda r: (r["color_range"] or 0, r["_row"]))
    names = []
    for r in colors:
        for j in range(1, 6):
            op = r[f"operator_{j}"]
            if op:
                names.append(operators[op]["operator_descr"] if op in operators else op)
    notes = needle.get("cord_notes") or ""
    explicit = re.fullmatch(r"([zs])-spin/[zs]-ply/[rv]-attach", notes.strip(), re.IGNORECASE)
    return {
        "colors": colors,
        "color_strings": [r["full_color"] for r in colors],
        "primary_color": colors[0]["color_cd_1"] if colors else None,
        "color_operators": sorted(set(names)),
        "ply": needle["twist"] if needle["twist"] in ("S", "Z") else None,
        "spin": explicit[1].upper() if explicit else None,
    }


def role(c):
    if abs(c["cord_level"]) > 1:
        return "subsidiary"
    code = c["cord_classification"]
    if c["cord_level"] == -1 or code in ("T", "TPA"):
        return "top"
    if code in ("K", "M", "X"):
        return "other"
    return "pendant"


def order(c):
    return c["cord_ordinal"], c["cord_id"]


def decorate(data, operators):
    colors = by(data["ascher_cord_color"], "cord_id")
    knots = by(data["knot"], "cord_id")
    knot_groups = by(data["knot_cluster"], "cord_id")
    clusters = {r["cluster_id"]: r for r in data["cord_cluster"]}
    canutos = {r["canuto_id"] for r in data["canuto"]}
    primaries = data["primary_cord"]
    primary_ids = {p["pcord_id"] for p in primaries}
    require(len(primary_ids) == 1, "Expected a single primary ID per khipu")
    primary = {
        "records": primaries,
        **textiles(primaries[0], colors.pop(primaries[0]["pcord_id"], []), operators),
    }
    cords = {c["cord_id"]: c for c in sorted(data["cord"], key=order)}
    for cid, c in cords.items():
        ks = sorted(knots.pop(cid, []), key=lambda k: (k["knot_ordinal"] or 0, k["knot_id"]))
        kg = sorted(knot_groups.pop(cid, []), key=lambda k: (k["ordinal"], k["cluster_id"]))
        values = [k["knot_value_type"] for k in ks]
        require(all(type(v) is int and v >= 0 for v in values), f"Invalid knot value {cid}")
        g = clusters.get(c["cluster_id"])
        parent = c["pendant_from"]
        flags = []
        if g and g["cord_id"] != parent:
            flags.append("cluster_parent_conflict")
            # A few root records omit the parent, but the local cluster references
            # the correct primary. Do not repair a subsidiary on that basis.
            if abs(c["cord_level"]) > 1 or g["cord_id"] not in primary_ids:
                g = None
        if c["cluster_id"] and not g:
            flags.append("no_valid_local_cluster")
        if abs(c["cord_level"]) == 1 and parent not in primary_ids:
            flags.append("primary_parent_mismatch")
        if c["canuto_id"] and c["canuto_id"] not in canutos:
            flags.append("unresolved_canuto")
        if g and (c["cord_classification"] or "") != (g["grouping_class"] or ""):
            flags.append("group_class_conflict")
        counts = Counter(k["cluster_id"] for k in ks)
        if any(counts[k["cluster_id"]] != k["num_knots"] for k in kg):
            flags.append("knot_count_discrepancy")
        if 0 in values:
            flags.append("zero_coded_knot")
        group = (
            f"cluster:{g['cluster_id']}"
            if g
            else f"canuto:{c['canuto_id']}"
            if c["canuto_id"] in canutos
            else None
        )
        c.update(
            role=role(c),
            group=group,
            spacing=g["spacing"] if g else None,
            flags=flags,
            knots=ks,
            knot_clusters=kg,
            value=sum(values) if ks else None,
            subsidiaries=[],
            **textiles(c, colors.pop(cid, []), operators),
        )
    require(not colors and not knots and not knot_groups, "Unassigned local measurements")
    return primary, cords


def link_cords(cords):
    roots, detached = [], []
    for c in sorted(cords.values(), key=order):
        if c["role"] != "subsidiary":
            roots.append(c)
            continue
        parent = cords.get(c["pendant_from"])
        if parent is None:
            detached.append(c)
        else:
            require(
                abs(parent["cord_level"]) + 1 == abs(c["cord_level"]),
                f"Unexpected level or cycle at {c['cord_id']}",
            )
            parent["subsidiaries"].append(c)
    return roots, detached


def stats(pendants, condition):
    vals = [c["value"] for c in pendants if c["value"] is not None]
    positives = [v for v in vals if v > 0]
    unique = sorted(set(positives))
    broken = sum(c["termination"] == "B" for c in pendants)
    fragment = condition == "Fragmentary" or (bool(pendants) and broken / len(pendants) >= 0.6)
    rich = len(positives) >= 12 and len(unique) >= 6 and sum(v > 1 for v in vals) >= 6 and not fragment
    # Rank by sample size, diversity and fraction of measurable pendants.
    score = len(positives) * math.log2(1 + len(unique)) * len(positives) / max(1, len(pendants))
    return {
        "pendant_count": len(pendants),
        "numeric_pendant_count": len(vals),
        "positive_pendant_count": len(positives),
        "zero_count": vals.count(0),
        "unread_count": len(pendants) - len(vals),
        "unique_nonzero_count": len(unique),
        "unique_nonzero_values": unique,
        "sum_pendants": sum(vals) if vals else None,
        "max_value": max(vals, default=None),
        "broken_count": broken,
        "fragmentary": fragment,
        "richness_score": round(score, 4) if not fragment else 0.0,
        "rich": rich,
    }


def total(cords):
    known = [c["value"] for c in cords if c["value"] is not None]
    return {
        "cord_ids": [c["cord_id"] for c in cords],
        "known_sum": sum(known) if known else None,
        "sum": sum(known) if len(known) == len(cords) else None,
        "missing": len(cords) - len(known),
    }


def runs(roots, key):
    """Only physically consecutive pendants. Top cords and markers break a run."""
    for k, chunk in itertools.groupby(roots, lambda c: key(c) if c["role"] == "pendant" else None):
        if k:
            yield k, list(chunk)


def color_key(c):
    strings = c["color_strings"]
    return tuple(strings) if strings and all(s.strip(" -?'") for s in strings) else None


def readable(c):
    return bool(c["value"]) and "zero_coded_knot" not in c["flags"]


def sum_trees(relations):
    """Build disjoint, strictly decreasing explanations, one per expandable root.

    Multiple local alternatives can fit by chance. Store all local relations,
    but prefer an all-exact tree and then depth and leaf coverage. Each node
    references a relation by its zero-based index. Unexpanded terms are leaves.
    """
    best = {}
    for i, r in sorted(enumerate(relations), key=lambda x: x[1]["target_value"]):
        used = {r["target"], *r["terms"]}
        branches = []
        leaf_sum = r["terms_sum"]
        n = len(r["terms"])
        exact = r["delta"] == 0
        for cid in r["terms"]:
            if cid not in best:
                continue
            _, ids, child = best[cid]
            if used.intersection(ids) != {cid}:
                continue
            used.update(ids)
            branches.append(child)
            exact &= child["all_exact"]
            leaf_sum -= relations[child["relation"]]["target_value"] - child["leaf_sum"]
            n += child["leaf_count"] - 1
        depth = 1 + max((b["depth"] for b in branches), default=0)
        tree = {
            "root": r["target"],
            "relation": i,
            "branches": branches,
            "depth": depth,
            "leaf_count": n,
            "leaf_sum": leaf_sum,
            "all_exact": exact,
            "delta": r["target_value"] - leaf_sum,
        }
        rank = (depth > 1, exact, depth, n)
        if r["target"] not in best or rank > best[r["target"]][0]:
            best[r["target"]] = rank, used, tree
    return [t for _, _, t in best.values() if t["depth"] > 1]


def arithmetic(roots, cords):
    """Search bounded physical patterns. These diagnostics are not document matches."""
    candidates = {}
    groups, bands, balances = [], [], []
    positions = {c["cord_id"]: i for i, c in enumerate(roots)}
    group_runs = list(runs(roots, lambda c: c["group"]))

    def test(target, terms, kind):
        if not target or target["role"] == "other" or not readable(target) or len(terms) < 2:
            return
        if not all(map(readable, terms)):
            return
        value = target["value"]
        vals = [c["value"] for c in terms]
        difference = value - sum(vals)
        if abs(difference) > 1 or value <= max(vals):
            return
        ids = tuple(c["cord_id"] for c in terms)
        tid = target["cord_id"]
        require(tid not in ids and len(ids) == len(set(ids)), "Self- or double-counted sum")
        r = candidates.setdefault(
            (tid, ids),
            {
                "target": tid,
                "target_value": value,
                "terms": list(ids),
                "terms_sum": sum(vals),
                "delta": difference,
                "quality": "near" if difference else "exact",
                "kinds": [],
            },
        )
        if kind not in r["kinds"]:
            r["kinds"].append(kind)

    def edge_sums(seq, kind):
        # Extend only until the monotonic positive sum exceeds the tolerance.
        for i, c in enumerate(seq):
            if not readable(c) or c["value"] <= 1:
                continue
            for step in (1, -1):
                terms, value = [], 0
                for j in range(i + step, len(seq) if step == 1 else -1, step):
                    part = seq[j]
                    if not readable(part):
                        break
                    value += part["value"]
                    if value > c["value"] + 1:
                        break
                    terms.append(part)
                    if len(terms) >= 2 and value >= c["value"] - 1:
                        test(c, terms[::step], kind)

    def neighbors(seq):
        start = positions[seq[0]["cord_id"]]
        end = start + len(seq)
        if start:
            yield roots[start - 1]
        if end < len(roots):
            yield roots[end]

    for key, seq in group_runs:
        groups.append({"group": key, **total(seq)})
        for c in neighbors(seq):
            test(c, seq, "top_group" if c["role"] == "top" else "adjacent_group")
        test(seq[0], seq[1:], "group_edge")
        test(seq[-1], seq[:-1], "group_edge")
        edge_sums(seq, "contiguous_subtotal")
        if len(seq) >= 4 and len(seq) % 2 == 0 and all(map(readable, seq)):
            mid = len(seq) // 2
            left, right = total(seq[:mid]), total(seq[mid:])
            delta = left["sum"] - right["sum"]
            if abs(delta) <= 1:
                balances.append(
                    {
                        "group": key,
                        "left": left,
                        "right": right,
                        "delta": delta,
                        "quality": "near" if delta else "exact",
                    }
                )

    # Consecutive whole groups, including the case of singleton groups.
    for seqs in (group_runs, group_runs[::-1]):
        step = 1 if seqs is group_runs else -1
        for i, (_, seq) in enumerate(seqs):
            pos = positions[seq[0 if step == 1 else -1]["cord_id"]] - step
            if not 0 <= pos < len(roots) or not readable(roots[pos]):
                continue
            c = roots[pos]
            terms, value = [], 0
            for j in range(i, len(seqs)):
                group = seqs[j][1][::step]
                if positions[group[0]["cord_id"]] != pos + (len(terms) + 1) * step or not all(
                    map(readable, group)
                ):
                    break
                value += sum(p["value"] for p in group)
                if value > c["value"] + 1:
                    break
                terms.extend(group)
                if j > i and value >= c["value"] - 1:
                    test(c, terms[::step], "multiple_groups")

    for key, seq in runs(roots, color_key):
        if len(seq) >= 2:
            bands.append({"colors": list(key), **total(seq)})
            for c in neighbors(seq):
                test(c, seq, "adjacent_color_band")
            test(seq[0], seq[1:], "color_band_edge")
            test(seq[-1], seq[:-1], "color_band_edge")

    for c in cords.values():
        children = c["subsidiaries"]
        if len(children) > 1:
            test(c, children, "subsidiary_sum")
            edge_sums(children, "subsidiary_subtotal")
    relations = list(candidates.values())
    trees = sum_trees(relations)
    # A conservative descriptive count for ranking. Do not rank arbitrary short
    # subranges, equal small digits or off-by-one coincidences as structured.
    for r in relations:
        r["structured"] = (
            r["delta"] == 0
            and r["target_value"] >= 10
            and len(r["terms"]) >= 3
            and len({cords[i]["value"] for i in r["terms"]}) >= 2
            and bool(set(r["kinds"]) - {"contiguous_subtotal", "subsidiary_subtotal"})
        )
    return {
        "group_sums": groups,
        "color_band_sums": bands,
        "group_half_balances": balances,
        "relations": relations,
        "sum_trees": trees,
        "summary_cord_ids": sorted({r["target"] for r in relations}),
        "top_cord_ids": [c["cord_id"] for c in roots if c["role"] == "top"],
    }


def canonical(data, registry, old, dictionaries):
    (main,) = data["khipu_main"]
    kh = main["okr_num"]
    prov = provenance(main, registry, dictionaries)
    primary, cords = decorate(data, dictionaries["color_operator_dc"])
    roots, detached = link_cords(cords)
    pendants = [c for c in roots if c["role"] == "pendant"]
    sums = arithmetic(roots, cords)
    profile = stats(pendants, prov["condition"])
    profile.update(
        cord_count=len(cords),
        root_count=len(roots),
        top_count=len(sums["top_cord_ids"]),
        subsidiary_count=len(cords) - len(roots),
        detached_count=len(detached),
        group_count=len(sums["group_sums"]),
        band_count=len(sums["color_band_sums"]),
        exact_sums=sum(r["delta"] == 0 for r in sums["relations"]),
        near_sums=sum(r["delta"] != 0 for r in sums["relations"]),
        tree_count=len(sums["sum_trees"]),
        structured=any(r["structured"] for r in sums["relations"]),
    )
    return {
        "khipu_id": main["khipu_id"],
        "kh_number": kh,
        "investigator_num": main["investigator_num"],
        "aliases": aliases(
            main["investigator_num"], main["orig_inv_num"], registry["Other Names"], old["cur_num"]
        ),
        "provenance": prov,
        "stats": profile,
        "main": main,
        "registry": registry,
        "renaming": old,
        "primary_cord": primary,
        "cord_clusters": data["cord_cluster"],
        "root_order": [c["cord_id"] for c in roots],
        "pendants": pendants,
        "top_cords": [c for c in roots if c["role"] == "top"],
        "other_cords": [c for c in roots if c["role"] == "other"],
        "detached": detached,
        "arithmetic": sums,
        "wrappings": {t: data[t] for t in DATA_TABLES if "canut" in t},
    }


# Exact labels are deliberately not silently merged for the archive hunters.
# Use the wider sets only for coverage checks. These sets can overlap.
COVERAGE = {
    "Santa Valley": ("Santa provenance and the six published KH identifiers", {"Santa"}),
    "Puruchuco": ("UR060–UR082 in the Puruchuco region, including four blank provenances", set()),
    "Puruchuco region only": ("La Molina, outside the UR060–082 series", {"La Molina"}),
    "Incahuasi / Inkawasi": ("Incahuasi provenance", {"Incahuasi"}),
    "Leymebamba / Chachapoyas": ("Leymebamba provenance", {"Leymebamba"}),
    "Pachacamac": ("Exact Pachacamac provenance", {"Pachacamac"}),
    "Pachacamac spelling lead": ("Separate Fundort spelling, unconfirmed", {"Peru, Fundort: Pachacmac"}),
    "Nazca": ("Exact Nazca provenance", {"Nazca"}),
    "Atarco": ("Atarco provenance, Nazca region", {"Atarco"}),
    "Other named Nazca localities": (
        "Explicit Nazca in provenance",
        {"Hacienda Copara, Nazca", "Santa Clara, Nazca", "Monte de Cacatilla, Valle de Nazca"},
    ),
    "Ica": ("Exact Ica provenance", {"Ica"}),
    "Other Ica and Circum-Ica labels": (
        "Valley, estate and ambiguous Ica–Pisco records",
        {
            "Hacienda Ullujalla y Callengo",
            "Between Ica and Pisco",
            "Ica/Pisco",
            "Ocucaje",
            "Valle de Ica Hacienda Callango Ocucaje",
            "Ica Valley, near Callango",
            "Ullujaya, Ocucaje, Ica",
            "Rancho San Juan, Ica Valley",
        },
    ),
    "Arica": ("Explicit Arica provenance", {"Playa Miller #6, Arica, Chile"}),
    "Lluta / Mollepampa": (
        "Separate regional leads, KH0083 has conflicting notes",
        {"Lluta Valley", "Mollepampa"},
    ),
    "Arica collection only": ("Arica custody with blank provenance, see KH0295 notes", set()),
}
# A curated subset of explicit associations. Each anchor is checked verbatim
# against the named khipu_main.NOTES before publishing this list.
BUNDLES = [
    ("KH0027", "AS026A and AS026B are joined", "KH0027 KH0028"),
    ("KH0143", "loosely tied together", "KH0142 KH0143"),
    ("KH0205", "AS187-189 were acquired together", "KH0205 KH0206 KH0207"),
    ("KH0249", "unites khipu 257D/UR13 with 257C/UR12 and 257F/UR15", "KH0248 KH0249 KH0251"),
    ("KH0266", "UR033 is linked to UR032", "KH0265 KH0266"),
    ("KH0283", "group of four others that are attached", "KH0283 KH0284 KH0285 KH0286 KH0287"),
    ("KH0290", "three tied together", "KH0290 KH0291 KH0292"),
    ("KH0304", "UR66 and UR67 were wrapped together", "KH0303 KH0304"),
    ("KH0370", "linked khipu, UR131A-C", "KH0370 KH0371 KH0372"),
    ("KH0500", "tied to a short complete khipu", "KH0500 KH0501"),
    ("KH0503", "267A is tied to 267B", "KH0503 KH0504"),
    ("KH0510", "Two Khipus tied to each other", "KH0510 KH0511"),
    ("KH0512", "Two khipus tied to each other", "KH0512 KH0513"),
    ("KH0609", "single khipu bundle with JC003", "KH0609 KH0610"),
    ("KH0612", "JC004 physically attached", "KH0611 KH0612"),
    ("KH0618", "same bundle of khipus as JC012 and JC013", "KH0618 KH0619 KH0620"),
]


def clusters(items, key):
    groups = defaultdict(list)
    for kh, item in items.items():
        name = key(item)
        if name:
            groups[name].append(kh)
    return groups


def rollup(ids, profiles):
    ids = sorted(ids)
    rich = [k for k in ids if profiles[k]["rich"]]
    structured = [k for k in ids if profiles[k]["structured"]]
    return {
        "count": len(ids),
        "rich": len(rich),
        "structured": len(structured),
        "both": len(set(rich) & set(structured)),
        "ids": ids,
        "rich_ids": rich,
        "structured_ids": structured,
    }


def coverage(profiles):
    groups = {}
    for name, (rule, labels) in COVERAGE.items():
        ids = [kh for kh, p in profiles.items() if p["label"] in labels]
        if name == "Puruchuco":
            ids = [
                k
                for k, p in profiles.items()
                if p["region"] == "Puruchuco"
                and p["investigator_num"] in {f"UR{i:03d}" for i in range(60, 83)}
            ]
        if name == "Arica collection only":
            ids = [k for k, p in profiles.items() if not p["label"] and "Arica" in (p["museum"] or "")]
        if name == "Santa Valley":
            require(set(ids) == SANTA, "Santa Valley ID discrepancy")
        groups[name] = {"criterion": rule, **rollup(ids, profiles)}
    return groups


def lot_key(museum, number):
    if not museum or not number or number.lower() in {"unknown", "unnumbered", "s/n", "sin numero", "n/a"}:
        return None
    return museum, number


def document_exclusions(path=MATCH_REGISTRY):
    """Keep the seven known exclusions in standalone builds. Honor additions by KHP-02."""
    excluded = SANTA | {"KH0242"}
    if path.exists():
        registry = json.loads(path.read_text(encoding="utf-8"))
        listed = registry["automated_exclusion_lists"][
            "exclude_from_novel_khipu_document_discovery_okr_nums"
        ]
        require(all(re.fullmatch(r"KH\d{4}", k) for k in listed), "Review KHP-02 exclusion list")
        excluded.update(listed)
    return excluded


def site_rankings(profiles):
    excluded = document_exclusions()
    sites = clusters(profiles, lambda p: p["site"])
    rows = [{"site": site, **rollup(ids, profiles)} for site, ids in sites.items()]
    rows.sort(key=lambda r: (-r["rich"], -r["structured"], -r["both"], r["site"]))
    by_structure = sorted(rows, key=lambda r: (-r["structured"], -r["rich"], -r["both"], r["site"]))
    # Place-to-place ranges are unsuitable as specific archival jurisdictions.
    ambiguous = {"Between Ica and Pisco", "Ica/Pisco", "Peru, Fundort: Pachacmac"}
    leads = []
    for r in rows:
        eligible = [k for k in r["rich_ids"] if k not in excluded]
        if eligible and r["site"] not in ambiguous:
            best = max(eligible, key=lambda k: profiles[k]["richness_score"])
            leads.append({"site": r["site"], "example": best, **rollup(eligible, profiles)})
    leads.sort(key=lambda r: (-r["count"], -r["structured"], r["site"]))
    return {
        "sites": rows,
        "top_20_rich": [r["site"] for r in rows[:20]],
        "top_20_structured": [r["site"] for r in by_structure[:20]],
        "archive_targets": leads[:15],
        "document_exclusions": sorted(excluded),
        "eligible_rich_ids": sorted(k for r in leads for k in r["ids"]),
        "excluded_labels": dict(
            sorted(Counter(p["label"] for p in profiles.values() if not p["site"]).items())
        ),
    }


def collections(profiles, notes):
    lots = {}
    for prefix, field, number in [
        ("database", "museum", "museum_number"),
        ("registry", "collection", "collection_number"),
    ]:

        def grouping(p, owner=field, accession=number):
            return lot_key(p[owner], p[accession])

        groups = clusters(profiles, grouping)
        lots[prefix] = [
            {"collection": key[0], "number": key[1], "ids": sorted(ids)}
            for key, ids in sorted(groups.items())
            if len(ids) > 1
        ]
    declared = clusters(profiles, lambda p: p["archive"])
    site_collections = clusters(
        profiles, lambda p: (p["site"], p["museum"]) if p["site"] and p["museum"] else None
    )
    bundles = []
    for kh, phrase, members in BUNDLES:
        require(
            phrase in notes[kh] and set(members.split()) <= profiles.keys(), f"Review note {kh}: {phrase}"
        )
        bundles.append({"note_kh": kh, "excerpt": phrase, "ids": members.split()})
    return {
        "archive_dc": {a: rollup(ids, profiles) for a, ids in sorted(declared.items())},
        "same_site_and_museum": [
            {"site": key[0], "museum": key[1], "ids": sorted(ids)}
            for key, ids in sorted(site_collections.items())
            if len(ids) > 1
        ],
        "exact_lots": lots,
        "documented_associations": bundles,
        "primary_links": {k: p["attached_to"] for k, p in profiles.items() if p["attached_to"]},
    }


def compact(item):
    prov = item["provenance"]
    fields = (
        "label",
        "site",
        "region",
        "valley",
        "museum",
        "museum_number",
        "collection",
        "collection_number",
        "archive",
        "earliest_age",
        "latest_age",
    )
    return {
        **{k: item[k] for k in ("khipu_id", "investigator_num", "aliases")},
        **{k: prov[k] for k in fields},
        **{k: v for k, v in item["stats"].items() if k != "unique_nonzero_values"},
        "attached_to": [
            r["attached_to_id"] for r in item["primary_cord"]["records"] if r["attached_to_id"]
        ],
    }


def summarize(profiles, notes, audit, schema, current, old):
    use = [
        "cord_count",
        "root_count",
        "pendant_count",
        "top_count",
        "subsidiary_count",
        "detached_count",
        "numeric_pendant_count",
        "positive_pendant_count",
        "zero_count",
        "unread_count",
        "sum_pendants",
        "exact_sums",
        "near_sums",
        "tree_count",
        "rich",
        "structured",
    ]
    totals = {k: sum(p[k] or 0 for p in profiles.values()) for k in use}
    totals.update(
        khipus=len(profiles),
        rich_structured=sum(p["rich"] and p["structured"] for p in profiles.values()),
        no_cords=[k for k, p in profiles.items() if not p["cord_count"]],
        registry_count=len(current),
        renaming_count=len(old),
        located_rich=sum(bool(p["site"]) and p["rich"] for p in profiles.values()),
    )
    return {
        "source": schema["source"],
        "input_sha256": FILES,
        "totals": totals,
        "audit": audit,
        "cords_without_knot_or_color_data": schema["cords_without_knot_or_color_data"],
        "scope": "khipu.db only. No document matcher. KHP-02 document exclusions apply to archive targets only.",
        "definitions": {
            "rich": ">=12 positive pendants, >=6 distinct positives, >=6 readings >1, no fragment flag",
            "fragment": "CONDITIONOFKHIPU Fragmentary or >=60% B terminations on pendants",
            "score": "positive^2 * log2(1 + distinct positive) / pendant count, 0 if fragment or empty",
            "structured": "exact structural sum >=10, >=3 positive terms, >=2 distinct, excluding free subranges",
            "delta": "recorded target minus sum of terms, or left minus right for half balances",
            "null": "no recorded knots. Sums over measured pendants only. Zero-coded knots flagged",
            "targets": "Rich records at specific localities outside document_exclusions. Check publication status independently.",
        },
        "coverage": coverage(profiles),
        **site_rankings(profiles),
        "collections": collections(profiles, notes),
        "profiles": profiles,
        "registry_only": {k: current[k] for k in sorted(current.keys() - profiles.keys())},
        "renaming_only": {k: old[k] for k in sorted(old.keys() - profiles.keys())},
    }


def sql_profiles(db):
    """Independent pendant selection and aggregation, including khipus with no cords."""
    sql = """
        WITH v AS (SELECT cord_id, sum(knot_value_type) value FROM knot GROUP BY cord_id),
        p AS (
          SELECT c.khipu_id, c.cord_id, v.value
          FROM cord c LEFT JOIN v USING (cord_id)
          WHERE c.cord_level=1 AND coalesce(c.cord_classification,'') NOT IN ('T','TPA','M','K','X')
        )
        SELECT m.okr_num, m.khipu_id, count(p.cord_id) pendant_count,
               count(p.value) numeric_pendant_count, count(NULLIF(p.value,0)) positive_pendant_count,
               count(distinct NULLIF(p.value,0)) unique_nonzero_count, sum(p.value) sum_pendants,
               max(p.value) max_value
        FROM khipu_main m LEFT JOIN p USING(khipu_id)
        GROUP BY m.khipu_id ORDER BY m.okr_num
    """
    return {r.pop("okr_num"): r for r in rows(db, sql)}


def walk(cords):
    for c in cords:
        yield c
        yield from walk(c["subsidiaries"])


def iter_canonical(path):
    """Stream the JSON array, written as one complete record per line."""
    with path.open(encoding="utf-8") as f:
        require(next(f) == "[\n", "Invalid array opening")
        more = True
        for line in f:
            if line == "]\n":
                require(not more and not f.read(), "Invalid array ending")
                return
            require(more, "Missing separator")
            more = line.endswith(",\n")
            yield json.loads(line.removesuffix(",\n"))
    raise ValueError("Truncated canonical file")


def decoded_rows(item):
    yield "khipu_main", item["main"]
    for table, records in item["wrappings"].items():
        for r in records:
            yield table, r
    for g in item["cord_clusters"]:
        yield "cord_cluster", g
    for r in item["primary_cord"]["records"]:
        yield "primary_cord", r
    for r in item["primary_cord"]["colors"]:
        yield "ascher_cord_color", r
    for key in ("pendants", "top_cords", "other_cords", "detached"):
        for c in walk(item[key]):
            yield "cord", c
            for table, field in (
                ("ascher_cord_color", "colors"),
                ("knot_cluster", "knot_clusters"),
                ("knot", "knots"),
            ):
                for r in c[field]:
                    yield table, r


def check_tree(node, relations, cords):
    """Recompute leaf totals from the exported tree, rejecting any shared cord."""
    root = node["root"]
    edge = relations[node["relation"]]
    children = {c["root"]: c for c in node["branches"]}
    require(root == edge["target"] and children.keys() <= set(edge["terms"]), f"Tree edge {root}")
    used, leaves = {root}, set()
    for term in edge["terms"]:
        part, tips = check_tree(children[term], relations, cords) if term in children else ({term}, {term})
        require(used.isdisjoint(part), f"Repeated cord below {root}")
        used.update(part)
        leaves.update(tips)
    value = sum(cords[i]["value"] for i in leaves)
    require(len(leaves) == node["leaf_count"] and value == node["leaf_sum"], f"Tree leaves {root}")
    require(cords[root]["value"] - value == node["delta"], f"Tree delta {root}")
    return used, leaves


def check_item(item, sql, current, old):
    kh = item["kh_number"]
    require(
        item["main"]["okr_num"] == kh and item["registry"] == current[kh] and item["renaming"] == old[kh],
        f"Registry mismatch {kh}",
    )
    for field, value in sql.items():
        actual = item["khipu_id"] if field == "khipu_id" else item["stats"][field]
        require(actual == value, f"{kh} {field}: {actual} vs SQLite {value}")
    roots = []
    for key, expected in (("pendants", "pendant"), ("top_cords", "top"), ("other_cords", "other")):
        subset = item[key]
        require(
            all(role(c) == expected for c in subset) and subset == sorted(subset, key=order),
            f"{kh} root order or role",
        )
        roots.extend(subset)
    roots.sort(key=order)
    require(item["root_order"] == [c["cord_id"] for c in roots], f"Root index {kh}")
    cords = {c["cord_id"]: c for c in walk(roots + item["detached"])}
    require(len(cords) == item["stats"]["cord_count"], f"{kh} cord count")
    require(
        all(c["pendant_from"] not in cords and role(c) == "subsidiary" for c in item["detached"]),
        f"Improperly detached {kh}",
    )
    for c in cords.values():
        cid = c["cord_id"]
        require(c["khipu_id"] == item["khipu_id"], f"Wrong owner {cid}")
        require(
            all(r["cord_id"] == cid for key in ("knots", "knot_clusters", "colors") for r in c[key]),
            f"Broken association {cid}",
        )
        require(
            all(r["pendant_from"] == cid for r in c["subsidiaries"])
            and c["subsidiaries"] == sorted(c["subsidiaries"], key=order),
            f"Child links {cid}",
        )
        expected = sum(k["knot_value_type"] for k in c["knots"]) if c["knots"] else None
        require(c["value"] == expected, f"Knot sum mismatch {cid}")
    analysis = item["arithmetic"]
    for group in analysis["group_sums"] + analysis["color_band_sums"]:
        values = [cords[i]["value"] for i in group["cord_ids"]]
        require(group["sum"] == (None if None in values else sum(values)), f"Invalid group total {kh}")
    for node in analysis["sum_trees"]:
        check_tree(node, analysis["relations"], cords)
    for r in analysis["relations"]:
        value = cords[r["target"]]["value"]
        total_value = sum(cords[i]["value"] for i in r["terms"])
        require(
            value == r["target_value"]
            and total_value == r["terms_sum"]
            and value - total_value == r["delta"]
            and abs(r["delta"]) <= 1,
            f"Bad sum {kh}",
        )


def audit_export(db, out, schema, current, old):
    """Compare every field of every saved row, including exceptions, to SQLite."""
    columns = {t: [c["name"].lower() for c in schema["tables"][t]["columns"]] for t in DATA_TABLES}
    seen = defaultdict(dict)

    def record(table, r):
        rid = r["_row"]
        require(rid not in seen[table], f"Duplicate {table} row {rid}")
        seen[table][rid] = hashlib.sha256(encode([r[k] for k in columns[table]]).encode()).digest()

    unlinked = json.loads((out / UNLINKED).read_text(encoding="utf-8"))
    for t, records in unlinked.items():
        for r in records:
            record(t, r)
    sql = sql_profiles(db)
    profiles, notes = {}, {}
    kinds = defaultdict(Counter)
    flags = Counter()
    counters = Counter()
    for item in iter_canonical(out / CANON):
        kh = item["kh_number"]
        check_item(item, sql[kh], current, old)
        profiles[kh] = compact(item)
        notes[kh] = item["main"]["notes"]
        for table, r in decoded_rows(item):
            record(table, r)
            if table == "cord":
                flags.update(r["flags"])
                counters["cords_with_spin"] += r["spin"] is not None
                counters["missing_color"] += not r["colors"]
                counters["max_depth"] = max(counters["max_depth"], abs(r["cord_level"]))
            if table == "knot":
                counters["linked_knot_value"] += r["knot_value_type"]
        for r in item["arithmetic"]["relations"]:
            for kind in r["kinds"]:
                kinds[kind][r["quality"]] += 1
        for r in item["arithmetic"]["group_half_balances"]:
            counters["half_balance_" + r["quality"]] += 1
        for r in item["arithmetic"]["sum_trees"]:
            counters["trees_exact" if r["all_exact"] else "trees_with_near"] += 1
    require(list(profiles) == list(sql), "Missing, duplicate or out of order khipus")
    for t in DATA_TABLES:
        for original in source_rows(db, t):
            rid = original.pop("_row")
            digest = hashlib.sha256(encode(list(original.values())).encode()).digest()
            require(seen[t].pop(rid, None) == digest, f"Missing or changed {t} row {rid}")
        require(not seen[t], f"Unexpected {t} rows")
    require(json.loads((out / SCHEMA).read_text(encoding="utf-8")) == schema, "Codebook or schema mismatch")
    with gzip.open(out / (CANON + ".gz"), "rb") as gz, (out / CANON).open("rb") as plain:
        for block in iter(lambda: plain.read(1024 * 1024), b""):
            require(gz.read(len(block)) == block, "Compressed canonical file differs")
        require(not gz.read(1), "Extra content in compressed copy")
    counters["unlinked_knot_value"] = sum(k["knot_value_type"] for k in unlinked["knot"])
    counters["all_knot_value"] = db.execute("SELECT sum(knot_value_type) FROM knot").fetchone()[0]
    require(
        counters["linked_knot_value"] + counters["unlinked_knot_value"] == counters["all_knot_value"],
        "Knot partition differs from SQL",
    )
    audit = {
        "sha256": {file: sha(out / file) for file in (CANON, UNLINKED, SCHEMA)},
        "table_rows_verified": {t: d["rows"] for t, d in schema["tables"].items()},
        "unlinked": {k: len(v) for k, v in unlinked.items()},
        "sql_profiles_verified": len(sql),
        "logical_checks": schema["logical_checks"],
        "arithmetic_by_kind": dict(sorted(kinds.items())),
        "cord_flags": dict(sorted(flags.items())),
        **counters,
    }
    return summarize(profiles, notes, audit, schema, current, old)


def export(db, out, schema, current, old):
    write_json(out / SCHEMA, schema)
    buckets, unlinked = distribute(db)
    write_json(out / UNLINKED, unlinked)
    dictionaries = lookup(schema)
    with (out / CANON).open("w", encoding="utf-8") as f:
        f.write("[\n")
        for i, (kid, kh) in enumerate(
            db.execute("SELECT khipu_id,okr_num FROM khipu_main ORDER BY okr_num")
        ):
            item = canonical(buckets.pop(kid), current[kh], old[kh], dictionaries)
            if i:
                f.write(",\n")
            f.write(encode(item))
        f.write("\n]\n")
    require(not buckets, "Unexported khipus")
    with (
        (out / CANON).open("rb") as src,
        (out / (CANON + ".gz")).open("wb") as target,
        gzip.GzipFile(filename="", mode="wb", fileobj=target, mtime=0, compresslevel=6) as gz,
    ):
        shutil.copyfileobj(src, gz)


def verify(db, out, report, schema, current, old):
    result = audit_export(db, out, schema, current, old)
    require(result == json.loads((out / SUMMARY).read_text(encoding="utf-8")), "Summary differs")
    require(markdown(result, schema) == report.read_text(encoding="utf-8"), "Report differs")
    print("Verified", encode(result["totals"]))


def build(db, out, report, schema, current, old):
    out.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    # Complete the source-row audit before replacing any existing output.
    with tempfile.TemporaryDirectory(dir=out, prefix=".okr-") as work:
        staging = Path(work)
        export(db, staging, schema, current, old)
        result = audit_export(db, staging, schema, current, old)
        write_json(staging / SUMMARY, result)
        with tempfile.TemporaryDirectory(dir=report.parent, prefix=".okr-") as docs:
            temp = Path(docs) / REPORT
            temp.write_text(markdown(result, schema), encoding="utf-8")
            for name in (SCHEMA, UNLINKED, CANON, CANON + ".gz", SUMMARY):
                os.replace(staging / name, out / name)
            os.replace(temp, report)
    print("Built and verified", encode(result["totals"]))


def cell(value):
    if value is None:
        return "—"
    if isinstance(value, int):
        return f"{value:,}"
    return " ".join(str(value).split()).replace("|", r"\|")


def table(head, body):
    def line(row):
        return "| " + " | ".join(map(cell, row)) + " |"

    return "\n".join([line(head), line(["---"] * len(head)), *(line(r) for r in body)])


def profile_table(group, profiles):
    body = []
    for kh in group["ids"]:
        p = profiles[kh]
        tags = ("R" if p["rich"] else "") + ("S" if p["structured"] else "")
        body.append(
            [
                kh,
                str(p["khipu_id"]),
                p["investigator_num"],
                p["label"] or None,
                p["pendant_count"],
                p["numeric_pendant_count"],
                p["unique_nonzero_count"],
                p["sum_pendants"],
                p["max_value"],
                round(p["richness_score"], 1),
                p["top_count"],
                p["exact_sums"],
                p["near_sums"],
                p["tree_count"],
                tags or None,
            ]
        )
    return table(
        [
            "KH",
            "SQLite ID",
            "Investigator",
            "Provenance",
            "P",
            "N",
            "U",
            "Sum",
            "Max",
            "Score",
            "Top",
            "Exact",
            "±1",
            "Trees",
            "Flags",
        ],
        body,
    )


def archive_sections(s):
    profiles, groups, coll = s["profiles"], s["coverage"], s["collections"]
    primary = {k: p for k, p in groups.items() if k != "Santa Valley"}
    known = ["KH0300", "KH0301", "KH0303", "KH0304", "KH0305", "KH0310"]
    require(set(known) <= set(groups["Puruchuco"]["ids"]), "Check Puruchuco crosswalk")
    require(not any("CM009" in p["aliases"] for p in profiles.values()), "Check CM009")
    sections = [
        "## Published groups and regional coverage",
        (
            "These are catalogue checks. A locality can include records outside an excavated archive. "
            "The archive number often covers only part of a series. Each row below has a full ID list "
            "and numeric profile here or in the appendix. The JSON `profiles` index adds aliases and accession data."
        ),
        table(
            ["Selection", "Basis", "Present", "Rich", "Structured", "Both"],
            (
                [name, g["criterion"], g["count"], g["rich"], g["structured"], g["both"]]
                for name, g in groups.items()
            ),
        ),
        "### Santa Valley calibration set",
        (
            "All six entries in [Medrano & Urton (2018)](https://doi.org/10.1215/00141801-4260638) "
            "are present under the [published KH crosswalk, entry 560](https://www.khipufieldguide.com/guidebook/bibliography/by_article_bibliography.html). "
            "Their Temple Radicati museum numbers in KH order are 6, 1, 5, 3, 2 and 4. "
            "The paper reports 133 color groups. The exported ordinary pendants total "
            f"{sum(profiles[k]['pendant_count'] for k in SANTA)}, so dividing the sequence into sixes would give "
            f"{sum(profiles[k]['pendant_count'] for k in SANTA) // 6} blocks. "
            "See the [KHP-02 benchmark](../data/benchmarks/santa_valley_1670.json) for the exceptional boundaries on KH0326. "
            "In cluster 1006937, ordinal 31 has color RL and no knot row. Ordinal 38 is RB with value 172. Both remain in order. "
            "The database by itself supplies neither a census alignment nor calibration."
        ),
        (
            "**Reading the tables.** P counts ordinary pendants, N those with recorded knots and U distinct positive values. "
            "Sum and Max refer to known pendant readings. Top counts separately classified top cords. "
            "Exact, ±1 and Trees count internal relations or trees across all cord levels. R marks rich and S structured. "
            "A dash denotes a missing reading, unassigned locality or absent flag."
        ),
        profile_table(groups["Santa Valley"], profiles),
        "### Scope of the other archive names",
        "The [archive index, Appendix A, pp. 151–152](https://dash.harvard.edu/server/api/core/bitstreams/4d1a7a66-75ac-404e-b344-92cc8cfe6497/content#page=162) "
        "supports UR060–082 for Puruchuco and 52 recordings for Inkawasi. "
        "The [bibliography, entries 368 and 392](https://www.khipufieldguide.com/guidebook/bibliography/by_article_bibliography.html) "
        "indexes six Puruchuco records here (" + ", ".join(known) + ") and "
        "[CM009](https://www.khipufieldguide.com/catalog/CM009.html), which has no exact alias in this database. "
        "KH0304 falls outside archive 301. KH0404 is La Molina in the same region. "
        "The two historical investigator numbers UR115 and UR126 share KH0351 at Pachacamac.",
        (
            "The 22 Leymebamba records include KH0258 outside archive 100. Its dictionary describes Laguna de los Condores. "
            "KH0087's investigator note cites competing Nazca and Ancón labels for a basket. "
            "Do not assign blank records from that basket to Nazca. Arica custody alone leaves KH0084 and KH0295 unresolved. "
            "KH0295 may be a second part of KH0294 according to its note. Keep Lluta and Mollepampa separate."
        ),
        "## Bundles, lots and grouping evidence",
        (
            f"The SQL archive codes cover {sum(g['count'] for g in coll['archive_dc'].values())} records. "
            "The site ranking groups exact cleaned labels. The summary also lists "
            f"{len(coll['same_site_and_museum'])} repeated site and museum pairs, "
            f"{len(coll['exact_lots']['database'])} repeated database lots and "
            f"{len(coll['exact_lots']['registry'])} repeated registry lots. "
            "A shared place or accession can represent different objects or separate parts of one object. "
            "Primary attachment IDs are preserved as raw leads because their target key is undeclared."
        ),
        table(
            ["Archive codebook group", "Members", "Rich", "Structured", "Both"],
            (
                [name, g["count"], g["rich"], g["structured"], g["both"]]
                for name, g in coll["archive_dc"].items()
            ),
        ),
        "### Selected associations explicit in investigator notes",
        "Each excerpt is checked against `khipu_main.NOTES` for the cited source. Acquisition, wrapping and attachment describe different evidence.",
        table(
            ["Source KH", "Verbatim excerpt", "Members"],
            ([r["note_kh"], r["excerpt"], ", ".join(r["ids"])] for r in coll["documented_associations"]),
        ),
        "### Shared database accessions",
        (
            "Keys use the exact museum and number after stripping outer quotes and spaces. Empty and unnumbered lots are excluded. "
            "The independent registry grouping is in `collections.exact_lots.registry`."
        ),
        table(
            ["Museum", "Number", "Members"],
            ([r["collection"], r["number"], ", ".join(r["ids"])] for r in coll["exact_lots"]["database"]),
        ),
    ]
    appendix = ["## Appendix of archive profiles", "Column definitions appear above the Santa table."]
    for name, g in primary.items():
        appendix.extend([f"### {name} ({g['count']})", profile_table(g, profiles)])
    return sections, appendix


def method_sections(s, schema):
    a, n = s["audit"], s["totals"]
    checks, counts = a["logical_checks"], a["table_rows_verified"]
    colors = schema["color_profile"]

    def frequency(t, col, key):
        return next(r["n"] for r in schema["tables"][t]["domains"][col] if r["code"] == key)

    return [
        "## Reading and auditing the export",
        (
            "The canonical JSON array is ordered by KH. Raw fields use lowercase SQL names and `_row` retains SQLite rowid. "
            "The original khipu metadata is in `main`. Registry and historical names are retained alongside investigator aliases. "
            "Three root arrays contain pendants, top cords and other attachments. `root_order` interleaves them. "
            "Siblings sort by CORD_ORDINAL, then CORD_ID. Cluster order, within-cluster ordinal, investigator numbers, "
            "attachment positions, spacing and original notes remain available. No missing position was interpolated."
        ),
        (
            "Ordinary pendants are level 1 excluding T, TPA, K, M and X. Top roots include level −1, T and TPA. "
            "K, M and X are other attachments. The per-cord classification takes precedence over conflicting group codes. "
            f"Of {n['root_count']:,} roots, {n['top_count']} are tops. The {n['subsidiary_count']:,} subsidiaries "
            f"extend to absolute level {a['max_depth']}. There are {checks['root_ordinal_ties']} tied root positions, "
            f"{checks['primary_parent_mismatch']} root parent discrepancies and {n['detached_count']} "
            "subsidiaries without parents. The latter retain their descendants in `detached`."
        ),
        (
            "Per-cord value is the sum of knot.knot_value_type, including the recorded place contribution. "
            "Never multiply by NUM_TURNS or use knot_cluster.TOTAL_VALUE, which contains only zero or NULL. "
            f"All knots sum to {a['all_knot_value']:,}, of which {a['linked_knot_value']:,} links to cords "
            f"and {a['unlinked_knot_value']:,} remains unlinked. "
            f"{n['numeric_pendant_count']:,} pendants have knot records, including {n['zero_count']} with a coded sum of zero. "
            f"{n['unread_count']:,} have no knot rows and stay null. The observed pendant sum is {n['sum_pendants']:,}. "
            "It can count both subtotals and their terms and has no implied fiscal unit."
        ),
        (
            "The [final twist convention, figs. 11–12](https://www.academia.edu/144275210/Khipus_English_edition_) "
            "informs the S/Z ply field. TWIST and TWIST_ANGLE remain raw. There is no separate spin column. "
            f"Only {a['cords_with_spin']} cord has the explicit spin/ply/attachment shorthand parsed here. "
            "No reverse spin is inferred. R and V mean recto and verso. Unknown codes remain raw. "
            "Knot DIRECTION and AXIS_ORIENTATION are independent. The first Ascher component is primary color. "
            "Ranges retain FULL_COLOR, all components, operators and pigmentation. Hyphen means barber pole and colon means mottled. "
            f"{a['missing_color']:,} cords have no Ascher color row. Five flag-zero colors resolve only to their own primary ID."
        ),
        (
            f"The {counts['ascher_cord_color']:,} Ascher rows contain {colors['distinct_strings']:,} distinct strings, "
            f"including the empty string on {colors['blank_strings']} rows. Across all operator positions, "
            f"{colors['barber_pole']:,} rows use barber pole and {colors['mottled']:,} use mottling. "
            f"DB occurs {colors['absent_from_codebook']['DB']} times across component fields but is absent from the "
            f"{counts['ascher_color_dc']}-entry codebook. Its spelling is preserved without assigning a color description."
        ),
        table(
            ["Field", "First code", "Rows", "Second code", "Rows", "Other or missing"],
            (
                [
                    f"{t}.{col}",
                    left,
                    frequency(t, col, left),
                    right,
                    frequency(t, col, right),
                    counts[t] - frequency(t, col, left) - frequency(t, col, right),
                ]
                for t, col, left, right in [
                    ("primary_cord", "twist", "S", "Z"),
                    ("cord", "twist", "S", "Z"),
                    ("cord", "attachment_type", "R", "V"),
                    ("knot", "direction", "S", "Z"),
                ]
            ),
        ),
        "### Arithmetic rules",
        (
            "For a group or color band, `known_sum` totals recorded values and `sum` requires complete coverage. "
            "Group runs use a local cluster or canuto and stop at non-pendants. "
            "Color bands are contiguous runs of at least two matching ordered FULL_COLOR sequences. "
            "For even groups of length four or more we also compare equal-size halves, inspired by the "
            "[Ascher sum overview](https://www.khipufieldguide.com/notebook/analyses/ascher_sums_overview.html). "
            f"Half balances include {a['half_balance_exact']} exact and {a['half_balance_near']} off by one, counted separately."
        ),
        (
            "Relations compare adjacent groups and bands with their neighbors or edge cords, consecutive whole groups, "
            "contiguous ranges within groups or sibling lists, and parents with all direct subsidiaries. "
            "At least two positive terms are required. The target must exceed each term. "
            "Null and zero-coded readings cannot supply terms or targets. "
            "Delta is target minus term sum. The two near cases are ±1 and signal review only. "
            "No missing or damaged knot is reconstructed. The same target and ordered terms count once across rules."
        ),
        (
            "For example, on KH0323, top cord 3021354 records 15. The preceding six cords 3021348–3021353 sum to 15 "
            "and the following six sum to 16. Both are retained, with deltas 0 and −1. "
            "The neighboring group and color band tests overlap here."
        ),
        table(
            ["Rule (overlapping)", "Exact", "Off by one"],
            ([k, v.get("exact", 0), v.get("near", 0)] for k, v in a["arithmetic_by_kind"].items()),
        ),
        (
            f"Each tree references zero-based relation indexes. It expands one or more terms without reusing any cord. "
            f"There are {a['trees_exact']} wholly exact and {a['trees_with_near']} partly near trees. "
            "The deterministic search chooses one expansion per root, preferring nested explanations, exactness, depth "
            "and leaf count in that order. All local alternatives remain available. A tree's net delta can mask offsetting errors."
        ),
        "### SQLite coverage",
        (
            "The following records have cord rows but no associated knot or Ascher cord-color data. "
            "They remain in the export with unknown values. KH0146 has an LB color on the primary alone. "
            "Its investigator note refers to the description after AS130 on pages 850–851."
        ),
        table(["KH", "Cord rows without readings"], s["cords_without_knot_or_color_data"].items()),
        (
            f"SQLite integrity check passed. Every source field and row, including codebooks and exceptions, was checked on read-back. "
            f"{a['sql_profiles_verified']} independent SQL aggregations agree on pendant counts, recorded counts, positive counts, "
            "positive diversity, sums and maxima. There are no declared foreign keys. "
            "The [schema inventory](../data/processed/okr_schema.json) includes DDL, indexes, column coverage, frequencies and dictionaries."
        ),
        table(
            ["Table", "Rows", "Unlinked", "Columns", "Primary key", "FKs"],
            (
                [
                    t,
                    count,
                    a["unlinked"].get(t, 0),
                    len(schema["tables"][t]["columns"]),
                    ", ".join(c["name"] for c in schema["tables"][t]["columns"] if c["pk"]) or None,
                    len(schema["tables"][t]["foreign_keys"]),
                ]
                for t, count in counts.items()
            ),
        ),
        (
            f"The {sum(a['unlinked'].values()):,} unresolved rows reside in [okr_unlinked.json](../data/processed/okr_unlinked.json). "
            f"All {checks['canutito_khipu_zero']} canutitos use a zero khipu key and are linked through their cord instead. "
            f"Repeated primary rows are retained for {checks['repeated_primary_rows']} primary IDs. "
            f"{checks['knot_count_discrepancy']} knot clusters have a NUM_KNOTS discrepancy. "
            f"{checks['cord_cross_khipu_cluster']:,} cord references lead to another khipu's cluster and "
            f"{checks['cord_missing_cluster_id']:,} lack a matching cluster ID, including zero IDs. "
            "Only local clusters are used. A conflicting root parent can use a cluster explicitly linked to its own primary. "
            "Per-cord flags preserve the conflicts. Treat empty strings, zeros and U codes according to field context."
        ),
    ]


def markdown(s, schema):
    n, audit = s["totals"], s["audit"]
    sites = {r["site"]: r for r in s["sites"]}
    selections, appendix = archive_sections(s)
    ranking = []
    for i, label in enumerate(s["top_20_rich"], 1):
        rich = sites[label]
        structured = sites[s["top_20_structured"][i - 1]]
        ranking.append(
            [
                i,
                label,
                rich["count"],
                rich["rich"],
                rich["structured"],
                rich["both"],
                structured["site"],
                structured["structured"],
                structured["rich"],
            ]
        )
    body = [
        "# Open Khipu Repository · numeric and provenance profile",
        (
            f"**{n['khipus']} database records · {n['cord_count']:,} cords · {n['pendant_count']:,} ordinary pendants.** "
            f"{n['rich']} records pass the richness screen. {n['located_rich']} of those have a usable provenance label. "
            f"{n['structured']} records have a qualifying internal sum and {n['rich_structured']} pass both screens. "
            "Pachacamac leads by number of rich records. Ica leads by number with qualifying sums."
        ),
        (
            "**Scope.** This is a catalogue and arithmetic audit. It makes no new document identifications. "
            "Exact and near sums can occur by chance. No statistical significance is assigned to them. "
            "Any proposed correspondence still requires the Santa replication, geography and period checks, "
            "folio-level transcription, decoy testing, correction for search volume and independent review."
        ),
        f"The [SQL release]({schema['source']}) contains {n['khipus']} of the KH registry's {n['registry_count']} entries. "
        f"The summary inventories the other {len(s['registry_only'])} under `registry_only`, including KH0002–0010 "
        "with their separate AS1-AS9.db. No supplemental readings are mixed into these totals. "
        "Seven metadata-only records were preserved (" + ", ".join(n["no_cords"]) + ").",
        "## Archive priorities for KHP-03 and KHP-04",
        (
            f"These are the leading localities among {len(s['eligible_rich_ids'])} rich records eligible for archive searches. "
            "The [KHP-02 document exclusions](../data/benchmarks/known_published_matches.json) set aside the six Santa records "
            "and Leymebamba KH0242 (UR006), the subject of [Urton's demographic hypothesis](https://doi.org/10.2307/972052). "
            "The search list also omits ambiguous Ica–Pisco ranges and the uncertain Pachacmac spelling. "
            "Verify publication status before claiming novelty. Ties use structured count among eligible records, then label. "
            "The example is the highest-scoring eligible record in each group."
        ),
        table(
            ["Rank", "SQL provenance", "Rich", "Both", "Example", "Investigator"],
            (
                [
                    i,
                    r["site"],
                    r["count"],
                    r["structured"],
                    r["example"],
                    s["profiles"][r["example"]]["investigator_num"],
                ]
                for i, r in enumerate(s["archive_targets"], 1)
            ),
        ),
        (
            f"**Check dates first.** Only {audit['logical_checks']['age_populated']} records have a populated age. "
            "The only named, rich examples with ages are Leymebamba KH0237 (1600–1630) and KH0240 (1600), "
            "as entered in OKR. Verify the dating basis before using the years. "
            "Incahuasi is an [Inka storage context in Cañete](https://doi.org/10.7183/1045-6635.26.4.512). "
            "Investigate survival into the colonial period before comparing any colonial roll. "
            "The search crosswalk also uses [Pachacamac in lower Lurín](https://pachacamac.cultura.pe/sites/default/files/item4/archivos/Plan%20de%20manejo%20del%20santuario%20arqueologico%20de%20Pachacamac%202012.pdf#page=9) "
            "and [Huaquerones in the Rímac basin](https://mnaahp.cultura.pe/sites/default/files/arqueologicas31_2022.pdf#page=327). "
            "These geographic hints imply no colonial jurisdiction. Other valley entries reflect explicit labels or Santa."
        ),
        "## Two rankings of the top 20 provenances",
        (
            "The left ranking sorts by rich count, then structured count. The right reverses those priorities. "
            "Further ties use the intersection and alphabetical label. Zero counts at the end of the right ranking are ties. "
            "Exact labels preserve variants such as the two word orders for Armatambo. Blank, broad, unknown and non-geographic "
            "labels are itemized in the JSON. Archive-only associations are considered separately."
        ),
        table(
            [
                "Rank",
                "By richness",
                "All",
                "Rich",
                "Structured",
                "Both",
                "By structure",
                "Structured",
                "Rich",
            ],
            ranking,
        ),
        (
            "**Rich** requires 12 or more positive pendants, six distinct positives and six readings above one. "
            "Exclude conditions marked Fragmentary and records with at least 60% broken pendant terminations. "
            "Score = positive count squared × log₂(1 + distinct positives) / pendant count. Empty or flagged fragments score zero. "
            "This heuristic rewards both size and coverage. It does not infer a record's function."
        ),
        (
            "**Structured** requires an exact target of at least 10 with three or more positive terms and at least two "
            "distinct term values in a group, band or parent–child rule. Arbitrary local subranges alone do not qualify. "
            f"The wider inventory has {n['exact_sums']:,} exact and {n['near_sums']:,} off-by-one relations "
            f"and {n['tree_count']} nested trees. The cutoffs are descriptive choices."
        ),
        *selections,
        *method_sections(s, schema),
        "## Reproduction",
        (
            "From `projects/inca-khipu`, use Python 3.10+ and Git. Clone the two pinned sources once in a new checkout. "
            "The program opens SQLite read-only and checks the SHA-256 of the database and both crosswalks. "
            "It retains the seven document exclusions in a standalone checkout and adds any further IDs in the "
            "local KHP-02 registry when present. The summary records the effective list in `document_exclusions`."
        ),
        (
            "```sh\n"
            f"git clone {BASE}/open-khipu-repository.git data/raw/open-khipu-repository\n"
            f"git -C data/raw/open-khipu-repository checkout --detach {RELEASE}\n"
            f"git clone {BASE}/renaming.git data/raw/renaming\n"
            f"git -C data/raw/renaming checkout --detach {RENAMING}\n"
            "python3 src/ingest_okr.py\npython3 src/ingest_okr.py --verify\n"
            "python3 -m unittest discover -s tests -p 'test_ingest_okr.py' -v\n```"
        ),
        (
            "The [summary](../data/processed/provenance_summary.json) records input and output checksums. "
            "The full JSON is generated locally. A [gzip copy](../data/processed/khipus_canonical.json.gz) "
            "is verified byte for byte after expansion. To read one khipu at a time use "
            "`iter_canonical(PROCESSED / CANON)` from `src.ingest_okr`. "
            "Use `--inspect` to regenerate the schema by itself."
        ),
        (
            "Sources include the [OKR release](https://doi.org/10.5281/zenodo.18025748) and "
            f"[historical alias crosswalk]({schema['renaming']}). See the [source licenses](../data/processed/okr_licenses.txt). "
            "A KH number identifies a catalogue record. Neither aliases nor multiple readings increase the count."
        ),
        *appendix,
    ]
    return "\n\n".join(body) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--out", type=Path, default=PROCESSED)
    parser.add_argument("--report", type=Path, default=ROOT / "reports" / REPORT)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--inspect", action="store_true", help="Write only the SQL schema profile")
    modes.add_argument("--verify", action="store_true", help="Check all existing outputs without writing")
    args = parser.parse_args()
    with snapshot(args.raw) as (db, current, old):
        schema = describe(db)
        if args.inspect:
            args.out.mkdir(parents=True, exist_ok=True)
            write_json(args.out / SCHEMA, schema)
            print(encode({k: v["rows"] for k, v in schema["tables"].items()}))
            return
        if args.verify:
            verify(db, args.out, args.report, schema, current, old)
        else:
            build(db, args.out, args.report, schema, current, old)


if __name__ == "__main__":
    main()
