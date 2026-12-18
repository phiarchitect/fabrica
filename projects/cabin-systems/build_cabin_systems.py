"""Build the 24x16 ft sequential-shell Cabin Systems testbed (SVG, JSON, 7-Stage .igz, and .ifc).

Run pure-Python verification and SVG/JSON generation:
    python3 /home/phi/PROJECTS/phiarchitect/fabrica/projects/cabin-systems/build_cabin_systems.py

Or run with IngeTrazo's Python environment to also emit ``outputs/cabin_systems.igz``:
    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/cabin-systems/build_cabin_systems.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
FAB_ROOT = PROJ_DIR.parents[1]
FAB_SRC = FAB_ROOT / "src"
INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")

for p in (str(FAB_SRC), str(INGETRAZO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from phiarchitect.fabrica.foundation import (  # noqa: E402
    DatumPlane,
    Vec2,
    _ensure_ccw,
    _ensure_cw,
    plane_frame,
)
from phiarchitect.fabrica.ingetrazo_kit import foundation_bounding_box  # noqa: E402
from phiarchitect.fabrica.materials import CORE_ARCHITECTURAL_MATERIALS  # noqa: E402
from phiarchitect.fabrica.systems import (  # noqa: E402
    FOOT_M,
    CompiledCabinSystem,
    build_cabin_system_config,
    cabin_bim_storeys,
    classify_bim_tag,
    compile_cabin_system,
    describe_cabin_system,
    impact_cabin_system,
    lint_cabin_system,
    render_cabin_plan_svg,
)


def _add_base_geometry_and_openings_layers(scene: object, cabin: CompiledCabinSystem) -> list[str]:
    """Emit 3D wireframe base geometry, dual framing edges, shell loops, and opening envelopes."""
    from core.group import Group
    from core.layers import Layer
    from PySide6.QtGui import QVector3D

    folder = "00_Base_Geometry"
    if folder not in scene.layer_folders:
        scene.layer_folders.insert(0, folder)

    geo_specs = (
        ("Geo_01_Datum_Grid_And_Chalk", (0.95, 0.34, 0.32), "continuous", 0.35),
        ("Geo_02_Framing_Type_Edges", (0.94, 0.68, 0.22), "continuous", 0.30),
        ("Geo_03_Shell_Boundary_Loops", (0.18, 0.76, 0.72), "dashed", 0.25),
        ("Geo_04_Opening_Specs_And_Swings", (0.20, 0.88, 0.48), "continuous", 0.35),
    )
    existing = {lyr.name for lyr in scene.layers}
    for lname, col, ltype, lw in geo_specs:
        if lname not in existing:
            scene.layers.append(
                Layer(
                    name=lname,
                    visible=True,
                    locked=True,
                    color=col,
                    folder=folder,
                    linetype=ltype,
                    lineweight=lw,
                    cut_weight=lw,
                    printable=True,
                )
            )

    def add_seg(
        mesh: object, p0: tuple[float, float, float], p1: tuple[float, float, float], lyr: str
    ) -> None:
        e = mesh.add_edge(QVector3D(*p0), QVector3D(*p1))  # type: ignore[attr-defined]
        if e is not None:
            e.layer = lyr

    def add_loop_xy(mesh: object, loop: tuple[Vec2, ...], z_val: float, lyr: str) -> None:
        n = len(loop)
        for idx in range(n):
            x0, y0 = loop[idx]
            x1, y1 = loop[(idx + 1) % n]
            add_seg(mesh, (x0, y0, z_val), (x1, y1, z_val), lyr)

    len_x = cabin.config.base.length_x_m
    wid_y = cabin.config.base.width_y_m
    wall_h = cabin.config.base.wall_height_m

    # 1. Modular Grid + Foundation Chalk Perimeter + Ridge Axis
    g_grid = Group(name="Geo_Base_Grid_And_Chalk")
    g_grid.layer = "Geo_01_Datum_Grid_And_Chalk"
    m_grid = g_grid.mesh
    margin = 0.55
    for _, gx in cabin.config.base.grid.x_axes:
        add_seg(m_grid, (gx, -margin, 0.0), (gx, wid_y + margin, 0.0), g_grid.layer)
    for _, gy in cabin.config.base.grid.y_axes:
        add_seg(m_grid, (-margin, gy, 0.0), (len_x + margin, gy, 0.0), g_grid.layer)
    add_loop_xy(m_grid, cabin.config.base.perimeter_ccw, 0.0, g_grid.layer)
    add_loop_xy(m_grid, cabin.config.base.perimeter_ccw, wall_h, g_grid.layer)
    # Ridge axis line
    rc = cabin.config.roof_ceiling
    if rc.enabled:
        z_ridge = wall_h + rc.heel_hap_m + rc.pitch_rise_over_run * (0.5 * wid_y)
        add_seg(
            m_grid,
            (-rc.rake_overhang_m, 0.5 * wid_y, z_ridge),
            (len_x + rc.rake_overhang_m, 0.5 * wid_y, z_ridge),
            g_grid.layer,
        )
        for x_end in (0.0, len_x):
            add_seg(m_grid, (x_end, 0.0, wall_h), (x_end, 0.5 * wid_y, z_ridge), g_grid.layer)
            add_seg(m_grid, (x_end, wid_y, wall_h), (x_end, 0.5 * wid_y, z_ridge), g_grid.layer)
    scene.groups.append(g_grid)

    # 2. Dual Framing Edges (outer & inner faces at Z = 0 and Z = wall_h + vertical corner posts)
    g_frm = Group(name="Geo_Framing_Type_Edges")
    g_frm.layer = "Geo_02_Framing_Type_Edges"
    m_frm = g_frm.mesh
    for edge in cabin.edges.values():
        add_loop_xy(m_frm, edge.footprint_ccw, 0.0, g_frm.layer)
        add_loop_xy(m_frm, edge.footprint_ccw, wall_h, g_frm.layer)
        for vx, vy in edge.footprint_ccw:
            add_seg(m_frm, (vx, vy, 0.0), (vx, vy, wall_h), g_frm.layer)
    scene.groups.append(g_frm)

    # 3. Outer Continuous Shell Rings & Discrete Per-Room Inner Shell Loops
    g_sh = Group(name="Geo_Outer_And_Inner_Shell_Loops")
    g_sh.layer = "Geo_03_Shell_Boundary_Loops"
    m_sh = g_sh.mesh
    for osh in cabin.outer_shells:
        add_loop_xy(m_sh, osh.outer_loop_ccw, 0.0, g_sh.layer)
        add_loop_xy(m_sh, osh.outer_loop_ccw, wall_h, g_sh.layer)
    for ish in cabin.inner_shells:
        add_loop_xy(m_sh, ish.finish_cavity_ccw, 0.0, g_sh.layer)
        add_loop_xy(m_sh, ish.finish_cavity_ccw, wall_h - ish.spec.thickness_m, g_sh.layer)
        for vx, vy in ish.finish_cavity_ccw:
            add_seg(m_sh, (vx, vy, 0.0), (vx, vy, wall_h - ish.spec.thickness_m), g_sh.layer)
    scene.groups.append(g_sh)

    # 4. Stepped 3D Opening Envelopes (Rough vs Finish), Anchor Ticks, and Door-Swing Arcs
    g_op = Group(name="Geo_Opening_Envelopes_And_Swings")
    g_op.layer = "Geo_04_Opening_Specs_And_Swings"
    m_op = g_op.mesh
    for edge in cabin.edges.values():
        tx, ty = edge.tangent
        nx, ny = edge.normal
        p0 = edge.spec.p0
        d = edge.ftype.depth_m

        def wpt(u_val: float, v_val: float, z_val: float) -> tuple[float, float, float]:
            return (p0[0] + u_val * tx + v_val * nx, p0[1] + u_val * ty + v_val * ny, z_val)

        for ap in edge.apertures:
            # Finish 3D box across framing depth + X-crosshairs on reference plane
            for v_face in (0.0, d):
                c00 = wpt(ap.finish_u0_m, v_face, ap.finish_sill_z_m)
                c10 = wpt(ap.finish_u1_m, v_face, ap.finish_sill_z_m)
                c11 = wpt(ap.finish_u1_m, v_face, ap.finish_head_z_m)
                c01 = wpt(ap.finish_u0_m, v_face, ap.finish_head_z_m)
                for a, b in ((c00, c10), (c10, c11), (c11, c01), (c01, c00)):
                    add_seg(m_op, a, b, g_op.layer)
                if v_face == 0.0:
                    add_seg(m_op, c00, c11, g_op.layer)
                    add_seg(m_op, c10, c01, g_op.layer)

            # Rough Opening outer wireframe on mid-plane v = 0.5 * d
            vm = 0.5 * d
            r00 = wpt(ap.rough_u0_m, vm, ap.rough_sill_z_m)
            r10 = wpt(ap.rough_u1_m, vm, ap.rough_sill_z_m)
            r11 = wpt(ap.rough_u1_m, vm, ap.rough_head_z_m)
            r01 = wpt(ap.rough_u0_m, vm, ap.rough_head_z_m)
            for a, b in ((r00, r10), (r10, r11), (r11, r01), (r01, r00)):
                add_seg(m_op, a, b, g_op.layer)

            # Anchor drop-line at finish start / center down to Z = 0
            u_mid = 0.5 * (ap.finish_u0_m + ap.finish_u1_m)
            add_seg(m_op, wpt(u_mid, -0.12, 0.0), wpt(u_mid, d + 0.12, 0.0), g_op.layer)

            # Door leaf + 90-degree swing arc on Z = 0.005 m
            if ap.kind == "door":
                w_clear = ap.finish_u1_m - ap.finish_u0_m
                inward = 1.0 if ap.swing.startswith("in") else -1.0
                v_hinge = d if inward > 0 else 0.0
                hinge_left = ap.swing.endswith("left")
                u_hinge = ap.finish_u0_m if hinge_left else ap.finish_u1_m
                u_dir = 1.0 if hinge_left else -1.0
                hinge_pt = wpt(u_hinge, v_hinge, 0.005)
                open_tip = wpt(u_hinge, v_hinge + inward * w_clear, 0.005)
                add_seg(m_op, hinge_pt, open_tip, g_op.layer)
                steps = 14
                prev_pt = wpt(u_hinge + u_dir * w_clear, v_hinge, 0.005)
                for s_i in range(1, steps + 1):
                    ang = 0.5 * math.pi * (s_i / steps)
                    arc_pt = wpt(
                        u_hinge + u_dir * w_clear * math.cos(ang),
                        v_hinge + inward * w_clear * math.sin(ang),
                        0.005,
                    )
                    add_seg(m_op, prev_pt, arc_pt, g_op.layer)
                    prev_pt = arc_pt

    scene.groups.append(g_op)
    return [spec[0] for spec in geo_specs]


def _register_stage_views(
    scene: object,
    cabin: CompiledCabinSystem,
    geo_layers: list[str],
    sys_layer_names: list[str],
    datum_layer: str,
    sketch_layer: str,
) -> list[str]:
    """Register the 6 sequential system-stage SavedViews at the top of ``scene.saved_views``."""
    from core.saved_views import SavedView

    stage_folder = "00_System_Stages"
    if stage_folder not in scene.scene_folders:  # type: ignore[attr-defined]
        scene.scene_folders.insert(0, stage_folder)  # type: ignore[attr-defined]

    (min_x, min_y, min_z), (max_x, max_y, max_z) = foundation_bounding_box(cabin.foundation_model)
    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)
    span = max(max_x - min_x, max_y - min_y, max_z - min_z, 1.0)

    all_toggleable = [*geo_layers, *sys_layer_names, datum_layer, sketch_layer]
    style_dict = scene.display_style.to_dict()
    shadow_dict = scene.shadows.to_dict()

    def hidden_except(visible_set: set[str]) -> list[str]:
        return [lyr for lyr in all_toggleable if lyr not in visible_set]

    stages = (
        (
            "Stage_1_Base_Geometry_And_Openings",
            set(geo_layers),
            (cx, cy, 1.15),
            span * 1.48,
            -0.76,
            0.46,
        ),
        (
            "Stage_2_Foundation_And_Floor",
            {
                "Geo_01_Datum_Grid_And_Chalk",
                "Sys_01_Footings_And_StemWall",
                "Sys_02_Sills_And_Girder",
                "Sys_03_Floor_Joist_Platform",
            },
            (cx, cy, -0.35),
            span * 1.38,
            -0.78,
            0.48,
        ),
        (
            "Stage_3_Subfloor_And_Wall_Framing",
            {
                "Sys_01_Footings_And_StemWall",
                "Sys_02_Sills_And_Girder",
                "Sys_03_Floor_Joist_Platform",
                "Sys_04_Subfloor_Deck_4x8",
                "Sys_05_Bearing_Wall_Frame",
                "Sys_06_NonBearing_Wall_Frame",
            },
            (cx, cy, 0.85),
            span * 1.50,
            -0.78,
            0.42,
        ),
        (
            "Stage_4_Ceiling_And_Roof_Framing",
            {
                "Sys_01_Footings_And_StemWall",
                "Sys_02_Sills_And_Girder",
                "Sys_03_Floor_Joist_Platform",
                "Sys_04_Subfloor_Deck_4x8",
                "Sys_05_Bearing_Wall_Frame",
                "Sys_06_NonBearing_Wall_Frame",
                "Sys_07_Ceiling_And_Roof_Frame",
            },
            (cx, cy, 1.25),
            span * 1.58,
            -0.78,
            0.38,
        ),
        (
            "Stage_5_Inner_Room_Shells",
            {
                "Geo_01_Datum_Grid_And_Chalk",
                "Geo_04_Opening_Specs_And_Swings",
                "Sys_04_Subfloor_Deck_4x8",
                "Sys_10_Inner_Room_Wall_Shells",
            },
            (cx, cy, 0.95),
            span * 1.48,
            -0.76,
            0.48,
        ),
        (
            "Stage_6_Outer_Shells_And_Roof",
            {
                "Sys_01_Footings_And_StemWall",
                "Sys_08_Outer_Sheathing",
                "Sys_09_Outer_Continuous_XPS",
                "Sys_10_Inner_Room_Wall_Shells",
                "Sys_11_Inner_Ceiling_Shells",
                "Sys_12_Openings_Glazing",
            },
            (cx, cy, 1.20),
            span * 1.58,
            -0.78,
            0.38,
        ),
        (
            "Stage_7_BIM_Room_Spaces",
            {
                "Geo_01_Datum_Grid_And_Chalk",
                "Geo_04_Opening_Specs_And_Swings",
                "Sys_04_Subfloor_Deck_4x8",
                "Sys_13_BIM_Room_Spaces",
            },
            (cx, cy, 0.95),
            span * 1.48,
            -0.76,
            0.48,
        ),
    )

    stage_views: list[SavedView] = []
    for v_name, vis_set, tgt, dist, yaw, pitch in stages:
        stage_views.append(
            SavedView(
                name=v_name,
                target=tgt,
                distance=dist,
                yaw=yaw,
                pitch=pitch,
                fov_deg=45.0,
                perspective=True,
                hidden_layers=hidden_except(vis_set),
                style=style_dict,
                section={"active": None, "planes_shown": False, "cuts_shown": True},
                shadows=shadow_dict,
                folder=stage_folder,
            )
        )

    scene.saved_views = stage_views + list(scene.saved_views)
    return [sv.name for sv in stage_views]


def _try_export_ingetrazo(cabin: CompiledCabinSystem, out_dir: Path) -> dict[str, object] | None:
    """Export an IngeTrazo ``.igz`` & ``.glb`` grouped by sequential system layers."""
    try:
        from PySide6.QtGui import QVector3D

        from phiarchitect.fabrica.ingetrazo_kit import (
            add_foundation_datum_layers,
            attach_inspection_pack,
            ensure_offscreen_qt,
            scaffold_material_layers,
        )
    except ImportError:
        return None

    ensure_offscreen_qt()
    from core.bim import quantities_csv
    from core.group import Group, world_mesh
    from core.layers import Layer
    from core.materials import Material
    from core.scene import Scene
    from core.solids import solid_report
    from core.takeoff import takeoff
    from formats.gltf import save_glb
    from formats.ifc import save_ifc
    from formats.igz import save_scene

    storeys = cabin_bim_storeys(cabin.config)
    scene = Scene()
    scene.ifc_project = {
        "name": cabin.config.title,
        "description": cabin.foundation_model.description,
        "project_type": "Architectural_Systems_Testbed",
        "spatial": {
            "site": {"id": "SITE-01", "name": cabin.config.base.site_datum.name},
            "building": {"id": "BLDG-01", "name": cabin.config.name},
            "storeys": [s.to_dict() for s in storeys],
        },
    }
    datum_layer, sketch_layer = add_foundation_datum_layers(scene, cabin.foundation_model)
    mat_map, layer_map = scaffold_material_layers(scene, CORE_ARCHITECTURAL_MATERIALS)
    geo_layers = _add_base_geometry_and_openings_layers(scene, cabin)

    # Register translucent BIM room-space materials so IfcSpace volumes read cleanly in Stage 7
    space_mats: dict[str, Material] = {}
    for r_slug, m_name, rgb in (
        ("main_studio", "BIM_Space_Studio_101", (0.18, 0.72, 0.62)),
        ("bath_entry", "BIM_Space_Bath_102", (0.92, 0.52, 0.34)),
        ("sleeping_nook", "BIM_Space_Nook_103", (0.62, 0.44, 0.88)),
    ):
        s_mat = Material(name=m_name, color=rgb, opacity=0.30)
        scene.materials[m_name] = s_mat
        space_mats[f"space_{r_slug}"] = s_mat

    if "02_Cabin_Systems" not in scene.layer_folders:
        scene.layer_folders.append("02_Cabin_Systems")

    sys_layers = (
        ("Sys_01_Footings_And_StemWall", (0.52, 0.52, 0.50)),
        ("Sys_02_Sills_And_Girder", (0.68, 0.44, 0.22)),
        ("Sys_03_Floor_Joist_Platform", (0.78, 0.56, 0.30)),
        ("Sys_04_Subfloor_Deck_4x8", (0.72, 0.58, 0.38)),
        ("Sys_05_Bearing_Wall_Frame", (0.85, 0.56, 0.24)),
        ("Sys_06_NonBearing_Wall_Frame", (0.52, 0.60, 0.70)),
        ("Sys_07_Ceiling_And_Roof_Frame", (0.88, 0.66, 0.32)),
        ("Sys_08_Outer_Sheathing", (0.64, 0.43, 0.26)),
        ("Sys_09_Outer_Continuous_XPS", (0.20, 0.62, 0.76)),
        ("Sys_10_Inner_Room_Wall_Shells", (0.22, 0.72, 0.62)),
        ("Sys_11_Inner_Ceiling_Shells", (0.36, 0.80, 0.70)),
        ("Sys_12_Openings_Glazing", (0.55, 0.85, 0.92)),
        ("Sys_13_BIM_Room_Spaces", (0.62, 0.48, 0.88)),
    )
    for lname, rgb in sys_layers:
        scene.layers.append(
            Layer(
                name=lname,
                visible=True,
                locked=False,
                color=rgb,
                folder="02_Cabin_Systems",
                printable=True,
            )
        )

    def qvec(plane: DatumPlane, u: float, v: float, w: float) -> QVector3D:
        origin, u_ax, v_ax, n_ax = plane_frame(plane)
        return QVector3D(
            origin[0] + u * u_ax[0] + v * v_ax[0] + w * n_ax[0],
            origin[1] + u * u_ax[1] + v * v_ax[1] + w * n_ax[1],
            origin[2] + u * u_ax[2] + v * v_ax[2] + w * n_ax[2],
        )

    igz_watertight = 0
    for op in (*cabin.foundation_model.solids, *cabin.room_space_solids):
        btag = classify_bim_tag(op, cabin)
        sys_layer = btag.system_layer
        if btag.ifc_class == "IfcSpace":
            mat_obj = space_mats.get(op.name) or mat_map[op.material_slug]
            mat_layer = sys_layer
        else:
            mat_obj = mat_map[op.material_slug]
            mat_layer = layer_map[op.material_slug]

        group = Group(name=op.name)
        group.layer = sys_layer
        group.definition = btag.object_type
        group.ifc = btag.to_ingetrazo_ifc(op.name)
        group.ext = {
            "fabrica": {
                "role": btag.role,
                "system_layer": sys_layer,
                "object_type": btag.object_type,
                "storey_id": btag.storey.id,
                "storey_name": btag.storey.name,
                "is_external": btag.is_external,
                "load_bearing": btag.load_bearing,
            }
        }
        plane = op.sketch.plane
        w0, w1 = min(0.0, op.depth_m), max(0.0, op.depth_m)
        outer = _ensure_ccw(op.sketch.outer)
        holes = tuple(_ensure_cw(h) for h in op.sketch.holes)

        _, u_ax, v_ax, n_ax = plane_frame(plane)
        cx = u_ax[1] * v_ax[2] - u_ax[2] * v_ax[1]
        cy = u_ax[2] * v_ax[0] - u_ax[0] * v_ax[2]
        cz = u_ax[0] * v_ax[1] - u_ax[1] * v_ax[0]
        rh = (cx * n_ax[0] + cy * n_ax[1] + cz * n_ax[2]) > 0.0

        face_attrs = mat_obj.face_attrs()
        mesh = group.mesh

        def paint(loop: list[QVector3D], hole_loops: list[list[QVector3D]] | None = None) -> None:
            face = mesh.add_face(loop, hole_loops or None)
            if face is not None:
                face.attrs.update(face_attrs)
                face.attrs["layer"] = mat_layer

        ow0 = [qvec(plane, u, v, w0) for u, v in outer]
        ow1 = [qvec(plane, u, v, w1) for u, v in outer]
        hw0 = [[qvec(plane, u, v, w0) for u, v in h] for h in holes]
        hw1 = [[qvec(plane, u, v, w1) for u, v in h] for h in holes]
        if rh:
            paint(list(reversed(ow0)), [list(reversed(h)) for h in hw0])
            paint(ow1, hw1)
        else:
            paint(ow0, hw0)
            paint(list(reversed(ow1)), [list(reversed(h)) for h in hw1])

        for ring in (outer, *holes):
            m_len = len(ring)
            for idx in range(m_len):
                u0, v0 = ring[idx]
                u1, v1 = ring[(idx + 1) % m_len]
                p00, p10 = qvec(plane, u0, v0, w0), qvec(plane, u1, v1, w0)
                p11, p01 = qvec(plane, u1, v1, w1), qvec(plane, u0, v0, w1)
                quad = [p00, p10, p11, p01] if rh else [p00, p01, p11, p10]
                paint(quad)

        scene.groups.append(group)
        ok, vol = solid_report(world_mesh(group))
        if not ok or vol is None or vol <= 0.0:
            raise RuntimeError(f"IngeTrazo solid_report failed on {op.name}: ok={ok}, vol={vol}")
        igz_watertight += 1

    attach_inspection_pack(
        scene,
        cabin.foundation_model,
        {
            "plan_cc": {
                "label": "Plan C-C Walls (Z=1.20m)",
                "normal": [0.0, 0.0, 1.0],
                "d": 1.20,
                "active": True,
            },
            "floor_dd": {
                "label": "Floor Joists D-D (Z=-0.14m)",
                "normal": [0.0, 0.0, 1.0],
                "d": -0.14,
                "active": True,
            },
            "section_aa": {
                "label": "Longitudinal A-A (Y=2.40m)",
                "normal": [0.0, 1.0, 0.0],
                "d": 2.40,
                "active": True,
            },
            "section_bb": {
                "label": "Cross B-B (X=3.60m)",
                "normal": [1.0, 0.0, 0.0],
                "d": 3.60,
                "active": True,
            },
        },
        datum_layer=datum_layer,
        sketch_layer=sketch_layer,
        section_cut_width=4.0,
    )

    # Ensure non-stage overview/section views hide Geo_* wireframes and translucent IfcSpace boxes
    for sv in scene.saved_views:
        for gl in (*geo_layers, "Sys_13_BIM_Room_Spaces"):
            if gl not in sv.hidden_layers:
                sv.hidden_layers.append(gl)

    stage_names = _register_stage_views(
        scene,
        cabin,
        geo_layers,
        [s[0] for s in sys_layers],
        datum_layer,
        sketch_layer,
    )

    igz_path = out_dir / "cabin_systems.igz"
    glb_path = out_dir / "cabin_systems.glb"
    ifc4_path = out_dir / "cabin_systems_ifc4.ifc"
    ifc4x3_path = out_dir / "cabin_systems_ifc4x3.ifc"
    takeoff_json_path = out_dir / "cabin_takeoff.json"
    takeoff_csv_path = out_dir / "cabin_takeoff.csv"

    save_scene(scene, igz_path)
    save_glb(scene, glb_path)
    ifc4_count = save_ifc(scene, ifc4_path, project_name=cabin.config.title, schema="IFC4")
    ifc4x3_count = save_ifc(
        scene, ifc4x3_path, project_name=cabin.config.title, schema="IFC4X3_ADD2"
    )
    takeoff_payload = takeoff(scene, document=igz_path.name)
    takeoff_json_path.write_text(json.dumps(takeoff_payload, indent=2) + "\n", encoding="utf-8")
    takeoff_csv_path.write_text(quantities_csv(scene), encoding="utf-8")

    return {
        "igz_path": str(igz_path),
        "glb_path": str(glb_path),
        "ifc4_path": str(ifc4_path),
        "ifc4x3_path": str(ifc4x3_path),
        "takeoff_json_path": str(takeoff_json_path),
        "takeoff_csv_path": str(takeoff_csv_path),
        "ingetrazo_solid_verified": igz_watertight,
        "ifc4_exported_elements": ifc4_count,
        "ifc4x3_exported_elements": ifc4x3_count,
        "takeoff_element_count": len(takeoff_payload["elements"]),
        "stage_views": stage_names,
    }


def main() -> None:
    """Compile the cabin system specimen, run lint/impact checks, and write SVG/JSON/.igz."""
    out_dir = PROJ_DIR / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    baseline = compile_cabin_system(build_cabin_system_config())
    description = describe_cabin_system(baseline)
    findings = [f.to_dict() for f in lint_cabin_system(baseline)]

    revised = compile_cabin_system(build_cabin_system_config(partition_spine_x_m=9.0 * FOOT_M))
    impact = impact_cabin_system(
        baseline,
        revised,
        locked=(
            "south_bearing",
            "north_bearing",
            "west_end",
            "east_end",
            "outer_structural_sheathing",
            "outer_continuous_xps",
        ),
    )

    svg_path = out_dir / "cabin_systems_plan.svg"
    svg_path.write_text(render_cabin_plan_svg(baseline, cut_z_m=1.20), encoding="utf-8")

    igz_meta = _try_export_ingetrazo(baseline, out_dir)

    report = {
        "describe": description,
        "lint_findings": findings,
        "space_plan_shift_impact": impact,
        "artifacts": {
            "plan_section_svg": str(svg_path),
            "ingetrazo": igz_meta,
        },
    }
    report_path = out_dir / "cabin_systems_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["describe"]["areas_m2"], indent=2))
    print(f"Wall sticks: {report['describe']['total_framing_sticks']}")
    print(f"Floor sticks: {report['describe']['foundation_and_floor']['floor_framing_sticks']}")
    print(f"Roof sticks: {report['describe']['ceiling_and_roof']['roof_framing_sticks']}")
    print(
        f"3D solids: {baseline.metrics.watertight_count}/{baseline.metrics.solid_count} watertight"
    )
    print(f"Lint findings: {len(findings)}")
    if igz_meta:
        print(f"IngeTrazo pack written: {igz_meta['igz_path']}")


if __name__ == "__main__":
    main()
