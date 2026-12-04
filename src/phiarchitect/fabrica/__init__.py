"""Public package interface for ``phiarchitect.fabrica``."""

from __future__ import annotations

from .app import main, run
from .atelier import ATELIER_ROLES, AtelierRole, get_role
from .lessons import LESSONS_LEDGER, ProcessLesson, lessons_for_project
from .tectonics import (
    FORD_TRANSIT_2025_MR,
    LIMA_LIMINAL_SITE,
    LIMA_PLY_18MM,
    PHILOMATH_CHAMBERS_SITE,
    US_PLY_3_4,
    ConstraintCheck,
    ConstraintReport,
    KitDesign,
    PanelPart,
    PrefabModule,
    SheetStock,
    SiteEnvelope,
    TransportEnvelope,
    evaluate_kit_constraints,
)
from .vocabulary import (
    AssemblySpec,
    DesignRequirement,
    ProjectBrief,
    ToolchainTarget,
    TradeDivision,
)

__version__ = "0.1.0"

__all__ = [
    "ATELIER_ROLES",
    "FORD_TRANSIT_2025_MR",
    "LESSONS_LEDGER",
    "LIMA_LIMINAL_SITE",
    "LIMA_PLY_18MM",
    "PHILOMATH_CHAMBERS_SITE",
    "US_PLY_3_4",
    "AssemblySpec",
    "AtelierRole",
    "ConstraintCheck",
    "ConstraintReport",
    "DesignRequirement",
    "KitDesign",
    "PanelPart",
    "PrefabModule",
    "ProcessLesson",
    "ProjectBrief",
    "SheetStock",
    "SiteEnvelope",
    "ToolchainTarget",
    "TradeDivision",
    "TransportEnvelope",
    "__version__",
    "evaluate_kit_constraints",
    "get_role",
    "lessons_for_project",
    "main",
    "run",
]
