"""KHP-06 search. Every emitted comparison has a null test and full-grid correction."""

from __future__ import annotations

import argparse
import json
import math
import re
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import numpy as np

from . import census, engines, stats
from .engines import (
    accounts,
    column_scores,
    count_fit,
    feeder_tree,
    hierarchy,
    mode_b,
    partition,
    vector,
    vectors,
)
from .features import Tree, catalog
from .stats import adjust, b_null, b_screen, status, tree_null, vector_null

try:
    from scipy.optimize import linear_sum_assignment
except ImportError:
    linear_sum_assignment = None

try:
    from numba import njit
except ImportError:
    njit = None


def _small_draws(table, ix, cutoff):
    """Exact batched decisions for short rows from a table of calibrated edge weights.

    Compute the ordered optimum with one DP row. Only if the 0.8-penalized
    relaxation can change the decision do we need rectangular assignment.
    Hungarian potentials use the same zero dummies as engines.assignment.
    Kept in plain Python for optional compilation, with no fast-math.
    """
    count, n = ix.shape
    m = len(table)
    h, w = min(m, n), max(m, n)
    ok = np.zeros(count, np.bool_)
    dp = np.empty(n + 1)
    cost = np.empty((h, w))
    u = np.empty(h + 1)
    v = np.empty(w + 1)
    p = np.empty(w + 1, np.int32)
    way = np.empty(w + 1, np.int32)
    used = np.empty(w + 1, np.bool_)
    dist = np.empty(w + 1)
    for z in range(count):
        dp[:] = 0.0
        upper = 0.0
        for i in range(m):
            prev = 0.0
            best = 0.0
            for j in range(n):
                edge = table[i, ix[z, j]]
                old = dp[j + 1]
                dp[j + 1] = max(dp[j], old, prev + edge)
                prev = old
                best = max(best, edge)
                if m <= n:
                    cost[i, j] = -edge
                else:
                    cost[j, i] = -edge
            upper += best
        if dp[n] >= cutoff:
            ok[z] = True
            continue
        if 0.8 * upper < cutoff:
            continue
        u[:] = 0.0
        v[:] = 0.0
        p[:] = 0
        for i in range(1, h + 1):
            p[0] = i
            j = 0
            dist[:] = math.inf
            used[:] = False
            while p[j]:
                used[j] = True
                r = p[j]
                delta = math.inf
                nxt = 0
                for k in range(1, w + 1):
                    if not used[k]:
                        diff = cost[r - 1, k - 1] - u[r] - v[k]
                        if diff < dist[k]:
                            dist[k] = diff
                            way[k] = j
                        if dist[k] < delta:
                            delta, nxt = dist[k], k
                for k in range(w + 1):
                    if used[k]:
                        u[p[k]] += delta
                        v[k] -= delta
                    else:
                        dist[k] -= delta
                j = nxt
            while j:
                p[j] = p[way[j]]
                j = way[j]
        score = 0.0
        for j in range(1, w + 1):
            if p[j]:
                score -= cost[p[j] - 1, j - 1]
        ok[z] = 0.8 * score >= cutoff
    return ok


small_draws = njit(_small_draws) if njit else None


def _ordered_relaxation(table, ix, cutoff):
    """Monotone block path. Allow unlimited reuse inside each left block."""
    out = np.zeros(len(ix), np.bool_)
    dp = np.empty(ix.shape[1] + 1)
    for z in range(len(ix)):
        dp[:] = 0.0
        for i in range(len(table)):
            for j in range(ix.shape[1]):
                dp[j + 1] = max(dp[j + 1], dp[j] + table[i, ix[z, j]])
        out[z] = dp[-1] >= cutoff
    return out


ordered_relaxation = njit(_ordered_relaxation) if njit else None


def assignment_bound(table, values):
    """Price scarce left entries once. For ANY nonnegative prices p_i,
    sum(p_i) + sum_j max(0, max_i(w_ij-p_i)) bounds every assignment.
    Optimize prices for expected octave counts. Recompute the bound directly
    so validity is independent of convergence or of the actual draw law.
    """
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    w, counts = np.unique(table, axis=0, return_counts=True)
    freq = np.zeros(w.shape[1])
    for t in values:
        if t:
            low = 1 << (int(t).bit_length() - 1)
            freq[low : 2 * low] += 1 / low
    i, j = np.nonzero(w)
    if not len(i):
        return 0.0, table.max(0)
    rows = np.arange(len(i))
    constraints = coo_matrix(
        (-np.ones(2 * len(i)), (np.r_[rows, rows], np.r_[i, len(w) + j])),
        shape=(len(i), sum(w.shape)),
    )
    fit = linprog(np.r_[counts, freq], A_ub=constraints, b_ub=-w[i, j], method="highs")
    if not fit.success:
        return 0.0, table.max(0)
    prices = np.maximum(0.0, fit.x[: len(w)])
    return float(counts @ prices), np.maximum(0.0, (w - prices[:, None]).max(0))


def exceeds(w, cutoff):
    """Same decision as align(w).score >= cutoff, without tracing back.

    The unconstrained assignment upper-bounds even the unpenalised ordered
    score. Most null draws need no dynamic programming after that bound.
    """
    if linear_sum_assignment is None:
        return engines.align(w).score >= cutoff
    reduced = w[w.any(1)][:, w.any(0)]
    if not reduced.size:
        return 0 >= cutoff
    if len(reduced) > reduced.shape[1]:
        reduced = reduced.T
    rows, cols = linear_sum_assignment(reduced, maximize=True)
    best = float(reduced[rows, cols].sum())
    if 0.8 * best >= cutoff:
        return True
    if best < cutoff:
        return False
    dp = np.zeros(reduced.shape[1] + 1)
    for row in reduced:
        np.maximum.accumulate(np.maximum(dp[1:], dp[:-1] + row), out=dp[1:])
    return dp[-1] >= cutoff


def fast_tree_null(left, right, score, n, rng, sequential=False):
    """Batch shallow simulated siblings and skip impossible root matches.

    Nested cases still use the recursive engine. The sum discrepancy,
    daughter order, ties and the two-child requirement are unchanged.
    """
    if any(t.children for t in right.children):
        return tree_null(left, right, score, n, rng, sequential=sequential)
    x = [t.total for t in left.children]
    y = [t.total for t in right.children]
    delta = right.total - sum(y)

    def simulate(b):
        cells = stats.matched_values(y, b, rng)
        roots = engines.weights([left.total], cells.sum(1) + delta)[0]
        ids = np.flatnonzero(roots)
        flags = np.zeros(b, bool)
        if len(ids):
            w = engines.weights(x, cells[ids].ravel()).reshape(len(x), len(ids), len(y))
            bound = np.minimum(w.max(0).sum(1), w.max(2).sum(0)) + roots[ids]
            for i in np.flatnonzero(bound >= score - 1e-10):
                a = engines.align(w[:, i, :])
                flags[ids[i]] = len(a.pairs) >= 2 and a.score + roots[ids[i]] >= score - 1e-10
        return flags

    return stats.test_draws(simulate, n, sequential)


def surrogate(v, b, rng):
    j = v.derived_total
    if j is None:
        return stats.matched_values(v.values, b, rng)
    left = stats.matched_values(v.values[:j], b, rng)
    rest = stats.matched_values(v.values[j + 1 :], b, rng)
    return np.column_stack((left, left.sum(1), rest))


def fast_vector_null(
    x, v, scale, score, n, rng, seq=False, fixed_position=False, sampler=surrogate, decisions=None
):
    """Replay the optimal alignment and every gap/tolerance on fresh draws.

    Precompute the per-column relaxation for integral rows. This upper bound
    ignores cord reuse. Exact DP and assignment decide all surviving draws.
    """
    if not fixed_position:
        x = tuple(t for t in x if t)
        if v.derived_total is None:
            v = census.Vector(v.name, tuple(t for t in v.values if t))
    y = v.values
    if not x or not y:
        return stats.test_draws(lambda b: np.full(b, score <= 0), n, seq)
    lookup = None
    support = None
    bound_table = None
    if x and y and (not seq or small_draws is not None or len(x) * len(y) >= 200):
        max_y = (
            2
            * max(
                max(int(t or 0) for t in y),
                sum(int(t or 0) for t in y[: v.derived_total])
                if v.derived_total is not None
                else 0,
            )
            + 1
        )
        frac = {float(t or 0) % 1 for t in y} | {0.0}
        if max_y * len(x) * len(frac) < 4_000_000 and (len(frac) == 1 or v.derived_total is None):
            if len(frac) > 1:
                support = np.sort(np.concatenate([np.arange(max_y + 2) + f for f in frac]))
            table = engines.weights(x, (np.arange(max_y) if support is None else support) * scale)
            lookup = table if fixed_position else table.max(0)
            if (
                not fixed_position
                and not seq
                and n >= 50_000
                and len(x) * len(y) >= 700
                and support is None
                and max_y <= 16384
                and ordered_relaxation is not None
                and linear_sum_assignment is not None
            ):
                price, bound_table = assignment_bound(table, y)
                blocks = np.maximum.reduceat(
                    table, np.arange(0, len(x), max(1, len(x) // 12)), axis=0
                )

    def simulate(b):
        draws = sampler(v, b, rng)
        if lookup is not None:
            raw = np.nan_to_num(draws)
            if support is not None:
                ix = np.searchsorted(support, raw)
                if not np.array_equal(support[ix], raw):
                    raise ValueError("unrepresented fractional null draw")
            else:
                ix = raw.astype(int)
            if fixed_position:
                return lookup[np.arange(len(y)), ix].sum(1) >= score - 1e-10
            upper = lookup[ix].sum(1)
            if bound_table is not None:
                upper = np.minimum(upper, price + bound_table[ix].sum(1))
            possible = upper >= score - 1e-10
            if bound_table is not None:
                needs_order = np.flatnonzero(possible & (0.8 * upper < score - 1e-10))
                if len(needs_order):
                    possible[needs_order] = ordered_relaxation(
                        blocks, ix[needs_order], score - 1e-10
                    )
        else:
            possible = np.ones(b, dtype=bool)
        indices = np.flatnonzero(possible)
        if lookup is not None and small_draws is not None and min(len(x), len(y)) <= 64:
            if len(indices):
                possible[indices] = small_draws(table, ix[indices], score - 1e-10)
            return possible
        batch = max(1, 500_000 // (len(x) * len(y)))
        for start in range(0, len(indices), batch):
            sel = indices[start : start + batch]
            if lookup is not None:
                w = table[:, ix[sel]]
            else:
                w = engines.weights(x, (draws[sel] * scale).ravel()).reshape(
                    len(x), len(sel), len(y)
                )
            if fixed_position:
                possible[sel] = np.trace(w, axis1=0, axis2=2) >= score - 1e-10
                continue
            bound = np.minimum(w.max(0).sum(1), w.max(2).sum(0))
            possible[sel] = bound >= score - 1e-10
            for i in np.flatnonzero(possible[sel]):
                possible[sel[i]] = exceeds(w[:, i, :], score - 1e-10)
        return possible

    if decisions is None:
        return stats.test_draws(simulate, n, seq)
    if seq:
        raise ValueError("joint decisions need a fixed budget")

    def record(b):
        hits = simulate(b)
        decisions.append(hits)
        return hits

    return stats.test_draws(record, n)


class Index:
    """Inverted index of values → bitsets of hypotheses. Count possible hits
    before alignment, allowing all four tolerance windows and unlimited reuse.
    Overestimates are safe. The alignment itself never reuses a value.
    """

    def __init__(self, rows):
        self.rows = list(rows)
        self.bits = defaultdict(int)
        for i, (_, v) in enumerate(self.rows):
            for x in set(v.values if isinstance(v, census.Vector) else [v.total]):
                if x:
                    self.bits[x] |= 1 << i
        self.keys = sorted(self.bits)
        self.cache = {}

    def near(self, x):
        if x in self.cache:
            return self.cache[x]
        r = max(2, 0.03 * x)
        lo, hi = bisect_left(self.keys, x - r), bisect_right(self.keys, x + r)
        mask = 0
        for key in self.keys[lo:hi]:
            mask |= self.bits[key]
        self.cache[x] = mask
        return mask

    def find(self, values, minimum):
        at_least = [-1] + [0] * minimum
        for x in values:
            if x:
                hits = self.near(x)
                for k in range(minimum, 0, -1):
                    at_least[k] |= at_least[k - 1] & hits
        mask = at_least[-1]
        while mask:
            bit = mask & -mask
            yield self.rows[bit.bit_length() - 1]
            mask ^= bit


def bundle_trees(f, records):
    """Treat whole feeders as children only when another member has a
    compatible summary cord. Compare complete subtrees with nested census rows.
    """
    if len(f.ids) < 3:
        return
    members = [records[k] for k in f.ids]
    totals = [sum(x.nonzero) for x in members]
    for i, summary in enumerate(members):
        total = sum(totals) - totals[i]
        if total <= 0 or any(not t for j, t in enumerate(totals) if j != i):
            continue
        feeders = [census.Vector(x.name, x.values) for x in members if x != summary]
        for c in (*summary.tops, *summary.pendants):
            if c.value and abs(c.value - total) <= max(2, 0.03 * total):
                yield feeder_tree(feeders, Tree(f"feeders/{summary.name}/{c.id}", c.value))


def dates(f, doc):
    years = re.findall(r"\b[12]\d{3}\b", str(doc.year))
    if not years:
        return None
    known = True
    for p in f.provenance:
        lo, hi = p["earliest_age"], p["latest_age"]
        if not lo or not hi:
            known = False
        elif int(lo[:4]) > int(years[-1]) or int(hi[:4]) < int(years[0]):
            return False
    return True if known else None


def result(f, doc, mode, left, right, score, p, n, structured, **details):
    return dict(
        khipu=f.name,
        evidence=f.evidence,
        document=doc.name,
        mode=mode,
        left=left,
        right=right,
        score=score,
        p_numeric=p,
        draws=n,
        structured=structured,
        geo_match=bool(f.geo & doc.geo) if f.geo and doc.geo else None,
        places=sorted(f.geo),
        document_places=sorted(doc.geo),
        year=doc.year,
        chronology=dates(f, doc),
        catalogers=f.prefixes,
        novel=not f.excluded,
        source=doc.source,
        **details,
    )


def correct(rows, size):
    q, bon = adjust([x["p_numeric"] for x in rows], size)
    for x, a, b in zip(rows, q, bon):
        # A machine scan never certifies a Spanish transcription or an independent audit.
        x.update(
            q=float(a),
            bonferroni=float(b),
            family_size=size,
            status=status(
                x["p_numeric"],
                a,
                x["structured"],
                x["geo_match"],
                x["chronology"],
                False,
                x["novel"],
                False,
            ),
        )
    return sorted(rows, key=lambda x: (x["p_numeric"], -x["score"]))


def vector_grid(index, docs, mode, n, rng, sequential, fast=False):
    for doc in docs:
        for v in doc.vectors:
            size = sum(bool(x) for x in v.values)
            # Two-bin partitions are diagnostics only. A needs at least 3 items.
            minimum = max(3 if mode == "A" else 2, min(6, math.ceil(size * 0.8)))
            if size < minimum:
                continue
            for f, u in index.find(v.values, minimum):
                if (
                    size * 2 < len(u.values)
                    and mode == "A"
                    and sum(bool(x) for x in u.values) > size * 2
                ):
                    continue
                if mode in ("D", "E") and abs(len(u.values) - len(v.values)) > 1:
                    continue
                a = vector(u.values, v.values)
                if len(a.pairs) < minimum or len(a.pairs) < 0.5 * max(
                    size, sum(bool(x) for x in u.values)
                ):
                    continue
                hits = [v.values[j] for i, j in a.pairs if v.values[j] > 1 and u.values[i] > 1]
                if len(set(hits)) < 2:
                    continue
                p, draws = (
                    fast_vector_null(u.values, v, 1, a.score, n, rng, sequential)
                    if fast
                    else vector_null(
                        u.values,
                        v.values,
                        a.score,
                        n,
                        rng,
                        sequential=sequential,
                        derived_total=v.derived_total,
                    )
                )
                yield result(
                    f,
                    doc,
                    mode,
                    u.name,
                    v.name,
                    a.score,
                    p,
                    draws,
                    len(set(hits)) >= 6,
                    method=a.method,
                    pairs=a.pairs,
                    matches=[(u.values[i], v.values[j]) for i, j in a.pairs],
                    labels=[
                        (u.labels[i] if u.labels else i, v.labels[j] if v.labels else j)
                        for i, j in a.pairs
                    ],
                )


def tree_grid(index, docs, n, rng, sequential, fast=False):
    for doc in docs:
        for t in doc.trees:
            for f, u in index.find((t.total,), 1):
                if max(len(u.children), len(t.children)) > 2 * min(
                    len(u.children), len(t.children)
                ):
                    continue
                a = hierarchy(u, t)
                if not a.score or len(a.pairs) * 2 < max(len(u.children), len(t.children)):
                    continue
                nested = any(u.children[i].children and t.children[j].children for i, j in a.pairs)
                if not nested and (len(a.pairs) < 3 and min(u.total, t.total) < 40):
                    continue
                p, draws = (fast_tree_null if fast else tree_null)(
                    u, t, a.score, n, rng, sequential=sequential
                )
                yield result(
                    f,
                    doc,
                    "C",
                    u.name,
                    t.name,
                    a.score,
                    p,
                    draws,
                    nested or len(a.pairs) >= 6,
                    method=a.method,
                    pairs=a.pairs,
                    totals=(u.total, t.total),
                    labels=[(u.children[i].name, t.children[j].name) for i, j in a.pairs],
                    matches=[(u.children[i].total, t.children[j].total) for i, j in a.pairs],
                )


def pool_b(records, docs):
    """Count even incompatible document × object cells in the family.
    Each extra representation and fiscal basis also consumes a test.
    """
    candidates = [(f, a) for f in records.values() for a in accounts(f)]
    groups = defaultdict(list)
    for doc in docs:
        for j, r in enumerate(doc.rolls):
            groups[len(r.parts), bool(r.tribute)].append((doc, j, r))
    size = (len(candidates) + sum(not any(accounts(f)) for f in records.values())) * sum(
        max(1, len(d.rolls)) for d in docs
    )
    return candidates, groups, size


def b_grid(pool, n, rng, sequential):
    candidates, groups, _ = pool
    for (_, money), rolls in groups.items():
        parts = np.array([r.parts for _, _, r in rolls], dtype=np.int64)
        count = np.array([r.stated for _, _, r in rolls])
        tribute = np.array([r.tribute for _, _, r in rolls]) if money else None
        for f, a in candidates:
            # Upper bound on joint score, before the combinatorial split search.
            if not money and not any(min(s) for s in a.splits):
                continue
            ids = np.flatnonzero(count_fit(a, count) >= 0.05)
            if not len(ids):
                continue
            scores = mode_b(a, parts[ids], count[ids], tribute[ids] if money else None)[0]
            for i, score in zip(ids, scores):
                if score < 0.05:
                    continue
                doc, j, r = rolls[i]
                components = {}
                if sequential:
                    p, draws = b_screen(a, r, score, n, rng)
                else:
                    test = b_null(a, r, n, rng)
                    p, draws = test.p_numeric, n
                    components = {
                        "p_count": test.p_count,
                        "p_split": test.p_split,
                        "p_tribute": test.p_tribute,
                    }
                splits = {}
                for key, s in zip(("VR", "SZ"), a.splits):
                    if min(s):
                        alt = sum(r.parts[::2]), sum(r.parts[1::2])
                        err, optimal, indices = partition(r.parts, s)
                        splits[key] = {
                            "observed": s,
                            "alternating": alt,
                            "alternating_l1": min(
                                abs(s[0] - x) + abs(s[1] - y) for x, y in (alt, alt[::-1])
                            ),
                            "best": optimal,
                            "best_l1": err,
                            "first_side_indices": indices,
                        }
                if money:
                    col = int(column_scores(a, [r.tribute]).argmax())
                    components.update(
                        column_ordinal=col + 1, raw_residual=a.columns[col] - r.tribute
                    )
                yield result(
                    f,
                    doc,
                    "B",
                    a.kind,
                    str(j) + "/" + r.basis,
                    float(score),
                    p,
                    draws,
                    bool(len(r.parts) >= 6 and money and splits and a.count >= 6),
                    count=a.count,
                    stated=r.stated,
                    parts=r.parts,
                    tribute=r.tribute,
                    columns=a.columns,
                    holes=a.holes,
                    splits=splits,
                    **components,
                )


def scan(
    records, docs, modes="ABCDE", n=199, seed=1670, sequential=False, fast=False, verbose=False
):
    """Predeclare the grid. Assign p=1 to every screened-out hypothesis.
    n is fixed before scoring. Never extend runs selectively after seeing p.
    """
    if n < 1 or not modes or set(modes) - set("ABCDE") or len(set(modes)) != len(modes):
        raise ValueError("use unique modes A–E and positive --trials")
    docs = list(docs)
    rows, counts, timing = [], Counter(), {}
    for mode in modes:
        start = perf_counter()
        rng = np.random.default_rng([seed, ord(mode)])
        if mode == "B":
            pool = pool_b(records, docs)
            counts[mode] = pool[2]
            rows.extend(b_grid(pool, n, rng, sequential))
        elif mode == "C":
            # Single-artifact trees need testing only once, not again per museum lot.
            trees = (
                (f, t)
                for f in records.values()
                for t in ((*f.trees, *f.nested) if len(f.ids) == 1 else bundle_trees(f, records))
            )
            index = Index(trees)
            counts[mode] = len(index.rows) * sum(len(d.trees) for d in docs)
            rows.extend(tree_grid(index, docs, n, rng, sequential, fast))
        else:
            index = Index(
                (f, v)
                for f in records.values()
                for m, v in vectors(f)
                if m == mode and len(v.values) >= 2
            )
            counts[mode] = len(index.rows) * sum(len(d.vectors) for d in docs)
            rows.extend(vector_grid(index, docs, mode, n, rng, sequential, fast))
        timing[mode] = perf_counter() - start
        if verbose:
            print(mode, counts[mode], len(rows), timing[mode], flush=True)
    return correct(rows, sum(counts.values())), dict(counts), timing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fast", action="store_true", help="batched tree draws and optional SciPy null assignment"
    )
    parser.add_argument("--modes", default="ABCDE")
    parser.add_argument("--seed", type=int, default=1670)
    parser.add_argument(
        "--sequential", action="store_true", help="first-exceedance test with --trials as cap"
    )
    parser.add_argument("--trials", type=int, default=199)
    parser.add_argument("--output", type=Path, required=True, help="new JSON report")
    parser.add_argument(
        "paths", type=Path, nargs="*", help="default: visitas, visitas_granular and visitas_deep"
    )
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    docs = list(census.load(args.paths or None))
    if not docs:
        parser.error("no numeric documents")
    rows, counts, timing = scan(
        catalog(), docs, args.modes, args.trials, args.seed, args.sequential, args.fast, True
    )
    meta = {
        "sequential": args.sequential,
        "fast": args.fast,
        "documents": len(docs),
        "trials": args.trials,
        "seed": args.seed,
        "grid": counts,
        "seconds": timing,
        "rows": len(rows),
        "min_p": 1 / (args.trials + 1),
    }
    with args.output.open("x") as f:
        json.dump(dict(meta, results=rows), f, ensure_ascii=False, allow_nan=False)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
