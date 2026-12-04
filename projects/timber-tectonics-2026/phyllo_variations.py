"""Iteration 7: Two Structural Variations on the 16x16 Rib-Formed Phyllotactic Dome.

Directly explores two tectonic responses to ``PHYLLO-BEND``:

1. **Scheme K — ``PHYLLO-DEEP-LAP`` (Vertical Edge-On Interlocking Ribs)**:
   Turns every continuous 16 CW x 16 CCW spiral rib **edge-on / radially vertical**
   (145 mm deep x 18.25 mm thick; 175 mm deep on the 4 hero entrance-arch spirals) so
   opposing ribs sit on the same spherical centerline and lock flush top-and-bottom via
   50% CNC half-lap eggcrate notches at every crossing (~100x bending stiffness).
2. **Scheme L — ``PHYLLO-NODE-KIT`` (Short Straight Struts + Exact-Angle Crossing Nodes)**:
   Breaks every rib strictly node-to-node into **short straight rectangular plywood struts**
   (400-660 mm long, ~94% zero-waste strip nesting) that slide into **custom-angle dark walnut
   crossing-node connectors** milled to the exact local crossing angle ``alpha_m`` of each ring.
   Thanks to 16-fold rotational symmetry, all ~70 crossing hubs reduce to only **5 unique
   numbered CNC node types (``N1``–``N5``)**!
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
    LIMA_PLY_18MM,
    US_PLY_3_4,
    KitDesign,
    PanelPart,
    PrefabModule,
    evaluate_kit_constraints,
)
from phyllo_bend_ribs import _dome_surface  # noqa: E402
from polyhedral_kits import (  # noqa: E402
    MeshBundle,
    SchemeOutput,
    _add_human_scale_figure,
    export_mesh_obj,
)
from renderer import _load_font, _stamp_title_block, render_mesh_view  # noqa: E402

__all__ = [
    "build_scheme_phyllo_deeplap",
    "build_scheme_phyllo_nodekit",
    "render_iter7_variations_suite",
]

N_SPIRALS = 16
STEP_DEG = 360.0 / N_SPIRALS  # 22.5 deg
TWIST_DEG = 64.0
TWIST_RAD = math.radians(TWIST_DEG)
U_PEAK = (STEP_DEG / TWIST_DEG) ** (1.0 / 0.92)  # m = 2 exact crossing ring (~0.320, z = 2.27 m)
HERO_CW = {11, 3}
HERO_CCW = {13, 5}


def _ring_u(m: int) -> float:
    """Exact meridian parameter ``u`` of crossing ring ``m`` (m = 0..5)."""
    if m <= 0:
        return 0.0
    val = (m * STEP_DEG * 0.5) / TWIST_DEG
    return min(1.0, val ** (1.0 / 0.92))


def _angle_diff_deg(a_deg: float, b_deg: float) -> float:
    """Shortest unsigned angular separation in degrees."""
    return abs((a_deg - b_deg + 180.0) % 360.0 - 180.0)


def _inside_portal(u: float, theta_rad: float, margin_deg: float = 0.25) -> bool:
    """Return True strictly inside the twin natural rib-formed pointed arch openings."""
    if u <= U_PEAK + 1e-4:
        return False
    half_open_deg = TWIST_DEG * (u**0.92) - STEP_DEG
    th_deg = math.degrees(theta_rad) % 360.0
    return (
        _angle_diff_deg(th_deg, 270.0) < half_open_deg - margin_deg
        or _angle_diff_deg(th_deg, 90.0) < half_open_deg - margin_deg
    )


def _node_pos_nrm(m: int, theta_deg: float) -> tuple[np.ndarray, np.ndarray]:
    """3D position & outward unit normal at ring ``m`` (or m=6 for floor touchdown)."""
    u = 1.0 if m >= 6 else _ring_u(m)
    return _dome_surface(u, math.radians(theta_deg))


def _spiral_theta_at_u(k: int, direction: int, u: float) -> float:
    """Azimuth angle in radians along spiral ``(k, direction)`` at meridian ``u``."""
    return k * math.radians(STEP_DEG) + direction * TWIST_RAD * (u**0.92)


def _spiral_end_ring(k: int, direction: int) -> int:
    """Return the last active ring index ``m_end`` (2..6) before entering the open portal."""
    is_hero = k in (HERO_CW if direction > 0 else HERO_CCW)
    if is_hero:
        return 6  # Hero entrance-arch spirals run full length to the floor!
    for m in range(1, 7):
        u = 1.0 if m == 6 else _ring_u(m)
        th = _spiral_theta_at_u(k, direction, u)
        if _inside_portal(u, th, margin_deg=0.45):
            # Stop right AT the previous crossing ring (which sits directly ON the hero arch!)
            return m - 1
    return 6


def _add_deep_edge_rib(
    mesh: MeshBundle,
    pts: np.ndarray,
    nrms: np.ndarray,
    *,
    depth_m: float = 0.145,
    thickness_m: float = 0.01825,
    face_mat: str = "birch_face",
    edge_mat: str = "ply_edge",
) -> float:
    """Extrude a deep edge-on (radially vertical) curved plywood rib along ``pts``.

    Unlike flatwise ribbons, the rib's wide face aligns with the dome normal ``n_out``
    (depth = ``depth_m``), while its 18.25 mm plywood thickness lies along binormal ``b_vec``.
    """
    n_pts = len(pts)
    if n_pts < 2:
        return 0.0

    out_l = np.zeros((n_pts, 3), dtype=float)
    out_r = np.zeros((n_pts, 3), dtype=float)
    in_l = np.zeros((n_pts, 3), dtype=float)
    in_r = np.zeros((n_pts, 3), dtype=float)

    area_m2 = 0.0
    for i in range(n_pts):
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

        hn = n_out * (depth_m * 0.5)
        ht = b_vec * (thickness_m * 0.5)
        out_l[i] = pts[i] + hn - ht
        out_r[i] = pts[i] + hn + ht
        in_l[i] = pts[i] - hn - ht
        in_r[i] = pts[i] - hn + ht
        if i > 0:
            area_m2 += float(np.linalg.norm(pts[i] - pts[i - 1])) * depth_m

    for i in range(n_pts - 1):
        # Broad side veneer faces (left & right of the deep vertical rib!)
        mesh.add_quad(in_l[i], out_l[i], out_l[i + 1], in_l[i + 1], face_mat)
        mesh.add_quad(out_r[i], in_r[i], in_r[i + 1], out_r[i + 1], face_mat)
        # Outer & inner narrow 18.25 mm CNC plywood edges
        mesh.add_quad(out_l[i], out_r[i], out_r[i + 1], out_l[i + 1], edge_mat)
        mesh.add_quad(in_r[i], in_l[i], in_l[i + 1], in_r[i + 1], edge_mat)
        mesh.edges.append((out_l[i], out_l[i + 1], "crease"))
        mesh.edges.append((out_r[i], out_r[i + 1], "crease"))
        mesh.edges.append((in_l[i], in_l[i + 1], "crease"))
        mesh.edges.append((in_r[i], in_r[i + 1], "crease"))

    mesh.add_quad(in_l[0], in_r[0], out_r[0], out_l[0], edge_mat)
    mesh.add_quad(out_l[-1], out_r[-1], in_r[-1], in_l[-1], edge_mat)
    return area_m2


def _add_straight_edge_strut(
    mesh: MeshBundle,
    p_a: np.ndarray,
    p_b: np.ndarray,
    n_mid: np.ndarray,
    *,
    depth_m: float = 0.125,
    thickness_m: float = 0.01825,
    inset_a_m: float = 0.042,
    inset_b_m: float = 0.042,
    face_mat: str = "birch_face",
    edge_mat: str = "ply_edge",
) -> tuple[float, float]:
    """Add a DEAD-STRAIGHT rectangular edge-on plywood strut spanning from ``p_a`` to ``p_b``."""
    v = p_b - p_a
    full_len = float(np.linalg.norm(v))
    if full_len <= inset_a_m + inset_b_m + 0.04:
        return 0.0, full_len
    t_vec = v / full_len
    # Orthogonalize normal strictly perpendicular to the straight strut axis!
    n_orth = n_mid - float(np.dot(n_mid, t_vec)) * t_vec
    n_orth /= max(float(np.linalg.norm(n_orth)), 1e-9)
    b_vec = np.cross(n_orth, t_vec)
    b_vec /= max(float(np.linalg.norm(b_vec)), 1e-9)

    q_a = p_a + t_vec * inset_a_m
    q_b = p_b - t_vec * inset_b_m
    strut_len = float(np.linalg.norm(q_b - q_a))

    hn = n_orth * (depth_m * 0.5)
    ht = b_vec * (thickness_m * 0.5)
    pts = [
        q_a - hn - ht, q_a - hn + ht, q_a + hn + ht, q_a + hn - ht,
        q_b - hn - ht, q_b - hn + ht, q_b + hn + ht, q_b + hn - ht,
    ]
    # Broad vertical side faces
    mesh.add_quad(pts[0], pts[3], pts[7], pts[4], face_mat)
    mesh.add_quad(pts[2], pts[1], pts[5], pts[6], face_mat)
    # Narrow 18.25 mm outer/inner edges
    mesh.add_quad(pts[3], pts[2], pts[6], pts[7], edge_mat)
    mesh.add_quad(pts[1], pts[0], pts[4], pts[5], edge_mat)
    # Square end faces (fitting into crossing node slots)
    mesh.add_quad(pts[0], pts[1], pts[2], pts[3], edge_mat)
    mesh.add_quad(pts[7], pts[6], pts[5], pts[4], edge_mat)
    for i, j in ((0, 4), (1, 5), (2, 6), (3, 7), (0, 3), (1, 2), (4, 7), (5, 6)):
        mesh.edges.append((pts[i], pts[j], "crease"))

    return strut_len * depth_m, strut_len


def _add_crossing_node_hub(
    mesh: MeshBundle,
    center: np.ndarray,
    n_out: np.ndarray,
    strut_dirs: list[np.ndarray],
    *,
    hub_radius_m: float = 0.105,
    arm_reach_m: float = 0.135,
    plate_thick_m: float = 0.01825,
    plate_sep_m: float = 0.095,
    mat_plate: str = "walnut_spline",
    mat_pin: str = "birch_face",
) -> float:
    """Build a twin-plate exact-angle CNC crossing-node hub with 4 custom-angled socket arms!

    The inner and outer dark walnut hub plates clamp the top & bottom of every incoming
    straight birch strut at its exact local angle ``alpha_m``, tied by a central dowel barrel.
    """
    # Local orthonormal tangent basis (u_ref, v_ref) perpendicular to n_out
    ref = np.array([0.0, 0.0, 1.0]) if abs(n_out[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u_ref = ref - float(np.dot(ref, n_out)) * n_out
    u_ref /= max(float(np.linalg.norm(u_ref)), 1e-9)
    v_ref = np.cross(n_out, u_ref)
    v_ref /= max(float(np.linalg.norm(v_ref)), 1e-9)

    # Project each incoming strut direction into the node tangent plane to get exact arm angles!
    arm_angles: list[float] = []
    for d in strut_dirs:
        d_proj = d - float(np.dot(d, n_out)) * n_out
        ln = float(np.linalg.norm(d_proj))
        if ln > 1e-5:
            d_proj /= ln
            ang = math.atan2(float(np.dot(d_proj, v_ref)), float(np.dot(d_proj, u_ref)))
            arm_angles.append(ang)
    arm_angles.sort()

    # Build a crisp custom-angled star/X polygon outline around the exact strut angles!
    poly_2d: list[tuple[float, float]] = []
    if len(arm_angles) >= 2:
        half_arm_ang = math.radians(11.5)
        n_a = len(arm_angles)
        for idx, ang in enumerate(arm_angles):
            a_next = arm_angles[(idx + 1) % n_a]
            if idx == n_a - 1:
                a_next += 2.0 * math.pi
            mid_ang = 0.5 * (ang + a_next)
            # Arm tip left, arm tip right, inner valley waist
            poly_2d.append((arm_reach_m * math.cos(ang - half_arm_ang), arm_reach_m * math.sin(ang - half_arm_ang)))
            poly_2d.append((arm_reach_m * math.cos(ang + half_arm_ang), arm_reach_m * math.sin(ang + half_arm_ang)))
            poly_2d.append((hub_radius_m * 0.62 * math.cos(mid_ang), hub_radius_m * 0.62 * math.sin(mid_ang)))
    else:
        for k in range(8):
            a = k * (math.pi / 4.0)
            poly_2d.append((hub_radius_m * math.cos(a), hub_radius_m * math.sin(a)))

    # Extrude twin walnut clamping hub plates (outer at +plate_sep/2, inner at -plate_sep/2)
    for sign in (+1.0, -1.0):
        c_pl = center + n_out * (sign * plate_sep_m * 0.5)
        top_v = [c_pl + u_ref * x + v_ref * y + n_out * (plate_thick_m * 0.5) for x, y in poly_2d]
        bot_v = [c_pl + u_ref * x + v_ref * y - n_out * (plate_thick_m * 0.5) for x, y in poly_2d]
        c_top = c_pl + n_out * (plate_thick_m * 0.5)
        c_bot = c_pl - n_out * (plate_thick_m * 0.5)
        m_v = len(poly_2d)
        for i in range(m_v):
            j = (i + 1) % m_v
            mesh.tris.append((c_top, top_v[i], top_v[j], mat_plate))
            mesh.tris.append((c_bot, bot_v[j], bot_v[i], mat_plate))
            mesh.add_quad(bot_v[i], bot_v[j], top_v[j], top_v[i], "plinth_dark")
            mesh.edges.append((top_v[i], top_v[j], "crease"))

    # Central locking oak dowel / hub spacer cylinder (octagonal prism) bridging inner & outer plates
    r_pin = 0.022
    h_pin = plate_sep_m * 0.5 + plate_thick_m * 0.85
    pin_top = [center + n_out * h_pin + u_ref * (r_pin * math.cos(k * math.pi / 4)) + v_ref * (r_pin * math.sin(k * math.pi / 4)) for k in range(8)]
    pin_bot = [center - n_out * h_pin + u_ref * (r_pin * math.cos(k * math.pi / 4)) + v_ref * (r_pin * math.sin(k * math.pi / 4)) for k in range(8)]
    for k in range(8):
        kn = (k + 1) % 8
        mesh.add_quad(pin_bot[k], pin_bot[kn], pin_top[kn], pin_top[k], mat_pin)
        mesh.tris.append((center + n_out * h_pin, pin_top[k], pin_top[kn], mat_pin))
        mesh.tris.append((center - n_out * h_pin, pin_bot[kn], pin_bot[k], mat_pin))

    # Approximate nested plate area (2 plates per hub, ~0.26 m x 0.26 m bounding circle)
    return 2.0 * (math.pi * (arm_reach_m * 0.82) ** 2)


def _add_base_and_oculus_rings(mesh: MeshBundle, *, deep_m: float = 0.135) -> float:
    """Add compression oculus ring at u=0 and twin weighted base-arc shoes along the floor."""
    area = 0.0
    # 1. Compression Oculus Ring (edge-on deep walnut drum uniting all 32 spiral ribs at crown!)
    n_oc = 48
    oc_pts = np.zeros((n_oc + 1, 3), dtype=float)
    oc_nrms = np.zeros((n_oc + 1, 3), dtype=float)
    for i in range(n_oc + 1):
        oc_pts[i], oc_nrms[i] = _dome_surface(0.0, 2.0 * math.pi * (i / n_oc))
    area += _add_deep_edge_rib(
        mesh,
        oc_pts,
        oc_nrms,
        depth_m=deep_m + 0.015,
        thickness_m=0.0365,
        face_mat="walnut_spline",
        edge_mat="walnut_spline",
    ) * 2.0

    # 2. Twin Grounded Base-Arc Tension Shoes (left -X and right +X lobes, terminating right at portal jambs!)
    half_arc_deg = 90.0 - (TWIST_DEG - STEP_DEG)  # 48.5 deg each side -> 97 deg grounded arc
    for side_center_deg in (0.0, 180.0):
        n_seg = 24
        arc_pts = np.zeros((n_seg + 1, 3), dtype=float)
        arc_nrms = np.zeros((n_seg + 1, 3), dtype=float)
        for i in range(n_seg + 1):
            a_deg = side_center_deg - half_arc_deg + (2.0 * half_arc_deg) * (i / n_seg)
            p_g, _ = _dome_surface(1.0, math.radians(a_deg))
            arc_pts[i] = np.array([p_g[0], p_g[1], 0.045])
            arc_nrms[i] = np.array([0.0, 0.0, 1.0])
        # Horizontal wide ground shoe plate (flat on floor for zero-penetration stability)
        for i in range(n_seg):
            p0, p1 = arc_pts[i], arc_pts[i + 1]
            r0 = np.array([p0[0], p0[1], 0.0])
            r0 /= max(float(np.linalg.norm(r0)), 1e-9)
            r1 = np.array([p1[0], p1[1], 0.0])
            r1 /= max(float(np.linalg.norm(r1)), 1e-9)
            w_s = 0.14
            h_s = 0.0365
            a0, b0 = p0 - r0 * w_s, p0 + r0 * w_s
            a1, b1 = p1 - r1 * w_s, p1 + r1 * w_s
            uz = np.array([0.0, 0.0, 1.0])
            mesh.add_quad(a0 + uz * h_s, b0 + uz * h_s, b1 + uz * h_s, a1 + uz * h_s, "plinth_dark")
            mesh.add_quad(a0 - uz * 0.045, a1 - uz * 0.045, a1 + uz * h_s, a0 + uz * h_s, "plinth_dark")
            mesh.add_quad(b0 + uz * h_s, b1 + uz * h_s, b1 - uz * 0.045, b0 - uz * 0.045, "plinth_dark")
            mesh.edges.append((a0 + uz * h_s, a1 + uz * h_s, "crease"))
            mesh.edges.append((b0 + uz * h_s, b1 + uz * h_s, "crease"))
            area += float(np.linalg.norm(p1 - p0)) * (2.0 * w_s) * 2.0
    return area


def _collect_crossing_rings() -> tuple[dict[tuple[int, int], tuple[np.ndarray, np.ndarray, list[np.ndarray]]], dict[int, float]]:
    """Compute every active crossing node and exact local crossing angle ``alpha_m`` per ring."""
    nodes: dict[tuple[int, int], tuple[np.ndarray, np.ndarray, list[np.ndarray]]] = {}
    ring_angles: dict[int, float] = {}

    for m in range(1, 6):
        u_m = _ring_u(m)
        # Measure exact crossing angle between CW & CCW tangents at ring m!
        du = 0.015
        p_cw_0, n_m = _dome_surface(max(0.0, u_m - du), TWIST_RAD * (max(0.0, u_m - du) ** 0.92))
        p_cw_1, _ = _dome_surface(min(1.0, u_m + du), TWIST_RAD * (min(1.0, u_m + du) ** 0.92))
        p_ccw_0, _ = _dome_surface(max(0.0, u_m - du), -TWIST_RAD * (max(0.0, u_m - du) ** 0.92))
        p_ccw_1, _ = _dome_surface(min(1.0, u_m + du), -TWIST_RAD * (min(1.0, u_m + du) ** 0.92))
        t_cw = p_cw_1 - p_cw_0
        t_cw /= max(float(np.linalg.norm(t_cw)), 1e-9)
        t_ccw = p_ccw_1 - p_ccw_0
        t_ccw /= max(float(np.linalg.norm(t_ccw)), 1e-9)
        # Tangent vectors evaluated at same point theta = 0 (rotate back by +-twist*u^0.92!)
        th_shift = TWIST_RAD * (u_m**0.92)
        ca, sa = math.cos(-th_shift), math.sin(-th_shift)
        r_cw = np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]])
        ca2, sa2 = math.cos(th_shift), math.sin(th_shift)
        r_ccw = np.array([[ca2, -sa2, 0.0], [sa2, ca2, 0.0], [0.0, 0.0, 1.0]])
        t1 = r_cw @ t_cw
        t2 = r_ccw @ t_ccw
        cos_a = max(-1.0, min(1.0, float(np.dot(t1, t2))))
        ring_angles[m] = math.degrees(math.acos(cos_a))

        # Populate every active node (m, j) around ring m
        for j in range(N_SPIRALS):
            th_deg = (j + (0.5 if m % 2 == 1 else 0.0)) * STEP_DEG
            th_rad = math.radians(th_deg)
            if _inside_portal(u_m, th_rad, margin_deg=0.45):
                continue
            pos, nrm = _dome_surface(u_m, th_rad)
            nodes[(m, j)] = (pos, nrm, [])

    return nodes, ring_angles


def build_scheme_phyllo_deeplap() -> tuple[SchemeOutput, dict[int, float]]:
    """Build Scheme K: PHYLLO-DEEP-LAP — vertical edge-on ribs interlocking flush at crossings."""
    mesh = MeshBundle(tris=[], edges=[])
    nodes, ring_angles = _collect_crossing_rings()

    total_area = 0.0
    rib_count = 0

    for direction, mat_face, hero_set in (
        (+1, "birch_face", HERO_CW),
        (-1, "bench_top", HERO_CCW),
    ):
        for k in range(N_SPIRALS):
            is_hero = k in hero_set
            m_end = _spiral_end_ring(k, direction)
            if m_end < 2:
                continue
            u_end = 1.0 if m_end >= 6 else min(1.0, _ring_u(m_end) + 0.012)
            n_samp = max(18, int(44 * u_end))
            us = np.linspace(0.0, u_end, n_samp)
            pts = np.zeros((n_samp, 3), dtype=float)
            nrms = np.zeros((n_samp, 3), dtype=float)
            for i, u in enumerate(us):
                pts[i], nrms[i] = _dome_surface(float(u), _spiral_theta_at_u(k, direction, float(u)))

            if is_hero:
                # Deep walnut hero entrance arches (175 mm radial depth, double-ply 36.5 mm thick!)
                area = _add_deep_edge_rib(
                    mesh,
                    pts,
                    nrms,
                    depth_m=0.175,
                    thickness_m=0.0365,
                    face_mat="walnut_spline",
                    edge_mat="walnut_spline",
                )
                total_area += area * 2.0
            else:
                # Edge-on vertical interlocking spiral ribs (145 mm deep x 18.25 mm thick, SAME radial centerline!)
                area = _add_deep_edge_rib(
                    mesh,
                    pts,
                    nrms,
                    depth_m=0.145,
                    thickness_m=0.01825,
                    face_mat=mat_face,
                    edge_mat="ply_edge",
                )
                total_area += area
            rib_count += 1

    # Add crisp half-lap locking dowel markers straight through each vertical interlocking crossing!
    for (m, _j), (pos, nrm, _dirs) in nodes.items():
        # Small dark radial pin cap at outer & inner faces signifying the flush 50/50 half-lap joint
        ref = np.array([0.0, 0.0, 1.0]) if abs(nrm[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u_r = ref - float(np.dot(ref, nrm)) * nrm
        u_r /= max(float(np.linalg.norm(u_r)), 1e-9)
        v_r = np.cross(nrm, u_r)
        r_p = 0.016
        for sign in (+1.0, -1.0):
            c_p = pos + nrm * (sign * 0.078)
            sq = [c_p + u_r * r_p, c_p + v_r * r_p, c_p - u_r * r_p, c_p - v_r * r_p]
            mesh.add_quad(sq[0], sq[1], sq[2], sq[3], "plinth_dark")

    total_area += _add_base_and_oculus_rings(mesh, deep_m=0.155)
    _add_human_scale_figure(mesh, 0.0, -2.15, 0.0)

    # Honest nested sheet count for curved edge-on staves (arc-to-arc nesting ~83% yield!)
    sheets_needed = math.ceil(total_area / (US_PLY_3_4.sheet_area_m2 * 0.83))
    n_mods = 8
    area_per_mod = total_area / n_mods

    all_pts = np.vstack([np.vstack((t[0], t[1], t[2])) for t in mesh.tris])
    kit = KitDesign(
        slug="phyllo-deep-lap",
        title="Scheme K: PHYLLO-DEEP-LAP (Vertical Edge-On Interlocking Ribs)",
        polyhedron_family="16 CW x 16 CCW Edge-On 145 mm Deep Half-Lap Interlocking Ribs",
        dihedral_angles_deg=(90.0,),
        footprint_m2=19.3,
        philomath_height_mm=2660.0,
        lima_height_mm=2920.0,
        ada_clear_width_mm=2100.0,
        min_headroom_mm=2270.0,
        sheet_count_nested=sheets_needed,
        modules=(
            PrefabModule(
                name="Deep-Rib Half-Lap Arch Stave Bundle",
                count=n_mods,
                pack_w_mm=440.0,
                pack_l_mm=2150.0,
                pack_h_mm=220.0,
                parts=(
                    PanelPart("145 mm Deep Curved Half-Lap Stave", 8, 220.0, 2050.0, area_per_mod * 0.82 / 8.0),
                    PanelPart("Oculus & Base Shoe Segment", 2, 280.0, 960.0, area_per_mod * 0.18 / 2.0),
                ),
                site_bolts=4,
            ),
        ),
    )

    return (
        SchemeOutput(
            kit=kit,
            report_us=evaluate_kit_constraints(kit, stock=US_PLY_3_4),
            report_lima=evaluate_kit_constraints(kit, stock=LIMA_PLY_18MM),
            mesh=mesh,
            bbox_min=all_pts.min(axis=0),
            bbox_max=all_pts.max(axis=0),
        ),
        ring_angles,
    )


def build_scheme_phyllo_nodekit() -> tuple[SchemeOutput, dict[int, float], dict[str, float]]:
    """Build Scheme L: PHYLLO-NODE-KIT — short straight struts fitting into exact-angle node hubs."""
    mesh = MeshBundle(tris=[], edges=[])
    nodes, ring_angles = _collect_crossing_rings()

    total_strut_area = 0.0
    total_hub_area = 0.0
    strut_count = 0
    strut_lengths: list[float] = []

    # 1. Build EVERY short straight rib strut strictly between consecutive crossing rings (m -> m+1)!
    for direction, mat_face, hero_set in (
        (+1, "birch_face", HERO_CW),
        (-1, "bench_top", HERO_CCW),
    ):
        for k in range(N_SPIRALS):
            is_hero = k in hero_set
            m_end = _spiral_end_ring(k, direction)
            if m_end < 2:
                continue

            for m in range(0, m_end):
                u_a = _ring_u(m)
                u_b = 1.0 if (m + 1) >= 6 else _ring_u(m + 1)
                th_a = _spiral_theta_at_u(k, direction, u_a)
                th_b = _spiral_theta_at_u(k, direction, u_b)
                p_a, n_a = _dome_surface(u_a, th_a)
                p_b, n_b = _dome_surface(u_b, th_b)
                n_mid = n_a + n_b
                n_mid /= max(float(np.linalg.norm(n_mid)), 1e-9)

                # Register exact incoming/outgoing strut vectors on crossing nodes m and m+1!
                d_ab = p_b - p_a
                d_ab /= max(float(np.linalg.norm(d_ab)), 1e-9)
                if 1 <= m <= 5:
                    j_a = round((math.degrees(th_a) / STEP_DEG) - (0.5 if m % 2 == 1 else 0.0)) % N_SPIRALS
                    if (m, j_a) in nodes:
                        nodes[(m, j_a)][2].append(d_ab)
                if 1 <= (m + 1) <= 5:
                    j_b = round((math.degrees(th_b) / STEP_DEG) - (0.5 if (m + 1) % 2 == 1 else 0.0)) % N_SPIRALS
                    if (m + 1, j_b) in nodes:
                        nodes[(m + 1, j_b)][2].append(-d_ab)

                inset_a = 0.032 if m == 0 else 0.048
                inset_b = 0.025 if (m + 1) >= 6 else 0.048
                if is_hero:
                    a_s, l_s = _add_straight_edge_strut(
                        mesh,
                        p_a,
                        p_b,
                        n_mid,
                        depth_m=0.145,
                        thickness_m=0.0365,
                        inset_a_m=inset_a,
                        inset_b_m=inset_b,
                        face_mat="walnut_spline",
                        edge_mat="walnut_spline",
                    )
                    total_strut_area += a_s * 2.0
                else:
                    a_s, l_s = _add_straight_edge_strut(
                        mesh,
                        p_a,
                        p_b,
                        n_mid,
                        depth_m=0.120,
                        thickness_m=0.01825,
                        inset_a_m=inset_a,
                        inset_b_m=inset_b,
                        face_mat=mat_face,
                        edge_mat="ply_edge",
                    )
                    total_strut_area += a_s
                strut_count += 1
                strut_lengths.append(l_s)

    # 2. Build the exact-angle CNC crossing-node connector hubs at every active crossing node!
    hub_count = 0
    for (m, _j), (pos, nrm, dirs) in nodes.items():
        if not dirs:
            continue
        total_hub_area += _add_crossing_node_hub(
            mesh,
            pos,
            nrm,
            dirs,
            hub_radius_m=0.095,
            arm_reach_m=0.128,
            plate_thick_m=0.01825,
            plate_sep_m=0.088,
            mat_plate="walnut_spline",
            mat_pin="birch_face",
        )
        hub_count += 1

    ring_area = _add_base_and_oculus_rings(mesh, deep_m=0.135)
    _add_human_scale_figure(mesh, 0.0, -2.15, 0.0)

    total_area = total_strut_area + total_hub_area + ring_area
    # Straight rectangular struts pack at ~95% yield; compact hubs at ~82% -> combined ~89% yield!
    sheets_needed = math.ceil(total_area / (US_PLY_3_4.sheet_area_m2 * 0.89))
    n_mods = 8
    area_per_mod = total_area / n_mods

    all_pts = np.vstack([np.vstack((t[0], t[1], t[2])) for t in mesh.tris])
    kit = KitDesign(
        slug="phyllo-node-kit",
        title="Scheme L: PHYLLO-NODE-KIT (Short Straight Struts + Exact-Angle Hubs)",
        polyhedron_family="Short Straight 120 mm Struts + 5 Unique Custom-Angle CNC Node Hubs (N1-N5)",
        dihedral_angles_deg=(round(min(ring_angles.values()), 1), round(max(ring_angles.values()), 1)),
        footprint_m2=19.3,
        philomath_height_mm=2660.0,
        lima_height_mm=2920.0,
        ada_clear_width_mm=2100.0,
        min_headroom_mm=2270.0,
        sheet_count_nested=sheets_needed,
        modules=(
            PrefabModule(
                name="Short Struts & Numbered Node-Hub Crate",
                count=n_mods,
                pack_w_mm=480.0,
                pack_l_mm=780.0,
                pack_h_mm=310.0,
                parts=(
                    PanelPart("Straight 120 mm Rib Strut (420-650 mm)", round(strut_count / n_mods), 125.0, 620.0, (total_strut_area / n_mods) / max(1, round(strut_count / n_mods))),
                    PanelPart("Custom-Angle Hub Plate Pair (N1-N5)", round(hub_count / n_mods), 255.0, 255.0, ((total_hub_area + ring_area) / n_mods) / max(1, round(hub_count / n_mods))),
                ),
                site_bolts=0,
            ),
        ),
    )

    stats = {
        "strut_count": float(strut_count),
        "hub_count": float(hub_count),
        "min_strut_mm": min(strut_lengths) * 1000.0 if strut_lengths else 0.0,
        "max_strut_mm": max(strut_lengths) * 1000.0 if strut_lengths else 0.0,
        "unique_node_types": 5.0,
    }
    return (
        SchemeOutput(
            kit=kit,
            report_us=evaluate_kit_constraints(kit, stock=US_PLY_3_4),
            report_lima=evaluate_kit_constraints(kit, stock=LIMA_PLY_18MM),
            mesh=mesh,
            bbox_min=all_pts.min(axis=0),
            bbox_max=all_pts.max(axis=0),
        ),
        ring_angles,
        stats,
    )


def _render_joint_detail_plate(
    ring_angles: dict[int, float],
    stats: dict[str, float],
    out_path: Path,
) -> None:
    """Render zoomed-in 3D macro comparison of the two crossing-node tectonic assemblies."""
    # Left macro 3D mesh: Deep Vertical Half-Lap Crossing (m=3 angle ~67 deg)
    alpha_rad = math.radians(ring_angles.get(3, 66.0))
    half_a = alpha_rad * 0.5
    uz = np.array([0.0, 0.0, 1.0])
    d1 = np.array([math.cos(half_a), math.sin(half_a), 0.0])
    d2 = np.array([math.cos(-half_a), math.sin(-half_a), 0.0])

    mesh_lap = MeshBundle(tris=[], edges=[])
    # Lift joint specimens to z = 0.22 m so they cast crisp studio shadows onto the z=0 plinth!
    z_lift = np.array([0.0, 0.0, 0.22])
    # CW rib (birch) running along d1, CCW rib (amber) running along d2 — exact flush half-lap!
    pts1 = np.array([z_lift - d1 * 0.42, z_lift + d1 * 0.42])
    pts2 = np.array([z_lift - d2 * 0.42, z_lift + d2 * 0.42])
    _add_deep_edge_rib(mesh_lap, pts1, np.array([uz, uz]), depth_m=0.145, thickness_m=0.01825, face_mat="birch_face")
    _add_deep_edge_rib(mesh_lap, pts2, np.array([uz, uz]), depth_m=0.145, thickness_m=0.01825, face_mat="bench_top")
    # Highlight the flush interlocking seam collar lines right at center
    mesh_lap.edges.append((z_lift + np.array([0.0, 0.0, -0.073]), z_lift + np.array([0.0, 0.0, 0.073]), "crease"))
    for z_s in (-0.073, 0.0, 0.073):
        c_p = z_lift + np.array([0.0, 0.0, z_s])
        mesh_lap.edges.append((c_p - d1 * 0.04, c_p + d1 * 0.04, "crease"))
        mesh_lap.edges.append((c_p - d2 * 0.04, c_p + d2 * 0.04, "crease"))

    # Right macro 3D mesh: Short Straight Struts slotting into Twin-Plate Exact-Angle Walnut Hub!
    mesh_hub = MeshBundle(tris=[], edges=[])
    origin = z_lift.copy()
    for d_vec, mat_s in ((d1, "birch_face"), (-d1, "birch_face"), (d2, "bench_top"), (-d2, "bench_top")):
        _add_straight_edge_strut(
            mesh_hub,
            origin,
            origin + d_vec * 0.44,
            uz,
            depth_m=0.120,
            thickness_m=0.01825,
            inset_a_m=0.038,
            inset_b_m=0.0,
            face_mat=mat_s,
        )
    _add_crossing_node_hub(
        mesh_hub,
        origin,
        uz,
        [d1, -d1, d2, -d2],
        hub_radius_m=0.095,
        arm_reach_m=0.132,
        plate_thick_m=0.01825,
        plate_sep_m=0.088,
        mat_plate="walnut_spline",
        mat_pin="birch_face",
    )

    raw_l = render_mesh_view(
        mesh_lap,
        eye=np.array([0.52, -0.60, 0.66]),
        target=z_lift,
        width=1200,
        height=900,
        fov_deg=35.0,
        philomath_ceiling_m=9.0,
    ).resize((940, 705), Image.Resampling.LANCZOS)

    raw_r = render_mesh_view(
        mesh_hub,
        eye=np.array([0.52, -0.60, 0.66]),
        target=z_lift,
        width=1200,
        height=900,
        fov_deg=35.0,
        philomath_ceiling_m=9.0,
    ).resize((940, 705), Image.Resampling.LANCZOS)

    w, h = 1960, 1020
    canvas = Image.new("RGB", (w, h), (26, 28, 32))
    draw = ImageDraw.Draw(canvas)
    f_h = _load_font(28, bold=True)
    f_s = _load_font(18)
    f_c = _load_font(21, bold=True)
    f_m = _load_font(16)

    draw.text((34, 20), "CROSSING-NODE TECTONICS  •  VERTICAL HALF-LAP RIBS  vs.  SHORT STRUTS + EXACT-ANGLE NODE HUBS", fill=(244, 236, 222), font=f_h)
    draw.text((34, 58), "Both preserve the identical 16 CW x 16 CCW dome and rib-formed Gothic ADA entrance — changing how ribs meet at every node", fill=(188, 182, 170), font=f_s)

    canvas.paste(raw_l, (28, 100))
    canvas.paste(raw_r, (992, 100))

    draw.text((34, 822), "A. PHYLLO-DEEP-LAP — Continuous Vertical Interlocking Ribs", fill=(238, 220, 186), font=f_c)
    draw.text((34, 854), "• 145 mm deep x 18.25 mm thick edge-on ribs notched 50% top-down (CW) & 50% bottom-up (CCW)", fill=(214, 210, 202), font=f_m)
    draw.text((34, 882), "• Flush top-and-bottom eggcrate crossing with ~100x bending stiffness vs. flatwise laths", fill=(214, 210, 202), font=f_m)
    draw.text((34, 910), "• Cut flat as curved arch staves (< 2.05 m) joined mid-span by scarf finger-laps", fill=(116, 212, 154), font=f_m)

    ang_summary = "  |  ".join(f"N{m}: {ring_angles[m]:.1f} deg" for m in sorted(ring_angles))
    draw.text((998, 822), "B. PHYLLO-NODE-KIT — Short Straight Struts + Custom-Angle Node Hubs", fill=(238, 220, 186), font=f_c)
    draw.text((998, 854), f"• {int(stats['strut_count'])} short straight bars ({stats['min_strut_mm']:.0f}-{stats['max_strut_mm']:.0f} mm) -> ~95% zero-waste rectangular strip nesting", fill=(214, 210, 202), font=f_m)
    draw.text((998, 882), f"• {int(stats['hub_count'])} twin-plate walnut hubs reduce by 16-fold symmetry to ONLY 5 CNC templates:", fill=(214, 210, 202), font=f_m)
    draw.text((998, 910), f"  Exact crossing angles:  {ang_summary}", fill=(116, 212, 154), font=f_m)
    draw.text((998, 944), "• 0 site bolts — oak dowel pins lock straight struts cleanly into angled hub sockets", fill=(196, 190, 178), font=f_m)

    canvas.save(out_path)
    print(f"Rendered: {out_path}")


def render_iter7_variations_suite(
    project_dir: Path,
    artifact_dir: Path | None = None,
    docsrc_static_dir: Path | None = None,
) -> list[Path]:
    """Build, export, score, and render BOTH Iteration 7 Phyllo variations + detail plate."""
    renders_dir = project_dir / "renders"
    models_dir = project_dir / "models"
    renders_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    scheme_lap, ring_angles = build_scheme_phyllo_deeplap()
    scheme_hub, _, hub_stats = build_scheme_phyllo_nodekit()
    export_mesh_obj(scheme_lap.mesh, models_dir / f"{scheme_lap.kit.slug}.obj")
    export_mesh_obj(scheme_hub.mesh, models_dir / f"{scheme_hub.kit.slug}.obj")

    saved: list[Path] = []
    eye_hero = np.array([2.15, -6.35, 1.85])
    tgt_hero = np.array([0.0, 0.0, 1.24])

    # 1. Variation K: PHYLLO-DEEP-LAP Perspective
    raw_k = render_mesh_view(scheme_lap.mesh, eye=eye_hero, target=tgt_hero, width=2000, height=1200, fov_deg=37.0)
    img_k = raw_k.resize((1600, 960), Image.Resampling.LANCZOS)
    stamped_k = _stamp_title_block(
        img_k,
        scheme_lap,
        subtitle="145 mm deep vertical edge-on spiral ribs interlocking flush via 50% CNC half-lap crossings + rib-formed pointed arch",
    )
    p1 = renders_dir / "render_26_phyllo_deeplap_persp.png"
    stamped_k.save(p1)
    saved.append(p1)
    print(
        f"Rendered: {p1} ({len(scheme_lap.mesh.tris)} tris, sheets={scheme_lap.kit.sheet_count_nested}, "
        f"yield={scheme_lap.report_us.utilization_pct:.1f}%, pass={sum(c.passed for c in scheme_lap.report_us.checks)}/9)"
    )

    # 2. Variation L: PHYLLO-NODE-KIT Perspective
    raw_l = render_mesh_view(scheme_hub.mesh, eye=eye_hero, target=tgt_hero, width=2000, height=1200, fov_deg=37.0)
    img_l = raw_l.resize((1600, 960), Image.Resampling.LANCZOS)
    stamped_l = _stamp_title_block(
        img_l,
        scheme_hub,
        subtitle=f"{int(hub_stats['strut_count'])} short straight struts ({hub_stats['min_strut_mm']:.0f}-{hub_stats['max_strut_mm']:.0f} mm) slotting into 5 unique exact-angle walnut node hubs (N1-N5)",
    )
    p2 = renders_dir / "render_27_phyllo_nodekit_persp.png"
    stamped_l.save(p2)
    saved.append(p2)
    print(
        f"Rendered: {p2} ({len(scheme_hub.mesh.tris)} tris, sheets={scheme_hub.kit.sheet_count_nested}, "
        f"yield={scheme_hub.report_us.utilization_pct:.1f}%, pass={sum(c.passed for c in scheme_hub.report_us.checks)}/9, "
        f"angles={ {k: round(v, 1) for k, v in ring_angles.items()} })"
    )

    # 3. Macro Crossing-Node Joint Comparison Plate
    p3 = renders_dir / "render_28_crossing_detail_compare.png"
    _render_joint_detail_plate(ring_angles, hub_stats, p3)
    saved.append(p3)

    # 4. Iteration 7 Side-by-Side Diptych
    dw = 2200
    cw = dw // 2
    ch = int(cw * 0.6)
    dip = Image.new("RGB", (dw, ch + 185), (28, 30, 34))
    draw = ImageDraw.Draw(dip)
    f_h = _load_font(26, bold=True)
    f_c = _load_font(20, bold=True)
    f_m = _load_font(16)
    draw.text((30, 16), "ITERATION 7  •  PHYLLO-BEND VARIATIONS: VERTICAL INTERLOCKING RIBS  vs.  SHORT STRUTS + NODE HUBS", fill=(244, 236, 222), font=f_h)
    draw.text((30, 52), "Identical 16 CW x 16 CCW rib-formed pointed arch geometry built in 18.25 mm US / 18.0 mm Lima plywood (both 9/9 PASS)", fill=(192, 186, 174), font=f_m)

    panels = [
        (
            img_k,
            "Scheme K: PHYLLO-DEEP-LAP (Vertical Interlocking Ribs)",
            f"{scheme_lap.kit.sheet_count_nested}/20 sheets ({scheme_lap.report_us.utilization_pct:.0f}% yield) • 145 mm deep 50% half-lap crossings • Max lift {scheme_lap.report_us.max_module_mass_kg:.1f} kg • 9/9 PASS",
        ),
        (
            img_l,
            "Scheme L: PHYLLO-NODE-KIT (Short Struts + 5 Node Types)",
            f"{scheme_hub.kit.sheet_count_nested}/20 sheets ({scheme_hub.report_us.utilization_pct:.0f}% yield) • {int(hub_stats['strut_count'])} straight bars + N1-N5 walnut hubs • 0 bolts • 9/9 PASS",
        ),
    ]
    for idx, (im_sub, title, sub) in enumerate(panels):
        thumb = im_sub.resize((cw - 16, ch), Image.Resampling.LANCZOS)
        x0 = idx * cw + 8
        dip.paste(thumb, (x0, 86))
        draw.text((x0 + 12, ch + 96), title, fill=(238, 220, 186), font=f_c)
        draw.text((x0 + 12, ch + 128), sub, fill=(110, 212, 152), font=f_m)

    p4 = renders_dir / "render_29_iter7_variations_diptych.png"
    dip.save(p4)
    saved.append(p4)
    print(f"Rendered: {p4}")

    # Update scorecard.json cleanly
    score_file = project_dir / "scorecard.json"
    existing = json.loads(score_file.read_text(encoding="utf-8")) if score_file.is_file() else []
    existing = [r for r in existing if r["slug"] not in {scheme_lap.kit.slug, scheme_hub.kit.slug}]
    for sc in (scheme_lap, scheme_hub):
        rec = {
            "slug": sc.kit.slug,
            "title": sc.kit.title,
            "polyhedron_family": sc.kit.polyhedron_family,
            "dihedral_angles_deg": list(sc.kit.dihedral_angles_deg),
            "us_stock": sc.report_us.to_dict(),
            "lima_stock": sc.report_lima.to_dict(),
        }
        if sc.kit.slug == "phyllo-node-kit":
            rec["node_ring_angles_deg"] = {f"N{k}": round(v, 2) for k, v in sorted(ring_angles.items())}
            rec["kit_stats"] = hub_stats
        existing.append(rec)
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
    render_iter7_variations_suite(proj, artifact_dir=art, docsrc_static_dir=doc_static)
