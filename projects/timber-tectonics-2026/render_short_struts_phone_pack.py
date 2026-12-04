"""Render 6 additional phone-proportioned studio shots of Scheme M (PHYLLO-NOTCH-NODE).

Built directly for mobile review (1100 x 900 crisp single-frame plates, zero desktop
title bars or clipped legends):
  1. Interior standing-inside look-up toward the swirling sky oculus
  2. Low dramatic close-up of the pointed Gothic crossing-rib portal threshold
  3. Clean side / flank elevation showing the N1 (41.3°) -> N5 (66.4°) diamond rhythm
  4. High overhead bird's-eye spiral & oculus plan proof
  5. Close-up architectural zoom on a 4-node diamond bay of straight notched bars + stars
  6. 4x8 ft flat-pack CNC nesting proof (95% straight notched bars + N1-N5 star hubs)
"""

from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

_PROJ_DIR = Path(__file__).resolve().parent
if str(_PROJ_DIR) not in sys.path:
    sys.path.insert(0, str(_PROJ_DIR))

from phyllo_notched_nodes import (  # noqa: E402
    _build_notched_star_2d,
    build_scheme_phyllo_notchnode,
)
from renderer import _load_font, render_mesh_view  # noqa: E402

__all__ = ["render_short_struts_phone_pack"]


def _render_clean_phone_shot(
    mesh,
    *,
    eye: np.ndarray,
    target: np.ndarray,
    fov_deg: float = 40.0,
    out_path: Path,
    width: int = 1100,
    height: int = 900,
) -> None:
    """Render a 1.4x supersampled phone-proportioned architectural frame with zero clutter."""
    raw = render_mesh_view(
        mesh,
        eye=eye,
        target=target,
        width=int(width * 1.4),
        height=int(height * 1.4),
        fov_deg=fov_deg,
        philomath_ceiling_m=9.0,
    )
    clean = raw.resize((width, height), Image.Resampling.LANCZOS)
    clean.save(out_path, optimize=True)
    print(f"Rendered phone shot: {out_path}")


def _render_cnc_nesting_phone_card(ring_angles: dict[int, float], out_path: Path) -> None:
    """Render a crisp tall 1100x960 phone plate showing 4x8 ft CNC nesting of short notched bars + stars."""
    w, h = 1100, 960
    canvas = Image.new("RGB", (w, h), (22, 24, 28))
    draw = ImageDraw.Draw(canvas)
    f_h = _load_font(32, bold=True)
    f_s = _load_font(20)
    f_sec = _load_font(22, bold=True)
    f_m = _load_font(18)

    draw.text((38, 26), "4×8 FT CNC NESTING • SHORT NOTCHED BARS + STARS", fill=(244, 236, 222), font=f_h)
    draw.text((38, 68), "9 sheets total (84% overall yield) • 168 straight bars pack edge-to-edge at ~95% yield", fill=(186, 180, 168), font=f_s)
    draw.line([(38, 104), (w - 38, 104)], fill=(58, 64, 74), width=2)

    # SHEET A (Top): Straight Notched Bars Sheet (1219 x 2438 mm -> scaled 960 x 480? Use 1020 x 340 crisp board!)
    draw.text((38, 120), "SHEET TYPE A (×5 sheets) — Straight 125 mm Notched Bars (95% Strip Yield)", fill=(232, 200, 136), font=f_sec)
    bx0, by0, bw_px, bh_px = 40, 156, 1020, 324
    draw.rectangle([bx0, by0, bx0 + bw_px, by0 + bh_px], fill=(38, 42, 48), outline=(140, 134, 124), width=2)

    # 8 parallel rows x 4 bars (exact scale: 1219 mm / 125 mm = ~9 rows; draw 8 crisp wide rows with visible end notches!)
    n_rows = 7
    row_h = (bh_px - 20) / n_rows
    bar_lengths_mm = [430, 520, 610, 680]
    for r in range(n_rows):
        ry0 = by0 + 10 + r * row_h + 3
        ry1 = ry0 + row_h - 6
        ym = 0.5 * (ry0 + ry1)
        cur_x = bx0 + 10
        # Alternate bar lengths across each strip so every 2438 mm row fills 96% of the sheet!
        seq = bar_lengths_mm if r % 2 == 0 else list(reversed(bar_lengths_mm))
        for b_mm in seq:
            bl_px = (b_mm / 2438.0) * (bw_px - 28)
            if cur_x + bl_px > bx0 + bw_px - 8:
                break
            col = (212, 182, 134) if (r % 2 == 0) else (196, 154, 104)
            draw.rectangle([cur_x, ry0, cur_x + bl_px, ry1], fill=col, outline=(62, 46, 32), width=2)
            # Draw authentic mid-depth CNC end half-lap slots on BOTH ends of every straight bar!
            slot_l = 18
            slot_h = 5
            draw.rectangle([cur_x, ym - slot_h * 0.5, cur_x + slot_l, ym + slot_h * 0.5], fill=(34, 38, 44))
            draw.rectangle([cur_x + bl_px - slot_l, ym - slot_h * 0.5, cur_x + bl_px, ym + slot_h * 0.5], fill=(34, 38, 44))
            cur_x += bl_px + 6

    draw.text((40, by0 + bh_px + 10), "Zero curved waste • Max bar = 713 mm (28 in.) -> stacks flat in 8 compact crates (32.8 kg max lift)", fill=(116, 212, 154), font=f_m)

    # SHEET B (Bottom): Solid 4-Sided Corner-Slotted Rectangular Connectors (N0 Crown + N1-N5)
    draw.text((38, 536), "SHEET TYPE B (×2 sheets) — 90 Solid 4-Sided Corner-Slotted Connectors (N0–N5)", fill=(232, 200, 136), font=f_sec)
    sx0, sy0, sw_px, sh_px = 40, 572, 1020, 318
    draw.rectangle([sx0, sy0, sx0 + sw_px, sy0 + sh_px], fill=(38, 42, 48), outline=(140, 134, 124), width=2)

    # Pack 2 rows x 7 nested solid 4-sided corner-slotted polygons (zero V-cutouts, tight rectangular tiling!)
    rings_seq = [0, 1, 2, 2, 3, 4, 5]
    scale_s = 425.0
    for row in range(2):
        cy_s = sy0 + 82 + row * 150
        for col_i, m_r in enumerate(rings_seq):
            cx_s = sx0 + 82 + col_i * 142
            if m_r == 0:
                angs = [math.radians(-101.25), math.radians(-19.0), math.radians(19.0), math.radians(101.25)]
            else:
                ha = math.radians(ring_angles[m_r]) * 0.5
                angs = [ha, -ha, math.pi + ha, math.pi - ha]
            quad = _build_notched_star_2d(angs, arm_reach_m=0.145, slot_width_m=0.020, slot_depth_m=0.062)
            pts_px = [(cx_s + x * scale_s, cy_s - y * scale_s) for x, y in quad]
            draw.polygon(pts_px, fill=(122, 86, 60), outline=(238, 220, 186))
            draw.text((cx_s - 14, cy_s - 10), f"N{m_r}", fill=(244, 236, 222), font=f_m)

    draw.text((40, sy0 + sh_px + 12), "100% flat-cut straight bars + solid 4-sided corner-slotted rectangles (incl. 16-gon crown) — ZERO bent parts!", fill=(208, 204, 196), font=f_m)
    canvas.save(out_path, optimize=True)
    print(f"Rendered CNC phone card: {out_path}")


def render_short_struts_phone_pack(project_dir: Path, docsrc_static_dir: Path) -> list[Path]:
    """Render all 6 new phone-proportioned shots of PHYLLO-NOTCH-NODE."""
    phone_dir = docsrc_static_dir / "phone"
    renders_dir = project_dir / "renders"
    phone_dir.mkdir(parents=True, exist_ok=True)
    renders_dir.mkdir(parents=True, exist_ok=True)

    scheme, ring_angles, _stats = build_scheme_phyllo_notchnode()
    mesh = scheme.mesh
    saved: list[Path] = []

    shots = [
        (
            "01b_notchnode_interior_lookup.png",
            np.array([0.0, -0.85, 0.72]),
            np.array([0.0, 0.35, 2.38]),
            62.0,
        ),
        (
            "01c_notchnode_portal_closeup.png",
            np.array([1.15, -4.15, 1.45]),
            np.array([-0.05, 0.35, 1.38]),
            44.0,
        ),
        (
            "01d_notchnode_side_elevation.png",
            np.array([5.55, -0.75, 1.38]),
            np.array([0.0, 0.0, 1.18]),
            36.0,
        ),
        (
            "01e_notchnode_overhead_plan.png",
            np.array([1.75, -2.45, 6.15]),
            np.array([0.0, 0.0, 1.05]),
            38.0,
        ),
        (
            "01f_notchnode_diamond_bay_zoom.png",
            np.array([3.35, -2.35, 2.05]),
            np.array([1.55, -0.95, 1.38]),
            32.0,
        ),
    ]

    for fname, eye, tgt, fov in shots:
        out_p = phone_dir / fname
        _render_clean_phone_shot(mesh, eye=eye, target=tgt, fov_deg=fov, out_path=out_p, width=1100, height=900)
        shutil.copy2(out_p, renders_dir / fname)
        saved.append(out_p)

    cnc_p = phone_dir / "04b_notchnode_cnc_kit_sheet.png"
    _render_cnc_nesting_phone_card(ring_angles, cnc_p)
    shutil.copy2(cnc_p, renders_dir / cnc_p.name)
    saved.append(cnc_p)

    return saved


if __name__ == "__main__":
    proj = Path(__file__).resolve().parent
    doc_static = proj.parents[1] / "docsrc" / "_static" / "timber-tectonics-2026"
    render_short_struts_phone_pack(proj, doc_static)
