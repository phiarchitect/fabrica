"""Command-line interface for ``phiarchitect.fabrica``."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence

from .atelier import ATELIER_ROLES
from .botany import SPECIES_CATALOG
from .lessons import LESSONS_LEDGER
from .vocabulary import CANONICAL_ACTIVITY_LAYERS, TradeDivision

__all__ = [
    "build_parser",
    "main",
    "run",
]


def build_parser() -> argparse.ArgumentParser:
    """Construct the command-line argument parser.

    Returns:
        Configured :class:`argparse.ArgumentParser` instance.
    """
    parser = argparse.ArgumentParser(
        prog="fabrica",
        description=(
            "Instrumental anchor for grounded AI-augmented architectural practice — "
            "processes, lessons learned, Engelbart's Augmented Architect workshop, "
            "activities, botanical species, trades, codes, IngeTrazo BIM/IFC, and FreeCAD."
        ),
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="summary",
        choices=("summary", "roles", "trades", "lessons", "activities", "species"),
        help="Inspection command to run (default: summary).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit structured JSON output.",
    )
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    """Execute the command-line workflow.

    Args:
        argv: Optional sequence of CLI arguments (defaults to empty list when ``None``).

    Returns:
        Exit code (``0`` on success).
    """
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else [])

    if args.command == "roles":
        payload = [
            {
                "slug": role.slug,
                "title": role.title,
                "loci": list(role.engelbart_loci),
                "tools": list(role.tools),
                "gate": role.verification_gate,
            }
            for role in ATELIER_ROLES
        ]
        if args.as_json:
            print(json.dumps(payload, indent=2))
        else:
            for role in ATELIER_ROLES:
                loci = ", ".join(f"[{loc}]" for loc in role.engelbart_loci)
                print(f"{role.slug:12s}  {role.title} ({loci})")
        return 0

    if args.command == "trades":
        trades = [trade.value for trade in TradeDivision]
        if args.as_json:
            print(json.dumps(trades, indent=2))
        else:
            for trade in trades:
                print(trade)
        return 0

    if args.command == "activities":
        payload = [spec.to_dict() for spec in CANONICAL_ACTIVITY_LAYERS]
        if args.as_json:
            print(json.dumps(payload, indent=2))
        else:
            for spec in CANONICAL_ACTIVITY_LAYERS:
                print(
                    f"{spec.layer_name:30s}  [{spec.role:12s}]  {spec.uniformat:34s}  "
                    f"({', '.join(spec.ifc_classes)})"
                )
        return 0

    if args.command == "species":
        payload = [
            {
                "slug": prof.slug,
                "common_name": prof.common_name,
                "botanical_name": prof.botanical_name,
                "region": prof.region,
                "habit": prof.habit,
                "canonical_hr": prof.canonical_hr,
            }
            for prof in SPECIES_CATALOG.values()
        ]
        if args.as_json:
            print(json.dumps(payload, indent=2))
        else:
            for prof in SPECIES_CATALOG.values():
                print(
                    f"{prof.slug:22s}  {prof.common_name:22s}  "
                    f"[{prof.region:17s}]  H/R={prof.canonical_hr:.2f}"
                )
        return 0

    if args.command == "lessons":
        payload = [
            {
                "slug": lesson.slug,
                "title": lesson.title,
                "source_project": lesson.source_project,
                "clerk_role": lesson.clerk_role,
                "vocabulary_terms": list(lesson.vocabulary_terms),
                "verification_gate": lesson.verification_gate,
            }
            for lesson in LESSONS_LEDGER
        ]
        if args.as_json:
            print(json.dumps(payload, indent=2))
        else:
            for lesson in LESSONS_LEDGER:
                print(f"{lesson.slug:36s}  [{lesson.source_project}] {lesson.title}")
        return 0

    summary = {
        "package": "phiarchitect.fabrica",
        "anchor_role": "instrumental",
        "mission": (
            "Instrumental anchor capturing grounded AI architecture processes, "
            "lessons learned, and buildable craft vocabulary."
        ),
        "sibling": "phiarchitect.holonica",
        "role_count": len(ATELIER_ROLES),
        "activity_count": len(CANONICAL_ACTIVITY_LAYERS),
        "species_count": len(SPECIES_CATALOG),
        "trade_count": len(TradeDivision),
        "lesson_count": len(LESSONS_LEDGER),
    }
    if args.as_json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Fabrica — {summary['mission']}")
        print(
            f"Atelier roles: {summary['role_count']} | "
            f"Activities: {summary['activity_count']} | "
            f"Species: {summary['species_count']} | "
            f"Trades: {summary['trade_count']} | "
            f"Lessons: {summary['lesson_count']}"
        )
    return 0


def main() -> None:
    """Console-script entry point."""
    raise SystemExit(run())
