"""Site-agnostic Hybrid C + B + D Botanical Tree Engine for ``phiarchitect.fabrica``.

Distills Mount Angel's isotropic ``R = 1, H = HR`` multi-resolution botanical pipeline
into a pure SI-metre, site-independent module supporting:

* **Approach B (``tree_b_*``)**: Strict 2-manifold (``unpaired == 0``) architectural
  contour-wafer maquettes for native CAD (``.igz`` and ``.obj``), scaled sheets, and
  WebGL2 Ghost mode.
* **Approach C (``tree_c_*``)**: Lightweight 3D fluted trunks, branching limbs, and
  cupped/arched 4-triangle sprig cards sampling a procedural alpha-dilated foliage
  atlas for GPU-instanced WebGL2 rendering with perforated dappled shadows.
* **Approach D (``tree_d_*``)**: Deep multi-level branch skeletons and dense foliage
  cards for Blender Cycles hero swaps from the same ``trees_meta.json`` manifest.
* **Fast Site Population**: Pure-NumPy 1 m LiDAR Canopy Height Model
  (``CHM = DSM - DTM``) peak detection and parametric hedge/windbreak/orchard helpers.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "COASTAL_OREGON_SPECIES",
    "SPECIES_CATALOG",
    "WILLAMETTE_VALLEY_SPECIES",
    "SpeciesProfile",
    "TreeMeshData",
    "TreeSpec",
    "build_approach_b_maquette",
    "build_approach_c_sprigs",
    "build_approach_d_hero",
    "detect_trees_from_chm",
    "generate_coastal_foliage_atlas",
    "tree_instance_transform",
]

# ---------------------------------------------------------------------------
# Species Profiles & Atlas Layout
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SpeciesProfile:
    """Botanical and geometric parameters for one canonical isotropic tree species.

    Every prototype is authored at canonical crown radius ``R = 1.0`` and total
    height ``H = canonical_hr`` so instance scaling ``(r_m, r_m * jitter, h_m / HR)``
    keeps ``sz / sx ~= 1.0`` without stretching trunks, limbs, or foliage cards.

    Attributes:
        slug: Stable machine identifier (e.g. ``"sitka_spruce"``).
        common_name: Human-readable common name.
        botanical_name: Latin binomial name.
        region: Regional palette tag (``"coastal_oregon"`` or ``"willamette_valley"``).
        habit: Silhouette archetype (``"conifer_spire"``, ``"conifer_drooping"``,
            ``"conifer_gnarled"``, ``"conifer_tiered"``, ``"broadleaf_dome"``,
            ``"shrub_clump"``).
        canonical_hr: Canonical height-to-crown-radius ratio ``H / R``.
        bark_rgb: Base bark RGB color tuple in ``0..1``.
        foliage_rgb: Primary foliage RGB color tuple in ``0..1``.
        maquette_rgb: Approach B frosted contour-wafer RGB tuple in ``0..1``.
        atlas_uv: Atlas tile UV bounds ``(u0, v0, u1, v1)`` inside the regional atlas.
    """

    slug: str
    common_name: str
    botanical_name: str
    region: str
    habit: str
    canonical_hr: float
    bark_rgb: tuple[float, float, float]
    foliage_rgb: tuple[float, float, float]
    maquette_rgb: tuple[float, float, float]
    atlas_uv: tuple[float, float, float, float]


# 3 cols x 2 rows Coastal Oregon atlas (6 tiles -> clean 1024x682 or 1536x1024 WebP/PNG)
# Plus 2x2 Willamette Valley compatibility layout.
SPECIES_CATALOG: dict[str, SpeciesProfile] = {
    # --- Pacific Northwest Coastal Oregon Pack ---
    "sitka_spruce": SpeciesProfile(
        slug="sitka_spruce",
        common_name="Sitka Spruce",
        botanical_name="Picea sitchensis",
        region="coastal_oregon",
        habit="conifer_spire",
        canonical_hr=3.60,
        bark_rgb=(0.30, 0.24, 0.22),
        foliage_rgb=(0.14, 0.30, 0.22),
        maquette_rgb=(0.74, 0.84, 0.80),
        atlas_uv=(0.0, 0.5, 1.0 / 3.0, 1.0),
    ),
    "western_hemlock": SpeciesProfile(
        slug="western_hemlock",
        common_name="Western Hemlock",
        botanical_name="Tsuga heterophylla",
        region="coastal_oregon",
        habit="conifer_drooping",
        canonical_hr=3.35,
        bark_rgb=(0.34, 0.24, 0.19),
        foliage_rgb=(0.18, 0.35, 0.21),
        maquette_rgb=(0.78, 0.86, 0.79),
        atlas_uv=(1.0 / 3.0, 0.5, 2.0 / 3.0, 1.0),
    ),
    "western_redcedar": SpeciesProfile(
        slug="western_redcedar",
        common_name="Western Redcedar",
        botanical_name="Thuja plicata",
        region="coastal_oregon",
        habit="conifer_drooping",
        canonical_hr=3.45,
        bark_rgb=(0.40, 0.24, 0.17),
        foliage_rgb=(0.16, 0.34, 0.18),
        maquette_rgb=(0.76, 0.85, 0.77),
        atlas_uv=(1.0 / 3.0, 0.5, 2.0 / 3.0, 1.0),
    ),
    "shore_pine": SpeciesProfile(
        slug="shore_pine",
        common_name="Shore Pine",
        botanical_name="Pinus contorta var. contorta",
        region="coastal_oregon",
        habit="conifer_gnarled",
        canonical_hr=2.25,
        bark_rgb=(0.28, 0.22, 0.18),
        foliage_rgb=(0.20, 0.36, 0.20),
        maquette_rgb=(0.80, 0.86, 0.76),
        atlas_uv=(2.0 / 3.0, 0.5, 1.0, 1.0),
    ),
    "red_alder": SpeciesProfile(
        slug="red_alder",
        common_name="Red Alder",
        botanical_name="Alnus rubra",
        region="coastal_oregon",
        habit="broadleaf_dome",
        canonical_hr=2.55,
        bark_rgb=(0.56, 0.54, 0.50),
        foliage_rgb=(0.28, 0.46, 0.22),
        maquette_rgb=(0.84, 0.88, 0.78),
        atlas_uv=(0.0, 0.0, 1.0 / 3.0, 0.5),
    ),
    "pacific_rhododendron": SpeciesProfile(
        slug="pacific_rhododendron",
        common_name="Pacific Rhododendron",
        botanical_name="Rhododendron macrophyllum",
        region="coastal_oregon",
        habit="shrub_clump",
        canonical_hr=1.35,
        bark_rgb=(0.32, 0.25, 0.20),
        foliage_rgb=(0.17, 0.36, 0.19),
        maquette_rgb=(0.86, 0.78, 0.84),
        atlas_uv=(1.0 / 3.0, 0.0, 2.0 / 3.0, 0.5),
    ),
    "california_laurel": SpeciesProfile(
        slug="california_laurel",
        common_name="California Laurel (Oregon Myrtle)",
        botanical_name="Umbellularia californica",
        region="coastal_oregon",
        habit="broadleaf_dome",
        canonical_hr=2.10,
        bark_rgb=(0.38, 0.34, 0.28),
        foliage_rgb=(0.18, 0.38, 0.17),
        maquette_rgb=(0.78, 0.86, 0.75),
        atlas_uv=(2.0 / 3.0, 0.0, 1.0, 0.5),
    ),
    "fruit_orchard": SpeciesProfile(
        slug="fruit_orchard",
        common_name="Coastal Fruit Tree",
        botanical_name="Malus / Prunus spp.",
        region="coastal_oregon",
        habit="broadleaf_dome",
        canonical_hr=1.80,
        bark_rgb=(0.35, 0.26, 0.20),
        foliage_rgb=(0.30, 0.48, 0.24),
        maquette_rgb=(0.88, 0.86, 0.76),
        atlas_uv=(2.0 / 3.0, 0.0, 1.0, 0.5),
    ),
    # --- Willamette Valley / Civic Pack ---
    "giant_sequoia": SpeciesProfile(
        slug="giant_sequoia",
        common_name="Giant Sequoia",
        botanical_name="Sequoiadendron giganteum",
        region="willamette_valley",
        habit="conifer_spire",
        canonical_hr=4.25,
        bark_rgb=(0.44, 0.23, 0.16),
        foliage_rgb=(0.15, 0.32, 0.20),
        maquette_rgb=(0.76, 0.84, 0.78),
        atlas_uv=(0.0, 0.5, 1.0 / 3.0, 1.0),
    ),
    "cedar_lebanon": SpeciesProfile(
        slug="cedar_lebanon",
        common_name="Cedar of Lebanon",
        botanical_name="Cedrus libani",
        region="willamette_valley",
        habit="conifer_tiered",
        canonical_hr=2.65,
        bark_rgb=(0.32, 0.27, 0.24),
        foliage_rgb=(0.20, 0.34, 0.28),
        maquette_rgb=(0.76, 0.84, 0.84),
        atlas_uv=(1.0 / 3.0, 0.5, 2.0 / 3.0, 1.0),
    ),
    "copper_beech": SpeciesProfile(
        slug="copper_beech",
        common_name="Copper Beech",
        botanical_name="Fagus sylvatica 'Purpurea'",
        region="willamette_valley",
        habit="broadleaf_dome",
        canonical_hr=2.60,
        bark_rgb=(0.46, 0.44, 0.42),
        foliage_rgb=(0.38, 0.18, 0.19),
        maquette_rgb=(0.86, 0.78, 0.78),
        atlas_uv=(0.0, 0.0, 1.0 / 3.0, 0.5),
    ),
    "oregon_white_oak": SpeciesProfile(
        slug="oregon_white_oak",
        common_name="Oregon White Oak",
        botanical_name="Quercus garryana",
        region="willamette_valley",
        habit="broadleaf_dome",
        canonical_hr=2.70,
        bark_rgb=(0.42, 0.39, 0.35),
        foliage_rgb=(0.26, 0.40, 0.21),
        maquette_rgb=(0.82, 0.86, 0.78),
        atlas_uv=(2.0 / 3.0, 0.0, 1.0, 0.5),
    ),
}

COASTAL_OREGON_SPECIES: tuple[str, ...] = (
    "sitka_spruce",
    "western_hemlock",
    "western_redcedar",
    "shore_pine",
    "red_alder",
    "pacific_rhododendron",
    "california_laurel",
    "fruit_orchard",
)

WILLAMETTE_VALLEY_SPECIES: tuple[str, ...] = (
    "giant_sequoia",
    "cedar_lebanon",
    "copper_beech",
    "oregon_white_oak",
)

# ---------------------------------------------------------------------------
# Tree Placement Specification & Deterministic Transform
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TreeSpec:
    """Metric specification for one tree or shrub specimen on a site.

    Attributes:
        tree_id: Stable specimen identifier (e.g. ``"specimen-01"``, ``"lidar-042"``).
        x_m: Local site datum Easting in SI metres.
        y_m: Local site datum Northing in SI metres.
        height_m: Total specimen height from root collar to apex in SI metres.
        crown_radius_m: Mean crown radius in SI metres.
        species: Species slug key present in :data:`SPECIES_CATALOG`.
        status: Planning status (``"existing"``, ``"prune"``, ``"target_remove"``, ``"proposed"``).
        lean_deg: Optional trunk lean tilt in degrees from vertical.
        lean_az_deg: Optional lean/felling azimuth in degrees CW from North (``0=+Y``, ``90=+X``).
        zone: Optional site or landscape zone label (e.g. ``"Zone 0"`` through ``"Zone 5"``).
        site_id: Optional site or sector slug (e.g. ``"campus-quad"``).
        source: Provenance tag (``"survey"``, ``"lidar_chm"``, ``"aerial"``, ``"design"``).
        note: Human-readable field or design note.
    """

    tree_id: str
    x_m: float
    y_m: float
    height_m: float
    crown_radius_m: float
    species: str = "sitka_spruce"
    status: str = "existing"
    lean_deg: float = 0.0
    lean_az_deg: float | None = None
    zone: str = ""
    site_id: str = ""
    source: str = "survey"
    note: str = ""

    def to_dict(self, ground_z_m: float = 0.0) -> dict[str, object]:
        """Serialize the specimen with resolved ground elevation to JSON-safe dict.

        Args:
            ground_z_m: Ground elevation in SI metres at ``(x_m, y_m)``.

        Returns:
            Dictionary suitable for ``trees_meta.json`` and ``group.ext["fabrica_trees"]``.
        """
        return {
            "tree_id": self.tree_id,
            "x_m": round(self.x_m, 3),
            "y_m": round(self.y_m, 3),
            "z_m": round(ground_z_m, 3),
            "height_m": round(self.height_m, 3),
            "crown_radius_m": round(self.crown_radius_m, 3),
            "species": self.species,
            "status": self.status,
            "lean_deg": round(self.lean_deg, 2),
            "lean_az_deg": round(self.lean_az_deg, 1) if self.lean_az_deg is not None else None,
            "zone": self.zone,
            "site_id": self.site_id,
            "source": self.source,
            "note": self.note,
        }


def _hash_seed(x_m: float, y_m: float) -> float:
    """Deterministic pseudo-random phase in ``[0, 2*pi)`` from coordinates."""
    h = math.sin(x_m * 12.9898 + y_m * 78.233) * 43758.5453
    return (h - math.floor(h)) * math.tau


def tree_instance_transform(
    spec: TreeSpec,
    ground_z_fn: Callable[[float, float], float] | None = None,
) -> tuple[float, float, float, float, float, float, float]:
    """Compute isotropic instance transform ``(tx, ty, tz, rot_rad, sx, sy, sz)``.

    Args:
        spec: Specimen specification.
        ground_z_fn: Optional callback returning ground Z (metres) for ``(x_m, y_m)``.

    Returns:
        7-tuple ``(tx_m, ty_m, tz_m, rot_rad, sx, sy, sz)`` ready for GPU instancing
        or IngeTrazo ``Group.xform``.
    """
    profile = SPECIES_CATALOG.get(spec.species, SPECIES_CATALOG["sitka_spruce"])
    sd = _hash_seed(spec.x_m, spec.y_m)
    tz_m = float(ground_z_fn(spec.x_m, spec.y_m)) if ground_z_fn is not None else 0.0
    rx = max(0.35, float(spec.crown_radius_m))
    ry = rx * (0.94 + 0.12 * math.sin(3.1 * sd))
    sz = max(0.35, float(spec.height_m)) / profile.canonical_hr
    return (float(spec.x_m), float(spec.y_m), tz_m, sd, rx, ry, sz)


# ---------------------------------------------------------------------------
# Pure-Python Mesh Container + Watertightness Gate
# ---------------------------------------------------------------------------


@dataclass
class TreeMeshData:
    """Flat triangle, normal, RGBA color, UV, material-slot, and ink-edge container."""

    pos: list[float] = field(default_factory=list)
    nrm: list[float] = field(default_factory=list)
    col: list[float] = field(default_factory=list)
    uv: list[float] = field(default_factory=list)
    mat_ids: list[int] = field(default_factory=list)  # 0=bark, 1=wafer/foliage, 2=alpha_card
    edge_pos: list[float] = field(default_factory=list)

    def add_tri(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        color_rgba: tuple[float, float, float, float],
        *,
        n0: tuple[float, float, float] | None = None,
        n1: tuple[float, float, float] | None = None,
        n2: tuple[float, float, float] | None = None,
        uv0: tuple[float, float] = (0.0, 0.0),
        uv1: tuple[float, float] = (0.0, 0.0),
        uv2: tuple[float, float] = (0.0, 0.0),
        mat_id: int = 0,
    ) -> None:
        """Append one triangle with explicit or auto-computed outward face normal."""
        if n0 is None or n1 is None or n2 is None:
            ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            fn = (nx / ln, ny / ln, nz / ln) if ln > 1e-12 else (0.0, 0.0, 1.0)
            n0 = n0 or fn
            n1 = n1 or fn
            n2 = n2 or fn
        for p, n, u in ((p0, n0, uv0), (p1, n1, uv1), (p2, n2, uv2)):
            self.pos.extend(p)
            self.nrm.extend(n)
            self.col.extend(color_rgba)
            self.uv.extend(u)
        self.mat_ids.append(mat_id)

    def add_edge(self, p0: tuple[float, float, float], p1: tuple[float, float, float]) -> None:
        """Append one architectural ink contour edge segment."""
        self.edge_pos.extend(p0)
        self.edge_pos.extend(p1)

    @property
    def tri_count(self) -> int:
        """Return the number of triangles in the prototype."""
        return len(self.pos) // 9

    def unpaired_edge_count(self, tol: int = 5) -> int:
        """Verify 2-manifold closed-solid topology via directed half-edge pairing.

        Args:
            tol: Decimal precision digits for vertex coordinate quantization.

        Returns:
            Number of unpaired directed half-edges (``0`` means strictly watertight).
        """
        counts: dict[tuple[tuple[float, float, float], tuple[float, float, float]], int] = {}
        n_tris = self.tri_count
        p = self.pos
        for i in range(n_tris):
            b = i * 9
            v0 = (round(p[b], tol), round(p[b + 1], tol), round(p[b + 2], tol))
            v1 = (round(p[b + 3], tol), round(p[b + 4], tol), round(p[b + 5], tol))
            v2 = (round(p[b + 6], tol), round(p[b + 7], tol), round(p[b + 8], tol))
            for a, c in ((v0, v1), (v1, v2), (v2, v0)):
                if a == c:
                    continue
                counts[(a, c)] = counts.get((a, c), 0) + 1
        unpaired = 0
        for (a, c), cnt in counts.items():
            rev = counts.get((c, a), 0)
            if cnt != rev:
                unpaired += abs(cnt - rev)
        return unpaired

    def to_web_component_dict(self, *, include_uv: bool = False) -> dict[str, object]:
        """Serialize prototype buffers to compact rounded JSON arrays for WebGL2."""
        out: dict[str, object] = {
            "opaque_pos": [round(v, 4) for v in self.pos],
            "opaque_nrm": [round(v, 3) for v in self.nrm],
            "opaque_col": [round(v, 3) for v in self.col],
            "edge_pos": [round(v, 4) for v in self.edge_pos],
            "tri_count": self.tri_count,
        }
        if include_uv:
            out["opaque_uv"] = [round(v, 4) for v in self.uv]
        return out


# ---------------------------------------------------------------------------
# Vector & Closed-Solid Geometry Primitives
# ---------------------------------------------------------------------------


def _v_sub(
    a: tuple[float, float, float], b: tuple[float, float, float]
) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_add(
    a: tuple[float, float, float], b: tuple[float, float, float]
) -> tuple[float, float, float]:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _v_scale(a: tuple[float, float, float], s: float) -> tuple[float, float, float]:
    return (a[0] * s, a[1] * s, a[2] * s)


def _v_cross(
    a: tuple[float, float, float], b: tuple[float, float, float]
) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_norm(a: tuple[float, float, float]) -> tuple[float, float, float]:
    ln = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / ln, a[1] / ln, a[2] / ln) if ln > 1e-12 else (0.0, 0.0, 1.0)


def _add_closed_branch(
    mesh: TreeMeshData,
    pts: list[tuple[float, float, float]],
    radii: list[float],
    bark_rgb: tuple[float, float, float],
    *,
    sides: int = 7,
    flute_base: float = 0.0,
) -> None:
    """Emit a strictly watertight (unpaired == 0) tapered tubular branch sweep."""
    n_seg = len(pts)
    if n_seg < 2:
        return
    rings: list[list[tuple[float, float, float]]] = []
    ring_nrms: list[list[tuple[float, float, float]]] = []

    # Parallel-transport initial frame
    t0 = _v_norm(_v_sub(pts[1], pts[0]))
    ref = (1.0, 0.0, 0.0) if abs(t0[0]) < 0.85 else (0.0, 1.0, 0.0)
    u_vec = _v_norm(_v_cross(t0, ref))
    v_vec = _v_norm(_v_cross(t0, u_vec))

    for idx, (pt, rad) in enumerate(zip(pts, radii, strict=True)):
        if idx == 0:
            tang = _v_norm(_v_sub(pts[1], pts[0]))
        elif idx == n_seg - 1:
            tang = _v_norm(_v_sub(pts[-1], pts[-2]))
        else:
            tang = _v_norm(_v_sub(pts[idx + 1], pts[idx - 1]))
        # Re-orthogonalize u, v against tang
        u_vec = _v_norm(_v_cross(v_vec, tang))
        v_vec = _v_norm(_v_cross(tang, u_vec))

        ring: list[tuple[float, float, float]] = []
        nrms: list[tuple[float, float, float]] = []
        flute_w = flute_base * max(0.0, 1.0 - idx / max(1, n_seg - 1) * 3.0)
        for s in range(sides):
            ang = math.tau * s / sides
            ca, sa = math.cos(ang), math.sin(ang)
            r_eff = rad * (1.0 + flute_w * math.cos(5.0 * ang))
            n_dir = _v_norm(_v_add(_v_scale(u_vec, ca), _v_scale(v_vec, sa)))
            ring.append(_v_add(pt, _v_scale(n_dir, r_eff)))
            nrms.append(n_dir)
        rings.append(ring)
        ring_nrms.append(nrms)

    # Side quads (CCW outward)
    for i in range(n_seg - 1):
        shade = 0.86 + 0.22 * (i / max(1, n_seg - 1))
        col = (
            min(1.0, bark_rgb[0] * shade),
            min(1.0, bark_rgb[1] * shade),
            min(1.0, bark_rgb[2] * shade),
            1.0,
        )
        r0, r1 = rings[i], rings[i + 1]
        n0, n1 = ring_nrms[i], ring_nrms[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            mesh.add_tri(r0[s], r0[sn], r1[sn], col, n0=n0[s], n1=n0[sn], n2=n1[sn], mat_id=0)
            mesh.add_tri(r0[s], r1[sn], r1[s], col, n0=n0[s], n1=n1[sn], n2=n1[s], mat_id=0)

    # Bottom cap (reversed winding -> outward normal -t0)
    bot_c = pts[0]
    bot_n = _v_scale(_v_norm(_v_sub(pts[1], pts[0])), -1.0)
    bot_col = (bark_rgb[0] * 0.78, bark_rgb[1] * 0.78, bark_rgb[2] * 0.78, 1.0)
    for s in range(sides):
        sn = (s + 1) % sides
        mesh.add_tri(
            bot_c, rings[0][sn], rings[0][s], bot_col, n0=bot_n, n1=bot_n, n2=bot_n, mat_id=0
        )

    # Top cap (outward normal +t_end)
    top_c = pts[-1]
    top_n = _v_norm(_v_sub(pts[-1], pts[-2]))
    top_col = (
        min(1.0, bark_rgb[0] * 1.06),
        min(1.0, bark_rgb[1] * 1.06),
        min(1.0, bark_rgb[2] * 1.06),
        1.0,
    )
    for s in range(sides):
        sn = (s + 1) % sides
        mesh.add_tri(
            top_c, rings[-1][s], rings[-1][sn], top_col, n0=top_n, n1=top_n, n2=top_n, mat_id=0
        )


def _add_contour_wafer(
    mesh: TreeMeshData,
    cx: float,
    cy: float,
    z_bot: float,
    z_top: float,
    radius: float,
    wobble: float,
    phase: float,
    color_rgba: tuple[float, float, float, float],
    *,
    sides: int = 18,
) -> None:
    """Emit one strictly watertight architectural contour wafer with top rim ink edges."""
    bot_ring: list[tuple[float, float, float]] = []
    top_ring: list[tuple[float, float, float]] = []
    for s in range(sides):
        ang = math.tau * s / sides
        r_mod = radius * (
            1.0
            + wobble
            * (0.62 * math.sin(2.0 * ang + phase) + 0.38 * math.cos(3.0 * ang - 1.4 * phase))
        )
        px = cx + r_mod * math.cos(ang)
        py = cy + r_mod * math.sin(ang)
        bot_ring.append((px, py, z_bot))
        top_ring.append((px, py, z_top))

    bot_c = (cx, cy, z_bot)
    top_c = (cx, cy, z_top)
    for s in range(sides):
        sn = (s + 1) % sides
        mesh.add_tri(bot_ring[s], bot_ring[sn], top_ring[sn], color_rgba, mat_id=1)
        mesh.add_tri(bot_ring[s], top_ring[sn], top_ring[s], color_rgba, mat_id=1)
        mesh.add_tri(
            bot_c,
            bot_ring[sn],
            bot_ring[s],
            color_rgba,
            n0=(0, 0, -1),
            n1=(0, 0, -1),
            n2=(0, 0, -1),
            mat_id=1,
        )
        mesh.add_tri(
            top_c,
            top_ring[s],
            top_ring[sn],
            color_rgba,
            n0=(0, 0, 1),
            n1=(0, 0, 1),
            n2=(0, 0, 1),
            mat_id=1,
        )
        mesh.add_edge(top_ring[s], top_ring[sn])


def _add_arched_foliage_card(
    mesh: TreeMeshData,
    origin: tuple[float, float, float],
    axis_dir: tuple[float, float, float],
    width: float,
    length: float,
    arch: float,
    cup: float,
    crown_center: tuple[float, float, float],
    uv_rect: tuple[float, float, float, float],
    tint_rgb: tuple[float, float, float],
    *,
    flip_u: bool = False,
) -> None:
    """Emit one cupped & arched 4-triangle sprig card with outward-blended crown normals."""
    fwd = _v_norm(axis_dir)
    up_ref = (0.0, 0.0, 1.0) if abs(fwd[2]) < 0.92 else (1.0, 0.0, 0.0)
    right = _v_norm(_v_cross(fwd, up_ref))
    up = _v_norm(_v_cross(right, fwd))

    hw = width * 0.5
    p_bl = _v_add(origin, _v_scale(right, -hw))
    p_br = _v_add(origin, _v_scale(right, hw))
    mid_c = _v_add(_v_add(origin, _v_scale(fwd, length * 0.52)), _v_scale(up, arch))
    p_ml = _v_add(_v_add(mid_c, _v_scale(right, -hw * 1.05)), _v_scale(up, -cup))
    p_mr = _v_add(_v_add(mid_c, _v_scale(right, hw * 1.05)), _v_scale(up, -cup))
    tip_c = _v_add(_v_add(origin, _v_scale(fwd, length)), _v_scale(up, arch * 0.25))
    p_tl = _v_add(_v_add(tip_c, _v_scale(right, -hw * 0.72)), _v_scale(up, -cup * 0.6))
    p_tr = _v_add(_v_add(tip_c, _v_scale(right, hw * 0.72)), _v_scale(up, -cup * 0.6))

    # Outward-blended spherical crown normal + subtle interior AO
    out_n = _v_norm(_v_sub(mid_c, crown_center))
    blended_n = _v_norm((out_n[0] * 0.78, out_n[1] * 0.78, out_n[2] * 0.78 + 0.22))
    ao = max(0.74, min(1.12, 0.88 + 0.14 * max(0.0, out_n[2])))
    col = (
        min(1.0, tint_rgb[0] * ao),
        min(1.0, tint_rgb[1] * ao),
        min(1.0, tint_rgb[2] * ao),
        1.0,
    )

    u0, v0, u1, v1 = uv_rect
    # Keep tiny inset so bilinear filtering never bleeds across atlas tiles
    pad_u = (u1 - u0) * 0.015
    pad_v = (v1 - v0) * 0.015
    ua, ub = (u1 - pad_u, u0 + pad_u) if flip_u else (u0 + pad_u, u1 - pad_u)
    va, vm, vb = v0 + pad_v, 0.5 * (v0 + v1), v1 - pad_v

    mesh.add_tri(
        p_bl,
        p_br,
        p_mr,
        col,
        n0=blended_n,
        n1=blended_n,
        n2=blended_n,
        uv0=(ua, va),
        uv1=(ub, va),
        uv2=(ub, vm),
        mat_id=2,
    )
    mesh.add_tri(
        p_bl,
        p_mr,
        p_ml,
        col,
        n0=blended_n,
        n1=blended_n,
        n2=blended_n,
        uv0=(ua, va),
        uv1=(ub, vm),
        uv2=(ua, vm),
        mat_id=2,
    )
    mesh.add_tri(
        p_ml,
        p_mr,
        p_tr,
        col,
        n0=blended_n,
        n1=blended_n,
        n2=blended_n,
        uv0=(ua, vm),
        uv1=(ub, vm),
        uv2=(ub, vb),
        mat_id=2,
    )
    mesh.add_tri(
        p_ml,
        p_tr,
        p_tl,
        col,
        n0=blended_n,
        n1=blended_n,
        n2=blended_n,
        uv0=(ua, vm),
        uv1=(ub, vb),
        uv2=(ua, vb),
        mat_id=2,
    )


# ---------------------------------------------------------------------------
# Hybrid C + B + D Prototype Builders
# ---------------------------------------------------------------------------


def build_approach_b_maquette(species: str) -> TreeMeshData:
    """Build a strictly watertight (unpaired == 0) Approach B contour-wafer maquette.

    Args:
        species: Species slug in :data:`SPECIES_CATALOG`.

    Returns:
        :class:`TreeMeshData` containing closed trunk, limbs, and contour wafers.
    """
    prof = SPECIES_CATALOG.get(species, SPECIES_CATALOG["sitka_spruce"])
    H = prof.canonical_hr
    mesh = TreeMeshData()
    wafer_col = (*prof.maquette_rgb, 1.0)
    trunk_rgb = (0.36, 0.25, 0.17)

    if prof.habit in ("conifer_spire", "conifer_drooping"):
        trunk_pts = [
            (0.0, 0.0, -0.08),
            (0.0, 0.0, H * 0.28),
            (0.0, 0.0, H * 0.62),
            (0.0, 0.0, H * 0.94),
        ]
        trunk_r = [0.16, 0.12, 0.075, 0.025]
        _add_closed_branch(mesh, trunk_pts, trunk_r, trunk_rgb, sides=10, flute_base=0.14)
        n_wafers = 12
        for i in range(n_wafers):
            t = i / (n_wafers - 1)
            z_mid = H * (0.20 + 0.78 * t)
            rad = max(0.14, (1.0 - t * 0.88) ** 0.85 * (1.04 - 0.06 * (i % 2)))
            thick = H * 0.026
            _add_contour_wafer(
                mesh,
                0.0,
                0.0,
                z_mid - thick * 0.5,
                z_mid + thick * 0.5,
                rad,
                0.09,
                i * 1.15,
                wafer_col,
            )
    elif prof.habit == "conifer_tiered":
        _add_closed_branch(
            mesh,
            [
                (0.0, 0.0, -0.08),
                (0.02, -0.01, H * 0.35),
                (-0.01, 0.02, H * 0.72),
                (0.0, 0.0, H * 0.93),
            ],
            [0.18, 0.14, 0.09, 0.04],
            trunk_rgb,
            sides=10,
        )
        for i in range(9):
            t = i / 8.0
            z_mid = H * (0.32 + 0.66 * t)
            ang = i * 2.39996
            off = 0.20 * (1.0 - t * 0.5)
            rad = max(0.28, (0.95 - 0.55 * t**1.3))
            _add_contour_wafer(
                mesh,
                off * math.cos(ang),
                off * math.sin(ang),
                z_mid - H * 0.018,
                z_mid + H * 0.018,
                rad,
                0.11,
                ang,
                wafer_col,
            )
    elif prof.habit == "conifer_gnarled":
        _add_closed_branch(
            mesh,
            [
                (0.0, 0.0, -0.08),
                (0.08, -0.05, H * 0.30),
                (-0.06, 0.08, H * 0.62),
                (0.04, 0.05, H * 0.88),
            ],
            [0.16, 0.13, 0.09, 0.04],
            trunk_rgb,
            sides=9,
        )
        for i in range(8):
            t = i / 7.0
            z_mid = H * (0.36 + 0.61 * t)
            ang = i * 2.1 + 0.4
            off = 0.24 * math.sin(t * math.pi)
            rad = max(0.26, math.sin(max(0.18, t) * math.pi * 0.85) * 0.96)
            _add_contour_wafer(
                mesh,
                off * math.cos(ang),
                off * math.sin(ang),
                z_mid - H * 0.020,
                z_mid + H * 0.020,
                rad,
                0.14,
                ang,
                wafer_col,
            )
    elif prof.habit == "shrub_clump":
        # Multi-stem understory shrub (Pacific Rhododendron)
        for k in range(4):
            ang = k * math.tau / 4.0 + 0.35
            _add_closed_branch(
                mesh,
                [
                    (0.0, 0.0, -0.05),
                    (0.28 * math.cos(ang), 0.28 * math.sin(ang), H * 0.48),
                    (0.48 * math.cos(ang), 0.48 * math.sin(ang), H * 0.78),
                ],
                [0.08, 0.06, 0.035],
                trunk_rgb,
                sides=7,
            )
        for i in range(6):
            t = i / 5.0
            z_mid = H * (0.22 + 0.74 * t)
            rad = max(0.32, math.sin((0.18 + 0.78 * t) * math.pi) * 1.02)
            _add_contour_wafer(
                mesh, 0.0, 0.0, z_mid - H * 0.032, z_mid + H * 0.032, rad, 0.13, i * 1.4, wafer_col
            )
    else:
        # Broadleaf dome (Red Alder, Fruit Orchard, Oak, Beech)
        _add_closed_branch(
            mesh,
            [(0.0, 0.0, -0.08), (0.02, 0.0, H * 0.34), (0.0, 0.02, H * 0.62)],
            [0.16, 0.13, 0.09],
            trunk_rgb,
            sides=10,
        )
        for k in range(3):
            ang = k * math.tau / 3.0 + 0.25
            _add_closed_branch(
                mesh,
                [(0.0, 0.0, H * 0.42), (0.32 * math.cos(ang), 0.32 * math.sin(ang), H * 0.68)],
                [0.075, 0.04],
                trunk_rgb,
                sides=6,
            )
        for i in range(9):
            t = i / 8.0
            z_mid = H * (0.34 + 0.64 * t)
            rad = max(0.24, math.sin((0.15 + 0.80 * t) * math.pi) * 1.02)
            _add_contour_wafer(
                mesh, 0.0, 0.0, z_mid - H * 0.020, z_mid + H * 0.020, rad, 0.11, i * 1.3, wafer_col
            )

    return mesh


def build_approach_c_sprigs(species: str, *, density_scale: float = 1.0) -> TreeMeshData:
    """Build an Approach C GPU-instanced botanical prototype (trunk + limbs + sprig cards).

    Args:
        species: Species slug in :data:`SPECIES_CATALOG`.
        density_scale: Multiplier for foliage card density (``1.0`` for real-time WebGL2,
            ``2.4`` for Approach D Blender Cycles heroes).

    Returns:
        :class:`TreeMeshData` with bark geometry (``uv=(0,0)``) and alpha-mapped foliage cards.
    """
    prof = SPECIES_CATALOG.get(species, SPECIES_CATALOG["sitka_spruce"])
    H = prof.canonical_hr
    mesh = TreeMeshData()
    uv = prof.atlas_uv
    golden = 2.399963229728653
    crown_c = (0.0, 0.0, H * (0.58 if prof.habit != "shrub_clump" else 0.50))

    if prof.habit in ("conifer_spire", "conifer_drooping"):
        droop = -0.34 if prof.habit == "conifer_drooping" else -0.14
        top_bend = 0.12 if prof.habit == "conifer_drooping" else 0.0
        _add_closed_branch(
            mesh,
            [
                (0.0, 0.0, -0.10),
                (0.0, 0.0, H * 0.25),
                (0.0, 0.0, H * 0.55),
                (0.0, 0.0, H * 0.82),
                (top_bend, 0.0, H * 0.99),
            ],
            [0.16, 0.11, 0.075, 0.038, 0.012],
            prof.bark_rgb,
            sides=7,
            flute_base=0.18,
        )
        n_boughs = int(round(10 * density_scale))
        for b in range(n_boughs):
            t = b / max(1, n_boughs - 1)
            z0 = H * (0.18 + 0.68 * t)
            ang = b * golden
            reach = (1.0 - 0.72 * t) * 0.85
            tip = (reach * math.cos(ang), reach * math.sin(ang), z0 + droop * reach)
            _add_closed_branch(
                mesh,
                [(0.0, 0.0, z0), tip],
                [0.042 * (1.0 - 0.5 * t), 0.012],
                prof.bark_rgb,
                sides=5,
            )

        n_cards = int(round(92 * density_scale))
        for i in range(n_cards):
            t = i / max(1, n_cards - 1)
            z = H * (0.14 + 0.84 * t)
            ang = i * golden + 0.2 * math.sin(i * 1.7)
            r_env = max(0.12, (1.0 - 0.88 * t) ** 0.82)
            r_in = r_env * (0.28 + 0.34 * ((i * 37) % 10) / 10.0)
            org = (r_in * math.cos(ang), r_in * math.sin(ang), z)
            dx = math.cos(ang)
            dy = math.sin(ang)
            dz = droop + 0.32 * t
            w = (0.68 - 0.36 * t) * (0.9 + 0.2 * ((i * 19) % 5) / 4.0)
            ln = 0.82 - 0.42 * t
            _add_arched_foliage_card(
                mesh,
                org,
                (dx, dy, dz),
                w,
                ln,
                arch=0.10,
                cup=0.07,
                crown_center=crown_c,
                uv_rect=uv,
                tint_rgb=(1.0, 1.0, 1.0),
                flip_u=(i % 2 == 1),
            )
    elif prof.habit in ("conifer_tiered", "conifer_gnarled"):
        lean_x = 0.14 if prof.habit == "conifer_gnarled" else 0.04
        _add_closed_branch(
            mesh,
            [
                (0.0, 0.0, -0.10),
                (lean_x * 0.4, -0.04, H * 0.32),
                (-lean_x * 0.3, 0.07, H * 0.64),
                (lean_x * 0.6, 0.03, H * 0.89),
            ],
            [0.17, 0.13, 0.085, 0.035],
            prof.bark_rgb,
            sides=7,
            flute_base=0.14,
        )
        n_limbs = int(round(9 * density_scale))
        cards_per_limb = int(round(9 * max(1.0, density_scale * 0.8)))
        for k in range(n_limbs):
            t = k / max(1, n_limbs - 1)
            z0 = H * (0.30 + 0.56 * t)
            ang = k * golden + 0.5
            reach = 0.92 - 0.35 * t
            mid = (reach * 0.55 * math.cos(ang), reach * 0.55 * math.sin(ang), z0 + 0.08 * H)
            tip = (
                reach * math.cos(ang),
                reach * math.sin(ang),
                z0 + (0.04 if prof.habit == "conifer_tiered" else 0.16) * H,
            )
            _add_closed_branch(
                mesh, [(0.0, 0.0, z0), mid, tip], [0.055, 0.035, 0.015], prof.bark_rgb, sides=5
            )
            for j in range(cards_per_limb):
                u = (j + 0.5) / cards_per_limb
                sub_a = ang + (j - cards_per_limb * 0.5) * 0.38
                px = mid[0] * (1.0 - u) + tip[0] * u + 0.18 * math.cos(sub_a + 1.1)
                py = mid[1] * (1.0 - u) + tip[1] * u + 0.18 * math.sin(sub_a + 1.1)
                pz = mid[2] * (1.0 - u) + tip[2] * u + 0.05 * math.sin(j * 1.9)
                _add_arched_foliage_card(
                    mesh,
                    (px, py, pz),
                    (math.cos(sub_a), math.sin(sub_a), 0.15),
                    width=0.62,
                    length=0.72,
                    arch=0.12,
                    cup=0.07,
                    crown_center=crown_c,
                    uv_rect=uv,
                    tint_rgb=(1.0, 1.0, 1.0),
                    flip_u=((k + j) % 2 == 1),
                )
    elif prof.habit == "shrub_clump":
        n_stems = 5
        for k in range(n_stems):
            ang = k * math.tau / n_stems + 0.25
            _add_closed_branch(
                mesh,
                [
                    (0.0, 0.0, -0.06),
                    (0.28 * math.cos(ang), 0.28 * math.sin(ang), H * 0.45),
                    (0.55 * math.cos(ang), 0.55 * math.sin(ang), H * 0.78),
                ],
                [0.07, 0.05, 0.025],
                prof.bark_rgb,
                sides=5,
            )
        n_cards = int(round(58 * density_scale))
        for i in range(n_cards):
            t = (i + 0.5) / n_cards
            ang = i * golden
            elev = 0.12 + 0.78 * t
            r_rad = math.sin(max(0.15, elev) * math.pi) * 0.65
            org = (r_rad * math.cos(ang), r_rad * math.sin(ang), H * (0.18 + 0.74 * t))
            _add_arched_foliage_card(
                mesh,
                org,
                (math.cos(ang), math.sin(ang), 0.25 + 0.35 * t),
                width=0.66,
                length=0.68,
                arch=0.12,
                cup=0.08,
                crown_center=crown_c,
                uv_rect=uv,
                tint_rgb=(1.0, 1.0, 1.0),
                flip_u=(i % 2 == 1),
            )
    else:
        # Broadleaf dome (Red Alder, Fruit Orchard, Oak, Beech)
        _add_closed_branch(
            mesh,
            [(0.0, 0.0, -0.10), (0.02, -0.02, H * 0.30), (0.0, 0.01, H * 0.54)],
            [0.15, 0.115, 0.085],
            prof.bark_rgb,
            sides=7,
            flute_base=0.12,
        )
        n_limbs = 5
        for k in range(n_limbs):
            ang = k * math.tau / n_limbs + 0.3
            z0 = H * (0.38 + 0.14 * (k % 2))
            p1 = (0.36 * math.cos(ang), 0.36 * math.sin(ang), z0 + H * 0.22)
            p2 = (0.64 * math.cos(ang + 0.18), 0.64 * math.sin(ang + 0.18), z0 + H * 0.36)
            _add_closed_branch(
                mesh, [(0.0, 0.0, z0), p1, p2], [0.068, 0.042, 0.018], prof.bark_rgb, sides=5
            )

        n_cards = int(round(84 * density_scale))
        for i in range(n_cards):
            t = (i + 0.5) / n_cards
            phi = math.acos(1.0 - 1.65 * t)
            ang = i * golden
            r_shell = 0.52 + 0.24 * ((i * 29) % 7) / 6.0
            sx = r_shell * math.sin(phi) * math.cos(ang)
            sy = r_shell * math.sin(phi) * math.sin(ang)
            sz = crown_c[2] + (H * 0.36) * math.cos(phi)
            dir_v = _v_norm((sx, sy, sz - crown_c[2] + 0.18))
            _add_arched_foliage_card(
                mesh,
                (sx * 0.72, sy * 0.72, sz),
                dir_v,
                width=0.68,
                length=0.72,
                arch=0.12,
                cup=0.07,
                crown_center=crown_c,
                uv_rect=uv,
                tint_rgb=(1.0, 1.0, 1.0),
                flip_u=(i % 2 == 1),
            )
    return mesh


def build_approach_d_hero(species: str, variant: int = 0) -> TreeMeshData:
    """Build a dense Approach D botanical hero prototype for Blender Cycles swaps.

    Args:
        species: Species slug in :data:`SPECIES_CATALOG`.
        variant: Deterministic variant index (``0`` or ``1``).

    Returns:
        High-detail :class:`TreeMeshData` with dense limbs and 220+ sprig cards.
    """
    return build_approach_c_sprigs(species, density_scale=2.45 + 0.15 * (variant % 2))


# ---------------------------------------------------------------------------
# Procedural Alpha-Dilated Coastal Oregon Foliage Atlas (Pillow + NumPy)
# ---------------------------------------------------------------------------


def _dilate_rgb_into_alpha(arr: object, iterations: int = 14) -> object:
    """Bleed opaque RGB into transparent pixels to prevent dark mipmap halos."""
    import numpy as np

    out = arr.copy()
    rgb = out[..., :3].astype(np.float32)
    mask = out[..., 3] > 8
    for _ in range(iterations):
        if mask.all():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(mask.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sm = np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
            sr = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
            acc += sr * sm[..., None]
            cnt += sm.astype(np.float32)
        fill = (~mask) & (cnt > 0)
        if not fill.any():
            break
        rgb[fill] = acc[fill] / cnt[fill, None]
        mask[fill] = True
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return out


def generate_coastal_foliage_atlas(out_path: Path | str, *, tile_px: int = 512) -> Path:
    """Render the 3x2 Coastal Oregon RGBA foliage sprite atlas with RGB alpha dilation.

    Tiles (WebGL UV ``v=0`` bottom, ``v=1`` top):
      * Top row (``v=0.5..1.0``): ``sitka_spruce``, ``western_hemlock``, ``shore_pine``
      * Bottom row (``v=0.0..0.5``): ``red_alder``, ``pacific_rhododendron``, ``fruit_orchard``

    Args:
        out_path: Output ``.webp`` or ``.png`` path.
        tile_px: Final tile size in pixels (rendered at 2x supersampling then downsampled).

    Returns:
        Resolved output :class:`Path`.
    """
    import numpy as np
    from PIL import Image, ImageDraw

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    ss = tile_px * 2  # 2x supersampling
    rng = np.random.default_rng(20261206)

    def render_tile(slug: str) -> Image.Image:
        img = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        cx = ss * 0.5
        # Central woody stem (bottom -> upper middle)
        stem_col = (76, 56, 44, 255) if slug != "red_alder" else (120, 114, 102, 255)
        draw.line([(cx, ss * 0.96), (cx, ss * 0.16)], fill=stem_col, width=max(4, ss // 64))

        if slug == "sitka_spruce":
            # Dense blue-green coastal Sitka spruce bough plume
            for s in range(15):
                t = s / 14.0
                y0 = ss * (0.90 - 0.76 * t)
                span = ss * (0.45 * (1.0 - 0.56 * t))
                for side in (-1, 1):
                    x1 = cx + side * span
                    y1 = y0 - ss * (0.09 + 0.04 * (1.0 - t))
                    draw.line([(cx, y0), (x1, y1)], fill=(64, 46, 34, 255), width=max(4, ss // 90))
                    for k in range(68):
                        u = k / 67.0
                        bx = cx + (x1 - cx) * u
                        by = y0 + (y1 - y0) * u
                        ang = math.atan2(y1 - y0, x1 - cx) + rng.uniform(-1.18, 1.18)
                        nl = ss * rng.uniform(0.038, 0.082) * (1.0 - 0.30 * u)
                        shade = rng.uniform(0.68, 1.24)
                        col = (
                            int(min(255, 34 * shade)),
                            int(min(255, 86 * shade)),
                            int(min(255, 64 * shade)),
                            255,
                        )
                        draw.line(
                            [(bx, by), (bx + nl * math.cos(ang), by + nl * math.sin(ang))],
                            fill=col,
                            width=max(3, ss // 130),
                        )
        elif slug == "western_hemlock":
            # Lush feathery pendulous flat-planed sprays of Western Hemlock
            for s in range(17):
                t = s / 16.0
                y0 = ss * (0.91 - 0.78 * t)
                span = ss * (0.46 * (1.0 - 0.50 * t))
                for side in (-1, 1):
                    x1 = cx + side * span
                    y1 = y0 - ss * 0.04 + ss * 0.05 * (1.0 - t)
                    draw.line([(cx, y0), (x1, y1)], fill=(76, 54, 40, 255), width=max(3, ss // 115))
                    for k in range(72):
                        u = k / 71.0
                        bx = cx + (x1 - cx) * u
                        by = y0 + (y1 - y0) * u
                        for sgn in (-1, 1):
                            ang = math.atan2(y1 - y0, x1 - cx) + sgn * rng.uniform(0.45, 1.20)
                            nl = ss * rng.uniform(0.032, 0.064) * (1.0 - 0.25 * u)
                            sh = rng.uniform(0.72, 1.28)
                            col = (
                                int(min(255, 48 * sh)),
                                int(min(255, 102 * sh)),
                                int(min(255, 52 * sh)),
                                255,
                            )
                            draw.line(
                                [(bx, by), (bx + nl * math.cos(ang), by + nl * math.sin(ang))],
                                fill=col,
                                width=max(3, ss // 140),
                            )
        elif slug == "shore_pine":
            # Full coastal Shore Pine needle rosettes clustered along gnarled twigs
            centers = [
                (cx + rng.uniform(-0.34, 0.34) * ss, ss * rng.uniform(0.14, 0.80))
                for _ in range(28)
            ]
            for px, py in centers:
                draw.line(
                    [(cx, min(ss * 0.90, py + ss * 0.16)), (px, py)],
                    fill=(72, 52, 38, 255),
                    width=max(4, ss // 100),
                )
                for _ in range(48):
                    ang = rng.uniform(0, math.tau)
                    nl = ss * rng.uniform(0.055, 0.125)
                    sh = rng.uniform(0.68, 1.24)
                    col = (
                        int(min(255, 50 * sh)),
                        int(min(255, 102 * sh)),
                        int(min(255, 48 * sh)),
                        255,
                    )
                    draw.line(
                        [(px, py), (px + nl * math.cos(ang), py + nl * math.sin(ang))],
                        fill=col,
                        width=max(3, ss // 145),
                    )
        elif slug == "pacific_rhododendron":
            # Lush glossy oblong leaf rosettes on branching stems + rose-lavender trusses
            def _draw_oval_leaf(
                x0: float,
                y0: float,
                ang: float,
                ll: float,
                lw: float,
                col: tuple[int, int, int, int],
            ) -> None:
                ca, sa = math.cos(ang), math.sin(ang)
                px, py = -sa, ca
                profile = (
                    (0.0, 0.0),
                    (0.18, 0.62),
                    (0.45, 0.98),
                    (0.75, 0.84),
                    (1.0, 0.0),
                    (0.75, -0.84),
                    (0.45, -0.98),
                    (0.18, -0.62),
                )
                pts = [
                    (x0 + ll * s * ca + lw * w * px, y0 + ll * s * sa + lw * w * py)
                    for s, w in profile
                ]
                draw.polygon(pts, fill=col)
                draw.line(
                    [(x0, y0), (x0 + ll * 0.88 * ca, y0 + ll * 0.88 * sa)],
                    fill=(86, 132, 72, 220),
                    width=max(2, ss // 240),
                )

            rosettes = [
                (cx + rng.uniform(-0.30, 0.30) * ss, ss * rng.uniform(0.16, 0.78))
                for _ in range(18)
            ]
            for r_idx, (rx, ry) in enumerate(rosettes):
                draw.line(
                    [(cx, min(ss * 0.92, ry + ss * 0.18)), (rx, ry)],
                    fill=(76, 56, 42, 255),
                    width=max(3, ss // 120),
                )
                for k in range(9):
                    ang = k * math.tau / 9.0 + rng.uniform(-0.18, 0.18)
                    ll = ss * rng.uniform(0.10, 0.16)
                    sh = rng.uniform(0.70, 1.24)
                    col = (
                        int(min(255, 34 * sh)),
                        int(min(255, 90 * sh)),
                        int(min(255, 42 * sh)),
                        255,
                    )
                    _draw_oval_leaf(rx, ry, ang, ll, ll * 0.28, col)
                if r_idx % 5 == 0:
                    for _ in range(9):
                        fx = rx + rng.uniform(-0.035, 0.035) * ss
                        fy = ry + rng.uniform(-0.035, 0.035) * ss
                        rr = ss * rng.uniform(0.016, 0.025)
                        draw.ellipse(
                            [fx - rr, fy - rr, fx + rr, fy + rr],
                            fill=(218, 138, 186, 255),
                        )
        else:
            # Lush branching deciduous broadleaf spray (Red Alder / Coastal Fruit Tree)
            base_g = (68, 122, 48) if slug == "red_alder" else (82, 136, 56)
            branches: list[tuple[float, float, float, float]] = []
            for b_idx in range(10):
                t = b_idx / 9.0
                y0 = ss * (0.86 - 0.68 * t)
                side = -1 if b_idx % 2 == 0 else 1
                x1 = cx + side * ss * rng.uniform(0.20, 0.40) * (1.0 - 0.35 * t)
                y1 = y0 - ss * rng.uniform(0.08, 0.16)
                draw.line([(cx, y0), (x1, y1)], fill=stem_col, width=max(3, ss // 130))
                branches.append((cx, y0, x1, y1))
            for bx0, by0, bx1, by1 in branches:
                for k in range(11):
                    u = 0.15 + 0.85 * (k / 10.0)
                    lx = bx0 + (bx1 - bx0) * u + rng.uniform(-0.03, 0.03) * ss
                    ly = by0 + (by1 - by0) * u + rng.uniform(-0.03, 0.03) * ss
                    ang = math.atan2(by1 - by0, bx1 - bx0) + rng.uniform(-1.1, 1.1)
                    ll = ss * rng.uniform(0.085, 0.145)
                    lw = ll * 0.36
                    ca, sa = math.cos(ang), math.sin(ang)
                    px, py = -sa, ca
                    prof_pts = (
                        (0.0, 0.0),
                        (0.22, 0.65),
                        (0.50, 1.0),
                        (0.78, 0.72),
                        (1.0, 0.0),
                        (0.78, -0.72),
                        (0.50, -1.0),
                        (0.22, -0.65),
                    )
                    pts = [
                        (lx + ll * s * ca + lw * w * px, ly + ll * s * sa + lw * w * py)
                        for s, w in prof_pts
                    ]
                    sh = rng.uniform(0.72, 1.24)
                    col = (
                        int(min(255, base_g[0] * sh)),
                        int(min(255, base_g[1] * sh)),
                        int(min(255, base_g[2] * sh)),
                        255,
                    )
                    draw.polygon(pts, fill=col)
                    draw.line(
                        [(lx, ly), (lx + ll * 0.86 * ca, ly + ll * 0.86 * sa)],
                        fill=(48, 84, 34, 215),
                        width=max(2, ss // 260),
                    )

        return img.resize((tile_px, tile_px), Image.Resampling.LANCZOS)

    # Assemble 3 cols x 2 rows (top row = conifers, bottom row = broadleaf/shrub)
    atlas = Image.new("RGBA", (tile_px * 3, tile_px * 2), (0, 0, 0, 0))
    layout = [
        ("sitka_spruce", 0, 0),
        ("western_hemlock", 1, 0),
        ("shore_pine", 2, 0),
        ("red_alder", 0, 1),
        ("pacific_rhododendron", 1, 1),
        ("fruit_orchard", 2, 1),
    ]
    for slug, col_i, row_i in layout:
        atlas.paste(render_tile(slug), (col_i * tile_px, row_i * tile_px))

    dilated = _dilate_rgb_into_alpha(np.array(atlas), iterations=14)
    final_img = Image.fromarray(dilated, mode="RGBA")
    if out.suffix.lower() == ".webp":
        final_img.save(out, format="WEBP", quality=88, method=6)
    else:
        final_img.save(out, format="PNG")
    return out


# ---------------------------------------------------------------------------
# Fast Site Population: 1 m LiDAR Canopy Height Model (CHM) Peak Detection
# ---------------------------------------------------------------------------


def detect_trees_from_chm(
    chm_m: object,
    origin_easting: float,
    origin_northing: float,
    utm_e0: float,
    utm_n1: float,
    pixel_size_m: float = 1.0,
    *,
    exclude_mask: object | None = None,
    min_height_m: float = 4.5,
    min_spacing_px: int = 5,
    max_trees: int = 800,
    id_prefix: str = "lidar",
) -> list[TreeSpec]:
    """Detect individual tree crowns from a 1 m LiDAR Canopy Height Model (``DSM - DTM``).

    Pure-NumPy morphological maximum detector (zero SciPy dependency) estimating each
    tree's local datum coordinates, height, crown radius, and coastal Oregon species
    class from height profile.

    Args:
        chm_m: 2D NumPy array of canopy heights in SI metres (row 0 = northmost ``utm_n1``).
        origin_easting: Local site datum origin UTM Easting (m).
        origin_northing: Local site datum origin UTM Northing (m).
        utm_e0: Western raster edge UTM Easting (m).
        utm_n1: Northern raster edge UTM Northing (m).
        pixel_size_m: Ground sampling distance in metres per pixel (default ``1.0``).
        exclude_mask: Optional boolean array (same shape as ``chm_m``) where ``True``
            pixels (e.g., dilated building footprints and road ROW) are suppressed.
        min_height_m: Minimum canopy peak height to register a tree (metres).
        min_spacing_px: Local-maximum window radius in pixels (default ``5`` -> 11x11 window).
        max_trees: Upper cap on returned trees (highest peaks kept first).
        id_prefix: Identifier prefix for generated :class:`TreeSpec` entries.

    Returns:
        List of :class:`TreeSpec` sorted from tallest to shortest.
    """
    import numpy as np

    h_arr = np.nan_to_num(np.asarray(chm_m, dtype=np.float32), nan=0.0)
    if exclude_mask is not None:
        h_arr = np.where(exclude_mask, 0.0, h_arr)

    rows, cols = h_arr.shape
    r = max(2, int(min_spacing_px))
    # Pure-NumPy separable 2D max-filter (O(N * r) instead of O(N * r^2))
    pad_h = np.pad(h_arr, ((0, 0), (r, r)), mode="constant", constant_values=-1e9)
    max_x = np.full_like(h_arr, -1e9)
    for dx in range(-r, r + 1):
        max_x = np.maximum(max_x, pad_h[:, r + dx : r + dx + cols])
    pad_v = np.pad(max_x, ((r, r), (0, 0)), mode="constant", constant_values=-1e9)
    max_xy = np.full_like(h_arr, -1e9)
    for dy in range(-r, r + 1):
        max_xy = np.maximum(max_xy, pad_v[r + dy : r + dy + rows, :])

    # Peaks must equal local max, exceed min_height_m, and stay 2 px inside raster border
    is_peak = (h_arr >= min_height_m) & (h_arr == max_xy)
    is_peak[:2, :] = False
    is_peak[-2:, :] = False
    is_peak[:, :2] = False
    is_peak[:, -2:] = False

    pr, pc = np.nonzero(is_peak)
    heights = h_arr[pr, pc]
    order = np.argsort(-heights)

    kept: list[tuple[int, int, float]] = []
    min_dist2 = float((r * 0.9) ** 2)
    for idx in order:
        rr, cc, hh = int(pr[idx]), int(pc[idx]), float(heights[idx])
        # Suppress flat plateau ties within min_spacing_px
        if any((rr - kr) ** 2 + (cc - kc) ** 2 < min_dist2 for kr, kc, _ in kept):
            continue
        kept.append((rr, cc, hh))
        if len(kept) >= max_trees:
            break

    specs: list[TreeSpec] = []
    for i, (rr, cc, hh) in enumerate(kept, start=1):
        e_m = utm_e0 + (cc + 0.5) * pixel_size_m
        n_m = utm_n1 - (rr + 0.5) * pixel_size_m
        x_m = e_m - origin_easting
        y_m = n_m - origin_northing

        # Estimate crown radius from local contiguous canopy pixels > 45% peak height
        win = 9
        r0, r1 = max(0, rr - win), min(rows, rr + win + 1)
        c0, c1 = max(0, cc - win), min(cols, cc + win + 1)
        patch = h_arr[r0:r1, c0:c1]
        canopy_area_m2 = float((patch >= hh * 0.45).sum()) * (pixel_size_m**2)
        est_r = math.sqrt(max(1.5, canopy_area_m2) / math.pi) * 0.68

        # Classify coastal Oregon species by height & local deterministic variation
        sd = _hash_seed(x_m, y_m)
        if hh >= 24.0:
            species = "sitka_spruce"
            crown_r = max(3.2, min(8.5, max(est_r, hh / 3.9)))
        elif hh >= 14.0:
            species = "western_hemlock" if math.sin(sd * 2.3) > -0.35 else "sitka_spruce"
            crown_r = max(2.4, min(6.8, max(est_r, hh / 3.5)))
        elif hh >= 8.0:
            species = "shore_pine" if math.cos(sd * 1.7) > -0.15 else "red_alder"
            crown_r = max(2.0, min(5.4, max(est_r, hh / 2.6)))
        else:
            species = "pacific_rhododendron" if hh < 5.8 else "shore_pine"
            crown_r = max(1.6, min(3.8, max(est_r, hh / 2.0)))

        specs.append(
            TreeSpec(
                tree_id=f"{id_prefix}-{i:03d}",
                x_m=round(x_m, 2),
                y_m=round(y_m, 2),
                height_m=round(hh, 2),
                crown_radius_m=round(crown_r, 2),
                species=species,
                status="existing",
                source="lidar_chm",
                note=f"LiDAR CHM peak {hh:.1f} m",
            )
        )
    return specs
