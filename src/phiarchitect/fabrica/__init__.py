"""Public package interface for ``phiarchitect.fabrica``."""

from __future__ import annotations

from .app import main, run
from .atelier import ATELIER_ROLES, AtelierRole, get_role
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
    "AssemblySpec",
    "AtelierRole",
    "DesignRequirement",
    "ProjectBrief",
    "ToolchainTarget",
    "TradeDivision",
    "__version__",
    "get_role",
    "main",
    "run",
]
