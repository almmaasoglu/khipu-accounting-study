"""Visita adapters. Preserve field names, holes, units, nested paths and citations."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

from . import DATA
from .features import Tree, tags

DEMO = ("tributarios", "viejos", "muchachos", "hombres", "mujeres", "total_pop")
PESOS = (
    "tasa_total_pesos",
    "tributo_total_pesos",
    "total_tribute_pesos",
    "tributo_con_costas_pesos",
    "tributo_sin_costas_pesos",
    "plata_total_pesos",
    "plata_pesos",
    "oro_o_plata_pesos",
)


def number(x):
    return x if type(x) in (float, int) and math.isfinite(x) and x >= 0 else None


@dataclass(frozen=True)
class Vector:
    name: str
    values: tuple
    labels: tuple = ()
    derived_total: int | None = None


@dataclass(frozen=True)
class Roll:
    parts: tuple
    stated: float
    tribute: float | None
    basis: str = "stated"


@dataclass(frozen=True)
class Document:
    name: str
    year: object
    geo: frozenset
    source: dict
    vectors: tuple = ()
    rolls: tuple = ()
    trees: tuple = ()


def santa(fixture):
    d = fixture["spanish_colonial_document"]
    a = d["verified_aggregate_totals"]
    units = sorted(d["pachacas"], key=lambda u: u["padron_position"])
    v = Vector(
        "pachacas", tuple(u["named_tributaries"] for u in units), tuple(u["name"] for u in units)
    )
    return Document(
        fixture["benchmark_id"],
        d["year"],
        tags(d["region"], d["settlement"]),
        dict(d["published_edition"], quote=d["explicit_khipu_directive_quote"]),
        (v,),
        (
            Roll(
                v.values,
                a["stated_total_tributaries_in_revisita_text"],
                a["total_assessed_tribute_pesos_integer"],
            ),
        ),
    )


def cells(row):
    fields = {k: number(row.get(k)) for k in DEMO}
    for k, v in (row.get("tribute_items") or {}).items():
        if not k.endswith(("_note", "_raw")):
            fields[k] = number(v)
    return fields


def children(row):
    return [u for u in row.get("sub_units") or () if u.get("category") != "census_observation"]


def lineage(row, key):
    nodes = tuple(lineage(u, key) for u in children(row) if cells(u).get(key) is not None)
    return Tree(row["name"], cells(row).get(key), nodes)


def views(row):
    fields = cells(row)
    kids = children(row)
    vectors, rolls, trees = [], [], []

    def add(name, pairs):
        pairs = list(pairs)
        if sum(bool(x) for k, x in pairs) >= 2:
            values = tuple(x for k, x in pairs)
            labels = tuple(k for k, x in pairs)
            derived = None
            if name in ("demography", "row") and "total_pop" in labels:
                j = labels.index("total_pop")
                if j >= 2 and sum(values[:j]) == values[j]:
                    derived = j
            vectors.append(Vector(name, values, labels, derived))

    demo = [(k, x) for k, x in fields.items() if k in DEMO and x is not None]
    items = [(k, x) for k, x in fields.items() if k not in DEMO and x is not None]
    add("demography", demo)
    add("tribute", items)
    if items and demo:
        add("row", demo + items)
    if (
        len(demo) >= 3
        and fields["total_pop"]
        and sum(v for k, v in demo if k != "total_pop") == fields["total_pop"]
    ):
        trees.append(
            Tree(
                "demography",
                fields["total_pop"],
                tuple(Tree(k, v) for k, v in demo if k != "total_pop"),
            )
        )
    if len(kids) >= 2:
        child_cells = [cells(u) for u in kids]
        for key in dict.fromkeys(k for c in child_cells for k in c):
            col = [c.get(key) for c in child_cells]
            add("children/" + key, zip((u["name"] for u in kids), col))
            if fields.get(key) and all(x is not None for x in col):
                t = lineage(row, key)
                trees.append(Tree(key, t.total, t.children))
        parts = tuple(c["tributarios"] for c in child_cells)
        if all(x and x == int(x) for x in parts):
            count = fields["tributarios"] or sum(parts)
            basis = "stated" if fields["tributarios"] else "row sum"
            for key in PESOS:
                v = fields.get(key)
                if v is None and all(c.get(key) is not None for c in child_cells):
                    v = sum(c[key] for c in child_cells)
                if v:
                    rolls.append(Roll(parts, count, v, basis + "/" + key))
            if not rolls:
                rolls.append(Roll(parts, count, None, basis))
    return tuple(vectors), tuple(rolls), tuple(trees)


def granular(doc, path):
    """KHP-04. Never pool chronology or infer a fiscal link from vector length."""
    rows = []
    for item in doc["vectors"]:
        v = Vector(
            item["label"],
            tuple(number(x["value"]) for x in item["values"]),
            tuple(x["name"] for x in item["values"]),
        )
        dates = re.findall(r"(?<!\d)1[4567]\d{2}(?!\d)", v.name)
        year = "-".join(dates) if dates else doc.get("year")
        rows.append((item, v, year))
    for j, (item, v, year) in enumerate(rows):
        meta = {
            k: doc.get(k)
            for k in (
                "source_citation",
                "source_url",
                "title",
                "granularity_type",
                "verification_tier",
                "source_file",
            )
        }
        meta.update(
            path=str(path),
            unit=item["unit"],
            index=j,
            notes=[x.get("notes") for x in item["values"]],
            stated_total=item.get("stated_total"),
        )
        meta["vector_notes"] = item.get("notes")
        meta["uncertain"] = {
            i: x["uncertain_raw"] for i, x in enumerate(item["values"]) if "uncertain_raw" in x
        }
        place = tags(doc.get("valley_cluster") or doc.get("valley"), doc.get("repartimiento"))
        trees = []
        rolls = []
        total = number(item.get("stated_total"))
        if total and None not in v.values and not item["unit"].startswith("mixed"):
            trees.append(Tree(v.name, total, tuple(Tree(k, x) for k, x in zip(v.labels, v.values))))
            if (
                item["unit"] == "tributarios"
                and len(v.values) > 1
                and all(x > 0 and x == int(x) for x in v.values)
            ):
                for other, w, epoch in rows:
                    amount = number(other.get("stated_total"))
                    if (
                        epoch == year
                        and w.labels == v.labels
                        and other["unit"].startswith("pesos")
                        and amount
                    ):
                        rolls.append(Roll(v.values, total, amount, w.name))
                if not rolls:
                    rolls.append(Roll(v.values, total, None))
        yield Document(
            f"{doc['visita_id']}/vectors/{j}", year, place, meta, (v,), tuple(rolls), tuple(trees)
        )


def parse(doc, path="memory"):
    if "spanish_colonial_document" in doc:
        yield santa(doc)
        return
    if "vectors" in doc:
        yield from granular(doc, path)
        if "units" not in doc:
            return
    if "units" not in doc:
        if "catalog_id" in doc or "total_visita_files" in doc:
            return
        if (
            "catalog_version" in doc
            or "catalog" in Path(path).stem
            or "manifest" in Path(path).stem
        ):
            return
        raise ValueError(f"Unknown census schema in {path}: {list(doc)}")
    totals = doc.get("grand_totals") or {}
    root = dict(totals, name=doc.get("repartimiento", doc.get("title", "")), sub_units=doc["units"])
    for k in DEMO:
        if (totals.get("printed_totals") or {}).get(k) is not None:
            root[k] = totals["printed_totals"][k]
    meta = {
        k: doc.get(k)
        for k in ("source_citation", "source_url", "title", "verification_tier", "source_file")
    }
    meta["path"] = str(path)

    def visit(row, index, year, geo, source):
        year = row.get("year") or row.get("primary_year") or year
        location = tags(row["name"], row.get("valley"), row.get("region"))
        geo = location or geo
        source = dict(source, unit=row["name"], index=index)
        for k in (
            "pdf_page",
            "source_lines",
            "archival_source",
            "arith_status",
            "verified_from",
            "folio",
            "source_page",
            "transcription",
            "source_quote",
            "source_folio",
        ):
            if row.get(k) is not None:
                source[k] = row[k]
        v, b, t = views(row)
        if v or b or t:
            yield Document(str(doc["visita_id"]) + index, year, geo, source, v, b, t)
        for i, kid in enumerate(row.get("sub_units") or ()):
            yield from visit(kid, index + f"/{i}", year, geo, source)

    yield from visit(root, "", doc.get("year"), tags(doc.get("valley"), doc.get("region")), meta)


def files(data=DATA):
    return sorted(
        f
        for folder in ("visitas", "visitas_granular", "visitas_deep")
        for f in (data / "processed" / folder).rglob("*.json")
    )


def load(paths=None):
    for path in files() if paths is None else paths:
        path = Path(path)
        doc = json.loads(path.read_text())
        label = path.relative_to(DATA) if path.is_relative_to(DATA) else path
        for d in doc if isinstance(doc, list) else [doc]:
            yield from parse(d, label)
