"""Build separate Mount Angel Butte broad-site analysis, IngeTrazo .igz, and WebGL2 3D viewer.

Strictly isolated inside ``phiarchitect/fabrica/projects/mount-angel-site/`` — never writes
to ``phiarchitect/mountangel``. Reuses ``phiarchitect.fabrica.{botany,ingetrazo_kit,vocabulary,webscene}``.

Usage:
    # Phase 1: Analyze 1 m LiDAR, soils, buildings, trees + generate diagnostic plate & WebGL2 viewer
    /home/phi/PROJECTS/geometor/.venv/bin/python projects/mount-angel-site/build_mount_angel_site.py --phase analyze-web

    # Phase 2: Build watertight IngeTrazo .igz broad-site model (8 Capas 2.0 activity layers)
    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python projects/mount-angel-site/build_mount_angel_site.py --phase igz
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from pathlib import Path
from typing import Any

PROJ_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJ_DIR / "data"
RENDERS_DIR = PROJ_DIR / "renders"
VIEWER_DIR = PROJ_DIR / "viewer"
FAB_ROOT = PROJ_DIR.parents[1]
FAB_SRC = FAB_ROOT / "src"
if str(FAB_SRC) not in sys.path:
    sys.path.insert(0, str(FAB_SRC))
if str(PROJ_DIR) not in sys.path:
    sys.path.insert(0, str(PROJ_DIR))

from fetch_mount_angel_gis import wgs84_to_utm10n  # noqa: E402
from phiarchitect.fabrica.botany import TreeSpec, detect_trees_from_chm  # noqa: E402
from phiarchitect.fabrica.vocabulary import SiteDatum  # noqa: E402
from phiarchitect.fabrica.webscene import export_site_web_viewer  # noqa: E402

FT_TO_M = 0.3048
M2_TO_ACRES = 1.0 / 4046.8564224
REF_NORTH_CW_DEG = 26.81


def _ring_area_centroid(ring: list[tuple[float, float]]) -> tuple[float, tuple[float, float]]:
    n = len(ring)
    if n < 3:
        return 0.0, (0.0, 0.0)
    a2 = cx = cy = 0.0
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        a2 += cr
        cx += (x0 + x1) * cr
        cy += (y0 + y1) * cr
    if abs(a2) < 1e-9:
        return 0.0, (sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n)
    return abs(a2) * 0.5, (cx / (3.0 * a2), cy / (3.0 * a2))


def _utm_to_lib_ref_ft(dx_m: float, dy_m: float) -> tuple[float, float]:
    """Convert True-North local metres (relative to Library WP #3) -> Library Ref-North feet."""
    th = math.radians(REF_NORTH_CW_DEG)
    x_ref_m = dx_m * math.cos(th) - dy_m * math.sin(th)
    y_ref_m = dx_m * math.sin(th) + dy_m * math.cos(th)
    return x_ref_m / FT_TO_M, y_ref_m / FT_TO_M


def _lib_ref_ft_to_utm(x_ft: float, y_ft: float) -> tuple[float, float]:
    """Convert Library Ref-North feet -> True-North local metres relative to Library WP #3."""
    th = math.radians(REF_NORTH_CW_DEG)
    xm = x_ft * FT_TO_M
    ym = y_ft * FT_TO_M
    dx_m = xm * math.cos(th) + ym * math.sin(th)
    dy_m = -xm * math.sin(th) + ym * math.cos(th)
    return dx_m, dy_m


def _synthetic_mountangel_z_m(x_ft: float, y_ft: float) -> float:
    """Read-only analytical formula matching mountangel/site_terrain.py for delta comparison."""
    def _smoothstep(edge0: float, edge1: float, x: float) -> float:
        t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
        return t * t * (3.0 - 2.0 * t)

    if -140.0 <= x_ft <= 115.0 and -70.0 <= y_ft <= 110.0:
        if y_ft <= -42.0:
            return 0.32 - 0.002 * max(0.0, -42.0 - y_ft) - 0.0008 * max(0.0, abs(x_ft) - 70.0)
        if y_ft <= 88.0:
            t = (y_ft + 42.0) / 130.0
            s = t * t * (3.0 - 2.0 * t)
            z = 0.32 * (1.0 - s) + (-9.85) * s
        else:
            z = -9.85 - 2.35 * ((y_ft - 88.0) / 54.0)
        return z - 0.000045 * (x_ft * x_ft)

    if x_ft < -140.0:
        w = _smoothstep(-140.0, -240.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 12.0 * w
    elif x_ft > 115.0:
        w = _smoothstep(115.0, 195.0, x_ft)
        y_crest = -42.0 * (1.0 - w) + 18.0 * w
    else:
        y_crest = -42.0

    if y_ft <= y_crest:
        z = 0.30 - 0.0003 * max(0.0, y_crest - y_ft)
        if y_ft < -455.0:
            z -= 0.065 * (-455.0 - y_ft)
        if x_ft < -500.0:
            z -= 0.030 * (-500.0 - x_ft)
        elif x_ft > 510.0:
            z -= 0.030 * (x_ft - 510.0)
        return z
    dy = y_ft - y_crest
    if dy <= 130.0:
        t = dy / 130.0
        s = t * t * (3.0 - 2.0 * t)
        z = 0.30 * (1.0 - s) + (-9.85) * s
    else:
        z = -9.85 - 2.35 * ((dy - 130.0) / 54.0)
    if x_ft < -500.0:
        z -= 0.020 * (-500.0 - x_ft)
    elif x_ft > 510.0:
        z -= 0.020 * (x_ft - 510.0)
    return z


def _stitch_esri_ortho_utm10n(
    bbox_meta: dict[str, Any],
    out_png: Path,
    pixel_size_m: float = 1.0,
) -> Path:
    """Stitch Esri World Imagery tiles and reproject accurately onto the UTM 10N raster grid."""
    import numpy as np
    from PIL import Image

    tiles_meta = json.loads((DATA_DIR / "esri_tiles_meta.json").read_text(encoding="utf-8"))
    z = int(tiles_meta["z"])
    ix0, ix1 = int(tiles_meta["ix0"]), int(tiles_meta["ix1"])
    iy0, iy1 = int(tiles_meta["iy0"]), int(tiles_meta["iy1"])
    tile_dir = DATA_DIR / f"esri_z{z}"

    nx = ix1 - ix0 + 1
    ny = iy1 - iy0 + 1
    mosaic = Image.new("RGB", (nx * 256, ny * 256))
    for ty in range(iy0, iy1 + 1):
        for tx in range(ix0, ix1 + 1):
            p = tile_dir / f"{z}_{tx}_{ty}.jpg"
            if p.exists():
                with Image.open(p) as im:
                    mosaic.paste(im.convert("RGB"), ((tx - ix0) * 256, (ty - iy0) * 256))
    m_arr = np.asarray(mosaic, dtype=np.uint8)
    mh, mw, _ = m_arr.shape

    e0, n0, e1, n1 = bbox_meta["utm10n_bbox"]
    out_w = int(round((e1 - e0) / pixel_size_m))
    out_h = int(round((n1 - n0) / pixel_size_m))

    # Inverse UTM 10N -> WGS84 vectorized across the raster grid
    ee = e0 + (np.arange(out_w, dtype=np.float64) + 0.5) * pixel_size_m
    nn = n1 - (np.arange(out_h, dtype=np.float64) + 0.5) * pixel_size_m
    e_grid, n_grid = np.meshgrid(ee, nn)

    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    e1_k = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))
    k0 = 0.9996
    x = e_grid - 500000.0
    m_val = n_grid / k0
    mu = m_val / (a * (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0))
    phi1 = (
        mu
        + (3.0 * e1_k / 2.0 - 27.0 * e1_k**3 / 32.0) * np.sin(2.0 * mu)
        + (21.0 * e1_k**2 / 16.0 - 55.0 * e1_k**4 / 32.0) * np.sin(4.0 * mu)
        + (151.0 * e1_k**3 / 96.0) * np.sin(6.0 * mu)
        + (1097.0 * e1_k**4 / 512.0) * np.sin(8.0 * mu)
    )
    sin_p = np.sin(phi1)
    cos_p = np.cos(phi1)
    tan_p = np.tan(phi1)
    n1_val = a / np.sqrt(1.0 - e2 * sin_p**2)
    t1 = tan_p**2
    c1 = ep2 * cos_p**2
    r1 = a * (1.0 - e2) / np.power(1.0 - e2 * sin_p**2, 1.5)
    d_val = x / (n1_val * k0)

    lat_rad = phi1 - (n1_val * tan_p / r1) * (
        d_val**2 / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1**2 - 9.0 * ep2) * d_val**4 / 24.0
        + (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1**2 - 252.0 * ep2 - 3.0 * c1**2)
        * d_val**6
        / 720.0
    )
    lon_rad = math.radians(-123.0) + (
        d_val
        - (1.0 + 2.0 * t1 + c1) * d_val**3 / 6.0
        + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1**2 + 8.0 * ep2 + 24.0 * t1**2) * d_val**5 / 120.0
    ) / cos_p
    lat_deg = np.degrees(lat_rad)
    lon_deg = np.degrees(lon_rad)

    n_tiles = 2**z
    px_f = ((lon_deg + 180.0) / 360.0 * n_tiles - ix0) * 256.0
    py_f = ((1.0 - np.arcsinh(np.tan(np.radians(lat_deg))) / math.pi) / 2.0 * n_tiles - iy0) * 256.0
    px_i = np.clip(np.round(px_f).astype(np.int32), 0, mw - 1)
    py_i = np.clip(np.round(py_f).astype(np.int32), 0, mh - 1)
    out_arr = m_arr[py_i, px_i]
    Image.fromarray(out_arr, mode="RGB").save(out_png)
    return out_png


def _make_ground_z_fn(
    dtm_local_m: Any,
    e0: float,
    n1: float,
    lib_e: float,
    lib_n: float,
    px: float = 1.0,
) -> Any:
    """Return bilinear ground elevation lookup in local metres (relative to valley base)."""
    rows, cols = dtm_local_m.shape

    def _lookup(x_m: float, y_m: float) -> float:
        e = lib_e + x_m
        n = lib_n + y_m
        cf = (e - e0) / px - 0.5
        rf = (n1 - n) / px - 0.5
        c0 = max(0, min(cols - 2, math.floor(cf)))
        r0 = max(0, min(rows - 2, math.floor(rf)))
        tx = max(0.0, min(1.0, cf - c0))
        ty = max(0.0, min(1.0, rf - r0))
        z00 = float(dtm_local_m[r0, c0])
        z10 = float(dtm_local_m[r0, c0 + 1])
        z01 = float(dtm_local_m[r0 + 1, c0])
        z11 = float(dtm_local_m[r0 + 1, c0 + 1])
        return (
            z00 * (1 - tx) * (1 - ty)
            + z10 * tx * (1 - ty)
            + z01 * (1 - tx) * ty
            + z11 * tx * ty
        )

    return _lookup


def _point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _assign_willamette_species(
    height_m: float,
    crown_m: float,
    elev_asl_m: float,
    x_m: float,
    y_m: float,
) -> str:
    """Assign a realistic Willamette Valley / Mount Angel Butte species from LiDAR metrics."""
    # Tall monumental spires (> 28 m) on the Butte -> Giant Sequoia / towering conifer silhouette
    if height_m >= 28.0:
        return "giant_sequoia"
    # Broad flat-crowned hilltop specimens near the Quad (elev > 136 m, aspect ratio broad)
    if elev_asl_m >= 134.0 and crown_m >= 5.2 and height_m >= 16.0:
        return "cedar_lebanon"
    # Deterministic mix of Oregon White Oak (dominant native Butte woodland) and Copper Beech accents
    h = math.sin(x_m * 0.173 + y_m * 0.291) * 43758.5453
    frac = h - math.floor(h)
    if elev_asl_m >= 135.0 and frac > 0.72:
        return "copper_beech"
    if height_m >= 22.0 and frac < 0.55:
        return "giant_sequoia"
    return "oregon_white_oak"


def _render_analysis_plate(
    *,
    ortho_png: Path,
    dtm_asl_m: Any,
    chm_m: Any,
    bbox_meta: dict[str, Any],
    parcels: list[dict[str, Any]],
    buildings: list[dict[str, Any]],
    roads: list[list[tuple[float, float]]],
    benchmarks: list[dict[str, Any]],
    out_png: Path,
) -> dict[str, Any]:
    """Render a 2x2 architectural broad-site topographic, canopy & LiDAR-vs-synthetic plate."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from PIL import Image

    e0, n0, e1, n1 = bbox_meta["utm10n_bbox"]
    lib_e, lib_n = bbox_meta["datum_library_utm10n"]
    x_min, x_max = e0 - lib_e, e1 - lib_e
    y_min, y_max = n0 - lib_n, n1 - lib_n
    extent = [x_min, x_max, y_min, y_max]

    ortho = np.asarray(Image.open(ortho_png).convert("RGB"))
    # Compute slope in degrees & hillshade from 1 m DTM
    dy_g, dx_g = np.gradient(dtm_asl_m, 1.0, 1.0)
    slope_deg = np.degrees(np.arctan(np.hypot(dx_g, dy_g)))
    az_rad = math.radians(315.0)
    alt_rad = math.radians(38.0)
    sl_rad = np.radians(slope_deg)
    asp_rad = np.arctan2(-dy_g, dx_g)
    shade = np.clip(
        np.sin(alt_rad) * np.cos(sl_rad)
        + np.cos(alt_rad) * np.sin(sl_rad) * np.cos(az_rad - asp_rad),
        0.0,
        1.0,
    )

    fig, axes = plt.subplots(2, 2, figsize=(18, 13.5), dpi=140, facecolor="#11151b")
    fig.suptitle(
        "MOUNT ANGEL ABBEY BUTTE — BROAD-SITE 1 m DOGAMI LiDAR, MARION COUNTY GIS & CANOPY SURVEY\n"
        f"Extent: {e1 - e0} m × {n1 - n0} m (UTM 10N)  ·  "
        f"Relief: {dtm_asl_m.min() / FT_TO_M:.1f}–{dtm_asl_m.max() / FT_TO_M:.1f} ft "
        f"({dtm_asl_m.min():.1f}–{dtm_asl_m.max():.1f} m NAVD88)  ·  "
        f"Max Canopy: {chm_m.max() / FT_TO_M:.1f} ft ({chm_m.max():.1f} m)",
        color="#f1f3f5",
        fontsize=13,
        fontweight="bold",
        y=0.985,
    )

    # Library synthetic model footprint box (-560..580 ft x -480..240 ft in Ref North)
    lib_box_ref = [(-560, -480), (580, -480), (580, 240), (-560, 240), (-560, -480)]
    lib_box_utm = [_lib_ref_ft_to_utm(xf, yf) for xf, yf in lib_box_ref]

    # --- Panel 1: Aerial Ortho + Taxlots + Buildings + Roads + 10m Contours ---
    ax = axes[0, 0]
    ax.set_facecolor("#0f1419")
    ax.imshow(ortho, extent=extent, origin="upper")
    xs_grid = np.linspace(x_min, x_max, dtm_asl_m.shape[1])
    ys_grid = np.linspace(y_max, y_min, dtm_asl_m.shape[0])
    levels = np.arange(60.0, 155.0, 10.0)
    cs = ax.contour(xs_grid, ys_grid, dtm_asl_m, levels=levels, colors="#ffffff", linewidths=0.55, alpha=0.45)
    ax.clabel(cs, fmt="%d m", fontsize=6.5, colors="#f8f9fa")
    for p in parcels:
        r = p["ring_xy_m"]
        col = "#40f088" if p["managed"] else "#ced4da"
        lw = 1.6 if p["managed"] else 0.7
        ax.plot([pt[0] for pt in [*r, r[0]]], [pt[1] for pt in [*r, r[0]]], color=col, lw=lw, alpha=0.9)
    for rd in roads:
        ax.plot([pt[0] for pt in rd], [pt[1] for pt in rd], color="#ffd43b", lw=1.8, alpha=0.9)
    for b in buildings:
        r = b["ring_xy_m"]
        col = "#ff922b" if b["managed"] else "#adb5bd"
        ax.fill([pt[0] for pt in r], [pt[1] for pt in r], facecolor=col, edgecolor="#111", lw=0.6, alpha=0.82)
    ax.plot([pt[0] for pt in lib_box_utm], [pt[1] for pt in lib_box_utm], "--", color="#4dabf7", lw=1.6, label="Existing Model Box")
    ax.scatter([0.0], [0.0], c="#ff4d4d", s=55, zorder=10, edgecolors="white", lw=0.9, label="Library WP #3")
    for bm in benchmarks:
        ax.scatter([bm["x_m"]], [bm["y_m"]], marker="^", c="#ffe066", s=55, edgecolors="#111", zorder=11)
        ax.text(bm["x_m"] + 12, bm["y_m"] + 12, bm["pid"], color="#ffe066", fontsize=7, fontweight="bold")
    ax.set_title("1. Ortho + Marion Taxlots + 29 Buildings + 10 m Contours", color="#e9ecef", fontsize=10.5, pad=6)
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.tick_params(colors="#adb5bd", labelsize=8)
    ax.legend(loc="lower left", fontsize=7.5, facecolor="#181d25", edgecolor="#343a40", labelcolor="#f1f3f5")

    # --- Panel 2: Shaded Relief 1 m DTM + Slope & Cross-Section Lines ---
    ax2 = axes[0, 1]
    ax2.set_facecolor("#0f1419")
    cmap = plt.get_cmap("terrain")
    norm_z = np.clip((dtm_asl_m - dtm_asl_m.min()) / max(1.0, dtm_asl_m.max() - dtm_asl_m.min()), 0.0, 1.0)
    rgb = cmap(norm_z)[..., :3]
    shaded = np.clip(rgb * (0.35 + 0.78 * shade[..., None]), 0.0, 1.0)
    ax2.imshow(shaded, extent=extent, origin="upper")
    ax2.contour(xs_grid, ys_grid, dtm_asl_m, levels=np.arange(60.0, 155.0, 5.0), colors="#111111", linewidths=0.45, alpha=0.45)
    # Mark Reference-North N-S section right through Library WP #3 (y_ref = -500..+1200 ft)
    p_s = _lib_ref_ft_to_utm(0.0, -900.0)
    p_n = _lib_ref_ft_to_utm(0.0, 1400.0)
    ax2.plot([p_s[0], p_n[0]], [p_s[1], p_n[1]], color="#ff4d4d", lw=2.0, label="Ref-North Section A–A' (thru Library)")
    ax2.plot([x_min + 40, x_max - 40], [0.0, 0.0], color="#4dabf7", lw=1.6, ls="--", label="True E–W Section B–B' (thru Library)")
    ax2.plot([pt[0] for pt in lib_box_utm], [pt[1] for pt in lib_box_utm], "--", color="#ffffff", lw=1.1, alpha=0.8)
    ax2.scatter([0.0], [0.0], c="#ff4d4d", s=50, edgecolors="white", zorder=10)
    ax2.set_title(
        f"2. 1 m DOGAMI Bare-Earth DTM Relief (Max Slope {np.percentile(slope_deg, 99):.1f}°)",
        color="#e9ecef",
        fontsize=10.5,
        pad=6,
    )
    ax2.set_xlim(x_min, x_max)
    ax2.set_ylim(y_min, y_max)
    ax2.tick_params(colors="#adb5bd", labelsize=8)
    ax2.legend(loc="lower left", fontsize=7.5, facecolor="#181d25", edgecolor="#343a40", labelcolor="#f1f3f5")

    # --- Panel 3: 1 m LiDAR Canopy Height Model (CHM = DSM - DTM) ---
    ax3 = axes[1, 0]
    ax3.set_facecolor("#0f1419")
    im_chm = ax3.imshow(np.clip(chm_m, 0.0, 48.0), extent=extent, origin="upper", cmap="viridis")
    for b in buildings:
        r = b["ring_xy_m"]
        ax3.plot([pt[0] for pt in [*r, r[0]]], [pt[1] for pt in [*r, r[0]]], color="#ff6b6b", lw=1.0)
    ax3.plot([pt[0] for pt in lib_box_utm], [pt[1] for pt in lib_box_utm], "--", color="#ffffff", lw=1.0, alpha=0.8)
    cb = fig.colorbar(im_chm, ax=ax3, fraction=0.038, pad=0.02)
    cb.set_label("Above-Ground Height (m)", color="#ced4da", fontsize=8)
    cb.ax.tick_params(colors="#adb5bd", labelsize=7.5)
    ax3.set_title("3. 1 m LiDAR Canopy & Roof Height (CHM = DSM − DTM)", color="#e9ecef", fontsize=10.5, pad=6)
    ax3.set_xlim(x_min, x_max)
    ax3.set_ylim(y_min, y_max)
    ax3.tick_params(colors="#adb5bd", labelsize=8)

    # --- Panel 4: Exact Section A-A' (Real 1 m LiDAR vs Existing Synthetic Curve) ---
    ax4 = axes[1, 1]
    ax4.set_facecolor("#161b22")
    y_ref_fts = np.linspace(-900.0, 1400.0, 461)
    rows_n, cols_n = dtm_asl_m.shape
    dtm_prof = []
    dsm_prof = []
    synth_prof = []
    lib_ground_m = float(dtm_asl_m[int(round(n1 - lib_n)), int(round(lib_e - e0))])
    # Align synthetic z=0.32m (Library South Lawn / Level 3 entry crest) to real DTM at y_ref=-42ft
    crest_dx, crest_dy = _lib_ref_ft_to_utm(0.0, -42.0)
    crest_c = max(0, min(cols_n - 1, int(round(lib_e + crest_dx - e0))))
    crest_r = max(0, min(rows_n - 1, int(round(n1 - (lib_n + crest_dy)))))
    crest_dtm_m = float(dtm_asl_m[crest_r, crest_c])

    for yf in y_ref_fts:
        dx, dy = _lib_ref_ft_to_utm(0.0, float(yf))
        cc = max(0, min(cols_n - 1, int(round(lib_e + dx - e0))))
        rr = max(0, min(rows_n - 1, int(round(n1 - (lib_n + dy)))))
        z_d = float(dtm_asl_m[rr, cc])
        dtm_prof.append(z_d)
        dsm_prof.append(z_d + float(chm_m[rr, cc]))
        if -480.0 <= yf <= 240.0:
            synth_prof.append(crest_dtm_m + (_synthetic_mountangel_z_m(0.0, float(yf)) - 0.32))
        else:
            synth_prof.append(float("nan"))

    dtm_arr = np.array(dtm_prof)
    dsm_arr = np.array(dsm_prof)
    synth_arr = np.array(synth_prof)

    ax4.fill_between(y_ref_fts, dtm_arr.min() - 5.0, dtm_arr, color="#5c4732", alpha=0.55)
    ax4.fill_between(y_ref_fts, dtm_arr, dsm_arr, color="#2f9e44", alpha=0.45, label="Real LiDAR Canopy / Buildings (DSM)")
    ax4.plot(y_ref_fts, dtm_arr, color="#ffd43b", lw=2.2, label="Real 1 m DOGAMI Bare-Earth DTM")
    ax4.plot(y_ref_fts, synth_arr, "--", color="#4dabf7", lw=2.0, label="Existing Model Synthetic Curve (-480..+240 ft)")
    ax4.axvline(0.0, color="#ff4d4d", lw=1.2, ls=":", label="Library WP #3 (0 ft)")
    ax4.axvline(110.0, color="#adb5bd", lw=0.9, ls=":")
    ax4.set_xlabel("Distance Along Reference North (ft from Library WP #3: South < 0 < North Bluff)", color="#ced4da", fontsize=8.5)
    ax4.set_ylabel("Elevation (m NAVD88)", color="#ced4da", fontsize=8.5)
    ax4.set_title("4. Section A–A' Thru Library: Real 1 m LiDAR vs Existing Synthetic Bluff", color="#e9ecef", fontsize=10.5, pad=6)
    ax4.grid(True, color="#2c333d", lw=0.6)
    ax4.tick_params(colors="#adb5bd", labelsize=8)
    ax4.legend(loc="upper right", fontsize=7.5, facecolor="#181d25", edgecolor="#343a40", labelcolor="#f1f3f5")

    # Compute exact delta metrics between synthetic curve and real 1 m LiDAR along bluff
    mask_valid = ~np.isnan(synth_arr)
    diff_m = dtm_arr[mask_valid] - synth_arr[mask_valid]
    # Also sample at key North Bluff distances: +88 ft (north footing), +150 ft, +240 ft (old edge), +600 ft, +1200 ft
    key_samples = {}
    for yf_probe in (-450, -200, -42, 0, 88, 150, 240, 500, 900, 1300):
        idx = int(np.argmin(np.abs(y_ref_fts - yf_probe)))
        key_samples[f"{yf_probe:+d}ft"] = {
            "real_dtm_m": round(float(dtm_arr[idx]), 2),
            "real_dtm_ft": round(float(dtm_arr[idx] / FT_TO_M), 1),
            "drop_from_crest_m": round(float(crest_dtm_m - dtm_arr[idx]), 2),
            "synth_m": None if math.isnan(float(synth_arr[idx])) else round(float(synth_arr[idx]), 2),
        }

    plt.tight_layout(rect=[0, 0, 1, 0.945])
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor=fig.get_facecolor())
    plt.close(fig)

    return {
        "crest_dtm_m": round(crest_dtm_m, 2),
        "crest_dtm_ft": round(crest_dtm_m / FT_TO_M, 1),
        "lib_ground_m": round(lib_ground_m, 2),
        "synth_vs_lidar_rmse_m": round(float(np.sqrt(np.mean(diff_m**2))), 2),
        "synth_vs_lidar_max_abs_m": round(float(np.max(np.abs(diff_m))), 2),
        "section_samples": key_samples,
        "slope_p95_deg": round(float(np.percentile(slope_deg, 95)), 1),
        "slope_p99_deg": round(float(np.percentile(slope_deg, 99)), 1),
    }


def run_analyze_web() -> None:
    """Phase 1: Reconcile Mount Angel Butte GIS/LiDAR, build analysis plate & WebGL2 3D viewer."""
    import numpy as np
    from PIL import Image

    bbox_meta = json.loads((DATA_DIR / "bbox_meta.json").read_text(encoding="utf-8"))
    e0, n0, e1, n1 = bbox_meta["utm10n_bbox"]
    lib_e, lib_n = bbox_meta["datum_library_utm10n"]
    lib_lon, lib_lat = bbox_meta["datum_library_wgs84"]

    dtm_ft = np.array(Image.open(DATA_DIR / "mount_angel_dogami_dtm_1m.tif"), dtype=np.float32)
    dsm_ft = np.array(Image.open(DATA_DIR / "mount_angel_dogami_dsm_1m.tif"), dtype=np.float32)
    dtm_asl_m = dtm_ft * FT_TO_M
    dsm_asl_m = dsm_ft * FT_TO_M
    chm_m = np.maximum(0.0, dsm_asl_m - dtm_asl_m)

    base_elev_m = float(math.floor(float(dtm_asl_m.min())))
    dtm_local_m = dtm_asl_m - base_elev_m

    # Save lightweight NumPy bridges for --phase igz (gitignored via *.npy)
    np.save(DATA_DIR / "mount_angel_dtm_local_m.npy", dtm_local_m)
    np.save(DATA_DIR / "mount_angel_chm_m.npy", chm_m)

    datum = SiteDatum(
        name="Mount Angel Abbey Butte (WP #3 Anchor)",
        lat_deg=lib_lat,
        lon_deg=lib_lon,
        utm_zone="10N",
        utm_easting=lib_e,
        utm_northing=lib_n,
        elevation_m=base_elev_m,
        north_offset_deg=REF_NORTH_CW_DEG,
    )
    ground_z_fn = _make_ground_z_fn(dtm_local_m, e0, n1, lib_e, lib_n, 1.0)

    # 1. Stitch Esri Z17 ortho onto exact 1 m/px UTM 10N frame
    ortho_png = DATA_DIR / "mount_angel_ortho_utm10n_1m.png"
    _stitch_esri_ortho_utm10n(bbox_meta, ortho_png, pixel_size_m=1.0)
    np.save(DATA_DIR / "mount_angel_ortho_rgb.npy", np.asarray(Image.open(ortho_png).convert("RGB")))
    print(f"Stitched UTM 10N ortho: {ortho_png.name}")

    # 2. Load & project Marion County Taxlots
    raw_tl = json.loads((DATA_DIR / "gis_taxlots_marion.geojson").read_text(encoding="utf-8"))
    parcels: list[dict[str, Any]] = []
    for feat in raw_tl.get("features", []):
        props = feat.get("properties", {})
        geom = feat.get("geometry", {})
        rings = []
        if geom.get("type") == "Polygon":
            rings = [geom["coordinates"][0]]
        elif geom.get("type") == "MultiPolygon":
            rings = [poly[0] for poly in geom["coordinates"]]
        tl_id = str(props.get("TAXLOT") or props.get("OBJECTID"))
        owner = str(props.get("OWNERNAME") or "").strip()
        is_abbey = "ABBEY" in owner.upper()
        for idx, ring in enumerate(rings):
            pts = []
            for lon, lat in ring[:-1]:
                ue, un = wgs84_to_utm10n(lon, lat)
                # Clip visual ribbon lightly to bbox (+20 m margin) so giant 310 ac lot stays neat
                x_m = max(e0 - lib_e - 10.0, min(e1 - lib_e + 10.0, ue - lib_e))
                y_m = max(n0 - lib_n - 10.0, min(n1 - lib_n + 10.0, un - lib_n))
                pts.append((round(x_m, 2), round(y_m, 2)))
            area_m2, cent = _ring_area_centroid(pts)
            parcels.append(
                {
                    "id": f"{tl_id}_{idx}" if idx else tl_id,
                    "name": owner or tl_id,
                    "taxlot": tl_id,
                    "situs": str(props.get("SITUS") or "").strip(),
                    "acres_assessor": float(props.get("ACRES") or 0.0),
                    "zoning": str(props.get("ZONECODE") or ""),
                    "bldg_area_sf": int(props.get("BLDGAREA") or 0),
                    "managed": is_abbey,
                    "area_in_bbox_ac": round(area_m2 * M2_TO_ACRES, 2),
                    "centroid_xy_m": [round(cent[0], 2), round(cent[1], 2)],
                    "ring_xy_m": pts,
                }
            )
    print(f"Projected {len(parcels)} Marion County taxlot polygons ({sum(1 for p in parcels if p['managed'])} Abbey-owned)")

    # 3. Load & project 29 DOGAMI Building Footprints + build building exclusion mask for CHM trees
    raw_bl = json.loads((DATA_DIR / "gis_building_footprints.geojson").read_text(encoding="utf-8"))
    buildings: list[dict[str, Any]] = []
    bldg_mask = np.zeros(dtm_local_m.shape, dtype=bool)
    rows_n, cols_n = dtm_local_m.shape

    for feat in raw_bl.get("features", []):
        props = feat.get("properties", {})
        geom = feat.get("geometry", {})
        ring_ll = geom["coordinates"][0][0] if geom.get("type") == "MultiPolygon" else geom["coordinates"][0]
        ring_xy: list[tuple[float, float]] = []
        for lon, lat in ring_ll[:-1]:
            ue, un = wgs84_to_utm10n(lon, lat)
            ring_xy.append((round(ue - lib_e, 2), round(un - lib_n, 2)))
        area_m2, (cx, cy) = _ring_area_centroid(ring_xy)
        dist_m = math.hypot(cx, cy)
        x_ref_ft, y_ref_ft = _utm_to_lib_ref_ft(cx, cy)
        roof_mean_m = max(2.8, float(props.get("ROOF_MEAN") or 12.0) * FT_TO_M)
        roof_max_m = max(roof_mean_m + 0.5, float(props.get("ROOF_MAX") or 16.0) * FT_TO_M)
        # Keep realistic architectural eave/ridge ratio (avoid adjacent tree crown overhang spiking ROOF_MAX)
        eave_h_m = min(roof_mean_m, 16.0)
        ridge_h_m = min(roof_max_m, eave_h_m + 14.0 if dist_m < 140 else eave_h_m + 7.0)
        z_base = min(ground_z_fn(px, py) for px, py in ring_xy) - 0.6
        is_campus = dist_m < 380.0 and (ground_z_fn(cx, cy) + base_elev_m) > 120.0

        # Mask building footprint (+2 m buffer) out of CHM tree peak detector
        xs = [p[0] for p in ring_xy]
        ys = [p[1] for p in ring_xy]
        c0 = max(0, math.floor(min(xs) + lib_e - e0 - 2))
        c1 = min(cols_n - 1, math.ceil(max(xs) + lib_e - e0 + 2))
        r0 = max(0, math.floor(n1 - (max(ys) + lib_n) - 2))
        r1 = min(rows_n - 1, math.ceil(n1 - (min(ys) + lib_n) + 2))
        for rr in range(r0, r1 + 1):
            py = n1 - rr - 0.5 - lib_n
            for cc in range(c0, c1 + 1):
                px = e0 + cc + 0.5 - lib_e
                if _point_in_poly(px, py, ring_xy):
                    bldg_mask[rr, cc] = True

        buildings.append(
            {
                "id": str(props.get("ORBLD_ID") or props.get("OBJECTID")),
                "orbld_id": str(props.get("ORBLD_ID") or ""),
                "sq_ft": int(props.get("SQ_FT") or round(area_m2 * 10.7639)),
                "year_built": str(props.get("YEAR_BUILT") or ""),
                "managed": is_campus,
                "dist_from_lib_m": round(dist_m, 1),
                "centroid_xy_m": [round(cx, 2), round(cy, 2)],
                "centroid_ref_ft": [round(x_ref_ft, 1), round(y_ref_ft, 1)],
                "ground_asl_ft": round((ground_z_fn(cx, cy) + base_elev_m) / FT_TO_M, 1),
                "z_base_m": round(z_base, 2),
                "eave_h_m": round(eave_h_m, 2),
                "ridge_h_m": round(ridge_h_m, 2),
                "roof_mean_ft": round(float(props.get("ROOF_MEAN") or 0.0), 1),
                "roof_max_ft": round(float(props.get("ROOF_MAX") or 0.0), 1),
                "ring_xy_m": ring_xy,
            }
        )
    print(f"Projected {len(buildings)} DOGAMI buildings ({sum(1 for b in buildings if b['managed'])} Abbey hilltop campus)")

    # 4. Load Marion County Roads & NGS Survey Benchmarks
    raw_rd = json.loads((DATA_DIR / "gis_marion_roads_0_roadways.geojson").read_text(encoding="utf-8"))
    roads_xy: list[list[tuple[float, float]]] = []
    site_overlays: list[dict[str, Any]] = []
    for feat in raw_rd.get("features", []):
        geom = feat.get("geometry", {})
        name = str(feat.get("properties", {}).get("ST_ADDR") or "Road")
        lines = geom["coordinates"] if geom.get("type") == "MultiLineString" else [geom["coordinates"]]
        for line in lines:
            pts = []
            for lon, lat in line:
                ue, un = wgs84_to_utm10n(lon, lat)
                if e0 - 20 <= ue <= e1 + 20 and n0 - 20 <= un <= n1 + 20:
                    pts.append((round(ue - lib_e, 2), round(un - lib_n, 2)))
            if len(pts) >= 2:
                roads_xy.append(pts)
                # Build narrow closed ribbon strip for webscene site_overlays
                if len(pts) >= 3:
                    site_overlays.append(
                        {
                            "name": name,
                            "ring_xy_m": pts,
                            "color": [0.96, 0.80, 0.24],
                            "width_m": 2.4,
                        }
                    )

    # Also add the Existing Model Box (-560..+580 x -480..+240 ft Ref-North) as a crisp cyan overlay
    lib_box_utm = [
        tuple(round(v, 2) for v in _lib_ref_ft_to_utm(xf, yf))
        for xf, yf in ((-560, -480), (580, -480), (580, 240), (-560, 240))
    ]
    site_overlays.append(
        {
            "name": "Existing Library Model Extent (Ref-North 26.81° CW)",
            "ring_xy_m": lib_box_utm,
            "color": [0.30, 0.67, 0.97],
            "width_m": 1.6,
        }
    )

    benchmarks: list[dict[str, Any]] = []
    bm_path = DATA_DIR / "gis_marion_survey_control_1_ngs_control.geojson"
    if bm_path.exists():
        for feat in json.loads(bm_path.read_text(encoding="utf-8")).get("features", []):
            lon, lat = feat["geometry"]["coordinates"][:2]
            ue, un = wgs84_to_utm10n(lon, lat)
            props = feat["properties"]
            benchmarks.append(
                {
                    "pid": str(props.get("PID") or ""),
                    "sheet": str(props.get("SheetID") or ""),
                    "x_m": round(ue - lib_e, 2),
                    "y_m": round(un - lib_n, 2),
                    "ground_asl_ft": round((ground_z_fn(ue - lib_e, un - lib_n) + base_elev_m) / FT_TO_M, 1),
                }
            )

    # 5. Extract real 1 m LiDAR CHM trees across Mount Angel Butte using fabrica.botany
    raw_trees = detect_trees_from_chm(
        chm_m,
        origin_easting=lib_e,
        origin_northing=lib_n,
        utm_e0=e0,
        utm_n1=n1,
        pixel_size_m=1.0,
        exclude_mask=bldg_mask,
        min_height_m=9.0,
        min_spacing_px=13,
        max_trees=950,
        id_prefix="ma-lidar",
    )
    trees: list[TreeSpec] = []
    species_counts: dict[str, int] = {}
    for idx, t in enumerate(raw_trees):
        elev_asl_m = ground_z_fn(t.x_m, t.y_m) + base_elev_m
        sp = _assign_willamette_species(t.height_m, t.crown_radius_m, elev_asl_m, t.x_m, t.y_m)
        species_counts[sp] = species_counts.get(sp, 0) + 1
        zone = "Zone 1" if math.hypot(t.x_m, t.y_m) < 260.0 else "Zone 4"
        trees.append(
            TreeSpec(
                tree_id=f"ma-lidar-{idx + 1:04d}",
                x_m=round(t.x_m, 2),
                y_m=round(t.y_m, 2),
                height_m=round(min(t.height_m, 46.0), 2),
                crown_radius_m=round(min(t.crown_radius_m, 11.5), 2),
                species=sp,
                status="existing",
                zone=zone,
                property_id="mount_angel_abbey" if elev_asl_m > 110.0 else "valley_perimeter",
                source="lidar_chm",
                note=f"1 m DOGAMI CHM ({t.height_m / FT_TO_M:.0f} ft tall @ {elev_asl_m / FT_TO_M:.0f} ft ASL)",
            )
        )
    print(f"Detected {len(trees)} Willamette Valley LiDAR trees: {species_counts}")

    # 6. Render 2x2 Broad-Site Topographic & LiDAR-vs-Synthetic Analysis Plate
    plate_path = RENDERS_DIR / "mount_angel_broad_site_analysis.png"
    section_metrics = _render_analysis_plate(
        ortho_png=ortho_png,
        dtm_asl_m=dtm_asl_m,
        chm_m=chm_m,
        bbox_meta=bbox_meta,
        parcels=parcels,
        buildings=buildings,
        roads=roads_xy,
        benchmarks=benchmarks,
        out_png=plate_path,
    )
    print(f"Saved diagnostic analysis plate: {plate_path}")

    # 7. Export interactive WebGL2 3D Site Planner powered by fabrica.webscene
    lib_z = ground_z_fn(0.0, 0.0)
    cameras = [
        {
            "id": "butte_overview",
            "label": "Butte Overview",
            "target": [60.0, -70.0, lib_z - 18.0],
            "dist": 880.0,
            "yaw": -0.58,
            "pitch": 0.44,
            "info": "Full 1.4 km × 1.2 km Mount Angel Butte (293 ft relief, 1 m DOGAMI LiDAR, 29 buildings, 950 trees)",
        },
        {
            "id": "library_bluff",
            "label": "Library & N Bluff",
            "target": [0.0, 18.0, lib_z - 4.0],
            "dist": 240.0,
            "yaw": -0.45,
            "pitch": 0.34,
            "info": "Alvar Aalto Library (WP #3) perched on the real 1 m LiDAR north escarpment dropping 210 ft to the valley",
        },
        {
            "id": "abbey_quad",
            "label": "Abbey Quad & Church",
            "target": [30.0, -75.0, lib_z + 2.0],
            "dist": 310.0,
            "yaw": 0.42,
            "pitch": 0.42,
            "info": "Hilltop Abbey Quad, Grand Monastery (35,210 sf), Church/Bell Tower (85 ft max), and Anselm/Damian halls",
        },
        {
            "id": "north_valley_approach",
            "label": "Valley Floor Look-Up",
            "target": [20.0, -20.0, lib_z - 12.0],
            "dist": 520.0,
            "yaw": 0.15,
            "pitch": 0.22,
            "info": "Looking south from the Willamette Valley floor up the forested Mount Angel Butte basalt escarpment",
        },
        {
            "id": "east_ridge_farm",
            "label": "East Ridge & Brewery",
            "target": [240.0, -180.0, lib_z - 16.0],
            "dist": 340.0,
            "yaw": -0.95,
            "pitch": 0.38,
            "info": "East ridge stepping down from the Monastery past Abbey Press & Benedictine Brewery toward East College Rd",
        },
        {
            "id": "abbey_drive",
            "label": "Abbey Drive Climb",
            "target": [-160.0, -110.0, lib_z - 22.0],
            "dist": 430.0,
            "yaw": 1.15,
            "pitch": 0.35,
            "info": "Western flank showing Abbey Drive ascending Mount Angel Butte through Woodburn & Nekia soils",
        },
    ]

    viewer_index = export_site_web_viewer(
        VIEWER_DIR,
        title="Mount Angel Abbey Butte — Broad Site 3D",
        subtitle="1.4 km × 1.2 km · 1 m DOGAMI LiDAR · Marion County GIS · Fabrica Willamette Botany",
        datum=datum,
        dtm_m=dtm_local_m,
        utm_e0=e0,
        utm_n1=n1,
        pixel_size_m=1.0,
        ortho_png_path=ortho_png,
        boundaries=[{**p, "subject": bool(p.get("managed", p.get("subject")))} for p in parcels],
        buildings=[{**b, "subject": bool(b.get("managed", b.get("subject")))} for b in buildings],
        trees=trees,
        cameras=cameras,
        ground_z_fn=ground_z_fn,
        terrain_stride=6,
        site_overlays=site_overlays,
    )
    print(f"Exported WebGL2 broad-site viewer: {viewer_index}")

    # 8. Persist complete JSON site intelligence report & catalog for --phase igz
    soils_summary = []
    soils_path = DATA_DIR / "gis_marion_soils_0_marion_county_soils.geojson"
    if soils_path.exists():
        seen = set()
        for f in json.loads(soils_path.read_text(encoding="utf-8")).get("features", []):
            p = f.get("properties", {})
            key = (p.get("MUSYM"), p.get("muname"))
            if key not in seen:
                seen.add(key)
                soils_summary.append(
                    {"musym": p.get("MUSYM"), "name": p.get("muname"), "farmland": p.get("farmlndcl")}
                )

    report = {
        "site": "Mount Angel Abbey Butte (Broad Site)",
        "datum": dataclasses.asdict(datum),
        "bbox_meta": bbox_meta,
        "elevation_stats": {
            "min_asl_m": round(float(dtm_asl_m.min()), 2),
            "max_asl_m": round(float(dtm_asl_m.max()), 2),
            "relief_m": round(float(dtm_asl_m.max() - dtm_asl_m.min()), 2),
            "min_asl_ft": round(float(dtm_asl_m.min() / FT_TO_M), 1),
            "max_asl_ft": round(float(dtm_asl_m.max() / FT_TO_M), 1),
            "relief_ft": round(float((dtm_asl_m.max() - dtm_asl_m.min()) / FT_TO_M), 1),
            "max_chm_m": round(float(chm_m.max()), 2),
            "max_chm_ft": round(float(chm_m.max() / FT_TO_M), 1),
            "canopy_cover_pct_gt5m": round(float(np.mean((chm_m > 5.0) & (~bldg_mask)) * 100.0), 1),
        },
        "lidar_vs_synthetic": section_metrics,
        "soils": soils_summary,
        "benchmarks": benchmarks,
        "parcels": parcels,
        "buildings": buildings,
        "trees_summary": {"count": len(trees), "by_species": species_counts},
        "trees": [dataclasses.asdict(t) for t in trees],
    }
    (DATA_DIR / "mount_angel_site_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(f"Wrote broad-site intelligence report: {DATA_DIR / 'mount_angel_site_report.json'}")


def run_igz() -> None:
    """Phase 2: Compile standalone watertight IngeTrazo .igz model for Mount Angel Broad Site."""
    import numpy as np
    from phiarchitect.fabrica.ingetrazo_kit import (
        add_draped_terrain_m,
        add_boundary_ribbon_m,
        add_pitched_building_m,
        audit_scene_solids,
        ensure_ingetrazo_on_path,
        ensure_offscreen_qt,
        register_fabrica_materials,
        scaffold_activity_layers,
        stamp_tree_group_m,
    )

    ensure_ingetrazo_on_path()
    ensure_offscreen_qt()
    from core.bim import tag_group
    from core.group import Group
    from core.mesh import Mesh
    from core.scene import Scene
    from formats.igz import save_scene

    report = json.loads((DATA_DIR / "mount_angel_site_report.json").read_text(encoding="utf-8"))
    bbox_meta = report["bbox_meta"]
    e0, n0, e1, n1 = bbox_meta["utm10n_bbox"]
    lib_e, lib_n = bbox_meta["datum_library_utm10n"]
    dtm_local_m = np.load(DATA_DIR / "mount_angel_dtm_local_m.npy")
    ortho_rgb = np.load(DATA_DIR / "mount_angel_ortho_rgb.npy")
    ground_z_fn = _make_ground_z_fn(dtm_local_m, e0, n1, lib_e, lib_n, 1.0)

    sc = Scene()
    register_fabrica_materials(sc)
    scaffold_activity_layers(sc)

    # 1. Draped 1 m LiDAR Butte Terrain Plinth with per-cell Esri aerial colors (12 m step)
    add_draped_terrain_m(
        sc,
        dtm_local_m,
        utm_e0=e0,
        utm_n1=n1,
        origin_e=lib_e,
        origin_n=lib_n,
        pixel_size_m=1.0,
        stride=12,
        ortho_rgb=ortho_rgb,
        group_name="Mount_Angel_Butte_LiDAR_Terrain",
        layer_name="01_Site_Terrain_Access",
        plinth_depth_m=6.0,
    )

    # 2. Marion County Parcels (curb ribbons in 01_Site_Terrain_Access)
    parcel_mesh = Mesh()
    for p in report["parcels"]:
        is_m = bool(p["managed"])
        attrs = {
            "mat": "fab_boundary_subject" if is_m else "fab_boundary_context",
            "color": (0.20, 0.85, 0.45) if is_m else (0.72, 0.74, 0.78),
            "opacity": 1.0,
        }
        add_boundary_ribbon_m(
            parcel_mesh,
            p["ring_xy_m"],
            ground_z_fn,
            attrs,
            width_m=1.6 if is_m else 0.9,
            height_m=0.45,
            step_m=12.0,
        )
    p_grp = Group(mesh=parcel_mesh, name="Marion_County_Parcels")
    p_grp.layer = "01_Site_Terrain_Access"
    sc.groups.append(p_grp)

    # 3. All 29 DOGAMI Buildings (watertight pitched solids in 04_Envelope_Roof_Cladding)
    for b in report["buildings"]:
        is_m = bool(b["managed"])
        b_mesh = Mesh()
        wall_attrs = {
            "mat": "fab_wall_managed" if is_m else "fab_wall_context",
            "color": (0.91, 0.87, 0.79) if is_m else (0.76, 0.78, 0.80),
            "opacity": 1.0,
        }
        roof_attrs = {
            "mat": "fab_roof_managed" if is_m else "fab_roof_context",
            "color": (0.52, 0.28, 0.21) if is_m else (0.45, 0.48, 0.52),
            "opacity": 1.0,
        }
        add_pitched_building_m(
            b_mesh,
            b["ring_xy_m"],
            z_base_m=float(b["z_base_m"]),
            eave_h_m=float(b["eave_h_m"]),
            ridge_h_m=float(b["ridge_h_m"]),
            wall_attrs=wall_attrs,
            roof_attrs=roof_attrs,
        )
        b_grp = Group(mesh=b_mesh, name=f"Bldg_{b['id']}")
        b_grp.layer = "04_Envelope_Roof_Cladding"
        tag_group(b_grp, "IfcBuilding", f"Bldg_{b['id']}")
        sc.groups.append(b_grp)

    # 4. Top 320 tallest / campus Willamette Valley LiDAR trees (native Group.xform instancing)
    trees_sorted = sorted(
        report["trees"],
        key=lambda t: (0 if t.get("zone") == "Zone 1" else 1, -float(t["height_m"])),
    )[:320]
    proto_cache: dict[tuple[str, str, str], Any] = {}
    for td in trees_sorted:
        spec = TreeSpec(
            tree_id=td["tree_id"],
            x_m=float(td["x_m"]),
            y_m=float(td["y_m"]),
            height_m=float(td["height_m"]),
            crown_radius_m=float(td["crown_radius_m"]),
            species=td["species"],
            status=td.get("status", "existing"),
            zone=td.get("zone", "Zone 1"),
            property_id=td.get("property_id", "mount_angel_abbey"),
            source="lidar_chm",
            note=td.get("note", ""),
        )
        stamp_tree_group_m(
            sc,
            spec,
            ground_z_fn=ground_z_fn,
            mode="maquette",
            proto_cache=proto_cache,
            layer_name="02_Landscape_Trees",
        )

    audit = audit_scene_solids(sc)
    out_igz = DATA_DIR / "mount_angel_broad_site.igz"
    save_scene(sc, out_igz)
    print(
        f"Saved {out_igz.name} ({out_igz.stat().st_size:,} bytes) | "
        f"groups={len(sc.groups)} | solids={audit['solid_count']}/{audit['group_count']} watertight "
        f"(non_solid={audit['non_solid_names']})"
    )


def main() -> None:
    """CLI entrypoint supporting --phase analyze-web and --phase igz."""
    parser = argparse.ArgumentParser(description="Build Mount Angel Butte broad-site 3D survey.")
    parser.add_argument("--phase", choices=("analyze-web", "igz"), required=True)
    args = parser.parse_args()
    if args.phase == "analyze-web":
        run_analyze_web()
    else:
        run_igz()


if __name__ == "__main__":
    main()
