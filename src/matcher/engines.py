"""Pure scoring kernels. All inference and multiplicity handling live in stats/sweep."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .census import Vector
from .features import Band, Tree

TOLERANCES = ("exact", "one", "two", "attrition", "best")


def weights(left, right, tolerance="best"):
    """Match information under a discrete 1/(1+x) magnitude prior.

    A tolerance window of width w spends log2(w) bits. A continuous discount
    breaks ties inside a window. Blanks and coded zero never earn information.
    'best' is the envelope of all four windows, also used in every null draw.
    """
    if tolerance not in TOLERANCES:
        raise ValueError(tolerance)
    x = np.nan_to_num(np.asarray(left, float))[:, None]
    y = np.nan_to_num(np.asarray(right, float))[None, :]
    d = abs(x - y)
    width = np.where(d == 0, 1.0, np.inf)
    if tolerance in ("one", "best"):
        width = np.where((d > 0) & (d <= 1), 3.0, width)
    if tolerance in ("two", "best"):
        width = np.where((d > 0) & (d <= 2), np.minimum(5.0, width), width)
    if tolerance in ("attrition", "best"):
        w = 1 + 2 * np.maximum(1, np.floor(0.03 * y))
        width = np.where((d > 0) & (d <= 0.03 * y), np.minimum(width, w), width)
    return np.where((x > 0) & (y > 0), np.log2(1 + np.minimum(x, y) / width) / (1 + 0.05 * d), 0.0)


def assignment(w):
    """Rectangular maximum-weight Hungarian algorithm with zero-weight dummies."""
    if not w.size or not w.any():
        return ()
    # Remove isolated vertices before the cubic step.
    rows, cols = np.flatnonzero(w.any(1)), np.flatnonzero(w.any(0))
    flip = len(rows) > len(cols)
    if flip:
        return tuple((j, i) for i, j in assignment(w.T))
    cost = (-w[np.ix_(rows, cols)]).tolist()
    n, m = len(rows), len(cols)
    u, v = [0.0] * (n + 1), [0.0] * (m + 1)
    p, way = [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j = 0
        dist, used = [math.inf] * (m + 1), [False] * (m + 1)
        while p[j]:
            used[j] = True
            r = p[j]
            delta = math.inf
            for k in range(1, m + 1):
                if not used[k]:
                    diff = cost[r - 1][k - 1] - u[r] - v[k]
                    if diff < dist[k]:
                        dist[k], way[k] = diff, j
                    if dist[k] < delta:
                        delta, nxt = dist[k], k
            for k in range(m + 1):
                if used[k]:
                    u[p[k]] += delta
                    v[k] -= delta
                else:
                    dist[k] -= delta
            j = nxt
        while j:
            p[j], j = p[way[j]], way[j]
    return tuple(
        (int(rows[p[j] - 1]), int(cols[j - 1]))
        for j in range(1, m + 1)
        if p[j] and cost[p[j] - 1][j - 1] < 0
    )


def ordered(w):
    """Weighted longest common subsequence, with traceback to original indices."""
    rows, cols = np.flatnonzero(w.any(1)), np.flatnonzero(w.any(0))
    if not len(rows):
        return ()
    a = w[np.ix_(rows, cols)]
    i, j = a.shape
    table = np.zeros((i + 1, j + 1))
    for k, row in enumerate(a):
        table[k + 1, 1:] = np.maximum.accumulate(np.maximum(table[k, 1:], table[k, :-1] + row))
    hits = []
    while i and j:
        if table[i, j] == table[i - 1, j]:
            i -= 1
        elif table[i, j] == table[i, j - 1]:
            j -= 1
        else:
            hits.append((int(rows[i - 1]), int(cols[j - 1])))
            i -= 1
            j -= 1
    return tuple(reversed(hits))


@dataclass(frozen=True)
class Alignment:
    score: float
    pairs: tuple
    method: str


def align(w, method="both"):
    if method not in ("both", "ordered", "assignment"):
        raise ValueError(method)
    results = []
    for name, fn in (("ordered", ordered), ("assignment", assignment)):
        if method in ("both", name):
            pairs = fn(w)
            s = sum(float(w[i, j]) for i, j in pairs)
            if method == "both" and name == "assignment":
                s *= 0.8
            results.append(Alignment(s, pairs, name))
    return max(results, key=lambda a: a.score)


def vector(left, right, tolerance="best", method="both"):
    return align(weights(left, right, tolerance), method)


def vectors(f):
    """Explicit hypothesis families, including all tested alternate representations."""
    yield "A", Vector("pendants", f.values)
    yield "A", Vector("clusters", f.group_sums)
    yield "A", Vector("tops", tuple(c.value for c in f.tops))
    for attr, part in f.partitions.items():
        for i, op in enumerate(("count", "sum")):
            v = Vector(attr + "/" + op, tuple(x[i] for x in part.values()), tuple(part))
            yield "D", v
            if attr == "color" and op == "sum":
                yield "A", v
    for b in f.bands:
        yield "A", Vector("blocks", tuple(sum(c.value or 0 for c in g) for g in b.rows))
        yield "E", Vector("columns", b.columns)
        yield "E", Vector("blocks+columns", (len(b.rows),) + b.columns)


def feeder_tree(feeders, summary):
    """Preserve each feeder subtotal and the underlying values as separate levels."""
    return Tree(
        summary.name,
        summary.total,
        tuple(
            Tree(
                v.name,
                sum(x or 0 for x in v.values),
                tuple(Tree(str(i), x) for i, x in enumerate(v.values)),
            )
            for v in feeders
        ),
    )


def hierarchy(left, right, tolerance="best"):
    """Only credit a nested match through aligned parents. A root alone scores zero."""
    root = weights([left.total], [right.total], tolerance)[0, 0]
    if not root or not left.children or not right.children:
        return Alignment(0.0, (), "tree")
    w = weights([t.total for t in left.children], [t.total for t in right.children], tolerance)
    for i, j in zip(*np.nonzero(w)):
        a, b = left.children[i], right.children[j]
        if a.children and b.children:
            nested = hierarchy(a, b, tolerance)
            w[i, j] = nested.score
        elif b.children:
            w[i, j] = 0.0
    a = align(w)
    return Alignment(
        float(root + a.score) if len(a.pairs) >= 2 else 0.0, a.pairs, "tree/" + a.method
    )


@dataclass(frozen=True)
class Account:
    count: int
    splits: tuple
    columns: tuple
    holes: tuple
    partial: int = 0
    kind: str = "band"


def accounts(f):
    for b in f.bands:
        yield Account(len(b.rows), (b.split(), b.split("ply")), b.columns, b.holes, len(b.partial))
    # Nonperiodic bunches are also possible entity boundaries. Only use
    # actual OKR clusters, and compare their leading cords without padding.
    groups = tuple(g for g in f.clusters if g)
    if len(groups) >= 2 and not any(groups == b.rows for b in f.bands):
        g = Band(1, groups)
        yield Account(
            len(groups), (g.split(), g.split("ply")), g.columns[:1], g.holes[:1], 0, "cluster"
        )


def partition(parts, target):
    """Exact nonempty labelled subset sum. Return residual, split and original indices."""
    total = sum(parts)
    if len(parts) < 2 or any(x <= 0 or int(x) != x for x in parts):
        raise ValueError("two or more positive integral counts required")
    # Use integer bitsets for ordinary censuses. Sparse DP avoids indexing
    # an enormous bitset when a table contains a few very large amounts.
    if total > 2_000_000 and len(parts) <= 20:
        paths = {0: ()}
        for i, x in enumerate(parts):
            paths.update({k + x: v + (i,) for k, v in paths.items()})
        candidates = set(paths) - {0, total}
    else:
        bits = 1
        history = []
        for x in parts:
            history.append(bits)
            bits |= bits << int(x)
        bits ^= 1 | (1 << int(total))
        a = min(int(total), max(0, int(target[0])))
        below = bits & ((1 << (a + 1)) - 1)
        above = bits >> a
        candidates = set()
        if below:
            candidates.add(below.bit_length() - 1)
        if above:
            candidates.add(a + (above & -above).bit_length() - 1)

    def loss(s):
        return abs(s - target[0]) + abs(total - s - target[1])

    s = min(candidates, key=lambda x: (loss(x), abs(x - target[0]), x))
    if total > 2_000_000 and len(parts) <= 20:
        indices = paths[s]
    else:
        selected, cur = [], int(s)
        for i in reversed(range(len(parts))):
            if not ((history[i] >> cur) & 1):
                selected.append(i)
                cur -= int(parts[i])
        indices = tuple(reversed(selected))
    return loss(s), (s, total - s), indices


@lru_cache(maxsize=12)
def masks(n):
    rows = np.arange(1, 2**n - 1, dtype=np.int32)
    return (rows[:, None] >> np.arange(n, dtype=np.int32)) & 1


def split_errors(parts, target):
    """Return best alternating and unrestricted L1 errors for a batch of rolls."""
    a, b = target
    total = parts.sum(1)
    even = parts[:, ::2].sum(1)
    odd = total - even
    alt = np.minimum(abs(even - a) + abs(odd - b), abs(odd - a) + abs(even - b))
    if parts.shape[1] <= 10:
        # Keep candidate matrices bounded even for high-resolution simulations.
        best = np.full(len(parts), np.inf)
        for block in np.array_split(masks(parts.shape[1]), max(1, 2 ** parts.shape[1] // 64)):
            subs = parts @ block.T
            best = np.minimum(best, (abs(subs - a) + abs(total[:, None] - subs - b)).min(1))
    else:
        best = np.array([partition(tuple(map(int, row)), target)[0] for row in parts])
    return alt, best


def count_fit(account, stated):
    delta = account.count - stated
    # A partial row can explain a shortfall but does not count as a full observation.
    residual = np.where(delta < 0, np.maximum(0, -delta - account.partial), delta)
    return 1 / (1 + residual / max(1, 0.015 * account.count))


def split_fit(account, parts):
    fits = []
    for split in dict.fromkeys(account.splits):
        if not min(split):
            continue
        alt, best = split_errors(parts, split)
        scale = max(1, 0.03 * account.count)
        coverage = sum(split) / account.count
        fits.append(coverage * (0.7 / (1 + alt / scale) + 0.3 / (1 + best / scale)))
    return np.maximum.reduce(fits) if fits else np.zeros(len(parts))


def column_scores(account, tribute, columns=None):
    sums = np.asarray(account.columns if columns is None else columns)
    # Downweight incomplete columns. No imputed zeros, no changing raw totals.
    coverage = 1 - np.asarray(account.holes) / account.count
    quality = coverage / (
        1
        + abs(sums - np.asarray(tribute)[:, None])
        / np.maximum(1, 0.03 * np.asarray(tribute)[:, None])
    )
    # A priori identifier preference, but pay for searching all columns in the null.
    quality[:, 1:] *= 0.8
    return quality


def tribute_fit(account, tribute, columns=None):
    if tribute is None or not account.columns:
        return 0.0
    return column_scores(account, tribute, columns).max(1)


def joint(count, split, tribute):
    """Bounded product, with partial credit for incomplete records."""
    return count * (0.25 + 0.75 * split) * (0.25 + 0.75 * tribute)


def mode_b(account, parts, stated, tribute):
    n = count_fit(account, stated)
    split = split_fit(account, parts)
    money = tribute_fit(account, tribute)
    return joint(n, split, money), n, split, money
