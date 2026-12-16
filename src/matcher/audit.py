"""Reconcile the independent OKR extraction with KHP-02 without modifying either."""

import json
from itertools import chain

from . import DATA
from .features import catalog


def santa_audit(records, fixture):
    group = fixture["khipu_bundle"]
    ids = group["bundle_summary"]["okr_nums"]
    (band,) = records["+".join(ids)].bands
    detail = list(chain.from_iterable(k["okr_groups_detail"] for k in group["khipus"]))
    first = [g["cord_values"][0] for g in detail]
    starts = [g["start_cord_ordinal"] for g in detail if g["num_cords_in_group"] == band.m]
    conflicts = []
    for kh in group["khipus"]:
        by_ord = {c.ordinal: c for c in records[kh["okr_num"]].pendants}
        for g in kh["okr_groups_detail"]:
            c = by_ord[g["start_cord_ordinal"]]
            if (c.value or 0) != g["cord_values"][0]:
                conflicts.append((kh["okr_num"], c.ordinal, c.id, c.value, g["cord_values"][0]))
    turns = [r[0].long_turns_reading for r in band.rows]
    return {
        "turns_full": sum(turns),
        "turns_holes": turns.count(0),
        "turns_with_partial": sum(turns) + sum(g[0].long_turns_reading for g in band.partial),
        "period": band.m,
        "full": len(band.rows),
        "partial": [[r[0].ordinal, len(r)] for r in band.partial],
        "spacers": [(c.ordinal, c.color, c.value) for c in band.spacers],
        "same_starts": starts == [r[0].ordinal for r in band.rows],
        "canonical_VR": band.split(),
        "canonical_columns": band.columns,
        "canonical_first_holes": band.holes[0],
        "canonical_first_including_partial": band.columns[0]
        + sum(g[0].value or 0 for g in band.partial),
        "fixture_rows": len(first),
        "fixture_first": sum(first),
        "fixture_first_holes": first.count(0),
        "fixture_first_full": sum(
            x for x, g in zip(first, detail) if g["num_cords_in_group"] == band.m
        ),
        "first_conflicts": conflicts,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            santa_audit(
                catalog(), json.loads((DATA / "benchmarks/santa_valley_1670.json").read_text())
            ),
            indent=2,
        )
    )
