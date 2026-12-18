"""Build IngeTrazo ``.igz``, ``.igmat``, ``.glb``, and BIM takeoff metrics.

Run with IngeTrazo's Python 3.11 environment inside the sandbox:
    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/material-sections/build_ingetrazo.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJ_DIR = Path(__file__).resolve().parent
FAB_ROOT = PROJ_DIR.parents[1]
FAB_SRC = FAB_ROOT / "src"
INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")

for p in (str(FAB_SRC), str(PROJ_DIR), str(INGETRAZO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from PySide6.QtGui import QVector3D  # noqa: E402
from specimens import (  # noqa: E402
    SECTION_PRESETS,
    build_coupon_matrix_model,
    build_tectonic_junction_model,
    build_wood_samples_model,
)

from phiarchitect.fabrica.foundation import (  # noqa: E402
    DatumPlane,
    FoundationModel,
    SolidOp,
    _ensure_ccw,
    _ensure_cw,
    plane_frame,
)
from phiarchitect.fabrica.ingetrazo_kit import (  # noqa: E402
    add_foundation_datum_layers,
    attach_inspection_pack,
    ensure_offscreen_qt,
    scaffold_material_layers,
)
from phiarchitect.fabrica.materials import (  # noqa: E402
    ALL_MATERIALS,
    CORE_ARCHITECTURAL_MATERIALS,
    FINE_WOOD_MATERIALS,
    to_fcmat_yaml,
    to_ingetrazo_dict,
)


def _qvec(plane: DatumPlane, u: float, v: float, w: float) -> QVector3D:
    origin, u_ax, v_ax, n_ax = plane_frame(plane)
    return QVector3D(
        origin[0] + u * u_ax[0] + v * v_ax[0] + w * n_ax[0],
        origin[1] + u * u_ax[1] + v * v_ax[1] + w * n_ax[1],
        origin[2] + u * u_ax[2] + v * v_ax[2] + w * n_ax[2],
    )


def _add_solid_group(scene: object, op: SolidOp, mat_obj: object, layer_name: str) -> object:
    from core.group import Group

    group = Group(name=op.name)
    group.layer = layer_name
    group.ifc = {
        "class": op.ifc_class,
        "name": op.name,
        "material": mat_obj.name,
    }
    group.ext = {
        "fabrica": {
            "material_slug": op.material_slug,
            "sketch_name": op.sketch.name,
            "plane": op.sketch.plane.to_dict(),
            "depth_m": op.depth_m,
            "operation_note": op.operation_note,
        }
    }

    plane = op.sketch.plane
    w0 = min(0.0, op.depth_m)
    w1 = max(0.0, op.depth_m)
    outer = _ensure_ccw(op.sketch.outer)
    holes = tuple(_ensure_cw(h) for h in op.sketch.holes)

    # Right-handed vs left-handed plane frame determines cap winding
    _, u_ax, v_ax, n_ax = plane_frame(plane)
    cx = u_ax[1] * v_ax[2] - u_ax[2] * v_ax[1]
    cy = u_ax[2] * v_ax[0] - u_ax[0] * v_ax[2]
    cz = u_ax[0] * v_ax[1] - u_ax[1] * v_ax[0]
    rh = (cx * n_ax[0] + cy * n_ax[1] + cz * n_ax[2]) > 0.0

    face_attrs = mat_obj.face_attrs()
    mesh = group.mesh

    def paint_face(loop: list[QVector3D], hole_loops: list[list[QVector3D]] | None = None) -> None:
        face = mesh.add_face(loop, hole_loops or None)
        if face is not None:
            face.attrs.update(face_attrs)
            face.attrs["layer"] = layer_name

    # Bottom cap (outward normal = -n_ax) and Top cap (outward normal = +n_ax)
    outer_w0 = [_qvec(plane, u, v, w0) for u, v in outer]
    outer_w1 = [_qvec(plane, u, v, w1) for u, v in outer]
    holes_w0 = [[_qvec(plane, u, v, w0) for u, v in h] for h in holes]
    holes_w1 = [[_qvec(plane, u, v, w1) for u, v in h] for h in holes]

    if rh:
        paint_face(list(reversed(outer_w0)), [list(reversed(h)) for h in holes_w0])
        paint_face(outer_w1, holes_w1)
    else:
        paint_face(outer_w0, holes_w0)
        paint_face(list(reversed(outer_w1)), [list(reversed(h)) for h in holes_w1])

    # Side quads for outer boundary and every inner hole
    loops_2d = (outer, *holes)
    for ring in loops_2d:
        n = len(ring)
        for i in range(n):
            u0, v0 = ring[i]
            u1, v1 = ring[(i + 1) % n]
            p00 = _qvec(plane, u0, v0, w0)
            p10 = _qvec(plane, u1, v1, w0)
            p11 = _qvec(plane, u1, v1, w1)
            p01 = _qvec(plane, u0, v0, w1)
            quad = [p00, p10, p11, p01] if rh else [p00, p01, p11, p10]
            paint_face(quad)

    scene.groups.append(group)
    return group


def build_scene_for_model(model: FoundationModel, out_dir: Path) -> dict[str, Any]:
    """Build an IngeTrazo Inspection Pack, exporting ``.igz``, ``.glb``, and takeoff metrics."""
    from core.group import world_mesh
    from core.scene import Scene
    from core.solids import solid_report
    from core.takeoff import takeoff
    from formats.gltf import save_glb
    from formats.igz import save_scene

    scene = Scene()
    scene.ifc_project = {
        "name": model.title,
        "description": model.description,
        "spatial": {
            "site": "Fabrica Material Lab",
            "building": model.name,
            "storeys": [{"id": "S0", "name": "Datum Level 0"}],
        },
    }

    datum_layer, sketch_layer = add_foundation_datum_layers(scene, model)
    used_slugs = {op.material_slug for op in model.solids}
    mat_subset = (
        {slug: ALL_MATERIALS[slug] for slug in ALL_MATERIALS if slug in used_slugs}
        if not used_slugs.issubset(CORE_ARCHITECTURAL_MATERIALS)
        else CORE_ARCHITECTURAL_MATERIALS
    )
    mat_registry, layer_by_slug = scaffold_material_layers(scene, mat_subset)

    solid_audits: list[dict[str, Any]] = []
    for op in model.solids:
        mat_obj = mat_registry[op.material_slug]
        grp = _add_solid_group(scene, op, mat_obj, layer_by_slug[op.material_slug])
        ok, vol = solid_report(world_mesh(grp))
        if not ok or vol is None or vol <= 0.0:
            raise RuntimeError(f"IngeTrazo solid_report failed for {op.name}: ok={ok}, vol={vol}")
        solid_audits.append(
            {
                "name": op.name,
                "material_slug": op.material_slug,
                "ifc_class": op.ifc_class,
                "layer": grp.layer,
                "is_solid": bool(ok),
                "volume_m3": round(float(vol), 6),
            }
        )

    presets = SECTION_PRESETS.get(model.name, {})
    saved_views = attach_inspection_pack(
        scene,
        model,
        presets,
        datum_layer=datum_layer,
        sketch_layer=sketch_layer,
        section_cut_width=5.0,
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    igz_path = out_dir / f"{model.name}.igz"
    glb_path = out_dir / f"{model.name}.glb"
    save_scene(scene, igz_path)
    save_glb(scene, glb_path)

    tk = takeoff(scene, document=igz_path.name)
    return {
        "model_name": model.name,
        "igz_path": str(igz_path),
        "glb_path": str(glb_path),
        "solid_count": len(solid_audits),
        "watertight_count": sum(1 for s in solid_audits if s["is_solid"]),
        "total_volume_m3": round(sum(s["volume_m3"] for s in solid_audits), 6),
        "solids": solid_audits,
        "takeoff": tk,
        "layer_folders": list(getattr(scene, "layer_folders", [])),
        "scene_folders": list(getattr(scene, "scene_folders", [])),
        "section_planes": [sp.to_dict() for sp in scene.section_planes],
        "saved_views": saved_views,
    }


def main() -> None:
    """Generate IngeTrazo Inspection Packs, shared .igmat library, GLBs, and takeoff JSON."""
    ensure_offscreen_qt()
    from core.materials import Material
    from formats.igmat import save_materials

    out_dir = PROJ_DIR / "outputs" / "ingetrazo"
    out_dir.mkdir(parents=True, exist_ok=True)
    tier1_mat_dir = PROJ_DIR / "materials"
    tier1_mat_dir.mkdir(parents=True, exist_ok=True)

    # Export shared .igmat material library for all 8 architectural solids (cache + Tier 1)
    igmat_path = out_dir / "fabrica_architectural_solids.igmat"
    tier1_igmat_path = tier1_mat_dir / "fabrica_architectural_solids.igmat"
    igmat_mats = [
        Material.from_dict(to_ingetrazo_dict(spec)["material"])
        for spec in CORE_ARCHITECTURAL_MATERIALS.values()
    ]
    igmat_res = save_materials(igmat_path, igmat_mats)
    save_materials(tier1_igmat_path, igmat_mats)

    # Also export graduated Pacioli fine-wood .igmat + .FCMat cards to Tier-1 materials/
    fine_igmat_path = tier1_mat_dir / "fabrica_fine_woods.igmat"
    fine_igmat_mats = [
        Material.from_dict(to_ingetrazo_dict(spec)["material"])
        for spec in FINE_WOOD_MATERIALS.values()
    ]
    save_materials(fine_igmat_path, fine_igmat_mats)
    for slug, spec in FINE_WOOD_MATERIALS.items():
        (tier1_mat_dir / f"{slug}.FCMat").write_text(to_fcmat_yaml(spec), encoding="utf-8")

    coupons_report = build_scene_for_model(build_coupon_matrix_model(), out_dir)
    junction_report = build_scene_for_model(build_tectonic_junction_model(), out_dir)
    wood_report = build_scene_for_model(build_wood_samples_model(), out_dir)

    metrics = {
        "ingetrazo_root": str(INGETRAZO_ROOT),
        "igmat_path": str(igmat_path),
        "tier1_igmat_path": str(tier1_igmat_path),
        "fine_woods_igmat_path": str(fine_igmat_path),
        "igmat_result": igmat_res,
        "models": {
            "material_coupons": coupons_report,
            "tectonic_junction": junction_report,
            "wood_samples": wood_report,
        },
    }
    metrics_path = out_dir / "ingetrazo_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Wrote {metrics_path}")
    print(f"Wrote {tier1_igmat_path}")
    print(f"Wrote {fine_igmat_path}")
    print(
        f"coupons: {coupons_report['watertight_count']}/{coupons_report['solid_count']} solids, "
        f"vol={coupons_report['total_volume_m3']} m3, "
        f"saved_views={len(coupons_report['saved_views'])}"
    )
    print(
        f"tectonic_junction: {junction_report['watertight_count']}/"
        f"{junction_report['solid_count']} solids, vol={junction_report['total_volume_m3']} m3, "
        f"saved_views={len(junction_report['saved_views'])}"
    )
    print(
        f"wood_samples: {wood_report['watertight_count']}/{wood_report['solid_count']} solids, "
        f"vol={wood_report['total_volume_m3']} m3, "
        f"saved_views={len(wood_report['saved_views'])}"
    )


if __name__ == "__main__":
    main()
