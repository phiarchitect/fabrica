"""Generic manifest-driven WebGL2 3D Site Planner exporter for ``phiarchitect.fabrica``.

Exports any georeferenced site (1 m LiDAR terrain + UV-mapped orthophoto, pitched
buildings, parcel ribbons, and Hybrid C + B + D instanced botanical trees with
optional hazard/lean arrows and property camera bookmarks) into a zero-dependency
interactive WebGL2 HTML/JSON bundle plus ``trees_meta.json`` for Blender Cycles.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from .botany import (
    SPECIES_CATALOG,
    TreeSpec,
    build_approach_b_maquette,
    build_approach_c_sprigs,
    generate_coastal_foliage_atlas,
    tree_instance_transform,
)
from .ingetrazo_kit import _clean_ring_2d, _signed_area_2d, ear_clip_2d
from .vocabulary import SiteDatum

__all__ = [
    "export_site_web_viewer",
]


def _tri_normal(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
) -> tuple[float, float, float]:
    ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx / ln, ny / ln, nz / ln) if ln > 1e-12 else (0.0, 0.0, 1.0)


class _MeshBuf:
    """Flat float buffer accumulator for WebGL2 static site geometry."""

    def __init__(self) -> None:
        self.pos: list[float] = []
        self.nrm: list[float] = []
        self.col: list[float] = []
        self.uv: list[float] = []
        self.edge: list[float] = []

    def add_tri(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        rgb: tuple[float, float, float],
        *,
        uv0: tuple[float, float] = (0.0, 0.0),
        uv1: tuple[float, float] = (0.0, 0.0),
        uv2: tuple[float, float] = (0.0, 0.0),
        n0: tuple[float, float, float] | None = None,
        n1: tuple[float, float, float] | None = None,
        n2: tuple[float, float, float] | None = None,
    ) -> None:
        fn = (
            _tri_normal(p0, p1, p2) if (n0 is None or n1 is None or n2 is None) else (0.0, 0.0, 1.0)
        )
        for p, n, u in ((p0, n0 or fn, uv0), (p1, n1 or fn, uv1), (p2, n2 or fn, uv2)):
            self.pos.extend((round(p[0], 3), round(p[1], 3), round(p[2], 3)))
            self.nrm.extend((round(n[0], 3), round(n[1], 3), round(n[2], 3)))
            self.col.extend((round(rgb[0], 3), round(rgb[1], 3), round(rgb[2], 3), 1.0))
            self.uv.extend((round(u[0], 4), round(u[1], 4)))

    def add_edge(self, p0: tuple[float, float, float], p1: tuple[float, float, float]) -> None:
        self.edge.extend(
            (
                round(p0[0], 3),
                round(p0[1], 3),
                round(p0[2], 3),
                round(p1[0], 3),
                round(p1[1], 3),
                round(p1[2], 3),
            )
        )

    def to_dict(self, *, include_uv: bool = False) -> dict[str, object]:
        out: dict[str, object] = {
            "pos": self.pos,
            "nrm": self.nrm,
            "col": self.col,
            "edge": self.edge,
            "tri_count": len(self.pos) // 9,
        }
        if include_uv:
            out["uv"] = self.uv
        return out


def _append_pitched_building(
    buf: _MeshBuf,
    poly_xy: Sequence[tuple[float, float]],
    z_base: float,
    eave_h: float,
    ridge_h: float,
    wall_rgb: tuple[float, float, float],
    roof_rgb: tuple[float, float, float],
) -> None:
    ring = _clean_ring_2d(poly_xy)
    if len(ring) < 3:
        return
    if _signed_area_2d(ring) < 0:
        ring.reverse()
    z_eave = z_base + max(1.8, eave_h)
    z_ridge = z_base + max(eave_h, ridge_h)
    n = len(ring)

    # Side walls + architectural ink edges
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        p00, p10 = (x0, y0, z_base), (x1, y1, z_base)
        p11, p01 = (x1, y1, z_eave), (x0, y0, z_eave)
        buf.add_tri(p00, p10, p11, wall_rgb)
        buf.add_tri(p00, p11, p01, wall_rgb)
        buf.add_edge(p01, p11)
        buf.add_edge(p00, p01)

    if z_ridge - z_eave < 0.35 or n > 14:
        tris = ear_clip_2d(ring)
        for i0, i1, i2 in tris:
            buf.add_tri(
                (ring[i0][0], ring[i0][1], z_eave),
                (ring[i1][0], ring[i1][1], z_eave),
                (ring[i2][0], ring[i2][1], z_eave),
                roof_rgb,
            )
        return

    if n == 4:
        e0 = math.hypot(ring[1][0] - ring[0][0], ring[1][1] - ring[0][1])
        e1 = math.hypot(ring[2][0] - ring[1][0], ring[2][1] - ring[1][1])
        p = [(ring[k][0], ring[k][1], z_eave) for k in range(4)]
        if e0 >= e1:
            m_a = ((ring[0][0] + ring[3][0]) * 0.5, (ring[0][1] + ring[3][1]) * 0.5)
            m_b = ((ring[1][0] + ring[2][0]) * 0.5, (ring[1][1] + ring[2][1]) * 0.5)
            r_a = (m_a[0] + (m_b[0] - m_a[0]) * 0.08, m_a[1] + (m_b[1] - m_a[1]) * 0.08, z_ridge)
            r_b = (m_b[0] + (m_a[0] - m_b[0]) * 0.08, m_b[1] + (m_a[1] - m_b[1]) * 0.08, z_ridge)
            buf.add_tri(p[0], p[1], r_b, roof_rgb)
            buf.add_tri(p[0], r_b, r_a, roof_rgb)
            buf.add_tri(p[1], p[2], r_b, roof_rgb)
            buf.add_tri(p[2], p[3], r_a, roof_rgb)
            buf.add_tri(p[2], r_a, r_b, roof_rgb)
            buf.add_tri(p[3], p[0], r_a, roof_rgb)
        else:
            m_a = ((ring[0][0] + ring[1][0]) * 0.5, (ring[0][1] + ring[1][1]) * 0.5)
            m_b = ((ring[2][0] + ring[3][0]) * 0.5, (ring[2][1] + ring[3][1]) * 0.5)
            r_a = (m_a[0] + (m_b[0] - m_a[0]) * 0.08, m_a[1] + (m_b[1] - m_a[1]) * 0.08, z_ridge)
            r_b = (m_b[0] + (m_a[0] - m_b[0]) * 0.08, m_b[1] + (m_a[1] - m_b[1]) * 0.08, z_ridge)
            buf.add_tri(p[0], p[1], r_a, roof_rgb)
            buf.add_tri(p[1], p[2], r_b, roof_rgb)
            buf.add_tri(p[1], r_b, r_a, roof_rgb)
            buf.add_tri(p[2], p[3], r_b, roof_rgb)
            buf.add_tri(p[3], p[0], r_a, roof_rgb)
            buf.add_tri(p[3], r_a, r_b, roof_rgb)
        buf.add_edge(r_a, r_b)
    else:
        cx = sum(pt[0] for pt in ring) / n
        cy = sum(pt[1] for pt in ring) / n
        # Check centroid inside
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = ring[i]
            xj, yj = ring[j]
            if ((yi > cy) != (yj > cy)) and (cx < (xj - xi) * (cy - yi) / (yj - yi + 1e-18) + xi):
                inside = not inside
            j = i
        if inside:
            apex = (cx, cy, z_ridge)
            for i in range(n):
                x0, y0 = ring[i]
                x1, y1 = ring[(i + 1) % n]
                buf.add_tri((x0, y0, z_eave), (x1, y1, z_eave), apex, roof_rgb)
        else:
            tris = ear_clip_2d(ring)
            z_m = 0.5 * (z_eave + z_ridge)
            for i0, i1, i2 in tris:
                buf.add_tri(
                    (ring[i0][0], ring[i0][1], z_m),
                    (ring[i1][0], ring[i1][1], z_m),
                    (ring[i2][0], ring[i2][1], z_m),
                    roof_rgb,
                )


def _append_yurt(
    buf: _MeshBuf,
    cx: float,
    cy: float,
    z_base: float,
    radius_m: float,
    wall_h: float,
    roof_rise: float,
) -> None:
    sides = 24
    z_eave = z_base + wall_h
    z_ring = z_eave + roof_rise * 0.82
    z_apex = z_eave + roof_rise
    r_sky = radius_m * 0.16
    wall_rgb = (0.93, 0.90, 0.82)
    roof_rgb = (0.32, 0.44, 0.40)
    dome_rgb = (0.76, 0.88, 0.96)
    bot = [
        (
            cx + radius_m * math.cos(math.tau * i / sides),
            cy + radius_m * math.sin(math.tau * i / sides),
            z_base,
        )
        for i in range(sides)
    ]
    eave = [(p[0], p[1], z_eave) for p in bot]
    sky = [
        (
            cx + r_sky * math.cos(math.tau * i / sides),
            cy + r_sky * math.sin(math.tau * i / sides),
            z_ring,
        )
        for i in range(sides)
    ]
    top_c = (cx, cy, z_apex)
    for i in range(sides):
        j = (i + 1) % sides
        buf.add_tri(bot[i], bot[j], eave[j], wall_rgb)
        buf.add_tri(bot[i], eave[j], eave[i], wall_rgb)
        buf.add_tri(eave[i], eave[j], sky[j], roof_rgb)
        buf.add_tri(eave[i], sky[j], sky[i], roof_rgb)
        buf.add_tri(sky[i], sky[j], top_c, dome_rgb)
        buf.add_edge(eave[i], eave[j])


def _append_terrain_ribbon(
    buf: _MeshBuf,
    ring_xy: Sequence[tuple[float, float]],
    ground_z_fn: Callable[[float, float], float],
    rgb: tuple[float, float, float],
    *,
    width_m: float = 0.45,
    z_lift: float = 0.25,
    step_m: float = 3.5,
) -> None:
    ring = _clean_ring_2d(ring_xy)
    if len(ring) < 3:
        return
    pts: list[tuple[float, float]] = []
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        steps = max(1, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / step_m)))
        for s in range(steps):
            t = s / steps
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    hw = width_m * 0.5
    m = len(pts)
    for i in range(m):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % m]
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        if ln < 1e-4:
            continue
        nx, ny = -dy / ln * hw, dx / ln * hw
        z0 = ground_z_fn(x0, y0) + z_lift
        z1 = ground_z_fn(x1, y1) + z_lift
        buf.add_tri((x0 + nx, y0 + ny, z0), (x0 - nx, y0 - ny, z0), (x1 - nx, y1 - ny, z1), rgb)
        buf.add_tri((x0 + nx, y0 + ny, z0), (x1 - nx, y1 - ny, z1), (x1 + nx, y1 + ny, z1), rgb)


def _append_lean_arrow(
    buf: _MeshBuf,
    x: float,
    y: float,
    z: float,
    az_deg: float,
    length_m: float,
    rgb: tuple[float, float, float],
) -> None:
    az = math.radians(az_deg)
    dx, dy = math.sin(az), math.cos(az)
    nx, ny = -dy, dx
    hw = 0.28
    tip_l = min(1.8, length_m * 0.32)
    shaft_l = max(0.8, length_m - tip_l)
    z0 = z + 0.45
    p0 = (x + nx * hw, y + ny * hw, z0)
    p1 = (x - nx * hw, y - ny * hw, z0)
    p2 = (x + dx * shaft_l - nx * hw, y + dy * shaft_l - ny * hw, z0)
    p3 = (x + dx * shaft_l + nx * hw, y + dy * shaft_l + ny * hw, z0)
    buf.add_tri(p0, p1, p2, rgb)
    buf.add_tri(p0, p2, p3, rgb)
    # Arrowhead
    h0 = (x + dx * shaft_l + nx * (hw * 2.5), y + dy * shaft_l + ny * (hw * 2.5), z0)
    h1 = (x + dx * shaft_l - nx * (hw * 2.5), y + dy * shaft_l - ny * (hw * 2.5), z0)
    tip = (x + dx * length_m, y + dy * length_m, z0)
    buf.add_tri(h0, h1, tip, rgb)


def export_site_web_viewer(
    out_dir: Path | str,
    *,
    title: str,
    subtitle: str,
    datum: SiteDatum,
    dtm_m: object,
    utm_e0: float,
    utm_n1: float,
    pixel_size_m: float,
    ortho_png_path: Path | str,
    parcels: Sequence[dict[str, Any]],
    buildings: Sequence[dict[str, Any]],
    trees: Sequence[TreeSpec],
    cameras: Sequence[dict[str, Any]],
    ground_z_fn: Callable[[float, float], float],
    terrain_stride: int = 3,
    yurts: Sequence[dict[str, Any]] = (),
    site_overlays: Sequence[dict[str, Any]] = (),
) -> Path:
    """Export a complete, self-contained WebGL2 3D Site Planner bundle and ``trees_meta.json``.

    Args:
        out_dir: Destination directory where ``index.html``, ``scene_manifest.json``,
            ``scene/`` JSON layers & components, ``ortho.png``, and
            ``coastal_foliage_atlas.webp`` are written.
        title: Site viewer display title.
        subtitle: Short subtitle shown in header HUD.
        datum: Georeferenced :class:`SiteDatum`.
        dtm_m: 2D NumPy array of bare-earth ground elevations in SI metres.
        utm_e0: Western raster edge UTM Easting (m).
        utm_n1: Northern raster edge UTM Northing (m).
        pixel_size_m: DTM pixel pitch in metres.
        ortho_png_path: Path to aligned RGB orthophoto PNG covering the same UTM extent.
        parcels: Parcel dicts with ``id``, ``name``, ``taxlot``, ``managed``, ``ring_xy_m``.
        buildings: Building dicts with ``id``, ``managed``, ``ring_xy_m``, ``eave_h_m``.
        trees: Sequence of :class:`TreeSpec` specimens.
        cameras: Sequence of camera presets ``{id, label, target, dist, yaw, pitch, info}``.
        ground_z_fn: Callback returning ground elevation (m) at local ``(x_m, y_m)``.
        terrain_stride: Terrain mesh subsampling stride in pixels (``3`` -> 3 m grid).
        yurts: Optional yurt dicts with ``cx_m``, ``cy_m``, ``z_base_m``, ``radius_m``.
        site_overlays: Optional extra site feature ribbons (e.g. driveway, septic, drain field).

    Returns:
        Path to the generated ``index.html`` file.
    """
    import shutil

    import numpy as np

    out = Path(out_dir)
    scene_dir = out / "scene"
    comp_dir = scene_dir / "components"
    tex_dir = scene_dir / "textures"
    comp_dir.mkdir(parents=True, exist_ok=True)
    tex_dir.mkdir(parents=True, exist_ok=True)

    # Copy orthophoto & generate procedural Coastal Oregon foliage atlas
    shutil.copy2(ortho_png_path, tex_dir / "ortho.png")
    atlas_path = generate_coastal_foliage_atlas(tex_dir / "coastal_foliage_atlas.webp", tile_px=512)

    # 1. Build UV-mapped terrain mesh + dark plinth skirt
    dtm = np.asarray(dtm_m, dtype=np.float32)
    rows, cols = dtm.shape
    r_idx = list(range(0, rows - 1, terrain_stride)) + [rows - 1]
    c_idx = list(range(0, cols - 1, terrain_stride)) + [cols - 1]
    nr, nc = len(r_idx), len(c_idx)

    # Precompute smooth terrain vertex normals
    gy, gx = np.gradient(dtm, pixel_size_m)
    # Note row increases southward (-Y), col increases eastward (+X)
    t_buf = _MeshBuf()
    pts_grid = []
    nrm_grid = []
    uv_grid = []
    for r in r_idx:
        p_row, n_row, u_row = [], [], []
        for c in c_idx:
            x = utm_e0 + (c + 0.5) * pixel_size_m - datum.utm_easting
            y = utm_n1 - (r + 0.5) * pixel_size_m - datum.utm_northing
            z = float(dtm[r, c])
            p_row.append((x, y, z))
            nx, ny, nz = -float(gx[r, c]), float(gy[r, c]), 1.0
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            n_row.append((nx / ln, ny / ln, nz / ln))
            # WebGL UNPACK_FLIP_Y_WEBGL=true -> v=1 at north (r=0), v=0 at south (r=rows-1)
            u_row.append(((c + 0.5) / cols, 1.0 - (r + 0.5) / rows))
        pts_grid.append(p_row)
        nrm_grid.append(n_row)
        uv_grid.append(u_row)

    for ir in range(nr - 1):
        for ic in range(nc - 1):
            p00, p10 = pts_grid[ir][ic], pts_grid[ir][ic + 1]
            p11, p01 = pts_grid[ir + 1][ic + 1], pts_grid[ir + 1][ic]
            n00, n10 = nrm_grid[ir][ic], nrm_grid[ir][ic + 1]
            n11, n01 = nrm_grid[ir + 1][ic + 1], nrm_grid[ir + 1][ic]
            u00, u10 = uv_grid[ir][ic], uv_grid[ir][ic + 1]
            u11, u01 = uv_grid[ir + 1][ic + 1], uv_grid[ir + 1][ic]
            t_buf.add_tri(
                p00, p01, p11, (1.0, 1.0, 1.0), uv0=u00, uv1=u01, uv2=u11, n0=n00, n1=n01, n2=n11
            )
            t_buf.add_tri(
                p00, p11, p10, (1.0, 1.0, 1.0), uv0=u00, uv1=u11, uv2=u10, n0=n00, n1=n11, n2=n10
            )

    # Plinth skirt (UV=0,0 so shader knows to use vertex color!)
    plinth_buf = _MeshBuf()
    z_floor = float(np.nanmin(dtm)) - 6.0
    plinth_rgb = (0.24, 0.22, 0.20)
    for ic in range(nc - 1):
        a, b = pts_grid[0][ic], pts_grid[0][ic + 1]
        plinth_buf.add_tri(a, b, (b[0], b[1], z_floor), plinth_rgb)
        plinth_buf.add_tri(a, (b[0], b[1], z_floor), (a[0], a[1], z_floor), plinth_rgb)
        a, b = pts_grid[nr - 1][ic], pts_grid[nr - 1][ic + 1]
        plinth_buf.add_tri(b, a, (a[0], a[1], z_floor), plinth_rgb)
        plinth_buf.add_tri(b, (a[0], a[1], z_floor), (b[0], b[1], z_floor), plinth_rgb)
    for ir in range(nr - 1):
        a, b = pts_grid[ir][0], pts_grid[ir + 1][0]
        plinth_buf.add_tri(b, a, (a[0], a[1], z_floor), plinth_rgb)
        plinth_buf.add_tri(b, (a[0], a[1], z_floor), (b[0], b[1], z_floor), plinth_rgb)
        a, b = pts_grid[ir][nc - 1], pts_grid[ir + 1][nc - 1]
        plinth_buf.add_tri(a, b, (b[0], b[1], z_floor), plinth_rgb)
        plinth_buf.add_tri(a, (b[0], b[1], z_floor), (a[0], a[1], z_floor), plinth_rgb)

    (scene_dir / "terrain.json").write_text(json.dumps(t_buf.to_dict(include_uv=True)))
    (scene_dir / "plinth.json").write_text(json.dumps(plinth_buf.to_dict()))

    # 2. Buildings (managed + proposed yurts vs context)
    b_managed = _MeshBuf()
    b_context = _MeshBuf()
    for b in buildings:
        is_m = bool(b.get("managed"))
        target = b_managed if is_m else b_context
        wall_rgb = (0.90, 0.85, 0.76) if is_m else (0.74, 0.73, 0.70)
        roof_rgb = (0.34, 0.39, 0.42) if is_m else (0.48, 0.50, 0.52)
        _append_pitched_building(
            target,
            b["ring_xy_m"],
            float(b["z_base_m"]),
            float(b["eave_h_m"]),
            float(b["ridge_h_m"]),
            wall_rgb,
            roof_rgb,
        )
    for y in yurts:
        _append_yurt(
            b_managed,
            float(y["cx_m"]),
            float(y["cy_m"]),
            float(y["z_base_m"]),
            float(y["radius_m"]),
            float(y.get("wall_h_m", 2.2)),
            float(y.get("roof_rise_m", 1.65)),
        )
    (scene_dir / "buildings_managed.json").write_text(json.dumps(b_managed.to_dict()))
    (scene_dir / "buildings_context.json").write_text(json.dumps(b_context.to_dict()))

    # 3. Parcels, site overlays & hazard felling arrows
    ov_buf = _MeshBuf()
    labels: list[dict[str, Any]] = []
    for p in parcels:
        is_m = bool(p.get("managed"))
        _append_terrain_ribbon(
            ov_buf,
            p["ring_xy_m"],
            ground_z_fn,
            rgb=(0.18, 0.90, 0.44) if is_m else (0.85, 0.88, 0.90),
            width_m=0.55 if is_m else 0.22,
            z_lift=0.28 if is_m else 0.16,
        )
        if is_m and p.get("centroid_xy_m"):
            cx, cy = p["centroid_xy_m"]
            labels.append(
                {
                    "text": p["name"],
                    "sub": p.get("taxlot", ""),
                    "pos": [round(cx, 2), round(cy, 2), round(ground_z_fn(cx, cy) + 8.5, 2)],
                    "kind": "property",
                }
            )
    for so in site_overlays:
        _append_terrain_ribbon(
            ov_buf,
            so["ring_xy_m"],
            ground_z_fn,
            rgb=tuple(so.get("rgb", (0.88, 0.62, 0.24))),
            width_m=float(so.get("width_m", 0.35)),
            z_lift=0.32,
        )

    # Tree felling/lean arrows + priority halos
    for sp in trees:
        tz = ground_z_fn(sp.x_m, sp.y_m)
        if sp.lean_az_deg is not None:
            _append_lean_arrow(
                ov_buf,
                sp.x_m,
                sp.y_m,
                tz,
                sp.lean_az_deg,
                length_m=max(4.0, sp.height_m * 0.42),
                rgb=(0.24, 0.94, 0.38),
            )
        if sp.status == "target_remove":
            # Crisp red ground priority halo ring
            ring = [
                (
                    sp.x_m + 1.8 * math.cos(math.tau * k / 18),
                    sp.y_m + 1.8 * math.sin(math.tau * k / 18),
                )
                for k in range(18)
            ]
            _append_terrain_ribbon(
                ov_buf,
                ring,
                ground_z_fn,
                rgb=(0.96, 0.24, 0.20),
                width_m=0.35,
                z_lift=0.45,
                step_m=1.5,
            )
            labels.append(
                {
                    "text": sp.tree_id,
                    "sub": sp.note or sp.species,
                    "pos": [round(sp.x_m, 2), round(sp.y_m, 2), round(tz + sp.height_m + 1.8, 2)],
                    "kind": "tree_target",
                }
            )
    (scene_dir / "overlays.json").write_text(json.dumps(ov_buf.to_dict()))

    # 4. Tree Prototypes (Approach B & C) + Compact Instance Lists + Blender Cycles trees_meta.json
    used_species = sorted({t.species for t in trees if t.species in SPECIES_CATALOG})
    comp_urls: dict[str, str] = {}
    for slug in used_species:
        b_data = build_approach_b_maquette(slug)
        c_data = build_approach_c_sprigs(slug)
        (comp_dir / f"tree_b_{slug}.json").write_text(
            json.dumps(b_data.to_web_component_dict(include_uv=False))
        )
        (comp_dir / f"tree_c_{slug}.json").write_text(
            json.dumps(c_data.to_web_component_dict(include_uv=True))
        )
        comp_urls[f"tree_b_{slug}"] = f"scene/components/tree_b_{slug}.json"
        comp_urls[f"tree_c_{slug}"] = f"scene/components/tree_c_{slug}.json"

    tree_instances_b: dict[str, list[list[float]]] = {}
    tree_instances_c: dict[str, list[list[float]]] = {}
    trees_meta: list[dict[str, Any]] = []
    for idx, sp in enumerate(trees):
        if sp.species not in SPECIES_CATALOG:
            continue
        tx, ty, tz, rot, sx, sy, sz = tree_instance_transform(sp, ground_z_fn)
        status_code = (
            1.0 if sp.status == "target_remove" else (2.0 if sp.status == "proposed" else 0.0)
        )
        entry = [
            round(tx, 3),
            round(ty, 3),
            round(tz, 3),
            round(rot, 4),
            round(sx, 3),
            round(sy, 3),
            round(sz, 3),
            status_code,
        ]
        tree_instances_b.setdefault(f"tree_b_{sp.species}", []).append(entry)
        tree_instances_c.setdefault(f"tree_c_{sp.species}", []).append(entry)
        trees_meta.append(
            {
                **sp.to_dict(ground_z_m=tz),
                "variant": idx % 2,
                "rot_rad": round(rot, 4),
                "scale": [round(sx, 4), round(sy, 4), round(sz, 4)],
            }
        )

    (scene_dir / "trees_instances.json").write_text(
        json.dumps({"approach_b": tree_instances_b, "approach_c": tree_instances_c})
    )
    (scene_dir / "trees_meta.json").write_text(
        json.dumps(
            {"format": "fabrica-trees-v1", "datum": datum.to_dict(), "trees": trees_meta}, indent=2
        )
    )

    manifest = {
        "format": "fabrica-site-v1",
        "title": title,
        "subtitle": subtitle,
        "datum": datum.to_dict(),
        "bounds_m": {
            "x_min": round(utm_e0 - datum.utm_easting, 2),
            "x_max": round(utm_e0 + cols * pixel_size_m - datum.utm_easting, 2),
            "y_min": round(utm_n1 - rows * pixel_size_m - datum.utm_northing, 2),
            "y_max": round(utm_n1 - datum.utm_northing, 2),
            "z_min": round(float(np.nanmin(dtm)), 2),
            "z_max": round(float(np.nanmax(dtm)), 2),
        },
        "textures": {
            "ortho": "scene/textures/ortho.png",
            "foliage_atlas": f"scene/textures/{atlas_path.name}",
        },
        "layers": {
            "terrain": "scene/terrain.json",
            "plinth": "scene/plinth.json",
            "buildings_managed": "scene/buildings_managed.json",
            "buildings_context": "scene/buildings_context.json",
            "overlays": "scene/overlays.json",
            "trees_instances": "scene/trees_instances.json",
        },
        "components": comp_urls,
        "labels": labels,
        "cameras": list(cameras),
        "stats": {
            "managed_parcels": sum(1 for p in parcels if p.get("managed")),
            "total_parcels": len(parcels),
            "buildings": len(buildings) + len(yurts),
            "trees": len(trees_meta),
            "species": used_species,
        },
    }
    (out / "scene_manifest.json").write_text(json.dumps(manifest, indent=2))

    index_path = out / "index.html"
    viewer_tpl = Path(__file__).parent / "assets" / "site_viewer.html"
    index_path.write_text(viewer_tpl.read_text())
    return index_path
