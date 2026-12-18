"""Tests for sequential multi-layer cabin framing edges, shells, linting, and impact diffs."""

from __future__ import annotations

import math

from phiarchitect.fabrica import LESSONS_LEDGER, lessons_for_project
from phiarchitect.fabrica.systems import (
    FOOT_M,
    INCH_M,
    SHEET_4X8_AREA_M2,
    FoundationFloorSpec,
    build_cabin_system_config,
    cabin_bim_storeys,
    classify_bim_tag,
    compile_cabin_system,
    describe_cabin_system,
    impact_cabin_system,
    lint_cabin_system,
    render_cabin_plan_svg,
    summarize_bim_stock_schedule,
)


def test_base_geometry_and_dual_framing_edges() -> None:
    """Verify chalk-line base geometry, through-vs-butt trims, and dual framing faces."""
    cfg = build_cabin_system_config()
    cabin = compile_cabin_system(cfg)

    assert math.isclose(cfg.base.length_x_m, 24.0 * FOOT_M, rel_tol=0.0, abs_tol=1e-9)
    assert math.isclose(cfg.base.width_y_m, 16.0 * FOOT_M, rel_tol=0.0, abs_tol=1e-9)

    south = cabin.edges["south_bearing"]
    west = cabin.edges["west_end"]
    spine = cabin.edges["partition_spine"]
    cross = cabin.edges["partition_cross"]

    # Through bearing plates span 24 ft; butt end plates trim cleanly by 2x6 depth (5.5 in.)
    assert math.isclose(south.trimmed_length_m, 24.0 * FOOT_M, abs_tol=1e-9)
    assert math.isclose(west.trimmed_length_m, 16.0 * FOOT_M - 2.0 * (5.5 * INCH_M), abs_tol=1e-9)

    # Interior 2x4 spine stops at South and North 2x6 inner faces — never piercing the outer shell
    assert math.isclose(spine.ftype.depth_m, 3.5 * INCH_M, abs_tol=1e-9)
    assert math.isclose(spine.ref_edge_trimmed[0][1], 5.5 * INCH_M, abs_tol=1e-9)
    assert math.isclose(spine.ref_edge_trimmed[1][1], 16.0 * FOOT_M - 5.5 * INCH_M, abs_tol=1e-9)

    # Cross partition butts between West 2x6 inner face and Spine 2x4 west face
    expected_cross_len = 8.0 * FOOT_M - 5.5 * INCH_M - 3.5 * INCH_M
    assert math.isclose(cross.trimmed_length_m, expected_cross_len, abs_tol=1e-9)

    # Explicit junctions: 4 California 3-stud corners + 4 interior 3-stud U-channel tees
    corner_count = sum(1 for j in cabin.junctions if j.kind == "california_corner")
    tee_count = sum(1 for j in cabin.junctions if j.kind == "three_stud_tee")
    assert corner_count == 4
    assert tee_count == 4

    # Every T-intersection unfolds 2 flanking channel studs + 1 flat backer stud (no solid blocks)
    tee_flanks = [m for m in cabin.members if m.role == "tee_channel_stud"]
    tee_backers = [m for m in cabin.members if m.role == "tee_backer_stud"]
    assert len(tee_flanks) == 8
    assert len(tee_backers) == 4


def test_bearing_vs_nonbearing_framing_differentiation() -> None:
    """Verify bearing openings get headers and jacks while non-bearing get flat nailers."""
    cabin = compile_cabin_system(build_cabin_system_config())

    # South bearing wall has 2 openings -> 4 jack studs and 2 deep structural headers
    south_members = [m for m in cabin.members if m.edge_slug == "south_bearing"]
    south_jacks = [m for m in south_members if m.role == "jack_stud"]
    south_headers = [m for m in south_members if m.role == "bearing_header"]
    south_top_plates = [m for m in south_members if m.role == "top_plate"]
    assert len(south_jacks) == 4
    assert len(south_headers) == 2
    # 1 continuous lower top plate + 2 upper tie-plate segments split for spine lap
    assert len(south_top_plates) == 3

    # East non-bearing exterior end wall window + Interior non-bearing 2x4 doors -> 0 jack studs
    east_members = [m for m in cabin.members if m.edge_slug == "east_end"]
    assert sum(1 for m in east_members if m.role == "jack_stud") == 0
    assert sum(1 for m in east_members if m.role == "nonbearing_head_nailer") == 1

    spine_members = [m for m in cabin.members if m.edge_slug == "partition_spine"]
    assert sum(1 for m in spine_members if m.role == "jack_stud") == 0
    assert sum(1 for m in spine_members if m.role == "nonbearing_head_nailer") == 2
    # Interior non-bearing walls share flush wall_h double top plates lapped into exterior plates
    spine_top_plates = [m for m in spine_members if m.role == "top_plate"]
    assert len(spine_top_plates) >= 2
    assert math.isclose(
        max(m.bbox_max[2] for m in spine_top_plates),
        cabin.config.base.wall_height_m,
        abs_tol=1e-9,
    )


def test_sequential_outer_and_inner_shells_and_watertight_solids() -> None:
    """Verify outer continuous rings, discrete room inner shells, and unpaired_edges == 0."""
    cabin = compile_cabin_system(build_cabin_system_config())
    desc = describe_cabin_system(cabin)

    areas = desc["areas_m2"]
    assert isinstance(areas, dict)
    assert areas["gross_outer_envelope_m2"] > areas["foundation_chalk_base_m2"]
    assert areas["foundation_chalk_base_m2"] > areas["net_walkable_rooms_total_m2"]

    # Outer shells stack outward continuously (7/16 in. sheathing -> 1.5 in. rigid XPS)
    assert len(cabin.outer_shells) == 2
    sh0, sh1 = cabin.outer_shells
    assert math.isclose(sh0.offset_in_m, 0.0, abs_tol=1e-9)
    assert math.isclose(sh0.offset_out_m, (7.0 / 16.0) * INCH_M, abs_tol=1e-9)
    assert math.isclose(sh1.offset_in_m, sh0.offset_out_m, abs_tol=1e-9)
    assert math.isclose(sh1.offset_out_m, ((7.0 / 16.0) + 1.5) * INCH_M, abs_tol=1e-9)

    # Three discrete room inner shells all reachable from exterior
    assert len(cabin.inner_shells) == 3
    assert desc["reachable_spaces"] == ["bath_entry", "main_studio", "sleeping_nook"]
    for rsh in cabin.inner_shells:
        assert rsh.raw_cavity_area_m2 > rsh.net_finish_area_m2 > 0.0

    # Every compiled 3D solid (slab + all sticks + outer shell panels + inner room panels + glass)
    # must pass the strict 2-manifold hermeticity gate (unpaired_edges == 0).
    assert cabin.metrics.solid_count > 100
    assert cabin.metrics.watertight_count == cabin.metrics.solid_count

    svg = render_cabin_plan_svg(cabin)
    assert svg.startswith("<svg ")
    assert "Main Studio" in svg
    assert "Sleeping Nook" in svg


def test_lint_and_impact_lock_checks() -> None:
    """Verify load-path linting, stud-module warnings, and locked blast-radius diffing."""
    baseline = compile_cabin_system(build_cabin_system_config())
    assert lint_cabin_system(baseline) == ()

    # Promoting interior spine to bearing without a girder triggers E_UNSUPPORTED_BEARING_WALL
    unsupported = compile_cabin_system(
        build_cabin_system_config(spine_is_bearing=True, include_spine_footing=False)
    )
    codes = {f.code for f in lint_cabin_system(unsupported)}
    assert "E_UNSUPPORTED_BEARING_WALL" in codes

    # Adding the substructure bearing girder clears the load-path error
    supported = compile_cabin_system(
        build_cabin_system_config(spine_is_bearing=True, include_spine_footing=True)
    )
    assert "E_UNSUPPORTED_BEARING_WALL" not in {f.code for f in lint_cabin_system(supported)}

    # Shifting an exterior window 6 in. off the 16 in. grid triggers W_OFF_STUD_MODULE
    off_grid = compile_cabin_system(
        build_cabin_system_config(studio_south_win_offset_m=16.0 * FOOT_M + 6.0 * INCH_M)
    )
    assert "W_OFF_STUD_MODULE" in {f.code for f in lint_cabin_system(off_grid)}

    # Sliding non-bearing partition_spine 1 ft East keeps locked exterior walls & shells intact
    shifted_partition = compile_cabin_system(
        build_cabin_system_config(partition_spine_x_m=9.0 * FOOT_M)
    )
    impact = impact_cabin_system(
        baseline,
        shifted_partition,
        locked=(
            "south_bearing",
            "north_bearing",
            "west_end",
            "east_end",
            "outer_structural_sheathing",
            "outer_continuous_xps",
        ),
    )
    assert impact["ok"] is True
    assert impact["lock_violations"] == []
    room_deltas = impact["room_net_area_deltas_m2"]
    assert isinstance(room_deltas, dict)
    assert room_deltas["main_studio"] < 0.0
    assert room_deltas["sleeping_nook"] > 0.0
    assert room_deltas["bath_entry"] > 0.0


def test_foundation_and_floor_platform_systems() -> None:
    """Verify strip/pier footings, stem pockets, 3-ply girder, joists, and staggered 4x8 deck."""
    cabin = compile_cabin_system(build_cabin_system_config())

    # 14 staggered running-bond 4x8 / 4x4 subfloor sheets totaling exact 24x16 ft base area
    assert len(cabin.subfloor_sheets) == 14
    flr_roles = {m.role for m in cabin.floor_members}
    assert {
        "treated_mudsill",
        "treated_bearing_pad",
        "center_girder_ply",
        "rim_joist",
        "end_joist",
        "floor_joist",
        "partition_backing_joist",
        "joist_blocking",
    } <= flr_roles
    assert sum(1 for m in cabin.floor_members if m.role == "center_girder_ply") == 3

    # Removing central girder overspans 2x10 joists across 16 ft
    overspanned = compile_cabin_system(
        build_cabin_system_config(
            foundation_floor=FoundationFloorSpec(include_center_girder=False),
        )
    )
    assert "E_FLOOR_JOIST_OVERSPAN" in {f.code for f in lint_cabin_system(overspanned)}

    # Removing parallel-partition backing joist flags E_PARALLEL_PARTITION_UNSUPPORTED
    no_backing = compile_cabin_system(
        build_cabin_system_config(
            foundation_floor=FoundationFloorSpec(include_parallel_partition_joist=False),
        )
    )
    assert "E_PARALLEL_PARTITION_UNSUPPORTED" in {f.code for f in lint_cabin_system(no_backing)}

    # Removing treated mudsills flags E_UNTREATED_CONCRETE_CONTACT
    no_sill = compile_cabin_system(
        build_cabin_system_config(
            foundation_floor=FoundationFloorSpec(include_treated_sill=False),
        )
    )
    assert "E_UNTREATED_CONCRETE_CONTACT" in {f.code for f in lint_cabin_system(no_sill)}


def test_semantic_opening_anchors_and_ceiling_roof_systems() -> None:
    """Verify grid/station/bay opening anchors and watertight birdsmouth gable roof framing."""
    cabin = compile_cabin_system(build_cabin_system_config())

    # Semantic opening anchors resolve to exact gridlines, 16 in. stud stations, and room centers
    south_aps = {ap.slug: ap for ap in cabin.edges["south_bearing"].apertures}
    assert south_aps["entry_door"].anchor_mode == "stud_station:7"
    assert south_aps["studio_south_win"].anchor_mode == "grid:C:start"
    assert math.isclose(south_aps["studio_south_win"].finish_u0_m, 16.0 * FOOT_M, abs_tol=1e-9)

    spine_aps = {ap.slug: ap for ap in cabin.edges["partition_spine"].apertures}
    assert spine_aps["bath_door"].anchor_mode == "bay:center"
    assert spine_aps["nook_door"].anchor_mode == "bay:center"

    # Ceiling & 6:12 birdsmouth gable roof framing + roof/gable shells + room ceiling lids
    roof_roles = {m.role for m in cabin.roof_members}
    assert {
        "ridge_board",
        "common_rafter",
        "barge_rafter",
        "ceiling_joist_tie",
        "sub_fascia",
        "gable_end_stud",
    } <= roof_roles
    assert len(cabin.roof_shell_solids) == 8
    assert cabin.metrics.watertight_count == cabin.metrics.solid_count


def test_bim_stock_tagging_one_sided_sheets_and_ifc_spaces() -> None:
    """Verify full BIM SKU coverage, 4 storeys, IfcSpace rooms, and 1-sided sheetrock areas."""
    cabin = compile_cabin_system(build_cabin_system_config())
    storeys = cabin_bim_storeys(cabin.config)
    assert [s.id for s in storeys] == ["S00", "S01", "S02", "S03"]
    assert len(cabin.room_space_solids) == 3

    # Every physical and room-space solid resolves a valid IFC4/IFC4.3 delivery tag
    allowed_classes = {
        "IfcBeam",
        "IfcColumn",
        "IfcFooting",
        "IfcMember",
        "IfcRoof",
        "IfcSlab",
        "IfcSpace",
        "IfcWall",
        "IfcWindow",
    }
    for op in (*cabin.foundation_model.solids, *cabin.room_space_solids):
        btag = classify_bim_tag(op, cabin)
        assert btag.ifc_class in allowed_classes
        assert btag.object_type != ""
        ifc_dict = btag.to_ingetrazo_ifc(op.name)
        delivery = ifc_dict["delivery"]
        assert isinstance(delivery, dict)
        if btag.ifc_class == "IfcSpace":
            assert "material" not in delivery
            assert "tag" not in delivery
            assert delivery["room_number"] in {"101", "102", "103"}
        else:
            assert delivery["tag"] != ""
            assert "_" in str(delivery["material"])

    sched = summarize_bim_stock_schedule(cabin)
    assert sched["tagged_physical_elements"] == cabin.metrics.solid_count
    assert sched["tagged_room_spaces"] == 3

    spaces = sched["spaces"]
    assert isinstance(spaces, list)
    total_space_area = sum(float(sp["net_floor_area_m2"]) for sp in spaces)  # type: ignore[arg-type]
    expected_net_rooms = sum(r.net_finish_area_m2 for r in cabin.inner_shells)
    assert math.isclose(total_space_area, expected_net_rooms, abs_tol=1e-3)

    skus = {
        str(row["object_type"]): row
        for row in sched["stock_skus"]  # type: ignore[union-attr]
    }
    # Honest 1-sided sheetrock & subfloor areas (never ~2x closed-solid surface area)
    subfloor_sku = skus["Sheet_4x8_3_4in_TG_Subfloor"]
    expected_base_m2 = (24.0 * FOOT_M) * (16.0 * FOOT_M)
    assert math.isclose(
        float(subfloor_sku["net_area_1sided_m2"]),
        expected_base_m2,
        abs_tol=1e-2,
    )
    assert math.isclose(
        float(subfloor_sku["net_4x8_sheets_exact"]),
        expected_base_m2 / SHEET_4X8_AREA_M2,
        abs_tol=1e-2,
    )

    ceil_gyp = skus["Sheet_4x8_1_2in_CeilingSheetrock"]
    assert math.isclose(
        float(ceil_gyp["net_area_1sided_m2"]),
        expected_net_rooms,
        abs_tol=1e-2,
    )

    wall_gyp = skus["Sheet_4x8_1_2in_WallSheetrock"]
    assert 60.0 < float(wall_gyp["net_area_1sided_m2"]) < 90.0
    assert float(wall_gyp["gross_area_1sided_m2"]) > float(wall_gyp["net_area_1sided_m2"])


def test_cabin_systems_lessons_in_ledger() -> None:
    """Verify sequential-systems, compiler-loop, and 1-sided BIM lessons are registered."""
    expected_slugs = {
        "sequential-systems-dual-framing-edges",
        "compiler-loop-describe-lint-impact",
        "one-sided-bim-sheets-and-ifc-spaces",
    }
    ledger_slugs = {lesson.slug for lesson in LESSONS_LEDGER}
    assert expected_slugs.issubset(ledger_slugs)

    cabin_lessons = {lesson.slug for lesson in lessons_for_project("cabin-systems")}
    assert expected_slugs.issubset(cabin_lessons)
