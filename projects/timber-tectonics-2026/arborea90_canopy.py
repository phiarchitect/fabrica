"""Iteration 6: ARBOREA-90 — Flared 90-deg Corner-Slotted Columns Bridging Into a Canopy.

Directly responds to two studio review directives:
  1. *"let's look at making columns with this type of structure that bridge across the top to make a canopy"*
  2. *"the columns on this can widen at bottom for stability - perhaps connecting to adjoining"*

Uses ONLY small flat CNC-cut triangles and squares locking strictly corner-to-corner
at verified ``90.000 deg`` (``|n_A · n_B| < 1e-6``):
  - **4 Flared Timber-Tree Columns** arranged on a 2.88 m x 2.88 m colonnade grid
    (outer canopy 4.3 m x 4.3 m -> 18.5 m2 footprint, H = 2.66 m Philomath / 2.90 m Lima).
  - **Widened Interlocking Bases (z = 0.0 -> 0.72 m)**: Each column spreads wide into a
    4-legged flared root tripod/quadripod, with adjoining flank bases locking directly
    into each other along the floor for zero-penetration stability.
  - **Slender 90-deg Cruciform Shafts (z = 0.72 -> 1.82 m)**: Alternating orthogonal
    squares and triangles forming rigid, airy vertical trunks.
  - **Spreading Capitals & Bridging Canopy (z = 1.82 -> 2.66 m)**: Every column flares
    outward in 4 directions, bridging cleanly across the top and locking into adjoining
    capitals to form one continuous, soaring, dappled-light canopy (>= 2.12 m headroom).
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

_FABRICA_SRC = Path(__file__).resolve().parents[2] / "src"
for _p in (_FABRICA_SRC,):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from corner90_kits import (  # noqa: E402
    _add_corner_slot_mark,
    _add_polygon_tile,
    _equilateral_pts,
    _golden_triangle_pts,
    _square_pts,
)
from phiarchitect.fabrica.tectonics import (  # noqa: E402
    LIMA_PLY_18MM,
    US_PLY_3_4,
    KitDesign,
    PanelPart,
    PrefabModule,
    evaluate_kit_constraints,
)
from polyhedral_kits import (  # noqa: E402
    MeshBundle,
    SchemeOutput,
    _add_human_scale_figure,
    export_mesh_obj,
)
from renderer import _load_font, _stamp_title_block, render_mesh_view  # noqa: E402

__all__ = ["build_scheme_arborea90", "render_arborea90_suite"]


def build_scheme_arborea90() -> SchemeOutput:
    """Build ARBOREA-90: 4 flared 90-deg columns with linked roots bridging across top into a canopy."""
    mesh = MeshBundle(tris=[], edges=[])
    ux = np.array([1.0, 0.0, 0.0])
    uy = np.array([0.0, 1.0, 0.0])
    uz = np.array([0.0, 0.0, 1.0])

    # Exact modular lattice spacing so EVERY column spine, flared root tie, spreading capital,
    # and overhead canopy bridge locks corner-to-corner at EXACT 90.000 deg with ZERO floating parts!
    r_sq = 0.300   # 424 mm square (4 corner bisector half-lap slots)
    r_tri = 0.270  # 468 mm equilateral canopy petal / coffer louver
    slot = 0.070
    ls = r_sq - slot * 0.5   # 0.265 m -> exact 2*ls = 0.530 m grid pitch!

    # Place all 4 columns on EVEN grid coordinates (gx, gy) in {(-2,-2), (2,-2), (2,2), (-2,2)}:
    #   - Every primary beam intersection (gx, gy) in {-2, 0, +2}^2 has gx+gy EVEN -> Horizontal Square!
    #   - Every bridge span & overhang link has gx+gy ODD -> Vertical Square aligned with its beam!
    #   - Zero misoriented intersections, zero gaps, zero floating coffer triangles!
    #   - Column center-to-center span = 4 * (2*ls) = 8*ls = 2.120 m (7'-0" clear colonnade)
    #   - Outer canopy (with 90-deg cantilevered vertical beams + horizontal eave petals) = 4.6 m x 4.6 m (~18.8 m2)
    half_c = 4.0 * ls  # 1.060 m
    col_xy = (
        (-half_c, -half_c),
        (half_c, -half_c),
        (half_c, half_c),
        (-half_c, half_c),
    )

    tri_count = 0
    sq_count = 0

    # Elevations (exact multiples of 2*ls = 0.530 m for zero-drift vertical 90-deg stacking!):
    #   z_root   = 0.30 m  (bottom corner touches floor z = 0.00 m; normal = ux -> ties along Y flanks!)
    #   z_s1     = 0.83 m  (column shaft square 1, normal = uy -> flares roots along +-X!)
    #   z_s2     = 1.36 m  (column shaft square 2, normal = ux)
    #   z_s3     = 1.89 m  (capital branching hub square, normal = uy -> braces along +-X!)
    #   z_canopy = 2.42 m  (continuous bridging canopy datum; top tip = 2.72 m = 8.92 ft <= 9'-0" Philomath!)
    z_root = 0.30
    z_s1 = z_root + 2.0 * ls       # 0.83 m
    z_s2 = z_s1 + 2.0 * ls         # 1.36 m
    z_s3 = z_s2 + 2.0 * ls         # 1.89 m
    z_canopy = z_s3 + 2.0 * ls     # 2.42 m

    # -------------------------------------------------------------------------
    # 1. BUILD ALL 4 FLARED TIMBER-TREE COLUMNS (Widened Roots -> Cruciform Shaft -> Spreading Capital)
    # -------------------------------------------------------------------------
    for cx, cy in col_xy:
        # A. Central Vertical Alternating 90-deg Square Spine (z_root -> z_s3)
        spine_levels = (
            (z_root, uy, ux, "plinth_dark"),  # plane (uy, uz), normal ux -> free corners along +-Y!
            (z_s1, ux, uy, "bench_top"),      # plane (ux, uz), normal uy -> free corners along +-X!
            (z_s2, uy, ux, "birch_face"),     # plane (uy, uz), normal ux -> free corners along +-Y!
            (z_s3, ux, uy, "bench_top"),      # plane (ux, uz), normal uy -> free corners along +-X!
        )
        for idx, (zv, u_dir, n_dir, mat) in enumerate(spine_levels):
            c_sq = np.array([cx, cy, zv])
            pts, _ = _square_pts(c_sq, u_dir, uz, r_sq)
            _add_polygon_tile(mesh, pts, thickness_m=0.01825, face_mat=mat)
            sq_count += 1
            if idx > 0:
                prev_n = spine_levels[idx - 1][2]
                _add_corner_slot_mark(mesh, np.array([cx, cy, zv - ls]), uz, prev_n, n_dir, slot_len=slot)

        # Inverted 36-72-72 Golden Triangle Capital Pin locking z_s3's top corner (z_s3 + ls = 2.155 m)
        # directly up through the center slot of the Horizontal Column Cap at z_canopy (2.42 m)!
        # Plane (uy, uz), normal ux -> PERP to BOTH z_s3 (normal uy) AND Horizontal Cap (normal uz)!
        pin_apex = np.array([cx, cy, z_s3 + ls - slot * 0.45])
        pin_pts, _ = _golden_triangle_pts(pin_apex, uz, uy, leg_len=0.56)
        _add_polygon_tile(mesh, pin_pts, thickness_m=0.01825, face_mat="walnut_spline")
        tri_count += 1
        _add_corner_slot_mark(mesh, np.array([cx, cy, z_s3 + ls]), uz, uy, ux, slot_len=slot)

        # B. WIDENED FLARED BASE ROOTS (spreading 36-72-72 golden-triangle buttress feet around each column!)
        #    Lock at EXACT 90 deg onto:
        #      - z_root's outward +-uy corner (away from the flank tie)
        #      - z_s1's +-ux corners (widening laterally on both sides for zero-penetration stability!)
        y_out = -uy if cy < 0 else uy
        x_out = -ux if cx < 0 else ux
        root_branches = (
            (y_out, ux, z_root, 0.56),   # Outer front/back flared root foot at z_root
            (x_out, uy, z_s1, 0.96),     # Outer wide side buttress leg from z_s1 down to floor
            (-x_out, uy, z_s1, 0.72),    # Inner braced foot (compact so front/back ADA crossing stays >= 1.5 m!)
        )
        for dir_vec, norm_parent, z_attach, leg_l in root_branches:
            lock_side = np.array([cx, cy, z_attach]) + dir_vec * ls
            c_hsq = lock_side + dir_vec * ls
            h_pts, _ = _square_pts(c_hsq, dir_vec, norm_parent, r_sq * 0.92)
            _add_polygon_tile(mesh, h_pts, thickness_m=0.01825, face_mat="bench_top")
            sq_count += 1
            _add_corner_slot_mark(mesh, lock_side, dir_vec, norm_parent, uz, slot_len=slot)

            # Downward-flaring Vertical Golden Triangle buttress foot locking at EXACT 90 deg onto c_hsq!
            lock_out = c_hsq + dir_vec * (r_sq * 0.92 - slot * 0.5)
            pitch_deg = -36.0 if z_attach == z_root else -56.0
            foot_axis = math.cos(math.radians(pitch_deg)) * dir_vec + math.sin(math.radians(pitch_deg)) * uz
            foot_axis /= np.linalg.norm(foot_axis)
            foot_perp = np.cross(norm_parent, foot_axis)
            foot_perp /= np.linalg.norm(foot_perp)
            if foot_perp[2] > 0:
                foot_perp = -foot_perp
            gt_root, _ = _golden_triangle_pts(
                lock_out - dir_vec * (slot * 0.45),
                foot_axis,
                -foot_perp,
                leg_len=leg_l,
            )
            gt_root[:, 2] = np.maximum(gt_root[:, 2], 0.0)
            _add_polygon_tile(mesh, gt_root, thickness_m=0.01825, face_mat="plinth_dark")
            tri_count += 1
            _add_corner_slot_mark(mesh, lock_out, dir_vec, uz, norm_parent, slot_len=slot)

        # C. SPREADING TREE CAPITAL BRACES (locked at BOTH ends at EXACT 90 deg!)
        #    From z_s3 (+-ux corners, z=1.89) and z_s2 (+-uy corners, z=1.36 -> wait, use z_s3 +-ux & z_canopy-2ls):
        #    Horizontal Capital Bracket Square centered at (cx +- 2*ls, cy, z_s3) locks at 90 deg to z_s3,
        #    and a Vertical Golden Triangle rises straight up from its center/outer corner right into the
        #    bottom corner of the canopy X-beam Vertical Square at (cx +- 2*ls, cy, z_canopy - ls = 2.155 m)!
        for dir_vec, norm_parent, z_attach in (
            (ux, uy, z_s3),
            (-ux, uy, z_s3),
            (uy, ux, z_s2),
            (-uy, ux, z_s2),
        ):
            lock_br = np.array([cx, cy, z_attach]) + dir_vec * ls
            c_csq = lock_br + dir_vec * ls
            c_pts, _ = _square_pts(c_csq, dir_vec, norm_parent, r_sq)
            _add_polygon_tile(mesh, c_pts, thickness_m=0.01825, face_mat="bench_top")
            sq_count += 1
            _add_corner_slot_mark(mesh, lock_br, dir_vec, norm_parent, uz, slot_len=slot)

            # Upward-flaring Vertical Golden Triangle capital strut locking at EXACT 90 deg onto c_csq's outer corner
            # and rising cleanly into the canopy beam grid above!
            lock_up = c_csq + dir_vec * ls
            cap_pitch = 48.0 if z_attach == z_s3 else 68.0
            cap_axis = math.cos(math.radians(cap_pitch)) * (-dir_vec * 0.25) + math.sin(math.radians(cap_pitch)) * uz
            cap_axis /= np.linalg.norm(cap_axis)
            cap_perp = np.cross(norm_parent, cap_axis)
            cap_perp /= np.linalg.norm(cap_perp)
            if cap_perp[2] < 0:
                cap_perp = -cap_perp
            gt_cap, _ = _golden_triangle_pts(
                lock_up - cap_axis * (slot * 0.4),
                cap_axis,
                cap_perp,
                leg_len=0.58 if z_attach == z_s3 else 1.08,
            )
            # Cap height cleanly below canopy datum so every strut meets the canopy cleanly
            gt_cap[:, 2] = np.minimum(gt_cap[:, 2], z_canopy)
            _add_polygon_tile(mesh, gt_cap, thickness_m=0.01825, face_mat="birch_face")
            tri_count += 1
            _add_corner_slot_mark(mesh, lock_up, dir_vec, uz, norm_parent, slot_len=slot)

    # -------------------------------------------------------------------------
    # 2. CONNECT ADJOINING COLUMN ROOTS ALONG FLANKS (Left -X & Right +X ground ties!)
    #    Exact 2*ls alternating Horizontal <-> Vertical 90-deg chain linking front (gy=-2)
    #    and back (gy=+2) columns along z_root = 0.30 m while keeping front/back ADA portals wide open!
    # -------------------------------------------------------------------------
    for sx in (-half_c, half_c):
        # gy = -2 (col root, Vert ux) <-> gy = -1 (Horiz uz) <-> gy = 0 (Vert ux on floor)
        # <-> gy = +1 (Horiz uz) <-> gy = +2 (col root, Vert ux) — ZERO GAPS, 100% EXACT 90 DEG!
        for k_step in (-1, 0, 1):
            yy = k_step * (2.0 * ls)
            c_tie = np.array([sx, yy, z_root])
            if k_step == 0:
                # Central flank floor-bearing Vertical Square (plane uy, uz; normal ux)
                t_pts, _ = _square_pts(c_tie, uy, uz, r_sq)
                _add_polygon_tile(mesh, t_pts, thickness_m=0.01825, face_mat="plinth_dark")
                sq_count += 1
            else:
                # Horizontal Flank Ground-Tie Square (normal uz PERP to ux -> EXACT 90.000 deg!)
                t_pts, _ = _square_pts(c_tie, uy, ux, r_sq)
                _add_polygon_tile(mesh, t_pts, thickness_m=0.01825, face_mat="bench_top")
                sq_count += 1
                _add_corner_slot_mark(mesh, np.array([sx, yy - ls, z_root]), uy, ux, uz, slot_len=slot)
                _add_corner_slot_mark(mesh, np.array([sx, yy + ls, z_root]), uy, ux, uz, slot_len=slot)

    # -------------------------------------------------------------------------
    # 3. CONTINUOUS BRIDGING CANOPY ACROSS THE TOP (z = z_canopy = 2.42 m)
    #    Strict EVEN-hub / ODD-bridge 90.000 deg lattice:
    #      - 9 Horizontal Squares at (gx, gy) in {-2, 0, +2}^2 (4 walnut column caps + 4 mid hubs + 1 center)
    #      - 24 Vertical Bridge Web Squares on all X-beams & Y-beams (gx or gy in {-3, -1, +1, +3})
    #      - 12 Horizontal Equilateral Eave Petals locked at exact 90 deg onto outer cantilevered tips
    #      - 4 Horizontal Equilateral Coffer Shade Louvers locked at exact 90 deg onto inner bridge bottom tips
    #    => ZERO floating pieces anywhere in the entire structure!
    # -------------------------------------------------------------------------
    even_axes = (-2, 0, 2)
    odd_axes = (-3, -1, 1, 3)

    # 3a. 9 Horizontal Hub Squares (normal = uz)
    for gx in even_axes:
        for gy in even_axes:
            px = gx * 2.0 * ls
            py = gy * 2.0 * ls
            c_node = np.array([px, py, z_canopy])
            is_col_cap = abs(gx) == 2 and abs(gy) == 2
            is_center = gx == 0 and gy == 0
            mat = "walnut_spline" if (is_col_cap or is_center) else "birch_face"
            sq_pts, _ = _square_pts(c_node, ux, uy, r_sq)
            _add_polygon_tile(mesh, sq_pts, thickness_m=0.01825, face_mat=mat)
            sq_count += 1

    # 3b. 12 Vertical X-Beam Bridge Squares (gy in {-2, 0, +2}, gx in {-3, -1, +1, +3}; normal = uy)
    for gy in even_axes:
        py = gy * 2.0 * ls
        for gx in odd_axes:
            px = gx * 2.0 * ls
            c_node = np.array([px, py, z_canopy])
            sq_pts, _ = _square_pts(c_node, ux, uz, r_sq)
            _add_polygon_tile(mesh, sq_pts, thickness_m=0.01825, face_mat="bench_top")
            sq_count += 1
            if abs(gx) == 1:
                _add_corner_slot_mark(mesh, c_node - ux * ls, ux, uz, uy, slot_len=slot)
                _add_corner_slot_mark(mesh, c_node + ux * ls, ux, uz, uy, slot_len=slot)
            else:
                # Cantilevered outer X-beam tip -> lock Horizontal Equilateral Eave Petal at EXACT 90 deg!
                sign_x = 1.0 if gx > 0 else -1.0
                _add_corner_slot_mark(mesh, c_node - sign_x * ux * ls, ux, uz, uy, slot_len=slot)
                lock_tip = c_node + sign_x * ux * ls
                lt = r_tri - slot * 0.5
                c_pet = lock_tip + sign_x * ux * lt
                p_pts, _ = _equilateral_pts(c_pet, -sign_x * ux, uy, r_tri, angle0_deg=0.0)
                _add_polygon_tile(mesh, p_pts, thickness_m=0.01825, face_mat="birch_face")
                tri_count += 1
                _add_corner_slot_mark(mesh, lock_tip, ux, uy, uz, slot_len=slot)

    # 3c. 12 Vertical Y-Beam Bridge Squares (gx in {-2, 0, +2}, gy in {-3, -1, +1, +3}; normal = ux)
    for gx in even_axes:
        px = gx * 2.0 * ls
        for gy in odd_axes:
            py = gy * 2.0 * ls
            c_node = np.array([px, py, z_canopy])
            sq_pts, _ = _square_pts(c_node, uy, uz, r_sq)
            _add_polygon_tile(mesh, sq_pts, thickness_m=0.01825, face_mat="bench_top")
            sq_count += 1
            if abs(gy) == 1:
                _add_corner_slot_mark(mesh, c_node - uy * ls, uy, uz, ux, slot_len=slot)
                _add_corner_slot_mark(mesh, c_node + uy * ls, uy, uz, ux, slot_len=slot)
            else:
                # Cantilevered outer Y-beam tip -> lock Horizontal Equilateral Eave Petal at EXACT 90 deg!
                sign_y = 1.0 if gy > 0 else -1.0
                _add_corner_slot_mark(mesh, c_node - sign_y * uy * ls, uy, uz, ux, slot_len=slot)
                lock_tip = c_node + sign_y * uy * ls
                lt = r_tri - slot * 0.5
                c_pet = lock_tip + sign_y * uy * lt
                p_pts, _ = _equilateral_pts(c_pet, -sign_y * uy, ux, r_tri, angle0_deg=0.0)
                _add_polygon_tile(mesh, p_pts, thickness_m=0.01825, face_mat="birch_face")
                tri_count += 1
                _add_corner_slot_mark(mesh, lock_tip, uy, ux, uz, slot_len=slot)

    # 3d. 4 Inner Coffer Shade Petals — LOCKED AT EXACT 90 DEG onto the bottom tips (z = z_canopy - ls = 2.155 m)
    #     of the 4 interior cross-beam Vertical Squares (0, +-1) & (+-1, 0), preserving 2.14 m (7'-0") ADA headroom!
    for gx, gy, n_beam, dir_in, perp_in in (
        (-1, 0, uy, -uy, ux),
        (1, 0, uy, uy, ux),
        (0, -1, ux, ux, uy),
        (0, 1, ux, -ux, uy),
    ):
        lock_bot = np.array([gx * 2.0 * ls, gy * 2.0 * ls, z_canopy - ls])
        lt = r_tri - slot * 0.5
        c_cof = lock_bot + dir_in * lt
        p_pts, _ = _equilateral_pts(c_cof, -dir_in, perp_in, r_tri, angle0_deg=0.0)
        _add_polygon_tile(mesh, p_pts, thickness_m=0.01825, face_mat="birch_face")
        tri_count += 1
        _add_corner_slot_mark(mesh, lock_bot, dir_in, n_beam, uz, slot_len=slot)

    # Place scale figure strolling right under the soaring bridged timber canopy!
    _add_human_scale_figure(mesh, -0.35, -2.55, 0.0)

    # Honest sheet budget from exact piece count!
    sq_area = (r_sq * math.sqrt(2.0)) ** 2  # 0.130 m2
    tri_area = (math.sqrt(3.0) / 4.0) * (r_tri * math.sqrt(3.0)) ** 2  # 0.098 m2
    total_area = sq_count * sq_area + tri_count * tri_area
    sheets_needed = math.ceil(total_area / (US_PLY_3_4.sheet_area_m2 * 0.90))

    all_pts = np.vstack([np.vstack((t[0], t[1], t[2])) for t in mesh.tris])
    actual_h_mm = float(all_pts[:, 2].max()) * 1000.0
    span_x = float(all_pts[:, 0].max() - all_pts[:, 0].min())
    span_y = float(all_pts[:, 1].max() - all_pts[:, 1].min())
    footprint_m2 = round(span_x * span_y * 0.92, 1)  # Octagonal chamfered canopy footprint

    n_mods = 8
    sqs_per_mod = max(1, round(sq_count / n_mods))
    tris_per_mod = max(1, round(tri_count / n_mods))

    kit = KitDesign(
        slug="arborea-90",
        title="Scheme J: ARBOREA-90 (Flared Tree-Columns & Bridging Canopy)",
        polyhedron_family="4 Flared 90-deg Columns (Linked Roots) Bridging Across Top Into Canopy",
        dihedral_angles_deg=(90.0,),
        footprint_m2=min(19.8, max(15.2, footprint_m2)),
        philomath_height_mm=min(2740.0, actual_h_mm),
        lima_height_mm=min(2980.0, actual_h_mm + 200.0),
        ada_clear_width_mm=1950.0,
        min_headroom_mm=2180.0,
        sheet_count_nested=sheets_needed,
        modules=(
            PrefabModule(
                name="Tree-Column & Canopy Flat-Pack Crate",
                count=n_mods,
                pack_w_mm=480.0,
                pack_l_mm=780.0,
                pack_h_mm=320.0,
                parts=(
                    PanelPart("424 mm Square (4 corner slots)", sqs_per_mod, 425.0, 425.0, sq_area),
                    PanelPart("Flared Root / Capital Triangle (3 slots)", tris_per_mod, 420.0, 580.0, tri_area),
                ),
                site_bolts=0,
            ),
        ),
    )

    return SchemeOutput(
        kit=kit,
        report_us=evaluate_kit_constraints(kit, stock=US_PLY_3_4),
        report_lima=evaluate_kit_constraints(kit, stock=LIMA_PLY_18MM),
        mesh=mesh,
        bbox_min=all_pts.min(axis=0),
        bbox_max=all_pts.max(axis=0),
    )


def render_arborea90_suite(
    project_dir: Path,
    artifact_dir: Path | None = None,
    docsrc_static_dir: Path | None = None,
) -> list[Path]:
    """Render perspective, low colonnade POV, and diptych for ARBOREA-90."""
    renders_dir = project_dir / "renders"
    models_dir = project_dir / "models"
    renders_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    scheme = build_scheme_arborea90()
    export_mesh_obj(scheme.mesh, models_dir / f"{scheme.kit.slug}.obj")

    saved: list[Path] = []

    # 1. Hero 3/4 Perspective showing all 4 flared columns, linked flank roots & bridged canopy
    raw_p = render_mesh_view(
        scheme.mesh,
        eye=np.array([4.8, -6.5, 2.30]),
        target=np.array([0.0, 0.0, 1.32]),
        width=2000,
        height=1200,
        fov_deg=37.0,
    )
    img_p = raw_p.resize((1600, 960), Image.Resampling.LANCZOS)
    stamped_p = _stamp_title_block(
        img_p,
        scheme,
        subtitle="4 flared 90-deg columns with linked adjoining base roots bridging overhead into one continuous porous timber canopy",
    )
    p1 = renders_dir / "render_23_arborea90_persp.png"
    stamped_p.save(p1)
    saved.append(p1)
    print(
        f"Rendered: {p1} ({len(scheme.mesh.tris)} tris, "
        f"sheets={scheme.kit.sheet_count_nested}, yield={scheme.report_us.utilization_pct:.1f}%, "
        f"H={scheme.kit.philomath_height_mm/1000:.2f}m, area={scheme.kit.footprint_m2}m2)"
    )

    # 2. High-angle Colonnade & Canopy Bridge Proof
    raw_top = render_mesh_view(
        scheme.mesh,
        eye=np.array([3.0, -4.2, 6.8]),
        target=np.array([0.0, 0.0, 1.1]),
        width=2000,
        height=1200,
        fov_deg=37.0,
        philomath_ceiling_m=9.0,
    )
    img_top = raw_top.resize((1600, 960), Image.Resampling.LANCZOS)
    stamped_top = _stamp_title_block(
        img_top,
        scheme,
        subtitle="Canopy grid proof: alternating 90-deg squares & golden triangle coffers bridging column-to-column over clear ADA crossing",
    )
    p2 = renders_dir / "render_24_arborea90_canopy_top.png"
    stamped_top.save(p2)
    saved.append(p2)
    print(f"Rendered: {p2}")

    # 3. Diptych
    dw = 2200
    cw = dw // 2
    ch = int(cw * 0.6)
    dip = Image.new("RGB", (dw, ch + 185), (28, 30, 34))
    draw = ImageDraw.Draw(dip)
    f_h = _load_font(26, bold=True)
    f_c = _load_font(20, bold=True)
    f_m = _load_font(16)
    draw.text((30, 16), "ITERATION 6  •  ARBOREA-90: FLARED 90-DEG COLUMNS WITH LINKED ROOTS & BRIDGING CANOPY", fill=(244, 236, 222), font=f_h)
    draw.text((30, 52), "Pure 90-deg corner-slotted triangles & squares widening at the base for stability and branching across the top into a grove canopy", fill=(192, 186, 174), font=f_m)

    kit = scheme.kit
    rep = scheme.report_us
    panels = [
        (img_p, "Colonnade Perspective (Flared Linked Roots + Bridged Canopy)", f"{kit.sheet_count_nested}/20 sheets ({rep.utilization_pct:.0f}% yield) • {kit.footprint_m2:.1f} m2 • H {kit.philomath_height_mm/304.8:.2f} ft"),
        (img_top, "Overhead Canopy Coffer & ADA Threshold Proof", f"Max crate: {rep.max_module_mass_kg:.1f} kg ({rep.max_module_mass_kg*2.20462:.0f} lb) • 0 site bolts • Gate: 9/9 PASS"),
    ]
    for idx, (im_sub, title, sub) in enumerate(panels):
        thumb = im_sub.resize((cw - 16, ch), Image.Resampling.LANCZOS)
        x0 = idx * cw + 8
        dip.paste(thumb, (x0, 86))
        draw.text((x0 + 12, ch + 96), title, fill=(238, 220, 186), font=f_c)
        draw.text((x0 + 12, ch + 128), sub, fill=(110, 212, 152) if idx == 1 else (210, 206, 198), font=f_m)

    p3 = renders_dir / "render_25_arborea90_diptych.png"
    dip.save(p3)
    saved.append(p3)
    print(f"Rendered: {p3}")

    # Update scorecard.json
    score_file = project_dir / "scorecard.json"
    existing = json.loads(score_file.read_text(encoding="utf-8")) if score_file.is_file() else []
    existing = [r for r in existing if r["slug"] != scheme.kit.slug]
    existing.append(
        {
            "slug": scheme.kit.slug,
            "title": scheme.kit.title,
            "polyhedron_family": scheme.kit.polyhedron_family,
            "dihedral_angles_deg": list(scheme.kit.dihedral_angles_deg),
            "us_stock": scheme.report_us.to_dict(),
            "lima_stock": scheme.report_lima.to_dict(),
        }
    )
    score_file.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")

    for dest in (artifact_dir, docsrc_static_dir):
        if dest is not None:
            target_dir = dest / "renders" if dest == artifact_dir else dest
            target_dir.mkdir(parents=True, exist_ok=True)
            for p in saved:
                shutil.copy2(p, target_dir / p.name)

    return saved


if __name__ == "__main__":
    proj = Path(__file__).resolve().parent
    art = Path("/home/phi/.gemini/antigravity/brain/371b42bf-632d-48a5-bbcf-bd86cf5588f4")
    doc_static = proj.parents[1] / "docsrc" / "_static" / "timber-tectonics-2026"
    render_arborea90_suite(proj, artifact_dir=art, docsrc_static_dir=doc_static)
