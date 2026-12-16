"""Published inter-artifact controls. Structural keys are independent of values."""

import itertools
from dataclasses import dataclass

import numpy as np

from .stats import batches, empirical, ordered_null, shuffled


def puruchuco(f, starts):
    """Urton & Brezine (2005) figs 2–3. White starts a triad/tetrad.
    Published sector anchors are ordinal numbers, never expected amounts.
    """
    series = []
    for lo, hi in zip(starts, (*starts[1:], f.pendants[-1].ordinal + 1)):
        rows = []
        for c in f.pendants:
            if lo <= c.ordinal < hi:
                if c.family == "W":
                    rows.append([])
                rows[-1].append(c.value)
        if not (4 <= len(rows) <= 5 and all(3 <= len(x) <= 4 for x in rows)):
            raise ValueError(f"unverified Puruchuco sector {f.name} {lo}..{hi}")
        if len(rows) == 4:
            # Incomplete final sector. Anchor the terminal summary triad at the end.
            rows.insert(-1, [])
        series.append([row[i] if i < len(row) else None for row in rows for i in range(4)])
    return np.array(series, float)


def lluta(large, small):
    """Thompson (2024). Transpose cluster position × marker interval.
    Descendant readings contribute to their own pendant, including blank roots.
    """
    marks = [c.ordinal for c in large.markers if c.color == ("SR", "W")]
    sep = [c.ordinal for c in small.pendants if c.family == "SR"]
    # Position is the source cluster ordinal. Filtering a null classification
    # (e.g. KH0082 ordinal 745) must not advance every subsequent slot.
    left = np.array(
        [
            [
                sum(c.subtree for c in large.pendants if lo < c.ordinal < hi and c.position == i)
                for lo, hi in itertools.pairwise(marks)
            ]
            for i in range(1, len(sep) + 1)
        ]
    )
    width = len(marks) - 1
    right = np.array(
        [[c.subtree for c in small.pendants if lo < c.ordinal <= lo + width] for lo in sep]
    )
    if left.shape != right.shape or left.shape != (7, 10):
        raise ValueError("unverified marker layout")
    return left, right


def concordance(a, b):
    # Smooth bounded closeness, one-count or 3% scale. Never reward two blanks.
    return (np.log2(1 + np.minimum(a, b)) / (1 + abs(a - b) / np.maximum(1, 0.03 * b))).sum(
        axis=(-2, -1)
    )


def indexed_null(left, right, n, rng):
    """Permute complete profiles, preserving row totals and cross-row dependence."""
    a, b = np.nan_to_num(left), np.nan_to_num(right)
    obs = float(concordance(a, b))
    hits = 0
    for size in batches(n):
        perms = shuffled(rng, size, b.shape[1])
        values = concordance(a, b.T[perms].transpose(0, 2, 1))
        hits += int(np.sum(values >= obs - 1e-10))
    return obs, int(np.sum((a > 0) & (b > 0))), hits, empirical(hits, n)


@dataclass(frozen=True)
class Control:
    name: str
    score: float
    pairs: int
    hits: int
    p_numeric: float


def controls(records, n, seed):
    rng = np.random.default_rng(seed)
    results = []
    for x, y in ((300, 310), (301, 305), (303, 304), (491, 503), (492, 504)):
        a, b = (records[f"KH{k:04d}"] for k in (x, y))
        results.append(Control(f"A {a.name} ↔ {b.name}", *ordered_null(a.values, b.values, n, rng)))

    low = puruchuco(records["KH0300"], (1, 21, 39, 57, 77, 97))
    middle = {"KH0301": (14, 34, 53), "KH0305": (14, 34, 54)}
    high = {i: puruchuco(records[i], (13,)) for i in ("KH0303", "KH0304")}
    for kh, bounds in middle.items():
        mid = puruchuco(records[kh], bounds)
        # Compare matched positions without allowing any shifts, across
        # six aligned sectors → central sector and three sectors → one.
        results.append(
            Control(
                "C KH0300 → " + kh, *indexed_null(np.nansum(low, axis=0)[None, :], mid[1:2], n, rng)
            )
        )
        for top, arr in high.items():
            results.append(
                Control(
                    f"C {kh} → {top}", *indexed_null(np.nansum(mid, axis=0)[None, :], arr, n, rng)
                )
            )
    left, right = lluta(records["KH0082"], records["KH0083"])
    results.append(Control("C KH0082 → KH0083", *indexed_null(left, right, n, rng)))
    return results
