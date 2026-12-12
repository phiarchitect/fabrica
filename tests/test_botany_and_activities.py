"""Unit tests for canonical activities, distilled lessons, and Hybrid C+B+D botany."""

from __future__ import annotations

import json
import math

import pytest

import phiarchitect.fabrica as pkg
from phiarchitect.fabrica import (
    CANONICAL_ACTIVITY_LAYERS,
    COASTAL_OREGON_SPECIES,
    LESSONS_LEDGER,
    SPECIES_CATALOG,
    WILLAMETTE_VALLEY_SPECIES,
    ActivityDomain,
    SiteDatum,
    TreeSpec,
    build_approach_b_maquette,
    build_approach_c_sprigs,
    build_approach_d_hero,
    detect_trees_from_chm,
    get_activity_layer,
    tree_instance_transform,
)
from phiarchitect.fabrica.ingetrazo_kit import ear_clip_2d


def test_canonical_activities_and_cli(capsys: pytest.CaptureFixture[str]) -> None:
    """All 8 architectural activities are registered and exposed via CLI."""
    assert len(CANONICAL_ACTIVITY_LAYERS) == 8
    assert len(ActivityDomain) == 8
    site_layer = get_activity_layer(ActivityDomain.LANDSCAPE_TREES)
    assert site_layer.layer_name == "02_Landscape_Trees"
    assert site_layer.role == "trees"

    assert pkg.run(["activities", "--json"]) == 0
    acts = json.loads(capsys.readouterr().out)
    assert len(acts) == 8
    assert acts[0]["layer_name"] == "00_Survey_Datum"

    assert pkg.run(["species", "--json"]) == 0
    sp_list = json.loads(capsys.readouterr().out)
    assert len(sp_list) == len(SPECIES_CATALOG)
    assert len(SPECIES_CATALOG) == 12
    assert {
        "sitka_spruce",
        "western_hemlock",
        "western_redcedar",
        "pacific_rhododendron",
        "california_laurel",
        "red_alder",
    }.issubset(COASTAL_OREGON_SPECIES)
    assert any(item["slug"] == "sitka_spruce" for item in sp_list)


def test_distilled_lessons_cover_all_five_atelier_roles() -> None:
    """Distilled lessons ledger covers arch-code as well as survey/model/render/docent."""
    assert len(LESSONS_LEDGER) >= 14
    covered_roles = {lesson.clerk_role for lesson in LESSONS_LEDGER}
    assert {"arch-survey", "arch-model", "arch-code", "arch-render", "arch-docent"}.issubset(
        covered_roles
    )


@pytest.mark.parametrize("species", (*COASTAL_OREGON_SPECIES, *WILLAMETTE_VALLEY_SPECIES))
def test_approach_b_maquettes_strictly_watertight(species: str) -> None:
    """Every canonical Approach B tree maquette passes unpaired == 0 manifold verification."""
    mesh = build_approach_b_maquette(species)
    assert mesh.tri_count > 100
    assert mesh.unpaired_edge_count() == 0
    assert len(mesh.edge_pos) > 0


@pytest.mark.parametrize("species", COASTAL_OREGON_SPECIES)
def test_approach_c_and_d_sprig_cards_have_uvs_and_density(species: str) -> None:
    """Approach C and D coastal trees emit bark + UV-mapped foliage cards with higher D density."""
    c_mesh = build_approach_c_sprigs(species)
    d_mesh = build_approach_d_hero(species, variant=0)
    assert c_mesh.tri_count > 200
    assert d_mesh.tri_count > c_mesh.tri_count * 1.8
    assert any(u > 0.001 for u in c_mesh.uv)


def test_isotropic_tree_transform_and_datum() -> None:
    """Tree instance transform respects isotropic HR scaling and pluggable ground callback."""
    datum = SiteDatum(
        name="Site Datum WP #1",
        lat_deg=45.0,
        lon_deg=-123.0,
        utm_zone="10N",
        utm_easting=500000.0,
        utm_northing=4983000.0,
    )
    assert datum.to_dict()["utm_zone"] == "10N"

    spec = TreeSpec(
        tree_id="specimen-01",
        x_m=12.5,
        y_m=-8.0,
        height_m=21.6,
        crown_radius_m=6.0,
        species="sitka_spruce",
        status="target_remove",
        lean_deg=8.0,
        lean_az_deg=255.0,
    )
    tx, ty, tz, rot, sx, sy, sz = tree_instance_transform(spec, lambda x, y: 22.0 + 0.01 * x)
    assert math.isclose(tx, 12.5)
    assert math.isclose(ty, -8.0)
    assert math.isclose(tz, 22.125)
    assert 0.0 <= rot < math.tau
    assert math.isclose(sx, 6.0)
    assert math.isclose(sz, 21.6 / SPECIES_CATALOG["sitka_spruce"].canonical_hr)
    assert 0.8 <= sy / sx <= 1.2


def test_chm_peak_detection_and_building_exclusion() -> None:
    """CHM tree detector recovers synthetic canopy peaks while respecting building masks."""
    np = pytest.importorskip("numpy")
    chm = np.zeros((40, 40), dtype=np.float32)
    yy, xx = np.mgrid[0:40, 0:40]
    # Two synthetic coastal conifers (h=26m at r=12,c=10; h=15m at r=26,c=28)
    chm = np.maximum(chm, 26.0 * np.exp(-((yy - 12) ** 2 + (xx - 10) ** 2) / 14.0))
    chm = np.maximum(chm, 15.0 * np.exp(-((yy - 26) ** 2 + (xx - 28) ** 2) / 12.0))
    # Plus a building roof box at r=8..14, c=26..34 (masked out!)
    bldg_mask = np.zeros((40, 40), dtype=bool)
    chm[8:15, 26:35] = 10.0
    bldg_mask[7:16, 25:36] = True

    trees = detect_trees_from_chm(
        chm,
        origin_easting=20.0,
        origin_northing=20.0,
        utm_e0=0.0,
        utm_n1=40.0,
        exclude_mask=bldg_mask,
        min_height_m=5.0,
        min_spacing_px=4,
    )
    assert len(trees) == 2
    assert trees[0].species == "sitka_spruce"
    assert math.isclose(trees[0].height_m, 26.0, abs_tol=0.5)
    assert math.isclose(trees[1].height_m, 15.0, abs_tol=0.5)


def test_concave_l_shape_ear_clip() -> None:
    """Ear-clipping triangulator produces exact n - 2 triangles for concave L-shaped footprint."""
    l_poly = [(0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (4.0, 4.0), (4.0, 10.0), (0.0, 10.0)]
    tris = ear_clip_2d(l_poly)
    assert len(tris) == len(l_poly) - 2
