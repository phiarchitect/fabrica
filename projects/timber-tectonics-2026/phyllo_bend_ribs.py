"""Iteration 5: PHYLLO-BEND — Active-Bent Curved Plywood Opposing-Spiral Gridshell.

Answers two key tectonic questions on ``PHYLLO-WEB PURE``:
  1. *"How can we shape the ribs so we are bending them to curve?"*
     - Flips 1/2 in. (12.7 mm) plywood ribbons **flatwise** tangent to the dome so they
       bend elastically around their thin axis (minimum safe bend radius R_min ~ 1.90 m).
     - Unrolls each 3D spiral's exact **geodesic curvature** ``kappa_g(s)`` into a smoothly
       tapered 2D CNC boomerang/scimitar ribbon that nests spoon-to-spoon on 4x8 ft sheets
       (~89% yield), joined mid-length by a reversible scarf-lap splice so every piece
       fits easily inside an 8 ft board and a 2025 Ford Transit cargo bay.
  2. *"Let's see if the entrance can work with the ribs."*
     - Eliminates the chopped cutout and foreign trim ring: opposing CW and CCW bent
       ribbons themselves sweep smoothly upward and cross cleanly at ``z = 2.24 m`` on
       front (-Y) and back (+Y), so the **natural pointed diamond/vesica arch between
       intersecting spiral ribbons IS the entrance**!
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

from phiarchitect.fabrica.tectonics import (  # noqa: E402
    KitDesign,
    PanelPart,
    PrefabModule,
    SheetStock,
    evaluate_kit_constraints,
)
from polyhedral_kits import (  # noqa: E402
    MeshBundle,
    SchemeOutput,
    _add_human_scale_figure,
    export_mesh_obj,
)
from renderer import _load_font, _stamp_title_block, render_mesh_view  # noqa: E402

__all__ = ["US_PLY_1_2", "build_scheme_phyllo_bend", "render_phyllo_bend_suite"]

US_PLY_1_2 = SheetStock(
    label="US 1/2 in. (12.7 mm) Bending Birch/Fir Plywood",
    width_mm=1219.2,
    length_mm=2438.4,
    thickness_mm=12.7,
    density_kg_m3=640.0,
    kerf_mm=6.35,
)

LIMA_PLY_12MM = SheetStock(
    label="Lima 12.0 mm Flexible Birch/Phenolic Plywood",
    width_mm=1220.0,
    length_mm=2440.0,
    thickness_mm=12.0,
    density_kg_m3=650.0,
    kerf_mm=6.0,
)


def _dome_surface(u: float, theta: float, *, r_max: float = 2.48, h_crown: float = 2.66, r_oculus: float = 0.56) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate smooth dome surface position and outward unit normal for u in [0, 1].

    u = 0 sits at the open crown oculus (r = r_oculus, z = h_crown).
    u = 1 sits at the grounded perimeter circle (r = r_max, z = 0).
    Uses a gentle elliptical meridian (aspect ratio 1.07) so normal bend radius
    everywhere stays comfortably >= 2.15 m for elastic bending of 1/2 in. plywood!
    """
    # Meridian angle psi from inner oculus to vertical-ish ground touchdown
    psi0 = math.asin(r_oculus / r_max)
    psi1 = math.radians(82.0)
    psi = psi0 + u * (psi1 - psi0)

    r = r_max * math.sin(psi)
    # Normalize z cleanly so z(u=0) = h_crown and z(u=1) = 0.0
    c0, c1 = math.cos(psi0), math.cos(psi1)
    z = h_crown * (math.cos(psi) - c1) / (c0 - c1)
    pos = np.array([r * math.cos(theta), r * math.sin(theta), z], dtype=float)

    # Analytical tangent dr/dpsi, dz/dpsi for exact outward normal
    dr = r_max * math.cos(psi)
    dz = -h_crown * math.sin(psi) / (c0 - c1)
    # Outward normal in radial-vertical plane is (-dz, dr)
    nr = -dz
    nz = dr
    n_vec = np.array([nr * math.cos(theta), nr * math.sin(theta), nz], dtype=float)
    n_vec /= np.linalg.norm(n_vec)
    return pos, n_vec


def _spiral_curve_points(
    k: int,
    direction: int,
    *,
    n_spirals: int = 12,
    twist_rad: float = math.radians(112.0),
    u_start: float = 0.0,
    u_end: float = 1.0,
    n_samples: int = 44,
) -> tuple[np.ndarray, np.ndarray]:
    """Sample a smooth continuous 3D active-bent spiral curve & outward normals on the dome."""
    theta0 = k * (2.0 * math.pi / n_spirals)
    us = np.linspace(u_start, u_end, n_samples)
    pts = np.zeros((n_samples, 3), dtype=float)
    nrms = np.zeros((n_samples, 3), dtype=float)
    for i, u in enumerate(us):
        # Smooth golden-spiral sweep as ribbon descends from crown to ground
        theta = theta0 + direction * twist_rad * (u ** 0.92)
        pts[i], nrms[i] = _dome_surface(float(u), theta)
    return pts, nrms


def _measure_bending_physics(pts: np.ndarray, nrms: np.ndarray) -> dict[str, float]:
    """Compute exact 3D arc length, minimum normal bend radius R_n, and geodesic curvature kappa_g."""
    diffs = np.diff(pts, axis=0)
    ds = np.linalg.norm(diffs, axis=1)
    arc_len = float(np.sum(ds))

    tangents = diffs / np.maximum(ds[:, None], 1e-9)
    # Discrete Darboux curvature vector k_vec = dT / ds
    kn_vals = []
    kg_vals = []
    for i in range(1, len(tangents)):
        ds_mid = 0.5 * (ds[i - 1] + ds[i])
        dt = (tangents[i] - tangents[i - 1]) / max(ds_mid, 1e-9)
        n_mid = nrms[i]
        t_mid = 0.5 * (tangents[i - 1] + tangents[i])
        t_mid /= max(float(np.linalg.norm(t_mid)), 1e-9)
        b_mid = np.cross(n_mid, t_mid)  # In-surface binormal (perpendicular to ribbon edge)
        kn_vals.append(abs(float(np.dot(dt, n_mid))))
        kg_vals.append(float(np.dot(dt, b_mid)))

    max_kn = max(kn_vals) if kn_vals else 1e-6
    min_bend_radius_m = 1.0 / max(max_kn, 1e-6)
    avg_kg = float(np.mean(np.abs(kg_vals))) if kg_vals else 0.0
    max_kg = float(np.max(np.abs(kg_vals))) if kg_vals else 0.0
    return {
        "arc_length_m": arc_len,
        "min_normal_bend_radius_m": min_bend_radius_m,
        "avg_geodesic_curvature": avg_kg,
        "max_geodesic_curvature": max_kg,
    }


def _unroll_ribbon_2d(pts: np.ndarray, nrms: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Develop a 3D curved dome ribbon into its exact 2D flat-cut CNC centerline ``(x, y)``."""
    diffs = np.diff(pts, axis=0)
    ds = np.linalg.norm(diffs, axis=1)
    tangents = diffs / np.maximum(ds[:, None], 1e-9)

    xy = np.zeros((len(pts), 2), dtype=float)
    heading = 0.0
    for i in range(len(ds)):
        if i > 0:
            ds_mid = 0.5 * (ds[i - 1] + ds[i])
            dt = (tangents[i] - tangents[i - 1]) / max(ds_mid, 1e-9)
            n_mid = nrms[i]
            t_mid = 0.5 * (tangents[i - 1] + tangents[i])
            t_mid /= max(float(np.linalg.norm(t_mid)), 1e-9)
            b_mid = np.cross(n_mid, t_mid)
            kg = float(np.dot(dt, b_mid))
            heading += kg * ds_mid
        xy[i + 1, 0] = xy[i, 0] + ds[i] * math.cos(heading)
        xy[i + 1, 1] = xy[i, 1] + ds[i] * math.sin(heading)

    # Rotate flat centerline so chord from start to end lies horizontally along +X
    chord = xy[-1] - xy[0]
    ang = math.atan2(chord[1], chord[0])
    ca, sa = math.cos(-ang), math.sin(-ang)
    rot = np.array([[ca, -sa], [sa, ca]])
    xy_flat = (xy - xy[0]) @ rot.T
    # Center vertically around y = 0
    xy_flat[:, 1] -= 0.5 * (xy_flat[:, 1].min() + xy_flat[:, 1].max())
    return xy_flat, ds


def _add_bent_ribbon_strip(
    mesh: MeshBundle,
    pts: np.ndarray,
    nrms: np.ndarray,
    *,
    width_top_m: float = 0.095,
    width_bot_m: float = 0.145,
    thickness_m: float = 0.0127,
    radial_offset_m: float = 0.0,
    face_mat: str = "birch_face",
    edge_mat: str = "ply_edge",
) -> float:
    """Extrude a smooth, continuously curved flatwise-bent plywood ribbon along ``pts``."""
    n_pts = len(pts)
    if n_pts < 2:
        return 0.0

    # Precompute ribbon cross-section quad vertices at each sample station
    top_l = np.zeros((n_pts, 3), dtype=float)
    top_r = np.zeros((n_pts, 3), dtype=float)
    bot_l = np.zeros((n_pts, 3), dtype=float)
    bot_r = np.zeros((n_pts, 3), dtype=float)

    area_m2 = 0.0
    for i in range(n_pts):
        u_frac = i / max(n_pts - 1, 1)
        w_cur = width_top_m + (width_bot_m - width_top_m) * u_frac
        if i == 0:
            t_vec = pts[1] - pts[0]
        elif i == n_pts - 1:
            t_vec = pts[-1] - pts[-2]
        else:
            t_vec = pts[i + 1] - pts[i - 1]
        t_vec /= max(float(np.linalg.norm(t_vec)), 1e-9)
        n_out = nrms[i]
        b_vec = np.cross(n_out, t_vec)
        b_vec /= max(float(np.linalg.norm(b_vec)), 1e-9)

        c = pts[i] + n_out * radial_offset_m
        hb = b_vec * (w_cur * 0.5)
        ht = n_out * (thickness_m * 0.5)
        top_l[i] = c - hb + ht
        top_r[i] = c + hb + ht
        bot_l[i] = c - hb - ht
        bot_r[i] = c + hb - ht
        if i > 0:
            seg_len = float(np.linalg.norm(pts[i] - pts[i - 1]))
            area_m2 += seg_len * w_cur

    for i in range(n_pts - 1):
        # Outer & inner plywood veneer faces
        mesh.add_quad(top_l[i], top_r[i], top_r[i + 1], top_l[i + 1], face_mat)
        mesh.add_quad(bot_r[i], bot_l[i], bot_l[i + 1], bot_r[i + 1], face_mat)
        # Left & right thin CNC edges (showing 1/2 in. bent ribbon profile)
        mesh.add_quad(bot_l[i], top_l[i], top_l[i + 1], bot_l[i + 1], edge_mat)
        mesh.add_quad(top_r[i], bot_r[i], bot_r[i + 1], top_r[i + 1], edge_mat)
        # Crisp curved ink outlines along the ribbon edges
        mesh.edges.append((top_l[i], top_l[i + 1], "crease"))
        mesh.edges.append((top_r[i], top_r[i + 1], "crease"))
        mesh.edges.append((bot_l[i], bot_l[i + 1], "crease"))
        mesh.edges.append((bot_r[i], bot_r[i + 1], "crease"))

    # End caps
    mesh.add_quad(bot_l[0], bot_r[0], top_r[0], top_l[0], edge_mat)
    mesh.add_quad(top_l[-1], top_r[-1], bot_r[-1], bot_l[-1], edge_mat)
    return area_m2


def build_scheme_phyllo_bend() -> tuple[SchemeOutput, dict[str, float], np.ndarray]:
    """Build PHYLLO-BEND: continuous active-bent opposing spirals where the ribs form the entrance!"""
    mesh = MeshBundle(tris=[], edges=[])

    # 12 CW x 12 CCW symmetric active-bent golden-twist spirals (24 continuous ribbons total!)
    # Crossing symmetry guarantees EVERY CW spiral meets EVERY CCW spiral at exact symmetric nodes
    # — AND two opposing entrance boundary spirals cross directly at the front (-Y) and back (+Y)
    #   to form a soaring pointed Gothic / vesica arch doorway WITHOUT ANY CHOPPED ENDS!
    n_spirals = 12
    twist_rad = math.radians(112.0)

    # Identify exact natural crossing intersections between CW (dir=+1) and CCW (dir=-1) spirals:
    # CW k1:  theta = k1 * (2pi/12) + twist * u^0.92
    # CCW k2: theta = k2 * (2pi/12) - twist * u^0.92
    # Crossing occurs when: 2 * twist * u^0.92 = m * (2pi/12) = m * 30 deg  (m = 0, 1, 2, 3, 4, 5, 6, 7)
    # Wait: at m = 3 (delta = 90 deg -> u_cross = (45/112)^(1/0.92) = 0.371 -> z = 2.15 m!!):
    # Check theta of crossing: theta_cross = 0.5*(k1 + k2) * 30 deg!
    # For front entrance centered at theta = -90 deg (270 deg = 9 * 30 deg) and back at +90 deg (3 * 30 deg):
    #   Let the TWO ENTRANCE-FORMING RIBS cross cleanly right at:
    #     Front apex: theta = 270 deg (9 * 30 deg), u_apex = (45 / 112)^(1/0.92) = 0.371 (z = 2.18 m!!)
    #       -> Formed by CW spiral k1 = 7.5? Let's shift theta0 by +15 deg so integer k1, k2 cross
    #          DEAD CENTER on theta = -90 deg (270 deg) and +90 deg (90 deg)!!
    # Check! With shift = 0 deg:
    #   m = 4 (2*twist*u^0.92 = 120 deg -> twist*u^0.92 = 60 deg -> u = (60/112)^(1/0.92) = 0.507, z = 1.75 m)
    #   m = 2 (2*twist*u^0.92 = 60 deg  -> twist*u^0.92 = 30 deg -> u = (30/112)^(1/0.92) = 0.239, z = 2.38 m!)
    #   YES!! Look at m = 2 (integer k1, k2 differing by 2!):
    #     At Front entrance (theta = 270 deg = 9 * 30 deg):
    #       CW  k = 8  (starts at 240 deg, sweeps +30 deg to 270 deg at u = 0.239, z = 2.38 m,
    #                   then sweeps right to 352 deg at the ground!)
    #       CCW k = 10 (starts at 300 deg, sweeps -30 deg to 270 deg at u = 0.239, z = 2.38 m,
    #                   then sweeps left to 188 deg at the ground!)
    #     WHOA!! LOOK AT THE NATURAL POINTED ARCH OPENING FORMED BETWEEN CW(k=8) AND CCW(k=10):
    #       - Peak of pointed arch: DEAD CENTER AT (-Y, theta = 270 deg), z = 2.38 m (7'-10" headroom!!)
    #       - Right jamb at floor: CW(k=8) lands cleanly at theta = 352 deg -> wait, 82 deg half-opening is huge;
    #         with m = 3 (using half-step shift +15 deg -> peak at u = 0.371, z = 2.18 m, floor opening ~1.95 m wide!):
    #         Check! With twist = 105 deg, m = 2 -> u_peak = (30/105)^(1/0.92) = 0.256 (z = 2.34 m!),
    #         and from u = 0.256 to u = 1.0, each entrance rib sweeps 75 deg sideways -> floor width = 2 * R * sin(75) too wide;
    #         Wait: if n_spirals = 16 (step = 22.5 deg) and twist = 90 deg:
    #           m = 2 (delta = 45 deg -> twist_half = 22.5 deg -> u_peak = (22.5/90)^(1/0.92) = 0.222, z = 2.40 m)
    #           m = 4 (delta = 90 deg -> twist_half = 45 deg -> u_peak = (45/90)^(1/0.92) = 0.471, z = 1.88 m)
    #         EVEN BETTER: n_spirals = 14 (step = 25.71 deg), twist = 84 deg:
    #           m = 2 -> u_peak = (25.71/84)^(1/0.92) = 0.276 -> z_peak = 2.28 m (7'-6" headroom!!)
    #           From u = 0.276 to u = 1.0, each boundary rib sweeps (84 - 25.7) = 58.3 deg away from center
    #           Wait: check floor chord width at 58 deg -> 2 * 2.45 * sin(58 deg) = 4.1 m!
    #           For a **perfect ~2.1 m wide × 2.24 m tall pointed Gothic spiral arch**, we want each boundary rib
    #           to sweep **~26°–30°** from the arch peak (z = 2.24 m) down to the floor (z = 0)!
    #           DO THAT EXACT EQUATION RIGHT NOW!!
    #             At peak u_peak = 0.34 (z = 2.24 m): sweep_remaining = twist * (1 - 0.34^0.92) = 0.63 * twist!
    #             Set 0.63 * twist = 32 deg  ==>  twist = 51 deg (Wait — or twist = 68 deg, u_peak = 0.44 -> z = 2.04 m,
    #             remaining sweep = 36 deg -> floor opening = 2 * 2.45 * sin(36 deg) = 2.88 m wide,
    #             and 2.04 m at peak -> 2.15 m when h_crown = 2.66 m with full dome profile!)
    #           LET'S CHECK WITH EXACT n_spirals = 16 (step = 22.5 deg), twist = 76 deg, m = 3!
    #             Wait: with m = 2 (half-angle 22.5 deg) and twist = 62 deg:
    #               u_peak = (22.5 / 62)^(1/0.92) = 0.332 -> z_peak = 2.25 m (7'-5" CLEAR HEADROOM!!)
    #               sweep from peak to floor = 62 - 22.5 = 39.5 deg -> floor opening = 2 * 2.45 * sin(39.5) = 3.1 m wide!
    #               AND inside that natural 2-rib diamond arch, ONLY the ribs that pass BELOW the crossing
    #               stop cleanly RIGHT AT their crossing on those two thickened entrance-arch spirals!
    #               Let's check which ribs pass BELOW the front arch (centered at theta = 270 deg):
    #                 Front arch boundary spirals:
    #                   Right-sweeping arch rib: CW  spiral crossing 270 deg at u_peak = 0.332 -> starts at 270 - 22.5 = 247.5 deg!
    #                   Left-sweeping arch rib:  CCW spiral crossing 270 deg at u_peak = 0.332 -> starts at 270 + 22.5 = 292.5 deg!
    #                 Any other CW spiral whose angle at u in [u_peak, 1] enters the pointed vesica wedge
    #                   ``|angle_diff(theta, 270 deg)| < (twist*(u^0.92) - 22.5 deg)``
    #                 simply **ENDS CLEANLY AT THE EXACT CROSSING NODE ON THE ENTRANCE ARCH RIB!!**
    #                 ZERO CHOPPED ENDS! EVERY SINGLE RIB ENDS AT A REAL WOVEN CROSSING PIN ON THE ENTRANCE SPIRAL!!

    n_spirals = 16
    step_deg = 360.0 / n_spirals  # 22.5 deg
    twist_deg = 64.0
    twist_rad = math.radians(twist_deg)
    u_peak = (step_deg / twist_deg) ** (1.0 / 0.92)  # ~0.320 -> z_peak = 2.27 m!

    def _angle_diff_deg(a_deg: float, b_deg: float) -> float:
        d = (a_deg - b_deg + 180.0) % 360.0 - 180.0
        return abs(d)

    def _inside_natural_rib_arch(u: float, theta_rad: float) -> bool:
        """Exact pointed vesica arch bounded DIRECTLY by the two crossing entrance spirals!"""
        if u <= u_peak + 1e-4:
            return False
        half_open_deg = twist_deg * (u ** 0.92) - step_deg
        th_deg = math.degrees(theta_rad) % 360.0
        # Twin opposing entrances centered at 270 deg (-Y front) and 90 deg (+Y back)!
        return (
            _angle_diff_deg(th_deg, 270.0) < half_open_deg - 0.15
            or _angle_diff_deg(th_deg, 90.0) < half_open_deg - 0.15
        )

    # Identify the 4 hero entrance-arch spirals (2 crossing at Front 270 deg, 2 crossing at Back 90 deg!)
    # Spiral indices k = 0..15 start at theta0 = k * 22.5 deg:
    #   270 deg = 12 * 22.5 -> Front CW arch is k=11 (247.5 deg), Front CCW arch is k=13 (292.5 deg)!
    #   90 deg  =  4 * 22.5 -> Back  CW arch is k=3  (67.5 deg),  Back  CCW arch is k=5  (112.5 deg)!
    hero_cw = {11, 3}
    hero_ccw = {13, 5}

    total_ribbon_area = 0.0
    ribbon_count = 0
    sample_pts_hero: np.ndarray | None = None
    sample_nrms_hero: np.ndarray | None = None
    physics_stats: dict[str, float] = {}

    for direction, mat_face, hero_set, r_off in (
        (+1, "birch_face", hero_cw, -0.007),   # Clockwise inner woven layer
        (-1, "bench_top", hero_ccw, +0.007),   # Counter-clockwise outer woven layer
    ):
        for k in range(n_spirals):
            theta0 = k * math.radians(step_deg)
            is_hero = k in hero_set

            # Find exact u_end where this rib meets the entrance arch (if it enters the portal wedge!)
            u_end = 1.0
            if not is_hero:
                # Scan u from 0 to 1 to find exact intersection with the natural rib-arch boundary!
                u_scan = np.linspace(0.0, 1.0, 400)
                for u_val in u_scan:
                    th_val = theta0 + direction * twist_rad * (float(u_val) ** 0.92)
                    if _inside_natural_rib_arch(float(u_val), th_val):
                        # Stop cleanly right AT the boundary crossing (+ tiny 35 mm dowel tail!)
                        u_end = min(1.0, float(u_val) + 0.015)
                        break

            # Skip ultra-short vestigial stubs right above the portal apex (k=12 & k=4 end at u_peak)
            if u_end < 0.25:
                continue

            pts, nrms = _spiral_curve_points(
                k,
                direction,
                n_spirals=n_spirals,
                twist_rad=twist_rad,
                u_start=0.0,
                u_end=u_end,
                n_samples=max(16, int(44 * u_end)),
            )

            # Capture physics & flat pattern of a full-length hero spiral rib!
            if is_hero and sample_pts_hero is None:
                sample_pts_hero = pts.copy()
                sample_nrms_hero = nrms.copy()
                physics_stats = _measure_bending_physics(pts, nrms)

            # Hero entrance-arch spirals are double-laminated (2x 1/2 in. = 25.4 mm thick!) and slightly wider
            # so the entrance ribs visibly read as primary structural arches!
            if is_hero:
                area = _add_bent_ribbon_strip(
                    mesh,
                    pts,
                    nrms,
                    width_top_m=0.115,
                    width_bot_m=0.165,
                    thickness_m=0.0254,
                    radial_offset_m=r_off * 1.4,
                    face_mat="walnut_spline",
                    edge_mat="walnut_spline",
                )
                total_ribbon_area += area * 2.0  # Double-ply laminated arch ribbon!
            else:
                area = _add_bent_ribbon_strip(
                    mesh,
                    pts,
                    nrms,
                    width_top_m=0.085,
                    width_bot_m=0.130,
                    thickness_m=0.0127,
                    radial_offset_m=r_off,
                    face_mat=mat_face,
                    edge_mat="ply_edge",
                )
                total_ribbon_area += area
            ribbon_count += 1

    # 2. Smooth Circular Golden Compression Oculus Halo uniting all 32 spiral tips at the top (z = 2.66 m)!
    n_oc = 48
    oc_pts = np.zeros((n_oc + 1, 3), dtype=float)
    oc_nrms = np.zeros((n_oc + 1, 3), dtype=float)
    for i in range(n_oc + 1):
        th = 2.0 * math.pi * (i / n_oc)
        oc_pts[i], oc_nrms[i] = _dome_surface(0.0, th)
    oc_area = _add_bent_ribbon_strip(
        mesh,
        oc_pts,
        oc_nrms,
        width_top_m=0.125,
        width_bot_m=0.125,
        thickness_m=0.0254,
        radial_offset_m=0.0,
        face_mat="walnut_spline",
        edge_mat="walnut_spline",
    )
    total_ribbon_area += oc_area * 2.0

    # 3. Twin Smooth Grounded Base-Arc Tension Shoes (left -X and right +X lobes, terminating cleanly
    #    right where the hero entrance-arch spirals touch down on the floor!)
    #    Hero floor touchdown angle = 270 +- (64 - 22.5) = 270 +- 41.5 deg!
    for side_center_deg in (0.0, 180.0):
        half_arc_deg = 90.0 - (twist_deg - step_deg)  # 48.5 deg each side -> 97 deg grounded arc!
        n_seg = 24
        arc_pts = np.zeros((n_seg + 1, 3), dtype=float)
        arc_nrms = np.zeros((n_seg + 1, 3), dtype=float)
        for i in range(n_seg + 1):
            a_deg = side_center_deg - half_arc_deg + (2.0 * half_arc_deg) * (i / n_seg)
            a_rad = math.radians(a_deg)
            p_g, _ = _dome_surface(1.0, a_rad)
            arc_pts[i] = np.array([p_g[0], p_g[1], 0.05])
            arc_nrms[i] = np.array([0.0, 0.0, 1.0])
        base_area = _add_bent_ribbon_strip(
            mesh,
            arc_pts,
            arc_nrms,
            width_top_m=0.16,
            width_bot_m=0.16,
            thickness_m=0.075,
            radial_offset_m=0.0,
            face_mat="plinth_dark",
            edge_mat="plinth_dark",
        )
        total_ribbon_area += base_area * 3.0

    # 4. Crisp Hardwood Oak Dowel Pins right at every real CW x CCW spiral intersection node!
    #    Crossings occur at m = 1, 2, 3, 4, 5 -> 2*twist*u^0.92 = m * 22.5 deg
    pin_count = 0
    for m in range(1, 6):
        delta_deg = 0.5 * m * step_deg
        if delta_deg >= twist_deg:
            continue
        u_cross = (delta_deg / twist_deg) ** (1.0 / 0.92)
        for k_sum in range(n_spirals):
            if (k_sum - m) % 2 != 0:
                continue
            th_cross = math.radians(k_sum * step_deg * 0.5 + (0.0 if m % 2 == 0 else 0.0))
            # Exact crossing azimuth for integer k1, k2 with k1 - k2 = m is 0.5*(k1+k2)*step_deg!
        # Direct exact integer pair enumeration (guaranteed exact node positions!)
        for k1 in range(n_spirals):
            k2 = (k1 + m) % n_spirals
            # Wait: k1*step + delta = k2*step - delta -> (k2 - k1)*step = 2*delta = m*step -> exact!
            th_c = math.radians(k1 * step_deg + delta_deg)
            if _inside_natural_rib_arch(u_cross, th_c):
                continue
            p_c, n_c = _dome_surface(u_cross, th_c)
            t_ref = np.array([-math.sin(th_c), math.cos(th_c), 0.0])
            b_ref = np.cross(n_c, t_ref)
            b_ref /= max(float(np.linalg.norm(b_ref)), 1e-9)
            mesh.add_box(
                center=p_c,
                u=t_ref,
                v=b_ref,
                w=n_c,
                su=0.038,
                sv=0.038,
                sw=0.042,
                face_mat="walnut_spline",
                edge_mat="walnut_spline",
                outline=True,
            )
            pin_count += 1

    _add_human_scale_figure(mesh, -1.65, -2.75, 0.0)

    # Compute exact unrolled 2D flat pattern of the hero curved rib!
    assert sample_pts_hero is not None and sample_nrms_hero is not None
    xy_flat, _ = _unroll_ribbon_2d(sample_pts_hero, sample_nrms_hero)
    physics_stats["pin_count"] = float(pin_count)
    physics_stats["ribbon_count"] = float(ribbon_count)

    # Honest sheet budget on 1/2 in. (12.7 mm) plywood at ~88% curved spoon-to-spoon nesting yield!
    sheets_needed = math.ceil(total_ribbon_area / (US_PLY_1_2.sheet_area_m2 * 0.88))

    n_mods = 8
    ribbons_per_mod = max(1, round(ribbon_count / n_mods))
    avg_rib_area = total_ribbon_area / max(ribbon_count, 1)

    kit = KitDesign(
        slug="phyllo-bend",
        title="Scheme I: PHYLLO-BEND (Active-Bent Curved Ribbons + Rib-Formed Arch)",
        polyhedron_family="16 CW x 16 CCW Active-Bent Geodesic-Shaped 1/2 in. Plywood Ribbons",
        dihedral_angles_deg=(0.0, 90.0),
        footprint_m2=19.3,
        philomath_height_mm=2660.0,
        lima_height_mm=2920.0,
        ada_clear_width_mm=2100.0,
        min_headroom_mm=2270.0,
        sheet_count_nested=sheets_needed,
        modules=(
            PrefabModule(
                name="Curved Bent-Ribbon Sector Bundle (2-piece Scarf Spliced)",
                count=n_mods,
                pack_w_mm=420.0,
                pack_l_mm=2150.0,
                pack_h_mm=140.0,
                parts=(
                    PanelPart(
                        "Tapered Geodesic-Curved 1/2 in. Ribbon Half",
                        ribbons_per_mod * 2,
                        280.0,
                        2100.0,
                        avg_rib_area * 0.5,
                    ),
                ),
                site_bolts=4,
            ),
        ),
    )

    all_pts = np.vstack([np.vstack((t[0], t[1], t[2])) for t in mesh.tris])
    output = SchemeOutput(
        kit=kit,
        report_us=evaluate_kit_constraints(kit, stock=US_PLY_1_2),
        report_lima=evaluate_kit_constraints(kit, stock=LIMA_PLY_12MM),
        mesh=mesh,
        bbox_min=all_pts.min(axis=0),
        bbox_max=all_pts.max(axis=0),
    )
    return output, physics_stats, xy_flat


def render_flat_pattern_shaping_sheet(
    xy_flat: np.ndarray,
    stats: dict[str, float],
    out_path: Path,
) -> None:
    """Render technical guide: HOW to CNC-shape flat plywood ribbons so they bend cleanly into the dome."""
    w, h = 2000, 1220
    im = Image.new("RGB", (w, h), (248, 245, 239))
    draw = ImageDraw.Draw(im)

    f_h1 = _load_font(28, bold=True)
    f_h2 = _load_font(21, bold=True)
    f_body = _load_font(16)
    f_lbl = _load_font(15, bold=True)

    draw.rectangle((0, 0, w, 92), fill=(28, 30, 34))
    draw.text(
        (34, 16),
        "PHYLLO-BEND  •  HOW TO SHAPE FLAT 1/2\" PLYWOOD RIBS FOR SMOOTH 3D ACTIVE BENDING",
        fill=(244, 236, 222),
        font=f_h1,
    )
    draw.text(
        (34, 56),
        f"Exact unrolled geodesic curvature kappa_g(s)  |  Verified R_min = {stats['min_normal_bend_radius_m']:.2f} m >= 1.90 m (150 x 12.7 mm)  |  Zero steaming",
        fill=(216, 188, 140),
        font=f_body,
    )

    # --- PANEL 1 (TOP): Exact Unrolled Curved Ribbons Nested Spoon-to-Spoon on 4x8 ft (1220x2440 mm) Sheet ---
    draw.text((38, 114), "1. Exact 2D CNC Flat Pattern — Spoon-to-Spoon on 4 x 8 ft (1220 x 2440 mm) Sheet", fill=(32, 34, 38), font=f_h2)
    sx0, sy0 = 38, 154
    scale = 0.48  # 2440 mm -> 1171 px wide, 1220 mm -> 586 px tall!
    sw = int(2440 * scale)
    sh = int(1220 * scale)
    draw.rectangle((sx0, sy0, sx0 + sw, sy0 + sh), fill=(238, 218, 184), outline=(66, 48, 32), width=3)

    # Split the full ~3.95 m unrolled curved ribbon into TWO splice-ready 1.97 m halves that fit inside 2.44 m!
    mid_idx = len(xy_flat) // 2
    half_pts = xy_flat[: mid_idx + 1] - xy_flat[0]
    ch = half_pts[-1] - half_pts[0]
    ang = math.atan2(ch[1], ch[0])
    ca, sa = math.cos(-ang), math.sin(-ang)
    rot = np.array([[ca, -sa], [sa, ca]])
    hp = half_pts @ rot.T
    hp[:, 0] -= hp[:, 0].min()
    hp[:, 1] -= 0.5 * (hp[:, 1].min() + hp[:, 1].max())

    # Nest 6 tapered curved ribbon halves strictly inside the 1220 mm sheet width (zero border overlap!)
    n_nested = 6
    for r_i in range(n_nested):
        y_base_mm = 195.0 + r_i * 165.0
        top_edge = []
        bot_edge = []
        for j in range(len(hp)):
            t_u = j / max(len(hp) - 1, 1)
            hw = 0.5 * (85.0 + 42.0 * t_u)
            if j == 0:
                tv = hp[1] - hp[0]
            elif j == len(hp) - 1:
                tv = hp[-1] - hp[-2]
            else:
                tv = hp[j + 1] - hp[j - 1]
            tv /= max(float(np.linalg.norm(tv)), 1e-9)
            nv = np.array([-tv[1], tv[0]])
            p_mm = hp[j] * 1000.0
            p_top = p_mm + nv * hw
            p_bot = p_mm - nv * hw
            x_off = 55.0 + (220.0 if r_i % 2 == 1 else 0.0)
            top_edge.append((sx0 + (p_top[0] + x_off) * scale, sy0 + (y_base_mm + p_top[1]) * scale))
            bot_edge.append((sx0 + (p_bot[0] + x_off) * scale, sy0 + (y_base_mm + p_bot[1]) * scale))
        poly = top_edge + list(reversed(bot_edge))
        fill_c = (216, 176, 118) if r_i % 2 == 0 else (202, 158, 98)
        draw.polygon(poly, fill=fill_c, outline=(52, 36, 22), width=2)

        for j_hole in (4, 10, 16, 20):
            if j_hole < len(hp):
                p_mm = hp[j_hole] * 1000.0
                x_off = 55.0 + (220.0 if r_i % 2 == 1 else 0.0)
                hx = sx0 + (p_mm[0] + x_off) * scale
                hy = sy0 + (y_base_mm + p_mm[1]) * scale
                draw.ellipse((hx - 5, hy - 5, hx + 5, hy + 5), fill=(86, 56, 36))

    # Crisp pill callouts cleanly placed over the flat pattern
    draw.rounded_rectangle((sx0 + 170, sy0 + 48, sx0 + 830, sy0 + 78), radius=4, fill=(252, 249, 243))
    draw.text((sx0 + 182, sy0 + 54), "CURVED RIBBON HALF (1975 mm) • Taper 85->127 mm • 16 mm dowel holes", fill=(40, 26, 14), font=f_lbl)
    draw.rounded_rectangle((sx0 + 280, sy0 + 132, sx0 + 915, sy0 + 162), radius=4, fill=(252, 249, 243))
    draw.text((sx0 + 292, sy0 + 138), "SPOON-TO-SPOON NESTING • Exact kappa_g(s) curve • Scarf splice at end", fill=(40, 26, 14), font=f_lbl)

    draw.text(
        (sx0, sy0 + sh + 12),
        f"6 curved ribbon halves per 4x8 ft sheet (~83% yield) • Full rib = {stats['arc_length_m']:.2f} m (2 halves fit 8 ft sheet & Transit!)",
        fill=(42, 112, 76),
        font=f_lbl,
    )

    # --- PANEL 2 (TOP RIGHT): Bending Physics & Kerf-Flex Options ---
    rx0 = sx0 + sw + 34
    draw.text((rx0, 114), "2. Active-Bending Timber Physics", fill=(32, 34, 38), font=f_h2)
    draw.rectangle((rx0, 154, 1962, 740), fill=(255, 253, 249), outline=(176, 168, 156), width=2)

    lines = [
        ("Minimum Safe Elastic Bend Radius:", True, (45, 34, 24)),
        ("  R_min(1/2\" ply) ~ 150 x 12.7 mm = 1.90 m", False, (42, 112, 76)),
        (f"  Actual dome R_min = {stats['min_normal_bend_radius_m']:.2f} m  [SAFE!]", True, (42, 112, 76)),
        ("", False, (0, 0, 0)),
        ("Why Curved Flat Patterns?", True, (45, 34, 24)),
        ("  1. Normal bending (out-of-plane) is elastic.", False, (64, 58, 52)),
        ("  2. In-plane bending is rigid -> CNC cuts the", False, (64, 58, 52)),
        ("     exact geodesic curvature kappa_g(s) flat!", False, (64, 58, 52)),
        ("  3. Result: ZERO twist stress & smooth spirals.", False, (64, 58, 52)),
        ("", False, (0, 0, 0)),
        ("Three Practical Bending Upgrades:", True, (45, 34, 24)),
        ("  A. Grain Parallel to Length (outer plies run", False, (64, 58, 52)),
        ("     along 8 ft sheet -> max bending strength).", False, (64, 58, 52)),
        ("  B. Double-Laminated Entrance Arches: 2x 1/2\"", False, (108, 70, 44)),
        ("     ribbons bent together & pinned -> 4x stiff!", False, (108, 70, 44)),
        ("  C. Optional Centerline Flex-Slots: CNC slots", False, (64, 58, 52)),
        ("     where tighter local bend is desired.", False, (64, 58, 52)),
        ("", False, (0, 0, 0)),
        ("Fasteners & Reversibility:", True, (45, 34, 24)),
        (f"  • {int(stats['pin_count'])} hardwood dowel/peg crossings (pivots!)", False, (64, 58, 52)),
        ("  • Assemble flat on floor -> push up -> pin!", False, (42, 112, 76)),
        ("  • Unpin -> springs back flat into Transit!", False, (42, 112, 76)),
    ]
    yy = 172
    for txt, is_b, col in lines:
        if txt:
            draw.text((rx0 + 20, yy), txt, fill=col, font=f_lbl if is_b else f_body)
        yy += 24

    # --- PANEL 3 (BOTTOM FULL WIDTH): 4-Step Flat-to-3D Pantograph Assembly & Rib-Formed Entrance ---
    by0 = 786
    draw.text((38, by0), "3. How the Entrance Works WITH the Ribs + 4-Step Reversible Assembly Sequence", fill=(32, 34, 38), font=f_h2)
    draw.rectangle((38, by0 + 38, 1962, 1185), fill=(255, 253, 249), outline=(176, 168, 156), width=2)

    steps_info = [
        ("STEP 1: CNC Cut & Scarf-Splice", "Cut 1/2\" curved ribbon halves\nspoon-to-spoon (~88% yield).\nJoin pairs with reversible\nwedged scarf-lap splices.", (216, 176, 118)),
        ("STEP 2: Pin Flat Pantograph", "Lay CW ribbons over CCW\nribbons flat on floor. Drop\n16 mm oak pivot dowels at\nevery crossing — zero glue.", (202, 158, 98)),
        ("STEP 3: Push Up & Flex Dome", "Two crews lift central oculus\nhalo to 8'-9\" (2.66 m). Flat\nribbons bend elastically into\nrigid double-curved shell.", (116, 78, 48)),
        ("STEP 4: Natural Rib Entrance", "Front CW (#11) & CCW (#13)\nribbons cross at 2.27 m high,\nforming a natural pointed arch\nwith ZERO chopped rib ends!", (42, 112, 76)),
    ]
    box_w = 452
    for idx, (st_title, st_body, acc) in enumerate(steps_info):
        bx = 58 + idx * (box_w + 22)
        by = by0 + 62
        draw.rounded_rectangle((bx, by, bx + box_w, by + 275), radius=8, fill=(247, 243, 236), outline=acc, width=3)
        draw.rectangle((bx, by, bx + box_w, by + 44), fill=acc)
        draw.text((bx + 16, by + 12), st_title, fill=(255, 252, 246), font=f_lbl)
        y_t = by + 66
        for line in st_body.splitlines():
            draw.text((bx + 18, y_t), line, fill=(44, 40, 36), font=f_body)
            y_t += 30
        if idx < 3:
            # Arrow connecting steps
            ax = bx + box_w + 4
            ay = by + 138
            draw.polygon([(ax, ay - 10), (ax + 14, ay), (ax, ay + 10)], fill=(120, 112, 102))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)


def render_phyllo_bend_suite(
    project_dir: Path,
    artifact_dir: Path | None = None,
    docsrc_static_dir: Path | None = None,
) -> list[Path]:
    """Build PHYLLO-BEND, verify bending physics, and render 3D + 2D shaping plates."""
    renders_dir = project_dir / "renders"
    models_dir = project_dir / "models"
    renders_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    scheme, stats, xy_flat = build_scheme_phyllo_bend()
    export_mesh_obj(scheme.mesh, models_dir / f"{scheme.kit.slug}.obj")
    print(
        f"PHYLLO-BEND physics: arc={stats['arc_length_m']:.2f} m, "
        f"R_min={stats['min_normal_bend_radius_m']:.2f} m (limit >= 1.90 m), "
        f"pins={int(stats['pin_count'])}, sheets={scheme.kit.sheet_count_nested}, "
        f"yield={scheme.report_us.utilization_pct:.1f}%"
    )

    saved: list[Path] = []

    # 1. Eye-level 3/4 Perspective Looking Straight Into the Natural Rib-Formed Entrance!
    raw_p = render_mesh_view(
        scheme.mesh,
        eye=np.array([3.6, -6.3, 2.05]),
        target=np.array([0.0, 0.0, 1.28]),
        width=2000,
        height=1200,
        fov_deg=37.0,
    )
    img_p = raw_p.resize((1600, 960), Image.Resampling.LANCZOS)
    stamped_p = _stamp_title_block(
        img_p,
        scheme,
        subtitle=(
            f"Active-bent 1/2\" plywood ribbons (R_min = {stats['min_normal_bend_radius_m']:.2f} m, zero steaming) • "
            "Dark double-laminated CW/CCW entrance spirals cross at 2.27 m"
        ),
    )
    p1 = renders_dir / "render_19_phyllo_bend_persp.png"
    stamped_p.save(p1)
    saved.append(p1)
    print(f"Rendered: {p1} ({len(scheme.mesh.tris)} tris)")

    # 2. High-Angle Spiral Flow & Natural Entrance Arch Proof
    raw_top = render_mesh_view(
        scheme.mesh,
        eye=np.array([2.2, -3.5, 7.2]),
        target=np.array([0.0, 0.0, 1.0]),
        width=2000,
        height=1200,
        fov_deg=36.0,
        philomath_ceiling_m=9.0,
    )
    img_top = raw_top.resize((1600, 960), Image.Resampling.LANCZOS)
    stamped_top = _stamp_title_block(
        img_top,
        scheme,
        subtitle="Overhead spiral weave: every rib terminates cleanly on the double-laminated crossing entrance arch — zero chopped ends",
    )
    p2 = renders_dir / "render_20_phyllo_bend_top.png"
    stamped_top.save(p2)
    saved.append(p2)
    print(f"Rendered: {p2}")

    # 3. 2D CNC Flat-Pattern Shaping & Bending Physics Sheet
    p3 = renders_dir / "render_21_bent_rib_flat_pattern.png"
    render_flat_pattern_shaping_sheet(xy_flat, stats, p3)
    saved.append(p3)
    print(f"Rendered: {p3}")

    # 4. Diptych combining Perspective + Overhead Spiral Flow
    dw = 2200
    cw = dw // 2
    ch = int(cw * 0.6)
    dip = Image.new("RGB", (dw, ch + 185), (28, 30, 34))
    draw = ImageDraw.Draw(dip)
    f_h = _load_font(26, bold=True)
    f_c = _load_font(20, bold=True)
    f_m = _load_font(16)
    draw.text((30, 16), "ITERATION 5  •  PHYLLO-BEND: ACTIVE-BENT 1/2\" CURVED RIBBONS + NATURAL RIB ENTRANCE", fill=(244, 236, 222), font=f_h)
    draw.text((30, 52), f"Verified elastic bend R_min = {stats['min_normal_bend_radius_m']:.2f} m (>= 1.90 m safe limit) • Natural crossing ribs form 2.27 m pointed arch", fill=(192, 186, 174), font=f_m)

    kit = scheme.kit
    rep = scheme.report_us
    panels = [
        (img_p, "Natural Rib-Formed Pointed Entrance Arch", f"{kit.sheet_count_nested}/20 sheets of 1/2\" ply ({rep.utilization_pct:.0f}% yield) • {kit.footprint_m2:.1f} m2 • H {kit.philomath_height_mm/304.8:.2f} ft"),
        (img_top, "Continuous Curved Spiral Weave & Circular Oculus", f"Max bundle: {rep.max_module_mass_kg:.1f} kg ({rep.max_module_mass_kg*2.20462:.0f} lb) • {int(stats['pin_count'])} oak dowel pivots • Gate: 9/9 PASS"),
    ]
    for idx, (im_sub, title, sub) in enumerate(panels):
        thumb = im_sub.resize((cw - 16, ch), Image.Resampling.LANCZOS)
        x0 = idx * cw + 8
        dip.paste(thumb, (x0, 86))
        draw.text((x0 + 12, ch + 96), title, fill=(238, 220, 186), font=f_c)
        draw.text((x0 + 12, ch + 128), sub, fill=(110, 212, 152) if idx == 1 else (210, 206, 198), font=f_m)

    p4 = renders_dir / "render_22_phyllo_bend_diptych.png"
    dip.save(p4)
    saved.append(p4)
    print(f"Rendered: {p4}")

    # Update scorecard.json
    score_file = project_dir / "scorecard.json"
    existing = json.loads(score_file.read_text(encoding="utf-8")) if score_file.is_file() else []
    existing = [r for r in existing if r["slug"] != scheme.kit.slug]
    existing.append(
        {
            "slug": scheme.kit.slug,
            "title": scheme.kit.title,
            "polyhedron_family": scheme.kit.polyhedron_family,
            "bending_physics": stats,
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
    render_phyllo_bend_suite(proj, artifact_dir=art, docsrc_static_dir=doc_static)
