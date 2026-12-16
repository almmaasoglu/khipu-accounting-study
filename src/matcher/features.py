"""Extract structure before comparing with any document. Never repair knot readings."""

from __future__ import annotations

import gzip
import json
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cached_property
from itertools import groupby, pairwise

from . import DATA

# Search hints only. See reports/okr_profile.md and the OKR provenance labels.
VALLEYS = {
    "lurín": "lurín pachacamac",
    "cañete": "cañete incahuasi inkawasi",
    "rímac": "rímac huaquerones puruchuco",
    "chachapoyas": "chachapoyas leymebamba leimebamba",
    "santa": "santa corongo",
    "ica": "ica ocucaje callango",
    "nazca": "nasca nazca atarco",
    "lluta": "lluta mollepampa",
    "huaura": "huaura huacho",
    "chancay": "chancay",
    "arica": "arica",
    "pisco": "pisco paracas",
    "lima": "lima",
    "chincha": "chincha",
    "acari": "acari",
    "cuzco": "cuzco cusco",
}


def normalize(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", str(s).casefold()) if not unicodedata.combining(c)
    )


def tags(*places):
    words = set(re.findall(r"[a-z]+", normalize(" ".join(filter(None, places)))))
    # 'Santa' alone is a valley label, but e.g. Santa María is not evidence.
    if not any(
        re.search(r"^(?:valle de |corregimiento de )?santa(?:$| river| valley| /)", normalize(p))
        for p in places
        if p
    ):
        words.discard("santa")
    return frozenset(
        normalize(k) for k, v in VALLEYS.items() if words.intersection(normalize(v).split())
    )


def walk(cords):
    for c in cords:
        yield c
        yield from walk(c["subsidiaries"])


@dataclass(frozen=True)
class Cord:
    id: int
    ordinal: int
    value: int | None
    color: tuple
    family: str | None
    rv: str
    ply: str
    group: str | None
    spacing: float | None
    broken: bool
    subtree: int
    position: int | None
    long_turns_reading: int = 0

    @classmethod
    def read(cls, c):
        return cls(
            c["cord_id"],
            c["cord_ordinal"],
            c["value"],
            tuple(v.strip() for v in c["color_strings"] if v and v.strip()),
            (c["primary_color"] or "").strip() or None,
            c["attachment_type"],
            c["ply"],
            c["group"],
            c["spacing"],
            c["termination"] == "B",
            sum(s["value"] or 0 for s in walk([c])),
            c["cluster_ordinal"],
            sum(
                int(k["num_turns"] or 0) if k["type_code"] == "L" else (k["knot_value_type"] or 0)
                for k in c["knots"]
            ),
        )


@dataclass(frozen=True)
class Tree:
    """A child with no observed children is a leaf. Null readings remain null."""

    name: str
    total: float | None
    children: tuple[Tree, ...] = ()


def order_runs(seq, key):
    return [tuple(g) for k, g in groupby(seq, key) if k]


def detect_period(cords):
    """Vote by support in actual runs, or by excess color recurrence over chance."""
    n = len(cords)
    support = Counter()
    for key in (
        lambda c: c.color,
        lambda c: c.family,
        lambda c: c.group,
        lambda c: c.spacing if c.spacing else None,
    ):
        runs = order_runs(cords, key)
        freq = Counter(map(len, runs))
        for m in range(2, 13):
            if freq[m] >= 2 and m * freq[m] >= 0.32 * n:
                support[m] = max(support[m], m * freq[m] / n)
    colors = [c.color for c in cords]
    freqs = Counter(filter(None, colors))
    if len(freqs) > 1:
        baseline = sum(x * x for x in freqs.values()) / n**2
        for m in range(2, min(12, n // 3) + 1):
            matches = sum(bool(a) and a == b for a, b in zip(colors, colors[m:]))
            quality = (matches / (n - m) - baseline) / (1 - baseline)
            if quality >= 0.55:
                support[m] = max(support[m], 0.9 * quality)
    return max(support, key=lambda x: (support[x], -x), default=None)


def segment(cords, m):
    """Minimum-cost path anchored by cluster/spacing and color transitions.

    A width m row is cheap. Crossing a physical boundary is expensive. A
    singleton or short run can be skipped to regain phase. Prefer a full row
    before a short tail if two paths explain an unbroken run equally well.
    """
    n = len(cords)
    edges = [0]
    for a, b in pairwise(cords):
        physical = (a.group and b.group and a.group != b.group) or a.spacing != b.spacing
        change = a.family and b.family and a.family != b.family
        color = a.color and b.color and a.color != b.color
        edges.append(6 if physical else 3 if change else 2 if color else 0)
    edges.append(0)
    # Maximize captured boundary evidence, penalizing incomplete groups.
    scores, step = [0] * (n + 1), [0] * n
    for i in reversed(range(n)):
        scores[i], step[i] = max(
            (scores[i + w] + edges[i] - (0 if w == m else 2.5 + 0.25 * w), w)
            for w in range(1, min(n - i, m) + 1)
        )
    rows, partial, skips = [], [], []
    i = 0
    while i < n:
        w = step[i]
        run = cords[i : i + w]
        if w == m:
            rows.append(run)
        elif w == 1:
            skips.append(run[0])
        else:
            partial.append(run)
        i += w
    return tuple(rows), tuple(partial), tuple(skips)


@dataclass(frozen=True)
class Band:
    m: int
    rows: tuple
    partial: tuple = ()
    spacers: tuple = ()

    @cached_property
    def columns(self):
        return tuple(sum(c.value or 0 for c in col) for col in zip(*self.rows))

    @cached_property
    def holes(self):
        return tuple(sum(not c.value for c in col) for col in zip(*self.rows))

    @cached_property
    def damaged(self):
        return tuple(sum(c.broken or not c.value for c in col) for col in zip(*self.rows))

    def split(self, field="rv"):
        """Identifier first, unique within-row majority only on unknowns."""
        labels = "VR" if field == "rv" else "SZ"
        counts = Counter()
        for row in self.rows:
            id_value = getattr(row[0], field)
            if id_value not in tuple(labels):
                votes = Counter(getattr(c, field) for c in row)
                a, b = (votes[l] for l in labels)
                id_value = None if a == b else labels[int(b > a)]
            counts[id_value] += 1
        return tuple(counts[k] for k in labels)


@dataclass
class Features:
    ids: tuple
    evidence: tuple
    pendants: tuple
    tops: tuple
    markers: tuple
    clusters: tuple
    bands: tuple
    trees: tuple
    nested: tuple
    provenance: tuple
    prefixes: tuple
    excluded: bool

    @cached_property
    def name(self):
        return "+".join(self.ids)

    @cached_property
    def values(self):
        return tuple(c.value for c in self.pendants)

    @cached_property
    def nonzero(self):
        return tuple(x for x in self.values if x)

    @cached_property
    def mask(self):
        return tuple(c.value is None or c.broken for c in self.pendants)

    @cached_property
    def geo(self):
        return frozenset().union(
            *(tags(p["site"], p["valley"], p["region"]) for p in self.provenance)
        )

    @cached_property
    def partitions(self):
        result = {}
        for attr in ("color", "family", "rv", "ply"):
            groups = defaultdict(list)
            for cord in self.pendants:
                key = getattr(cord, attr)
                if (
                    key
                    and (attr != "rv" or key in ("R", "V"))
                    and (attr != "ply" or key in ("S", "Z"))
                ):
                    groups[key].append(cord.value)
            # Preserve first occurrence order and labels for audit.
            result[attr] = {
                k: (len(v), sum(x or 0 for x in v), v.count(None)) for k, v in groups.items()
            }
        return result

    @cached_property
    def group_sums(self):
        return tuple(sum(c.value or 0 for c in g) for g in self.clusters)


def extract(r, exclusions=()):
    kh = r["kh_number"]
    ordinary = tuple(
        Cord.read(c)
        for c in r["pendants"]
        if c["cord_classification"] == "" and c["cord_level"] == 1
    )
    tops = tuple(map(Cord.read, r["top_cords"]))
    markers = tuple(Cord.read(c) for c in r["other_cords"] if c["cord_classification"] == "M")
    by_id = {c.id: c for c in ordinary}
    groups = tuple(
        tuple(by_id[i] for i in g["cord_ids"] if i in by_id)
        for g in r["arithmetic"]["group_sums"]
        if any(i in by_id for i in g["cord_ids"])
    )
    m = detect_period(ordinary)
    bands = ()
    if m:
        band = Band(m, *segment(ordinary, m))
        if len(band.rows) >= 2:
            bands = (band,)
    values = {
        c["cord_id"]: c["value"]
        for k in ("pendants", "other_cords", "top_cords", "detached")
        for c in walk(r[k])
    }
    relations = r["arithmetic"]["relations"]

    def tree(index, branches=()):
        rel = relations[index]
        expand = {s["root"]: s for s in branches}
        children = tuple(
            tree(expand[c]["relation"], expand[c]["branches"])
            if c in expand
            else Tree(str(c), values[c])
            for c in rel["terms"]
        )
        return Tree(f"{kh}/{rel['target']}/{index}", rel["target_value"], children)

    trees = tuple(tree(i) for i in range(len(relations)))
    nested = tuple(tree(t["relation"], t["branches"]) for t in r["arithmetic"]["sum_trees"])
    prefix = re.match("[A-Za-z]+", r["investigator_num"] or "")
    return Features(
        (kh,),
        ("individual",),
        ordinary,
        tops,
        markers,
        groups,
        bands,
        trees,
        nested,
        (r["provenance"],),
        (prefix[0] if prefix else "?",),
        kh in exclusions,
    )


def bundle(members, evidence):
    def flat(key):
        return tuple(x for f in members for x in getattr(f, key))

    # Do not silently drop members lacking the predominant period.
    bands = flat("bands")
    if len(bands) == len(members) and len({b.m for b in bands}) == 1:
        bands = (
            Band(
                bands[0].m,
                *(
                    tuple(x for b in bands for x in getattr(b, attr))
                    for attr in ("rows", "partial", "spacers")
                ),
            ),
        )
    else:
        bands = ()
    return Features(
        flat("ids"),
        tuple(evidence),
        flat("pendants"),
        flat("tops"),
        flat("markers"),
        flat("clusters"),
        bands,
        flat("trees"),
        flat("nested"),
        flat("provenance"),
        flat("prefixes"),
        any(f.excluded for f in members),
    )


def catalog(data=DATA):
    summary = json.loads((data / "processed/provenance_summary.json").read_text())
    registry = json.loads((data / "benchmarks/known_published_matches.json").read_text())[
        "automated_exclusion_lists"
    ]
    bad = set(registry["okr_data_quality_exclusions_contreras_2026"]["okr_nums"])
    bad.update(summary["totals"]["no_cords"])
    bad.add("KH0146")  # no cord colors or knots
    path = data / "processed/khipus_canonical.json"
    records = {}
    # KHP-01 writes one complete object per line, even in the tracked gzip.
    with path.open() if path.exists() else gzip.open(str(path) + ".gz", "rt") as stream:
        for line in stream:
            if line.lstrip().startswith("{"):
                r = json.loads(line.strip().rstrip(","))
                kh = r["kh_number"]
                if kh not in bad:
                    records[kh] = extract(
                        r, registry["exclude_from_novel_khipu_document_discovery_okr_nums"]
                    )
    groups = defaultdict(list)
    c = summary["collections"]
    for typ, entries in [
        *c["exact_lots"].items(),
        ("association", c["documented_associations"]),
        ("site+museum", c["same_site_and_museum"]),
        ("archive", c["archive_dc"].values()),
    ]:
        for row in entries:
            ids = tuple(sorted(set(row["ids"])))
            if len(ids) > 1 and all(i in records for i in ids):
                groups[ids].append(typ)
    for ids, evidence in groups.items():
        f = bundle([records[i] for i in ids], evidence)
        records[f.name] = f
    return records
