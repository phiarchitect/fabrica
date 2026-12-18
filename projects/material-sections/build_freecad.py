"""Build FreeCAD parametric .FCStd models, .FCMat cards, B-Rep boolean sections, and renders.

Run via Maker's headless xvfb runner (requires ``BypassSandbox: true``):
    /home/phi/PROJECTS/phi-WORKS/maker/scripts/run_freecad.sh \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/material-sections/build_freecad.py
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
FAB_ROOT = PROJ_DIR.parents[1]
FAB_SRC = FAB_ROOT / "src"

for p in (str(FAB_SRC), str(PROJ_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import FreeCAD  # noqa: E402
import FreeCADGui  # noqa: E402

FreeCADGui.showMainWindow()

import Part  # noqa: E402
import Sketcher  # noqa: E402
from specimens import build_coupon_matrix_model, build_tectonic_junction_model  # noqa: E402

from phiarchitect.fabrica.foundation import DatumPlane, FoundationModel, SolidOp  # noqa: E402
from phiarchitect.fabrica.materials import (  # noqa: E402
    CORE_ARCHITECTURAL_MATERIALS,
    get_material,
    to_fcmat_yaml,
)

try:
    import phi_works.maker.render as maker_render
except Exception:
    maker_render = None

MM_PER_M = 1000.0


def _sketch_placement(plane: DatumPlane) -> FreeCAD.Placement:
    off = plane.offset_m * MM_PER_M
    if plane.axis == "XY":
        return FreeCAD.Placement(FreeCAD.Vector(0.0, 0.0, off), FreeCAD.Rotation())
    if plane.axis == "XZ":
        return FreeCAD.Placement(
            FreeCAD.Vector(0.0, off, 0.0),
            FreeCAD.Rotation(FreeCAD.Vector(1.0, 0.0, 0.0), 90.0),
        )
    # YZ: local X -> +Y, local Y -> +Z, local Z -> +X
    rot_yz = FreeCAD.Rotation(
        FreeCAD.Matrix(
            0.0, 0.0, 1.0, 0.0,
            1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 1.0,
        )
    )
    return FreeCAD.Placement(FreeCAD.Vector(off, 0.0, 0.0), rot_yz)


def _extrude_dir(plane: DatumPlane, depth_m: float) -> tuple[FreeCAD.Vector, float]:
    sign = 1.0 if depth_m >= 0.0 else -1.0
    length_mm = abs(depth_m) * MM_PER_M
    if plane.axis == "XY":
        return FreeCAD.Vector(0.0, 0.0, sign), length_mm
    if plane.axis == "XZ":
        return FreeCAD.Vector(0.0, sign, 0.0), length_mm
    return FreeCAD.Vector(sign, 0.0, 0.0), length_mm


def _populate_sketch(sketch: object, op: SolidOp) -> None:
    loops = (op.sketch.outer, *op.sketch.holes)
    for loop in loops:
        n = len(loop)
        if n < 3:
            continue
        start_idx = sketch.GeometryCount
        for i in range(n):
            u0, v0 = loop[i]
            u1, v1 = loop[(i + 1) % n]
            p0 = FreeCAD.Vector(u0 * MM_PER_M, v0 * MM_PER_M, 0.0)
            p1 = FreeCAD.Vector(u1 * MM_PER_M, v1 * MM_PER_M, 0.0)
            sketch.addGeometry(Part.LineSegment(p0, p1), False)
        for i in range(n):
            g_cur = start_idx + i
            g_nxt = start_idx + ((i + 1) % n)
            sketch.addConstraint(Sketcher.Constraint("Coincident", g_cur, 2, g_nxt, 1))


def _style_view_object(obj: object, material_slug: str) -> None:
    spec = get_material(material_slug)
    vo = getattr(obj, "ViewObject", None)
    if vo is None:
        return
    r, g, b = spec.surface.base_color
    vo.ShapeColor = (float(r), float(g), float(b))
    vo.Transparency = int(round((1.0 - spec.surface.opacity) * 100.0))


def _attach_material_metadata(obj: object, material_slug: str) -> None:
    spec = get_material(material_slug)
    if not hasattr(obj, "FabricaMaterial"):
        obj.addProperty(
            "App::PropertyString", "FabricaMaterial", "Fabrica", "Canonical material slug"
        )
    if not hasattr(obj, "FabricaDensity"):
        obj.addProperty("App::PropertyFloat", "FabricaDensity", "Fabrica", "Density in kg/m^3")
    if not hasattr(obj, "FabricaIfcClass"):
        obj.addProperty("App::PropertyString", "FabricaIfcClass", "Fabrica", "IFC4 class")
    obj.FabricaMaterial = spec.slug
    obj.FabricaDensity = float(spec.physical.density_kg_m3)
    obj.FabricaIfcClass = spec.ifc_class


def _populate_varset(doc: object, model: FoundationModel) -> object:
    vs = doc.addObject("App::VarSet", "Vars")
    vs.Label = "Parameters"
    for p in model.parameters.params:
        prop_type = "App::PropertyLength" if p.unit == "m" else "App::PropertyFloat"
        val = p.value * MM_PER_M if p.unit == "m" else float(p.value)
        vs.addProperty(prop_type, p.name, p.group, p.description)
        setattr(vs, p.name, val)
    return vs


def _export_fcmat_cards(mat_dir: Path) -> list[str]:
    mat_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for slug, spec in CORE_ARCHITECTURAL_MATERIALS.items():
        card_path = mat_dir / f"{slug}.FCMat"
        card_path.write_text(to_fcmat_yaml(spec), encoding="utf-8")
        written.append(str(card_path))
    return written


def _render_view(
    doc: object,
    png_path: Path,
    view_type: str = "Isometric",
    camera_type: str = "Perspective",
) -> None:
    gui_doc = FreeCADGui.getDocument(doc.Name)
    if gui_doc is None:
        return
    if maker_render is not None:
        maker_render.render_single_view(
            gui_doc,
            str(png_path),
            view_type=view_type,
            width=1440,
            height=900,
            bg_type="White",
            camera_type=camera_type,
        )
    else:
        view = gui_doc.activeView()
        view.viewIsometric()
        view.fitAll()
        png_path.parent.mkdir(parents=True, exist_ok=True)
        view.saveImage(str(png_path), 1440, 900, "White")


def _save_doc(doc: object, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if maker_render is not None:
        maker_render.save_model(doc, str(path), camera_type="Perspective")
    else:
        doc.saveAs(str(path))


def _close_doc(doc: object) -> None:
    if maker_render is not None:
        maker_render.close_model(doc)
    else:
        FreeCAD.closeDocument(doc.Name)


def _build_master_model(
    model: FoundationModel,
    out_dir: Path,
    renders_dir: Path,
) -> dict[str, object]:
    doc_name = f"Fabrica_{model.name}"
    doc = FreeCAD.newDocument(doc_name)
    _populate_varset(doc, model)

    grp_sketches = doc.addObject("App::DocumentObjectGroup", "Foundation_Sketches")
    grp_sketches.Label = "00_Foundation_Sketches"
    grp_solids = doc.addObject("App::DocumentObjectGroup", "Solids")
    grp_solids.Label = "01_Solids"

    solid_objs: list[tuple[SolidOp, object]] = []
    solid_metrics: list[dict[str, object]] = []

    for op in model.solids:
        sk = doc.addObject("Sketcher::SketchObject", op.sketch.name)
        sk.Label = op.sketch.name
        sk.Placement = _sketch_placement(op.sketch.plane)
        sk.MapMode = "Deactivated"
        _populate_sketch(sk, op)
        grp_sketches.addObject(sk)
        if getattr(sk, "ViewObject", None) is not None:
            sk.ViewObject.Visibility = False

        ext = doc.addObject("Part::Extrusion", op.name)
        ext.Label = op.name
        ext.Base = sk
        ext.DirMode = "Custom"
        ext.Dir, ext.LengthFwd = _extrude_dir(op.sketch.plane, op.depth_m)
        ext.Solid = True
        ext.Symmetric = False
        _attach_material_metadata(ext, op.material_slug)
        _style_view_object(ext, op.material_slug)
        grp_solids.addObject(ext)
        solid_objs.append((op, ext))

    doc.recompute()

    tot_vol_m3 = 0.0
    tot_area_m2 = 0.0
    tot_mass_kg = 0.0
    valid_count = 0

    for op, obj in solid_objs:
        shape = obj.Shape
        is_valid = bool(shape.isValid()) and shape.Volume > 0.0
        if is_valid:
            valid_count += 1
        vol_m3 = float(shape.Volume) / 1e9
        area_m2 = float(shape.Area) / 1e6
        spec = get_material(op.material_slug)
        mass_kg = vol_m3 * spec.physical.density_kg_m3
        tot_vol_m3 += vol_m3
        tot_area_m2 += area_m2
        tot_mass_kg += mass_kg
        solid_metrics.append(
            {
                "name": op.name,
                "material_slug": op.material_slug,
                "ifc_class": op.ifc_class,
                "is_valid": is_valid,
                "volume_m3": round(vol_m3, 6),
                "surface_area_m2": round(area_m2, 6),
                "mass_kg": round(mass_kg, 4),
            }
        )

    fcstd_path = out_dir / f"{model.name}.FCStd"
    png_path = renders_dir / f"{model.name}_iso.png"
    _render_view(doc, png_path, view_type="Isometric")
    _save_doc(doc, fcstd_path)

    result = {
        "model_name": model.name,
        "fcstd_path": str(fcstd_path),
        "render_iso": str(png_path),
        "solid_count": len(solid_metrics),
        "valid_count": valid_count,
        "total_volume_m3": round(tot_vol_m3, 6),
        "total_surface_area_m2": round(tot_area_m2, 6),
        "total_mass_kg": round(tot_mass_kg, 4),
        "solids": solid_metrics,
        "section_cuts": [],
    }
    _close_doc(doc)
    return result


def _build_boolean_section_doc(
    model: FoundationModel,
    cut_name: str,
    cutter_box: Part.Shape,
    out_dir: Path,
    renders_dir: Path,
    view_type: str = "Isometric",
) -> dict[str, object]:
    """Build a true B-Rep Boolean-sliced section .FCStd + snapshot PNG."""
    doc = FreeCAD.newDocument(f"Section_{model.name}_{cut_name}")
    grp = doc.addObject("App::DocumentObjectGroup", "Section_Solids")
    grp.Label = f"Section_{cut_name}"

    kept_solids: list[dict[str, object]] = []
    for op in model.solids:
        sk = doc.addObject("Sketcher::SketchObject", f"sk_{op.name}")
        sk.Placement = _sketch_placement(op.sketch.plane)
        sk.MapMode = "Deactivated"
        _populate_sketch(sk, op)
        if getattr(sk, "ViewObject", None) is not None:
            sk.ViewObject.Visibility = False

        ext = doc.addObject("Part::Extrusion", f"raw_{op.name}")
        ext.Base = sk
        ext.DirMode = "Custom"
        ext.Dir, ext.LengthFwd = _extrude_dir(op.sketch.plane, op.depth_m)
        ext.Solid = True
        doc.recompute()

        cut_shape = ext.Shape.cut(cutter_box)
        doc.removeObject(ext.Name)
        doc.removeObject(sk.Name)

        if cut_shape.isNull() or cut_shape.Volume <= 1.0:
            continue

        feat = doc.addObject("Part::Feature", f"{op.name}_cut")
        feat.Label = op.name
        feat.Shape = cut_shape
        _attach_material_metadata(feat, op.material_slug)
        _style_view_object(feat, op.material_slug)
        grp.addObject(feat)
        kept_solids.append(
            {
                "name": op.name,
                "material_slug": op.material_slug,
                "kept_volume_m3": round(float(cut_shape.Volume) / 1e9, 6),
            }
        )

    doc.recompute()
    fcstd_path = out_dir / f"{model.name}_{cut_name}.FCStd"
    png_path = renders_dir / f"{model.name}_{cut_name}.png"
    _render_view(doc, png_path, view_type=view_type, camera_type="Orthographic")
    _save_doc(doc, fcstd_path)
    _close_doc(doc)
    return {
        "cut_name": cut_name,
        "fcstd_path": str(fcstd_path),
        "render_png": str(png_path),
        "kept_solid_count": len(kept_solids),
        "kept_solids": kept_solids,
    }


def main() -> None:
    """Build all FreeCAD .FCMat cards, .FCStd models, boolean sections, and renders."""
    out_dir = PROJ_DIR / "outputs" / "freecad"
    mat_dir = out_dir / "materials"
    renders_dir = out_dir / "renders"

    fcmat_paths = _export_fcmat_cards(mat_dir)

    coupons_model = build_coupon_matrix_model()
    junction_model = build_tectonic_junction_model()

    coupons_res = _build_master_model(coupons_model, out_dir, renders_dir)
    junction_res = _build_master_model(junction_model, out_dir, renders_dir)

    # Boolean section cuts using half-space Part.makeBox cutters (mm)
    # 1. Coupons horizontal cut at Z = 90 mm (removes Z > 90 mm)
    c_cut_z90 = Part.makeBox(10000.0, 10000.0, 5000.0, FreeCAD.Vector(-2000.0, -2000.0, 90.0))
    coupons_res["section_cuts"].append(
        _build_boolean_section_doc(coupons_model, "section_z90", c_cut_z90, out_dir, renders_dir)
    )

    # 2. Tectonic junction Section A-A: removes X > 650 mm (shows window/wall/slab/beam end-grain)
    j_cut_aa = Part.makeBox(5000.0, 10000.0, 10000.0, FreeCAD.Vector(650.0, -2000.0, -2000.0))
    junction_res["section_cuts"].append(
        _build_boolean_section_doc(
            junction_model, "section_AA", j_cut_aa, out_dir, renders_dir, view_type="Right"
        )
    )

    # 3. Tectonic junction Section B-B: removes Y > 900 mm (slices steel W-flange, post, beam)
    j_cut_bb = Part.makeBox(10000.0, 5000.0, 10000.0, FreeCAD.Vector(-2000.0, 900.0, -2000.0))
    junction_res["section_cuts"].append(
        _build_boolean_section_doc(
            junction_model, "section_BB", j_cut_bb, out_dir, renders_dir, view_type="Rear"
        )
    )

    # 4. Tectonic junction Oblique 45 deg: removes dot(p, (1,1,0)/sqrt(2)) > 1250 mm
    d_off = 1250.0
    c45 = math.cos(math.radians(45.0))
    s45 = math.sin(math.radians(45.0))
    j_cut_oblique = Part.makeBox(8000.0, 8000.0, 8000.0)
    j_cut_oblique.Placement = FreeCAD.Placement(
        FreeCAD.Vector(d_off * c45, d_off * s45, -2000.0)
        + FreeCAD.Vector(4000.0 * s45, -4000.0 * c45, 0.0),
        FreeCAD.Rotation(FreeCAD.Vector(0.0, 0.0, 1.0), 45.0),
    )
    junction_res["section_cuts"].append(
        _build_boolean_section_doc(
            junction_model, "section_oblique", j_cut_oblique, out_dir, renders_dir
        )
    )

    report = {
        "freecad_version": ".".join(str(x) for x in FreeCAD.Version()[:3]),
        "fcmat_files": fcmat_paths,
        "models": {
            "material_coupons": coupons_res,
            "tectonic_junction": junction_res,
        },
    }
    metrics_path = out_dir / "freecad_metrics.json"
    metrics_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {metrics_path}")
    print(
        f"FreeCAD coupons: {coupons_res['valid_count']}/{coupons_res['solid_count']} valid, "
        f"vol={coupons_res['total_volume_m3']} m3"
    )
    print(
        f"FreeCAD junction: {junction_res['valid_count']}/{junction_res['solid_count']} valid, "
        f"vol={junction_res['total_volume_m3']} m3"
    )


if __name__ == "__main__":
    try:
        main()
    finally:
        os._exit(0)
