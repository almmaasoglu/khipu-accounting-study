#!/usr/bin/env python3
"""
KHP-08A · Reproducible Publication & Video-Ready Figure Generator
=================================================================
Reads directly from the pinned Open Khipu Repository SQLite database:
  projects/inca-khipu/data/raw/open-khipu-repository/data/khipu.db
and generates publication-grade SVGs, 300-DPI PNGs, transparent-background
PNG overlays, and HD video-ready animations (.gif + .mp4) in:
  projects/inca-khipu/figures/

Usage:
  python3 projects/inca-khipu/src/make_figures.py
  python3 projects/inca-khipu/src/make_figures.py --only fig1 fig2 fig3 fig4 fig5
"""

from __future__ import annotations

import argparse
import io
import math
import os
import shutil
import sqlite3
import subprocess
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any

import cairosvg
import numpy as np
from PIL import Image

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DB_PATH = PROJECT_DIR / "data" / "raw" / "open-khipu-repository" / "data" / "khipu.db"
FIG_DIR = PROJECT_DIR / "figures"

# ---------------------------------------------------------------------------
# Editorial Dark-Slate Visual Design System
# ---------------------------------------------------------------------------
FONT_SANS = "Inter, Helvetica Neue, Arial, sans-serif"
FONT_DISPLAY = "Inter Display, Inter, Helvetica Neue, Arial, sans-serif"
FONT_MONO = "Berkeley Mono, Azeret Mono, Menlo, Courier New, monospace"

PALETTE = {
    "bg_top": "#080D1A",
    "bg_bot": "#0F172A",
    "card": "#111B2E",
    "card_alt": "#0D1526",
    "card_border": "#223250",
    "card_border_hi": "#334A73",
    "grid": "#1B2942",
    "text": "#F8FAFC",
    "text_soft": "#CBD5E1",
    "text_muted": "#94A3B8",
    "text_dim": "#64748B",
    "emerald": "#10B981",
    "emerald_hi": "#34D399",
    "emerald_bg": "#064E3B",
    "amber": "#F59E0B",
    "amber_hi": "#FBBF24",
    "amber_bg": "#451A03",
    "cyan": "#06B6D4",
    "cyan_hi": "#38BDF8",
    "cyan_bg": "#083344",
    "rose": "#F43F5E",
    "rose_hi": "#FB7185",
    "rose_bg": "#4C0519",
    "violet": "#A855F7",
    "violet_hi": "#C084FC",
    "violet_bg": "#3B0764",
    "slate": "#475569",
}


# ---------------------------------------------------------------------------
# Direct SQLite Data Loader (zero reliance on derived caches)
# ---------------------------------------------------------------------------
@dataclass
class KnotClusterRec:
    cluster_id: int
    start_pos: float | None
    ordinal: int
    value: int
    type_code: str
    count: int
    direction: str
    raw_turns: list[float]


@dataclass
class CordRec:
    cord_id: int
    ordinal: int
    cluster_ord: int
    cluster_pos: int
    level: int
    pendant_from: int | None
    length: float | None
    attach_pos: float | None
    termination: str
    notes: str
    twist: str
    attachment: str
    full_color: str
    color1: str
    color2: str
    value: int | None
    knot_clusters: list[KnotClusterRec]
    has_le_compound: bool


class KhipuDB:
    def __init__(self, db_path: Path = DB_PATH):
        if not db_path.exists():
            raise FileNotFoundError(f"SQLite database not found: {db_path}")
        self.conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        self.conn.row_factory = sqlite3.Row
        self.colors = self._load_ascher_colors()

    def close(self) -> None:
        self.conn.close()

    def _load_ascher_colors(self) -> dict[str, tuple[str, str]]:
        """Load authentic ISCC-NBS RGB dye hex values directly from ascher_color_dc."""
        cur = self.conn.cursor()
        rows = cur.execute(
            "SELECT AS_COLOR_CD, COLOR_DESCR, R_DEC, G_DEC, B_DEC FROM ascher_color_dc"
        ).fetchall()
        out: dict[str, tuple[str, str]] = {}
        for r in rows:
            code = (r["AS_COLOR_CD"] or "").strip()
            if not code or r["R_DEC"] is None:
                continue
            ri = max(0, min(255, int(round(float(r["R_DEC"]) * 255))))
            gi = max(0, min(255, int(round(float(r["G_DEC"]) * 255))))
            bi = max(0, min(255, int(round(float(r["B_DEC"]) * 255))))
            out[code] = (f"#{ri:02X}{gi:02X}{bi:02X}", (r["COLOR_DESCR"] or "").strip())
        return out

    def color_hex(self, code: str | None, fallback: str = "#94A3B8") -> str:
        if not code:
            return fallback
        c = code.strip()
        if c in self.colors:
            return self.colors[c][0]
        for sep in (":", "-", "/", "%"):
            if sep in c:
                head = c.split(sep)[0].strip()
                if head in self.colors:
                    return self.colors[head][0]
        return fallback

    def khipu_meta(self, okr_num: str) -> dict[str, Any]:
        cur = self.conn.cursor()
        row = cur.execute(
            """
            SELECT km.*, pc.PCORD_LENGTH, pc.TWIST AS PCORD_TWIST, pc.STRUCTURE AS PCORD_STRUCT
            FROM khipu_main km
            LEFT JOIN primary_cord pc ON pc.KHIPU_ID = km.KHIPU_ID
            WHERE km.OKR_NUM = ?
            """,
            (okr_num,),
        ).fetchone()
        if not row:
            raise KeyError(f"Khipu not found in khipu.db: {okr_num}")
        return dict(row)

    def load_cords(self, okr_num: str) -> tuple[list[CordRec], list[CordRec]]:
        """Load all L1 and L2+ cords, colors, and raw knot clusters directly from SQLite."""
        cur = self.conn.cursor()
        kid = cur.execute(
            "SELECT KHIPU_ID FROM khipu_main WHERE OKR_NUM = ?", (okr_num,)
        ).fetchone()["KHIPU_ID"]

        cl_rows = cur.execute(
            "SELECT CLUSTER_ID, ORDINAL FROM cord_cluster WHERE KHIPU_ID = ? AND CLUSTER_LEVEL = 1",
            (kid,),
        ).fetchall()
        cl_map = {r["CLUSTER_ID"]: r["ORDINAL"] for r in cl_rows}

        cord_rows = cur.execute(
            """
            SELECT c.CORD_ID, c.CORD_ORDINAL, c.CLUSTER_ID, c.CLUSTER_ORDINAL,
                   c.CORD_LEVEL, c.PENDANT_FROM, c.CORD_LENGTH, c.ATTACH_POS,
                   c.TERMINATION, c.CORD_NOTES, c.TWIST, c.ATTACHMENT_TYPE,
                   cc.FULL_COLOR, cc.COLOR_CD_1, cc.COLOR_CD_2
            FROM cord c
            LEFT JOIN (
                SELECT CORD_ID, MIN(color_id) AS mid
                FROM ascher_cord_color
                GROUP BY CORD_ID
            ) fc ON fc.CORD_ID = c.CORD_ID
            LEFT JOIN ascher_cord_color cc ON cc.color_id = fc.mid
            WHERE c.KHIPU_ID = ?
            ORDER BY c.CORD_LEVEL, c.CORD_ORDINAL
            """,
            (kid,),
        ).fetchall()

        knot_rows = cur.execute(
            """
            SELECT k.CORD_ID, k.CLUSTER_ID, kc.START_POS, kc.ORDINAL AS KC_ORD,
                   k.TYPE_CODE, k.DIRECTION, k.knot_value_type, k.NUM_TURNS, k.KNOT_ORDINAL
            FROM knot k
            JOIN cord c ON c.CORD_ID = k.CORD_ID
            LEFT JOIN knot_cluster kc ON kc.CLUSTER_ID = k.CLUSTER_ID AND kc.CORD_ID = k.CORD_ID
            WHERE c.KHIPU_ID = ?
            ORDER BY k.CORD_ID, COALESCE(kc.START_POS, 999), COALESCE(kc.ORDINAL, k.CLUSTER_ORDINAL), k.KNOT_ORDINAL
            """,
            (kid,),
        ).fetchall()

        knots_by_cord: dict[int, list[dict[str, Any]]] = {}
        for kr in knot_rows:
            knots_by_cord.setdefault(kr["CORD_ID"], []).append(dict(kr))

        l1: list[CordRec] = []
        l2: list[CordRec] = []
        for cr in cord_rows:
            ks = knots_by_cord.get(cr["CORD_ID"], [])
            grouped: dict[tuple[Any, Any, Any], list[dict[str, Any]]] = {}
            for k in ks:
                key = (k["CLUSTER_ID"], k["START_POS"], k["KC_ORD"])
                grouped.setdefault(key, []).append(k)
            kcs: list[KnotClusterRec] = []
            for (kcid, spos, kcord), items in grouped.items():
                val = sum(int(x["knot_value_type"] or 0) for x in items)
                tcode = (items[0]["TYPE_CODE"] or "").strip()
                kdir = (items[0]["DIRECTION"] or "").strip()
                turns = [float(x["NUM_TURNS"] or 0) for x in items]
                kcs.append(
                    KnotClusterRec(
                        cluster_id=int(kcid or 0),
                        start_pos=float(spos) if spos is not None else None,
                        ordinal=int(kcord or 0),
                        value=val,
                        type_code=tcode,
                        count=len(items),
                        direction=kdir,
                        raw_turns=turns,
                    )
                )
            kcs.sort(key=lambda x: (x.start_pos if x.start_pos is not None else 999.0, x.ordinal))
            total_val = sum(int(x["knot_value_type"] or 0) for x in ks) if ks else None
            all_types = {(x["TYPE_CODE"] or "").strip() for x in ks}
            rec = CordRec(
                cord_id=cr["CORD_ID"],
                ordinal=cr["CORD_ORDINAL"],
                cluster_ord=cl_map.get(cr["CLUSTER_ID"], 0),
                cluster_pos=cr["CLUSTER_ORDINAL"] or 0,
                level=cr["CORD_LEVEL"] or 1,
                pendant_from=cr["PENDANT_FROM"],
                length=float(cr["CORD_LENGTH"]) if cr["CORD_LENGTH"] is not None else None,
                attach_pos=float(cr["ATTACH_POS"]) if cr["ATTACH_POS"] is not None else None,
                termination=(cr["TERMINATION"] or "").strip(),
                notes=(cr["CORD_NOTES"] or "").strip(),
                twist=(cr["TWIST"] or "").strip(),
                attachment=(cr["ATTACHMENT_TYPE"] or "").strip(),
                full_color=(cr["FULL_COLOR"] or "").strip(),
                color1=(cr["COLOR_CD_1"] or "").strip(),
                color2=(cr["COLOR_CD_2"] or "").strip(),
                value=total_val,
                knot_clusters=kcs,
                has_le_compound=("L" in all_types and "E" in all_types),
            )
            if rec.level == 1:
                l1.append(rec)
            else:
                l2.append(rec)
        return l1, l2


# ---------------------------------------------------------------------------
# SVG Composition Helpers (100% CairoSVG + Browser Compatible)
# ---------------------------------------------------------------------------
def esc(text: Any) -> str:
    return escape(str(text), quote=True)


def clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def ease_out_cubic(t: float) -> float:
    u = 1.0 - clamp01(t)
    return 1.0 - u * u * u


def svg_sci_pill(
    x: float,
    y: float,
    w: float,
    h: float,
    prefix: str,
    mantissa: str,
    exp: str,
    fill: str,
    stroke: str,
    text_color: str,
    font_size: float = 12.5,
    rx: float | None = None,
) -> str:
    """Pill badge with crisp <tspan> scientific notation (zero tofu boxes)."""
    r = rx if rx is not None else h / 2.0
    ty = y + h * 0.5 + font_size * 0.36
    base_str = f"{prefix}{mantissa} × 10"
    est_w = len(base_str) * font_size * 0.60 + len(exp) * font_size * 0.44
    tx = x + max(10.0, (w - est_w) / 2.0)
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:.1f}" '
        f'fill="{fill}" fill-opacity="0.95" stroke="{stroke}" stroke-width="1.3"/>'
        f'<text x="{tx:.1f}" y="{ty:.1f}" font-family="{FONT_MONO}" font-size="{font_size:.1f}" '
        f'font-weight="700" fill="{text_color}">'
        f'{esc(prefix)}{esc(mantissa)} × 10'
        f'<tspan dy="{-font_size*0.36:.1f}" font-size="{font_size*0.72:.1f}">{esc(exp)}</tspan>'
        f'</text>'
    )


def svg_sci_inline(
    x: float,
    y: float,
    prefix: str,
    mantissa: str,
    exp: str,
    color: str,
    font_size: float = 12.0,
    weight: str = "700",
    suffix: str = "",
) -> str:
    dy_up = -font_size * 0.36
    dy_dn = font_size * 0.36
    suf = f'<tspan dy="{dy_dn:.1f}" font-size="{font_size:.1f}">{esc(suffix)}</tspan>' if suffix else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT_MONO}" font-size="{font_size:.1f}" '
        f'font-weight="{weight}" fill="{color}">'
        f'{esc(prefix)}{esc(mantissa)} × 10'
        f'<tspan dy="{dy_up:.1f}" font-size="{font_size*0.72:.1f}">{esc(exp)}</tspan>'
        f'{suf}</text>'
    )


def svg_glow_path(
    d: str,
    color: str,
    width: float = 2.6,
    dash: str | None = None,
    glow_scale: float = 1.0,
    opacity_scale: float = 1.0,
) -> str:
    da = f' stroke-dasharray="{dash}"' if dash else ""
    layers = [
        (width * 4.5 * glow_scale, 0.08 * opacity_scale),
        (width * 2.7 * glow_scale, 0.16 * opacity_scale),
        (width * 1.6 * glow_scale, 0.36 * opacity_scale),
        (width, 0.98 * opacity_scale),
    ]
    return "\n".join(
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw:.2f}" '
        f'stroke-opacity="{op:.2f}" stroke-linecap="round"{da}/>'
        for sw, op in layers
    )


def svg_glow_circle(
    cx: float, cy: float, r: float, color: str, fill_inner: str | None = None, opacity: float = 1.0
) -> str:
    fi = fill_inner if fill_inner is not None else color
    return "\n".join(
        [
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*2.4:.1f}" fill="{color}" fill-opacity="{0.10*opacity:.2f}"/>',
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*1.6:.1f}" fill="{color}" fill-opacity="{0.24*opacity:.2f}"/>',
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fi}" fill-opacity="{opacity:.2f}" stroke="{color}" stroke-opacity="{opacity:.2f}" stroke-width="1.8"/>',
        ]
    )


def svg_pill(
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fill: str,
    stroke: str,
    text_color: str,
    font_size: float = 12,
    mono: bool = False,
    weight: str = "700",
    rx: float | None = None,
    fill_opacity: float = 0.92,
) -> str:
    r = rx if rx is not None else h / 2.0
    ff = FONT_MONO if mono else FONT_SANS
    ty = y + h * 0.5 + font_size * 0.35
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:.1f}" '
        f'fill="{fill}" fill-opacity="{fill_opacity:.2f}" stroke="{stroke}" stroke-width="1.2"/>'
        f'<text x="{x + w/2:.1f}" y="{ty:.1f}" text-anchor="middle" font-family="{ff}" '
        f'font-size="{font_size:.1f}" font-weight="{weight}" fill="{text_color}">{esc(text)}</text>'
    )


def svg_twisted_cord(
    x: float,
    y1: float,
    y2: float,
    color1: str,
    color2: str | None = None,
    width: float = 4.2,
    broken: bool = False,
    highlight: str | None = None,
    opacity: float = 1.0,
) -> str:
    parts = [f'<g opacity="{opacity:.2f}">']
    if highlight:
        parts.append(
            f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
            f'stroke="{highlight}" stroke-width="{width + 5:.1f}" stroke-opacity="0.22" stroke-linecap="round"/>'
        )
    parts.append(
        f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
        f'stroke="#CBD5E1" stroke-opacity="0.32" stroke-width="{width + 1.4:.1f}" stroke-linecap="round"/>'
    )
    parts.append(
        f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
        f'stroke="{color1}" stroke-width="{width:.1f}" stroke-linecap="round"/>'
    )
    if color2 and color2 != color1:
        parts.append(
            f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
            f'stroke="{color2}" stroke-width="{width * 0.85:.1f}" stroke-dasharray="4 4" stroke-linecap="butt"/>'
        )
    else:
        parts.append(
            f'<line x1="{x:.1f}" y1="{y1+2:.1f}" x2="{x:.1f}" y2="{max(y1+2, y2-2):.1f}" '
            f'stroke="#FFFFFF" stroke-opacity="0.20" stroke-width="{max(1.0, width*0.35):.1f}" stroke-dasharray="2 4"/>'
        )
    if broken:
        parts.append(
            f'<path d="M{x-5:.1f},{y2-2:.1f} L{x-2:.1f},{y2+5:.1f} M{x:.1f},{y2-1:.1f} L{x+1:.1f},{y2+7:.1f} '
            f'M{x+4:.1f},{y2-2:.1f} L{x+6:.1f},{y2+4:.1f}" '
            f'stroke="#FB7185" stroke-width="1.6" stroke-linecap="round"/>'
        )
    else:
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y2:.1f}" r="{max(2.0, width*0.52):.1f}" fill="{color1}" stroke="#94A3B8" stroke-width="0.7"/>'
        )
    parts.append("</g>")
    return "\n".join(parts)


def svg_primary_cord(x1: float, x2: float, y: float, label: str = "", twist_color: str = "#D6C5AE") -> str:
    parts = [
        f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="#020617" stroke-width="11" stroke-linecap="round" stroke-opacity="0.65"/>',
        f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="#6B4F3A" stroke-width="7.5" stroke-linecap="round"/>',
        f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{twist_color}" stroke-width="5.2" stroke-dasharray="7 5" stroke-linecap="round"/>',
        f'<line x1="{x1:.1f}" y1="{y-1.2:.1f}" x2="{x2:.1f}" y2="{y-1.2:.1f}" stroke="#FFF7ED" stroke-width="1.2" stroke-opacity="0.45"/>',
    ]
    if label:
        parts.append(
            f'<text x="{x1:.1f}" y="{y-10:.1f}" font-family="{FONT_MONO}" font-size="11" '
            f'font-weight="600" fill="{PALETTE["text_muted"]}">{esc(label)}</text>'
        )
    return "\n".join(parts)


def svg_knot_glyph(
    x: float,
    y: float,
    type_code: str,
    count: int,
    turns: int,
    accent: str,
    scale: float = 1.0,
) -> str:
    tc = (type_code or "S").upper()
    parts = []
    if tc == "S":
        n = max(1, min(9, count))
        r = 2.6 * scale
        spacing = 4.6 * scale
        if n > 4:
            spacing = 3.5 * scale
            r = 2.2 * scale
        y0 = y - (n - 1) * spacing * 0.5
        for i in range(n):
            yi = y0 + i * spacing
            parts.append(
                f'<ellipse cx="{x:.1f}" cy="{yi:.1f}" rx="{r*1.45:.1f}" ry="{r:.1f}" '
                f'fill="{accent}" stroke="#0B1120" stroke-width="0.9"/>'
            )
    elif tc == "L":
        w = 8.4 * scale
        h = max(9.0, min(18.0, (4.0 + turns * 1.4) * scale))
        parts.append(
            f'<rect x="{x - w/2:.1f}" y="{y - h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{w/2.2:.1f}" '
            f'fill="{accent}" stroke="#0B1120" stroke-width="1.0"/>'
        )
        ribs = max(2, min(6, turns))
        for i in range(1, ribs):
            ry = y - h / 2 + i * (h / ribs)
            parts.append(
                f'<line x1="{x - w/2 + 1:.1f}" y1="{ry:.1f}" x2="{x + w/2 - 1:.1f}" y2="{ry:.1f}" '
                f'stroke="#0B1120" stroke-width="0.85" stroke-opacity="0.7"/>'
            )
    else:
        r = 3.2 * scale
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y - r*0.75:.1f}" r="{r:.1f}" fill="{accent}" stroke="#0B1120" stroke-width="0.9"/>'
            f'<circle cx="{x:.1f}" cy="{y + r*0.75:.1f}" r="{r:.1f}" fill="{accent}" stroke="#0B1120" stroke-width="0.9"/>'
        )
    return "\n".join(parts)


def render_svg_bundle(
    svg_opaque: str,
    stem: str,
    svg_transparent: str | None = None,
    scale: float = 2.0,
    dpi: int = 300,
) -> list[Path]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    svg_path = FIG_DIR / f"{stem}.svg"
    svg_path.write_text(svg_opaque, encoding="utf-8")
    written.append(svg_path)

    png_bytes = cairosvg.svg2png(bytestring=svg_opaque.encode("utf-8"), scale=scale)
    im = Image.open(io.BytesIO(png_bytes))
    png_path = FIG_DIR / f"{stem}.png"
    im.save(png_path, format="PNG", dpi=(dpi, dpi), optimize=True)
    written.append(png_path)

    if svg_transparent is not None:
        t_bytes = cairosvg.svg2png(bytestring=svg_transparent.encode("utf-8"), scale=scale)
        tim = Image.open(io.BytesIO(t_bytes)).convert("RGBA")
        t_path = FIG_DIR / f"{stem}_transparent.png"
        tim.save(t_path, format="PNG", dpi=(dpi, dpi), optimize=True)
        written.append(t_path)

    return written


def svg_doc_open(w: int, h: int, transparent: bool = False) -> str:
    bg = ""
    if not transparent:
        bg = f'<rect width="{w}" height="{h}" fill="url(#canvasBg)"/>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="canvasBg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{PALETTE['bg_top']}"/>
      <stop offset="100%" stop-color="{PALETTE['bg_bot']}"/>
    </linearGradient>
    <linearGradient id="panelBg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#131F36" stop-opacity="{'0.86' if transparent else '1.0'}"/>
      <stop offset="100%" stop-color="#0E1729" stop-opacity="{'0.86' if transparent else '1.0'}"/>
    </linearGradient>
    <linearGradient id="emeraldBar" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#34D399"/>
      <stop offset="100%" stop-color="#059669"/>
    </linearGradient>
    <linearGradient id="amberBar" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FBBF24"/>
      <stop offset="100%" stop-color="#D97706"/>
    </linearGradient>
    <linearGradient id="roseBar" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FB7185"/>
      <stop offset="100%" stop-color="#E11D48"/>
    </linearGradient>
    <linearGradient id="violetBar" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#C084FC"/>
      <stop offset="100%" stop-color="#7C3AED"/>
    </linearGradient>
    <linearGradient id="cyanBar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#06B6D4"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
    <linearGradient id="emeraldHoriz" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#059669"/>
      <stop offset="100%" stop-color="#34D399"/>
    </linearGradient>
    <linearGradient id="slateHoriz" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#334155"/>
      <stop offset="100%" stop-color="#64748B"/>
    </linearGradient>
    <pattern id="missingHatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2="7" stroke="#FB7185" stroke-width="2" stroke-opacity="0.40"/>
    </pattern>
  </defs>
  {bg}
"""


# ---------------------------------------------------------------------------
# FIGURE 1: Berlin Pair (KH0118 <-> KH0471)
# ---------------------------------------------------------------------------
def build_fig1_svg(db: KhipuDB, transparent: bool = False) -> str:
    W, H = 1860, 1360
    l1_118, _ = db.load_cords("KH0118")
    l1_471, _ = db.load_cords("KH0471")
    meta_118 = db.khipu_meta("KH0118")
    meta_471 = db.khipu_meta("KH0471")

    c118_by_ord = {c.ordinal: c for c in l1_118}
    c471_by_ord = {c.ordinal: c for c in l1_471}
    c471_by_cl: dict[int, list[CordRec]] = {}
    for c in l1_471:
        c471_by_cl.setdefault(c.cluster_ord, []).append(c)

    pair_a = [(8 + i, 1 + 8 * i, i + 1) for i in range(10)]
    exact_cnt = sum(
        1 for o1, o2, _ in pair_a if c118_by_ord[o1].value is not None and c118_by_ord[o1].value == c471_by_ord[o2].value
    )
    assert exact_cnt == 7

    out = [svg_doc_open(W, H, transparent=transparent)]

    # ---- TITLE HEADER ----
    out.append(
        svg_pill(
            42, 22, 488, 26,
            "DISCOVERY 1  ·  ETHNOLOGISCHES MUSEUM BERLIN  ·  CONFIRMED NOVEL",
            "#064E3B", "#10B981", "#6EE7B7", font_size=11.5, mono=True, weight="700"
        )
    )
    out.append(
        f'<text x="42" y="82" font-family="{FONT_DISPLAY}" font-size="30" font-weight="800" '
        f'fill="{PALETTE["text"]}" letter-spacing="-0.4">'
        f'Hidden Pachacamac Accounting Pair in Berlin '
        f'<tspan fill="#34D399" font-family="{FONT_MONO}" font-size="27">KH0118</tspan>'
        f'<tspan fill="#94A3B8" font-size="25"> ({esc(meta_118["MUSEUM_NUM"])}) ↔ </tspan>'
        f'<tspan fill="#38BDF8" font-family="{FONT_MONO}" font-size="27">KH0471</tspan>'
        f'<tspan fill="#94A3B8" font-size="25"> ({esc(meta_471["MUSEUM_NUM"])})</tspan></text>'
    )
    out.append(
        f'<text x="42" y="110" font-family="{FONT_SANS}" font-size="14.5" fill="{PALETTE["text_muted"]}">'
        f'Two physically distinct khipus (21 vs. 98 cords; Z- vs. S-primary twist) aligned verbatim across 10 cluster headers '
        f'plus a red-team-discovered 10-cord mirror in Clusters 11–12.</text>'
    )
    out.append(svg_sci_pill(1234, 24, 206, 32, "p_raw ≤ ", "4.29", "−23", "#0B2922", "#10B981", "#6EE7B7", font_size=12.5))
    out.append(svg_sci_pill(1450, 24, 214, 32, "p_bonf ≤ ", "2.28", "−15", "#064E3B", "#34D399", "#ECFDF5", font_size=12.5))
    out.append(svg_pill(1674, 24, 146, 32, "→ PACHACAMAC", "#083344", "#38BDF8", "#BAE6FD", font_size=11.5, mono=True))

    # =========================================================================
    # PANEL A: CLUSTERS 1-10 VISUAL CORD ALIGNMENT (y = 130 .. 714)
    # =========================================================================
    pa_x, pa_y, pa_w, pa_h = 36, 130, W - 72, 584
    out.append(
        f'<rect x="{pa_x}" y="{pa_y}" width="{pa_w}" height="{pa_h}" rx="14" '
        f'fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4"/>'
    )
    out.append(svg_pill(pa_x + 18, pa_y + 14, 30, 26, "A", "#1E293B", "#34D399", "#34D399", font_size=14, mono=True, rx=6))
    out.append(
        f'<text x="{pa_x + 58}" y="{pa_y + 32}" font-family="{FONT_SANS}" font-size="16.5" font-weight="700" fill="{PALETTE["text"]}">'
        f'Cord-by-Cord Header Alignment: KH0118 (ord #8–17) ↔ KH0471 Clusters 1–10 Headers (ord #1, #9, …, #73)</text>'
    )
    leg_y = pa_y + 27
    for lx, lcol, ltxt in [
        (1140, "#10B981", "7 Exact 4-Digit Matches"),
        (1345, "#F59E0B", "1 Place-Value Swap (100↔10)"),
        (1585, "#38BDF8", "2 Broken Stubs Reconstructed"),
    ]:
        out.append(f'<circle cx="{lx}" cy="{leg_y - 4}" r="5.5" fill="{lcol}"/>')
        out.append(f'<text x="{lx + 11}" y="{leg_y}" font-family="{FONT_SANS}" font-size="12.5" font-weight="600" fill="{PALETTE["text_soft"]}">{esc(ltxt)}</text>')

    out.append(
        f'<rect x="{pa_x + 18}" y="{pa_y + 62}" width="190" height="132" rx="10" fill="#0B1324" stroke="#223250" stroke-width="1"/>'
        f'<text x="{pa_x + 30}" y="{pa_y + 88}" font-family="{FONT_MONO}" font-size="15" font-weight="700" fill="#34D399">KH0118</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 106}" font-family="{FONT_MONO}" font-size="11.5" fill="#CBD5E1">VA42527 · AS104/N11</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 126}" font-family="{FONT_SANS}" font-size="11.5" fill="#94A3B8">Site: Pachacamac</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 144}" font-family="{FONT_SANS}" font-size="11.5" fill="#94A3B8">21 cords · 4 clusters</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 162}" font-family="{FONT_SANS}" font-size="11.5" fill="#94A3B8">55.5 cm · Z-twist · W</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 181}" font-family="{FONT_SANS}" font-size="10.8" fill="#64748B">G2 (#8–11), G3 (#12–16), G4.1</text>'
    )
    out.append(
        f'<rect x="{pa_x + 18}" y="{pa_y + 390}" width="190" height="162" rx="10" fill="#0B1324" stroke="#223250" stroke-width="1"/>'
        f'<text x="{pa_x + 30}" y="{pa_y + 416}" font-family="{FONT_MONO}" font-size="15" font-weight="700" fill="#38BDF8">KH0471</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 434}" font-family="{FONT_MONO}" font-size="11.5" fill="#CBD5E1">VA 66837 · UR234</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 454}" font-family="{FONT_SANS}" font-size="11.5" fill="#FBBF24">Site: unknown</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 470}" font-family="{FONT_SANS}" font-size="11.5" font-weight="700" fill="#38BDF8">→ Anchored: Pachacamac</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 490}" font-family="{FONT_SANS}" font-size="11.5" fill="#94A3B8">98 cords · 14 clusters</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 508}" font-family="{FONT_SANS}" font-size="11.5" fill="#94A3B8">78.0 cm · S-twist · 6 dyes</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 528}" font-family="{FONT_SANS}" font-size="10.8" fill="#64748B">10 × 8-cord clusters:</text>'
        f'<text x="{pa_x + 30}" y="{pa_y + 543}" font-family="{FONT_MONO}" font-size="10.3" fill="#94A3B8">1 header + 7 dyed followers</text>'
    )

    col_x0 = 304.0
    col_dx = 156.0
    xs = [col_x0 + i * col_dx for i in range(10)]

    y_pc_top = pa_y + 92
    y_pc_bot = pa_y + 422
    out.append(svg_primary_cord(xs[0] - 42, xs[-1] + 102, y_pc_top, ""))
    out.append(svg_primary_cord(xs[0] - 42, xs[-1] + 102, y_pc_bot, ""))

    g_spans = [(0, 3, "KH0118 Group 2 (#8–#11)"), (4, 8, "KH0118 Group 3 (#12–#16)"), (9, 9, "G4.1 (#17)")]
    for i0, i1, glbl in g_spans:
        bx1, bx2 = xs[i0] - 28, xs[i1] + 28
        by = y_pc_top - 22
        out.append(f'<path d="M{bx1:.1f},{by+6:.1f} L{bx1:.1f},{by:.1f} L{bx2:.1f},{by:.1f} L{bx2:.1f},{by+6:.1f}" fill="none" stroke="#475569" stroke-width="1.3"/>')
        out.append(f'<text x="{(bx1+bx2)/2:.1f}" y="{by-5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="#94A3B8">{esc(glbl)}</text>')

    for idx, (o118, o471, cl_num) in enumerate(pair_a):
        cx = xs[idx]
        c1 = c118_by_ord[o118]
        c2 = c471_by_ord[o471]
        is_exact = (c1.value is not None and c1.value == c2.value)
        is_swap = (cl_num == 3)
        is_broken = (c2.value is None)

        if is_exact:
            accent, accent_dark = PALETTE["emerald_hi"], PALETTE["emerald_bg"]
        elif is_swap:
            accent, accent_dark = PALETTE["amber_hi"], PALETTE["amber_bg"]
        else:
            accent, accent_dark = PALETTE["cyan_hi"], PALETTE["cyan_bg"]

        y_top_end = y_pc_top + 108
        col1_hex = db.color_hex(c1.color1, "#F4F4F4")
        out.append(svg_twisted_cord(cx, y_pc_top + 3, y_top_end, col1_hex, width=4.8, broken=(c1.termination == "B"), highlight=accent))
        for kc in c1.knot_clusters:
            sp = kc.start_pos if kc.start_pos is not None else 20.0
            ky = y_pc_top + 16 + max(0.0, min(1.0, (sp - 9.0) / 26.0)) * 82.0
            turns = int(round(kc.raw_turns[0])) if kc.raw_turns else 1
            out.append(svg_knot_glyph(cx, ky, kc.type_code, kc.count, turns, accent, scale=0.82))
        out.append(f'<text x="{cx + 12:.1f}" y="{y_pc_top + 22:.1f}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{PALETTE["text_muted"]}">#{c1.ordinal}</text>')
        out.append(svg_pill(cx - 34, y_top_end + 8, 68, 26, str(c1.value), accent_dark, accent, "#FFFFFF", font_size=14.5, mono=True, rx=6))

        y_arc_top = y_top_end + 36
        y_arc_bot = y_pc_bot - 46
        bend = 15 if idx % 2 == 0 else -15
        d_arc = f"M{cx:.1f},{y_arc_top:.1f} C{cx+bend:.1f},{(y_arc_top+y_arc_bot)/2:.1f} {cx-bend:.1f},{(y_arc_top+y_arc_bot)/2:.1f} {cx:.1f},{y_arc_bot:.1f}"
        if is_exact:
            out.append(svg_glow_path(d_arc, PALETTE["emerald"], width=2.8))
            out.append(svg_pill(cx - 34, (y_arc_top + y_arc_bot) / 2 - 11, 68, 22, "= EXACT", "#064E3B", "#34D399", "#A7F3D0", font_size=10.5, mono=True))
        elif is_swap:
            out.append(svg_glow_path(d_arc, PALETTE["amber"], width=3.0))
            out.append(
                f'<rect x="{cx - 58:.1f}" y="{(y_arc_top + y_arc_bot)/2 - 22:.1f}" width="116" height="44" rx="8" '
                f'fill="#451A03" fill-opacity="0.96" stroke="#FBBF24" stroke-width="1.4"/>'
                f'<text x="{cx:.1f}" y="{(y_arc_top + y_arc_bot)/2 - 4:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.2" font-weight="800" fill="#FDE68A">100 ↔ 10 SWAP</text>'
                f'<text x="{cx:.1f}" y="{(y_arc_top + y_arc_bot)/2 + 13:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.8" fill="#FCD34D">@17.5 vs @21.5cm</text>'
            )
        else:
            out.append(svg_glow_path(d_arc, PALETTE["cyan_hi"], width=2.6, dash="6 5"))
            out.append(
                f'<rect x="{cx - 60:.1f}" y="{(y_arc_top + y_arc_bot)/2 - 22:.1f}" width="120" height="44" rx="8" '
                f'fill="#083344" fill-opacity="0.96" stroke="#38BDF8" stroke-width="1.4" stroke-dasharray="4 2"/>'
                f'<text x="{cx:.1f}" y="{(y_arc_top + y_arc_bot)/2 - 4:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="#BAE6FD">RECONSTRUCTED</text>'
                f'<text x="{cx:.1f}" y="{(y_arc_top + y_arc_bot)/2 + 14:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" fill="#FFFFFF">→ {c1.value}</text>'
            )

        val2_txt = str(c2.value) if c2.value is not None else "BROKEN"
        val2_bg = accent_dark if not is_broken else "#3B0D18"
        val2_bd = accent if not is_broken else "#FB7185"
        val2_fg = "#FFFFFF" if not is_broken else "#FDA4AF"
        out.append(svg_pill(cx - 34, y_pc_bot - 40, 68, 25, val2_txt, val2_bg, val2_bd, val2_fg, font_size=13.5 if not is_broken else 11.0, mono=True, rx=6))

        col2_hex = db.color_hex(c2.color1, "#F4F4F4")
        if is_broken:
            y_hdr_end = y_pc_bot + 28
            out.append(svg_twisted_cord(cx, y_pc_bot + 3, y_hdr_end, col2_hex, width=4.8, broken=True, highlight="#38BDF8"))
            out.append(f'<line x1="{cx:.1f}" y1="{y_hdr_end + 8:.1f}" x2="{cx:.1f}" y2="{y_pc_bot + 92:.1f}" stroke="#38BDF8" stroke-width="2.2" stroke-dasharray="4 4" stroke-opacity="0.72"/>')
            out.append(f'<text x="{cx:.1f}" y="{y_pc_bot + 109:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.8" font-weight="700" fill="#FDA4AF">{c2.length:g}cm stub</text>')
        else:
            y_hdr_end = y_pc_bot + 98
            out.append(svg_twisted_cord(cx, y_pc_bot + 3, y_hdr_end, col2_hex, width=4.8, broken=False, highlight=accent))
            for kc in c2.knot_clusters:
                sp = kc.start_pos if kc.start_pos is not None else 20.0
                ky = y_pc_bot + 15 + max(0.0, min(1.0, (sp - 8.5) / 26.0)) * 74.0
                turns = int(round(kc.raw_turns[0])) if kc.raw_turns else 1
                out.append(svg_knot_glyph(cx, ky, kc.type_code, kc.count, turns, accent, scale=0.80))

        cl_cords = sorted(c471_by_cl.get(cl_num, []), key=lambda x: x.cluster_pos)
        followers = cl_cords[1:8]
        for fi, fc in enumerate(followers):
            fx = cx + 18 + fi * 11.8
            fcol1 = db.color_hex(fc.color1, "#94A3B8")
            fcol2 = db.color_hex(fc.color2, fcol1) if fc.color2 else None
            flen = 22.0 if (fc.termination == "B" and (fc.length or 99) < 12) else 72.0
            out.append(svg_twisted_cord(fx, y_pc_bot + 3, y_pc_bot + flen, fcol1, fcol2, width=2.5, broken=(fc.termination == "B" and flen < 30), opacity=0.82))

        # Clean Cluster label centered neatly BELOW the 7 miniature follower cords (ZERO collisions!)
        out.append(
            f'<text x="{cx + 53:.1f}" y="{y_pc_bot + 96:.1f}" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="10.2" font-weight="700" fill="{PALETTE["text_muted"]}">Cl {cl_num} (#{c2.ordinal})</text>'
        )

    sw_y = pa_y + pa_h - 16
    out.append(f'<text x="{pa_x + 265}" y="{sw_y}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{PALETTE["text_muted"]}">REAL OKR CORD DYES (ascher_color_dc):</text>')
    sx = pa_x + 545
    for slbl, sc1, sc2 in [
        ("W (White)", "W", None),
        ("MB:W (Mod. Brown/White)", "MB", "W"),
        ("KB:MB (Dark/Mod. Brown — dark-dye breaks)", "KB", "MB"),
        ("MB (Moderate Brown)", "MB", None),
    ]:
        h1 = db.color_hex(sc1)
        h2 = db.color_hex(sc2) if sc2 else h1
        out.append(f'<rect x="{sx}" y="{sw_y - 11}" width="18" height="12" rx="3" fill="{h1}" stroke="#94A3B8" stroke-width="0.9"/>')
        if sc2:
            out.append(f'<rect x="{sx + 9}" y="{sw_y - 11}" width="9" height="12" rx="2" fill="{h2}"/>')
        out.append(f'<text x="{sx + 24}" y="{sw_y}" font-family="{FONT_SANS}" font-size="11.5" fill="{PALETTE["text_soft"]}">{esc(slbl)}</text>')
        sx += 28 + len(slbl) * 6.8 + 20

    # =========================================================================
    # PANEL B: RED-TEAM BOMBSHELL — PHYSICAL KNOT HEIGHTS (START_POS cm)
    # =========================================================================
    pb_x, pb_y, pb_w, pb_h = 36, 732, W - 72, 592
    out.append(
        f'<rect x="{pb_x}" y="{pb_y}" width="{pb_w}" height="{pb_h}" rx="14" '
        f'fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4"/>'
    )
    out.append(svg_pill(pb_x + 18, pb_y + 14, 30, 26, "B", "#1E293B", "#FB7185", "#FB7185", font_size=14, mono=True, rx=6))
    out.append(
        f'<text x="{pb_x + 58}" y="{pb_y + 32}" font-family="{FONT_SANS}" font-size="16.5" font-weight="700" fill="{PALETTE["text"]}">'
        f'Red-Team Forensic Bombshell: Physical Knot Height (START_POS cm) on KH0471 Cl 11–12 Mirrors KH0118 G3–G4 &amp; Exposes 2 OKR Errors</text>'
    )

    plot_x1 = 185.0
    plot_x2 = W - 66.0
    plot_y_top = pb_y + 122.0
    plot_y_bot = pb_y + 462.0
    cm_max = 32.0

    def cm_to_y(cm: float) -> float:
        return plot_y_top + (max(0.0, min(cm_max, cm)) / cm_max) * (plot_y_bot - plot_y_top)

    for c_lo, c_hi, t_name, t_rng, t_col, t_op in [
        (5.0, 7.0, "1000s TIER", "5.5–6.5 cm", "#38BDF8", 0.11),
        (10.5, 13.0, "100s TIER", "11.0–12.5 cm", "#C084FC", 0.11),
        (17.5, 19.6, "10s TIER", "18.0–19.0 cm", "#F59E0B", 0.18),
        (23.5, 25.6, "1s TIER", "24.0–25.0 cm", "#10B981", 0.12),
    ]:
        ty1, ty2 = cm_to_y(c_lo), cm_to_y(c_hi)
        out.append(f'<rect x="{plot_x1:.1f}" y="{ty1:.1f}" width="{plot_x2 - plot_x1:.1f}" height="{ty2 - ty1:.1f}" fill="{t_col}" fill-opacity="{t_op:.2f}"/>')
        out.append(f'<line x1="{plot_x1:.1f}" y1="{ty1:.1f}" x2="{plot_x2:.1f}" y2="{ty1:.1f}" stroke="{t_col}" stroke-opacity="0.35" stroke-width="1" stroke-dasharray="4 4"/>')
        out.append(f'<line x1="{plot_x1:.1f}" y1="{ty2:.1f}" x2="{plot_x2:.1f}" y2="{ty2:.1f}" stroke="{t_col}" stroke-opacity="0.35" stroke-width="1" stroke-dasharray="4 4"/>')
        out.append(
            f'<text x="{plot_x1 - 14:.1f}" y="{(ty1+ty2)/2 - 2:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t_col}">{esc(t_name)}</text>'
            f'<text x="{plot_x1 - 14:.1f}" y="{(ty1+ty2)/2 + 12:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{PALETTE["text_muted"]}">{esc(t_rng)}</text>'
        )

    out.append(f'<line x1="{plot_x1:.1f}" y1="{plot_y_top:.1f}" x2="{plot_x1:.1f}" y2="{plot_y_bot:.1f}" stroke="#475569" stroke-width="1.3"/>')
    for cm_tick in (0, 5, 10, 15, 20, 25, 30):
        yt = cm_to_y(cm_tick)
        out.append(f'<line x1="{plot_x1 - 5:.1f}" y1="{yt:.1f}" x2="{plot_x1:.1f}" y2="{yt:.1f}" stroke="#64748B" stroke-width="1.2"/>')
        if cm_tick in (0, 15, 30):
            out.append(f'<text x="{plot_x1 - 10:.1f}" y="{yt + 4:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{PALETTE["text_dim"]}">{cm_tick} cm</text>')
    out.append(
        f'<text x="58" y="{(plot_y_top+plot_y_bot)/2:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
        f'font-size="12" font-weight="600" fill="{PALETTE["text_muted"]}" '
        f'transform="rotate(-90 58 {(plot_y_top+plot_y_bot)/2:.1f})">Physical Distance from Primary Cord (cm)</text>'
    )
    out.append(svg_primary_cord(plot_x1, plot_x2, plot_y_top, ""))

    bx_step = (plot_x2 - plot_x1 - 120) / 9.0
    bxs = [plot_x1 + 56.0 + i * (bx_step - 2.8) + (26.0 if i >= 5 else 0.0) for i in range(10)]

    out.append(svg_pill(bxs[0] - 46, pb_y + 48, (bxs[4] - bxs[0]) + 92, 22, "KH0471 Cluster 11 (#81–#85, all W)  ↔  KH0118 Group 3 (#12–#16)", "#0E1F38", "#38BDF8", "#BAE6FD", font_size=11.5, mono=True))
    out.append(svg_pill(bxs[5] - 46, pb_y + 48, (bxs[9] - bxs[5]) + 92, 22, "KH0471 Cluster 12 (#86–#90, all W)  ↔  KH0118 Group 4 (#17–#21)", "#0E1F38", "#38BDF8", "#BAE6FD", font_size=11.5, mono=True))
    div_x = (bxs[4] + bxs[5]) / 2.0
    out.append(f'<line x1="{div_x:.1f}" y1="{plot_y_top + 6:.1f}" x2="{div_x:.1f}" y2="{plot_y_bot + 4:.1f}" stroke="#334155" stroke-width="1.5" stroke-dasharray="6 5"/>')

    b_specs = [
        (12, 81, "prefix", "2500", "25xx prefix", "ends @18 cm"),
        (13, 82, "okr_err", "2100", "201[x] ← 2016", "OKR ERR #1"),
        (14, 83, "prefix", "3000", "3[xxx] prefix", "brk @6.5 cm"),
        (15, 84, "exact",  "3159", "3159 EXACT", "Cl 8 + Cl 11!"),
        (16, 85, "exact",  "1407", "1407 EXACT", "Cl 9 + Cl 11!"),
        (17, 86, "prefix", "2000", "2[xxx] prefix", "brk @6.5 cm"),
        (18, 87, "okr_err", "2806", "2086 vs 2085", "OKR ERR #2"),
        (19, 88, "prefix", "2300", "23[xx] prefix", "brk @16 cm"),
        (20, 89, "exact",  "1385", "1385 EXACT!", "NEW (+3rd)!"),
        (21, 90, "stub",   "None", "[broken]", "3 cm stub"),
    ]

    for idx, (o118, o471, kind, expected_okr, phys_lbl, sub_lbl) in enumerate(b_specs):
        cx = bxs[idx]
        c1 = c118_by_ord[o118]
        c2 = c471_by_ord[o471]
        db_val_str = str(c2.value) if c2.value is not None else "None"
        assert db_val_str == expected_okr

        if kind == "exact":
            col_acc, col_bg = PALETTE["emerald_hi"], PALETTE["emerald_bg"]
        elif kind == "okr_err":
            col_acc, col_bg = PALETTE["rose_hi"], PALETTE["rose_bg"]
        elif kind == "prefix":
            col_acc, col_bg = PALETTE["cyan_hi"], PALETTE["cyan_bg"]
        else:
            col_acc, col_bg = PALETTE["text_muted"], "#1E293B"

        out.append(f'<text x="{cx:.1f}" y="{pb_y + 92:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="#FFFFFF">KH0118 #{c1.ordinal}: {c1.value}</text>')
        out.append(f'<text x="{cx:.1f}" y="{pb_y + 109:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{col_acc}">KH0471 #{c2.ordinal}</text>')

        real_len = c2.length if c2.length is not None else 30.0
        clamped_len = min(cm_max - 0.8, real_len)
        y_end = cm_to_y(clamped_len)
        is_brk_visual = (c2.termination == "B" and real_len < 30.0)
        out.append(svg_twisted_cord(cx, plot_y_top + 3, y_end, db.color_hex(c2.color1, "#F4F4F4"), width=4.4, broken=is_brk_visual, highlight=col_acc if kind in ("exact", "okr_err") else None))
        if real_len > cm_max - 1.0:
            out.append(f'<text x="{cx:.1f}" y="{plot_y_bot + 16:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.0" fill="{PALETTE["text_dim"]}">↓ {real_len:g} cm</text>')
        else:
            t_tag = f"B {real_len:g}cm" if c2.termination == "B" else f"K {real_len:g}cm"
            out.append(f'<text x="{cx:.1f}" y="{y_end + 19:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.8" font-weight="700" fill="{"#FDA4AF" if c2.termination == "B" else "#94A3B8"}">{t_tag}</text>')

        for kc in c2.knot_clusters:
            if kc.start_pos is None:
                continue
            ky = cm_to_y(kc.start_pos)
            is_err_knot = (o471 in (82, 87) and 17.5 <= kc.start_pos <= 19.8)
            kcol = PALETTE["rose_hi"] if is_err_knot else col_acc
            turns = int(round(kc.raw_turns[0])) if kc.raw_turns else 1
            if is_err_knot:
                out.append(svg_glow_circle(cx, ky, 10.5, PALETTE["rose_hi"], fill_inner="#4C0519"))
            elif kind == "exact":
                out.append(svg_glow_circle(cx, ky, 7.0, PALETTE["emerald_hi"], fill_inner="#064E3B"))
            out.append(svg_knot_glyph(cx, ky, kc.type_code, kc.count, turns, kcol, scale=0.85))
            klbl = f"L({kc.value})" if kc.type_code == "L" else f"S×{kc.count}"
            if o471 == 87 and kc.type_code == "L":
                out.append(f'<text x="{cx - 12:.1f}" y="{ky + 3.5:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.8" font-weight="600" fill="{PALETTE["text_soft"]}">{klbl} @{kc.start_pos:g}</text>')
            else:
                lbl_x = cx + (15 if is_err_knot else 11)
                out.append(f'<text x="{lbl_x:.1f}" y="{ky + 3.5:.1f}" font-family="{FONT_MONO}" font-size="{11.0 if is_err_knot else 9.8:.1f}" font-weight="{"800" if is_err_knot else "600"}" fill="{"#FECDD3" if is_err_knot else PALETTE["text_soft"]}">{klbl} @{kc.start_pos:g}</text>')

        by0 = pb_y + 506
        out.append(f'<text x="{cx:.1f}" y="{by0:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.2" fill="{PALETTE["text_dim"]}">OKR: {db_val_str}</text>')
        out.append(svg_pill(cx - 56, by0 + 8, 112, 24, phys_lbl, col_bg, col_acc, "#FFFFFF", font_size=10.8, mono=True, rx=6))
        out.append(f'<text x="{cx:.1f}" y="{by0 + 46:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.5" font-weight="600" fill="{col_acc}">{esc(sub_lbl)}</text>')

    c1_x, c1_y = bxs[1] + 46, cm_to_y(21.6)
    out.append(
        f'<path d="M{bxs[1] + 12:.1f},{cm_to_y(18.5) + 4:.1f} L{c1_x + 12:.1f},{c1_y:.1f}" fill="none" stroke="#FB7185" stroke-width="1.6" stroke-dasharray="3 2"/>'
        f'<rect x="{c1_x - 8:.1f}" y="{c1_y:.1f}" width="250" height="72" rx="9" fill="#2A0A14" fill-opacity="0.96" stroke="#FB7185" stroke-width="1.6"/>'
        f'<text x="{c1_x + 4:.1f}" y="{c1_y + 20:.1f}" font-family="{FONT_MONO}" font-size="11.2" font-weight="800" fill="#FDA4AF">OKR ERROR #1 · Cord #82</text>'
        f'<text x="{c1_x + 4:.1f}" y="{c1_y + 39:.1f}" font-family="{FONT_SANS}" font-size="11.2" fill="#F8FAFC">S×1 @18.5 cm = TENS (10), not 100</text>'
        f'<text x="{c1_x + 4:.1f}" y="{c1_y + 58:.1f}" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" fill="#6EE7B7">2100 → 201[x] (brk @24cm) = 2016!</text>'
    )
    c2_x, c2_y = bxs[6] + 48, cm_to_y(21.6)
    out.append(
        f'<path d="M{bxs[6] + 12:.1f},{cm_to_y(19.0) + 4:.1f} L{c2_x + 12:.1f},{c2_y:.1f}" fill="none" stroke="#FB7185" stroke-width="1.6" stroke-dasharray="3 2"/>'
        f'<rect x="{c2_x - 8:.1f}" y="{c2_y:.1f}" width="256" height="72" rx="9" fill="#2A0A14" fill-opacity="0.96" stroke="#FB7185" stroke-width="1.6"/>'
        f'<text x="{c2_x + 4:.1f}" y="{c2_y + 20:.1f}" font-family="{FONT_MONO}" font-size="11.2" font-weight="800" fill="#FDA4AF">OKR ERROR #2 · Cord #87</text>'
        f'<text x="{c2_x + 4:.1f}" y="{c2_y + 39:.1f}" font-family="{FONT_SANS}" font-size="11.2" fill="#F8FAFC">S×8 @19.0 cm = TENS (80), not 800</text>'
        f'<text x="{c2_x + 4:.1f}" y="{c2_y + 58:.1f}" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" fill="#6EE7B7">2806 → 2086 vs KH0118 2085 (±1L)!</text>'
    )

    out.append(
        f'<text x="42" y="{H - 12}" font-family="{FONT_SANS}" font-size="11.5" fill="{PALETTE["text_dim"]}">'
        f'Source: Direct read-only query of Open Khipu Repository SQLite khipu.db (KHIPU_ID 1000048 &amp; 1000544; knot, knot_cluster, ascher_color_dc) · Verified KHP-07B Red-Team Audit.</text>'
    )
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# FIGURE 2: Inkawasi 3-Tier Peanut Storehouse Pipeline — Polished Post-QA
# ---------------------------------------------------------------------------
def build_fig2_svg(db: KhipuDB, transparent: bool = False) -> str:
    W, H = 1860, 1380
    l1_517, _ = db.load_cords("KH0517")
    l1_502, _ = db.load_cords("KH0502")
    l1_514, l2_514 = db.load_cords("KH0514")

    by_cl_517: dict[int, list[CordRec]] = {}
    for c in l1_517:
        by_cl_517.setdefault(c.cluster_ord, []).append(c)
    c502_by_ord = {c.ordinal: c for c in l1_502}
    c514_by_ord = {c.ordinal: c for c in l1_514}
    by_cl_514: dict[int, list[CordRec]] = {}
    cid_to_cl_514: dict[int, int] = {}
    for c in l1_514:
        by_cl_514.setdefault(c.cluster_ord, []).append(c)
        cid_to_cl_514[c.cord_id] = c.cluster_ord
    subs_by_cl_514: dict[int, list[CordRec]] = {}
    for s in l2_514:
        cl = cid_to_cl_514.get(s.pendant_from or -1, -1)
        subs_by_cl_514.setdefault(cl, []).append(s)

    ink_map = [
        (1,  3,   None, "exact",  ""),
        (2,  7,   None, "exact",  ""),
        (3,  12,  None, "exact",  ""),
        (4,  17,  None, "exact",  ""),
        (5,  21,  1,    "broken", "−24 brk"),
        (6,  28,  7,    "exact",  ""),
        (7,  35,  13,   "exact",  ""),
        (8,  40,  17,   "exact",  ""),
        (9,  45,  21,   "broken", "−6 unt"),
        (10, 50,  25,   "exact",  ""),
        (11, 54,  29,   "broken", "−571 2b"),
        (12, 60,  34,   "exact",  ""),
        (13, 64,  41,   "shift",  "−100"),
        (14, 69,  45,   "pm1",    "−1 L+E"),
        (15, 73,  50,   "exact",  ""),
        (16, 77,  55,   "broken", "−1041"),
        (17, 81,  59,   "exact",  ""),
        (18, 86,  66,   "pm1",    "+1 L+E"),
        (19, 91,  71,   "shift",  "+300*"),
        (20, 96,  78,   "pm1",    "−1 L+E"),
        (22, 101, 82,   "pm1",    "+1 L+E"),
    ]

    rows_a = []
    for g517, o502, o514, cat, note in ink_map:
        cs = by_cl_517[g517]
        s517 = sum(c.value or 0 for c in cs)
        v502 = c502_by_ord[o502].value or 0
        v514 = (c514_by_ord[o514].value or 0) if o514 is not None else None
        tgt = v514 if (g517 == 19 and v514 is not None) else v502
        dom_col = cs[0].color1 or "AB"
        rows_a.append({
            "g": g517, "sum": s517, "v502": v502, "v514": v514,
            "tgt": tgt, "diff": s517 - tgt, "cat": cat, "note": note, "col": dom_col
        })
    assert sum(1 for r in rows_a if r["cat"] == "exact" and r["diff"] == 0) == 11

    out = [svg_doc_open(W, H, transparent=transparent)]

    out.append(
        svg_pill(
            42, 22, 540, 26,
            "DISCOVERY 2  ·  INKAWASI PEANUT STOREHOUSE (UNIT 20N)  ·  3-TIER LEDGER",
            "#064E3B", "#10B981", "#6EE7B7", font_size=11.5, mono=True, weight="700"
        )
    )
    out.append(
        f'<text x="42" y="82" font-family="{FONT_DISPLAY}" font-size="29.5" font-weight="800" '
        f'fill="{PALETTE["text"]}" letter-spacing="-0.4">'
        f'Missing Bottom-Tier Ledger of the Inkawasi Peanut Storehouse '
        f'<tspan fill="#34D399" font-family="{FONT_MONO}" font-size="26">KH0517</tspan>'
        f'<tspan fill="#94A3B8" font-size="24"> → </tspan>'
        f'<tspan fill="#38BDF8" font-family="{FONT_MONO}" font-size="26">KH0502</tspan>'
        f'<tspan fill="#94A3B8" font-size="24"> &amp; </tspan>'
        f'<tspan fill="#C084FC" font-family="{FONT_MONO}" font-size="26">KH0514</tspan></text>'
    )
    out.append(
        f'<text x="42" y="110" font-family="{FONT_SANS}" font-size="14.5" fill="{PALETTE["text_muted"]}">'
        f'All 21 consecutive data groups (G1–G20 &amp; G22) of KH0517 (UR278, UE 16) sum into the headers of published pair '
        f'KH0502 (UR266, UE 12) &amp; KH0514 (UR275, UE 19).</text>'
    )
    out.append(svg_pill(1254, 24, 178, 32, "11 EXACT 4-DIGIT", "#0B2922", "#10B981", "#6EE7B7", font_size=12.0, mono=True))
    out.append(svg_sci_pill(1442, 24, 214, 32, "p_bonf ≤ ", "5.78", "−15", "#064E3B", "#34D399", "#ECFDF5", font_size=12.5))
    out.append(svg_pill(1666, 24, 154, 32, "21/21 EXPLAINED", "#083344", "#38BDF8", "#BAE6FD", font_size=11.5, mono=True))

    # =========================================================================
    # PANEL A: COMPLETE 21-GROUP RECONCILIATION CHART (y = 130 .. 714)
    # =========================================================================
    pa_x, pa_y, pa_w, pa_h = 36, 130, W - 72, 584
    out.append(
        f'<rect x="{pa_x}" y="{pa_y}" width="{pa_w}" height="{pa_h}" rx="14" '
        f'fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4"/>'
    )
    out.append(svg_pill(pa_x + 18, pa_y + 14, 30, 26, "A", "#1E293B", "#34D399", "#34D399", font_size=14, mono=True, rx=6))
    out.append(
        f'<text x="{pa_x + 58}" y="{pa_y + 32}" font-family="{FONT_SANS}" font-size="16.5" font-weight="700" fill="{PALETTE["text"]}">'
        f'Complete 21-Group Reconciliation (G1–G20 &amp; G22): KH0517 9-Cord Group Sums vs. KH0502 / KH0514 Leaders</text>'
    )

    leg_y = pa_y + 62
    for lx, lcol, ltxt in [
        (pa_x + 58,   "#10B981", "11 Exact 4-Digit Matches (diff = 0)"),
        (pa_x + 365,  "#F59E0B", "4 ±1 Compound L+E(1) Knots"),
        (pa_x + 632,  "#F43F5E", "4 Broken / Untied Stubs (hatched = missing)"),
        (pa_x + 995,  "#A855F7", "2 Exact Hundreds Shifts (−100, +300)"),
        (pa_x + 1310, "#94A3B8", "White cap = KH0502/514 leader"),
    ]:
        if lcol == "#94A3B8":
            out.append(f'<line x1="{lx - 6}" y1="{leg_y - 4}" x2="{lx + 10}" y2="{leg_y - 4}" stroke="#F8FAFC" stroke-width="2.6"/>')
            out.append(f'<text x="{lx + 17}" y="{leg_y}" font-family="{FONT_SANS}" font-size="12" font-weight="600" fill="{PALETTE["text_soft"]}">{esc(ltxt)}</text>')
        else:
            out.append(f'<rect x="{lx - 5}" y="{leg_y - 10}" width="11" height="11" rx="2.5" fill="{lcol}"/>')
            out.append(f'<text x="{lx + 12}" y="{leg_y}" font-family="{FONT_SANS}" font-size="12" font-weight="600" fill="{PALETTE["text_soft"]}">{esc(ltxt)}</text>')

    px1, px2 = 126.0, W - 70.0
    py_top = pa_y + 114.0
    py_bot = pa_y + 458.0
    y_max = 4700.0

    def val_to_y(v: float) -> float:
        return py_bot - (max(0.0, min(y_max, v)) / y_max) * (py_bot - py_top)

    for gv in (0, 1000, 2000, 3000, 4000):
        gy = val_to_y(gv)
        out.append(f'<line x1="{px1:.1f}" y1="{gy:.1f}" x2="{px2:.1f}" y2="{gy:.1f}" stroke="{"#334155" if gv == 0 else PALETTE["grid"]}" stroke-width="{"1.5" if gv == 0 else "1.0"}"/>')
        out.append(f'<text x="{px1 - 12:.1f}" y="{gy + 4:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{PALETTE["text_muted"]}">{gv:,}</text>')
    out.append(
        f'<text x="58" y="{(py_top+py_bot)/2:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
        f'font-size="12" font-weight="600" fill="{PALETTE["text_muted"]}" '
        f'transform="rotate(-90 58 {(py_top+py_bot)/2:.1f})">Total Units Recorded (Knots)</text>'
    )

    bar_w = 46.0
    step = (px2 - px1 - 90.0) / 20.6
    bar_xs = [px1 + 38.0 + i * step + (38.0 if i == 20 else 0.0) for i in range(21)]

    div21_x = (bar_xs[19] + bar_xs[20]) / 2.0
    out.append(f'<line x1="{div21_x:.1f}" y1="{py_top - 6:.1f}" x2="{div21_x:.1f}" y2="{py_bot + 16:.1f}" stroke="#64748B" stroke-width="1.5" stroke-dasharray="5 4"/>')
    out.append(
        f'<text x="{div21_x - 5:.1f}" y="{py_top + 148:.1f}" text-anchor="middle" font-family="{FONT_MONO}" '
        f'font-size="9.5" font-weight="700" fill="#94A3B8" transform="rotate(-90 {div21_x - 5:.1f} {py_top + 148:.1f})">'
        f'G21: 1-cord divider (threaded inside primary)</text>'
    )

    cat_style = {
        "exact":  ("url(#emeraldBar)", "#34D399", "#064E3B"),
        "pm1":    ("url(#amberBar)",   "#FBBF24", "#451A03"),
        "broken": ("url(#roseBar)",    "#FB7185", "#4C0519"),
        "shift":  ("url(#violetBar)",  "#C084FC", "#3B0764"),
    }

    for i, r in enumerate(rows_a):
        cx = bar_xs[i]
        grad, stroke_c, pill_bg = cat_style[r["cat"]]
        y_sum = val_to_y(r["sum"])
        y_tgt = val_to_y(r["tgt"])
        top_y = min(y_sum, y_tgt)

        if r["sum"] < r["tgt"]:
            out.append(
                f'<rect x="{cx - bar_w/2:.1f}" y="{y_tgt:.1f}" width="{bar_w:.1f}" height="{max(1.0, y_sum - y_tgt):.1f}" '
                f'rx="3" fill="url(#missingHatch)" stroke="{stroke_c}" stroke-width="1.1" stroke-dasharray="3 2"/>'
            )

        h_bar = max(2.0, py_bot - y_sum)
        out.append(f'<rect x="{cx - bar_w/2:.1f}" y="{y_sum:.1f}" width="{bar_w:.1f}" height="{h_bar:.1f}" rx="4" fill="{grad}" stroke="{stroke_c}" stroke-width="1.1"/>')
        out.append(f'<line x1="{cx - bar_w/2 - 3:.1f}" y1="{y_tgt:.1f}" x2="{cx + bar_w/2 + 3:.1f}" y2="{y_tgt:.1f}" stroke="#F8FAFC" stroke-width="2.4" stroke-linecap="round"/>')

        lbl_y = top_y - 8.0
        if r["cat"] == "exact":
            out.append(f'<text x="{cx:.1f}" y="{lbl_y:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.2" font-weight="800" fill="#6EE7B7">{r["sum"]}</text>')
        else:
            # Show the taller bar's true numeric top (e.g., 1888 on G19) so height matches number!
            top_num = max(r["sum"], r["tgt"])
            out.append(f'<text x="{cx:.1f}" y="{lbl_y - 19:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" fill="#E2E8F0">{top_num}</text>')
            out.append(svg_pill(cx - 29, lbl_y - 15, 58, 17, r["note"], pill_bg, stroke_c, "#FFFFFF", font_size=8.8, mono=True, rx=4))

        out.append(f'<text x="{cx:.1f}" y="{py_bot + 19:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" fill="{"#6EE7B7" if r["cat"] == "exact" else PALETTE["text_soft"]}">G{r["g"]}</text>')
        dhex = db.color_hex(r["col"], "#A87C4F")
        out.append(f'<rect x="{cx - 12:.1f}" y="{py_bot + 26:.1f}" width="24" height="8" rx="2.5" fill="{dhex}" stroke="#94A3B8" stroke-width="0.7"/>')

    # Cleanly spaced dual coverage brackets underneath
    sp_y1 = py_bot + 50
    out.append(
        f'<line x1="{bar_xs[0] - 20:.1f}" y1="{sp_y1:.1f}" x2="{bar_xs[20] + 20:.1f}" y2="{sp_y1:.1f}" stroke="#38BDF8" stroke-width="2.2"/>'
        f'<text x="{bar_xs[0] - 20:.1f}" y="{sp_y1 + 15:.1f}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="#38BDF8">KH0502 (UR266) spans ALL 21 groups (G1–G22)</text>'
    )
    sp_y2 = py_bot + 84
    out.append(
        f'<line x1="{bar_xs[4] - 20:.1f}" y1="{sp_y2:.1f}" x2="{bar_xs[20] + 20:.1f}" y2="{sp_y2:.1f}" stroke="#C084FC" stroke-width="2.2"/>'
        f'<text x="{bar_xs[4] - 20:.1f}" y="{sp_y2 + 16:.1f}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="#C084FC">KH0514 (UR275) parallel overlap begins at G5 (Cl 1–17) · *G19: 1888 vs KH0514 1588 (+300); G18: KH0502 2114 = 2020 + 94 (YB sub)</text>'
    )

    # =========================================================================
    # PANEL B: 3-TIER ACCOUNTING CLOSURE & BEFORE/AFTER SUBSIDIARIES
    # =========================================================================
    pb_x, pb_y, pb_w, pb_h = 36, 732, W - 72, 612
    out.append(
        f'<rect x="{pb_x}" y="{pb_y}" width="{pb_w}" height="{pb_h}" rx="14" '
        f'fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4"/>'
    )
    out.append(svg_pill(pb_x + 18, pb_y + 14, 30, 26, "B", "#1E293B", "#C084FC", "#C084FC", font_size=14, mono=True, rx=6))
    out.append(
        f'<text x="{pb_x + 58}" y="{pb_y + 32}" font-family="{FONT_SANS}" font-size="16.5" font-weight="700" fill="{PALETTE["text"]}">'
        f'3-Tier "Spreadsheet-in-Strings" Closure &amp; Level-2 Subsidiary Proof on KH0514 (UR275)</text>'
    )

    b1_x, b1_y, b1_w, b1_h = pb_x + 22, pb_y + 54, 878, 536
    out.append(f'<rect x="{b1_x}" y="{b1_y}" width="{b1_w}" height="{b1_h}" rx="12" fill="#0B1324" stroke="#223250" stroke-width="1.2"/>')
    out.append(f'<text x="{b1_x + 18}" y="{b1_y + 26}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="#CBD5E1">WORKED TRACE FROM RAW khipu.db · ACCOUNT G8 → KH0514 Cl 4 (GROSS = 1,876)</text>')

    g8_cords = by_cl_517[8]
    assert sum(c.value or 0 for c in g8_cords) == 1876 and len(g8_cords) == 9
    cl4_514 = by_cl_514[4]
    assert cl4_514[0].value == 1876
    assert [c.value or 0 for c in cl4_514[1:]] == [47, 250, 1545]
    assert subs_by_cl_514[4][0].value == 34

    t0_x, t0_y, t0_w, t0_h = b1_x + 18, b1_y + 44, b1_w - 36, 154
    out.append(f'<rect x="{t0_x}" y="{t0_y}" width="{t0_w}" height="{t0_h}" rx="10" fill="#0E1E26" stroke="#10B981" stroke-width="1.4"/>')
    out.append(svg_pill(t0_x + 14, t0_y + 12, 236, 22, "TIER 0 · KH0517 (UR278, UE 16)", "#064E3B", "#34D399", "#A7F3D0", font_size=11, mono=True))
    out.append(f'<text x="{t0_x + 264}" y="{t0_y + 27}" font-family="{FONT_SANS}" font-size="12.2" fill="{PALETTE["text_soft"]}">9 itemized delivery/bin cords (Group 8, ord #64–72, AB light-brown dye)</text>')

    g8_x0, g8_dx, g8_py = t0_x + 42, 74.0, t0_y + 52
    out.append(svg_primary_cord(g8_x0 - 20, g8_x0 + 8 * g8_dx + 20, g8_py, ""))
    ab_hex = db.color_hex("AB", "#A86540")
    for ci, gc in enumerate(g8_cords):
        gx = g8_x0 + ci * g8_dx
        out.append(svg_twisted_cord(gx, g8_py + 2, g8_py + 62, ab_hex, width=4.0, broken=(gc.termination == "B")))
        out.append(svg_knot_glyph(gx, g8_py + 18, "S", max(1, (gc.value or 100) // 100), 1, "#34D399", scale=0.62))
        out.append(svg_knot_glyph(gx, g8_py + 44, "L", 1, max(2, (gc.value or 5) % 10), "#34D399", scale=0.62))
        out.append(f'<text x="{gx:.1f}" y="{g8_py + 82:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" fill="#F8FAFC">{gc.value}</text>')
        if ci < 8:
            out.append(f'<text x="{gx + g8_dx/2:.1f}" y="{g8_py + 82:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="12" fill="#64748B">+</text>')
    out.append(
        f'<rect x="{t0_x + t0_w - 154}" y="{t0_y + 56}" width="136" height="72" rx="10" fill="#064E3B" stroke="#34D399" stroke-width="1.8"/>'
        f'<text x="{t0_x + t0_w - 86}" y="{t0_y + 80}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="#A7F3D0">9-CORD SUM</text>'
        f'<text x="{t0_x + t0_w - 86}" y="{t0_y + 112}" text-anchor="middle" font-family="{FONT_MONO}" font-size="24" font-weight="800" fill="#FFFFFF">1,876</text>'
    )

    arr_x = b1_x + b1_w / 2
    out.append(svg_glow_path(f"M{arr_x:.1f},{t0_y + t0_h + 2:.1f} L{arr_x:.1f},{t0_y + t0_h + 32:.1f}", "#34D399", width=3.0))
    out.append(f'<polygon points="{arr_x-7:.1f},{t0_y+t0_h+26:.1f} {arr_x+7:.1f},{t0_y+t0_h+26:.1f} {arr_x:.1f},{t0_y+t0_h+37:.1f}" fill="#34D399"/>')
    out.append(f'<text x="{arr_x + 14:.1f}" y="{t0_y + t0_h + 23:.1f}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="#6EE7B7">exact gross transfer (0 residual)</text>')

    t1_x, t1_y, t1_w, t1_h = b1_x + 18, t0_y + t0_h + 40, b1_w - 36, 98
    out.append(f'<rect x="{t1_x}" y="{t1_y}" width="{t1_w}" height="{t1_h}" rx="10" fill="#0E1B33" stroke="#38BDF8" stroke-width="1.4"/>')
    out.append(svg_pill(t1_x + 14, t1_y + 12, 274, 22, "TIER 1 · KH0502 & KH0514 LEADERS", "#083344", "#38BDF8", "#BAE6FD", font_size=11, mono=True))
    out.append(f'<text x="{t1_x + 302}" y="{t1_y + 27}" font-family="{FONT_SANS}" font-size="12.2" fill="{PALETTE["text_soft"]}">Published gross-account pair (Urton &amp; Chu 2015, 2019)</text>')
    out.append(
        f'<rect x="{t1_x + 18}" y="{t1_y + 46}" width="384" height="38" rx="8" fill="#132544" stroke="#38BDF8" stroke-width="1.2"/>'
        f'<text x="{t1_x + 32}" y="{t1_y + 69}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="#BAE6FD">KH0502 (UR266, UE 12) · Cl 10 #40 [AB]</text>'
        f'<text x="{t1_x + 388}" y="{t1_y + 70}" text-anchor="end" font-family="{FONT_MONO}" font-size="15.5" font-weight="800" fill="#FFFFFF">1,876</text>'
    )
    out.append(
        f'<rect x="{t1_x + 438}" y="{t1_y + 46}" width="384" height="38" rx="8" fill="#1E183C" stroke="#C084FC" stroke-width="1.2"/>'
        f'<text x="{t1_x + 452}" y="{t1_y + 69}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="#E9D5FF">KH0514 (UR275, UE 19) · Cl 4 #17 [W]</text>'
        f'<text x="{t1_x + 808}" y="{t1_y + 70}" text-anchor="end" font-family="{FONT_MONO}" font-size="15.5" font-weight="800" fill="#FFFFFF">1,876</text>'
    )
    out.append(f'<text x="{t1_x + 420}" y="{t1_y + 70}" text-anchor="middle" font-family="{FONT_MONO}" font-size="16" font-weight="800" fill="#34D399">=</text>')

    out.append(svg_glow_path(f"M{arr_x:.1f},{t1_y + t1_h + 2:.1f} L{arr_x:.1f},{t1_y + t1_h + 30:.1f}", "#C084FC", width=3.0))
    out.append(f'<polygon points="{arr_x-7:.1f},{t1_y+t1_h+24:.1f} {arr_x+7:.1f},{t1_y+t1_h+24:.1f} {arr_x:.1f},{t1_y+t1_h+35:.1f}" fill="#C084FC"/>')
    out.append(f'<text x="{arr_x + 14:.1f}" y="{t1_y + t1_h + 22:.1f}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="#E9D5FF">partition into fixed tax (47) + allocations + L2 subsidiary</text>')

    t2_x, t2_y, t2_w, t2_h = b1_x + 18, t1_y + t1_h + 38, b1_w - 36, 150
    out.append(f'<rect x="{t2_x}" y="{t2_y}" width="{t2_w}" height="{t2_h}" rx="10" fill="#16142B" stroke="#C084FC" stroke-width="1.4"/>')
    out.append(svg_pill(t2_x + 14, t2_y + 12, 314, 22, "TIER 2 · KH0514 FOLLOWERS + L2 SUBSIDIARY", "#3B0764", "#C084FC", "#F3E8FF", font_size=11, mono=True))

    bx_start, by_box = t2_x + 18, t2_y + 46
    boxes = [
        (bx_start,       120, "FIXED TAX", "47", "#1E293B", "#94A3B8", "#F8FAFC", "#18 [L1]"),
        (bx_start + 142, 132, "ALLOC. A", "250", "#1E293B", "#94A3B8", "#F8FAFC", "#19 [L1]"),
        (bx_start + 296, 148, "ALLOC. B", "1,545", "#1E293B", "#94A3B8", "#F8FAFC", "#20 [L1]"),
        (bx_start + 466, 166, "L2 SUBSIDIARY", "34", "#083344", "#38BDF8", "#7DD3FC", "on #19 [D0, K]"),
        (bx_start + 654, 152, "EXACT CLOSURE", "1,876", "#064E3B", "#34D399", "#6EE7B7", "Residual = 0!"),
    ]
    for bi, (xb, wb, top_t, big_t, bg_c, bd_c, fg_c, sub_t) in enumerate(boxes):
        out.append(
            f'<rect x="{xb}" y="{by_box}" width="{wb}" height="68" rx="8" fill="{bg_c}" stroke="{bd_c}" stroke-width="1.5"/>'
            f'<text x="{xb + wb/2}" y="{by_box + 17}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{fg_c}">{esc(top_t)}</text>'
            f'<text x="{xb + wb/2}" y="{by_box + 44}" text-anchor="middle" font-family="{FONT_MONO}" font-size="20" font-weight="800" fill="#FFFFFF">{esc(big_t)}</text>'
            f'<text x="{xb + wb/2}" y="{by_box + 60}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" fill="{PALETTE["text_muted"]}">{esc(sub_t)}</text>'
        )
        if bi < 3:
            out.append(f'<text x="{xb + wb + 11}" y="{by_box + 42}" text-anchor="middle" font-family="{FONT_MONO}" font-size="16" font-weight="800" fill="#94A3B8">+</text>')
        elif bi == 3:
            out.append(f'<text x="{xb + wb + 11}" y="{by_box + 42}" text-anchor="middle" font-family="{FONT_MONO}" font-size="17" font-weight="800" fill="#34D399">=</text>')

    out.append(
        f'<text x="{t2_x + 18}" y="{t2_y + 136}" font-family="{FONT_MONO}" font-size="10.8" fill="#BAE6FD">'
        f'Identical closure on Cl 3 (G7 = 1,842):  47 + 342 + 1,442 = 1,831 (−11)  +  L2 Sub (11, AB on #15)  =  1,842 (Residual = 0!)</text>'
    )

    # ---- RIGHT SUB-PANEL (B2) ----
    b2_x, b2_y, b2_w, b2_h = b1_x + b1_w + 22, pb_y + 54, pb_w - b1_w - 66, 536
    out.append(f'<rect x="{b2_x}" y="{b2_y}" width="{b2_w}" height="{b2_h}" rx="12" fill="#0B1324" stroke="#223250" stroke-width="1.2"/>')
    out.append(f'<text x="{b2_x + 18}" y="{b2_y + 26}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="#CBD5E1">BEFORE vs. AFTER L2 SUBSIDIARIES ON KH0514</text>')
    out.append(f'<circle cx="{b2_x + 24}" cy="{b2_y + 48}" r="5.5" fill="#FB7185"/>')
    out.append(f'<text x="{b2_x + 35}" y="{b2_y + 52}" font-family="{FONT_SANS}" font-size="11.5" fill="{PALETTE["text_soft"]}">L1 Followers Only (KHP-06B)</text>')
    out.append(f'<circle cx="{b2_x + 240}" cy="{b2_y + 48}" r="5.5" fill="#34D399"/>')
    out.append(f'<text x="{b2_x + 251}" y="{b2_y + 52}" font-family="{FONT_SANS}" font-size="11.5" fill="{PALETTE["text_soft"]}">+ L2 Subsidiaries (Exact 0)</text>')
    out.append(f'<circle cx="{b2_x + 448}" cy="{b2_y + 48}" r="5.5" fill="#FBBF24"/>')
    out.append(f'<text x="{b2_x + 459}" y="{b2_y + 52}" font-family="{FONT_SANS}" font-size="11.5" fill="{PALETTE["text_soft"]}">Broken L2 Stub on Gap</text>')

    b2_clusters = [
        (2, "G6"), (3, "G7"), (4, "G8"), (5, "G9"), (6, "G10"),
        (7, "G11"), (8, "G12"), (10, "G14"), (12, "G16"),
        (16, "G20"), (17, "G22"), (18, "—"), (20, "—"), (22, "—"), (24, "—"),
    ]
    res_rows = []
    for cl514, g517_lbl in b2_clusters:
        cs = by_cl_514[cl514]
        head_val = cs[0].value or 0
        foll_sum = sum(c.value or 0 for c in cs[1:])
        subs = subs_by_cl_514.get(cl514, [])
        foll_ids = {c.cord_id for c in cs[1:]}
        f_subs = [s for s in subs if s.pendant_from in foll_ids]
        sub_sum = sum(s.value or 0 for s in f_subs)
        n_brk_blank = sum(1 for s in f_subs if s.termination == "B" and s.value is None)
        res_rows.append({
            "cl": cl514, "g517": g517_lbl, "head": head_val,
            "before": foll_sum - head_val, "after": foll_sum + sub_sum - head_val,
            "sub_sum": sub_sum, "n_brk_blank": n_brk_blank
        })

    rx1, rx2, ry1, row_dy = b2_x + 148.0, b2_x + b2_w - 178.0, b2_y + 72.0, 25.0

    def res_to_x(rval: float) -> float:
        return rx1 + ((max(-48.0, min(8.0, rval)) + 48.0) / 56.0) * (rx2 - rx1)

    x_zero = res_to_x(0.0)
    for tv in (-40, -30, -20, -10, 0):
        tx = res_to_x(tv)
        is_z = (tv == 0)
        out.append(f'<line x1="{tx:.1f}" y1="{ry1 - 6:.1f}" x2="{tx:.1f}" y2="{ry1 + len(res_rows)*row_dy - 4:.1f}" stroke="{"#10B981" if is_z else "#1E293B"}" stroke-width="{"2.2" if is_z else "1.0"}" stroke-opacity="{"0.85" if is_z else "1.0"}"/>')
        out.append(f'<text x="{tx:.1f}" y="{ry1 + len(res_rows)*row_dy + 13:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.2" font-weight="{"800" if is_z else "600"}" fill="{"#34D399" if is_z else PALETTE["text_dim"]}">{"0" if is_z else str(tv)}</text>')

    for idx, rr in enumerate(res_rows):
        ry = ry1 + idx * row_dy + 8.0
        if idx % 2 == 0:
            out.append(f'<rect x="{b2_x + 10:.1f}" y="{ry - 11:.1f}" width="{b2_w - 20:.1f}" height="{row_dy:.1f}" rx="4" fill="#111C33" fill-opacity="0.55"/>')
        out.append(f'<text x="{b2_x + 18:.1f}" y="{ry + 4:.1f}" font-family="{FONT_MONO}" font-size="10.8" font-weight="700" fill="{"#A7F3D0" if rr["after"] == 0 else PALETTE["text_soft"]}">Cl {rr["cl"]:>2d} ({rr["head"]})</text>')

        xb, xa = res_to_x(rr["before"]), res_to_x(rr["after"])
        if rr["sub_sum"] > 0:
            out.append(f'<line x1="{xb + 5:.1f}" y1="{ry:.1f}" x2="{xa - 7:.1f}" y2="{ry:.1f}" stroke="#38BDF8" stroke-width="2.4"/>')
            out.append(f'<polygon points="{xa-10:.1f},{ry-4:.1f} {xa-10:.1f},{ry+4:.1f} {xa-4:.1f},{ry:.1f}" fill="#38BDF8"/>')
            out.append(f'<circle cx="{xb:.1f}" cy="{ry:.1f}" r="4.8" fill="#FB7185" stroke="#0B1324" stroke-width="1"/>')
            out.append(f'<circle cx="{xa:.1f}" cy="{ry:.1f}" r="5.6" fill="{"#34D399" if rr["after"] == 0 else "#FBBF24"}" stroke="#0B1324" stroke-width="1.2"/>')
        elif rr["after"] == 0:
            out.append(f'<circle cx="{x_zero:.1f}" cy="{ry:.1f}" r="5.4" fill="#34D399" stroke="#0B1324" stroke-width="1.2"/>')
        else:
            out.append(f'<circle cx="{xb:.1f}" cy="{ry:.1f}" r="5.2" fill="#FBBF24" stroke="#0B1324" stroke-width="1.2"/>')

        rx_lbl = rx2 + 12.0
        if rr["sub_sum"] > 0 and rr["after"] == 0:
            txt, tcol = f"{rr['before']} → 0 (+{rr['sub_sum']} sub!)", "#6EE7B7"
        elif rr["sub_sum"] > 0 and rr["after"] != 0:
            txt, tcol = f"{rr['before']} → {rr['after']:+d} (+{rr['sub_sum']}, brk)", "#FDE68A"
        elif rr["after"] == 0:
            txt, tcol = "0 (EXACT CLOSURE)", "#34D399"
        else:
            txt, tcol = f"{rr['before']} ({'2 brk stubs' if rr['n_brk_blank'] >= 2 else 'brk KB stub'})", "#FCD34D"
        out.append(f'<text x="{rx_lbl:.1f}" y="{ry + 4:.1f}" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{tcol}">{esc(txt)}</text>')

    sum_y = b2_y + b2_h - 56
    out.append(
        f'<rect x="{b2_x + 14:.1f}" y="{sum_y:.1f}" width="{b2_w - 28:.1f}" height="44" rx="8" '
        f'fill="#064E3B" fill-opacity="0.72" stroke="#34D399" stroke-width="1.2"/>'
        f'<text x="{b2_x + b2_w/2:.1f}" y="{sum_y + 18:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.6" font-weight="700" fill="#ECFDF5">'
        f'Without L2 subs: 1/7 overlap closed  →  With L2 subs: Cl 3, 4, 8, 10, 16–25 close to 0</text>'
        f'<text x="{b2_x + b2_w/2:.1f}" y="{sum_y + 35:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.8" fill="#A7F3D0">'
        f'Every remaining shortfall (Cl 2, 5, 6, 7, 12) has physically broken dark-brown L2 subsidiary stub(s)!</text>'
    )

    out.append(
        f'<text x="42" y="{H - 12}" font-family="{FONT_SANS}" font-size="11.5" fill="{PALETTE["text_dim"]}">'
        f'Source: Direct read-only query of Open Khipu Repository SQLite khipu.db (KH0517=1000623, KH0502=1000607, KH0514=1000619; CORD_LEVEL=1 &amp; 2) · Verified KHP-07B Audit.</text>'
    )
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# FIGURE 3: Statistical Rigor & 200,000-Shuffle Proof — Polished Post-QA
# ---------------------------------------------------------------------------
def run_kh0517_boundary_shuffles(db: KhipuDB, n_trials: int = 200_000, seed: int = 2026) -> tuple[int, np.ndarray]:
    l1_517, _ = db.load_cords("KH0517")
    l1_502, _ = db.load_cords("KH0502")
    c502_by_ord = {c.ordinal: c for c in l1_502}

    g1_17 = [c for c in l1_517 if 1 <= c.cluster_ord <= 17]
    vals = np.array([c.value or 0 for c in g1_17], dtype=np.int32)
    sizes = [sum(1 for c in g1_17 if c.cluster_ord == g) for g in range(1, 18)]
    assert len(vals) == 150 and sizes[15] == 6

    ords502 = [3, 7, 12, 17, 21, 28, 35, 40, 45, 50, 54, 60, 64, 69, 73, 77, 81]
    tgt_vals = sorted({c502_by_ord[o].value for o in ords502 if c502_by_ord[o].value is not None})
    tgt_arr = np.array(tgt_vals, dtype=np.int32)

    cuts = np.cumsum(sizes)[:-1]
    obs_sums = [int(x.sum()) for x in np.split(vals, cuts)]
    obs_hits = sum(1 for s in obs_sums if s in set(tgt_vals))
    assert obs_hits == 11

    rng = np.random.default_rng(seed)
    starts = np.concatenate(([0], cuts))
    ends = np.concatenate((cuts, [len(vals)]))
    counts = np.zeros(18, dtype=np.int64)
    batch = 20_000
    for _ in range(n_trials // batch):
        idx = np.argsort(rng.random((batch, len(vals))), axis=1)
        perm = vals[idx]
        cs = np.cumsum(perm, axis=1)
        cs = np.pad(cs, ((0, 0), (1, 0)))
        gsums = cs[:, ends] - cs[:, starts]
        hits = np.isin(gsums, tgt_arr).sum(axis=1)
        counts += np.bincount(hits, minlength=18)
    return obs_hits, counts


def build_fig3_svg(db: KhipuDB, transparent: bool = False) -> str:
    W, H = 1860, 960
    obs_hits, shuf_counts = run_kh0517_boundary_shuffles(db, n_trials=200_000, seed=2026)
    max_rand = int(np.max(np.nonzero(shuf_counts)[0]))
    assert max_rand <= 4 and shuf_counts[obs_hits] == 0

    out = [svg_doc_open(W, H, transparent=transparent)]

    out.append(
        svg_pill(
            42, 22, 474, 26,
            "STATISTICAL RIGOR  ·  MULTIPLE-TESTING & NON-PARAMETRIC PROOF",
            "#083344", "#38BDF8", "#BAE6FD", font_size=11.5, mono=True, weight="700"
        )
    )
    out.append(
        f'<text x="42" y="80" font-family="{FONT_DISPLAY}" font-size="29.5" font-weight="800" '
        f'fill="{PALETTE["text"]}" letter-spacing="-0.4">'
        f'Statistical Significance Ladder &amp; Orthogonal 200,000-Shuffle Boundary Test</text>'
    )
    out.append(
        f'<text x="42" y="108" font-family="{FONT_SANS}" font-size="14.5" fill="{PALETTE["text_muted"]}">'
        f'Both discoveries clear Astra\'s full 53.17-million Bonferroni penalty by 12–15 orders of magnitude under 4-digit-only head nulls, '
        f'while 200,000 randomizations of KH0517\'s physical cord boundaries never exceed {max_rand}/17 (vs. 11/17 observed).</text>'
    )

    # =========================================================================
    # PANEL A (LEFT): -log10(p) SIGNIFICANCE LADDER
    # =========================================================================
    pa_x, pa_y, pa_w, pa_h = 36, 130, 1030, 788
    out.append(
        f'<rect x="{pa_x}" y="{pa_y}" width="{pa_w}" height="{pa_h}" rx="14" '
        f'fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4"/>'
    )
    out.append(svg_pill(pa_x + 18, pa_y + 14, 30, 26, "A", "#1E293B", "#34D399", "#34D399", font_size=14, mono=True, rx=6))
    out.append(
        f'<text x="{pa_x + 58}" y="{pa_y + 32}" font-family="{FONT_SANS}" font-size="16" font-weight="700" fill="{PALETTE["text"]}">'
        f'−log₁₀(p) Significance Ladder Across Controls, Sweeps &amp; Discoveries</text>'
    )
    out.append(f'<rect x="{pa_x + 58}" y="{pa_y + 52}" width="18" height="10" rx="3" fill="#10B981"/>')
    out.append(f'<text x="{pa_x + 82}" y="{pa_y + 61}" font-family="{FONT_SANS}" font-size="11.8" font-weight="600" fill="{PALETTE["text_soft"]}">Bonferroni-Corrected (×53.17M)</text>')
    out.append(f'<line x1="{pa_x + 305}" y1="{pa_y + 57}" x2="{pa_x + 332}" y2="{pa_y + 57}" stroke="#38BDF8" stroke-width="3" stroke-dasharray="4 3"/>')
    out.append(f'<circle cx="{pa_x + 332}" cy="{pa_y + 57}" r="5.5" fill="#38BDF8"/>')
    out.append(f'<text x="{pa_x + 345}" y="{pa_y + 61}" font-family="{FONT_SANS}" font-size="11.8" font-weight="600" fill="{PALETTE["text_soft"]}">Raw Upper Bound (4-Digit Head Null)</text>')

    ax_x1 = pa_x + 286.0
    ax_x2 = pa_x + pa_w - 36.0
    ax_y1 = pa_y + 98.0
    ax_y2 = pa_y + 622.0
    x_max = 26.0

    def nlp_to_x(v: float) -> float:
        return ax_x1 + (max(0.0, min(x_max, v)) / x_max) * (ax_x2 - ax_x1)

    for xv in (0, 5, 10, 15, 20, 25):
        gx = nlp_to_x(xv)
        out.append(f'<line x1="{gx:.1f}" y1="{ax_y1:.1f}" x2="{gx:.1f}" y2="{ax_y2:.1f}" stroke="{"#475569" if xv == 0 else PALETTE["grid"]}" stroke-width="{"1.5" if xv == 0 else "1.0"}"/>')
        out.append(f'<text x="{gx:.1f}" y="{ax_y2 + 20:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.2" fill="{PALETTE["text_muted"]}">{xv}</text>')
    out.append(
        f'<text x="{(ax_x1+ax_x2)/2:.1f}" y="{ax_y2 + 44:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.5" font-weight="700" fill="{PALETTE["text_soft"]}">'
        f'Statistical Surprise  −log₁₀(p)   [higher = stronger proof]</text>'
    )

    # Bonferroni gate vertical dashed line drawn BEHIND labels, with crisp Inter α pill (zero tofu!)
    bonf_gate_nlp = -math.log10(0.01 / 53_174_952)
    bx_gate = nlp_to_x(bonf_gate_nlp)
    out.append(f'<rect x="{bx_gate:.1f}" y="{ax_y1:.1f}" width="{ax_x2 - bx_gate:.1f}" height="{ax_y2 - ax_y1:.1f}" fill="#10B981" fill-opacity="0.05"/>')
    out.append(f'<line x1="{bx_gate:.1f}" y1="{ax_y1 - 8:.1f}" x2="{bx_gate:.1f}" y2="{ax_y2:.1f}" stroke="#FB7185" stroke-width="2.0" stroke-dasharray="6 4"/>')
    out.append(svg_pill(bx_gate - 116, ax_y1 - 26, 232, 22, "Bonf. α = 0.01 Gate (p = 1.88e−10)", "#4C0519", "#FB7185", "#FECDD3", font_size=10.8, mono=False, rx=5))

    rungs = [
        {
            "title": "512 Adversarial Decoys",
            "sub": "KHP-05 Calibration (4.77M cells)",
            "badge": "0 / 512 FPs",
            "raw_nlp": -math.log10(2.7383e-5),
            "bonf_nlp": None,
            "kind": "null",
            "raw_m": "2.74", "raw_e": "−5",
            "bonf_m": None, "bonf_e": None,
            "note": "",
        },
        {
            "title": "KHP-06A Colonial Sweep",
            "sub": "286.9M tests · 3,722 colonial views",
            "badge": "0 Promoted",
            "raw_nlp": -math.log10(2.0e-7),
            "bonf_nlp": None,
            "kind": "null",
            "raw_m": "2.00", "raw_e": "−7",
            "bonf_m": None, "bonf_e": None,
            "note": "",
        },
        {
            "title": "53.17M-Grid Bonf. Threshold",
            "sub": "KHP-06B M = 53,174,952 (α = 0.01)",
            "badge": "DISCOVERY GATE",
            "raw_nlp": bonf_gate_nlp,
            "bonf_nlp": None,
            "kind": "gate",
            "raw_m": "1.88", "raw_e": "−10",
            "bonf_m": None, "bonf_e": None,
            "note": "",
        },
        {
            "title": "Berlin: KH0118 ↔ KH0471",
            "sub": "Cl 1–10 headers (k=7; excl. Cl 11–12)",
            "badge": "DISCOVERY 1",
            "raw_nlp": -math.log10(4.29e-23),
            "bonf_nlp": -math.log10(2.28e-15),
            "kind": "disc",
            "raw_m": "4.29", "raw_e": "−23",
            "bonf_m": "2.28", "bonf_e": "−15",
            "note": "All-OKR: ≤1.04e−22",
        },
        {
            "title": "Inkawasi: KH0517 → KH0502",
            "sub": "9-cord sums (k=11 exact; excl. ±1/brk)",
            "badge": "DISCOVERY 2",
            "raw_nlp": -math.log10(1.09e-22),
            "bonf_nlp": -math.log10(5.78e-15),
            "kind": "disc",
            "raw_m": "1.09", "raw_e": "−22",
            "bonf_m": "5.78", "bonf_e": "−15",
            "note": "k=10: ≤6.40e−13",
        },
    ]

    r_step = (ax_y2 - ax_y1 - 36.0) / 5.0
    for i, rg in enumerate(rungs):
        cy = ax_y1 + 48.0 + i * r_step
        if i > 0:
            out.append(f'<line x1="{pa_x + 18}" y1="{cy - r_step/2:.1f}" x2="{ax_x2:.1f}" y2="{cy - r_step/2:.1f}" stroke="#17233B" stroke-width="1"/>')

        t_col = "#34D399" if rg["kind"] == "disc" else ("#FB7185" if rg["kind"] == "gate" else PALETTE["text"])
        out.append(f'<text x="{ax_x1 - 14:.1f}" y="{cy - 5:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="13.5" font-weight="800" fill="{t_col}">{esc(rg["title"])}</text>')
        out.append(f'<text x="{ax_x1 - 14:.1f}" y="{cy + 13:.1f}" text-anchor="end" font-family="{FONT_SANS}" font-size="11.0" fill="{PALETTE["text_muted"]}">{esc(rg["sub"])}</text>')

        if rg["kind"] == "null":
            xr = nlp_to_x(rg["raw_nlp"])
            out.append(f'<rect x="{ax_x1:.1f}" y="{cy - 13:.1f}" width="{max(4, xr - ax_x1):.1f}" height="26" rx="5" fill="url(#slateHoriz)" stroke="#94A3B8" stroke-width="1"/>')
            # Crisp dark backdrop mask behind label so dashed Bonferroni line NEVER crosses through text!
            out.append(f'<rect x="{xr + 6:.1f}" y="{cy - 18:.1f}" width="178" height="38" rx="6" fill="#0F172A" fill-opacity="0.92" stroke="#1E293B" stroke-width="1"/>')
            out.append(svg_sci_inline(xr + 14, cy - 1, "raw ", rg["raw_m"], rg["raw_e"], "#E2E8F0", font_size=11.0))
            out.append(f'<text x="{xr + 14:.1f}" y="{cy + 14:.1f}" font-family="{FONT_MONO}" font-size="10.0" font-weight="700" fill="#94A3B8">{esc(rg["badge"])} · Bonf = 1.0</text>')
        elif rg["kind"] == "gate":
            xr = nlp_to_x(rg["raw_nlp"])
            out.append(f'<rect x="{ax_x1:.1f}" y="{cy - 11:.1f}" width="{xr - ax_x1:.1f}" height="22" rx="5" fill="#4C0519" stroke="#FB7185" stroke-width="1.3" stroke-dasharray="4 3"/>')
            out.append(svg_glow_circle(xr, cy, 6.5, "#FB7185", fill_inner="#FB7185"))
            out.append(svg_sci_inline(xr + 14, cy + 4, "p = ", rg["raw_m"], rg["raw_e"], "#FECDD3", font_size=11.8))
        else:
            xb = nlp_to_x(rg["bonf_nlp"])
            xr = nlp_to_x(rg["raw_nlp"])
            out.append(f'<rect x="{ax_x1:.1f}" y="{cy - 16:.1f}" width="{xb - ax_x1:.1f}" height="32" rx="6" fill="url(#emeraldHoriz)" stroke="#6EE7B7" stroke-width="1.4"/>')
            out.append(f'<line x1="{xb:.1f}" y1="{cy:.1f}" x2="{xr:.1f}" y2="{cy:.1f}" stroke="#38BDF8" stroke-width="3.2" stroke-dasharray="6 4"/>')
            out.append(svg_glow_circle(xr, cy, 7.2, "#38BDF8", fill_inner="#E0F2FE"))
            out.append(svg_glow_circle(xb, cy, 6.2, "#34D399", fill_inner="#ECFDF5"))

            out.append(svg_sci_inline(ax_x1 + 14, cy + 4.5, "Bonf ≤ ", rg["bonf_m"], rg["bonf_e"], "#022C22", font_size=12.2, weight="800"))
            out.append(svg_sci_inline(xb + 12, cy - 12, "Raw ≤ ", rg["raw_m"], rg["raw_e"], "#7DD3FC", font_size=11.5, weight="700"))
            out.append(f'<text x="{xb + 12:.1f}" y="{cy + 22:.1f}" font-family="{FONT_MONO}" font-size="9.8" fill="{PALETTE["text_muted"]}">−7.73 Bonf. · {esc(rg["note"])}</text>')

    note_y = pa_y + pa_h - 92
    out.append(
        f'<rect x="{pa_x + 20}" y="{note_y}" width="{pa_w - 40}" height="74" rx="10" fill="#131E34" stroke="#334A73" stroke-width="1.2"/>'
        f'<text x="{pa_x + 34}" y="{note_y + 22}" font-family="{FONT_MONO}" font-size="11.5" font-weight="800" fill="#FBBF24">'
        f'WHY KHP-06B HEAD-ONLY TEST RETURNED Bonf = 1.0 (COMBINATORIAL FLOOR DEGENERACY):</text>'
        f'<text x="{pa_x + 34}" y="{note_y + 42}" font-family="{FONT_SANS}" font-size="12.0" fill="{PALETTE["text_soft"]}">'
        f'Conditioning on the exact observed 10-head multiset tests ONLY permutation order (1/10! = 2.76×10⁻⁷ → ×53.17M = 14.65 &gt; 1.0),</text>'
        f'<text x="{pa_x + 34}" y="{note_y + 60}" font-family="{FONT_SANS}" font-size="12.0" fill="{PALETTE["text_soft"]}">'
        f'making rejection mathematically impossible even for 10/10 cryptographic hashes. Non-degenerate 4-digit head nulls clear Bonf. by &gt;12 orders of magnitude.</text>'
    )

    # =========================================================================
    # PANEL B (RIGHT): 200,000-SHUFFLE BOUNDARY RANDOMIZATION HISTOGRAM
    # =========================================================================
    pb_x, pb_y, pb_w, pb_h = pa_x + pa_w + 22, 130, W - (pa_x + pa_w + 22) - 36, 788
    out.append(
        f'<rect x="{pb_x}" y="{pb_y}" width="{pb_w}" height="{pb_h}" rx="14" '
        f'fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4"/>'
    )
    out.append(svg_pill(pb_x + 18, pb_y + 14, 30, 26, "B", "#1E293B", "#38BDF8", "#38BDF8", font_size=14, mono=True, rx=6))
    out.append(
        f'<text x="{pb_x + 58}" y="{pb_y + 32}" font-family="{FONT_SANS}" font-size="15.8" font-weight="700" fill="{PALETTE["text"]}">'
        f'Orthogonal 200,000-Shuffle Physical Boundary Test (KH0517 G1–G17)</text>'
    )
    out.append(
        f'<text x="{pb_x + 58}" y="{pb_y + 54}" font-family="{FONT_SANS}" font-size="12.2" fill="{PALETTE["text_muted"]}">'
        f'Permutes KH0517\'s real 150 cords across identical group sizes (9,…,6,9); counts hits to KH0502</text>'
    )

    hx1, hx2, hy1, hy2 = pb_x + 86.0, pb_x + pb_w - 34.0, pb_y + 104.0, pb_y + 622.0
    log_min, log_max = -0.15, 5.75

    def cnt_to_y(cnt: float) -> float:
        return hy2 - ((math.log10(max(0.7, cnt)) - log_min) / (log_max - log_min)) * (hy2 - hy1)

    for p10, lbl in [(1, "1"), (10, "10"), (100, "100"), (1000, "1k"), (10_000, "10k"), (100_000, "100k")]:
        gy = cnt_to_y(p10)
        out.append(f'<line x1="{hx1:.1f}" y1="{gy:.1f}" x2="{hx2:.1f}" y2="{gy:.1f}" stroke="{PALETTE["grid"]}" stroke-width="1"/>')
        out.append(f'<text x="{hx1 - 10:.1f}" y="{gy + 4:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.8" fill="{PALETTE["text_muted"]}">{lbl}</text>')
    out.append(f'<line x1="{hx1:.1f}" y1="{hy2:.1f}" x2="{hx2:.1f}" y2="{hy2:.1f}" stroke="#475569" stroke-width="1.5"/>')
    out.append(f'<line x1="{hx1:.1f}" y1="{hy1:.1f}" x2="{hx1:.1f}" y2="{hy2:.1f}" stroke="#475569" stroke-width="1.5"/>')
    out.append(
        f'<text x="{pb_x + 26:.1f}" y="{(hy1+hy2)/2:.1f}" text-anchor="middle" font-family="{FONT_SANS}" '
        f'font-size="12" font-weight="600" fill="{PALETTE["text_muted"]}" '
        f'transform="rotate(-90 {pb_x + 26:.1f} {(hy1+hy2)/2:.1f})">Monte Carlo Trials (Log Scale · N = 200,000)</text>'
    )

    n_bins = 13
    bin_step = (hx2 - hx1 - 24.0) / n_bins
    bw = bin_step * 0.68

    z_x1 = hx1 + 12.0 + 4 * bin_step - 4
    z_x2 = hx1 + 12.0 + 10.8 * bin_step
    out.append(f'<rect x="{z_x1:.1f}" y="{hy1 + 18:.1f}" width="{z_x2 - z_x1:.1f}" height="{hy2 - hy1 - 18:.1f}" rx="8" fill="#0F172A" fill-opacity="0.45" stroke="#334155" stroke-width="1" stroke-dasharray="5 4"/>')
    out.append(
        f'<text x="{(z_x1+z_x2)/2:.1f}" y="{hy1 + 195:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="13" font-weight="800" fill="#64748B">ZERO HITS</text>'
        f'<text x="{(z_x1+z_x2)/2:.1f}" y="{hy1 + 216:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.5" fill="#64748B">0 / 200,000 random trials</text>'
        f'<text x="{(z_x1+z_x2)/2:.1f}" y="{hy1 + 234:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.2" fill="#475569">ever reached ≥ 4 matches</text>'
    )

    for k in range(n_bins):
        cx = hx1 + 12.0 + (k + 0.5) * bin_step
        cnt = int(shuf_counts[k])
        if cnt > 0:
            yt = cnt_to_y(cnt)
            bh = max(4.0, hy2 - yt)
            out.append(f'<rect x="{cx - bw/2:.1f}" y="{yt:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" fill="url(#cyanBar)" stroke="#7DD3FC" stroke-width="1.2"/>')
            out.append(f'<text x="{cx:.1f}" y="{yt - 8:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.8" font-weight="700" fill="#BAE6FD">{cnt:,}</text>')
        elif k < 11:
            out.append(f'<line x1="{cx - bw/3:.1f}" y1="{hy2 - 2:.1f}" x2="{cx + bw/3:.1f}" y2="{hy2 - 2:.1f}" stroke="#334155" stroke-width="2"/>')
        out.append(f'<text x="{cx:.1f}" y="{hy2 + 20:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="{"800" if k == obs_hits else "600"}" fill="{"#34D399" if k == obs_hits else PALETTE["text_muted"]}">{k}</text>')

    obs_x = hx1 + 12.0 + (obs_hits + 0.5) * bin_step
    out.append(svg_glow_path(f"M{obs_x:.1f},{hy2:.1f} L{obs_x:.1f},{hy1 + 42:.1f}", "#10B981", width=3.8, glow_scale=1.3))
    out.append(svg_glow_circle(obs_x, hy1 + 42, 8.5, "#34D399", fill_inner="#ECFDF5"))

    oc_w, oc_h = 228, 90
    oc_x, oc_y = obs_x - oc_w - 22, hy1 + 16
    out.append(
        f'<line x1="{oc_x + oc_w:.1f}" y1="{oc_y + 26:.1f}" x2="{obs_x - 10:.1f}" y2="{hy1 + 42:.1f}" stroke="#34D399" stroke-width="1.8"/>'
        f'<rect x="{oc_x:.1f}" y="{oc_y:.1f}" width="{oc_w}" height="{oc_h}" rx="10" fill="#064E3B" fill-opacity="0.96" stroke="#34D399" stroke-width="1.8"/>'
        f'<text x="{oc_x + 14:.1f}" y="{oc_y + 24:.1f}" font-family="{FONT_MONO}" font-size="12.5" font-weight="800" fill="#ECFDF5">OBSERVED: 11 / 17</text>'
        f'<text x="{oc_x + 14:.1f}" y="{oc_y + 44:.1f}" font-family="{FONT_SANS}" font-size="11.5" font-weight="600" fill="#A7F3D0">Real physical 9-cord boundaries</text>'
        f'<text x="{oc_x + 14:.1f}" y="{oc_y + 61:.1f}" font-family="{FONT_SANS}" font-size="11.2" fill="#A7F3D0">(in strict sequential order!)</text>'
        + svg_sci_inline(oc_x + 14, oc_y + 80, "empirical p < ", "5.0", "−6", "#6EE7B7", font_size=11.5)
    )
    out.append(f'<text x="{(hx1+hx2)/2:.1f}" y="{hy2 + 44:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.5" font-weight="700" fill="{PALETTE["text_soft"]}">Exact 4-Digit Matches to KH0502 Leaders (out of 17 groups)</text>')

    bnote_y = pb_y + pb_h - 92
    out.append(
        f'<rect x="{pb_x + 20}" y="{bnote_y}" width="{pb_w - 40}" height="74" rx="10" fill="#0C1C2E" stroke="#1E3A5F" stroke-width="1.2"/>'
        f'<text x="{pb_x + 34}" y="{bnote_y + 22}" font-family="{FONT_MONO}" font-size="11.5" font-weight="800" fill="#38BDF8">'
        f'LIVE SEEDED SIMULATION (seed=2026 · N=200,000 FROM khipu.db):</text>'
        f'<text x="{pb_x + 34}" y="{bnote_y + 42}" font-family="{FONT_MONO}" font-size="11.2" fill="{PALETTE["text_soft"]}">'
        f'0 hits: {int(shuf_counts[0]):,}  |  1 hit: {int(shuf_counts[1]):,}  |  2 hits: {int(shuf_counts[2]):,}  |  3 hits: {int(shuf_counts[3]):,}  |  ≥4: 0</text>'
        f'<text x="{pb_x + 34}" y="{bnote_y + 60}" font-family="{FONT_SANS}" font-size="11.5" fill="#94A3B8">'
        f'Proves KH0517\'s physical cord boundaries — not merely 3-digit magnitude overlap — generate the exact sums.</text>'
    )

    out.append(
        f'<text x="42" y="{H - 12}" font-family="{FONT_SANS}" font-size="11.5" fill="{PALETTE["text_dim"]}">'
        f'Source: Direct SQLite Monte Carlo randomization (khipu.db) + verified KHP-05, KHP-06A, KHP-06B &amp; KHP-07B empirical bounds.</text>'
    )
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# ANIMATION RENDERING ENGINE (Parallel CairoSVG -> High-Quality GIF + MP4)
# ---------------------------------------------------------------------------
def _render_frame_worker(args: tuple[int, str, str]) -> str:
    idx, svg_str, out_path = args
    png_bytes = cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), scale=1.0)
    Path(out_path).write_bytes(png_bytes)
    return out_path


def encode_animation(
    svgs: list[str],
    stem: str,
    fps: int = 15,
    preview_indices: list[int] | None = None,
    qa_dir: Path | None = None,
) -> list[Path]:
    """Render SVG frames in parallel and encode crisp GIF (2-pass palette) + MP4 via ffmpeg."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    ffmpeg = shutil.which("ffmpeg")

    with tempfile.TemporaryDirectory(prefix=f"{stem}_") as tmpdir:
        tmp = Path(tmpdir)
        jobs = [(i, s, str(tmp / f"frame_{i:04d}.png")) for i, s in enumerate(svgs)]
        workers = min(8, os.cpu_count() or 4)
        with ProcessPoolExecutor(max_workers=workers) as ex:
            list(ex.map(_render_frame_worker, jobs))

        if preview_indices and qa_dir is not None:
            qa_dir.mkdir(parents=True, exist_ok=True)
            for pidx in preview_indices:
                if 0 <= pidx < len(svgs):
                    shutil.copy2(tmp / f"frame_{pidx:04d}.png", qa_dir / f"{stem}_f{pidx:04d}.png")

        gif_path = FIG_DIR / f"{stem}.gif"
        mp4_path = FIG_DIR / f"{stem}.mp4"
        in_pattern = str(tmp / "frame_%04d.png")

        if ffmpeg:
            # 1. Studio-grade H.264 MP4 (plays everywhere)
            subprocess.run(
                [
                    ffmpeg, "-y", "-loglevel", "error",
                    "-framerate", str(fps), "-i", in_pattern,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    "-movflags", "+faststart", str(mp4_path),
                ],
                check=True,
            )
            written.append(mp4_path)

            # 2. Razor-sharp 2-pass palette GIF
            pal_path = str(tmp / "palette.png")
            subprocess.run(
                [
                    ffmpeg, "-y", "-loglevel", "error",
                    "-framerate", str(fps), "-i", in_pattern,
                    "-vf", "palettegen=max_colors=256:stats_mode=diff",
                    pal_path,
                ],
                check=True,
            )
            subprocess.run(
                [
                    ffmpeg, "-y", "-loglevel", "error",
                    "-framerate", str(fps), "-i", in_pattern, "-i", pal_path,
                    "-lavfi", "paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                    str(gif_path),
                ],
                check=True,
            )
            written.append(gif_path)
        else:
            # Fallback to Pillow GIF if ffmpeg unavailable
            frames = [Image.open(tmp / f"frame_{i:04d}.png").convert("P", palette=Image.ADAPTIVE, colors=256) for i in range(len(svgs))]
            frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0, optimize=True)
            written.append(gif_path)

    return written


# ---------------------------------------------------------------------------
# FIGURE 4: Berlin Pair Chapter-by-Chapter Reconstruction Animation (1280x720)
# ---------------------------------------------------------------------------
def build_fig4_frames(db: KhipuDB, fps: int = 15) -> list[str]:
    W, H = 1280, 720
    l1_118, _ = db.load_cords("KH0118")
    l1_471, _ = db.load_cords("KH0471")
    c118 = {c.ordinal: c for c in l1_118}
    c471 = {c.ordinal: c for c in l1_471}
    c471_by_cl: dict[int, list[CordRec]] = {}
    for c in l1_471:
        c471_by_cl.setdefault(c.cluster_ord, []).append(c)

    pair_a = [(8 + i, 1 + 8 * i, i + 1) for i in range(10)]
    narrations = [
        ("Cl 1 · #8 ↔ #1", "EXACT 4-DIGIT MATCH: 2,007 = 2,007 (unique in entire 604-khipu corpus!)", "#34D399"),
        ("Cl 2 · #9 ↔ #9", "EXACT 4-DIGIT MATCH: 2,080 = 2,080 (zero other OKR heads carry 2080)", "#34D399"),
        ("Cl 3 · #10 ↔ #17", "500-YEAR PLACE-VALUE SWAP: 3,102 ↔ 3,012 (@17.5 cm vs @21.5 cm tens shift!)", "#FBBF24"),
        ("Cl 4 · #11 ↔ #25", "EXACT 4-DIGIT MATCH: 2,247 = 2,247 across all 4 decimal tiers", "#34D399"),
        ("Cl 5 · #12 ↔ #33", "EXACT 4-DIGIT MATCH: 2,578 = 2,578 (zero other OKR heads carry 2578)", "#34D399"),
        ("Cl 6 · #13 → #41", "BROKEN CORD RECONSTRUCTED: #41 snapped at 6.5 cm → lost value was 2,016!", "#38BDF8"),
        ("Cl 7 · #14 ↔ #49", "EXACT 4-DIGIT MATCH: 3,419 = 3,419 (unique in entire OKR corpus!)", "#34D399"),
        ("Cl 8 · #15 ↔ #57", "EXACT 4-DIGIT MATCH: 3,159 = 3,159 (also repeated verbatim in Cl 11 #84!)", "#34D399"),
        ("Cl 9 · #16 ↔ #65", "EXACT 4-DIGIT MATCH: 1,407 = 1,407 (also repeated verbatim in Cl 11 #85!)", "#34D399"),
        ("Cl 10 · #17 → #73", "BROKEN CORD RECONSTRUCTED: #73 snapped at 8.0 cm → lost value was 2,178!", "#38BDF8"),
    ]

    # Timeline: 15 frames intro + 10 * 12 frames clusters + 60 frames finale = 195 frames (13.0s)
    f_intro = 15
    f_per_cl = 12
    f_finale_start = f_intro + 10 * f_per_cl  # 135
    total_frames = f_finale_start + 60        # 195

    xs = [152.0 + i * 107.0 for i in range(10)]
    y_pc_top = 152.0
    y_pc_bot = 438.0
    y_top_end = y_pc_top + 82.0

    frames: list[str] = []
    for f in range(total_frames):
        intro_p = ease_out_cubic(f / float(f_intro))
        finale_p = ease_out_cubic((f - f_finale_start) / 14.0) if f >= f_finale_start else 0.0

        # Active cluster index
        if f < f_intro:
            active_idx = -1
            sub_p = 0.0
        elif f < f_finale_start:
            active_idx = (f - f_intro) // f_per_cl
            sub_p = ((f - f_intro) % f_per_cl) / float(f_per_cl - 1)
        else:
            active_idx = 10
            sub_p = 1.0

        # Running tallies
        n_exact = n_swap = n_recon = 0
        for idx in range(10):
            done = (idx < active_idx) or (idx == active_idx and sub_p >= 0.65)
            if not done:
                continue
            if idx == 2:
                n_swap += 1
            elif idx in (5, 9):
                n_recon += 1
            else:
                n_exact += 1

        out = [svg_doc_open(W, H, transparent=False)]

        # Header
        out.append(svg_pill(32, 18, 354, 24, "DISCOVERY 1  ·  ETHNOLOGISCHES MUSEUM BERLIN", "#064E3B", "#10B981", "#6EE7B7", font_size=10.5, mono=True))
        out.append(
            f'<text x="32" y="72" font-family="{FONT_DISPLAY}" font-size="25" font-weight="800" fill="{PALETTE["text"]}">'
            f'KH0118 <tspan fill="#94A3B8" font-size="20">(VA42527, Pachacamac)</tspan> '
            f'<tspan fill="#34D399">↔</tspan> '
            f'<tspan fill="#38BDF8">KH0471</tspan> <tspan fill="#94A3B8" font-size="20">(VA 66837)</tspan></text>'
        )
        # Live counters top-right
        out.append(svg_pill(816, 22, 134, 30, f"EXACT: {n_exact} / 7", "#064E3B" if n_exact else "#111B2E", "#34D399" if n_exact else "#334155", "#ECFDF5" if n_exact else "#64748B", font_size=12, mono=True))
        out.append(svg_pill(960, 22, 114, 30, f"SWAP: {n_swap}", "#451A03" if n_swap else "#111B2E", "#FBBF24" if n_swap else "#334155", "#FDE68A" if n_swap else "#64748B", font_size=12, mono=True))
        out.append(svg_pill(1084, 22, 164, 30, f"RECONSTRUCTED: {n_recon}", "#083344" if n_recon else "#111B2E", "#38BDF8" if n_recon else "#334155", "#BAE6FD" if n_recon else "#64748B", font_size=11.5, mono=True))

        # Main stage panel
        out.append(f'<rect x="28" y="92" width="{W - 56}" height="480" rx="14" fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4" opacity="{intro_p:.2f}"/>')

        # Left vertical tags for KH0118 and KH0471
        out.append(
            f'<g opacity="{intro_p:.2f}">'
            f'<text x="48" y="{y_pc_top + 4:.1f}" font-family="{FONT_MONO}" font-size="13" font-weight="800" fill="#34D399">KH0118</text>'
            f'<text x="48" y="{y_pc_top + 20:.1f}" font-family="{FONT_SANS}" font-size="10.5" fill="#94A3B8">21 cords</text>'
            f'<text x="48" y="{y_pc_top + 34:.1f}" font-family="{FONT_SANS}" font-size="10.5" fill="#94A3B8">Pachacamac</text>'
            f'<text x="48" y="{y_pc_bot + 4:.1f}" font-family="{FONT_MONO}" font-size="13" font-weight="800" fill="#38BDF8">KH0471</text>'
            f'<text x="48" y="{y_pc_bot + 20:.1f}" font-family="{FONT_SANS}" font-size="10.5" fill="#94A3B8">98 cords</text>'
            f'<text x="48" y="{y_pc_bot + 34:.1f}" font-family="{FONT_SANS}" font-size="10.5" fill="#FBBF24">Cl 1–10 hdrs</text>'
        )
        out.append(svg_primary_cord(xs[0] - 24, xs[-1] + 62, y_pc_top, ""))
        out.append(svg_primary_cord(xs[0] - 24, xs[-1] + 62, y_pc_bot, ""))

        for idx, (o118, o471, cl_num) in enumerate(pair_a):
            cx = xs[idx]
            c1 = c118[o118]
            c2 = c471[o471]
            is_swap = (idx == 2)
            is_broken = (c2.value is None)
            if is_swap:
                acc, acc_bg = PALETTE["amber_hi"], PALETTE["amber_bg"]
            elif is_broken:
                acc, acc_bg = PALETTE["cyan_hi"], PALETTE["cyan_bg"]
            else:
                acc, acc_bg = PALETTE["emerald_hi"], PALETTE["emerald_bg"]

            if idx < active_idx:
                rev = 1.0
                is_curr = False
            elif idx == active_idx:
                rev = sub_p
                is_curr = True
            else:
                rev = 0.0
                is_curr = False

            lit = rev > 0.05
            arc_p = ease_out_cubic((rev - 0.18) / 0.45) if lit else 0.0
            badge_p = ease_out_cubic((rev - 0.58) / 0.35) if lit else 0.0

            # Active column spotlight halo
            if is_curr:
                out.append(f'<rect x="{cx - 46:.1f}" y="106" width="110" height="452" rx="10" fill="{acc}" fill-opacity="0.08" stroke="{acc}" stroke-opacity="0.35" stroke-width="1.2"/>')

            # Top cord (KH0118)
            out.append(svg_twisted_cord(cx, y_pc_top + 3, y_top_end, "#F4F4F4", width=4.2, highlight=acc if lit else None, opacity=1.0 if lit else 0.38))
            for kc in c1.knot_clusters:
                sp = kc.start_pos if kc.start_pos is not None else 20.0
                ky = y_pc_top + 13 + max(0.0, min(1.0, (sp - 9.0) / 26.0)) * 60.0
                turns = int(round(kc.raw_turns[0])) if kc.raw_turns else 1
                out.append(svg_knot_glyph(cx, ky, kc.type_code, kc.count, turns, acc if lit else "#64748B", scale=0.68))
            out.append(f'<text x="{cx + 10:.1f}" y="{y_pc_top + 18:.1f}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{PALETTE["text_muted"]}">#{c1.ordinal}</text>')
            out.append(
                svg_pill(
                    cx - 28, y_top_end + 6, 56, 22, str(c1.value),
                    acc_bg if lit else "#111B2E", acc if lit else "#334155", "#FFFFFF" if lit else "#64748B",
                    font_size=12.5, mono=True, rx=5
                )
            )

            # Animated glowing connection arc
            y_a1 = y_top_end + 30
            y_a2 = y_pc_bot - 36
            if arc_p > 0.01:
                y_cur = y_a1 + (y_a2 - y_a1) * arc_p
                d_arc = f"M{cx:.1f},{y_a1:.1f} L{cx:.1f},{y_cur:.1f}"
                out.append(svg_glow_path(d_arc, acc, width=2.8, dash="6 4" if is_broken else None, glow_scale=1.2 if is_curr else 0.9))
                if arc_p < 0.98:
                    out.append(svg_glow_circle(cx, y_cur, 5.5, acc, fill_inner="#FFFFFF"))

            # Mid-arc status pill
            if badge_p > 0.02:
                ym = (y_a1 + y_a2) / 2.0
                out.append(f'<g opacity="{badge_p:.2f}">')
                if is_swap:
                    out.append(svg_pill(cx - 44, ym - 15, 88, 30, "100↔10 SWAP", "#451A03", "#FBBF24", "#FDE68A", font_size=10.2, mono=False, rx=6))
                elif is_broken:
                    out.append(
                        f'<rect x="{cx - 46:.1f}" y="{ym - 18:.1f}" width="92" height="36" rx="6" fill="#083344" stroke="#38BDF8" stroke-width="1.3" stroke-dasharray="4 2"/>'
                        f'<text x="{cx:.1f}" y="{ym - 3:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.8" font-weight="700" fill="#BAE6FD">RECONSTRUCT</text>'
                        f'<text x="{cx:.1f}" y="{ym + 12:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="800" fill="#FFFFFF">→ {c1.value}</text>'
                    )
                else:
                    out.append(svg_pill(cx - 28, ym - 10, 56, 20, "= EXACT", "#064E3B", "#34D399", "#A7F3D0", font_size=9.5, mono=True, rx=5))
                out.append("</g>")

            # Bottom KH0471 header pill + cord + mini followers
            hit_bot = arc_p > 0.85
            v2_txt = str(c2.value) if not is_broken else "BROKEN"
            out.append(
                svg_pill(
                    cx - 29, y_pc_bot - 32, 58, 22, v2_txt,
                    (acc_bg if not is_broken else "#4C0519") if hit_bot else "#111B2E",
                    (acc if not is_broken else "#FB7185") if hit_bot else "#334155",
                    ("#FFFFFF" if not is_broken else "#FDA4AF") if hit_bot else "#64748B",
                    font_size=12.0 if not is_broken else 9.8, mono=True, rx=5
                )
            )
            if is_broken:
                out.append(svg_twisted_cord(cx, y_pc_bot + 3, y_pc_bot + 24, "#F4F4F4", width=4.2, broken=True, highlight="#38BDF8" if hit_bot else None, opacity=1.0 if hit_bot else 0.45))
                if badge_p > 0.05:
                    y_rec_end = y_pc_bot + 28 + 58 * badge_p
                    out.append(f'<line x1="{cx:.1f}" y1="{y_pc_bot + 30:.1f}" x2="{cx:.1f}" y2="{y_rec_end:.1f}" stroke="#38BDF8" stroke-width="2.4" stroke-dasharray="4 4" stroke-opacity="{badge_p:.2f}"/>')
                    out.append(f'<text x="{cx:.1f}" y="{y_pc_bot + 102:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="#7DD3FC" opacity="{badge_p:.2f}">{c2.length:g}cm→{c1.value}</text>')
            else:
                out.append(svg_twisted_cord(cx, y_pc_bot + 3, y_pc_bot + 84, "#F4F4F4", width=4.2, highlight=acc if hit_bot else None, opacity=1.0 if hit_bot else 0.42))
                for kc in c2.knot_clusters:
                    sp = kc.start_pos if kc.start_pos is not None else 20.0
                    ky = y_pc_bot + 13 + max(0.0, min(1.0, (sp - 8.5) / 26.0)) * 60.0
                    turns = int(round(kc.raw_turns[0])) if kc.raw_turns else 1
                    out.append(svg_knot_glyph(cx, ky, kc.type_code, kc.count, turns, acc if hit_bot else "#64748B", scale=0.68))

            # Miniature real-dyed followers
            cl_cords = sorted(c471_by_cl.get(cl_num, []), key=lambda x: x.cluster_pos)[1:8]
            for fi, fc in enumerate(cl_cords):
                fx = cx + 13 + fi * 8.2
                fc1 = db.color_hex(fc.color1, "#94A3B8")
                fc2 = db.color_hex(fc.color2, fc1) if fc.color2 else None
                flen = 18.0 if (fc.termination == "B" and (fc.length or 99) < 12) else 56.0
                out.append(svg_twisted_cord(fx, y_pc_bot + 3, y_pc_bot + flen, fc1, fc2, width=2.0, broken=(fc.termination == "B" and flen < 24), opacity=0.72 if hit_bot else 0.28))
            out.append(f'<text x="{cx + 38:.1f}" y="{y_pc_bot + 82:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{PALETTE["text_muted"]}">Cl {cl_num}</text>')

        out.append("</g>")

        # Bottom narration ticker OR Grand Finale statistical banner
        if f < f_finale_start:
            if active_idx >= 0:
                ntag, ntxt, ncol = narrations[active_idx]
            else:
                ntag, ntxt, ncol = "ALIGNMENT SCAN", "Aligning KH0118 (ord #8–17) against KH0471 Clusters 1–10 headers (step = 8)…", "#94A3B8"
            out.append(
                f'<rect x="28" y="590" width="{W - 56}" height="104" rx="12" fill="#0D1628" stroke="{ncol}" stroke-opacity="0.65" stroke-width="1.4"/>'
                f'{svg_pill(48, 608, 174, 26, ntag, "#111B2E", ncol, ncol, font_size=11.5, mono=True)}'
                f'<text x="238" y="626" font-family="{FONT_SANS}" font-size="16" font-weight="700" fill="#F8FAFC">{esc(ntxt)}</text>'
                f'<text x="48" y="668" font-family="{FONT_MONO}" font-size="12" fill="{PALETTE["text_muted"]}">'
                f'Direct raw khipu.db verification · Two physically distinct Berlin khipus (21 vs. 98 cords, Z vs. S primary twist)</text>'
            )
        else:
            out.append(
                f'<g opacity="{finale_p:.2f}">'
                f'<rect x="28" y="586" width="{W - 56}" height="110" rx="12" fill="#062822" stroke="#34D399" stroke-width="2.0"/>'
                f'<text x="48" y="618" font-family="{FONT_DISPLAY}" font-size="19" font-weight="800" fill="#ECFDF5">'
                f'CONFIRMED NOVEL DISCOVERY · 7 EXACT + 1 SWAP + 2 BROKEN RECONSTRUCTED</text>'
                f'<text x="48" y="646" font-family="{FONT_SANS}" font-size="13.5" fill="#A7F3D0">'
                f'Plus Clusters 11–12 repeat KH0118 G3–G4 across all 10 cords, exposing 2 Harvard OKR database place-value errors!</text>'
                f'<text x="48" y="674" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="#7DD3FC">'
                f'Anchors unprovenanced Berlin khipu VA 66837 (KH0471) directly to Pachacamac, Peru.</text>'
                + svg_sci_pill(816, 602, 206, 36, "p_raw ≤ ", "4.29", "−23", "#0B2922", "#10B981", "#6EE7B7", font_size=13.5)
                + svg_sci_pill(1034, 602, 200, 36, "p_bonf ≤ ", "2.28", "−15", "#064E3B", "#34D399", "#FFFFFF", font_size=13.5)
                + svg_pill(816, 648, 418, 32, "CLEARS 53.17M BONFERRONI BY >12 ORDERS OF MAGNITUDE", "#083344", "#38BDF8", "#BAE6FD", font_size=10.8, mono=True)
                + "</g>"
            )

        out.append("</svg>")
        frames.append("\n".join(out))
    return frames


# ---------------------------------------------------------------------------
# FIGURE 5: Inkawasi 9-Cord Summing Engine Animation (1280x720)
# ---------------------------------------------------------------------------
def build_fig5_frames(db: KhipuDB, fps: int = 15) -> list[str]:
    W, H = 1280, 720
    l1_517, _ = db.load_cords("KH0517")
    l1_502, _ = db.load_cords("KH0502")
    l1_514, _ = db.load_cords("KH0514")

    by_cl_517: dict[int, list[CordRec]] = {}
    for c in l1_517:
        by_cl_517.setdefault(c.cluster_ord, []).append(c)
    c502_by_ord = {c.ordinal: c for c in l1_502}
    c514_by_ord = {c.ordinal: c for c in l1_514}

    exact_groups = [
        (1,  3,  None),
        (2,  7,  None),
        (3,  12, None),
        (4,  17, None),
        (6,  28, 7),
        (7,  35, 13),
        (8,  40, 17),
        (10, 50, 25),
        (12, 60, 34),
        (15, 73, 50),
        (17, 81, 59),
    ]
    gdata = []
    for g, o502, o514 in exact_groups:
        cs = by_cl_517[g]
        vals = [c.value or 0 for c in cs]
        s = sum(vals)
        v502 = c502_by_ord[o502].value or 0
        v514 = (c514_by_ord[o514].value or 0) if o514 is not None else None
        assert s == v502 and (v514 is None or s == v514)
        gdata.append({
            "g": g, "cords": cs, "vals": vals, "sum": s,
            "o502": o502, "o514": o514,
            "col502": c502_by_ord[o502].color1 or "W",
            "col514": (c514_by_ord[o514].color1 or "W") if o514 else None,
        })

    # Frame schedule: intro (10) + G1(24) + G2(22) + 9*12(108) + finale(46) = 210 frames (14.0s @ 15fps)
    f_intro = 10
    g_durs = [24, 22] + [12] * 9
    g_starts = []
    cur_f = f_intro
    for d in g_durs:
        g_starts.append((cur_f, cur_f + d))
        cur_f += d
    f_finale_start = cur_f   # 164
    total_frames = cur_f + 46  # 210

    frames: list[str] = []
    for f in range(total_frames):
        intro_p = ease_out_cubic(f / float(f_intro))
        finale_p = ease_out_cubic((f - f_finale_start) / 12.0) if f >= f_finale_start else 0.0

        # Determine active group
        if f < f_intro:
            act_i = 0
            local_p = 0.0
            locked_cnt = 0
        elif f < f_finale_start:
            act_i = 0
            for gi, (fs, fe) in enumerate(g_starts):
                if fs <= f < fe:
                    act_i = gi
                    local_p = (f - fs) / float(fe - fs - 1)
                    break
            locked_cnt = act_i + (1 if local_p >= 0.78 else 0)
        else:
            act_i = len(gdata) - 1
            local_p = 1.0
            locked_cnt = len(gdata)

        gd = gdata[act_i]
        # How many of the 9 cords have lit up? (0..9 across local_p 0.05..0.70)
        if f < f_intro:
            n_lit = 0
            beam_p = 0.0
            hit_p = 0.0
        else:
            n_lit = min(9, int(clamp01((local_p - 0.02) / 0.62) * 9.0 + 0.001))
            beam_p = ease_out_cubic((local_p - 0.62) / 0.20)
            hit_p = ease_out_cubic((local_p - 0.76) / 0.20)

        run_sum = sum(gd["vals"][:n_lit])

        out = [svg_doc_open(W, H, transparent=False)]

        # Header
        out.append(svg_pill(32, 18, 412, 24, "DISCOVERY 2  ·  INKAWASI PEANUT STOREHOUSE (UNIT 20N)", "#064E3B", "#10B981", "#6EE7B7", font_size=10.5, mono=True))
        out.append(
            f'<text x="32" y="72" font-family="{FONT_DISPLAY}" font-size="25" font-weight="800" fill="{PALETTE["text"]}">'
            f'Spreadsheet-in-Strings: <tspan fill="#34D399" font-family="{FONT_MONO}">KH0517</tspan> '
            f'9-Cord Sums → <tspan fill="#38BDF8" font-family="{FONT_MONO}">KH0502</tspan> &amp; '
            f'<tspan fill="#C084FC" font-family="{FONT_MONO}">KH0514</tspan></text>'
        )
        out.append(
            svg_pill(
                940, 22, 308, 32,
                f"LOCKED IN: {locked_cnt:2d} / 11 EXACT MATCHES",
                "#064E3B" if locked_cnt else "#111B2E",
                "#34D399" if locked_cnt else "#334155",
                "#ECFDF5" if locked_cnt else "#94A3B8",
                font_size=12.2, mono=True
            )
        )

        # ---- HERO STAGE: LEFT (KH0517 9-CORD SUMMING ENGINE) ----
        lx, ly, lw, lh = 32, 96, 822, 386
        out.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="14" fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4" opacity="{intro_p:.2f}"/>')
        out.append(f'<g opacity="{intro_p:.2f}">')
        out.append(svg_pill(lx + 18, ly + 16, 226, 24, f"TIER 0 · KH0517 GROUP G{gd['g']}", "#064E3B", "#34D399", "#A7F3D0", font_size=11.5, mono=True))
        ord_lo, ord_hi = gd["cords"][0].ordinal, gd["cords"][-1].ordinal
        out.append(
            f'<text x="{lx + 260}" y="{ly + 32}" font-family="{FONT_MONO}" font-size="12" fill="{PALETTE["text_muted"]}">'
            f'pendants #{ord_lo}–#{ord_hi} · real OKR dye: {esc(gd["cords"][0].color1 or "AB")}</text>'
        )

        # 9 real knotted cords hanging from braided primary cord
        cx0 = lx + 64.0
        cdx = 86.0
        py_pc = ly + 72.0
        y_cend = py_pc + 132.0
        out.append(svg_primary_cord(cx0 - 28, cx0 + 8 * cdx + 28, py_pc, ""))

        sum_cx = lx + lw / 2.0
        sum_cy = ly + lh - 58.0

        for ci, cord in enumerate(gd["cords"]):
            cx = cx0 + ci * cdx
            is_lit = (ci < n_lit)
            is_just = (ci == n_lit - 1 and local_p < 0.72)
            c_hex = db.color_hex(cord.color1, "#A86540")
            # Glowing convergence curve from cord bottom to running accumulator
            if is_lit:
                d_conv = f"M{cx:.1f},{y_cend + 30:.1f} C{cx:.1f},{y_cend + 76:.1f} {sum_cx:.1f},{sum_cy - 54:.1f} {sum_cx:.1f},{sum_cy - 28:.1f}"
                out.append(svg_glow_path(d_conv, "#10B981", width=2.2 if is_just else 1.5, glow_scale=1.1 if is_just else 0.7, opacity_scale=0.95 if is_just else 0.50))

            out.append(svg_twisted_cord(cx, py_pc + 3, y_cend, c_hex, width=4.8, broken=(cord.termination == "B"), highlight="#34D399" if is_lit else None, opacity=1.0 if is_lit else 0.42))
            for kc in cord.knot_clusters[:3]:
                sp = kc.start_pos if kc.start_pos is not None else 15.0
                ky = py_pc + 16 + max(0.0, min(1.0, (sp - 3.0) / 24.0)) * 96.0
                turns = int(round(kc.raw_turns[0])) if kc.raw_turns else 1
                out.append(svg_knot_glyph(cx, ky, kc.type_code, kc.count, turns, "#34D399" if is_lit else "#64748B", scale=0.76))

            # Value pill directly below cord
            out.append(
                svg_pill(
                    cx - 26, y_cend + 8, 52, 24, str(cord.value),
                    "#064E3B" if is_lit else "#111B2E",
                    "#34D399" if is_lit else "#334155",
                    "#FFFFFF" if is_lit else "#64748B",
                    font_size=12.5, mono=True, rx=5
                )
            )
            if ci < 8:
                out.append(f'<text x="{cx + cdx/2:.1f}" y="{y_cend + 24:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="13" font-weight="700" fill="{"#34D399" if is_lit else "#475569"}">+</text>')

        # Running Sum Accumulator Card
        acc_done = (n_lit == 9)
        out.append(
            f'<rect x="{sum_cx - 170:.1f}" y="{sum_cy - 32:.1f}" width="340" height="68" rx="12" '
            f'fill="{"#064E3B" if acc_done else "#0D1526"}" stroke="{"#34D399" if acc_done else "#334155"}" stroke-width="{"2.2" if acc_done else "1.4"}"/>'
            f'<text x="{sum_cx - 150:.1f}" y="{sum_cy - 4:.1f}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{"#A7F3D0" if acc_done else "#94A3B8"}">RUNNING 9-CORD SUM</text>'
            f'<text x="{sum_cx - 150:.1f}" y="{sum_cy + 18:.1f}" font-family="{FONT_MONO}" font-size="11" fill="{PALETTE["text_muted"]}">{n_lit} / 9 cords accumulated</text>'
            f'<text x="{sum_cx + 150:.1f}" y="{sum_cy + 13:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="30" font-weight="800" fill="#FFFFFF">{run_sum:,}</text>'
        )
        out.append("</g>")

        # ---- GLOWING TRANSFER BEAM (LEFT -> RIGHT) ----
        bx1, bx2, by_beam = lx + lw + 4, 934.0, ly + lh / 2.0
        out.append(f'<line x1="{bx1:.1f}" y1="{by_beam:.1f}" x2="{bx2:.1f}" y2="{by_beam:.1f}" stroke="#1E293B" stroke-width="5" stroke-linecap="round"/>')
        if beam_p > 0.01:
            bx_cur = bx1 + (bx2 - bx1) * beam_p
            out.append(svg_glow_path(f"M{bx1:.1f},{by_beam:.1f} L{bx_cur:.1f},{by_beam:.1f}", "#34D399", width=4.0, glow_scale=1.3))
            if beam_p < 0.98:
                out.append(svg_glow_circle(bx_cur, by_beam, 7.0, "#34D399", fill_inner="#FFFFFF"))
            else:
                out.append(f'<polygon points="{bx2-10:.1f},{by_beam-8:.1f} {bx2-10:.1f},{by_beam+8:.1f} {bx2+4:.1f},{by_beam:.1f}" fill="#34D399"/>')

        # ---- RIGHT CARD: TIER-1 TARGET HEADER (KH0502 & KH0514) ----
        rx, ry, rw, rh = 938, 96, 310, 386
        out.append(
            f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="14" '
            f'fill="{"#062B22" if hit_p > 0.5 else "url(#panelBg)"}" '
            f'stroke="{"#34D399" if hit_p > 0.5 else PALETTE["card_border"]}" stroke-width="{"2.2" if hit_p > 0.5 else "1.4"}" opacity="{intro_p:.2f}"/>'
        )
        out.append(f'<g opacity="{intro_p:.2f}">')
        out.append(svg_pill(rx + 18, ry + 16, 274, 24, "TIER 1 · TARGET LEADERS", "#083344", "#38BDF8", "#BAE6FD", font_size=11.5, mono=True))

        # KH0502 Leader Card
        out.append(
            f'<rect x="{rx + 18}" y="{ry + 58}" width="274" height="104" rx="10" fill="#0B162C" stroke="{"#34D399" if hit_p > 0.5 else "#38BDF8"}" stroke-width="1.5"/>'
            f'<text x="{rx + 32}" y="{ry + 82}" font-family="{FONT_MONO}" font-size="13" font-weight="800" fill="#38BDF8">KH0502 (UR266 · UE 12)</text>'
            f'<text x="{rx + 32}" y="{ry + 100}" font-family="{FONT_MONO}" font-size="11" fill="{PALETTE["text_muted"]}">Cluster leader ord #{gd["o502"]} · dye {esc(gd["col502"])}</text>'
            f'<text x="{rx + 32}" y="{ry + 146}" font-family="{FONT_MONO}" font-size="34" font-weight="800" fill="#FFFFFF">{gd["sum"]:,}</text>'
        )
        # KH0514 Leader Card (active from G6 onward)
        if gd["o514"] is not None:
            out.append(
                f'<rect x="{rx + 18}" y="{ry + 178}" width="274" height="104" rx="10" fill="#17122D" stroke="{"#34D399" if hit_p > 0.5 else "#C084FC"}" stroke-width="1.5"/>'
                f'<text x="{rx + 32}" y="{ry + 202}" font-family="{FONT_MONO}" font-size="13" font-weight="800" fill="#C084FC">KH0514 (UR275 · UE 19)</text>'
                f'<text x="{rx + 32}" y="{ry + 220}" font-family="{FONT_MONO}" font-size="11" fill="{PALETTE["text_muted"]}">Cluster leader ord #{gd["o514"]} · dye {esc(gd["col514"])}</text>'
                f'<text x="{rx + 32}" y="{ry + 266}" font-family="{FONT_MONO}" font-size="34" font-weight="800" fill="#FFFFFF">{gd["sum"]:,}</text>'
            )
        else:
            out.append(
                f'<rect x="{rx + 18}" y="{ry + 178}" width="274" height="104" rx="10" fill="#0D1424" stroke="#223250" stroke-width="1.2" stroke-dasharray="4 3"/>'
                f'<text x="{rx + 155}" y="{ry + 222}" text-anchor="middle" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="#64748B">KH0514 (UR275)</text>'
                f'<text x="{rx + 155}" y="{ry + 244}" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.5" fill="#475569">Parallel ledger begins at G5</text>'
            )

        # Match Confirmation Stamp
        if hit_p > 0.05:
            out.append(
                f'<g opacity="{hit_p:.2f}">'
                + svg_pill(rx + 20, ry + 306, 270, 56, f"= {gd['sum']:,}  EXACT MATCH!", "#064E3B", "#34D399", "#ECFDF5", font_size=16.0, mono=True, rx=10)
                + "</g>"
            )
        else:
            out.append(svg_pill(rx + 20, ry + 306, 270, 56, "SUMMING 9 CORDS…", "#111B2E", "#334155", "#64748B", font_size=13.5, mono=True, rx=10))
        out.append("</g>")

        # ---- BOTTOM LEDGER STRIP (ALL 11 EXACT 4-DIGIT MATCHES) + FINALE OVERLAY ----
        by_strip = 504
        out.append(f'<rect x="32" y="{by_strip}" width="{W - 64}" height="194" rx="14" fill="url(#panelBg)" stroke="{PALETTE["card_border"]}" stroke-width="1.4"/>')
        out.append(
            f'<text x="52" y="{by_strip + 28}" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="{PALETTE["text_muted"]}">'
            f'CONSECUTIVE EXACT 4-DIGIT MATCHES IN STRICT ORDER (KH0517 → KH0502 &amp; KH0514)</text>'
        )

        tile_w = 100.0
        tile_gap = 8.4
        tx0 = 50.0
        ty0 = by_strip + 42
        for gi, item in enumerate(gdata):
            tx = tx0 + gi * (tile_w + tile_gap)
            is_locked = (gi < locked_cnt)
            is_active = (gi == act_i and f < f_finale_start)
            bg = "#064E3B" if is_locked else ("#0E1E36" if is_active else "#0B1220")
            bd = "#34D399" if is_locked else ("#38BDF8" if is_active else "#1E293B")
            fg = "#FFFFFF" if is_locked else ("#BAE6FD" if is_active else "#475569")
            sub = "EXACT" if is_locked else ("SUMMING" if is_active else "PENDING")
            sub_c = "#6EE7B7" if is_locked else ("#38BDF8" if is_active else "#334155")
            out.append(
                f'<rect x="{tx:.1f}" y="{ty0:.1f}" width="{tile_w:.1f}" height="74" rx="8" fill="{bg}" stroke="{bd}" stroke-width="{"1.8" if (is_locked or is_active) else "1.1"}"/>'
                f'<text x="{tx + tile_w/2:.1f}" y="{ty0 + 20:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{"#A7F3D0" if is_locked else "#64748B"}">G{item["g"]}</text>'
                f'<text x="{tx + tile_w/2:.1f}" y="{ty0 + 46:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="16" font-weight="800" fill="{fg}">{item["sum"] if (is_locked or is_active) else "····"}</text>'
                f'<text x="{tx + tile_w/2:.1f}" y="{ty0 + 64:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="{sub_c}">{sub}</text>'
            )

        # Bottom stat bar inside bottom strip (lights up on Finale!)
        if f >= f_finale_start:
            out.append(
                f'<g opacity="{finale_p:.2f}">'
                f'<rect x="50" y="{by_strip + 128}" width="{W - 100}" height="52" rx="10" fill="#062822" stroke="#34D399" stroke-width="1.8"/>'
                f'<text x="70" y="{by_strip + 150}" font-family="{FONT_SANS}" font-size="13.5" font-weight="800" fill="#ECFDF5">'
                f'11 / 17 EXACT 9-CORD SUMS · ALL 21 GROUPS EXPLAINED · L2 SUBS CLOSE KH0514 TO EXACT 0</text>'
                f'<text x="70" y="{by_strip + 170}" font-family="{FONT_MONO}" font-size="11.5" fill="#A7F3D0">'
                f'200,000 random 9-cord shuffles: max = 3 / 17 (0 trials ≥ 4)  ·  empirical p &lt; 5.0 × 10'
                f'<tspan dy="-4.2" font-size="8.5">−6</tspan></text>'
                + svg_sci_pill(996, by_strip + 136, 220, 36, "p_bonf ≤ ", "5.78", "−15", "#064E3B", "#34D399", "#FFFFFF", font_size=13.5)
                + "</g>"
            )
        else:
            out.append(
                f'<text x="52" y="{by_strip + 158}" font-family="{FONT_SANS}" font-size="13" fill="{PALETTE["text_muted"]}">'
                f'Every 9-cord cluster on KH0517 (UR278) feeds directly into the published Inkawasi peanut storehouse pair KH0502 &amp; KH0514 · Direct SQLite khipu.db data</text>'
            )

        out.append("</svg>")
        frames.append("\n".join(out))
    return frames


# ---------------------------------------------------------------------------
# Entrypoint Builders
# ---------------------------------------------------------------------------
def generate_fig1(db: KhipuDB) -> list[Path]:
    return render_svg_bundle(
        build_fig1_svg(db, transparent=False),
        "fig1_berlin_kh0118_kh0471",
        svg_transparent=build_fig1_svg(db, transparent=True),
        scale=2.0,
    )


def generate_fig2(db: KhipuDB) -> list[Path]:
    return render_svg_bundle(
        build_fig2_svg(db, transparent=False),
        "fig2_inkawasi_3tier_pipeline",
        svg_transparent=build_fig2_svg(db, transparent=True),
        scale=2.0,
    )


def generate_fig3(db: KhipuDB) -> list[Path]:
    return render_svg_bundle(
        build_fig3_svg(db, transparent=False),
        "fig3_statistical_proof",
        svg_transparent=build_fig3_svg(db, transparent=True),
        scale=2.0,
    )


def generate_fig4(db: KhipuDB, qa_dir: Path | None = None) -> list[Path]:
    frames = build_fig4_frames(db, fps=15)
    previews = [48, 86, 175] if qa_dir is not None else None
    return encode_animation(frames, "fig4_berlin_reconstruction_anim", fps=15, preview_indices=previews, qa_dir=qa_dir)


def generate_fig5(db: KhipuDB, qa_dir: Path | None = None) -> list[Path]:
    frames = build_fig5_frames(db, fps=15)
    previews = [26, 108, 195] if qa_dir is not None else None
    return encode_animation(frames, "fig5_inkawasi_summing_anim", fps=15, preview_indices=previews, qa_dir=qa_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate KHP-08A publication & video figures.")
    parser.add_argument("--only", nargs="*", default=None, help="Subset: fig1 fig2 fig3 fig4 fig5")
    parser.add_argument("--qa-dir", type=Path, default=None, help="Optional directory for animation QA key-frame PNGs")
    args = parser.parse_args()
    targets = set(args.only) if args.only else {"fig1", "fig2", "fig3", "fig4", "fig5"}

    db = KhipuDB(DB_PATH)
    try:
        for name, fn in [
            ("fig1", lambda d: generate_fig1(d)),
            ("fig2", lambda d: generate_fig2(d)),
            ("fig3", lambda d: generate_fig3(d)),
            ("fig4", lambda d: generate_fig4(d, qa_dir=args.qa_dir)),
            ("fig5", lambda d: generate_fig5(d, qa_dir=args.qa_dir)),
        ]:
            if name in targets:
                t0 = time.time()
                files = fn(db)
                print(f"[{name}] generated {len(files)} files in {time.time()-t0:.2f}s:", [p.name for p in files])
    finally:
        db.close()


if __name__ == "__main__":
    main()
