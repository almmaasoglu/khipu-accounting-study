"""KHP-06A. Additional registered families, independent validation and cord audit.

Run from the project root. The baseline uses the unchanged KHP-05 CLI.
A screen is a ranking device. Fixed tests use fresh streams and all positions,
scales and representations, including those filtered before scoring, cost tests.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cached_property
from itertools import chain, permutations
from time import perf_counter

import numpy as np

from . import DATA, PROJECT, census, engines, features, stats, sweep

REPORTS = PROJECT / "reports"
SEED = 6061670
CAP = 100_000
REGIONS = {
    "Chachapoyas": "chachapoyas chachapoya leymebamba leimebamba luya chillaos chillao schjellerup",
    "Ica": "ica yca nazca nasca limanasca paracas pisco acari atarco ocucaje ullujalla ullujaya callango callengo",
    "Lima": "pachacamac pachacama pachacmac lurin lima rimac puruchuco armatambo huaquerones huacho huaura chancay huarochiri andajes cercado canta chuquitanta maranga",
    "Canete": "incahuasi inkawasi canete chincha lunahuana",
    "Lluta": "lluta mollepampa arica tacna tarapaca ilabaya hilavaya",
}
PAPER = {
    "Chucuito": ("chucuito_khipu", "chucuito_1567"),
    "Parinacocha": ("parinacocha",),
    "Angaraes": ("angaraes_huamanga",),
    "Lucanas": ("lucanas_laramatis",),
    "Canta": ("hananpiscas", "huamantanga"),
    "Jauja": ("khp04b_jauja", "mataguaci"),
    "Astuya": ("astuya",),
    "Tulpo": ("tulpo_yamobamba",),
}
FOCUS = ("KH0237", "KH0240", "KH0248+KH0249+KH0251")
SANTA = "+".join(f"KH{i:04}" for i in range(323, 329))


def artifact(label):
    return REPORTS / ("khp06a_" + label + ".json")


def read(label):
    return json.loads(artifact(label).read_text())


def save(label, obj):
    tmp = artifact(label).with_suffix(".tmp")
    with tmp.open("w") as stream:
        json.dump(obj, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        stream.write("\n")
    tmp.replace(artifact(label))


def fingerprint(docs):
    paths = sorted({d.source["path"] for d in docs})
    return {p: hashlib.sha256((DATA / p).read_bytes()).hexdigest() for p in paths}


def regions(*terms):
    words = set(re.findall("[a-z]+", features.normalize(" ".join(filter(None, terms)))))
    return {key for key, hints in REGIONS.items() if words.intersection(hints.split())}


def doc_targets(d):
    path = d.source["path"]
    targets = regions(*d.geo, path, d.source["unit"], d.name, *(v.name for v in d.vectors))
    if re.match(r"miranda_1583_all_peru/(45|46)(/|$)", d.name):
        targets.add("Chachapoyas")
    if "toledo_1575" in path or "toledo_wave" in path:
        targets.add("Lima")  # broad cross-check, never add a tag to geo_match
    for name, stems in PAPER.items():
        if any(s in path for s in stems):
            targets.add(name)
    return targets


def kh_targets(f):
    return regions(*f.geo, *(p["site"] for p in f.provenance))


def rich(v):
    return len(v.values) >= 5 and len({x for x in v.values if x and x > 15}) >= 3


def cords(records):
    """Read direct edges only. Cord IDs in OKR are global."""
    path = DATA / "processed/khipus_canonical.json"
    detail, edges = {}, {}
    with path.open() if path.exists() else gzip.open(str(path) + ".gz", "rt") as stream:
        for line in stream:
            if not line.lstrip().startswith("{"):
                continue
            r = json.loads(line.strip().rstrip(","))
            kh = r["kh_number"]
            if kh not in records:
                continue
            for key in ("pendants", "top_cords", "other_cords", "detached"):
                for c in features.walk(r[key]):
                    i = c["cord_id"]
                    edges[i] = tuple(x["cord_id"] for x in c["subsidiaries"])
                    detail[i] = dict(
                        khipu=kh,
                        **{
                            k: c[k]
                            for k in (
                                "cord_id",
                                "cord_ordinal",
                                "cord_level",
                                "cord_classification",
                                "group",
                                "value",
                                "color_strings",
                                "primary_color",
                                "ply",
                                "attachment_type",
                                "termination",
                                "spacing",
                            )
                        },
                    )
    return detail, edges


@dataclass(frozen=True)
class Account:
    kh: str
    name: str
    values: tuple
    ids: tuple

    @cached_property
    def positives(self):
        return sum(bool(x) for x in self.values)


def plain(f, name, group):
    return Account(f.name, name, tuple(c.value for c in group), tuple((c.id,) for c in group))


def classic(f):
    for mode, v in engines.vectors(f):
        if mode == "A" and v.name == "color/sum":
            continue  # same representation also emitted in D
        if v.name in ("pendants", "tops"):
            groups = [(c,) for c in getattr(f, v.name)]
        elif v.name == "clusters":
            groups = f.clusters
        elif v.name == "blocks":
            groups = f.bands[0].rows
        elif mode == "E":
            groups = list(zip(*f.bands[0].rows))
            if v.name.startswith("blocks+"):
                groups.insert(0, tuple(g[0] for g in f.bands[0].rows))
        else:
            attr = v.name.split("/")[0]
            bucket = defaultdict(list)
            for c in f.pendants:
                bucket[getattr(c, attr)].append(c)
            groups = [bucket[k] for k in v.labels]
        yield Account(f.name, v.name, v.values, tuple(tuple(c.id for c in g) for g in groups))


def sections(f):
    """Whole physical clusters, adjacent unions, and runs between explicit breaks.
    No partition across a bundle seam. Keep holes in the cluster representation.
    """
    if len(f.ids) != 1:
        return
    p = f.pendants
    seen = {tuple(c.id for c in p)}
    ix = {c.id: i for i, c in enumerate(p)}

    def segment(kind, a, b):
        ids = tuple(c.id for c in p[a:b])
        if len(ids) >= 3 and ids not in seen:
            seen.add(ids)
            yield plain(f, f"{kind}/{a}/{b}", p[a:b])

    for i, group in enumerate(f.clusters):
        a = ix[group[0].id]
        b = a
        for g in f.clusters[i : i + 3]:
            if ix[g[0].id] != b:
                break
            b = ix[g[-1].id] + 1
            yield from segment("cluster", a, b)
    gaps = [c.spacing for c in p if c.spacing and c.spacing > 0]
    spike = 2.5 * float(np.median(gaps)) if gaps else math.inf
    for skip_blank in (False, True):
        start = 0
        for i, c in enumerate(p):
            if (i and c.ordinal > p[i - 1].ordinal + 1) or (c.spacing or 0) > spike:
                yield from segment("spacing", start, i)
                start = i
            if skip_blank and not c.value and not c.broken:
                yield from segment("spacer", start, i)
                start = i + 1
        yield from segment("spacer" if skip_blank else "spacing", start, len(p))


def daughters(f, detail, edges):
    """Immediate child values and their additive alternatives. No grandchildren."""

    def total(ids):
        x = [detail[i]["value"] for i in ids if detail[i]["value"] is not None]
        return sum(x) if x else None

    ps = f.pendants
    if not any(edges[c.id] for c in ps):
        return
    stream = tuple((i,) for c in ps for i in edges[c.id])
    yield Account(f.name, "subs", tuple(total(g) for g in stream), stream)
    for add in (True, False):
        prefix = "inclusive" if add else "subs_only"

        def group(c, add=add):
            return ((c.id,) if add else ()) + edges[c.id]

        for kind, groups in (("pendants", [(c,) for c in ps]), ("clusters", f.clusters)):
            ids = tuple(tuple(chain.from_iterable(map(group, g))) for g in groups)
            yield Account(f.name, prefix + "/" + kind, tuple(total(g) for g in ids), ids)


class Corpus:
    def __init__(self):
        self.docs = {d.name: d for d in census.load()}
        self.records = features.catalog()
        self.detail, self.edges = cords(self.records)
        self.dt = {d.name: doc_targets(d) for d in self.docs.values()}
        self.kt = {k: kh_targets(f) for k, f in self.records.items()}
        self.by_class = defaultdict(list)
        self.accounts = {}
        for f in self.records.values():
            for kind, alternatives in (
                ("whole", classic(f)),
                ("section", sections(f)),
                ("subs", daughters(f, self.detail, self.edges)),
            ):
                for a in alternatives:
                    assert len(a.ids) == len(a.values)
                    self.accounts[a.kh, a.name] = a
                    if a.positives >= 3:
                        self.by_class[kind].append(a)
        self.vectors = [(d, v) for d in self.docs.values() for v in d.vectors]
        self.hashes = fingerprint(self.docs.values())

    def tags(self, kh, d):
        t = self.dt[d]
        return (self.kt[kh] & t) | (t & PAPER.keys())

    def account(self, r):
        name = r["left"]
        if name.startswith("window/"):
            _, kind, start, stop = name.split("/")
            a = self.accounts[r["khipu"], kind]
            s = slice(int(start), int(stop))
            return Account(a.kh, name, a.values[s], a.ids[s])
        return self.accounts[r["khipu"], name]


def scale_values(v, scale):
    return tuple(x * scale if x is not None else None for x in v.values)


def hit_mask(index, values, n):
    counts = [-1] + [0] * n
    for x in values:
        if not x:
            continue
        hits = index.near(x)
        for k in range(n, 0, -1):
            counts[k] |= counts[k - 1] & hits
    return counts[n]


def screened(c, a, d, v, scale, variant, rng, position=False):
    y = scale_values(v, scale)
    if position:
        w = engines.weights(a.values, y).diagonal()
        pairs = tuple((int(i), int(i)) for i in np.flatnonzero(w))
        alignment = engines.Alignment(float(w.sum()), pairs, "position")
        need = max(3, math.ceil(0.6 * sum(map(bool, y))))
    else:
        alignment = engines.vector(a.values, y)
        need = max(3, math.ceil(0.8 * sum(map(bool, y))))
    pairs = alignment.pairs
    if len(pairs) < need:
        return
    distinct = {v.values[j] for i, j in pairs if a.values[i] > 1 and v.values[j] > 1}
    if len(distinct) < 3 or (len(distinct) < 5 and max(distinct) <= 15):
        return
    if variant.startswith("2b") and rich(v) and sum(x > 15 for x in distinct) < 2:
        return
    p, draws = sweep.fast_vector_null(a.values, v, scale, alignment.score, CAP, rng, True, position)
    return {
        "khipu": a.kh,
        "document": d.name,
        "mode": "A",
        "left": a.name,
        "right": v.name,
        "variant": variant,
        "scale": scale,
        "p_numeric": p,
        "draws": draws,
        "score": alignment.score,
        "structured": len(distinct) >= 6,
        "method": alignment.method,
        "pairs": pairs,
        "geo_match": bool(c.records[a.kh].geo & d.geo) if c.records[a.kh].geo and d.geo else None,
    }


def aligned_scan(c, kind, scale, vector_set, variant, rng):
    accounts = c.by_class[kind]
    index = sweep.Index((a, census.Vector(a.name, a.values)) for a in accounts)
    for d, v in vector_set:
        vals = scale_values(v, scale)
        n = sum(map(bool, vals))
        need = max(3, math.ceil(0.8 * n))
        dist = {x for x in v.values if x and x > 1}
        if len(dist) < 3 or (max(dist) <= 15 and len(dist) < 5):
            continue
        mask = hit_mask(index, vals, need)
        mask &= hit_mask(index, [x * scale for x in dist], 3)
        if rich(v) and variant.startswith("2b"):
            mask &= hit_mask(index, [x * scale for x in dist if x > 15], 2)
        while mask:
            bit = mask & -mask
            a = accounts[bit.bit_length() - 1]
            mask ^= bit
            # Enforce the length ratio only for whole-account encodings.
            # Sections are tested regardless of parent (or section) length.
            if a.positives < need or (kind != "section" and a.positives > 2 * n):
                continue
            row = screened(c, a, d, v, scale, variant, rng)
            if row:
                yield row


def windows(c, kind, grid, regional, rng):
    """Scan all in-bounds offsets, including starts inside a cluster.

    Accumulate near hits by parallel shifts. Block-boundary checks prevent
    splicing two objects. Grid includes every eligible offset, even blanks.
    """
    accounts = [
        a
        for (k, name), a in c.accounts.items()
        if name == kind and "+" not in k and len(a.values) >= 3
    ]
    starts = np.cumsum([0] + [len(a.values) for a in accounts])
    x = np.nan_to_num(np.array([v for a in accounts for v in a.values], float))
    owner = np.repeat(np.arange(len(accounts)), np.diff(starts))
    room = starts[owner + 1] - np.arange(len(x))
    targets = {
        key: np.array([key in c.kt[a.kh] or key in PAPER for a in accounts])[owner]
        for key in (*REGIONS, *PAPER)
    }
    for d, v in c.vectors:
        focus = c.dt[d.name]
        n = len(v.values)
        if n < 3 or not focus:
            continue
        eligible = np.zeros(len(x), bool)
        for key in sorted(focus):
            ok = targets[key] & (room >= n)
            regional[key] += int(ok.sum())
            eligible |= ok
        variant = "2c/" + kind
        grid[variant] += int(eligible.sum())
        dist = {t for t in v.values if t and t > 1}
        if len(dist) < 3 or (max(dist) <= 15 and len(dist) < 5):
            continue
        near = np.zeros(len(x), np.int32)
        for j, t in enumerate(v.values):
            if t:
                near[: len(x) - j] += abs(x[j:] - t) <= max(2, 0.03 * t)
        for i in np.flatnonzero(
            eligible & (near >= max(3, math.ceil(0.6 * sum(map(bool, v.values)))))
        ):
            base = accounts[owner[i]]
            off = int(i - starts[owner[i]])
            sl = slice(off, off + n)
            a = Account(base.kh, f"window/{kind}/{off}/{off + n}", base.values[sl], base.ids[sl])
            row = screened(c, a, d, v, 1, variant, rng, True)
            if row:
                yield row


def screen(c, stage, shard=0, workers=1):
    grid, regional, times = Counter(), Counter(), {}
    if workers > 1:
        if stage == "c":
            raise ValueError("the offset scan is already vectorized")
        for key in c.by_class:
            c.by_class[key] = c.by_class[key][shard::workers]
    rich_set = [
        (d, v)
        for d, v in c.vectors
        if rich(v) or "retasa_1632" in d.name or "angaraes_huamanga" in d.name
    ]
    third = [(d, v) for d, v in rich_set if "angaraes_huamanga" in d.name]
    rows = []
    jobs = []
    if stage == "a":
        jobs.append(("section", 1, c.vectors))
    if stage == "b":
        for kind in ("whole", "subs", "section"):
            if kind == "subs":
                jobs.append((kind, 1, rich_set))
            jobs.extend((kind, m, rich_set) for m in (0.5, 2))
            jobs.extend((kind, m, third) for m in (1 / 3, 3))
    if stage == "c":
        jobs.extend((kind, 1, []) for kind in ("pendants", "clusters"))
    for j, (kind, scale, inputs) in enumerate(jobs):
        rng = np.random.default_rng([SEED, ord(stage), j, shard])
        name = f"2{stage}/{kind}"
        beg = perf_counter()
        if stage == "c":
            new = list(windows(c, kind, grid, regional, rng))
        else:
            name += "/" + str(scale)
            grid[name] = len(inputs) * len(c.by_class[kind])
            new = list(aligned_scan(c, kind, scale, inputs, name, rng))
        times[name] = round(perf_counter() - beg, 3)
        print(
            name,
            grid[name],
            len(new),
            times[name],
            min((r["p_numeric"] for r in new), default=None),
            flush=True,
        )
        rows.extend(new)
    rows.sort(key=lambda r: (r["p_numeric"], -r["score"]))
    suffix = f"_{shard}_{workers}" if workers > 1 else ""
    save(
        "screen_2" + stage + suffix,
        {
            "grid": grid,
            "targets": regional,
            "seconds": times,
            "seed": SEED,
            "cap": CAP,
            "hashes": c.hashes,
            "documents": len(c.docs),
            "results": rows,
        },
    )


def combine(stage, workers):
    dest = "screen_2" + stage
    counts, times, rows = Counter(), Counter(), []
    for j in range(workers):
        part = read(f"{dest}_{j}_{workers}")
        if j == 0:
            hashes = part["hashes"]
        assert part["hashes"] == hashes
        counts.update(part["grid"])
        times.update(part["seconds"])
        rows.extend(part.pop("results"))
    rows.sort(key=raw_key)
    save(dest, dict(part, results=rows, grid=counts, seconds=times, workers=workers))


# Pre-specified panels for an order-only sensitivity test. Restrict panel labels,
# not the wider screen, to avoid calling e.g. Calca 1644 "Astuya maize".
PANELS = {
    "Schjellerup": ("Chachapoyas", "schjellerup|espinoza_1967"),
    "Miranda": ("Chachapoyas", "miranda_1583_all_peru/(45|46)(/|$)|1583_.*miranda"),
    "Chachapoyas 1549": ("Chachapoyas", "chachapoyas_1549"),
    "Chachapoyas Vazquez": (
        "Chachapoyas",
        "vazquez.*leyme|chachapoyas_.*vazquez|leymebamba_.*vazquez",
    ),
    "Ica Vazquez": ("Ica", "ica_pisco_nazca_.*vazquez|vazquez.*valle_ica"),
    "Nasca Acari Gasca": ("Ica", "nazca_caxamalca|acari_yungas"),
    "Nasca 1632": ("Ica", "nazca_1632_|retasa_1632/0 "),
    "Hanan Ica 1618": ("Ica", "hanan_ica_1618|retasa_1632/1 "),
    "Lima Vazquez": (
        "Lima",
        "vazquez.*(cercado|chancay)|(?:lima_cercado|huarochiri|chancay).*vazquez",
    ),
    "Lima Andajes Gasca": ("Lima", "lima_valle_tasa|andajes_huaura"),
    "Lima Toledo": ("Lima", "toledo_1575|toledo_wave"),
    "Canete Chincha": ("Canete", "canete|chincha_encomienda"),
    "Arica Lluta": ("Lluta", "arica|lluta|tacna|ilabaya|tarapaca"),
    "Chucuito 1567": (None, "chucuito_khipu|chucuito_1567"),
    "Parinacocha": (None, "parinacocha_1545|parinacocha_khipu"),
    "Angaraes": (None, "angaraes_huamanga"),
    "Lucanas": (None, "lucanas_laramatis"),
    "Canta 1593": (None, "hananpiscas"),
    "Jauja 1570": (None, "khp04b_jauja"),
    "Astuya maize": (None, "astuya_8yr"),
    "Tulpo Yamobamba": (None, "tulpo_yamobamba"),
}


def ordered_panels(c):
    """Allow arbitrarily long gaps on each artifact, including entire bundles.
    Draws permute the actual observed document multiset. The raw LCS maximum
    per panel gets a test. All unselected cells are assigned p=1.
    """
    tic = perf_counter()
    left = [a for a in c.by_class["whole"] if a.name in ("pendants", "clusters", "tops")]
    index = sweep.Index((a, census.Vector(a.name, a.values)) for a in left)
    by_zone = {
        key: sum(1 << j for j, a in enumerate(left) if key is None or key in c.kt[a.kh])
        for key in (*REGIONS, None)
    }
    focus = {
        k: sum(1 << j for j, a in enumerate(left) if a.kh == k)
        for k, f in c.records.items()
        if "Chachapoyas" in c.kt[k]
    }
    best, counts, grid = {}, Counter(), 0
    for d, v in c.vectors:
        if sum(map(bool, v.values)) < 3:
            continue
        label = f"{d.name} {v.name} {d.source['path']}".lower()
        selectors = {
            k: by_zone[z] for k, (z, pattern) in PANELS.items() if re.search(pattern, label)
        }
        if "Chachapoyas" in c.dt[d.name]:
            selectors.update(focus)
        union = 0
        for key, mask in selectors.items():
            counts[key] += mask.bit_count()
            union |= mask
        grid += union.bit_count()
        if not union:
            continue
        hits = union & hit_mask(index, v.values, 2)
        while hits:
            bit = hits & -hits
            hits ^= bit
            a = left[bit.bit_length() - 1]
            obs = engines.vector(a.values, v.values, method="ordered")
            distinct = {v.values[j] for i, j in obs.pairs if v.values[j] > 1 and a.values[i] > 1}
            if len(distinct) < 2:
                continue
            for key, mask in selectors.items():
                if mask & bit and (key not in best or obs.score > best[key][0].score):
                    best[key] = (obs, a, d, v, len(distinct))
    print("order comparisons", grid, counts, perf_counter() - tic, flush=True)
    tested = {}
    for key, (obs, a, d, v, k) in sorted(best.items()):
        cell = a.kh, a.name, d.name, v.name
        if cell in tested:
            tested[cell]["panels"].append(key)
            continue
        n = 200_000
        rng = np.random.default_rng([SEED, 404, len(tested)])
        score, num, hits, p = order_test(a.values, v.values, n, rng)
        assert np.isclose(score, obs.score) and num == len(obs.pairs)
        tested[cell] = {
            "khipu": a.kh,
            "document": d.name,
            "mode": "A",
            "left": a.name,
            "right": v.name,
            "variant": "2c/order",
            "scale": 1,
            "p_numeric": p,
            "draws": n,
            "score": score,
            "structured": k >= 6,
            "method": "ordered",
            "pairs": obs.pairs,
            "panels": [key],
            "exceedances": hits,
            "geo_match": bool(c.records[a.kh].geo & d.geo)
            if c.records[a.kh].geo and d.geo
            else None,
        }
        print(key, cell, num, hits, p, round(perf_counter() - tic, 2), flush=True)
    save(
        "screen_order",
        {
            "grid": {"2c/order": grid},
            "targets": counts,
            "seconds": {"2c/order": perf_counter() - tic},
            "hashes": c.hashes,
            "seed": SEED,
            "documents": len(c.docs),
            "results": list(tested.values()),
        },
    )


def raw_key(r):
    return (
        r["p_numeric"],
        -r["score"],
        r["khipu"],
        r["document"],
        r["left"],
        r["right"],
        r.get("variant", ""),
    )


def tested_grid(c):
    """Count even discarded cells. Only keep screen leaders in memory beyond here."""
    grid, times, targets, emitted, top = {}, {}, {}, Counter(), []
    base = read("screen_base")
    if len(c.docs) != base["documents"]:
        raise ValueError("input snapshot changed")
    for mode, n in base["grid"].items():
        grid["1/" + mode] = n
        times["1/" + mode] = base["seconds"][mode]
    for r in base["results"]:
        r.update(variant="1/" + r["mode"], scale=1)
    summary = {}
    # The material-preserving order panels have a conditional permutation
    # null and already use a fixed budget. Count them in the final correction,
    # but do not compete for slots in the table-resampling shortlist.
    for key in ("base", "2a", "2b", "2c"):
        data = base if key == "base" else read("screen_" + key)
        if key != "base":
            assert data["hashes"] == c.hashes and data["documents"] == len(c.docs)
            grid.update(data["grid"])
            times.update(data["seconds"])
            if data["targets"]:
                targets[key] = data["targets"]
        rows = data.pop("results")
        rows.sort(key=raw_key)
        groups = defaultdict(list)
        geo = 0
        for r in rows:
            groups[r["variant"]].append(r)
            if r["geo_match"]:
                geo += 1
        for variant in data["grid"]:
            variant = "1/" + variant if key == "base" else variant
            g = groups[variant]
            emitted[variant] = len(g)
            if not g:
                continue
            q, bon = stats.adjust([r["p_numeric"] for r in g], grid[variant])
            summary[variant] = {
                "raw": g[0]["p_numeric"],
                "q": float(q.min()),
                "bonferroni": float(bon.min()),
                "geo": sum(x["geo_match"] is True for x in g),
            }
        # The union of these local lists contains every global top 30, plus
        # top geographically coherent, richer, panel and encoding-specific tests.
        seen = Counter()
        for rank, r in enumerate(rows, 1):
            flags = c.tags(r["khipu"], r["document"])
            tags = ["raw", r["variant"]]
            if r["geo_match"]:
                tags.append("geo")
            if r["structured"]:
                tags.append("structure")
            if r["geo_match"] and r["structured"]:
                tags.append("geo_structure")
            tags.extend(flags)
            if "Chachapoyas" in flags and r["khipu"] in FOCUS:
                tags.append(r["khipu"])
            seen.update(tags)
            keep = rank <= 60 or any(
                seen[t] <= (20 if t in ("geo", "structure", "geo_structure") else 2) for t in tags
            )
            if keep:
                top.append(r)
        print(key, len(rows), geo, flush=True)
        del rows, groups
    return {
        "grid": grid,
        "seconds": times,
        "targets": targets,
        "emitted": emitted,
        "screen_minima": summary,
    }, sorted(top, key=raw_key)


def select(c, top):
    out = []
    seen = Counter()
    for rank, r in enumerate(top, 1):
        variant = r["variant"]
        keys = c.tags(r["khipu"], r["document"])
        categories = {variant}
        if r["geo_match"]:
            categories.add("geo")
        if r["structured"]:
            categories.add("structure")
        if r["geo_match"] and r["structured"]:
            categories.add("geo_structure")
        categories.update(keys)
        if "Chachapoyas" in keys and r["khipu"] in FOCUS:
            categories.add(r["khipu"])
        seen.update(categories)
        reasons = sorted(
            t
            for t in categories
            if seen[t] <= {"geo": 12, "structure": 5, "geo_structure": 5}.get(t, 1)
        )
        if rank <= 30:
            reasons.insert(0, "raw")
        if not reasons:
            continue
        row = dict(r, selected_for=reasons, raw_rank=rank if rank <= 30 else None)
        row["screen_p"] = row.pop("p_numeric")
        row["screen_draws"] = row.pop("draws")
        # A fixed second stage, separate from the seed and stopping time of pass one.
        row["budget"] = (
            5_000_000 if rank <= 10 else (2_000_000 if rank <= 30 or "geo" in reasons else 200_000)
        )
        row["seed"] = [SEED, 808, len(out)]
        out.append(row)
    return out


def vector_for(d, r):
    return next(v for v in d.vectors if v.name == r["right"])


def trees_for(c, r):
    f, d = c.records[r["khipu"]], c.docs[r["document"]]
    right = next(t for t in d.trees if t.name == r["right"])
    pool = (*f.trees, *f.nested) if len(f.ids) == 1 else sweep.bundle_trees(f, c.records)
    for left in pool:
        if left.name == r["left"]:
            obs = engines.hierarchy(left, right)
            if math.isclose(obs.score, r["score"]) and list(map(list, obs.pairs)) == r["pairs"]:
                return left, right
    raise ValueError("tree lost on replay")


def verify(c, r):
    seed, n = r["seed"], r["budget"]
    rng = np.random.default_rng(seed)
    f, d = c.records[r["khipu"]], c.docs[r["document"]]
    if r["mode"] == "B":
        a = next(a for a in engines.accounts(f) if a.kind == r["left"])
        roll = d.rolls[int(r["right"].split("/")[0])]
        null = stats.b_null(a, roll, n, rng)
        assert np.isclose(null.score, r["score"])
        return null.p_numeric
    if r["mode"] == "C":
        left, right = trees_for(c, r)
        return sweep.fast_tree_null(left, right, r["score"], n, rng)[0]
    a, v = c.account(r), vector_for(d, r)
    y = scale_values(v, r["scale"])
    diagonal = r["method"] == "position"
    raw = engines.weights(a.values, y).trace() if diagonal else engines.vector(a.values, y).score
    assert np.isclose(raw, r["score"])
    return sweep.fast_vector_null(a.values, v, r["scale"], raw, n, rng, fixed_position=diagonal)[0]


def check_plan(c):
    meta, raw = tested_grid(c)
    selected = select(c, raw)
    meta.update(
        objects=len(c.records),
        individuals=sum(len(f.ids) == 1 for f in c.records.values()),
        hashes=c.hashes,
        documents=len(c.docs),
        vectors=len(c.vectors),
        rich=sum(rich(v) for d, v in c.vectors),
        archive_vectors=sum("/vectors/" in d.name for d, v in c.vectors),
        representations={k: len(v) for k, v in c.by_class.items()},
    )
    save("plan", {"metadata": meta, "rows": selected})
    for r in selected:
        print(
            r["raw_rank"],
            r["variant"],
            r["khipu"][:16],
            r["document"],
            r["right"][:22],
            round(r["score"], 2),
            r["screen_p"],
            r["budget"],
            r["geo_match"],
        )


def fixed(c):
    """Independent seeds are a property of the plan. Resume only identical cells."""
    plan = read("plan")
    assert plan["metadata"]["hashes"] == c.hashes
    dest = "draws_0_1"
    out = read(dest) if artifact(dest).exists() else {}
    for i, r in enumerate(plan["rows"]):
        job = hashlib.sha256(
            json.dumps(
                [
                    r[k]
                    for k in (
                        "seed",
                        "budget",
                        "khipu",
                        "document",
                        "variant",
                        "left",
                        "right",
                        "score",
                    )
                ]
            ).encode()
        ).hexdigest()
        if str(i) in out and out[str(i)].get("job") == job:
            continue
        tic = perf_counter()
        p = verify(c, r)
        hits = round(p * (r["budget"] + 1)) - 1
        assert p == stats.empirical(hits, r["budget"])
        out[str(i)] = {
            "p_numeric": p,
            "draws": r["budget"],
            "exceedances": hits,
            "seconds": perf_counter() - tic,
            "seed": r["seed"],
            "job": job,
        }
        save(dest, out)
        print(
            i, r["variant"], r["khipu"][:15], hits, p, round(out[str(i)]["seconds"], 2), flush=True
        )


def heaped(v, b, rng):
    """Stress test the octave null. Preserve ties and terminal digit.
    Multiples of 50 and 100 stay on their respective grids. Small readings
    can consequently be fixed. Different original amounts can coalesce.
    """

    def panel(cells):
        x = np.asarray(cells, float)
        uniq, ix = np.unique(x[x > 0], return_inverse=True)
        grid = np.where(uniq % 100 == 0, 100, np.where(uniq % 50 == 0, 50, 10))
        lo = 2.0 ** np.floor(np.log2(uniq))
        begin = np.ceil((lo - uniq) / grid).astype(int)
        end = np.ceil((2 * lo - uniq) / grid).astype(int)
        choices = rng.integers(begin, end, (b, len(uniq)))
        draws = np.floor(uniq) + grid * choices + (uniq % 1)
        out = np.broadcast_to(x, (b, len(x))).copy()
        out[:, x > 0] = rng.permuted(draws[:, ix], axis=1)
        return out

    j = v.derived_total
    if j is None:
        return panel(v.values)
    prefix = panel(v.values[:j])
    return np.column_stack((prefix, prefix.sum(1), panel(v.values[j + 1 :])))


def same_size_peers(c, r, a, v):
    """Real table sensitivity. Exclude the source file and exact positive copies.
    Condition on positive count and log size. Empty reference sets remain null.
    """
    observed = tuple(x for x in v.values if x)
    source = c.docs[r["document"]].source["path"]
    seen = set()
    hits = 0
    position = r["method"] == "position"
    for other, w in c.vectors:
        if other.source["path"] == source:
            continue
        vals = tuple(x for x in w.values if x)
        if len(vals) != len(observed) or vals == observed or vals in seen:
            continue
        if not 0.5 * sum(observed) <= sum(vals) <= 2 * sum(observed):
            continue
        if position and len(w.values) != len(v.values):
            continue
        seen.add(vals)
        y = scale_values(w, r["scale"])
        if position:
            score = engines.weights(a.values, y).trace()
        else:
            score = engines.vector(a.values, y).score
        hits += int(score >= r["score"] - 1e-10)
    return {
        "other_tables": len(seen),
        "at_least_as_high": hits,
        "tail": stats.empirical(hits, len(seen)) if seen else None,
    }


def stress(c, r):
    a = c.account(r)
    v = vector_for(c.docs[r["document"]], r)
    n = 100_000
    rng = np.random.default_rng(r["seed"] + [23])
    p, _ = sweep.fast_vector_null(
        a.values,
        v,
        r["scale"],
        r["score"],
        n,
        rng,
        fixed_position=r["method"] == "position",
        sampler=heaped,
    )
    return {
        "draws": n,
        "exceedances": round(p * (n + 1)) - 1,
        "p_heaped": p,
        "real_peers": same_size_peers(c, r, a, v),
    }


def traces(c, r):
    """Components, including unknowns and noncontributing slots. No imputation."""
    d = c.docs[r["document"]]
    if r["mode"] == "B":
        f = c.records[r["khipu"]]
        groups = f.clusters if r["left"] == "cluster" else f.bands[0].rows
        return {
            "cord_ids": [[x.id for x in g] for g in groups],
            "physical_values": [[x.value for x in g] for g in groups],
            "document_values": r["parts"],
            "matched": [],
        }
    if r["mode"] == "C":
        a, t = trees_for(c, r)
        groups = [
            (int(u.name.split("/")[1]) if "/" in u.name else int(u.name),)
            if not u.name.startswith("KH") or "/" in u.name
            else tuple(x.id for x in c.records[u.name].pendants)
            for u in a.children
        ]
        x = [u.total for u in a.children]
        v = census.Vector(
            t.name, tuple(u.total for u in t.children), tuple(u.name for u in t.children)
        )
    else:
        a = c.account(r)
        groups, x = a.ids, a.values
        v = vector_for(d, r)
    y = scale_values(v, r["scale"])
    matches = [
        {
            "physical_index": i,
            "document_index": j,
            "cord_ids": groups[i],
            "value": x[i],
            "original": v.values[j],
            "scaled": y[j],
            "field": v.labels[j] if v.labels else j,
            "residual": x[i] - y[j],
        }
        for i, j in r["pairs"]
    ]
    return {
        "physical_values": x,
        "cord_ids": groups,
        "document_values": v.values,
        "document_labels": v.labels,
        "derived_total_index": v.derived_total,
        "matched": matches,
    }


def source_rows(d, r, trace):
    raw = json.loads((DATA / d.source["path"]).read_text())
    if isinstance(raw, list):
        raw = next(x for x in raw if x.get("visita_id") == d.name.split("/")[0])
    idx = d.source["index"]
    out = {}
    if "/vectors/" in d.name:
        vector = raw["vectors"][int(idx)]
        for m in trace["matched"]:
            j = m["document_index"]
            out[j] = vector["values"][j]
    else:
        node = {"sub_units": raw.get("units", [])}
        for part in str(idx).strip("/").split("/"):
            if part:
                node = node["sub_units"][int(part)]
        if r["right"].startswith("children/"):
            kids = census.children(node)
            for m in trace["matched"]:
                j = m["document_index"]
                out[j] = {
                    k: kids[j][k]
                    for k in (
                        "name",
                        "primary_year",
                        "archival_source",
                        "folio",
                        "source_lines",
                        "source_folio",
                        "source_page",
                        "pdf_page",
                        "source_quote",
                        "transcription",
                        "arith_status",
                    )
                    if k in kids[j]
                }
                for obs in kids[j].get("sub_units") or ():
                    if (
                        obs.get("category") == "census_observation"
                        and obs.get("year") == kids[j].get("primary_year")
                        and obs.get("pdf_page") is not None
                    ):
                        out[j]["observation_pdf_page"] = obs["pdf_page"]
                        break
    return out


def majority(c, ids, key):
    vals = [c.detail[i][key] for i in ids]
    if key == "color_strings":
        vals = [tuple(t.strip() for t in tags if t and t.strip()) for tags in vals]
    elif key == "ply":
        vals = [t for t in vals if t in ("S", "Z")]
    elif key == "attachment_type":
        vals = [t for t in vals if t in ("R", "V")]
    bins = Counter(t for t in vals if t)
    if bins:
        label, n = bins.most_common(1)[0]
        if n > len(ids) / 2:
            return str(label)
    return None


def concordance(values, roles, rng):
    """Role concordance when explicit document units repeat. Otherwise test
    adjacent runs in document order as a weaker diagnostic, never as a role.
    """
    is_role = roles is not None
    if is_role:
        keep = [i for i, t in enumerate(values) if t and roles[i]]
        pairs = [
            (i, j) for i in range(len(keep)) for j in range(i) if roles[keep[i]] == roles[keep[j]]
        ]
        varied = len({roles[i] for i in keep}) >= 2
    else:
        keep = [i for i, t in enumerate(values) if t]
        pairs = [(i, i - 1) for i in range(1, len(keep))]
        varied = True
    labels = [values[i] for i in keep]
    if len(keep) < 4 or len(set(labels)) < 2 or not varied or len(pairs) < 2:
        return {"usable": len(keep), "reason": "insufficient replicated labels or cord variation"}
    z = np.unique(labels, return_inverse=True)[1]
    u, v = np.array(pairs).T
    obs = int((z[u] == z[v]).sum())
    n = 99_999
    hits = 0
    for b in stats.batches(n):
        perms = rng.permuted(np.broadcast_to(z, (b, len(z))), axis=1)
        hits += int(((perms[:, u] == perms[:, v]).sum(1) >= obs).sum())
    return {
        "usable": len(keep),
        "same": obs,
        "pairs": len(pairs),
        "draws": n,
        "exceedances": hits,
        "p": stats.empirical(hits, n),
    }


def inspect(c, r):
    rows = sorted(r["matched"], key=lambda m: m["document_index"])
    # Do not infer e.g. a social division from parity or from the numeric match.
    # Anchored unit suffixes are independent of knot amounts.
    unit = re.compile(r"_(pesos|cestos|cargas|zurrones|fanegas|piezas|pares|unidades|arrobas)$")
    roles = [m[1] if (m := unit.search(str(row["field"]))) else None for row in rows]
    rng = np.random.default_rng(r["seed"] + [24])
    results = {}
    for attr in ("color_strings", "attachment_type", "ply"):
        labels = [majority(c, row["cord_ids"], attr) for row in rows]
        linked = (
            attr == "color_strings" and r["left"] in ("blocks", "columns", "blocks+columns")
        ) or (
            r["mode"] == "D"
            and r["left"].split("/")[0]
            in {"color_strings": ["color", "family"], "attachment_type": ["rv"], "ply": ["ply"]}[
                attr
            ]
        )
        info = {"labels_in_document_order": labels, "counts": Counter(t for t in labels if t)}
        if linked:
            info["reason"] = "attribute participated in physical grouping"
        else:
            info["adjacency"] = concordance(labels, None, rng)
            info["unit_labels"] = concordance(labels, roles, rng)
        results[attr] = info
    return {"unit_suffixes": roles, "attributes": results}


def enrich(c, r, detail=False):
    f, d = c.records[r["khipu"]], c.docs[r["document"]]
    trace = traces(c, r)
    out = dict(
        r,
        document_path="data/" + d.source["path"],
        canonical_path="data/processed/khipus_canonical.json.gz",
        source=d.source,
        source_rows=source_rows(d, r, trace),
        evidence=f.evidence,
        chronology=sweep.dates(f, d),
        year=d.year,
        provenance=f.provenance,
        places=sorted(f.geo),
        document_places=sorted(d.geo),
        novel=not f.excluded,
        catalogers=f.prefixes,
        targets=sorted(c.tags(f.name, d.name)),
        transcription_status="[UNCERTAIN: independent Spanish line and knot audit outstanding]",
        **trace,
    )
    if detail:
        out["cord_records"] = {i: c.detail[i] for m in trace["matched"] for i in m["cord_ids"]}
        out["material_test"] = inspect(c, out)
    return out


def sensitivity(c):
    checks = []
    for i, r in enumerate(read("plan")["rows"]):
        if (not r["raw_rank"] and not r["geo_match"]) or r["mode"] in ("B", "C"):
            continue
        tic = perf_counter()
        x = stress(c, r)
        checks.append(
            dict(
                index=i,
                rank=r["raw_rank"],
                khipu=r["khipu"],
                document=r["document"],
                left=r["left"],
                right=r["right"],
                **x,
            )
        )
        print(r["raw_rank"], x, round(perf_counter() - tic, 2), flush=True)
        save("sensitivity", checks)


def controls(c):
    root = DATA / "benchmarks"
    known = json.loads((root / "known_published_matches.json").read_text())
    benchmark = json.loads((root / "santa_valley_1670.json").read_text())
    d = census.santa(benchmark)
    f = c.records[SANTA]
    a = next(engines.accounts(f))
    assert f.excluded and c.records["KH0242"].excluded and d.name not in c.docs
    null = stats.b_null(a, d.rolls[0], 3_999_999, np.random.default_rng(1671), f.bands[0])
    published = next(e for e in known["entries"] if "KH0242" in str(e.get("title", "")))
    m = published["verified_match_mechanics"]
    return [
        {
            "khipu": SANTA,
            "document": d.name,
            "source": "data/benchmarks/santa_valley_1670.json",
            "status": "KNOWN_CONTROL",
            "year": d.year,
            "parts": d.rolls[0].parts,
            "fixed_draws": null.n,
            "count": a.count,
            "VR": a.splits[0],
            "cord_one": a.columns[0],
            "exceedances": null.hits,
            "score": null.score,
            "p_numeric": null.p_numeric,
            "p_rotation": null.p_rotation,
        },
        {
            "khipu": "KH0242",
            "source": "data/benchmarks/known_published_matches.json",
            "status": "KNOWN_CONTROL",
            "document": published["document_info"],
            "subtotal": m["biennial_knot_sum_excluding_nonpaired_54"],
            "stated": m["document_tributary_count"],
            "p_numeric": None,
            "reason": "Published isolated total. No vector or independent numeric trial.",
        },
    ]


# Line identifiers are for the repository's local OCR, never silent emendations.
COOK = "toledo_1575_cook/toledo_1575_cook_djvu.txt"
GASCA = "rostworowski_tasa_la_gasca_1549/rostworowski_tasa_la_gasca_1549_pymupdf.txt"
ILABAYA = "ilabaya_tacna_encomenderos_indios_rh/ilabaya_tacna_encomenderos_indios_rh_pymupdf.txt"
ANGARAES = "el_quipu_colonial_2013/el_quipu_colonial_2013_djvu.txt"
SPOTS = {
    1: (COOK, 31060, 31060),
    2: (ANGARAES, 14804, 14804),
    3: (COOK, 38353, 38353),
    4: (COOK, 38353, 38353),
    5: (COOK, 22478, 22478),
    6: (COOK, 37623, 37623),
    7: (COOK, 31506, 31506),
    8: (ILABAYA, 126, 126),
    9: (COOK, 22478, 22478),
    10: (GASCA, 1027, 1028),
}


def quote(path, start, end):
    src = DATA / "raw/visitas" / path
    lines = src.read_text().split("\n") if src.exists() else []
    return {
        "path": str(src.relative_to(PROJECT)),
        "lines": [start, end],
        "ocr": "\n".join(line.rstrip() for line in lines[start - 1 : end])
        or "[UNCERTAIN: local OCR unavailable]",
        "scan_verified": False,
    }


def andajes(c):
    """Post-selection audit, not a second chance for discovery.
    Exclude people, cultivation and weekly/seasonal service. Keep indivisible
    half units fractional so there is no rounding in favor of a match.
    """
    plan = read("plan")["rows"]
    rows = []
    for kh in ("KH0469", "KH0470"):
        source = next(
            r for r in plan if r["khipu"] == kh and r["document"].startswith("andajes_huaura")
        )
        d = c.docs[source["document"]]
        orig = vector_for(d, source)
        omit = {0, 10, 17, 33, 34, 35}
        ids = [j for j in range(len(orig.values)) if j not in omit]
        assert len(ids) == 30 and orig.labels[17] == "huevos_cuaresma_semanal"
        v = census.Vector(
            "annual goods", tuple(orig.values[j] for j in ids), tuple(orig.labels[j] for j in ids)
        )
        for a in (c.account(source), c.accounts[kh, "pendants"]):
            for scale in (0.5, 1, 2):
                score = engines.vector(a.values, scale_values(v, scale))
                n = 200_000
                seed = [SEED, 888, len(rows)]
                p, h = [
                    sweep.fast_vector_null(
                        a.values,
                        v,
                        scale,
                        score.score,
                        n,
                        np.random.default_rng(seed + [j]),
                        sampler=sampler,
                    )[0]
                    for j, sampler in enumerate((sweep.surrogate, heaped))
                ]
                order = engines.vector(a.values, scale_values(v, scale), method="ordered")
                pairs = [
                    {
                        "cord_ids": a.ids[i],
                        "physical_value": a.values[i],
                        "document_index": ids[j],
                        "field": v.labels[j],
                        "original": v.values[j],
                        "scaled": v.values[j] * scale,
                    }
                    for i, j in score.pairs
                ]
                rows.append(
                    {
                        "khipu": kh,
                        "document": d.name,
                        "source": d.source,
                        "left": a.name,
                        "scale": scale,
                        "method": score.method,
                        "score": score.score,
                        "matched": pairs,
                        "ordered_score": order.score,
                        "ordered_pairs": len(order.pairs),
                        "draws": n,
                        "seed": seed,
                        "p_numeric": p,
                        "p_heaped": h,
                        "geo_match": True,
                        "chronology": sweep.dates(c.records[kh], d),
                        "status": "EXPLORATORY",
                    }
                )
                print(kh, a.name, scale, len(pairs), p, h, flush=True)
    save(
        "andajes",
        {
            "review": "Post-selection stress test",
            "indices": ids,
            "evidence": [
                quote(GASCA, i, j)
                for i, j in (
                    (1877, 1879),
                    (1882, 1882),
                    (1907, 1907),
                    (1912, 1914),
                    (1939, 1942),
                    (1947, 1949),
                )
            ],
            "results": rows,
        },
    )


def geography(r):
    """Review compound and inherited place labels without changing the prior flag."""
    if r["geo_match"] is None:
        return "insufficient tags"
    if not r["geo_match"]:
        return "no shared tag"
    doc = r["document"]
    if doc.startswith("ica_nazca_cacicazgos_retasa") and "lurin" in r["places"]:
        return "false overlap: Lurin-Ica in file metadata is not the Lurin valley of Pachacamac"
    if doc.startswith("andajes_huaura"):
        return "regional link only: Huacho and upper Huaura"
    if doc.startswith("parinacocha"):
        return "headwater association only: Parinacocha above Nazca and Acari"
    if doc.startswith(("la_gasca_1549_tasas_peru", "toledo_1575_arequipa")):
        return "multi-valley source: unit does not establish common provenance"
    return "shared regional tag requires local verification"


def adjust_all(rows, grid):
    """One numerical family across discovery, ordered panels and the extra
    post-selection checks. Only the fixed-budget results enter this decision.
    """
    size = sum(grid.values())
    groups = defaultdict(list)
    for r in rows:
        groups[r["variant"]].append(r)
    for name, g in groups.items():
        q, b = stats.adjust([r["p_numeric"] for r in g], grid[name])
        for r, a, z in zip(g, q, b):
            r.update(within_variant_q=float(a), within_variant_bonferroni=float(z))
    q, b = stats.adjust([r["p_numeric"] for r in rows], size)
    for r, a, z in zip(rows, q, b):
        r.update(q=float(a), bonferroni=float(z), family_size=size)
        if "p_heaped" in r:
            r["bonferroni_heaped"] = min(1, r["p_heaped"] * size)
        if not r.get("novel", True):
            r["status"] = "KNOWN_CONTROL"
        elif (
            r.get("structured")
            and r["p_numeric"] < stats.ALPHA
            and a <= 0.05
            and z <= 0.05
            and r.get("geo_match")
            and r.get("chronology")
            and r.get("p_heaped", 1) < stats.ALPHA
        ):
            r["status"] = "CANDIDATE"
        else:
            r["status"] = "EXPLORATORY"


def pacllas(c, table):
    """Five printed Mozos cells. Enumerate 5! orders, then withhold the
    other four columns. Test both orientations with overlaps removed.
    """
    lead = next(x for x in table if x["khipu"] == "KH0238" and x["document"] == "cook2010_pacllas")
    d = c.docs[lead["document"]]
    rows = json.loads((DATA / d.source["path"]).read_text())["units"]
    group = c.account(lead)
    pairs = lead["pairs"]
    anchors = [i for i, j in pairs]
    cells = ["tributarios", "muchachos", "viejos", "mujeres", "total_pop"]
    matrix = np.array([[rows[j][k] for k in cells] for i, j in pairs])
    assert len(anchors) == 5 and all(rows[j]["primary_year"] == 1575 for i, j in pairs)
    obs = engines.vector(group.values, matrix[:, 1], method="ordered")
    labels = list(permutations(range(5)))
    k = sum(
        engines.vector(group.values, matrix[list(p), 1], method="ordered").score
        >= obs.score - 1e-10
        for p in labels
    )
    slots = []
    for sign in (1, -1):
        hits = [
            (i + sign * (col - 1), row, col)
            for row, i in enumerate(anchors)
            for col in (0, 2, 3, 4)
        ]
        counts = Counter(i for i, _, _ in hits)
        slots.append(
            [
                (i, row, col)
                for i, row, col in hits
                if i not in anchors and counts[i] == 1 and 0 <= i < len(group.values)
            ]
        )

    def statistic(p):
        scores = []
        for hits in slots:
            w = engines.weights(
                [group.values[i] for i, row, col in hits],
                [matrix[p[row], col] for i, row, col in hits],
            ).diagonal()
            scores.append((float(w.sum()), int(np.count_nonzero(w))))
        return max(scores)

    score, n = statistic(labels[0])
    hits = sum(statistic(p)[0] >= score - 1e-10 for p in labels)
    return {
        "variant": "followup/Pacllas",
        "khipu": "KH0238",
        "document": d.name,
        "source": d.source,
        "edition": "Cook 2010, Apéndice pp. 344–345, PDF 345–346",
        "printed_headers": ["Tribs", "Mozos", "Ancianos", "Mujeres", "Total"],
        "printed_rows": [rows[j]["name"] for _, j in pairs],
        "matrix": matrix.tolist(),
        "anchors": lead["matched"],
        "ordered_permutation_hits": k,
        "exact_p_order": k / 120,
        "holdout_offsets": [-1, 1, 2, 3],
        "orientation_search": ["forward", "reverse"],
        "holdout_cords": [[group.ids[i][0] for i, _, _ in block] for block in slots],
        "holdout_matches": n,
        "score": score,
        "exceedances": hits,
        "permutations": 120,
        "p_numeric": hits / 120,
        "geo_match": True,
        "chronology": None,
    }


def assemble(c):
    plan = read("plan")
    samples = read("draws_0_1")
    sensitivity_rows = {t["index"]: t for t in read("sensitivity")}
    order = read("screen_order")
    extra = read("andajes")
    paired = read("huacho")
    order_checks_by_rank = read("order_checks")
    meta = plan["metadata"]
    meta["okr_hashes"] = {
        str(p.relative_to(DATA)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (
            DATA / "processed/khipus_canonical.json.gz",
            DATA / "processed/provenance_summary.json",
            DATA / "benchmarks/known_published_matches.json",
            DATA / "benchmarks/santa_valley_1670.json",
        )
    }
    assert order["hashes"] == meta["hashes"] == c.hashes
    meta["grid"].update(order["grid"])
    meta["seconds"].update(order["seconds"])
    meta["targets"]["order"] = order["targets"]
    meta["grid"]["followup/Andajes"] = len(extra["results"])
    meta["grid"]["followup/Huacho"] = len(paired)
    meta["emitted"]["followup/Huacho"] = len(paired)
    meta["emitted"].update(
        {"2c/order": len(order["results"]), "followup/Andajes": len(extra["results"])}
    )
    meta["controls"] = read("controls")
    meta["fixed_draws"] = sum(x["draws"] for x in samples.values())
    meta["fixed_seconds"] = sum(x["seconds"] for x in samples.values())
    meta["order_draws"] = sum(x["draws"] for x in order["results"])
    meta["stress_draws"] = sum(x["draws"] for x in sensitivity_rows.values())
    meta["status_rule"] = (
        "EXPLORATORY unless all numerical, structure, provenance and date gates clear. Independent audit still mandatory."
    )
    table = []
    for i, r in enumerate(plan["rows"]):
        draw = samples[str(i)]
        assert draw["seed"] == r["seed"] and draw["draws"] == r["budget"]
        assert draw["p_numeric"] == stats.empirical(draw["exceedances"], draw["draws"])
        r.update(draw)
        detailed = i < 10 or r["geo_match"] is True
        x = enrich(c, r, detailed)
        if i < 30:
            x["order_check"] = order_checks_by_rank[i]
        x["geo_review"] = geography(x)
        if i < 30 or r["geo_match"]:
            s = sensitivity_rows[i]
            assert all(x[k] == s[k] for k in ("left", "right", "khipu", "document"))
            x.update(
                p_heaped=s["p_heaped"],
                stress_draws=s["draws"],
                stress_hits=s["exceedances"],
                peer_check=s["real_peers"],
            )
        if i < 10:
            x["ocr_spot_check"] = quote(*SPOTS[i + 1])
        table.append(x)
    panels = []
    for r in order["results"]:
        x = enrich(c, r)
        x["geo_review"] = geography(x)
        panels.append(x)
    for x in extra["results"]:
        x["variant"] = "followup/Andajes"
    neighboring = pacllas(c, table)
    meta["grid"]["followup/Pacllas"] = 1
    meta["emitted"]["followup/Pacllas"] = 1
    meta["family_size"] = sum(meta["grid"].values())
    meta["pacllas"] = neighboring
    adjust_all(table + panels + extra["results"] + paired + [neighboring], meta["grid"])
    m = sum("material_test" in x for x in table) * 6
    for x in table:
        for record in x.get("material_test", {}).get("attributes", {}).values():
            for kind in ("adjacency", "unit_labels"):
                if "p" in record.get(kind, {}):
                    record[kind]["bonferroni"] = min(1, record[kind]["p"] * m)
    meta["material_family"] = m
    meta["sequential_ties"] = {
        key: sum(r["p_numeric"] == 1 / 100001 for r in read("screen_" + key)["results"])
        for key in ("2a", "2b", "2c")
    }
    meta["promoted"] = sum(
        x["status"] == "CANDIDATE"
        for x in table + panels + extra["results"] + paired + [neighboring]
    )
    # A numerical replay may be the same evidence under multiple renderings.
    # This never reduces the number of grid cells charged.
    seen = {}
    for i, x in enumerate(table):
        if not x["matched"]:
            continue
        key = tuple(
            sorted((tuple(t["cord_ids"]), t["original"], t["scaled"]) for t in x["matched"])
        )
        if key in seen:
            x["same_cord_amount_pairs_as"] = seen[key]
        else:
            seen[key] = i + 1
        x["audit_index"] = i + 1
    assert len(table) >= 30
    save(
        "top_candidates",
        {
            "project": "KHP-06A",
            "family_size": meta["family_size"],
            "ranking": "Raw screen p ascending, then score descending. Fixed Monte Carlo p is independently estimated.",
            "controls": meta["controls"],
            "candidates": table[:30],
        },
    )
    save(
        "diagnostics",
        {
            "metadata": meta,
            "additional": table[30:],
            "order": panels,
            "andajes": extra,
            "huacho": paired,
        },
    )
    print(
        "Final family",
        meta["family_size"],
        "shortlist",
        len(table),
        "panels",
        len(panels),
        "candidates",
        meta["promoted"],
    )


def validate(c):
    """Regression checks with and without the optional accelerators."""
    rng = np.random.default_rng(600)
    for i in range(90):
        x = rng.integers(1, 100, size=rng.integers(1, 75))
        table = engines.weights(x, np.arange(119))
        draws = rng.integers(0, 119, size=(64, rng.integers(1, 41)))
        scores = np.array([engines.align(table[:, d]).score for d in draws])
        for cut in (scores[0] - 1e-10, scores[0] + 1e-10):
            assert sweep.exceeds(table[:, draws[0]], cut) == (scores[0] >= cut)
            if sweep.small_draws:
                assert np.array_equal(sweep.small_draws(table, draws, cut), scores >= cut)
        if i < 12:
            y = draws[0]
            assert order_test(x, y, 8193, np.random.default_rng(i)) == stats.ordered_null(
                x, y, 8193, np.random.default_rng(i)
            )
        if sweep.ordered_relaxation and sweep.linear_sum_assignment and i < 25:
            price, bonus = sweep.assignment_bound(table, draws[0])
            assert all(
                price + bonus[d].sum() + 1e-10 >= engines.align(table[:, d], "assignment").score
                for d in draws
            )
            order = np.array([engines.align(table[:, d], "ordered").score for d in draws])
            B = np.maximum.reduceat(table, np.arange(0, len(x), 5), axis=0)
            good = sweep.ordered_relaxation(B, draws, order[0] - 1e-10)
            assert np.all(good[order >= order[0] - 1e-10])
    for i in range(60):
        x = rng.integers(0, 100, 10)
        y = list(rng.integers(0, 100, 5))
        y[2] = y[0] + y[1]
        y[-1] = None
        v = census.Vector("row", tuple(y), derived_total=2)
        obs = engines.vector(x, y).score
        a = sweep.fast_vector_null(x, v, 1, obs, 127, np.random.default_rng(i))
        b = stats.vector_null(x, y, obs, 127, np.random.default_rng(i), derived_total=2)
        assert a == b
    for v in (
        census.Vector("decimal", (53.333333, 100, 12.5, None, 0, 45, 20)),
        census.Vector("demo", (41, 24, 65, 20, 30), derived_total=2),
    ):
        for scale in (0.5, 1, 2, 1 / 3, 3):
            x = tuple(int((k or 0) * scale) for k in v.values)
            y = scale_values(v, scale)
            for position in (True, False):

                def metric(vals, x=x, position=position):
                    w = engines.weights(x, vals)
                    return w.trace() if position else engines.align(w).score

                obs = metric(y)
                for sampler in (sweep.surrogate, heaped):
                    draws = sampler(v, 127, np.random.default_rng(1))
                    hit = sum(metric(t * scale) >= obs - 1e-10 for t in draws)
                    result = sweep.fast_vector_null(
                        x,
                        v,
                        scale,
                        obs,
                        127,
                        np.random.default_rng(1),
                        fixed_position=position,
                        sampler=sampler,
                    )
                    assert result[0] == stats.empirical(hit, 127)
    if artifact("top_candidates").exists():
        top = read("top_candidates")
        report = read("diagnostics")
        rows = top["candidates"]
        assert top["family_size"] == sum(report["metadata"]["grid"].values())
        assert len(rows) == 30 and [x["raw_rank"] for x in rows] == list(range(1, 31))
        for i, r in enumerate(rows):
            assert r["draws"] >= (5_000_000 if i < 10 else 2_000_000)
            assert 0 < r["p_numeric"] <= r["q"] <= r["bonferroni"] <= 1
            assert stats.empirical(r["exceedances"], r["draws"]) == r["p_numeric"]
            assert (DATA / r["source"]["path"]).exists()
            for match in r["matched"]:
                assert match["cord_ids"] and all(t in c.detail for t in match["cord_ids"])
                if r["mode"] == "A" and not r["left"].endswith("/count"):
                    assert (
                        sum(c.detail[t]["value"] or 0 for t in match["cord_ids"]) == match["value"]
                    )
            if i < 10:
                assert all(str(t) in r["cord_records"] for m in r["matched"] for t in m["cord_ids"])
        assert report["metadata"]["hashes"] == c.hashes
    print("Validated scoring, null replay, inputs and available audit outputs.")


def _permuted_lcs(w, perm, threshold):
    dp = np.empty(w.shape[1] + 1)
    hits = 0
    for z in range(len(perm)):
        dp[:] = 0.0
        for i in range(len(w)):
            prev = 0.0
            for j in range(w.shape[1]):
                current = dp[j + 1]
                dp[j + 1] = max(dp[j], current, prev + w[i, perm[z, j]])
                prev = current
        if dp[-1] >= threshold:
            hits += 1
    return hits


permuted_lcs = sweep.njit(_permuted_lcs) if sweep.njit else None


def order_test(left, right, n, rng):
    if not permuted_lcs:
        return stats.ordered_null(left, right, n, rng)
    w = engines.weights(left, right)
    w = np.ascontiguousarray(w[w.any(1)][:, w.any(0)])
    observed = engines.align(w, "ordered")
    hits = sum(
        permuted_lcs(w, stats.shuffled(rng, b, w.shape[1]), observed.score - 1e-10)
        for b in stats.batches(n)
    )
    return observed.score, len(observed.pairs), hits, stats.empirical(hits, n)


def order_checks(c):
    runs = []
    n = 100_000
    for i, r in enumerate(read("plan")["rows"][:30]):
        a = c.account(r)
        v = vector_for(c.docs[r["document"]], r)
        y = scale_values(v, r["scale"])
        seed = [SEED, 707, i]
        score, k, hits, p = order_test(a.values, y, n, np.random.default_rng(seed))
        runs.append(
            {
                "seed": seed,
                "ordered_score": score,
                "count": k,
                "exceedances": hits,
                "draws": n,
                "p_order": p,
                "bonferroni_30": min(1.0, 30 * p),
            }
        )
    save("order_checks", runs)


def huacho(c):
    """Is one document compatible with BOTH full fiscal accounts?

    The statistic is the smaller optimal score. Reuse exactly the same stream
    for each object, requiring both to reach the common cutoff in each draw.
    """
    doc = c.docs["andajes_huaura_tasa_la_gasca_1549/vectors/0"]
    orig = doc.vectors[0]
    tests = []
    for j, ids in enumerate([list(range(len(orig.values))), read("andajes")["indices"]]):
        v = census.Vector(
            orig.name, tuple(orig.values[k] for k in ids), tuple(orig.labels[k] for k in ids)
        )
        accounts = [c.accounts[k, "pendants"] for k in ("KH0469", "KH0470")]
        observed = [engines.vector(a.values, scale_values(v, 0.5)) for a in accounts]
        score = min(x.score for x in observed)
        n = 200_000
        out = {
            "variant": "followup/Huacho",
            "document": doc.name,
            "source": doc.source,
            "indices": ids,
            "scale": 0.5,
            "score": score,
            "draws": n,
            "geo_match": True,
            "chronology": None,
            "seed": [SEED, 919, j],
            "accounts": [
                {
                    "khipu": a.kh,
                    "score": o.score,
                    "method": o.method,
                    "attachment": Counter(x.rv for x in c.records[a.kh].pendants),
                    "museum_number": c.records[a.kh].provenance[0]["museum_number"],
                    "matched": [
                        {
                            "cord_id": a.ids[i][0],
                            "value": a.values[i],
                            "document_index": ids[k],
                            "original": v.values[k],
                        }
                        for i, k in o.pairs
                    ],
                }
                for a, o in zip(accounts, observed)
            ],
        }
        for i, sampler in enumerate((sweep.surrogate, heaped)):
            exceed = np.ones(n, dtype=bool)
            for a in accounts:
                decisions = []
                sweep.fast_vector_null(
                    a.values,
                    v,
                    0.5,
                    score,
                    n,
                    np.random.default_rng(out["seed"] + [i]),
                    sampler=sampler,
                    decisions=decisions,
                )
                exceed &= np.concatenate(decisions)
            hits = int(exceed.sum())
            out["stress_hits" if i else "exceedances"] = hits
            out["p_heaped" if i else "p_numeric"] = stats.empirical(hits, n)
        tests.append(out)
        print(j, score, out["p_numeric"], out["p_heaped"], flush=True)
    save("huacho", tests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=(
            "a",
            "b",
            "c",
            "combine",
            "order",
            "plan",
            "fixed",
            "sensitivity",
            "andajes",
            "huacho",
            "order-checks",
            "controls",
            "publish",
            "check",
        ),
    )
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if not 0 <= args.shard < args.workers:
        parser.error("shard must be in [0,workers)")
    stage = args.stage
    if stage == "combine" and args.workers < 2:
        parser.error("combine needs --workers equal to the number of phase b shards")
    if args.workers > 1 and stage not in ("b", "combine"):
        parser.error("use --workers with b and combine")
    if stage == "combine":
        combine("b", args.workers)
        return
    c = Corpus()
    if stage in ("a", "b", "c"):
        screen(c, stage, args.shard, args.workers)
    elif stage == "controls":
        save("controls", controls(c))
    else:
        {
            "order": ordered_panels,
            "plan": check_plan,
            "fixed": fixed,
            "sensitivity": sensitivity,
            "andajes": andajes,
            "huacho": huacho,
            "order-checks": order_checks,
            "publish": assemble,
            "check": validate,
        }[stage](c)


if __name__ == "__main__":
    main()
