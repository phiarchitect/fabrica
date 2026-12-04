"""Tests for ``phiarchitect.fabrica.tectonics`` constraint verification engine."""

from __future__ import annotations

from phiarchitect.fabrica.tectonics import (
    FORD_TRANSIT_2025_MR,
    LIMA_PLY_18MM,
    US_PLY_3_4,
    KitDesign,
    PanelPart,
    PrefabModule,
    evaluate_kit_constraints,
)


def _sample_kit(*, sheets: int = 16, pack_w_mm: float = 1160.0) -> KitDesign:
    frame_half = PanelPart(
        name="Vacuated Rhombus Half",
        count=2,
        bbox_w_mm=880.0,
        bbox_l_mm=1640.0,
        net_area_m2=0.62,
    )
    spline = PanelPart(
        name="120-deg Dihedral Spline",
        count=4,
        bbox_w_mm=140.0,
        bbox_l_mm=420.0,
        net_area_m2=0.05,
        from_offcut=True,
    )
    mod = PrefabModule(
        name="Rhombic Vault Panel",
        count=12,
        pack_w_mm=pack_w_mm,
        pack_l_mm=1640.0,
        pack_h_mm=90.0,
        parts=(frame_half, spline),
        site_bolts=4,
    )
    return KitDesign(
        slug="rhombica-test",
        title="Rhombica Test Kit",
        polyhedron_family="Rhombic Dodecahedron",
        dihedral_angles_deg=(120.0,),
        footprint_m2=17.5,
        philomath_height_mm=2640.0,
        lima_height_mm=2880.0,
        ada_clear_width_mm=1220.0,
        min_headroom_mm=2180.0,
        sheet_count_nested=sheets,
        modules=(mod,),
    )


def test_compliant_kit_passes_us_and_lima_stocks() -> None:
    """A balanced polyhedral kit passes all gates for both US and Lima plywood stocks."""
    kit = _sample_kit()
    report_us = evaluate_kit_constraints(kit, stock=US_PLY_3_4)
    report_lima = evaluate_kit_constraints(kit, stock=LIMA_PLY_18MM)
    assert report_us.passed_all is True
    assert report_lima.passed_all is True
    assert report_us.max_module_mass_kg < FORD_TRANSIT_2025_MR.max_two_person_lift_kg
    assert report_us.to_dict()["passed_count"] == len(report_us.checks)


def test_oversized_van_module_and_sheet_overrun_fail() -> None:
    """Exceeding the 20-sheet cap or Transit bay triggers deterministic gate failures."""
    bad = _sample_kit(sheets=24, pack_w_mm=1750.0)
    report = evaluate_kit_constraints(bad)
    assert report.passed_all is False
    failed = {c.name for c in report.checks if not c.passed}
    assert "Sheet budget" in failed
    assert "2025 Ford Transit pack-out" in failed
