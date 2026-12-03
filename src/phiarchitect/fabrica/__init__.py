"""Public package interface for ``phiarchitect.fabrica``."""

from __future__ import annotations

from .app import main, run
from .atelier import ATELIER_ROLES, AtelierRole, get_role
from .lessons import LESSONS_LEDGER, ProcessLesson, lessons_for_project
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
    "LESSONS_LEDGER",
    "AssemblySpec",
    "AtelierRole",
    "DesignRequirement",
    "ProcessLesson",
    "ProjectBrief",
    "ToolchainTarget",
    "TradeDivision",
    "__version__",
    "get_role",
    "lessons_for_project",
    "main",
    "run",
]
