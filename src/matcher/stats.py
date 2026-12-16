"""Finite Monte Carlo tests. Never return zero or mix provenance into a statistic."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .engines import align, hierarchy, joint, mode_b, tribute_fit, weights
from .features import Tree

ALPHA = 1e-6


def empirical(hits, n):
    if not 0 <= hits <= n:
        raise ValueError("invalid Monte Carlo counts")
    return (hits + 1) / (n + 1)


def adjust(ps, size=None):
    """BH step-up adjusted p and Bonferroni. Omitted/screened cells have p=1."""
    ps = np.asarray(ps, float)
    m = len(ps) if size is None else size
    if m < len(ps) or not np.all((ps >= 0) & (ps <= 1)):
        raise ValueError("invalid family")
    idx = np.argsort(ps)
    q = np.empty_like(ps)
    q[idx] = np.minimum(
        1, np.minimum.accumulate((ps[idx] * m / np.arange(1, len(ps) + 1))[::-1])[::-1]
    )
    return q, np.minimum(1.0, ps * m)


def status(p_numeric, q, structured, geo_match, chronology, audited, novel, source_verified):
    if not structured or p_numeric >= ALPHA or q > 0.05:
        return "SCREEN_ONLY"
    if not novel:
        return "KNOWN_CONTROL"
    if not all((geo_match, chronology, audited, source_verified)):
        return "REVIEW_REQUIRED"
    return "HIGH_CONFIDENCE"


def batches(n, size=4096):
    if n < 1:
        raise ValueError("positive number of simulations required")
    for start in range(0, n, size):
        yield min(n - start, size)


def shuffled(rng, n, width):
    return rng.permuted(np.broadcast_to(np.arange(width), (n, width)), axis=1)


def matched_values(values, n, rng):
    """Conditional log-bin bootstrap, retaining the positive magnitude histogram,
    missing slots and zeros. Counts are uniform integer draws inside each octave.
    Fractional measurements retain their fractional parts.
    """
    x = np.asarray(values, float)
    pos = x > 0
    y = np.broadcast_to(x, (n, len(x))).copy()
    vals = x[pos]
    low = np.exp2(np.floor(np.log2(vals)))
    high = 2 * low
    # Conditional on the original fractional part, sample compatible integers.
    frac = vals % 1
    lo = np.ceil(low - frac).astype(np.int64)
    hi = np.ceil(high - frac).astype(np.int64)
    draws = rng.integers(lo, hi, size=(n, len(vals))) + frac
    y[:, pos] = rng.permuted(draws, axis=1)
    return y


def decoys(roll, n, rng):
    """Keep number of subunits, magnitude bins, stated-minus-named residual,
    and fiscal scale per head. The assessment follows the simulated head count.
    """
    parts = matched_values(roll.parts, n, rng).astype(np.int64)
    stated = np.maximum(1, parts.sum(1) + (roll.stated - sum(roll.parts)))
    tribute = None
    if roll.tribute:
        low = 2.0 ** math.floor(math.log2(roll.tribute / roll.stated))
        tribute = rng.uniform(low, 2 * low, n) * stated
        if float(roll.tribute).is_integer():
            tribute = np.rint(tribute)
    return parts, stated, tribute


def ordered_null(left, right, n, rng, tolerance="best"):
    """Batched LCS permutation. Keep zeros/missing positions fixed, shuffle positives."""
    w = weights(left, right, tolerance)
    # No zero-weight edge can change the optimum. Strip empty rows and
    # columns, since a random order restricted to a subset is still uniform.
    w = w[w.any(1)][:, w.any(0)]
    obs = align(w, "ordered")
    hits = 0
    for b in batches(n):
        perm = shuffled(rng, b, w.shape[1])
        dp = np.zeros((b, w.shape[1] + 1))
        for row in w:
            nxt = np.maximum(dp[:, 1:], dp[:, :-1] + row[perm])
            np.maximum.accumulate(nxt, axis=1, out=dp[:, 1:])
        hits += int(np.sum(dp[:, -1] >= obs.score - 1e-10))
    return obs.score, len(obs.pairs), hits, empirical(hits, n)


def test_draws(simulate, n, sequential=False):
    """Fixed sample or first-exceedance Monte Carlo. In the latter test,
    P(T >= t) <= 1/t by rank symmetry among the first t observations
    (including the original). Report 1/T, or 1/(n+1) if no exceedance.
    The minimum possible p is the same. Never reuse this stopping rule
    with the ordinary fixed-sample (hits+1)/(draws+1) estimate.
    """
    if n < 1:
        raise ValueError("positive budget required")
    done = hits = 0
    batch = 16 if sequential else 1024
    while done < n:
        size = min(batch, n - done)
        flags = simulate(size)
        if sequential and np.any(flags):
            t = done + int(np.argmax(flags)) + 1
            return 1 / t, t
        hits += int(np.sum(flags))
        done += size
        batch = min(4096, 2 * batch)
    return empirical(hits, n), n


def vector_null(
    left,
    right,
    score,
    n,
    rng,
    tolerance="best",
    method="both",
    sequential=False,
    derived_total=None,
):
    """Repeat the order/assignment search for a matched randomized table.

    The identical multiset permutation is uninformative for Hungarian scores.
    It is offered separately for order via ordered_null.
    """

    def simulate(size):
        hits = []
        for b in batches(size, max(1, min(1024, 500_000 // (len(left) * len(right))))):
            if derived_total is None:
                draws = matched_values(right, b, rng)
            else:
                # The demographic subtotal is already a deterministic function
                # of the preceding cells. Do not treat it as another free draw.
                j = derived_total
                demo = matched_values(right[:j], b, rng)
                rest = (
                    matched_values(right[j + 1 :], b, rng)
                    if j + 1 < len(right)
                    else np.empty((b, 0))
                )
                draws = np.column_stack((demo, demo.sum(1), rest))
            w = weights(left, draws.ravel(), tolerance).reshape(len(left), b, len(right))
            # Even without one-to-one constraints, each side can only
            # contribute its best edge. Reject impossible null exceedances in bulk.
            bound = np.minimum(w.max(0).sum(1), w.max(2).sum(0))
            possible = bound >= score - 1e-10
            for j in np.flatnonzero(possible):
                possible[j] = align(w[:, j, :], method).score >= score - 1e-10
            hits.extend(possible)
        return hits

    return test_draws(simulate, n, sequential)


def tree_decoy(tree, rng):
    """Resample children at the same depth and reconstruct each parent.
    Preserve the original recorded discrepancy instead of inventing balance.
    """

    def rebuild(node, amount):
        if not node.children:
            return Tree(node.name, amount)
        cells = [x.total for x in node.children]
        draws = matched_values(cells, 1, rng)[0]
        children = tuple(rebuild(x, v) for x, v in zip(node.children, draws))
        delta = node.total - sum(cells)
        return Tree(node.name, sum(x.total for x in children) + delta, children)

    return rebuild(tree, tree.total)


def tree_null(left, right, score, n, rng, tolerance="best", sequential=False):
    def simulate(size):
        return [
            hierarchy(left, tree_decoy(right, rng), tolerance).score >= score - 1e-10
            for _ in range(size)
        ]

    return test_draws(simulate, n, sequential)


def b_screen(account, roll, score, n, rng):
    def simulate(size):
        return mode_b(account, *decoys(roll, size, rng))[0] >= score - 1e-10

    return test_draws(simulate, n, True)


def random_columns(band, n, rng):
    """Independently rotate observed positive slots per row, retaining every hole."""
    out = np.zeros((n, band.m), dtype=np.int64)
    for row in band.rows:
        x = np.array([c.value or 0 for c in row])
        slots = np.flatnonzero(x)
        if len(slots):
            offsets = rng.integers(len(slots), size=n)
            rotations = np.array([np.roll(x[slots], i) for i in range(len(slots))])
            out[:, slots] += rotations[offsets]
    return out


@dataclass(frozen=True)
class BTest:
    score: float
    n: int
    hits: int
    p_numeric: float
    p_count: float
    p_split: float
    p_tribute: float
    dominating: int
    rotation_hits: int | None
    p_rotation: float | None


def b_null(account, roll, n, rng, band=None):
    """The primary test conditions on the entire artifact. Optional second test
    randomizes within-block phase too. Never substitute it for document specificity.
    """
    args = (
        np.array([roll.parts]),
        np.array([roll.stated]),
        np.array([roll.tribute]) if roll.tribute else None,
    )
    obs = tuple(float(np.ravel(x)[0]) for x in mode_b(account, *args))
    hits = np.zeros(4, dtype=np.int64)
    rotated = dominating = 0
    rotate = band is not None and roll.tribute is not None
    for b in batches(n, 8192):
        parts, stated, tribute = decoys(roll, b, rng)
        scores = mode_b(account, parts, stated, tribute)
        for i, x in enumerate(scores):
            hits[i] += np.count_nonzero(x >= obs[i] - 1e-10) if not np.isscalar(x) else b
        dominating += int(
            np.sum(
                (scores[1] >= obs[1] - 1e-10)
                & (scores[2] >= obs[2] - 1e-10)
                & (scores[3] >= obs[3] - 1e-10)
            )
        )
        if rotate:
            # Rigorous upper bound. Even a perfect column cannot rescue a bad split.
            keep = joint(scores[1], scores[2], 1) >= obs[0] - 1e-10
            if keep.any():
                cols = random_columns(band, int(keep.sum()), rng)
                money = tribute_fit(account, tribute[keep], cols)
                rotated += int(
                    np.sum(joint(scores[1][keep], scores[2][keep], money) >= obs[0] - 1e-10)
                )
    return BTest(
        obs[0],
        n,
        int(hits[0]),
        *(empirical(int(h), n) for h in hits),
        dominating,
        rotated if rotate else None,
        empirical(rotated, n) if rotate else None,
    )
