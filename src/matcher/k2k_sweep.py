"""KHP-06B. Run python3 -m src.matcher.k2k_sweep in projects/inca-khipu.

The unit of inference is an order, conditional on observed artifact marginals.
All subsampling is on the screening side. No early stopping in the final tests.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from itertools import combinations, pairwise
from pathlib import Path

import numpy as np

from . import DATA, PROJECT, controls, engines, features, stats

REPORTS = PROJECT / "reports"
CANON = DATA / "processed/khipus_canonical.json.gz"
PROFILE = DATA / "processed/provenance_summary.json"
REGISTRY = DATA / "benchmarks/known_published_matches.json"
BAD = {f"KH{k:04d}" for k in (146, *range(593, 600), *range(601, 608))}
SEED = 1670
GRID = 604 * 603
# G = ordinary cluster totals, X = indexed positions over clusters,
# B = position totals in complete inferred bands, P = individual pendants.
C_VIEWS = (
    ("G", "P"),
    ("G", "G"),
    ("X", "P"),
    ("X", "G"),
    ("B", "P"),
    ("B", "G"),
    ("P", "P"),
)
MULTI_VIEWS = (("P", "P"), ("G", "G"), ("G", "P"))


def inputs():
    summary = json.loads(PROFILE.read_text())
    registry = json.loads(REGISTRY.read_text())["automated_exclusion_lists"]
    defects = set(registry["okr_data_quality_exclusions_contreras_2026"]["okr_nums"])
    if defects | set(summary["totals"]["no_cords"]) | {"KH0146"} != BAD:
        raise ValueError("Check the updated OKR eligibility list")
    records, strict, meta = {}, {}, {}
    with gzip.open(CANON, "rt") as src:
        for line in src:
            if not line.lstrip().startswith("{"):
                continue
            obj = json.loads(line.strip().rstrip(","))
            kh = obj["kh_number"]
            if kh in BAD:
                continue
            strict[kh] = features.extract(obj)
            # KHP-01 already separates tops, markers and detached roots.
            # KHP-05's empty-class rule loses whole artifacts (e.g. KH0049).
            # Only change the class in this in-memory projection. No value edits.
            if len(strict[kh].pendants) != len(obj["pendants"]):
                obj["pendants"] = [
                    dict(p, cord_classification="") for p in obj["pendants"]
                ]
                records[kh] = features.extract(obj)
            else:
                records[kh] = strict[kh]
            m = summary["profiles"][kh].copy()
            if m["pendant_count"] != len(records[kh].values):
                raise ValueError(kh)
            m["notes"] = obj["main"]["notes"] or ""
            m["primary"] = [
                {
                    k: p[k]
                    for k in ("pcord_id", "twist", "fiber", "beginning", "termination")
                }
                for p in obj["primary_cord"]["records"]
            ]
            meta[kh] = m
    if len(records) != 604 or set(summary["profiles"]) - set(records) != BAD:
        raise ValueError("Unexpected OKR release")
    return records, strict, meta, summary, registry


def make_views(records):
    rows, values = {}, {}
    for kh, f in records.items():
        by_position = defaultdict(list)
        for group in f.clusters:
            for c in group:
                if c.position and c.position > 0:
                    by_position[c.position].append(c)
        cols = tuple(
            tuple(by_position[i]) for i in range(1, max(by_position, default=0) + 1)
        )
        band = tuple(zip(*f.bands[0].rows)) if f.bands else ()
        for kind, groups in (
            ("P", tuple((c,) for c in f.pendants)),
            ("G", f.clusters),
            ("X", cols if len(f.clusters) > 1 else ()),
            ("B", band),
        ):
            rows[kh, kind] = groups
            # Lower sums of *observations*. Absence confers no positive score.
            values[kh, kind] = tuple(sum(c.value for c in g if c.value) for g in groups)
    return rows, values


def informative(xs):
    """At least six different non-unit readings and a change of direction."""
    vals = [x for x in xs if x > 1]
    distinct = set(vals)
    return (
        len(distinct) >= 6
        and sum(x >= 10 for x in distinct) >= 2
        and any(x < y for x, y in pairwise(vals))
        and any(x > y for x, y in pairwise(vals))
    )


def shared_index(series):
    """Lossless screen for six distinct exact values, two of them multidigit."""
    postings = defaultdict(list)
    for k, xs in series.items():
        for v in set(xs):
            if v > 1:
                postings[v].append(k)
    count = Counter()
    for v, names in postings.items():
        for pair in combinations(sorted(names), 2):
            count[pair] += 1 + (65536 if v >= 10 else 0)
    return [p for p, v in sorted(count.items()) if v % 65536 >= 6 and v // 65536 >= 2]


def label_count(a, b, k):
    """Count all size-k injective same-value pairings before imposing order."""
    poly = [1]
    for v in a.keys() & b.keys():
        terms = [
            math.comb(a[v], i) * math.perm(b[v], i)
            for i in range(min(k, a[v], b[v]) + 1)
        ]
        out = [0] * min(len(poly) + len(terms) - 1, k + 1)
        for i, x in enumerate(poly):
            for j, y in enumerate(terms[: len(out) - i]):
                out[i + j] += x * y
        poly = out
    return poly[k] if k < len(poly) else 0


def order_bound(a, b, score, indexed=False):
    """Rigorous upper bound on the same permutation tail as the deep test.

    Even crediting *all* lower values, a score at least s requires some k
    agreements above each cutoff. The order of k labeled right observations
    has probability 1/k!, or 1/(n)_k for specified positive slots. Union over
    all such injections. Every cutoff bounds the very same event.
    """
    left, right = Counter(x for x in a if x > 1), Counter(x for x in b if x > 1)
    common = left & right
    weights = sorted(common.elements(), reverse=True)
    total = sum(math.log2(1 + x) for x in weights)
    if total < score - 1e-8:
        raise ValueError("impossible score")
    p = 1.0
    for cutoff in (2, 5, 10, 20, 50, 100, 500):
        need = score - sum(math.log2(1 + x) for x in weights if x < cutoff) - 1e-8
        if need <= 0:
            break
        for k, v in enumerate(weights, 1):
            need -= math.log2(1 + v)
            if need <= 0:
                break
        if k < 5:
            continue
        sub = {v: left[v] for v in common if v >= cutoff}
        den = math.perm(sum(x > 0 for x in b), k) if indexed else math.factorial(k)
        p = min(p, label_count(sub, right, k) / den)
    return max(1e-300, p)


def run_test(a, b):
    """Longest identical consecutive word on positive observations, with an
    exact union bound on its permutation tail. Returned indices are original.
    """
    ixs = [i for i, x in enumerate(a) if x > 0]
    jxs = [j for j, y in enumerate(b) if y > 0]
    x, y = tuple(a[i] for i in ixs), tuple(b[j] for j in jxs)
    index = defaultdict(list)
    for j in range(len(y) - 5):
        index[y[j : j + 6]].append(j)
    best = ()
    for i in range(len(x) - 5):
        for j in index.get(x[i : i + 6], ()):
            if i and j and x[i - 1] == y[j - 1]:
                continue
            k = 6
            while i + k < len(x) and j + k < len(y) and x[i + k] == y[j + k]:
                k += 1
            if k > len(best) and informative(x[i : i + k]):
                best = tuple(zip(ixs[i : i + k], jxs[j : j + k]))
    if not best:
        return (), 1.0
    k, n = len(best), len(y)
    cnt = Counter(y)
    # Any word at least as long contains a matched k-window. Include even
    # low-information k-windows in this bound (conservative for longer runs).
    ways = 0
    for i in range(len(x) - k + 1):
        ways += math.prod(
            math.perm(cnt[v], c) for v, c in Counter(x[i : i + k]).items()
        )
    return best, max(1e-300, min(1.0, (n - k + 1) * ways / math.perm(n, k)))


@dataclass
class Hit:
    ids: tuple
    mode: str
    left: str
    right: str
    rev: bool
    pairs: tuple
    score: float
    bound: float
    rank_score: float
    run: tuple = ()
    run_p: float = 1.0
    head_p: float = 1.0

    @property
    def key(self):
        return (
            (*sorted(self.ids[:-1]), self.ids[-1])
            if len(self.ids) > 2
            else tuple(sorted(self.ids))
        )

    @property
    def sort_key(self):
        return (
            min(self.bound, self.run_p, self.head_p),
            -self.rank_score,
            self.ids,
            self.left,
            self.right,
            self.rev,
        )


def orient(pairs, n, rev):
    return tuple((i, n - 1 - j) for i, j in pairs) if rev else tuple(pairs)


def copy_hit(x, y, a, b, kind, rev):
    """Exact Mode A. Compress zero-weight rows/columns, retain original indices."""
    target = b[::-1] if rev else b
    shared = {v for v in set(a).intersection(b) if v > 1}
    ia = [i for i, v in enumerate(a) if v in shared]
    ib = [i for i, v in enumerate(target) if v in shared]
    u, v = tuple(a[i] for i in ia), tuple(target[j] for j in ib)
    z = engines.vector(u, v, "exact", "ordered")
    pairs = tuple((ia[i], ib[j]) for i, j in z.pairs)
    run, rp = run_test(a, target)
    if not informative(a[i] for i, j in pairs):
        return None
    bound = order_bound(u, v, z.score)
    # Rank by the fraction of all possible information captured, tempered
    # by the number and information of distinct hits. This is not a p-value.
    credit = sum(math.log2(1 + t) for t in (Counter(u) & Counter(v)).elements())
    rank = z.score**2 / credit * math.sqrt(len({a[i] for i, j in pairs}) / len(pairs))
    return Hit(
        (x, y),
        "A",
        kind,
        kind,
        rev,
        orient(pairs, len(b), rev),
        z.score,
        bound,
        rank,
        orient(run, len(b), rev),
        rp,
    )


def copies(records, values, counts):
    for kind in ("P", "G"):
        series = {x: values[x, kind] for x in records}
        pairs = shared_index(series)
        counts["A " + kind + " indexed pairs"] = len(pairs)
        for x, y in pairs:
            for rev in (False, True):
                h = copy_hit(x, y, series[x], series[y], kind, rev)
                if h:
                    counts["A " + kind + " structured orientations"] += 1
                    yield h


def add_columns(vectors):
    # No zero fill of a short feeder, no credit for a missing contribution.
    return tuple(sum(col) if min(col) > 0 else 0 for col in zip(*vectors))


def sides(h, values):
    a = add_columns([values[k, h.left] for k in h.ids[:-1]])
    b = values[h.ids[-1], h.right]
    return a, b


def indexed_hit(ids, left, right, values, rev=False):
    a = add_columns([values[k, left] for k in ids[:-1]])
    b = values[ids[-1], right]
    pairs = tuple(
        (i, i)
        for i, (x, y) in enumerate(zip(a, b[::-1] if rev else b))
        if x == y and x > 1
    )
    if not informative(a[i] for i, j in pairs):
        return None
    score = sum(math.log2(1 + a[i]) for i, j in pairs)
    return Hit(
        tuple(ids),
        "C",
        left,
        right,
        rev,
        orient(pairs, len(b), rev),
        score,
        order_bound(a, b, score, True),
        score,
    )


def indexed(records, values, counts):
    for left, right in C_VIEWS:
        src = defaultdict(list)
        for kh in records:
            for i, v in enumerate(values[kh, left]):
                if v > 1:
                    src[i, v].append(kh)
        for rev in (False, True):
            for kh in records:
                b = values[kh, right]
                possible = Counter(
                    x
                    for i, v in enumerate(b[::-1] if rev else b)
                    if v >= 10
                    for x in src.get((i, v), ())
                    if x != kh
                )
                for x, n in possible.items():
                    if n >= 2 and (h := indexed_hit((x, kh), left, right, values, rev)):
                        counts["C " + left + "→" + right + " structured"] += 1
                        yield h


def local_groups(meta):
    by = defaultdict(list)
    for k, m in meta.items():
        for label in ("site", "archive", "collection", "museum"):
            s = features.normalize(m[label] or "").strip()
            if s and s not in (
                "unknown",
                "private collection",
                "private",
                "peru",
                "s/n",
            ):
                by[label, s].append(k)
    # A subset adds no tests. Overlapping remaining groups are conservatively
    # counted twice for the denominator, then deduplicated for the results.
    groups = []
    for g in sorted(
        {tuple(sorted(v)) for v in by.values() if len(v) >= 3},
        key=lambda a: (-len(a), a),
    ):
        if not any(set(g) <= set(other) for other in groups):
            groups.append(g)
    return groups


def feeder_cells(names, values, left, right):
    """Inverted residual join A+B=T or A+B=T-C at two or more positions.

    Count only multidigit targets for retrieval. Sorting feeder IDs makes
    each tuple emit at most once per slot, even if three values coincide.
    """
    sources, targets = defaultdict(list), defaultdict(list)
    for j, k in enumerate(names):
        for i, v in enumerate(values[k, left]):
            if v > 0:
                sources[i].append((j, v))
        for i, v in enumerate(values[k, right]):
            if v >= 10:
                targets[i].append((j, v))
    size = len(names)
    for arity in (2, 3):
        hits = Counter()
        for i, ts in targets.items():
            items = sources[i]
            if len(items) < arity:
                continue
            sums = defaultdict(list)
            for (a, x), (b, y) in combinations(items, 2):
                sums[x + y].append((a, b))
            for t, z in ts:
                if arity == 2:
                    for a, b in sums.get(z, ()):
                        if t != a and t != b:
                            hits[(a * size + b) * size + t] += 1
                else:
                    for c, w in items[2:]:
                        if c == t or w >= z:
                            continue
                        for a, b in sums.get(z - w, ()):
                            if b < c and t != a and t != b:
                                hits[((a * size + b) * size + c) * size + t] += 1
        for encoded, count in hits.items():
            if count >= 2:
                ids = []
                for _ in range(arity + 1):
                    encoded, j = divmod(encoded, size)
                    ids.append(names[j])
                yield tuple(reversed(ids))


def multi(meta, values, counts):
    groups = local_groups(meta)
    counts["local groups"] = len(groups)
    seen = set()
    for g in groups:
        for arity in (2, 3):
            counts[f"local {arity}→1 cells per view"] += len(g) * math.comb(
                len(g) - 1, arity
            )
        for left, right in MULTI_VIEWS:
            for ids in feeder_cells(g, values, left, right):
                if (h := indexed_hit(ids, left, right, values)) and (
                    ids,
                    left,
                    right,
                ) not in seen:
                    seen.add((ids, left, right))
                    counts[f"local {len(ids) - 1}→1 {left}→{right} structured"] += 1
                    yield h


def placement_bound(a, b, slots, k):
    """Union bound for k distinct hits in ANY translation of a into b[slots].

    For a fixed offset, a value v may be supplied by any eligible a-position
    and any labeled v in b. The degree-k coefficient picks distinct values.
    Every choice specifies k destinations, probability 1/(n)_k. Only the
    invariant blank mask and value frequencies enter this calculation.
    """
    counts = Counter(x for x in b if x > 0)
    by_offset = defaultdict(Counter)
    for i, x in enumerate(a):
        if x > 1 and x in counts:
            for j, pos in enumerate(slots):
                if b[pos] > 0:
                    by_offset[j - i][x] += counts[x]
    num = 0
    for choices in by_offset.values():
        if len(choices) < k:
            continue
        poly = [1] + [0] * k
        for n in choices.values():
            for i in range(k, 0, -1):
                poly[i] += n * poly[i - 1]
        num += poly[k]
    return max(1e-300, min(1.0, num / math.perm(sum(counts.values()), k)))


def placement(a, b, slots):
    index = defaultdict(list)
    for j, pos in enumerate(slots):
        if b[pos] > 1:
            index[b[pos]].append((j, pos))
    offsets = defaultdict(list)
    for i, x in enumerate(a):
        if x > 1:
            for j, pos in index.get(x, ()):
                offsets[j - i].append((i, pos))
    viable = [
        p for p in offsets.values() if len(p) >= 6 and informative(a[i] for i, j in p)
    ]
    return tuple(
        max(viable, key=lambda p: (len({a[i] for i, j in p}), len(p)), default=[])
    )


def slot_indices(f, head, rev):
    if head:
        idx = {c.id: i for i, c in enumerate(f.pendants)}
        slots = tuple(idx[g[0].id] for g in f.clusters)
    else:
        slots = tuple(range(len(f.pendants)))
    return slots[::-1] if rev else slots


def translations(records, values, counts):
    # Test the offset of a contiguous record against a run of ordinary
    # pendants or the first pendant of successive recorded clusters.
    for left in ("P", "G"):
        inv = defaultdict(set)
        for kh in records:
            for x in values[kh, left]:
                if x > 1:
                    inv[x].add(kh)
        for y, f in records.items():
            b = values[y, "P"]
            for head in (False, True):
                slots = slot_indices(f, head, False)
                possible = Counter(
                    x for v in {b[i] for i in slots} for x in inv.get(v, ()) if x != y
                )
                for x, freq in possible.items():
                    if freq < 6:
                        continue
                    a = values[x, left]
                    if len({v for v in set(a).intersection(b) if v >= 10}) < 2:
                        continue
                    for rev in (False, True):
                        ix = slots[::-1] if rev else slots
                        pairs = placement(a, b, ix)
                        if pairs:
                            k = len({a[i] for i, j in pairs})
                            p = placement_bound(a, b, ix, k)
                            mode = "heads" if head else "offset"
                            counts[mode + " " + left + " structured"] += 1
                            yield Hit(
                                (x, y),
                                mode,
                                left,
                                "P",
                                rev,
                                pairs,
                                float(k),
                                p,
                                sum(math.log2(1 + a[i]) for i, j in pairs),
                            )


def group_copies(records, values, counts):
    """Gapped feeder totals against all pendants and against firsts only."""
    index = defaultdict(set)
    for k in records:
        for x in values[k, "G"]:
            if x > 1:
                index[x].add(k)
    for y, f in records.items():
        b = values[y, "P"]
        for heads in (False, True):
            slots = slot_indices(f, heads, False)
            dest = tuple(b[i] for i in slots)
            possible = Counter(k for x in set(dest) for k in index.get(x, ()) if k != y)
            for x, n in possible.items():
                if n < 6:
                    continue
                a = values[x, "G"]
                for rev in (False, True):
                    hit = copy_hit(x, y, a, dest, "G", rev)
                    if not hit:
                        continue
                    hit.mode = "G→heads" if heads else "G→P"
                    hit.right = "P"
                    hit.pairs = tuple((i, slots[j]) for i, j in hit.pairs)
                    # Gapped heads use the *observed head multiset* null.
                    hit.run, hit.run_p = (), 1.0
                    if heads:
                        # Under the second (less restrictive) all-pendant null,
                        # r distinct matches must occupy r ordered head slots.
                        r = len({a[i] for i, j in hit.pairs})
                        t = sum(v > 0 for v in dest)
                        full = Counter(x for x in b if x > 0)
                        ways = label_count(Counter(x for x in a if x > 1), full, r)
                        hit.head_p = min(
                            1.0,
                            ways * math.comb(t, r) / math.perm(sum(full.values()), r),
                        )
                    counts[hit.mode + " structured"] += 1
                    yield hit


def sectors(f):
    whites = [c.ordinal for c in f.pendants if c.family == "W"]
    for i in range(len(whites) - 4):
        n = len(whites) - i
        if n % 5 not in (0, 4):
            continue
        anchors = tuple(whites[i::5])
        try:
            return anchors, controls.puruchuco(f, anchors)
        except ValueError:
            continue
    return (), None


def structures(strict, counts):
    """Discover the two KHP-05 layouts without filtering on KH codes."""
    packed = {}
    first, second = [], []
    for k, f in strict.items():
        anchors, a = sectors(f)
        if len(anchors) > 6:
            raise ValueError("Increase sector multiplicity for this corpus")
        if anchors:
            packed[k] = (anchors, a)
        if sum(c.color == ("SR", "W") for c in f.markers) == 11:
            first.append(k)
        if sum(c.family == "SR" for c in f.pendants) == 7:
            second.append(k)
    for x, (bounds, arr) in packed.items():
        if len(bounds) < 2:
            continue
        left = np.nansum(arr, axis=0)[None, :]
        for y, (starts, b) in packed.items():
            if x == y:
                continue
            for j, start in enumerate(starts):
                counts["sector comparisons"] += 1
                right = np.nan_to_num(b[j : j + 1])
                near = (
                    (left > 1)
                    & (right > 1)
                    & (abs(left - right) <= np.maximum(2, 0.03 * right))
                )
                if informative(left[near]) and informative(right[near]):
                    yield (x, y), bounds, (start,), left, right
    for x in first:
        for y in second:
            if x == y:
                continue
            counts["marker comparisons"] += 1
            try:
                a, b = controls.lluta(strict[x], strict[y])
            except ValueError:
                continue
            near = (a > 1) & (b > 1) & (abs(a - b) <= np.maximum(2, 0.03 * b))
            if informative(a[near]) and informative(b[near]):
                yield (x, y), (), (), a, b


def validate(strict, values, counts):
    results = controls.controls(strict, 19999, SEED)
    if len(results) != 12 or any(row.hits for row in results):
        raise ValueError("KHP-05 did not replicate")
    panels = list(structures(strict, counts))
    for row in results:
        mode, x, _, y = row.name.split()
        if mode == "A":
            a, b = values[x, "P"], values[y, "P"]
            if (x, y) not in shared_index({x: a, y: b}) or not copy_hit(
                x, y, a, b, "P", False
            ):
                raise ValueError(row.name)
        elif not any(
            ids == (x, y) and math.isclose(float(controls.concordance(a, b)), row.score)
            for ids, _, _, a, b in panels
        ):
            raise ValueError("Layout control lost: " + row.name)
    return [asdict(r) for r in results], panels


def dice(a, b):
    ca, cb = (Counter(x for x in s if x > 1) for s in (a, b))

    def mass(c):
        return sum(math.log2(1 + x) * n for x, n in c.items())

    den = mass(ca) + mass(cb)
    return 2 * mass(ca & cb) / den if den else 0.0


def color_index(records, counts):
    """Exact six-cord seeds. Extend on both sides, never through an unknown."""
    colors = {k: tuple(c.color for c in f.pendants) for k, f in records.items()}
    inverted = defaultdict(list)
    for k, s in colors.items():
        for i in range(len(s) - 5):
            w = s[i : i + 6]
            if all(w) and len(set(w)) >= 3:
                inverted[min(w, w[::-1])].append((k, i))
    counts["color keys"] = len(inverted)
    shared = {}
    for postings in inverted.values():
        for (x, i), (y, j) in combinations(postings, 2):
            if x == y:
                continue
            if y < x:
                x, i, y, j = y, j, x, i
            a, b = colors[x], colors[y]
            for d in (1, -1):
                start = j if d == 1 else j + 5
                if any(a[i + z] != b[start + d * z] for z in range(6)):
                    continue
                l, r = 0, 6
                while (
                    i + l > 0
                    and 0 <= start + d * (l - 1) < len(b)
                    and a[i + l - 1]
                    and a[i + l - 1] == b[start + d * (l - 1)]
                ):
                    l -= 1
                while (
                    i + r < len(a)
                    and 0 <= start + d * r < len(b)
                    and a[i + r]
                    and a[i + r] == b[start + d * r]
                ):
                    r += 1
                rec = (r - l, i + l, start + d * l, d)
                if rec > shared.get((x, y), ()):
                    shared[x, y] = rec
    counts["color pairs"] = len(shared)
    return shared


def ends(records, meta):
    """Look for a repeated multicolor cycle uninterrupted across a broken seam.
    Keep as a physical lead only when supported by a numeric screen elsewhere.
    """
    starts = defaultdict(list)
    tails = defaultdict(list)
    for k, f in records.items():
        for rev in (False, True):
            s = tuple(c.color for c in f.pendants[:: (-1 if rev else 1)])
            for period in range(2, min(len(s) // 2, 12) + 1):
                u, v = s[:period], s[-period:]
                if len(set(u)) >= 2 and all(u) and u == s[period : period * 2]:
                    starts[u].append((k, rev))
                if len(set(v)) >= 2 and all(v) and v == s[-2 * period : -period]:
                    tails[v].append((k, rev))
    seams = {}
    for w in tails.keys() & starts.keys():
        for x, rx in tails[w]:
            for y, ry in starts[w]:
                if x == y:
                    continue

                def broken(k, begin):
                    return any(
                        p["beginning" if begin else "termination"] == "B"
                        for p in meta[k]["primary"]
                    )

                if broken(x, rx) or broken(y, not ry):
                    key = tuple(sorted((x, y)))
                    val = (len(w), x, rx, y, ry)
                    if val > seams.get(key, ()):
                        seams[key] = val
    return seams


def references(summary, registry):
    links = defaultdict(list)

    def mark(ids, label):
        for pair in combinations(sorted(ids), 2):
            links[pair].append(label)

    for g in registry["known_inter_khipu_published_groups_okr_nums"]:
        mark(g, "KHP-02 published group")
    for d in summary["collections"]["documented_associations"]:
        mark(d["ids"], "OKR " + d["note_kh"] + " NOTES · " + d["excerpt"])
    for kind, groups in summary["collections"]["exact_lots"].items():
        for g in groups:
            mark(g["ids"], f"{kind} lot {g['number']}")
    for ids, label in [
        ((212, 213), "Urton 2005 fig. 1"),
        ((175, 190), "Urton 2005 fig. 2"),
        ((128, 137), "Urton 2005 fig. 3"),
        ((130, 166), "Urton 2005 fig. 6"),
        ((242, 245, 257), "Urton 2005 tables 1–3"),
        ((301, 305), "Urton 2005 fig. 7"),
        ((49, 362), "Contreras table 1 · Lima–Göteborg"),
        ((97, 586), "Contreras table 1 · Paris–Lima"),
        ((192, 469, 470), "Contreras table 1 · Berlin family"),
        ((121, 473), "Contreras table 1 · possible duplicate"),
        ((140, 483), "Contreras v1.0.9 phase 2C · duplicate"),
        ((502, 514), "Urton 2017 ch. 9 · Contreras table 1"),
        ((132, 456), "Open Problems in History · Pachacámac lead"),
        ((491, 492), "KH0491 NOTES · wrapped around UR256"),
        ((448, 449), "KH0448 NOTES · compares UR211"),
    ]:
        mark([f"KH{k:04d}" for k in ids], label)
    return links


def known(h, links, meta, registry):
    reasons = []
    for pair in combinations(sorted(h.ids), 2):
        reasons.extend(links.get(pair, ()))
        x, y = pair
        if set(meta[x]["aliases"]) & set(meta[y]["aliases"]):
            reasons.append("shared alias")
    for k in h.ids:
        if (
            k in registry["exclude_from_novel_khipu_document_discovery_okr_nums"]
            or k == "KH0468"
        ):
            reasons.append(k + " reserved")
    return reasons


def placement_extremes(a, b, slots, k, perms):
    """Reoptimize every lag per draw. perms maps original positive indices
    to destinations in the original full target. Count distinct values only.
    """
    coords = np.full(len(b), -1, dtype=np.int32)
    coords[list(slots)] = np.arange(len(slots))
    inv = defaultdict(list)
    for i, x in enumerate(a):
        if x > 1:
            inv[x].append(i)
    edges = [(i, j, y) for j, y in enumerate(b) for i in inv.get(y, ())]
    if len(edges) < k:
        return np.zeros(len(perms), bool)
    ii, jj, vv = np.array(edges).T
    _, labels = np.unique(vv, return_inverse=True)
    base = len(set(vv)) + 1
    dest = coords[perms[:, jj]]
    # Encode (lag, value) integers. Mark non-head destinations with −1.
    codes = np.where(dest < 0, -1, (dest + len(a) - ii) * base + labels)
    codes.sort(axis=1)
    # Any k distinct hits must also pass the cheaper multiplicity screen.
    mask = (codes[:, : 1 - k] >= 0) & (
        codes[:, : 1 - k] // base == codes[:, k - 1 :] // base
    )
    flags = mask.any(axis=1)
    if len(edges) > len(set(vv)):
        for f in np.flatnonzero(flags):
            distinct = np.unique(codes[f][codes[f] >= 0]) // base
            flags[f] = bool((distinct[: 1 - k] == distinct[k - 1 :]).any())
    return flags


def block_perms(f, n, rng):
    """Move intact clusters, equivalent to permuting heads for head scans."""
    groups = f.clusters
    lookup = {c.id: i for i, c in enumerate(f.pendants)}
    cols = [tuple(lookup[c.id] for c in g) for g in groups]
    seq = tuple(j for col in cols for j in col)
    if seq != tuple(range(len(f.pendants))):
        raise ValueError(f"{f.name} clusters are not a contiguous partition")
    perm = stats.shuffled(rng, n, len(groups))
    starts = np.cumsum([0] + [len(g) for g in groups[:-1]])
    order = np.argsort(perm, axis=1)
    dest = np.zeros_like(order)
    dest[:, 1:] = np.cumsum(np.array(list(map(len, groups)))[order[:, :-1]], axis=1)
    shift = np.take_along_axis(dest, perm, axis=1) - starts
    return np.repeat(shift, list(map(len, groups)), axis=1) + np.arange(len(seq))


def placement_null(a, b, slots, k, n, rng, blocks=None):
    idx = np.flatnonzero(b)
    hits = 0
    for size in stats.batches(n, 2048):
        if blocks is None:
            perm = np.tile(np.arange(len(b)), (size, 1))
            perm[:, idx] = rng.permuted(perm[:, idx], axis=1)
        else:
            perm = block_perms(blocks, size, rng)
        hits += int(placement_extremes(a, b, slots, k, perm).sum())
    return hits


def fixed_null(h, records, values, n, seed):
    a, b = sides(h, values)
    rng = np.random.default_rng(seed)
    f = records[h.ids[-1]]
    if h.mode in ("heads", "offset"):
        slots = slot_indices(f, h.mode == "heads", h.rev)
        hits = placement_null(a, b, slots, int(h.score), n, rng)
    elif h.mode == "C":
        hits = 0
        y = np.array(b[::-1] if h.rev else b)
        use = np.flatnonzero(y)
        use = use[use < len(a)]
        x = np.array(a)[use]
        info = np.log2(1 + x) * (x > 1)
        for size in stats.batches(n, 2048):
            pos = y[y > 0]
            draw = rng.permuted(np.broadcast_to(pos, (size, len(pos))), axis=1)
            totals = ((draw[:, : len(use)] == x) * info).sum(1)
            hits += int(np.sum(totals >= h.score - 1e-10))
    else:
        if h.mode == "G→heads":
            b = tuple(b[i] for i in slot_indices(f, True, False))
        x = tuple(v for v in a if v > 1)
        y = tuple(v for v in b if v > 1)
        score, _, hits, _ = stats.ordered_null(
            x, y[::-1] if h.rev else y, n, rng, "exact"
        )
        if not math.isclose(score, h.score):
            raise ValueError("Null score disagrees with observed")
    return {"n": n, "hits": hits, "p_mc": stats.empirical(hits, n), "seed": seed}


def screen(records, strict, meta, summary, registry, values):
    counts = Counter()
    replication, panels = validate(strict, values, counts)
    print(
        "Validated",
        len(replication),
        "KHP-05 tests and 5 A + 7 C structural recoveries",
        flush=True,
    )
    links = references(summary, registry)
    best = {}
    aux = []
    for scan in (copies, group_copies, indexed, multi, translations):
        for h in scan(meta if scan == multi else records, values, counts):
            if h.key not in best or h.sort_key < best[h.key].sort_key:
                best[h.key] = h
            if h.mode == "G→P" and h.bound < 1e-7:
                aux.append(h)
        print(scan.__name__, len(best), "distinct relations to date", flush=True)
    colors = color_index(records, counts)
    seams = ends(records, meta)
    counts["terminal cycle pairs"] = len(seams)
    counts["structured with color seed"] = len(colors.keys() & best.keys())
    counts["structured with seam"] = len(seams.keys() & best.keys())
    ranked = sorted(best.values(), key=lambda z: z.sort_key)
    queue = [h for h in ranked if not known(h, links, meta, registry)]
    counts["distinct proposals"] = len(ranked)
    counts["outside listed exclusions"] = len(queue)
    twins = sorted(
        [h for h in queue if h.key in colors],
        key=lambda h: -colors[h.key][0] * dice(*(values[k, "P"] for k in h.key)),
    )
    # Deep-test the first 50 *after* removing known cases, plus leading
    # positive controls, heads, multi-feeders and independent color leads.
    chosen = {h.key: h for h in ranked[:50] + queue[:50] + twins[:5]}
    for h in ranked:
        if len(h.ids) > 2 or h.key in seams or h.sort_key[0] < 1e-7:
            chosen[h.key] = h
    selected = sorted(chosen.values(), key=lambda z: z.sort_key)

    def item(h):
        return {
            "hit": asdict(h),
            "prior": known(h, links, meta, registry),
            "color": colors.get(h.key),
            "seam": seams.get(h.key),
        }

    return {
        "counts": dict(counts),
        "replication": replication,
        "panels": [
            (ids, bounds, start, a.tolist(), b.tolist())
            for ids, bounds, start, a, b in panels
        ],
        "seams": sorted(seams.values()),
        "deep": [item(h) for h in selected],
        "auxiliary": [item(h) for h in aux if chosen[h.key] != h],
        "twins": [h.key for h in twins[:5]],
    }


def from_dict(d):
    return Hit(**{k: tuple(v) if isinstance(v, list) else v for k, v in d.items()})


def deep_one(d, records, values, n):
    h = from_dict(d["hit"])
    seed = SEED + int(
        hashlib.sha256(
            str((h.ids, h.mode, h.left, h.right, h.rev)).encode()
        ).hexdigest()[:8],
        16,
    )
    n = max(1_000_000, n) if h.sort_key[0] < 1e-7 and not d["prior"] else n
    d.update(fixed_null(h, records, values, n, seed))
    if h.mode in ("heads", "offset") and h.bound < 1e-7:
        a, b = sides(h, values)
        f = records[h.ids[-1]]
        # Intact clusters carry blank and damaged entries with them.
        blocks = placement_null(
            a,
            b,
            slot_indices(f, h.mode == "heads", h.rev),
            int(h.score),
            n,
            np.random.default_rng(seed + 1),
            f,
        )
        d["blocks"] = {
            "n": n,
            "hits": blocks,
            "p_mc": stats.empirical(blocks, n),
            "seed": seed + 1,
        }
    return d


def deep_tests(screening, records, values, n, progress=None):
    if n < 100_000:
        raise ValueError("fixed budget of at least 100000 required")
    for j, d in enumerate(screening["deep"] + screening["auxiliary"], 1):
        deep_one(d, records, values, n)
        print(j, *d["hit"]["ids"], d["hit"]["mode"], d["hits"], "/", d["n"], flush=True)
        if progress:
            progress(screening)
    for i, (ids, bounds, start, a, b) in enumerate(screening["panels"]):
        score, k, hits, p = controls.indexed_null(
            np.array(a), np.array(b), n, np.random.default_rng(SEED + i)
        )
        screening["panels"][i] = {
            "ids": ids,
            "source": bounds,
            "target": start,
            "score": score,
            "positive": k,
            "hits": hits,
            "n": n,
            "p_mc": p,
            "seed": SEED + i,
        }
    return screening


def check_sql(records, summary):
    """Same-worker integrity check only. No raw database is needed for replay."""
    import sqlite3

    db = DATA / "raw/open-khipu-repository/data/khipu.db"
    if not db.exists():
        return None
    if (
        hashlib.sha256(db.read_bytes()).hexdigest()
        != summary["input_sha256"]["khipu.db"]
    ):
        raise ValueError("Raw database hash does not match the KHP-01 export")
    conn = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
    try:
        # Sum knot rows independently of the canonical cord values.
        direct = {
            row[0]: row[1:]
            for row in conn.execute("""
            WITH k AS (SELECT cord_id, sum(knot_value_type) v FROM knot GROUP BY cord_id)
            SELECT c.cord_id, o.okr_num, c.cord_ordinal, k.v, c.termination
            FROM cord c JOIN khipu_main o USING(khipu_id)
            LEFT JOIN k USING(cord_id) WHERE c.cord_level=1""")
        }
    finally:
        conn.close()
    n = 0
    for kh, f in records.items():
        for c in f.pendants:
            row = direct[c.id]
            if row[:3] != (kh, c.ordinal, c.value) or (row[3] == "B") != c.broken:
                raise ValueError((kh, c.id, row))
            n += 1
    return n


def role_sensitivity(d, records, values):
    """Condition on the occupied cluster heads instead of mixing roles."""
    h = from_dict(d["hit"])
    a, b = sides(h, values)
    heads = tuple(b[j] for j in slot_indices(records[h.ids[-1]], True, h.rev))
    k = int(h.score)
    n = d["n"]
    rng = np.random.default_rng(d["seed"] + 2)
    slots = tuple(range(len(heads)))
    hits = placement_null(a, heads, slots, k, n, rng)
    return {
        "n": n,
        "hits": hits,
        "p_mc": stats.empirical(hits, n),
        "seed": d["seed"] + 2,
        "upper": placement_bound(a, heads, slots, k),
        "heads": len(heads),
        "positive_heads": sum(v > 0 for v in heads),
    }


def audit_notes(ids, meta):
    """Only explicit labels. Collective references and prose need manual review."""
    refs = []
    for src in ids:
        for dst in ids:
            if src == dst:
                continue
            for alias in set(meta[dst]["aliases"]) | {
                dst,
                meta[dst]["investigator_num"],
            }:
                if not alias:
                    continue
                parsed = re.fullmatch(r"([a-zA-Z]+)0*(\d+)([a-zA-Z]*)", alias)
                if parsed:
                    pre, num, suf = parsed.groups()
                    pattern = (
                        pre + r"\s*0*" + num + (r"\s*[- ]?\s*" + suf if suf else "")
                    )
                else:
                    pattern = re.escape(alias)
                if re.search(
                    r"\b" + pattern + r"\b", meta[src]["notes"], re.IGNORECASE
                ):
                    refs.append((src, dst, alias))
    return sorted(refs)


def raw_p(d):
    h = d["hit"]
    return min(d["p_mc"], h["bound"], h["run_p"], h["head_p"])


# Both A vectors × orientations × (MC, analytic, run), seven indexed
# comparisons × orientations × (MC, analytic), four translations ×
# orientations × (MC, analytic), two gapped G views × orientations ×
# (MC, analytic), and two additional all-pendant head bounds.
# Reserve six possible target sectors plus a marker matrix per directed pair.
VARIANTS = 2 * 2 * 3 + len(C_VIEWS) * 2 * 2 + 4 * 2 * 2 + 2 * 2 * 2 + 2 + 7


def correct(data):
    """Treat every unreported test as p=1. Split total alpha between pair
    and multi-feeder families. BH within families is descriptive under overlap.
    """
    cells = data["counts"]
    multi_cells = sum(cells[f"local {i}→1 cells per view"] for i in (2, 3))
    data["families"] = {
        "grid": GRID,
        "variants": VARIANTS,
        "local_cells": multi_cells,
        "local_variants": len(MULTI_VIEWS) * 2,
    }
    for multi_flag, m, alts in [
        (False, GRID, VARIANTS),
        (True, multi_cells, len(MULTI_VIEWS) * 2),
    ]:
        group = [d for d in data["deep"] if (len(d["hit"]["ids"]) > 2) == multi_flag]
        ps = [raw_p(d) for d in group]
        q, bonf = stats.adjust(ps, m)
        for d, p, fdr, fw in zip(group, ps, q, bonf):
            d.update(
                p_raw=p,
                grid_bonf=float(fw),
                grid_bh=float(fdr),
                p_bonf=min(1.0, 2 * alts * float(fw)),
                q_bh=min(1.0, 2 * alts * float(fdr)),
            )
    for panel in data["panels"]:
        panel["p_bonf"] = min(1.0, 2 * VARIANTS * GRID * panel["p_mc"])
    for d in data["auxiliary"]:
        p = raw_p(d)
        # Another view of an already represented cell, not a second BH rank.
        parent = next(x for x in data["deep"] if x["hit"]["ids"] == d["hit"]["ids"])
        if p < parent["p_raw"]:
            raise ValueError("Extra view beats representative")
        d.update(
            p_raw=p,
            grid_bonf=min(1.0, GRID * p),
            p_bonf=min(1.0, 2 * VARIANTS * GRID * p),
        )
    return data


def comparison(h, rows):
    """Expansion of every matched position. Slot numbers are one-based."""

    def describe(k, kind, i):
        g = rows[k, kind][i]
        return {
            "slot": i + 1,
            "known_sum": sum(c.value or 0 for c in g),
            "cords": [
                {
                    "ordinal": c.ordinal,
                    "id": c.id,
                    "value": c.value,
                    "color": c.color,
                    "attachment": c.rv,
                    "ply": c.ply,
                    "broken": c.broken,
                }
                for c in g
            ],
        }

    out = []
    for i, j in h.pairs:
        terms = [describe(k, h.left, i) for k in h.ids[:-1]]
        target = describe(h.ids[-1], h.right, j)
        if sum(t["known_sum"] for t in terms) != target["known_sum"]:
            raise ValueError("traceback mismatch")
        out.append({"feeder": terms, "target": target})
    return out


def describe_object(k, f, m):
    def frequency(attr, labels):
        counts = Counter(getattr(c, attr) for c in f.pendants)
        out = {x: counts[x] for x in labels}
        out["unknown"] = len(f.pendants) - sum(out.values())
        return out

    keys = (
        "khipu_id",
        "investigator_num",
        "aliases",
        "site",
        "region",
        "valley",
        "museum",
        "museum_number",
        "collection",
        "collection_number",
        "earliest_age",
        "latest_age",
        "archive",
        "primary",
        "pendant_count",
        "broken_count",
        "fragmentary",
    )
    return dict(
        kh=k,
        **{x: m[x] for x in keys},
        prefix=f.prefixes[0],
        places=sorted(f.geo),
        attachment=frequency("rv", "RV"),
        pendant_ply=frequency("ply", "SZ"),
        period=features.detect_period(f.pendants),
        catalog="https://www.khipufieldguide.com/catalog/" + k + ".html",
    )


def enrich(d, records, meta, rows, values):
    h = from_dict(d["hit"])
    objs = [describe_object(k, records[k], meta[k]) for k in h.ids]
    trace = comparison(h, rows)
    pairs = [
        (t["feeder"][0]["cords"][0], t["target"]["cords"][0])
        for t in trace
        if len(t["feeder"])
        == len(t["feeder"][0]["cords"])
        == len(t["target"]["cords"])
        == 1
    ]
    matches = {}
    for key, allowed in (
        ("color", None),
        ("attachment", ("R", "V")),
        ("ply", ("S", "Z")),
    ):
        usable = [
            (x[key], y[key])
            for x, y in pairs
            if x[key]
            and y[key]
            and (not allowed or (x[key] in allowed and y[key] in allowed))
        ]
        matches[key] = [sum(x == y for x, y in usable), len(usable)]
    p = [o["collection"] for o in objs]
    sites = [o["site"] for o in objs]
    flags = audit_notes(h.ids, meta)
    role = (
        "PRIOR_OR_RESERVED"
        if d["prior"]
        else "RED_TEAM_ONLY"
        if d["p_bonf"] < 0.01 or d["p_raw"] < 1e-7
        else "SCREEN_ONLY"
    )
    return dict(
        **d,
        status=role,
        objects=objs,
        exact=trace,
        aligned_agreement=matches,
        same_site=len(set(sites)) == 1 if all(sites) else None,
        cross_collection=len(set(p)) > 1 if all(p) else None,
        note_mentions=flags,
        chronology="unresolved",
        dice=dice(*(values[k, "P"] for k in h.ids)) if len(h.ids) == 2 else None,
        novelty=novelty(d, flags),
    )


def all_head_null(d, records, values):
    """Diagnostic for the gapped-head injection bound. Shuffle all positives,
    then re-extract first cords. A necessary multiplicity screen skips empty
    DP tables without changing the fixed sample size.
    """
    h = from_dict(d["hit"])
    a, b = sides(h, values)
    a = tuple(x for x in a if x > 1)
    target = records[h.ids[-1]]
    slots = slot_indices(target, True, h.rev)
    k = len({b[j] for i, j in h.pairs})
    pos = np.flatnonzero(b)
    j = np.searchsorted(pos, [q for q in slots if b[q]])
    candidates = np.array([v for v in b if v > 0])
    relevant = np.isin(candidates, a)
    rng = np.random.default_rng(d["seed"] + 3)
    hits = 0
    for size in stats.batches(d["n"]):
        idx = stats.shuffled(rng, size, len(pos))[:, j]
        for ix in idx[relevant[idx].sum(1) >= k]:
            y = candidates[ix]
            if len(set(y).intersection(a)) < k:
                continue
            z = engines.vector(a, y, "exact", "ordered")
            hits += len({a[i] for i, jj in z.pairs}) >= k
    return {
        "n": d["n"],
        "hits": hits,
        "p_mc": stats.empirical(hits, d["n"]),
        "seed": d["seed"] + 3,
    }


def real_decoys(d, records, values):
    """Descriptive rival count, no random-sample or exchangeability claim."""
    h = from_dict(d["hit"])
    a, _b = sides(h, values)
    target = records[h.ids[-1]]
    n = len(target.pendants)
    ranks = Counter(all_others=0, size_and_prefix=0, ties_or_better=0, matched_ties=0)
    rivals = []
    for k, f in records.items():
        if k in h.ids:
            continue
        same = f.prefixes == target.prefixes and n / 2 <= len(f.pendants) <= 2 * n
        ranks["all_others"] += 1
        ranks["size_and_prefix"] += same
        alt = values[k, "P"]
        if h.mode == "heads":
            score = max(
                len({a[i] for i, j in placement(a, alt, slot_indices(f, True, rev))})
                for rev in (True, False)
            )
            cutoff = h.score
        else:
            score = 0
            cutoff = len({a[i] for i, j in h.pairs})
            for rev in (True, False):
                other = tuple(alt[i] for i in slot_indices(f, True, rev))
                if len({v for v in other if v > 1}.intersection(a)) < cutoff:
                    continue
                z = engines.vector(
                    [v if v > 1 else 0 for v in a], other, "exact", "ordered"
                )
                score = max(score, len({a[i] for i, j in z.pairs}))
        if score >= cutoff:
            ranks["ties_or_better"] += 1
            ranks["matched_ties"] += same
            rivals.append(k)
    return dict(ranks, rivals=rivals)


def stress(data, records, values):
    for d in data["deep"]:
        h = from_dict(d["hit"])
        if not d["prior"] and h.sort_key[0] < 1e-7:
            if h.mode == "heads":
                d["roles"] = role_sensitivity(d, records, values)
            elif h.mode == "G→heads":
                d["all_heads_mc"] = all_head_null(d, records, values)
            if h.mode in ("heads", "G→heads"):
                d["rivals"] = real_decoys(d, records, values)


def novelty(d, flags):
    if d["prior"]:
        return " · ".join(d["prior"])
    if flags:
        return "Explicit investigator reference in NOTES. Inspect before review."
    pair = set(d["hit"]["ids"])
    if pair in ({"KH0517", "KH0514"}, {"KH0517", "KH0502"}):
        return (
            "Known Inkawasi archive and published UR266/275 comparison. "
            "UR278 linkage unresolved. See Urton and Chu 2015, Appendix I, rows 13, 25 and 28, "
            "Urton 2017, pp. 167–170, 176–178 and KFG KH0517."
        )
    if pair == {"KH0118", "KH0471"}:
        return (
            "Berlin inventory co-listing only in Urton 2017, p. 261. No pair claim located "
            "in the checks below. Earlier work on AS104 needs review."
        )
    if pair == {"KH0358", "KH0359"}:
        return "Paracas accession stem 31.37.2 with a/b suffixes. Possible parts of a lot. Withhold."
    return "No direct counterpart ID in NOTES or listed relationship in exclusions. Bibliography open."


URLS = {
    "Urton and Chu 2015, Appendix I": "https://static.cambridge.org/content/id/urn%3Acambridge.org%3Aid%3Aarticle%3AS1045663500008786/resource/name/S1045663500008786sup001.pdf",
    "Urton and Chu 2019": "https://www.cambridge.org/core/journals/latin-american-antiquity/article/abs/invention-of-taxation-in-the-inka-empire/FE7429EFCD62AA2F37B22BB22D5BF250",
    "Urton 2005": "https://dash.harvard.edu/server/api/core/bitstreams/7312037e-6b09-6bd4-e053-0100007fdf3b/content",
    "KFG bibliography": "https://www.khipufieldguide.com/guidebook/bibliography/by_article_bibliography.html",
    "Urton 2017": "https://www.academia.edu/42714530/Inka_History_in_Knots_Reading_Khipus_as_Primary_Sources_Gary_Urton_libro_",
    "Contreras table 1": "https://arxiv.org/pdf/2612.08613#page=5",
    "Contreras phase 2C": "https://github.com/Disentangle-Lab/khipu-semantic-alignment/blob/v1.0.9/results/phase2c_corpus_pair_sweep.csv",
    "Pachacámac lead": "https://open-problems-in-history.vercel.app/leads/pachacamac-khipus",
}


def fmt(p):
    return f"{p:.5g}"


def md(x):
    return " ".join(str(x if x is not None else "—").split()).replace("|", r"\|")


def table(head, rows):
    return "\n".join(
        "| " + " | ".join(map(md, line)) + " |"
        for line in [head, ["---"] * len(head), *rows]
    )


def relation(d):
    ids = d["hit"]["ids"]
    return " + ".join(ids[:-1]) + " → " + ids[-1]


def method(d):
    h = d["hit"]
    label = h["mode"]
    if label in ("A", "C"):
        label += " " + h["left"] + "→" + h["right"]
    elif label in ("heads", "offset"):
        label = h["left"] + " " + label
    return label + (" rev" if h["rev"] else "")


def color(c):
    return "/".join(c.color) or "?"


def inkawasi(records, aux):
    src = records["KH0517"]
    first = records["KH0502"]
    second = records["KH0514"]
    # Show even the disagreements and missing slots in the fixed translation.
    mapped = {i: first.pendants[j] for i, j in aux["hit"]["pairs"]}
    out = []
    for i, g in enumerate(src.clusters):
        a = src.group_sums[i]
        h = second.clusters[i - 4][0] if 4 <= i < len(second.clusters) + 4 else None
        b = mapped.get(i)

        def label(c):
            if c is None:
                return "—"
            return f"{c.ordinal} · {c.value or '?'} · {color(c)}" + (
                " †" if c.broken else ""
            )

        out.append(
            (
                i + 1,
                f"{g[0].ordinal}–{g[-1].ordinal}",
                len(g),
                sum(c.broken for c in g),
                sum(c.value is None for c in g),
                a if any(c.value for c in g) else "—",
                label(b),
                label(h),
                "=" if h and a and h.value == a else "",
            )
        )
    return table(
        [
            "G",
            "KH0517 ord.",
            "Size",
            "Broken",
            "Blank",
            "Known sum",
            "KH0502 exact P",
            "KH0514 head at G−4",
            "Equal",
        ],
        out,
    )


def closure(records):
    """Audit the secondary identity without adjusting the observed totals."""
    src, dst = records["KH0517"], records["KH0514"]
    checks = []
    for i, g in enumerate(dst.clusters):
        if g[0].value and g[0].value == src.group_sums[i + 4]:
            subtotal = sum(c.value or 0 for c in g[1:])
            checks.append(
                {
                    "source_group": i + 5,
                    "target_ordinal": g[0].ordinal,
                    "head": g[0].value,
                    "followers": [c.value for c in g[1:]],
                    "broken_followers": sum(c.broken for c in g[1:]),
                    "residual": subtotal - g[0].value,
                }
            )
    return checks


def berlin(records):
    a = records["KH0118"]
    b = records["KH0471"]

    def label(c):
        return (
            f"{c.ordinal} · {c.id} · {c.value or '?'} · {color(c)} {c.rv} {c.ply}"
            + (" †" if c.broken else "")
        )

    return table(
        ["Cluster", "KH0118 P", "KH0471 head", "Difference, right − left"],
        [
            (
                i + 1,
                label(x),
                label(g[0]),
                g[0].value - x.value if g[0].value else "no reading",
            )
            for i, (x, g) in enumerate(zip(a.pendants[7:], b.clusters))
        ],
    )


def profiles(objs):
    def field(o, k, labels):
        return "/".join(str(o[k][i]) for i in labels + ["unknown"])

    def acc(o):
        return " · ".join(
            str(x or "—")
            for x in (
                o["collection"],
                o["collection_number"],
                o["museum"],
                o["museum_number"],
            )
        )

    return table(
        [
            "Object",
            "Investigator",
            "Registry and SQL accessions",
            "Site · archive",
            "OKR ages",
            "P · broken",
            "R/V/?",
            "S/Z/?",
            "Primary twist",
        ],
        [
            (
                f"[{o['kh']}]({o['catalog']})",
                o["investigator_num"],
                acc(o),
                md(o["site"]) + " · " + md(o["archive"]),
                md(o["earliest_age"]) + " – " + md(o["latest_age"]),
                f"{o['pendant_count']} · {o['broken_count']}",
                field(o, "attachment", ["R", "V"]),
                field(o, "pendant_ply", ["S", "Z"]),
                "/".join(str(p["twist"] or "?") for p in o["primary"]) or "?",
            )
            for o in objs
        ],
    )


def cord_table(d):
    def cell(o):
        def cord(c):
            col = "/".join(c["color"]) or "?"
            return (
                f"{c['ordinal']}#{c['id']} {md(c['value'])} {col} {c['attachment'] or '?'} "
                f"{c['ply'] or '?'}" + (" †" if c["broken"] else "")
            )

        return f"[{o['slot']}] " + " + ".join(cord(c) for c in o["cords"])

    return table(
        [*d["hit"]["ids"], "Equal value"],
        [
            (
                *[cell(x) for x in p["feeder"]],
                cell(p["target"]),
                p["target"]["known_sum"],
            )
            for p in d["exact"]
        ],
    )


def audit_row(d):
    h = d["hit"]
    basis = min(
        [
            (d["p_mc"], "MC"),
            (h["bound"], "bound"),
            (h["run_p"], "run"),
            (h["head_p"], "gapped heads"),
        ]
    )[1]
    return (
        relation(d),
        method(d),
        len(h["pairs"]),
        f"{d['hits']:,}/{d['n']:,}",
        fmt(d["p_mc"]),
        basis,
        fmt(d["p_raw"]),
        fmt(d["grid_bonf"]),
        fmt(d["p_bonf"]),
        fmt(d["q_bh"]),
    )


def dossier(d):
    terms = d["aligned_agreement"]
    counts = " · ".join(f"{key} {x}/{n}" for key, (x, n) in terms.items())
    h = d["hit"]
    extra = []
    if d["color"]:
        k, i, j, direction = d["color"]
        extra.append(
            f"Longest seeded color run spans {k} pendants, starting at indices "
            f"{i + 1} and {j + 1} in ascending KH order, direction {direction:+}."
        )
    if d["dice"] is not None:
        extra.append(f"Weighted numeric Dice {d['dice']:.3f}.")
    if h["run"]:
        extra.append(
            f"Longest eligible consecutive positive word has {len(h['run'])} entries "
            f"(p bound {fmt(h['run_p'])})."
        )
    if d.get("blocks"):
        b = d["blocks"]
        extra.append(
            f"Whole-cluster sensitivity {b['hits']:,}/{b['n']:,} (p {fmt(b['p_mc'])})."
        )
    return (
        f"<details>\n<summary>{relation(d)} · {method(d)} · {len(d['exact'])} exact positions "
        f"· Bonferroni {fmt(d['p_bonf'])}</summary>\n\n"
        f"{d['novelty']} Chronology unresolved. Seed {d['seed']}. "
        f"Direct cord agreement counts {counts}."
        + "".join(" " + item for item in extra)
        + "\n\n"
        + profiles(d["objects"])
        + "\n\n"
        + cord_table(d)
        + "\n\n</details>"
    )


def report(data, full, aux, records, sql_n):
    c = data["counts"]
    priority = [d for d in full if d["status"] == "RED_TEAM_ONLY"]
    prior = [d for d in full if d["prior"]]
    flag = [d for d in full if d["p_bonf"] < 0.01]
    total = sum(x["n"] for x in full + aux)

    def citation(key):
        return f"[{key}]({URLS[key]})"

    def stress_row(d):
        h = d["hit"]
        role = d.get("roles", d)
        upper = role.get("upper", h["bound"])
        shuffle = d.get("all_heads_mc", d)
        rival = d["rivals"]
        return (
            relation(d),
            f"{shuffle['hits']:,}/{shuffle['n']:,}",
            fmt(d["p_raw"]),
            fmt(d["p_bonf"]),
            fmt(d["q_bh"]),
            f"{role['hits']:,}/{role['n']:,}",
            fmt(upper),
            fmt(min(1.0, 2 * GRID * VARIANTS * upper)),
            f"{rival['matched_ties']}/{rival['size_and_prefix']}",
        )

    sm = table(
        [
            "Lead",
            "All P exceedances",
            "Raw bound",
            "Bonf.",
            "BH",
            "Head exceedances",
            "Head bound",
            "Head Bonf.",
            "Matched rivals",
        ],
        map(stress_row, priority),
    )
    rep = table(
        ["Published relationship", "Score", "Aligned", "KHP-05 hits", "Add-one p"],
        [
            (
                x["name"],
                fmt(x["score"]),
                x["pairs"],
                f"{x['hits']}/19,999",
                fmt(x["p_numeric"]),
            )
            for x in data["replication"]
        ],
    )
    layout = table(
        [
            "Indexed source → target",
            "Source sector starts",
            "Target start",
            "Positive cells",
            "Deep hits",
            "MC p",
            "Bonf.",
        ],
        [
            (
                " → ".join(p["ids"]),
                ", ".join(map(str, p["source"])) or "SR/W separators",
                p["target"][0] if p["target"] else "SR separators",
                p["positive"],
                f"{p['hits']}/{p['n']:,}",
                fmt(p["p_mc"]),
                fmt(p["p_bonf"]),
            )
            for p in data["panels"]
        ],
    )
    audited = table(
        [
            "Objects",
            "View",
            "Exact",
            "Hits/draws",
            "MC p",
            "Basis",
            "Raw",
            "Grid Bonf.",
            "Bonf.",
            "BH",
        ],
        map(audit_row, full),
    )
    held = table(["Pair", "Reason"], [(relation(d), d["novelty"]) for d in prior])
    summary = table(["Screen", "Count"], sorted(c.items()))
    twinset = {tuple(k) for k in data["twins"]}
    twins = table(
        ["Objects", "Common colors in sequence", "Numeric Dice", "Order p", "Bonf."],
        [
            (
                relation(d),
                d["color"][0],
                f"{d['dice']:.3f}",
                fmt(d["p_mc"]),
                fmt(d["p_bonf"]),
            )
            for d in full
            if tuple(sorted(d["hit"]["ids"])) in twinset
        ],
    )
    multi_record = next(d for d in full if len(d["hit"]["ids"]) == 3)
    exposed = aux[0]
    sql_note = (
        f"Read-only SQLite verification reproduced all {sql_n:,} ordinary values, KH identities, "
        "ordinals and break flags by cord ID from the pinned raw database."
        if sql_n
        else "Raw SQLite was unavailable on this replay. The tracked canonical file was used."
    )
    label = " · ".join(
        f"{k} {v}" for k, v in sorted(Counter(d["status"] for d in full).items())
    )
    return (
        f"""# KHP-06B · Cross-museum inter-khipu sweep

**Three associations merit verification. None is a confirmed discovery.** Two connect the same possible feeder, KH0517, to the already compared Inkawasi accounts KH0514 and KH0502. The third aligns two Berlin objects, one without an OKR findspot. All three are within collections. No unlisted cross-collection copy, multi-feeder result or fragment join cleared the corrected threshold.

Across {GRID // 2:,} unordered pairs, {len(flag)} representatives pass the broad exchangeability test at Bonferroni < 0.01. **{sum(bool(d["prior"]) for d in flag)} have prior evidence.** The three remaining signals weaken if amounts may move only between occupied cluster starts. The broader test measures whether the values occur in the right positions *and* in the right order. The restricted test asks whether the order is surprising once their role as cluster starts is given. That role can carry much larger amounts than a typical pendant.

{sm}

The bounds above use integer combinatorics. Zero Monte Carlo exceedances in a million draws give p = 9.99999 × 10⁻⁷, insufficient by themselves. None passes Bonferroni 0.01 under the restricted analysis. In an additional whole-cluster shuffle, the two fixed offsets each had 0/1,000,000 exceedances. For KH0502 the head-only gapped test already permutes the order of whole cluster leaders. No other one of 602 targets tied the corresponding observed exact count in either orientation under the same view. Matched rivals restrict that descriptive comparison to the same investigator prefix as the target and half to twice its pendant count. These overlapping comparisons cannot establish uniqueness outside OKR.

## Inkawasi · One possible input to two related accounts

**KH0517 / UR278, KH0502 / UR266 and KH0514 / UR275.** All three have Incahuasi provenance and Sector A, subsector 1, unit 20N in OKR notes. They have separate excavation units UE 16, 12 and 19 respectively. Coeval use remains unverified. {citation("Urton 2017")}, pp. 167–170, fig. 9.6 compares UR266 and UR275. The inventory on pp. 176–178 describes UR278. Searches for the three KH and UR identifiers, accessions, and the opening values found no explicit claim for the **UR278 links** in the checked material. See the [UR278 bibliography](https://www.khipufieldguide.com/catalog/KH0517.html), [UR266](https://www.khipufieldguide.com/catalog/KH0502.html) and [UR275](https://www.khipufieldguide.com/catalog/KH0514.html). Their shared archive and earlier literature make independent priority review essential.

* **KH0517 → KH0514.** At one fixed translation, groups 6, 7, 8, 10, 12, 15 and 17 equal the leaders of clusters 2, 3, 4, 6, 8, 11 and 13. Only seven of the 26 overlapping positions agree. The largest apparent differences include groups with broken or unrecorded cords. No difference earned partial credit.
* **KH0517 → KH0502.** Ten sums equal ten cluster starts in order with gaps. An eleventh, 3,618 from group 1, is at ordinal 3 inside a cluster. The all-pendant gapped comparison has {exposed["hits"]:,}/{exposed["n"]:,} exceedances and an order bound of {fmt(exposed["p_raw"])} (grid-only Bonferroni {fmt(exposed["grid_bonf"])}, with all variants {fmt(exposed["p_bonf"])}). All eleven equalities use nine recorded values each. Eight of these groups contain at least one pendant marked broken. Only groups 2, 15 and 17 survive deleting every group with a broken termination.
* **Dependence matters.** Every exact KH0514 amount here also occurs on KH0502. These comparisons may reflect one shared record. Multiplying their p-values would overstate the evidence. KH0517 is entirely recto, KH0502 entirely verso, and KH0514 mostly recto. All three have S pendant ply. KH0514 has white leaders at the seven correspondences. A numeric feeder interpretation does not imply matching color, a particular commodity or a direction of historical transmission.

**Archaeological cross-check.** {citation("Urton and Chu 2015, Appendix I")}, rows 13, 25 and 28, puts all three objects in the same excavated group of fourteen under peanuts. Entries 13 and 25 cross-reference each other. Entry 28 describes the nine-cord grouping on UR278. This supports a shared storage context. Individual dates, the units counted and the proposed flow of information remain open.

**Does the next level balance?** The accounting model discussed by {citation("Urton and Chu 2019")} motivates checking whether the followers within each KH0514 cluster sum to its leader. Among the seven cross-object equalities, only the 4,273 cluster closes exactly. In source order, follower totals minus leaders are {", ".join(str(item["residual"]) for item in closure(records))}. Broken ends occur in three of those seven target clusters. This secondary check weakens a strict hierarchy interpretation. It contributes no extra significance.

The table preserves all KH0517 groups. Right cells give original cord ordinal, value and color. The KH0502 column shows only exact gapped matches. The KH0514 column shows the entire tested overlap. A dagger marks a broken termination, including when a number survives. Blank counts refer to absent readings. A subtotal of observed entries in an incomplete group is only a lower bound.

{inkawasi(records, exposed)}

## Berlin · A run of eight-cord clusters

**KH0118 / AS104 / UR224, VA42527 and KH0471 / UR234, VA66837.** KH0118 has Pachacamac provenance. KH0471 has no listed findspot. Both are in Berlin. The shared museum cannot establish an archaeological association. The [KH0118 bibliography](https://www.khipufieldguide.com/catalog/KH0118.html) includes Ascher & Ascher, pp. 713–714. [KH0471](https://www.khipufieldguide.com/catalog/KH0471.html) lists {citation("Urton 2017")}, p. 261, a collection inventory. Searches by KH, investigator, accession and numerical sequence did not locate an explicit pairing. The priority and dates are open.

At the best offset, seven of the first ten leaders agree, two are broken without knot rows, and one differs by 90. The remaining four heads give no extra equality. At KH0118 ordinal 10 the place contribution is 100, versus 10 at KH0471 ordinal 17, alongside the same thousands and units. Neither was amended. All seven agreeing positions are white, verso and S ply. These features recur widely on the two objects. The primary twist codes differ (Z and S). The two extra appearances of 3,159 and 1,407 inside the next cluster are outside the leader test.

{berlin(records)}

## Validation and controls

{rep}

The original KHP-05 controls ran before discovery with seed {SEED}. Mode A used its published-control tolerance envelope and Mode C used indexed concordance. Recovery of the controls is a regression check. It uses previously studied templates. In the actual search the exact P index also retrieved all five A controls in forward order. White-start triads and tetrads, packed into five-row sectors with a final four-row allowance, recovered the six Puruchuco comparisons without KH-specific anchors. The longest valid suffix supplies the sectors. The seventh uses the 11 red/white markers and seven red cluster starts of the published Lluta layout with subtree values. Those tests are separate from exact ordinary-pendant matching.

{layout}

The structural scan tested {c["sector comparisons"]} sector and {c["marker comparisons"]} marker comparisons. Only those seven qualified. Structural controls require six varying near observations on both sides within two units or 3% of the target and use the original smooth score, shuffling whole profile columns. The benchmark shows sector sums across **one** source at a time. KH0300 + KH0301 → KH0303 was not assumed to be a published additive identity. No colonial roll was used. The distinct Santa document calibration limitation remains in [KHP-05](calibration_report.md).

## Discovery design and uncertainty

1. **Corpus.** The [pinned OKR data]({data["source"]}) contain 619 records. Excluded eight defective records (KH0146 and KH0593–0599) and seven metadata-only records (KH0601–0607). All 604 remain in the denominator, even KH0085 and KH0200 without ordinary pendants. The strict KHP-05 filter retains 36,505 pendants after exclusions. Discovery keeps all 37,439 ordinary level-one KHP-01 pendants, including null and nonempty ordinary classification codes. This matters for KH0049, whose 108 classifications are null. No tops, markers, detached cords or descendants enter ordinary comparisons. No missing value is imputed. {sql_note} This is an author's integrity check. KHP-07 must still verify the raw data independently.
2. **Copies.** P denotes ordinary pendants, G recorded cluster sums, X sums by recorded cluster position and B sums by column in inferred complete bands. Inverted value postings screen P/P and G/G in both orientations. Exact Mode A maximizes the gapped sum of log₂(1 + value) via the existing weighted subsequence engine. A consecutive-word check also searches the positive streams. Exact tests require six distinct amounts above one, at least two distinct multi-digit amounts and both an increase and a decrease. Unit amounts cannot supply the six values. The control tolerance envelope was not searched for discovery.
3. **Feeding.** Exact same-index tests use P/P, G/P, G/G, X/P, X/G, B/P and B/G with either target direction. Translation searches align P or G to P or cluster leaders at every offset, counting distinct equal amounts. Gapped G to all P and G to leaders are additional views. Coordinates are ordinary-array positions, with original ordinals retained below. Same-site, archive, museum or registry-collection combinations of two and three feeders use an inverted sum and residual join for P/P, G/G and G/P, forward at native indices, through the shortest vector. Every contributing feeder must have a positive observation. These constraints do not test arbitrary resegmentation, per-feeder offsets or four-way combinations.
4. **Fixed tests.** A seeded replay uses a uniform permutation of the target's positive values with zeros and blanks fixed. A gapped comparison may discard nonparticipating positions because their removal leaves a uniformly random relative order. The indexed score uses the same information weights at fixed coordinates. Every translation draw rescans all offsets. The null accepts even monotonic ties. MC p = (hits + 1)/(draws + 1). The first 50 overall and the first 50 outside the relationship exclusions were selected by smallest analytic bound, then information score. Additional views include leading color results, any qualifying join and the multi-feeder case. {len(full)} distinct representatives plus {len(aux)} auxiliary view received {total:,} primary draws, at least 100,000 per test, with a fixed million for unlisted bounds below 10⁻⁷. The stress tests and seven structural replications are additional.
5. **Small tails.** For a fixed offset with k distinct hits, let aᵥ count occurrences of v in the source facing eligible target slots and bᵥ its multiplicity among n positive target amounts. Sum the degree-k coefficients of ∏ᵥ(1 + aᵥ bᵥ z) over every offset and divide by the falling factorial (n)ₖ. This union bound pays for every lag. For gapped scores the analogous coefficient uses ∏ᵥ Σₜ C(aᵥ,t)(bᵥ)ₜ zᵗ. Every labeled k-tuple has order probability 1/k! (fixed positions 1/(n)ₖ). Greedily crediting all small hits then the largest remaining values gives a necessary k for each score. Each magnitude cutoff bounds the same event. A run uses the sum of all length-k word probabilities over both starting positions. For G → heads with all positives shuffled, k distinct hits imply k ordered positions among t occupied heads, giving the injection count times C(t,k)/(n)ₖ. Bounds are conservative for the specified exchangeability model and can be far below finite MC resolution. No tail is extrapolated from zero hits.
6. **Multiplicity.** Raw denotes the smallest tested bound or finite p before correction. The grid-only column uses {GRID:,} directed cells. Full Bonferroni and BH charge {VARIANTS} slots per directed cell (12 copy, 28 indexed, 16 translation, 10 gapped feeder and 7 reserved panel tests) and split the error budget equally with the multi-feeder family. One representative per relation enters BH, with all other cells p = 1. Selecting one direction and dropping the other can only remove rejections. Local denominators include {c["local 2→1 cells per view"]:,} two-source and {c["local 3→1 cells per view"]:,} three-source cells before three views and two p methods, conservatively retaining overlapping groups. BH is descriptive under unknown dependence. The main table compares one selected statistic per cell. Bounds and shuffles can concern different statistics, specifically runs and gapped heads. Sensitivity tests do not select winners.
7. **Scope.** These are exploratory analyses. The cluster-leader comparison was developed after inspecting the ordered screen. Correction covers the implemented alternatives. Further choices by the analyst remain a source of uncertainty. Real rivals and head-only shuffles challenge the broad null. Neither numerical order nor custody supplies independent chronology, historical semantics or archaeological identity.

## Multi-feeder and physical evidence

Only {relation(multi_record)} cleared the multi-feeder information screen. Its {multi_record["hits"]:,}/{multi_record["n"]:,} exceedances give p = {fmt(multi_record["p_mc"])}, corrected p = {fmt(multi_record["p_bonf"])}. Museum custody groups these objects across different or absent findspots. No three-source combination qualified.

The color index extends exact six-pendant words with at least three recorded color strings in either direction. Ranking multiplies the longest such length by log-weighted multiset Dice on non-unit numbers. These descriptive comparisons do not supply a second independent p-value. Numeric p-values below are for the alignment chosen by the numeric screen, without color in the score. Recto/verso describes attachment. S/Z denotes pendant ply. Primary TWIST is reported as stored. Separate spin is absent.

{twins}

Two short terminal patterns survive the seam check for two repeated cycles of period 2–12 and at least one broken primary end. KH0040/KH0360 and KH0360/KH0412 each give only period two. Neither passed numeric screening. They have p = 1 in the grid and no proposed join.

## Prior evidence and claims withheld

The [local registry](../data/benchmarks/known_published_matches.json), [OKR profiles](okr_profile.md), the 16 documented associations, shared accession lots and both NOTES fields were checked. Each reviewed relation was also scanned for explicit opposite KH and investigator aliases. A negative name check cannot exclude references by description or unpublished research. The JSON queue withholds the listed relationships, Santa, KH0242, KH0468, known control links and ambiguous accessions. The two new hypotheses involving UR278 are listed separately from the earlier UR266/275 comparison.

* {citation("Urton 2005")}, figs. 1–3, 6–7 and tables 1–3, with the {citation("KFG bibliography")}, entry 367. The registry omitted the full list. The corresponding AS pairs are 194/195, 159/173, 114/123 and 116/150. The investigator alias AS159 maps to KH0175. KH0159 is AS143. UR6/9/21 are previously related. The brief AS194/195 example concerns subsidiaries and is outside the discovery information gate.
* [Thompson 2024](https://www.tandfonline.com/doi/full/10.1080/00776297.2024.2411789), [Urton and Brezine 2005](https://doi.org/10.1126/science.1113426) and [Medrano and Khosla](https://doi.org/10.1017/laq.2024.5) inform the controls and fragment exclusions. KH0468 is a single OKR record with conflicting accession labels. It cannot provide a blinded two-record fragment trial.
* The December 2026 preprint, {citation("Contreras table 1")}, and {citation("Contreras phase 2C")} already report cross-collection candidates, catalog duplicates and the KH0192 Berlin family. A preprint lead requires the same caution about priority as a journal report. The online {citation("Pachacámac lead")} already discusses KH0132/KH0456 and a disputed reading on KH0456 ordinal 9. Its whole-cluster shuffle below illustrates dependence on the chosen null.

{held}

## Numerical audit

{label}. Results below are ordered by the raw statistic. “Bound” is the weighted order or indexed bound for the specified view. “Run” applies to a contiguous positive subword. “Gapped heads” tests the concentration and order of values among leaders. Its adjacent MC column is the stricter leader-only order permutation. For KH0517 → KH0502 the corresponding all-pendant simulation is in the first table. The multi-feeder row uses the local denominator.

{audited}

## Reproduction and handoff

From `projects/inca-khipu`, run `python3 -m src.matcher.k2k_sweep` and `python3 -m pytest -q tests/test_k2k_sweep.py`. Inputs are `data/processed/khipus_canonical.json.gz`, `data/processed/provenance_summary.json`, and `data/benchmarks/known_published_matches.json`. [The top 30](khp06b_top_candidates.json) are a verification queue. Only the three flagged leads merit priority. Recheck raw knot rows and order, especially the two missing Berlin leaders and the contrasting place codes, inspect field drawings, verify archaeological context and seek prior publication evidence before assigning historical meaning. No Spanish transcription or document match is involved.

{summary}

## Cord-level appendix

Open each entry for its aligned values, current collection and database labels. Brackets give the one-based view index. Each term shows ordinal#SQLite cord ID, amount, exact color strings, attachment and pendant ply. A dagger marks damage. A dash in a reading means missing. Aggregate rows list every contributing cord. Direct agreement counts are matches/comparable singleton pairs. A denominator of zero means inapplicable or unknown. The tables show matched cells only except for the full offsets in the lead sections above.

"""
        + "\n\n".join(dossier(d) for d in full + aux)
        + "\n"
    )


def export(data, records, meta, summary, registry, rows, values, out=REPORTS):
    data["source"] = summary["source"]
    sql_n = check_sql(records, summary)
    correct(data)
    full = [
        enrich(d, records, meta, rows, values) for d in sorted(data["deep"], key=raw_p)
    ]
    aux = [enrich(d, records, meta, rows, values) for d in data["auxiliary"]]
    reserved = {
        x for g in registry["known_inter_khipu_published_groups_okr_nums"] for x in g
    }

    def eligible(d):
        return (
            not d["prior"]
            and not d["note_mentions"]
            and not reserved.intersection(d["hit"]["ids"])
            and "Withhold" not in d["novelty"]
            and len(d["hit"]["ids"]) == 2
        )

    queue = [d for d in full if eligible(d)][:30]
    if len(queue) != 30:
        raise ValueError("Insufficient independent review slots")
    for d in queue:
        d["additional_views"] = [a for a in aux if a["hit"]["ids"] == d["hit"]["ids"]]
        h = d["hit"]
        d["comparison"] = relation(d)
        d["view"] = method(d)
        if d["status"] == "RED_TEAM_ONLY":
            role = d.get("roles", d)
            upper = role.get("upper", h["bound"])
            d["restricted_test"] = {
                "positive_head_shuffle_p": role["p_mc"],
                "bound": upper,
                "bonferroni": min(1.0, 2 * GRID * VARIANTS * upper),
                "interpretation": "Conditional on occupied cluster heads. No independent audit yet.",
            }
        if tuple(h["ids"]) == ("KH0517", "KH0514"):
            d["target_closure"] = closure(records)
        d["raw_basis"] = min(
            [
                (d["p_mc"], "Monte Carlo"),
                (h["bound"], "analytic bound"),
                (h["run_p"], "consecutive word"),
                (h["head_p"], "all-pendant gapped head bound"),
            ]
        )[1]
        d["notes_source"] = [
            f"khipu_main.NOTES, KHIPU_ID={o['khipu_id']}" for o in d["objects"]
        ]
    doc = {
        "task": "KHP-06B",
        "schema": 1,
        "run": "python3 -m src.matcher.k2k_sweep",
        "warning": "Review candidates only. No confirmed novelty, chronology or historical match.",
        "data": summary["source"],
        "input_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (CANON, PROFILE, REGISTRY)
        },
        "raw_db_sha256": summary["input_sha256"]["khipu.db"],
        "sqlite_checked": sql_n,
        "seed": SEED,
        "objects": len(records),
        "excluded": sorted(BAD),
        "counts": data["counts"],
        "correction": data["families"],
        "literature": URLS,
        "definitions": {
            "p_raw": "Smallest pre-correction MC p or permutation upper bound. See raw_basis.",
            "p_bonf": "Full directed grid times variants and two families, capped at 1.",
            "q_bh": "BH on the full directed grid times variants and two families, capped at 1.",
            "p_mc": "Fixed (1 + hits)/(1 + n). G→heads shuffles occupied heads. all_heads_mc shuffles all positives.",
            "roles": "Sensitivity conditioning on occupied cluster-head values and positions.",
            "blocks": "Sensitivity shuffling intact recorded clusters.",
            "hit": "Pairs and runs are zero-based forward view indices. exact uses one-based slots and native cord ordinals.",
            "color": "Longest multi-color seed extension [length, first index, second index, direction] in ascending KH order.",
            "status": "RED_TEAM_ONLY passes the broad screen. SCREEN_ONLY does not pass. All need independent review.",
        },
        "candidates": queue,
    }
    output = report(data, full, aux, records, sql_n)
    machine = json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    out.mkdir(exist_ok=True, parents=True)
    (out / "khp06b_interkhipu_report.md").write_text(output)
    (out / "khp06b_top_candidates.json").write_text(machine)
    print(
        f"Wrote {len(full)} dossiers and {len(queue)} review candidates in {out}",
        flush=True,
    )
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=REPORTS)
    args = parser.parse_args()
    records, strict, meta, summary, registry = inputs()
    rows, values = make_views(records)
    data = screen(records, strict, meta, summary, registry, values)
    deep_tests(data, records, values, 100_000)
    stress(data, records, values)
    export(data, records, meta, summary, registry, rows, values, args.out)


if __name__ == "__main__":
    main()
