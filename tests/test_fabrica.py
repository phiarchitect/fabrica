"""Baseline verification tests for ``phiarchitect.fabrica``."""

from __future__ import annotations

import json

import pytest

import phiarchitect.fabrica as pkg
from phiarchitect.fabrica import (
    ATELIER_ROLES,
    LESSONS_LEDGER,
    AssemblySpec,
    DesignRequirement,
    ProjectBrief,
    ToolchainTarget,
    TradeDivision,
    get_role,
    lessons_for_project,
)


def test_version_and_cli_summary(capsys: pytest.CaptureFixture[str]) -> None:
    """Package exposes a semantic version and JSON summary CLI."""
    assert isinstance(pkg.__version__, str)
    assert pkg.__version__ == "0.3.0"
    assert pkg.run(["summary", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["package"] == "phiarchitect.fabrica"
    assert data["anchor_role"] == "instrumental"
    assert data["sibling"] == "phiarchitect.holonica"
    assert data["role_count"] == len(ATELIER_ROLES)
    assert data["lesson_count"] == len(LESSONS_LEDGER)


def test_cli_roles_trades_and_lessons(capsys: pytest.CaptureFixture[str]) -> None:
    """CLI lists workshop clerk roles, trade divisions, and project lessons."""
    assert pkg.run(["roles", "--json"]) == 0
    roles = json.loads(capsys.readouterr().out)
    assert any(role["slug"] == "arch-model" for role in roles)

    assert pkg.run(["trades", "--json"]) == 0
    trades = json.loads(capsys.readouterr().out)
    assert TradeDivision.CONCRETE.value in trades
    assert TradeDivision.PLUMBING.value in trades

    assert pkg.run(["lessons", "--json"]) == 0
    lessons = json.loads(capsys.readouterr().out)
    assert len(lessons) == len(LESSONS_LEDGER)
    assert len(lessons_for_project("mountangel")) >= 3


def test_get_role_lookup() -> None:
    """Atelier roles can be retrieved by canonical slug and reject unknown slugs."""
    role = get_role("arch-survey")
    assert role.title == "Surveyor Clerk"
    assert "1a12" in role.engelbart_loci
    with pytest.raises(KeyError):
        get_role("nonexistent-clerk")


def test_project_brief_coverage_and_trade_grouping() -> None:
    """ProjectBrief groups assemblies by trade and detects uncovered requirements."""
    req_covered = DesignRequirement(
        ref_id="r1",
        title="12-inch concrete foundation wall",
        discipline="structure",
        verification="unpaired == 0",
        code_reference="IRC R404",
    )
    req_missing = DesignRequirement(
        ref_id="r2",
        title="Code-compliant egress window",
        discipline="openings",
        verification="Clear opening >= 5.7 sq ft",
        code_reference="IRC R310",
    )
    wall = AssemblySpec(
        name="North Foundation Wall",
        ifc_class="IfcWall",
        trade=TradeDivision.CONCRETE,
        target=ToolchainTarget.INGETRAZO_BIM,
        nominal_thickness_mm=305,
        requirement_refs=("r1",),
    )
    brief = ProjectBrief(
        name="Test Pavilion",
        datum_name="WP #1",
        jurisdiction="IRC",
        requirements=(req_covered, req_missing),
        assemblies=(wall,),
    )
    grouped = brief.assemblies_by_trade()
    assert list(grouped.keys()) == [TradeDivision.CONCRETE]
    assert brief.unreferenced_requirements() == [req_missing]
    summary = brief.summary()
    assert summary["assembly_count"] == 1
    assert summary["uncovered_requirement_ids"] == ["r2"]
