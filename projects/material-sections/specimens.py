"""Parametric specimen models for the Fabrica solid-material & section study.

All geometry is constructed strictly from :class:`DatumGrid`, :class:`ParameterSet`,
:class:`Sketch2D`, and :class:`SolidOp` push-pull operations — never ad-hoc vertex arrays.
"""

from __future__ import annotations

import sys
from pathlib import Path

FAB_SRC = Path(__file__).resolve().parents[2] / "src"
if str(FAB_SRC) not in sys.path:
    sys.path.insert(0, str(FAB_SRC))

from phiarchitect.fabrica.foundation import (  # noqa: E402
    DatumGrid,
    DatumPlane,
    FoundationModel,
    ParameterSet,
    ParameterSpec,
    SolidOp,
    notched_rect_sketch,
    rect_sketch,
    ring_sketch,
    w_flange_sketch,
    wall_with_opening_sketch,
)
from phiarchitect.fabrica.materials import CORE_ARCHITECTURAL_MATERIALS  # noqa: E402

__all__ = [
    "SECTION_PRESETS",
    "WOOD_SAMPLE_SLUGS",
    "build_coupon_matrix_model",
    "build_tectonic_junction_model",
    "build_wood_samples_model",
]

WOOD_SAMPLE_SLUGS: tuple[str, ...] = (
    "timber_douglas_fir",
    "clt_plywood_laminated",
    "wood_boxwood_oiled",
    "wood_walnut_oiled",
    "wood_beech_steamed",
)

SECTION_PRESETS: dict[str, dict[str, dict[str, object]]] = {
    "material_coupons": {
        "off": {
            "label": "Off (Full Solids)",
            "normal": [1.0, 0.0, 0.0],
            "d": 10.0,
            "active": False,
        },
        "mid_y": {
            "label": "Longitudinal Y=0.14",
            "normal": [0.0, 1.0, 0.0],
            "d": 0.14,
            "active": True,
        },
        "plan_z": {
            "label": "Horizontal Plan Z=0.09",
            "normal": [0.0, 0.0, 1.0],
            "d": 0.09,
            "active": True,
        },
        "oblique": {
            "label": "Oblique 45 deg",
            "normal": [0.707107, 0.707107, 0.0],
            "d": 1.15,
            "active": True,
        },
    },
    "tectonic_junction": {
        "off": {
            "label": "Off (Full Solids)",
            "normal": [1.0, 0.0, 0.0],
            "d": 10.0,
            "active": False,
        },
        "section_aa": {
            "label": "Section A-A (X=0.65)",
            "normal": [1.0, 0.0, 0.0],
            "d": 0.65,
            "active": True,
        },
        "section_bb": {
            "label": "Section B-B (Y=0.90)",
            "normal": [0.0, 1.0, 0.0],
            "d": 0.90,
            "active": True,
        },
        "plan_cc": {
            "label": "Plan C-C (Z=0.90)",
            "normal": [0.0, 0.0, 1.0],
            "d": 0.90,
            "active": True,
        },
        "oblique_dd": {
            "label": "Oblique D-D (45 deg)",
            "normal": [0.707107, 0.707107, 0.0],
            "d": 1.25,
            "active": True,
        },
    },
    "wood_samples": {
        "off": {
            "label": "Off (Full Solids)",
            "normal": [0.0, 1.0, 0.0],
            "d": 10.0,
            "active": False,
        },
        "transverse_y": {
            "label": "Transverse End-Grain (Y=0.14)",
            "normal": [0.0, 1.0, 0.0],
            "d": 0.14,
            "active": True,
        },
        "plan_z": {
            "label": "Horizontal Plan (Z=0.10)",
            "normal": [0.0, 0.0, 1.0],
            "d": 0.10,
            "active": True,
        },
        "oblique_45": {
            "label": "Oblique Miter (45 deg)",
            "normal": [0.707107, 0.707107, 0.0],
            "d": 0.72,
            "active": True,
        },
    },
}


def build_coupon_matrix_model() -> FoundationModel:
    """Build the 8-material x 2-geometry coupon calibration matrix.

    Each of the 8 core architectural materials gets:
    - A notched & 45-deg chamfered solid block (orthogonal + oblique + stepped rabbet faces)
    - A hollow cylindrical tube (curved inner/outer surfaces + annular void in section)
    """
    params = ParameterSet(
        (
            ParameterSpec("CouponSize", 0.18, "m", "Coupons", "Square footprint of block coupon"),
            ParameterSpec("CouponHeight", 0.18, "m", "Coupons", "Push-pull extrusion height"),
            ParameterSpec("Chamfer", 0.045, "m", "Coupons", "45-deg bevel corner cut"),
            ParameterSpec("Rabbet", 0.040, "m", "Coupons", "Stepped rabbet notch depth"),
            ParameterSpec("CylOuterR", 0.075, "m", "Coupons", "Hollow cylinder outer radius"),
            ParameterSpec("CylInnerR", 0.035, "m", "Coupons", "Hollow cylinder inner bore radius"),
            ParameterSpec("BayPitchX", 0.36, "m", "Grid", "Center-to-center spacing along X"),
            ParameterSpec("RowPitchY", 0.28, "m", "Grid", "Spacing between block and tube rows"),
        )
    )
    bay_x = params.value("BayPitchX")
    row_y = params.value("RowPitchY")
    c_size = params.value("CouponSize")
    c_h = params.value("CouponHeight")
    chamfer = params.value("Chamfer")
    rabbet = params.value("Rabbet")
    r_out = params.value("CylOuterR")
    r_in = params.value("CylInnerR")

    slugs = list(CORE_ARCHITECTURAL_MATERIALS.keys())
    grid = DatumGrid(
        name="Coupon_Calibration_Grid",
        x_axes=tuple((f"M{i + 1}_{slug[:6]}", i * bay_x) for i, slug in enumerate(slugs)),
        y_axes=(("Row_NotchedBlock", 0.0), ("Row_HollowTube", row_y)),
        z_levels=(("Z0_Base", 0.0), ("Z1_Top", c_h)),
    )

    xy_base = DatumPlane("XY", 0.0, "Z0_Base")
    solids: list[SolidOp] = []

    for i, slug in enumerate(slugs):
        spec = CORE_ARCHITECTURAL_MATERIALS[slug]
        x0 = i * bay_x - 0.5 * c_size
        block_sketch = notched_rect_sketch(
            name=f"sk_block_{slug}",
            plane=xy_base,
            u0=x0,
            v0=-0.5 * c_size,
            size_u=c_size,
            size_v=c_size,
            chamfer=chamfer,
            rabbet=rabbet,
        )
        solids.append(
            SolidOp(
                name=f"coupon_block_{slug}",
                sketch=block_sketch,
                depth_m=c_h,
                material_slug=slug,
                ifc_class=spec.ifc_class,
                operation_note="XY notched+chamfered sketch -> +Z push-pull",
            )
        )

        tube_sketch = ring_sketch(
            name=f"sk_tube_{slug}",
            plane=xy_base,
            cu=i * bay_x,
            cv=row_y,
            r_outer=r_out,
            r_inner=r_in,
            segments=32,
        )
        solids.append(
            SolidOp(
                name=f"coupon_tube_{slug}",
                sketch=tube_sketch,
                depth_m=c_h,
                material_slug=slug,
                ifc_class=spec.ifc_class,
                operation_note="XY annular ring sketch (with bore hole) -> +Z push-pull",
            )
        )

    return FoundationModel(
        name="material_coupons",
        title="Fabrica 8-Material Calibration Matrix (Notched Blocks & Hollow Tubes)",
        description=(
            "Controlled side-by-side comparison of 8 solid architectural materials across "
            "IngeTrazo, FreeCAD, WebGL2, and Blender using identical parametric sketches."
        ),
        grid=grid,
        parameters=params,
        solids=tuple(solids),
    )


def build_tectonic_junction_model() -> FoundationModel:
    """Build a multi-layer architectural wall/slab/column/beam corner junction.

    All 11 solids abut cleanly along datum planes with zero volumetric overlap so
    volumes, surface areas, masses, and embodied carbon are 100% honest.
    """
    params = ParameterSet(
        (
            ParameterSpec("BayLengthX", 1.60, "m", "Overall", "Total bay width along X"),
            ParameterSpec("BayDepthY", 1.20, "m", "Overall", "Total bay depth along Y"),
            ParameterSpec("FootingDepth", 0.30, "m", "Substructure", "Basalt footing thickness"),
            ParameterSpec("FootingWidthY", 0.56, "m", "Substructure", "Basalt footing Y width"),
            ParameterSpec("SlabThickness", 0.20, "m", "Substructure", "Concrete slab thickness"),
            ParameterSpec("SubSlabXps", 0.06, "m", "Thermal", "Sub-slab rigid XPS thickness"),
            ParameterSpec("BrickThick", 0.10, "m", "Envelope", "Exterior clay brick wythe"),
            ParameterSpec("WallXpsThick", 0.06, "m", "Envelope", "Continuous cavity XPS board"),
            ParameterSpec("CltCoreThick", 0.12, "m", "Envelope", "Structural CLT wall thickness"),
            ParameterSpec("WinU0", 0.35, "m", "Openings", "Window opening X start"),
            ParameterSpec("WinWidth", 0.60, "m", "Openings", "Window opening clear width"),
            ParameterSpec("WinSillZ", 0.60, "m", "Openings", "Window sill elevation"),
            ParameterSpec("WinHeight", 0.65, "m", "Openings", "Window clear height"),
            ParameterSpec("GlassThick", 0.024, "m", "Openings", "IGU glazing assembly thickness"),
            ParameterSpec("ColAxisX", 1.30, "m", "Frame", "Timber/steel column X axis"),
            ParameterSpec("ColAxisY", 0.90, "m", "Frame", "Timber/steel column Y axis"),
            ParameterSpec("PostSize", 0.18, "m", "Frame", "Douglas Fir post square width"),
            ParameterSpec("BeamWidth", 0.16, "m", "Frame", "Douglas Fir beam width"),
            ParameterSpec("BeamDepth", 0.26, "m", "Frame", "Douglas Fir beam depth"),
        )
    )

    lx = params.value("BayLengthX")
    ly = params.value("BayDepthY")
    foot_d = params.value("FootingDepth")
    foot_w = params.value("FootingWidthY")
    slab_t = params.value("SlabThickness")
    sub_xps = params.value("SubSlabXps")
    brick_t = params.value("BrickThick")
    wxps_t = params.value("WallXpsThick")
    clt_t = params.value("CltCoreThick")
    win_x0 = params.value("WinU0")
    win_w = params.value("WinWidth")
    win_z0 = params.value("WinSillZ")
    win_h = params.value("WinHeight")
    glass_t = params.value("GlassThick")
    col_x = params.value("ColAxisX")
    col_y = params.value("ColAxisY")
    post_w = params.value("PostSize")
    beam_w = params.value("BeamWidth")
    beam_d = params.value("BeamDepth")

    y_brick0 = 0.04
    y_xps0 = y_brick0 + brick_t  # 0.14
    y_clt0 = y_xps0 + wxps_t  # 0.20
    y_clt1 = y_clt0 + clt_t  # 0.32
    z_top = 1.60
    z_beam0 = z_top - beam_d  # 1.34
    z_deck0 = z_beam0 + 0.12  # 1.46
    deck_t = 0.12
    z_steel_base1 = slab_t + 0.02  # 0.22
    z_steel_w1 = z_steel_base1 + 0.16  # 0.38
    z_steel_cap1 = z_steel_w1 + 0.02  # 0.40

    grid = DatumGrid(
        name="Tectonic_Junction_Grid",
        x_axes=(
            ("X0_West", 0.0),
            ("X1_WinStart", win_x0),
            ("X2_SectionAA", 0.65),
            ("X3_WinEnd", win_x0 + win_w),
            ("X4_ColAxis", col_x),
            ("X5_East", lx),
        ),
        y_axes=(
            ("Y0_FootingSouth", 0.0),
            ("Y1_BrickFace", y_brick0),
            ("Y2_XpsFace", y_xps0),
            ("Y3_CltFace", y_clt0),
            ("Y4_CltBack", y_clt1),
            ("Y5_ColAxis", col_y),
            ("Y6_North", ly),
        ),
        z_levels=(
            ("Z0_FootingBase", -foot_d),
            ("Z1_Grade", 0.0),
            ("Z2_SlabTop", slab_t),
            ("Z3_SteelCap", z_steel_cap1),
            ("Z4_WinSill", win_z0),
            ("Z5_WinLintel", win_z0 + win_h),
            ("Z6_BeamSoffit", z_beam0),
            ("Z7_Top", z_top),
        ),
    )

    solids: list[SolidOp] = [
        # 1. Substructure
        SolidOp(
            name="footing_basalt",
            sketch=rect_sketch(
                "sk_footing_basalt",
                DatumPlane("XY", -foot_d, "Z0_FootingBase"),
                0.0,
                0.0,
                lx,
                foot_w,
            ),
            depth_m=foot_d,
            material_slug="stone_oregon_basalt",
            ifc_class="IfcFooting",
            operation_note="XY foundation footprint -> +Z footing depth",
        ),
        SolidOp(
            name="stem_concrete",
            sketch=rect_sketch(
                "sk_stem_concrete",
                DatumPlane("XY", 0.0, "Z1_Grade"),
                0.0,
                0.0,
                lx,
                y_clt1,
            ),
            depth_m=sub_xps,
            material_slug="concrete_board_formed",
            ifc_class="IfcFooting",
            operation_note="XY perimeter stem edge -> +Z thermal-break curb",
        ),
        SolidOp(
            name="subslab_xps",
            sketch=rect_sketch(
                "sk_subslab_xps",
                DatumPlane("XY", 0.0, "Z1_Grade"),
                0.0,
                y_clt1,
                lx,
                ly - y_clt1,
            ),
            depth_m=sub_xps,
            material_slug="insulation_xps_rigid",
            ifc_class="IfcCovering",
            operation_note="XY interior sub-slab footprint -> +Z rigid insulation",
        ),
        SolidOp(
            name="slab_concrete",
            sketch=rect_sketch(
                "sk_slab_concrete",
                DatumPlane("XY", sub_xps, "Z_SlabUnderside"),
                0.0,
                0.0,
                lx,
                ly,
            ),
            depth_m=slab_t - sub_xps,
            material_slug="concrete_board_formed",
            ifc_class="IfcSlab",
            operation_note="XY full slab plane -> +Z concrete topping",
        ),
        # 2. Multi-Layer Envelope Wall (with shared punched window opening)
        SolidOp(
            name="wall_brick",
            sketch=wall_with_opening_sketch(
                "sk_wall_brick",
                DatumPlane("XZ", y_brick0, "Y1_BrickFace"),
                0.0,
                slab_t,
                lx,
                z_top - slab_t,
                win_x0,
                win_z0,
                win_w,
                win_h,
            ),
            depth_m=brick_t,
            material_slug="brick_fired_clay",
            ifc_class="IfcWall",
            operation_note="XZ elevation sketch w/ punched opening -> +Y brick wythe",
        ),
        SolidOp(
            name="wall_insulation_xps",
            sketch=wall_with_opening_sketch(
                "sk_wall_xps",
                DatumPlane("XZ", y_xps0, "Y2_XpsFace"),
                0.0,
                slab_t,
                lx,
                z_top - slab_t,
                win_x0,
                win_z0,
                win_w,
                win_h,
            ),
            depth_m=wxps_t,
            material_slug="insulation_xps_rigid",
            ifc_class="IfcCovering",
            operation_note="XZ elevation sketch w/ punched opening -> +Y cavity XPS",
        ),
        SolidOp(
            name="wall_clt_core",
            sketch=wall_with_opening_sketch(
                "sk_wall_clt",
                DatumPlane("XZ", y_clt0, "Y3_CltFace"),
                0.0,
                slab_t,
                lx,
                z_top - slab_t,
                win_x0,
                win_z0,
                win_w,
                win_h,
            ),
            depth_m=clt_t,
            material_slug="clt_plywood_laminated",
            ifc_class="IfcWall",
            grain_axis=(0.0, 1.0, 0.0),
            operation_note="XZ elevation sketch w/ punched opening -> +Y CLT core",
        ),
        SolidOp(
            name="window_glazing",
            sketch=rect_sketch(
                "sk_window_glass",
                DatumPlane("XZ", y_xps0 + 0.5 * wxps_t, "Y_WindowPlane"),
                win_x0,
                win_z0,
                win_w,
                win_h,
            ),
            depth_m=glass_t,
            material_slug="glass_architectural",
            ifc_class="IfcWindow",
            operation_note="XZ opening infill sketch -> +Y glazing unit",
        ),
        # 3. Steel Column Base Connector + Timber Frame
        SolidOp(
            name="steel_base_plate",
            sketch=rect_sketch(
                "sk_steel_base",
                DatumPlane("XY", slab_t, "Z2_SlabTop"),
                col_x - 0.12,
                col_y - 0.12,
                0.24,
                0.24,
            ),
            depth_m=0.02,
            material_slug="steel_a36",
            ifc_class="IfcMember",
            operation_note="XY base plate sketch -> +Z plate thickness",
        ),
        SolidOp(
            name="steel_w_stub",
            sketch=w_flange_sketch(
                "sk_steel_wflange",
                DatumPlane("XY", z_steel_base1, "Z_WBase"),
                col_x,
                col_y,
                depth_u=0.18,
                flange_v=0.16,
                flange_t=0.016,
                web_t=0.012,
            ),
            depth_m=0.16,
            material_slug="steel_a36",
            ifc_class="IfcColumn",
            operation_note="XY W-flange profile sketch -> +Z steel pedestal",
        ),
        SolidOp(
            name="steel_cap_plate",
            sketch=rect_sketch(
                "sk_steel_cap",
                DatumPlane("XY", z_steel_w1, "Z_WTop"),
                col_x - 0.10,
                col_y - 0.10,
                0.20,
                0.20,
            ),
            depth_m=0.02,
            material_slug="steel_a36",
            ifc_class="IfcMember",
            operation_note="XY cap plate sketch -> +Z plate thickness",
        ),
        SolidOp(
            name="timber_post_df",
            sketch=rect_sketch(
                "sk_timber_post",
                DatumPlane("XY", z_steel_cap1, "Z3_SteelCap"),
                col_x - 0.5 * post_w,
                col_y - 0.5 * post_w,
                post_w,
                post_w,
            ),
            depth_m=z_beam0 - z_steel_cap1,
            material_slug="timber_douglas_fir",
            ifc_class="IfcColumn",
            grain_axis=(0.0, 0.0, 1.0),
            operation_note="XY post section -> +Z heavy timber post (vertical grain)",
        ),
        SolidOp(
            name="timber_beam_df",
            sketch=rect_sketch(
                "sk_timber_beam",
                DatumPlane("YZ", 0.0, "X0_West"),
                col_y - 0.5 * beam_w,
                z_beam0,
                beam_w,
                beam_d,
            ),
            depth_m=lx,
            material_slug="timber_douglas_fir",
            ifc_class="IfcBeam",
            grain_axis=(1.0, 0.0, 0.0),
            operation_note="YZ beam section -> +X primary girder (horizontal grain)",
        ),
        SolidOp(
            name="deck_clt_upper",
            sketch=rect_sketch(
                "sk_deck_clt",
                DatumPlane("XY", z_deck0, "Z_UpperDeck"),
                0.0,
                y_clt1,
                lx,
                (col_y - 0.5 * beam_w) - y_clt1,
            ),
            depth_m=deck_t,
            material_slug="clt_plywood_laminated",
            ifc_class="IfcSlab",
            grain_axis=(0.0, 0.0, 1.0),
            operation_note="XY deck panel -> +Z laminated floor deck (horizontal plies)",
        ),
    ]

    return FoundationModel(
        name="tectonic_junction",
        title="Tectonic Wall / Slab / Timber-Steel Junction",
        description=(
            "1.60m x 1.20m architectural corner assembly uniting basalt footing, concrete slab, "
            "continuous XPS thermal break, fired clay brick, CLT wall & deck, low-iron glazing, "
            "A36 steel W-flange pedestal, and orthogonal Douglas Fir post & girder."
        ),
        grid=grid,
        parameters=params,
        solids=tuple(solids),
    )


def build_wood_samples_model() -> FoundationModel:
    """Build a 5-species x 2-geometry calibration bench for timber, CLT, and fine hardwoods."""
    pitch = 0.26
    block_w = 0.16
    block_h = 0.14
    block_len = 0.24
    notch = 0.04
    ring_y = 0.36
    ring_r_out = 0.072
    ring_r_in = 0.034
    ring_h = 0.18

    grid = DatumGrid(
        name="WoodSampleBenchGrid",
        x_axes=tuple((f"W{i}", round(i * pitch, 4)) for i in range(len(WOOD_SAMPLE_SLUGS))),
        y_axes=(
            ("Y_Front", 0.0),
            ("Y_Cut", 0.14),
            ("Y_BlockBack", block_len),
            ("Y_Collar", ring_y),
        ),
        z_levels=(
            ("Z_Bench", 0.0),
            ("Z_PlanCut", 0.10),
            ("Z_BlockTop", block_h),
            ("Z_CollarTop", ring_h),
        ),
    )
    params = ParameterSet(
        (
            ParameterSpec("SamplePitch", pitch, "m", "Layout", "Center-to-center species pitch"),
            ParameterSpec("BlockWidth", block_w, "m", "Blocks", "Rabbeted sample block width"),
            ParameterSpec("BlockHeight", block_h, "m", "Blocks", "Rabbeted sample block height"),
            ParameterSpec("BlockLength", block_len, "m", "Blocks", "Extrusion length along +Y"),
            ParameterSpec("CollarOuterR", ring_r_out, "m", "Collars", "Turned collar outer radius"),
            ParameterSpec("CollarHeight", ring_h, "m", "Collars", "Turned collar height along +Z"),
        )
    )

    solids: list[SolidOp] = []
    for idx, slug in enumerate(WOOD_SAMPLE_SLUGS):
        x0 = round(idx * pitch, 4)
        short = slug.replace("wood_", "").replace("timber_", "").replace("_laminated", "")
        block_grain = (0.0, 0.0, 1.0) if slug == "clt_plywood_laminated" else (0.0, 1.0, 0.0)

        solids.append(
            SolidOp(
                name=f"wood_block_{short}",
                sketch=notched_rect_sketch(
                    f"sk_wb_{short}",
                    DatumPlane("XZ", 0.0, "Y0_SampleFront"),
                    x0,
                    0.0,
                    block_w,
                    block_h,
                    notch,
                    notch,
                ),
                depth_m=block_len,
                material_slug=slug,
                ifc_class="IfcMember",
                grain_axis=block_grain,
                operation_note=(
                    f"XZ rabbet profile extruded +Y by {block_len}m ({slug})"
                ),
            )
        )
        solids.append(
            SolidOp(
                name=f"wood_collar_{short}",
                sketch=ring_sketch(
                    f"sk_wc_{short}",
                    DatumPlane("XY", 0.0, "Z0_Bench"),
                    x0 + 0.5 * block_w,
                    ring_y,
                    ring_r_out,
                    ring_r_in,
                    segments=32,
                ),
                depth_m=ring_h,
                material_slug=slug,
                ifc_class="IfcColumn",
                grain_axis=(0.0, 0.0, 1.0),
                operation_note=f"XY hollow collar extruded +Z by {ring_h}m ({slug})",
            )
        )

    return FoundationModel(
        name="wood_samples",
        title="Five-Species Wood & CLT Section Calibration Bench",
        description=(
            "Side-by-side material bench comparing Douglas Fir, CLT cross-laminated ply, "
            "Oiled Boxwood, Oiled Black Walnut, and Steamed Beech across transverse end-grain "
            "blocks and turned vertical-grain collars."
        ),
        grid=grid,
        parameters=params,
        solids=tuple(solids),
    )
