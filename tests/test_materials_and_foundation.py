"""Tests for canonical solid materials and foundation geometry compilation."""

from __future__ import annotations

import math
import sys
from pathlib import Path

from phiarchitect.fabrica import (
    ALL_MATERIALS,
    FINE_WOOD_MATERIALS,
    INSPECTION_LAYER_FOLDERS,
    INSPECTION_SCENE_FOLDERS,
    LESSONS_LEDGER,
    WoodGrainRecipe,
    add_foundation_datum_layers,
    attach_inspection_pack,
    build_pacioli_wood_shader,
    foundation_bounding_box,
    golden_tone_seed,
    lessons_for_project,
    scaffold_material_layers,
    set_bsdf_input,
)
from phiarchitect.fabrica.foundation import (
    DatumGrid,
    DatumPlane,
    FoundationModel,
    ParameterSet,
    ParameterSpec,
    SolidOp,
    compile_foundation_model,
    compile_solid_mesh,
    compute_foundation_metrics,
    notched_rect_sketch,
    polygon_area_2d,
    rect_sketch,
    ring_sketch,
    w_flange_sketch,
    wall_with_opening_sketch,
)
from phiarchitect.fabrica.materials import (
    CORE_ARCHITECTURAL_MATERIALS,
    INGETRAZO_VALID_FINISHES,
    SOLID_SHADER_KINDS,
    get_material,
    to_fcmat_yaml,
    to_ingetrazo_dict,
    to_shader_dict,
)

VALID_IFC_CLASSES = {
    "IfcWall",
    "IfcSlab",
    "IfcColumn",
    "IfcBeam",
    "IfcFooting",
    "IfcRoof",
    "IfcStair",
    "IfcRamp",
    "IfcDoor",
    "IfcWindow",
    "IfcRailing",
    "IfcCovering",
    "IfcPile",
    "IfcMember",
    "IfcSpace",
    "IfcReinforcingBar",
}


def test_core_architectural_materials_contract() -> None:
    """Verify all 8 core solids carry valid physical, surface, and section metadata."""
    assert len(CORE_ARCHITECTURAL_MATERIALS) == 8
    for slug, spec in CORE_ARCHITECTURAL_MATERIALS.items():
        assert spec.slug == slug
        assert get_material(slug) is spec
        assert spec.ifc_class in VALID_IFC_CLASSES
        assert spec.physical.density_kg_m3 > 0.0
        assert spec.physical.thermal_conductivity_w_mk > 0.0
        assert spec.physical.embodied_carbon_kgco2_kg >= 0.0
        assert spec.surface.ingetrazo_finish in INGETRAZO_VALID_FINISHES
        assert spec.section.solid_shader_kind in SOLID_SHADER_KINDS
        assert spec.section.ingetrazo_hatch

        yaml_text = to_fcmat_yaml(spec)
        assert f'Name: "{slug}"' in yaml_text
        assert "BasicRendering:" in yaml_text

        igz = to_ingetrazo_dict(spec)
        assert igz["layer_name"] == f"Mat_{slug}"
        assert igz["hatch"] == spec.section.ingetrazo_hatch
        render_cfg = igz["material"]["render"]
        assert "roughness" in render_cfg
        assert "metallic" in render_cfg
        assert "ior" in render_cfg
        if slug == "steel_a36":
            assert igz["material"]["finish"] == "brushed"
            assert render_cfg["brushed"] > 0.0
        if slug == "glass_architectural":
            assert igz["material"]["finish"] == "window"
            assert render_cfg["thin"] == 1.0

        sh = to_shader_dict(spec)
        assert sh["slug"] == slug
        assert sh["solid_shader_kind"] == spec.section.solid_shader_kind


def test_sketches_and_hole_extrusion_watertightness() -> None:
    """Verify XY, XZ, and YZ sketches (with holes) compile to watertight positive solids."""
    ops = (
        SolidOp(
            name="notched_xy",
            sketch=notched_rect_sketch("s1", DatumPlane("XY", 0.0), 0.0, 0.0, 0.2, 0.2, 0.04, 0.05),
            depth_m=0.15,
            material_slug="concrete_board_formed",
            ifc_class="IfcSlab",
        ),
        SolidOp(
            name="ring_xy",
            sketch=ring_sketch("s2", DatumPlane("XY", 0.0), 0.0, 0.0, 0.10, 0.05, segments=32),
            depth_m=0.20,
            material_slug="steel_a36",
            ifc_class="IfcColumn",
        ),
        SolidOp(
            name="wall_xz",
            sketch=wall_with_opening_sketch(
                "s3", DatumPlane("XZ", 0.10), 0.0, 0.0, 1.5, 1.2, 0.4, 0.3, 0.5, 0.6
            ),
            depth_m=0.12,
            material_slug="brick_fired_clay",
            ifc_class="IfcWall",
        ),
        SolidOp(
            name="beam_yz",
            sketch=rect_sketch("s4", DatumPlane("YZ", 0.0), 0.2, 0.4, 0.16, 0.26),
            depth_m=1.40,
            material_slug="timber_douglas_fir",
            ifc_class="IfcBeam",
            grain_axis=(1.0, 0.0, 0.0),
        ),
        SolidOp(
            name="flange_xy",
            sketch=w_flange_sketch("s5", DatumPlane("XY", 0.0), 0.5, 0.5, 0.18, 0.16, 0.016, 0.012),
            depth_m=0.25,
            material_slug="steel_a36",
            ifc_class="IfcColumn",
        ),
    )
    for op in ops:
        cs = compile_solid_mesh(op)
        assert cs.metrics.unpaired_edges == 0
        assert cs.metrics.volume_m3 > 0.0
        assert math.isclose(
            cs.metrics.volume_m3,
            cs.metrics.analytical_volume_m3,
            rel_tol=1e-5,
            abs_tol=1e-7,
        )

    # Check wall opening area explicitly: 1.5 * 1.2 - 0.5 * 0.6 = 1.80 - 0.30 = 1.50 m^2
    wall_area = polygon_area_2d(ops[2].sketch.outer, ops[2].sketch.holes)
    assert math.isclose(wall_area, 1.50, rel_tol=1e-7)


def test_material_sections_specimens_watertight_and_reconciled() -> None:
    """Verify both material-sections project specimens compile cleanly with zero holes/gaps."""
    spec_dir = Path(__file__).resolve().parents[1] / "projects" / "material-sections"
    if str(spec_dir) not in sys.path:
        sys.path.insert(0, str(spec_dir))

    from specimens import (
        build_coupon_matrix_model,
        build_tectonic_junction_model,
        build_wood_samples_model,
    )

    for fn, expected_count, expected_mats in (
        (build_coupon_matrix_model, 16, 8),
        (build_tectonic_junction_model, 14, 8),
        (build_wood_samples_model, 10, 5),
    ):
        model: FoundationModel = fn()
        compiled = compile_foundation_model(model)
        metrics = compute_foundation_metrics(model, compiled)
        assert metrics.solid_count == expected_count
        assert metrics.watertight_count == expected_count
        assert metrics.total_volume_m3 > 0.0
        assert metrics.total_mass_kg > 0.0
        assert len(metrics.by_material) == expected_mats

        # Confirm each solid matches its analytical area * depth
        for cs in compiled:
            assert cs.metrics.unpaired_edges == 0
            assert math.isclose(
                cs.metrics.volume_m3,
                cs.metrics.analytical_volume_m3,
                rel_tol=1e-5,
                abs_tol=1e-7,
            )


def test_foundation_model_serialization() -> None:
    """Verify DatumGrid and ParameterSet serialize cleanly."""
    grid = DatumGrid("G1", (("X0", 0.0),), (("Y0", 0.0),), (("Z0", 0.0),))
    pset = ParameterSet((ParameterSpec("Width", 1.2, "m", "Overall", "Bay width"),))
    assert pset.value("Width") == 1.2
    assert grid.to_dict()["name"] == "G1"


def test_material_sections_lessons_and_inspection_exports() -> None:
    """Verify new workflow lessons and pure-Python Inspection Pack exports under Python 3.13."""
    expected_slugs = {
        "foundation-geometry-solid-materials",
        "screen-space-cut-lines-section-parity",
        "early-ingetrazo-inspection-cloud-cycles",
    }
    ledger_slugs = {lesson.slug for lesson in LESSONS_LEDGER}
    assert expected_slugs.issubset(ledger_slugs)

    ms_lessons = {lesson.slug for lesson in lessons_for_project("material-sections")}
    assert expected_slugs.issubset(ms_lessons)

    assert INSPECTION_LAYER_FOLDERS == ("00_Foundation", "01_Materials")
    assert INSPECTION_SCENE_FOLDERS == ("01_Overview", "02_Sections", "03_Audits")
    assert callable(add_foundation_datum_layers)
    assert callable(scaffold_material_layers)
    assert callable(attach_inspection_pack)

    spec_dir = Path(__file__).resolve().parents[1] / "projects" / "material-sections"
    if str(spec_dir) not in sys.path:
        sys.path.insert(0, str(spec_dir))

    from specimens import build_tectonic_junction_model

    bmin, bmax = foundation_bounding_box(build_tectonic_junction_model())
    assert bmin[0] <= 0.0 < bmax[0]
    assert bmin[1] <= 0.0 < bmax[1]
    assert bmin[2] < 0.0 < bmax[2]


def test_pacioli_graduated_fine_woods_and_shader_exports() -> None:
    """Verify Pacioli-graduated wood recipes, fine-wood catalog, and Blender helper exports."""
    assert len(FINE_WOOD_MATERIALS) == 3
    assert set(FINE_WOOD_MATERIALS) == {
        "wood_boxwood_oiled",
        "wood_walnut_oiled",
        "wood_beech_steamed",
    }
    assert len(ALL_MATERIALS) == len(CORE_ARCHITECTURAL_MATERIALS) + len(FINE_WOOD_MATERIALS)

    for slug in (*FINE_WOOD_MATERIALS, "timber_douglas_fir"):
        spec = get_material(slug)
        assert isinstance(spec.section.wood_grain, WoodGrainRecipe)
        sh = to_shader_dict(spec)
        assert sh["wood_grain"] is not None
        assert "coat" in sh
        assert "bump" in sh
        assert "edge_radius_m" in sh
        assert f'Name: "{slug}"' in to_fcmat_yaml(spec)
        assert to_ingetrazo_dict(spec)["material"]["render"]["coat"] == spec.surface.coat

    s0 = golden_tone_seed(0)
    s1 = golden_tone_seed(1)
    assert 0.0 <= s0 < 1.0 and 0.0 <= s1 < 1.0 and s0 != s1
    assert callable(build_pacioli_wood_shader)
    assert callable(set_bsdf_input)
