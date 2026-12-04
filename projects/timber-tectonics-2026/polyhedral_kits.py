"""Exact 3D polyhedral plywood pavilion generators driven by ``geometor.polyhedra``.

Generates three competing full-scale Timber Tectonics 2026 kits directly from
exact symbolic solids (Rhombic Dodecahedron, Pentagonal Dodecahedron, and
Truncated Octahedron), outputting:

1. Thickened vacuated CNC plywood frame meshes + slotted dihedral wood splines
   + integrated non-invasive ballast benches + architectural scale figures.
2. Wavefront ``.obj`` + ``.mtl`` CAD exports ready for IngeTrazo or Blender.
3. Deterministic ``phiarchitect.fabrica.tectonics`` constraint scorecards.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# Ensure local workspace packages are importable offline
_FABRICA_SRC = Path(__file__).resolve().parents[2] / "src"
_POLYHEDRA_SRC = Path("/home/phi/PROJECTS/geometor/polyhedra/src")
for _p in (_FABRICA_SRC, _POLYHEDRA_SRC):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import geometor.polyhedra as gp  # noqa: E402
from phiarchitect.fabrica.tectonics import (  # noqa: E402
    LIMA_PLY_18MM,
    US_PLY_3_4,
    ConstraintReport,
    KitDesign,
    PanelPart,
    PrefabModule,
    evaluate_kit_constraints,
)

__all__ = [
    "MeshBundle",
    "SchemeOutput",
    "build_all_schemes",
    "export_mesh_obj",
]


@dataclass
class MeshBundle:
    """Triangle mesh + crease lines grouped by architectural material tag."""

    tris: list[tuple[np.ndarray, np.ndarray, np.ndarray, str]]
    edges: list[tuple[np.ndarray, np.ndarray, str]]

    def add_quad(
        self,
        p0: np.ndarray,
        p1: np.ndarray,
        p2: np.ndarray,
        p3: np.ndarray,
        mat: str,
        *,
        add_edges: bool = False,
        edge_tag: str = "crease",
    ) -> None:
        """Append a counter-clockwise quad split into two triangles."""
        self.tris.append((p0, p1, p2, mat))
        self.tris.append((p0, p2, p3, mat))
        if add_edges:
            for a, b in ((p0, p1), (p1, p2), (p2, p3), (p3, p0)):
                self.edges.append((a, b, edge_tag))

    def add_box(
        self,
        center: np.ndarray,
        u: np.ndarray,
        v: np.ndarray,
        w: np.ndarray,
        su: float,
        sv: float,
        sw: float,
        face_mat: str,
        edge_mat: str,
        *,
        outline: bool = True,
    ) -> None:
        """Add an oriented 3D rectangular prism (slab, stave, spline, or bench)."""
        hu = u * (su * 0.5)
        hv = v * (sv * 0.5)
        hw = w * (sw * 0.5)
        c000 = center - hu - hv - hw
        c100 = center + hu - hv - hw
        c110 = center + hu + hv - hw
        c010 = center - hu + hv - hw
        c001 = center - hu - hv + hw
        c101 = center + hu - hv + hw
        c111 = center + hu + hv + hw
        c011 = center - hu + hv + hw

        # Top / bottom along w
        self.add_quad(c001, c101, c111, c011, face_mat)
        self.add_quad(c000, c010, c110, c100, face_mat)
        # Four sides
        self.add_quad(c000, c100, c101, c001, edge_mat)
        self.add_quad(c100, c110, c111, c101, edge_mat)
        self.add_quad(c110, c010, c011, c111, edge_mat)
        self.add_quad(c010, c000, c001, c011, edge_mat)

        if outline:
            for a, b in (
                (c000, c100),
                (c100, c110),
                (c110, c010),
                (c010, c000),
                (c001, c101),
                (c101, c111),
                (c111, c011),
                (c011, c001),
                (c000, c001),
                (c100, c101),
                (c110, c111),
                (c010, c011),
            ):
                self.edges.append((a, b, "crease"))

    def add_vacuated_polygon(
        self,
        pts: np.ndarray,
        frame_width_m: float,
        thickness_m: float,
        face_mat: str = "birch_face",
        edge_mat: str = "ply_edge",
        *,
        infill_mat: str | None = None,
    ) -> None:
        """Extrude a vacuated polygonal plywood ring (Leonardo Corpora Vacua) or solid panel.

        Args:
            pts: Ordered ``(N, 3)`` coplanar polygon vertices in meters.
            frame_width_m: Radial border width of the structural plywood ring.
            thickness_m: Sheet thickness extruded centered on the polygon plane.
            face_mat: Material for planar plywood veneer faces.
            edge_mat: Material for CNC-cut laminated plywood edges.
            infill_mat: Optional material if filling the center as a solid panel/deck.
        """
        n_pts = len(pts)
        centroid = pts.mean(axis=0)
        # Robust polygon normal via Newell's method
        normal = np.zeros(3, dtype=float)
        for i in range(n_pts):
            p = pts[i]
            q = pts[(i + 1) % n_pts]
            normal[0] += (p[1] - q[1]) * (p[2] + q[2])
            normal[1] += (p[2] - q[2]) * (p[0] + q[0])
            normal[2] += (p[0] - q[0]) * (p[1] + q[1])
        norm_len = np.linalg.norm(normal)
        if norm_len < 1e-9:
            return
        normal /= norm_len
        half_t = normal * (thickness_m * 0.5)

        if infill_mat is not None:
            top = pts + half_t
            bot = pts - half_t
            top_c = centroid + half_t
            bot_c = centroid - half_t
            for i in range(n_pts):
                j = (i + 1) % n_pts
                self.tris.append((top_c, top[i], top[j], infill_mat))
                self.tris.append((bot_c, bot[j], bot[i], infill_mat))
                self.add_quad(bot[i], bot[j], top[j], top[i], edge_mat)
                self.edges.append((top[i], top[j], "crease"))
                self.edges.append((bot[i], bot[j], "crease"))
            return

        # Compute inner vacuated ring by offsetting vertices uniformly toward centroid
        radii = np.linalg.norm(pts - centroid, axis=1)
        min_r = float(np.min(radii))
        # Account for edge-to-centroid apothem vs vertex radius
        edge_dists = []
        for i in range(n_pts):
            p = pts[i]
            q = pts[(i + 1) % n_pts]
            mid = 0.5 * (p + q)
            edge_dists.append(float(np.linalg.norm(mid - centroid)))
        apothem = min(edge_dists) if edge_dists else min_r
        scale_inner = max(0.25, 1.0 - (frame_width_m / max(apothem, 1e-6)))
        inner = centroid + (pts - centroid) * scale_inner

        out_top = pts + half_t
        out_bot = pts - half_t
        in_top = inner + half_t
        in_bot = inner - half_t

        for i in range(n_pts):
            j = (i + 1) % n_pts
            # Front and back ring faces
            self.add_quad(out_top[i], out_top[j], in_top[j], in_top[i], face_mat)
            self.add_quad(out_bot[j], out_bot[i], in_bot[i], in_bot[j], face_mat)
            # Outer perimeter CNC edge
            self.add_quad(out_bot[i], out_bot[j], out_top[j], out_top[i], edge_mat)
            # Inner window reveal CNC edge
            self.add_quad(in_top[i], in_top[j], in_bot[j], in_bot[i], edge_mat)
            # Architectural crease edges
            self.edges.append((out_top[i], out_top[j], "crease"))
            self.edges.append((out_bot[i], out_bot[j], "crease"))
            self.edges.append((in_top[i], in_top[j], "crease"))
            self.edges.append((in_bot[i], in_bot[j], "crease"))
            self.edges.append((out_bot[i], out_top[i], "crease"))
            self.edges.append((in_bot[i], in_top[i], "crease"))

    def add_dihedral_splines(
        self,
        p0: np.ndarray,
        p1: np.ndarray,
        n_a: np.ndarray,
        n_b: np.ndarray,
        *,
        count: int = 2,
        mat: str = "walnut_spline",
    ) -> None:
        """Place visible CNC-slotted wood-to-wood dihedral spline brackets along a shared edge."""
        edge_vec = p1 - p0
        edge_len = float(np.linalg.norm(edge_vec))
        if edge_len < 0.25:
            return
        u = edge_vec / edge_len
        bisector = n_a + n_b
        b_len = float(np.linalg.norm(bisector))
        if b_len < 1e-6:
            return
        w = bisector / b_len
        v = np.cross(w, u)
        v_len = float(np.linalg.norm(v))
        if v_len < 1e-6:
            return
        v /= v_len

        fracs = (0.30, 0.70) if count >= 2 else (0.50,)
        for f in fracs:
            center = p0 + edge_vec * f
            self.add_box(
                center=center,
                u=u,
                v=v,
                w=w,
                su=0.036,
                sv=0.15,
                sw=0.09,
                face_mat=mat,
                edge_mat=mat,
                outline=True,
            )


@dataclass(frozen=True)
class SchemeOutput:
    """Bundled 3D mesh, KitDesign spec, and dual-stock constraint reports for one scheme."""

    kit: KitDesign
    report_us: ConstraintReport
    report_lima: ConstraintReport
    mesh: MeshBundle
    bbox_min: np.ndarray
    bbox_max: np.ndarray


def _load_solid_np(slug: str) -> tuple[np.ndarray, list[tuple[int, ...]]]:
    """Load exact symbolic vertices and faces from ``geometor.polyhedra`` into float arrays."""
    solid = gp.build_catalog_solid(slug)
    verts = np.array(
        [[float(v.x.evalf()), float(v.y.evalf()), float(v.z.evalf())] for v in solid.vertices],
        dtype=float,
    )
    # Normalize face winding outward from centroid
    centroid = verts.mean(axis=0)
    faces: list[tuple[int, ...]] = []
    for f in solid.faces:
        pts = verts[list(f)]
        fc = pts.mean(axis=0)
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.dot(n, fc - centroid) < 0:
            faces.append(tuple(reversed(f)))
        else:
            faces.append(tuple(f))
    return verts, faces


def _rotation_align(vec_from: np.ndarray, vec_to: np.ndarray) -> np.ndarray:
    """Return a 3x3 rotation matrix rotating unit vector ``vec_from`` onto ``vec_to``."""
    a = vec_from / np.linalg.norm(vec_from)
    b = vec_to / np.linalg.norm(vec_to)
    c = float(np.dot(a, b))
    if c > 1.0 - 1e-9:
        return np.eye(3)
    if c < -1.0 + 1e-9:
        ortho = np.array([1.0, 0.0, 0.0]) if abs(a[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        axis = np.cross(a, ortho)
        axis /= np.linalg.norm(axis)
        return -np.eye(3) + 2.0 * np.outer(axis, axis)
    v = np.cross(a, b)
    s = float(np.linalg.norm(v))
    vx = np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])
    return np.eye(3) + vx + vx @ vx * ((1.0 - c) / (s * s))


def _add_human_scale_figure(mesh: MeshBundle, x: float, y: float, z: float = 0.0) -> None:
    """Add a clean architectural 1.73 m (5 ft 8 in.) scale silhouette on the ground plane."""
    ux = np.array([1.0, 0.0, 0.0])
    uy = np.array([0.0, 1.0, 0.0])
    uz = np.array([0.0, 0.0, 1.0])
    mat = "human_sil"
    # Legs (two slim pillars)
    mesh.add_box(np.array([x - 0.09, y, z + 0.42]), ux, uy, uz, 0.11, 0.14, 0.84, mat, mat, outline=False)
    mesh.add_box(np.array([x + 0.09, y, z + 0.42]), ux, uy, uz, 0.11, 0.14, 0.84, mat, mat, outline=False)
    # Torso
    mesh.add_box(np.array([x, y, z + 1.15]), ux, uy, uz, 0.36, 0.20, 0.62, mat, mat, outline=False)
    # Arms
    mesh.add_box(np.array([x - 0.24, y, z + 1.11]), ux, uy, uz, 0.09, 0.11, 0.56, mat, mat, outline=False)
    mesh.add_box(np.array([x + 0.24, y, z + 1.11]), ux, uy, uz, 0.09, 0.11, 0.56, mat, mat, outline=False)
    # Head
    mesh.add_box(np.array([x, y, z + 1.61]), ux, uy, uz, 0.18, 0.20, 0.23, mat, mat, outline=False)


def _add_poly_edges_and_splines(
    mesh: MeshBundle,
    active_faces: list[tuple[np.ndarray, np.ndarray]],
) -> None:
    """Find shared edges between active vacuated faces and place dihedral wood spline brackets."""
    edge_map: dict[tuple[tuple[int, int, int], tuple[int, int, int]], list[tuple[np.ndarray, np.ndarray, np.ndarray]]] = {}
    for pts, normal in active_faces:
        n_pts = len(pts)
        for i in range(n_pts):
            p0 = pts[i]
            p1 = pts[(i + 1) % n_pts]
            k0 = tuple(np.round(p0 * 1000).astype(int))
            k1 = tuple(np.round(p1 * 1000).astype(int))
            key = (k0, k1) if k0 < k1 else (k1, k0)
            edge_map.setdefault(key, []).append((p0, p1, normal))

    for items in edge_map.values():
        if len(items) >= 2:
            p0, p1, n_a = items[0]
            _, _, n_b = items[1]
            # Only place dihedral spline when faces meet at a non-coplanar angle
            if abs(float(np.dot(n_a, n_b))) < 0.98:
                mesh.add_dihedral_splines(p0, p1, n_a, n_b, count=2)


def _face_normal(pts: np.ndarray) -> np.ndarray:
    n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    return n / max(float(np.linalg.norm(n)), 1e-9)


def build_scheme_rhombica() -> SchemeOutput:
    """Scheme A: Twin Rhombic Dodecahedron Zonohedral Gateway (single 120-deg dihedral)."""
    raw_v, raw_f = _load_solid_np("rhombic-dodecahedron")
    # Standard RD in geometor has 4-valent vertices at (+-2,0,0),(0,+-2,0),(0,0,+-2) or scaled;
    # normalize so max |z| == 2.0
    max_z = float(np.max(np.abs(raw_v[:, 2])))
    unit_v = raw_v * (2.0 / max_z)

    # Rotate 45 deg around Z so vertical rhombi face X/Y cleanly, scale 1 unit = 0.88 m
    # Ground plane at z_unit = -1.0 -> crown at z_unit = +2.0 -> total height = 3 * 0.88 = 2.64 m
    ang = math.radians(45.0)
    rz = np.array([[math.cos(ang), -math.sin(ang), 0.0], [math.sin(ang), math.cos(ang), 0.0], [0.0, 0.0, 1.0]])
    s_unit = 0.88
    base_v = (unit_v @ rz.T) * s_unit
    base_v[:, 2] += 1.0 * s_unit  # Ground sits cleanly at z = 0

    mesh = MeshBundle(tris=[], edges=[])
    active_faces: list[tuple[np.ndarray, np.ndarray]] = []

    # Tile TWO adjacent cells along X (distance between centers in rotated frame = 2*sqrt(2)*s_unit)
    cell_dx = 2.0 * math.sqrt(2.0) * s_unit * 0.5  # Half-offset for twin shared vertical seam
    centers = (np.array([-cell_dx, 0.0, 0.0]), np.array([cell_dx, 0.0, 0.0]))

    for ci, offset in enumerate(centers):
        cv = base_v + offset
        for f_idx, f in enumerate(raw_f):
            pts = cv[list(f)]
            min_z = float(np.min(pts[:, 2]))
            mean_z = float(np.mean(pts[:, 2]))
            n = _face_normal(pts)

            # Omit bottom 4 underground pyramid faces (mean_z < 0.35 m)
            if mean_z < 0.35:
                continue

            # For vertical equatorial faces (|n_z| < 0.2), keep side flank walls & central shared arch,
            # open front/back walk-through portals so people stroll straight through both vaults!
            if abs(n[2]) < 0.25:
                # Clip bottom point below z = 0 to floor plane cleanly
                pts_clipped = pts.copy()
                pts_clipped[:, 2] = np.maximum(pts_clipped[:, 2], 0.0)
                # Leave front (-Y) and back (+Y) portals open for ADA walk-through
                if abs(n[1]) > 0.7:
                    continue
                # Omit duplicate shared inner wall on cell 1
                if ci == 1 and n[0] < -0.7:
                    continue
                mesh.add_vacuated_polygon(pts_clipped, frame_width_m=0.22, thickness_m=0.036)
                active_faces.append((pts_clipped, n))
            else:
                # Upper 4 sloping crown rhombi (45-deg vaulted timber crystal roof)
                if min_z >= 0.5:
                    mesh.add_vacuated_polygon(pts, frame_width_m=0.20, thickness_m=0.036)
                    active_faces.append((pts, n))

    _add_poly_edges_and_splines(mesh, active_faces)

    # Integrated non-invasive perimeter timber benches & ballast plinths along flanks
    ux = np.array([1.0, 0.0, 0.0])
    uy = np.array([0.0, 1.0, 0.0])
    uz = np.array([0.0, 0.0, 1.0])
    flank_x = cell_dx + math.sqrt(2.0) * s_unit * 0.72
    for sx in (-flank_x, flank_x):
        # Bench seat (450 mm high, 480 mm deep, 1.65 m long)
        mesh.add_box(np.array([sx, 0.0, 0.45]), ux, uy, uz, 0.48, 1.65, 0.04, "bench_top", "ply_edge")
        # Three slotted CNC bench supports + weighted ballast kick-plinth
        for by in (-0.65, 0.0, 0.65):
            mesh.add_box(np.array([sx, by, 0.215]), ux, uy, uz, 0.44, 0.036, 0.43, "birch_face", "ply_edge")
        mesh.add_box(np.array([sx, 0.0, 0.09]), ux, uy, uz, 0.36, 1.40, 0.16, "plinth_dark", "plinth_dark")

    # Central shared gathering bench spine between the twin vaults + continuous dark floor runner
    mesh.add_box(np.array([0.0, 0.0, 0.45]), ux, uy, uz, 0.52, 1.45, 0.04, "bench_top", "ply_edge")
    for by in (-0.55, 0.55):
        mesh.add_box(np.array([0.0, by, 0.215]), ux, uy, uz, 0.48, 0.036, 0.43, "birch_face", "ply_edge")
    mesh.add_box(np.array([0.0, 0.0, 0.04]), ux, uy, uz, 0.44, 1.75, 0.08, "plinth_dark", "plinth_dark")
    # Floor-level longitudinal sill shoes tying flank benches & vault feet cleanly
    for sx in (-flank_x, flank_x):
        mesh.add_box(np.array([sx, 0.0, 0.03]), ux, uy, uz, 0.56, 2.25, 0.06, "plinth_dark", "plinth_dark")

    _add_human_scale_figure(mesh, -2.35, -2.05, 0.0)

    # Kit engineering specification (checked by fabrica.tectonics)
    kit = KitDesign(
        slug="rhombica",
        title="Scheme A: RHOMBICA (Twin Rhombic Dodecahedron)",
        polyhedron_family="Rhombic Dodecahedron (Catalan / Space-Filling)",
        dihedral_angles_deg=(120.0,),
        footprint_m2=17.6,
        philomath_height_mm=2640.0,
        lima_height_mm=2880.0,
        ada_clear_width_mm=1680.0,
        min_headroom_mm=2240.0,
        sheet_count_nested=13,
        modules=(
            PrefabModule(
                name="Vacuated Rhombus Vault Half-Module",
                count=11,
                pack_w_mm=880.0,
                pack_l_mm=1760.0,
                pack_h_mm=72.0,
                parts=(
                    PanelPart("Rhombic Frame Half (2-ply)", 2, 880.0, 1760.0, 0.94),
                    PanelPart("120-deg Dihedral Spline Bracket", 4, 140.0, 220.0, 0.03, from_offcut=True),
                ),
                site_bolts=4,
            ),
            PrefabModule(
                name="Integrated Bench & Ballast Plinth",
                count=3,
                pack_w_mm=520.0,
                pack_l_mm=1650.0,
                pack_h_mm=450.0,
                parts=(
                    PanelPart("Bench Deck Slab", 1, 520.0, 1650.0, 0.85, from_offcut=True),
                    PanelPart("Slotted Bench Ribs & Plinth", 5, 440.0, 520.0, 0.22, from_offcut=True),
                ),
                site_bolts=4,
            ),
        ),
    )

    all_pts = np.vstack([np.vstack((t[0], t[1], t[2])) for t in mesh.tris])
    return SchemeOutput(
        kit=kit,
        report_us=evaluate_kit_constraints(kit, stock=US_PLY_3_4),
        report_lima=evaluate_kit_constraints(kit, stock=LIMA_PLY_18MM),
        mesh=mesh,
        bbox_min=all_pts.min(axis=0),
        bbox_max=all_pts.max(axis=0),
    )


def build_scheme_corpus_vacuum() -> SchemeOutput:
    """Scheme B: Golden Dodecahedral Corpora Vacua Pavilion (single 116.57-deg dihedral)."""
    raw_v, raw_f = _load_solid_np("dodecahedron")
    # Rotate face 0 to lie dead-flat on ground z = 0 (outward normal -> (0, 0, -1))
    f0_pts = raw_v[list(raw_f[0])]
    n0 = _face_normal(f0_pts)
    rot = _rotation_align(n0, np.array([0.0, 0.0, -1.0]))
    rv = raw_v @ rot.T

    # Compute current edge length and scale to exact a = 1.20 m (47.2 in. stave)
    e_len = float(np.linalg.norm(rv[raw_f[0][1]] - rv[raw_f[0][0]]))
    edge_m = 1.20
    sv = rv * (edge_m / e_len)
    sv[:, 2] -= float(np.min(sv[:, 2]))

    # Rotate around Z so a main lower portal faces cleanly forward (-Y)
    ang = math.radians(18.0)
    rz = np.array([[math.cos(ang), -math.sin(ang), 0.0], [math.sin(ang), math.cos(ang), 0.0], [0.0, 0.0, 1.0]])
    sv = sv @ rz.T

    mesh = MeshBundle(tris=[], edges=[])
    active_faces: list[tuple[np.ndarray, np.ndarray]] = []

    # Classify faces by z centroid: bottom pentagon, 5 lower-ring pentagons, 5 upper-ring, 1 top crown
    face_infos = []
    for f in raw_f:
        pts = sv[list(f)]
        face_infos.append((float(pts[:, 2].mean()), pts, _face_normal(pts)))
    face_infos.sort(key=lambda item: item[0])

    # Bottom pentagon: solid timber deck plinth ring on floor
    _, bot_pts, bot_n = face_infos[0]
    mesh.add_vacuated_polygon(bot_pts, frame_width_m=0.36, thickness_m=0.055, face_mat="plinth_dark", edge_mat="ply_edge")

    # 5 lower pentagons: open 2 opposing faces (front -Y and back +Y) as ADA walk-through portals!
    lower_faces = face_infos[1:6]
    # Pick the two lower faces with largest |n_y| as open walk-through thresholds
    lower_sorted_y = sorted(range(5), key=lambda idx: abs(lower_faces[idx][2][1]), reverse=True)
    open_indices = set(lower_sorted_y[:2])

    for i, (_, pts, n) in enumerate(lower_faces):
        if i in open_indices:
            # Keep only a slim header beam on top edge + base threshold flush with floor
            continue
        mesh.add_vacuated_polygon(pts, frame_width_m=0.22, thickness_m=0.036)
        active_faces.append((pts, n))

    # 5 upper sloping pentagons: full Leonardo Corpora Vacua golden lantern frames!
    for _, pts, n in face_infos[6:11]:
        mesh.add_vacuated_polygon(pts, frame_width_m=0.21, thickness_m=0.036)
        active_faces.append((pts, n))

    # Top crown pentagon: open skylight oculus ring
    _, top_pts, top_n = face_infos[11]
    mesh.add_vacuated_polygon(top_pts, frame_width_m=0.22, thickness_m=0.036)
    active_faces.append((top_pts, top_n))

    _add_poly_edges_and_splines(mesh, active_faces)

    # Flanking golden bench/exhibition wings anchoring the base & welcoming visitors
    ux = np.array([1.0, 0.0, 0.0])
    uy = np.array([0.0, 1.0, 0.0])
    uz = np.array([0.0, 0.0, 1.0])
    for sx in (-1.95, 1.95):
        mesh.add_box(np.array([sx, 0.0, 0.45]), ux, uy, uz, 0.56, 1.85, 0.04, "bench_top", "ply_edge")
        for by in (-0.70, 0.0, 0.70):
            mesh.add_box(np.array([sx, by, 0.215]), ux, uy, uz, 0.50, 0.036, 0.43, "birch_face", "ply_edge")
        # Angled civic timber heritage display backrest
        back_n = np.array([math.copysign(0.25, sx), 0.0, 0.97])
        back_n /= np.linalg.norm(back_n)
        back_u = np.cross(uy, back_n)
        mesh.add_box(
            np.array([sx + math.copysign(0.26, sx), 0.0, 0.88]),
            back_u,
            uy,
            back_n,
            0.036,
            1.65,
            0.78,
            "birch_face",
            "ply_edge",
        )

    _add_human_scale_figure(mesh, 1.25, -2.15, 0.0)

    kit = KitDesign(
        slug="corpus-vacuum",
        title="Scheme B: CORPUS VACUUM (Golden Dodecahedron)",
        polyhedron_family="Regular Dodecahedron {5,3} (Corpora Vacua)",
        dihedral_angles_deg=(116.57,),
        footprint_m2=16.8,
        philomath_height_mm=2672.0,
        lima_height_mm=2920.0,
        ada_clear_width_mm=1420.0,
        min_headroom_mm=2180.0,
        sheet_count_nested=14,
        modules=(
            PrefabModule(
                name="Stave-Built Pentagon Half-Ring",
                count=12,
                pack_w_mm=980.0,
                pack_l_mm=1940.0,
                pack_h_mm=72.0,
                parts=(
                    PanelPart("Tapered Golden Stave (2-ply)", 4, 220.0, 1200.0, 0.48),
                    PanelPart("116.57-deg Dihedral Spline", 4, 140.0, 220.0, 0.03, from_offcut=True),
                ),
                site_bolts=4,
            ),
            PrefabModule(
                name="Flanking Bench & Display Wing",
                count=2,
                pack_w_mm=820.0,
                pack_l_mm=1850.0,
                pack_h_mm=450.0,
                parts=(
                    PanelPart("Wing Bench & Display Slab", 2, 780.0, 1850.0, 1.25),
                    PanelPart("Slotted Bench Ribs", 4, 440.0, 500.0, 0.22, from_offcut=True),
                ),
                site_bolts=4,
            ),
        ),
    )

    all_pts = np.vstack([np.vstack((t[0], t[1], t[2])) for t in mesh.tris])
    return SchemeOutput(
        kit=kit,
        report_us=evaluate_kit_constraints(kit, stock=US_PLY_3_4),
        report_lima=evaluate_kit_constraints(kit, stock=LIMA_PLY_18MM),
        mesh=mesh,
        bbox_min=all_pts.min(axis=0),
        bbox_max=all_pts.max(axis=0),
    )


def build_scheme_kelvin_arch() -> SchemeOutput:
    """Scheme C: Twin Truncated Octahedron (Kelvin Cell — Hex Portals + Square Benches)."""
    raw_v, raw_f = _load_solid_np("truncated-octahedron")
    # Standard truncated octahedron already has axis-aligned squares on +-X, +-Y, +-Z!
    e_len = float(np.linalg.norm(raw_v[raw_f[0][1]] - raw_v[raw_f[0][0]]))
    edge_m = 0.92  # Height = 2*sqrt(2)*0.92 = 2.602 m (8 ft 6.4 in.)
    base_v = raw_v * (edge_m / e_len)
    base_v[:, 2] -= float(np.min(base_v[:, 2]))

    mesh = MeshBundle(tris=[], edges=[])
    active_faces: list[tuple[np.ndarray, np.ndarray]] = []

    # Space-filling offset between two cells touching square-to-square along X = 2*sqrt(2)*edge_m
    cell_span = 2.0 * math.sqrt(2.0) * edge_m
    centers = (np.array([-cell_span * 0.5, 0.0, 0.0]), np.array([cell_span * 0.5, 0.0, 0.0]))

    for ci, offset in enumerate(centers):
        cv = base_v + offset
        for f in raw_f:
            pts = cv[list(f)]
            n = _face_normal(pts)
            mean_z = float(pts[:, 2].mean())
            is_square = len(f) == 4

            if is_square:
                # Bottom square: timber floor/ballast plinth
                if n[2] < -0.8:
                    mesh.add_vacuated_polygon(
                        pts, frame_width_m=0.28, thickness_m=0.05, face_mat="plinth_dark", edge_mat="ply_edge"
                    )
                    continue
                # Front/back vertical squares open for clear sightlines & access
                if abs(n[1]) > 0.8:
                    continue
                # Shared center square between cell 0 and cell 1: build once as open portal frame
                if ci == 1 and n[0] < -0.8:
                    continue
                mesh.add_vacuated_polygon(pts, frame_width_m=0.18, thickness_m=0.036)
                active_faces.append((pts, n))
            else:
                # Hexagonal faces: open ONLY the front-facing (-Y) lower hexagons as walk-through portals!
                # Keep back (+Y) lower hexagons grounded directly onto the bottom square floor plinths!
                if mean_z < 1.2 and n[1] < -0.35:
                    continue
                mesh.add_vacuated_polygon(pts, frame_width_m=0.20, thickness_m=0.036)
                active_faces.append((pts, n))

    _add_poly_edges_and_splines(mesh, active_faces)

    # Programmatic square-module benches + vertical grounded landing piers tying squares to floor
    ux = np.array([1.0, 0.0, 0.0])
    uy = np.array([0.0, 1.0, 0.0])
    uz = np.array([0.0, 0.0, 1.0])
    for bx in (-cell_span * 0.92, 0.0, cell_span * 0.92):
        # Continuous dark timber shoe resting on floor under each structural square bay
        mesh.add_box(np.array([bx, 0.0, 0.04]), ux, uy, uz, 0.68, 1.38, 0.08, "plinth_dark", "plinth_dark")
        # Structural knee-wall columns linking the square portal frame down onto the floor shoe
        for by in (-0.48, 0.48):
            mesh.add_box(np.array([bx, by, 0.42]), ux, uy, uz, 0.14, 0.04, 0.84, "birch_face", "ply_edge")
        # Integrated bench deck spanning between the landing legs
        mesh.add_box(np.array([bx, 0.0, 0.45]), ux, uy, uz, 0.62, 1.18, 0.04, "bench_top", "ply_edge")
        for by in (-0.42, 0.42):
            mesh.add_box(np.array([bx, by, 0.215]), ux, uy, uz, 0.56, 0.036, 0.43, "birch_face", "ply_edge")

    _add_human_scale_figure(mesh, -2.55, -2.05, 0.0)

    kit = KitDesign(
        slug="kelvin-arch",
        title="Scheme C: KELVIN ARCH (Twin Truncated Octahedron)",
        polyhedron_family="Truncated Octahedron (Archimedean / Space-Filling)",
        dihedral_angles_deg=(109.47, 125.26),
        footprint_m2=18.4,
        philomath_height_mm=2602.0,
        lima_height_mm=2900.0,
        ada_clear_width_mm=1380.0,
        min_headroom_mm=2160.0,
        sheet_count_nested=15,
        modules=(
            PrefabModule(
                name="Hexagonal Portal C-Half Module",
                count=12,
                pack_w_mm=840.0,
                pack_l_mm=1840.0,
                pack_h_mm=72.0,
                parts=(
                    PanelPart("Vacuated Hex Half (2-ply)", 2, 840.0, 1840.0, 0.92),
                    PanelPart("109.47 / 125.26-deg Splines", 4, 140.0, 220.0, 0.03, from_offcut=True),
                ),
                site_bolts=4,
            ),
            PrefabModule(
                name="Square Portal & Bench Module",
                count=5,
                pack_w_mm=920.0,
                pack_l_mm=920.0,
                pack_h_mm=450.0,
                parts=(
                    PanelPart("Square Frame / Bench Slab", 2, 920.0, 920.0, 0.68),
                ),
                site_bolts=4,
            ),
        ),
    )

    all_pts = np.vstack([np.vstack((t[0], t[1], t[2])) for t in mesh.tris])
    return SchemeOutput(
        kit=kit,
        report_us=evaluate_kit_constraints(kit, stock=US_PLY_3_4),
        report_lima=evaluate_kit_constraints(kit, stock=LIMA_PLY_18MM),
        mesh=mesh,
        bbox_min=all_pts.min(axis=0),
        bbox_max=all_pts.max(axis=0),
    )


def export_mesh_obj(mesh: MeshBundle, obj_path: Path) -> tuple[Path, Path]:
    """Export a ``MeshBundle`` to Wavefront ``.obj`` and ``.mtl`` ready for IngeTrazo."""
    obj_path.parent.mkdir(parents=True, exist_ok=True)
    mtl_path = obj_path.with_suffix(".mtl")
    mtl_lines = [
        "# Fabrica Timber Tectonics 2026 Materials",
        "newmtl birch_face\nKd 0.87 0.74 0.56\nKa 0.20 0.17 0.13\nillum 2",
        "newmtl ply_edge\nKd 0.68 0.50 0.31\nKa 0.14 0.10 0.06\nillum 2",
        "newmtl walnut_spline\nKd 0.35 0.23 0.14\nKa 0.08 0.05 0.03\nillum 2",
        "newmtl bench_top\nKd 0.79 0.59 0.37\nKa 0.16 0.12 0.08\nillum 2",
        "newmtl plinth_dark\nKd 0.32 0.29 0.26\nKa 0.08 0.07 0.06\nillum 2",
        "newmtl human_sil\nKd 0.24 0.28 0.33\nKa 0.08 0.09 0.11\nillum 2",
    ]
    mtl_path.write_text("\n\n".join(mtl_lines) + "\n", encoding="utf-8")

    # Group by material and skip silhouette figures in CAD export
    verts: list[np.ndarray] = []
    by_mat: dict[str, list[tuple[int, int, int]]] = {}
    for p0, p1, p2, mat in mesh.tris:
        if mat == "human_sil":
            continue
        i0 = len(verts) + 1
        verts.extend((p0, p1, p2))
        by_mat.setdefault(mat, []).append((i0, i0 + 1, i0 + 2))

    lines = [f"mtllib {mtl_path.name}", f"o {obj_path.stem}"]
    for v in verts:
        lines.append(f"v {v[0]:.5f} {v[1]:.5f} {v[2]:.5f}")
    for mat, faces in by_mat.items():
        lines.append(f"usemtl {mat}")
        for a, b, c in faces:
            lines.append(f"f {a} {b} {c}")
    obj_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return obj_path, mtl_path


def build_all_schemes() -> list[SchemeOutput]:
    """Build and evaluate all three polyhedral Timber Tectonics 2026 schemes."""
    return [
        build_scheme_rhombica(),
        build_scheme_corpus_vacuum(),
        build_scheme_kelvin_arch(),
    ]
