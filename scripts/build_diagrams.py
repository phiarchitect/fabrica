"""Generate compass-and-straightedge SVG card plates for Fabrica documentation.

Zero Bezier commands - pure straightedge lines, circles, and circular arcs in the
adaptive dark/light ``medallion-coin`` visual grammar of ``phiarchitect.com``.
"""

from __future__ import annotations

import html
import math
from pathlib import Path
from typing import Any

W, H = 320.0, 200.0
CX, CY = 160.0, 100.0
PHI = (1.0 + math.sqrt(5.0)) / 2.0


def polar(cx: float, cy: float, r: float, deg: float) -> tuple[float, float]:
    """Return ``(x, y)`` on circle ``(cx, cy, r)`` at angle ``deg``."""
    rad = math.radians(deg)
    return (cx + r * math.cos(rad), cy + r * math.sin(rad))


def arc_path(cx: float, cy: float, r: float, deg1: float, deg2: float) -> str:
    """Return exact SVG circular arc path (``M ... A ...`` only)."""
    x1, y1 = polar(cx, cy, r, deg1)
    x2, y2 = polar(cx, cy, r, deg2)
    delta = deg2 - deg1
    sweep = 1 if delta >= 0.0 else 0
    large = 1 if abs(delta) > 180.0 else 0
    return f"M {x1:.2f} {y1:.2f} A {r:.2f} {r:.2f} 0 {large} {sweep} {x2:.2f} {y2:.2f}"


class PlateBuilder:
    """Four-layer straightedge-and-compass SVG diagram builder."""

    def __init__(self) -> None:
        """Initialize the four vector layers with a drafting grid."""
        self.layers: dict[str, list[dict[str, Any]]] = {
            "scaffold": [],
            "golden": [],
            "detail": [],
            "primary": [],
        }
        self._add_frame()

    def _add_frame(self) -> None:
        # Subtle architectural drafting grid and crosshairs
        for x in range(40, 320, 40):
            self.line("scaffold", float(x), 14.0, float(x), H - 14.0)
        for y in range(40, 200, 40):
            self.line("scaffold", 14.0, float(y), W - 14.0, float(y))
        self.rect("detail", 12.0, 12.0, W - 24.0, H - 24.0)

    def circle(
        self, layer: str, cx: float, cy: float, r: float, *, filled: bool = False
    ) -> None:
        """Add a circle primitive."""
        self.layers[layer].append(
            {"kind": "circle", "cx": cx, "cy": cy, "r": r, "filled": filled}
        )

    def line(self, layer: str, x1: float, y1: float, x2: float, y2: float) -> None:
        """Add a straightedge line segment."""
        self.layers[layer].append(
            {"kind": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2}
        )

    def arc(
        self, layer: str, cx: float, cy: float, r: float, deg1: float, deg2: float
    ) -> None:
        """Add a circular arc primitive."""
        self.layers[layer].append(
            {"kind": "arc", "d": arc_path(cx, cy, r, deg1, deg2)}
        )

    def polygon(
        self, layer: str, pts: list[tuple[float, float]], *, closed: bool = True
    ) -> None:
        """Add a polygon or polyline as straightedge segments."""
        count = len(pts) if closed else len(pts) - 1
        for i in range(count):
            p1 = pts[i]
            p2 = pts[(i + 1) % len(pts)]
            self.line(layer, p1[0], p1[1], p2[0], p2[1])

    def rect(self, layer: str, x: float, y: float, w: float, h: float) -> None:
        """Add a rectangle."""
        self.polygon(layer, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)])

    def node(self, layer: str, cx: float, cy: float, r: float = 3.2) -> None:
        """Add a concentric working-point datum node."""
        self.circle(layer, cx, cy, r)
        self.circle(layer, cx, cy, r * 0.45, filled=True)


def render_svg(layers: dict[str, list[dict[str, Any]]], label: str) -> str:
    """Serialize layers to adaptive dark/light SVG."""
    escaped = html.escape(label, quote=True)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {int(W)} {int(H)}" '
        f'width="640" height="400" class="euclid-graphic fabrica-plate" '
        f'role="img" aria-label="{escaped}">',
        "  <style>",
        "    .fabrica-plate {",
        "      --pl-bg: #0d1017; --pl-fg: #eef2f7;",
        "      --pl-det: #8e9db2; --pl-scaf: #334155; --pl-gold: #d4af37;",
        "    }",
        "    @media (prefers-color-scheme: light) {",
        "      .fabrica-plate {",
        "        --pl-bg: #f8f5ee; --pl-fg: #181c24;",
        "        --pl-det: #556173; --pl-scaf: #cbd5e1; --pl-gold: #b07f10;",
        "      }",
        "    }",
        "    body.light-mode .fabrica-plate {",
        "      --pl-bg: #f8f5ee; --pl-fg: #181c24;",
        "      --pl-det: #556173; --pl-scaf: #cbd5e1; --pl-gold: #b07f10;",
        "    }",
        "  </style>",
        f'  <rect width="{int(W)}" height="{int(H)}" fill="var(--pl-bg, #0d1017)"/>',
    ]
    specs = (
        ("scaffold", "var(--pl-scaf, #334155)", 0.65, 0.55),
        ("detail", "var(--pl-det, #8e9db2)", 1.05, 0.85),
        ("golden", "var(--pl-gold, #d4af37)", 1.45, 0.96),
        ("primary", "var(--pl-fg, #eef2f7)", 1.9, 1.0),
    )
    for name, stroke, width, opacity in specs:
        out.append(
            f'  <g class="layer-{name}" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linecap="round" fill="none" opacity="{opacity}">'
        )
        for el in layers[name]:
            if el["kind"] == "circle":
                fill = stroke if el["filled"] else "none"
                out.append(
                    f'    <circle cx="{el["cx"]:.2f}" cy="{el["cy"]:.2f}" '
                    f'r="{el["r"]:.2f}" fill="{fill}"/>'
                )
            elif el["kind"] == "line":
                out.append(
                    f'    <line x1="{el["x1"]:.2f}" y1="{el["y1"]:.2f}" '
                    f'x2="{el["x2"]:.2f}" y2="{el["y2"]:.2f}"/>'
                )
            elif el["kind"] == "arc":
                out.append(f'    <path d="{el["d"]}"/>')
        out.append("  </g>")
    out.append("</svg>\n")
    return "\n".join(out)


def plate_workshop() -> PlateBuilder:
    """Five augmented-architect roles arranged around the central executive eye."""
    pb = PlateBuilder()
    pb.circle("golden", CX, CY, 56.0)
    pb.circle("primary", CX, CY, 18.0)
    pb.node("golden", CX, CY, 4.5)
    pts = [polar(CX, CY, 56.0, -90.0 + k * 72.0) for k in range(5)]
    pb.polygon("detail", pts)
    for x, y in pts:
        pb.line("golden", CX, CY, x, y)
        pb.circle("primary", x, y, 14.0)
        pb.node("golden", x, y, 3.0)
    return pb


def plate_role_surveyor() -> PlateBuilder:
    """Working Point datum, concentric contours, and regulating survey rays."""
    pb = PlateBuilder()
    wp = (CX - 35.0, CY + 28.0)
    for r in (28.0, 54.0, 82.0, 112.0):
        pb.arc("detail", wp[0], wp[1], r, -90.0, 0.0)
    for deg in (-85.0, -65.0, -45.0, -25.0, -5.0):
        p2 = polar(wp[0], wp[1], 122.0, deg)
        pb.line("golden" if deg == -45.0 else "detail", wp[0], wp[1], p2[0], p2[1])
    pb.line("primary", wp[0] - 24.0, wp[1], wp[0] + 135.0, wp[1])
    pb.line("primary", wp[0], wp[1] + 24.0, wp[0], wp[1] - 115.0)
    pb.node("golden", wp[0], wp[1], 6.0)
    return pb


def plate_role_master_builder() -> PlateBuilder:
    """Framing square, watertight solid cube, and 3-4-5 right proof."""
    pb = PlateBuilder()
    # Isometric 2-manifold cube
    r = 46.0
    verts = [polar(CX, CY, r, -90.0 + k * 60.0) for k in range(6)]
    pb.polygon("primary", verts)
    for k in (0, 2, 4):
        pb.line("primary", CX, CY, verts[k][0], verts[k][1])
    for k in (1, 3, 5):
        pb.line("detail", CX, CY, verts[k][0], verts[k][1])
    pb.circle("golden", CX, CY, r)
    for x, y in verts:
        pb.node("golden", x, y, 2.8)
    pb.node("golden", CX, CY, 4.5)
    return pb


def plate_role_codes() -> PlateBuilder:
    """8-activity layered schedule matrix and deterministic clearance gauges."""
    pb = PlateBuilder()
    for i in range(5):
        y = 42.0 + i * 28.0
        pb.line("detail", 56.0, y, 264.0, y)
        pb.rect("primary", 62.0, y - 8.0, 34.0 + i * 26.0, 16.0)
        pb.node("golden", 62.0 + 34.0 + i * 26.0, y, 3.0)
    pb.line("golden", 242.0, 30.0, 242.0, 170.0)
    return pb


def plate_role_lighting() -> PlateBuilder:
    """Heliodon solar arcs, locked camera frustum, and Red Poche section plane."""
    pb = PlateBuilder()
    pb.line("primary", 46.0, 148.0, 274.0, 148.0)
    pb.arc("golden", CX, 148.0, 96.0, -165.0, -15.0)
    pb.arc("detail", CX, 148.0, 68.0, -160.0, -20.0)
    for deg in (-135.0, -90.0, -45.0):
        sun = polar(CX, 148.0, 96.0, deg)
        pb.line("golden", sun[0], sun[1], CX, 148.0)
        pb.node("golden", sun[0], sun[1], 4.0)
    pb.rect("primary", CX - 34.0, 108.0, 68.0, 40.0)
    pb.line("golden", CX, 42.0, CX, 162.0)
    return pb


def plate_role_docent() -> PlateBuilder:
    """Single scene graph fanning into CAD, WebGL, and published Design Manual."""
    pb = PlateBuilder()
    src = (78.0, CY)
    targets = [(238.0, 50.0), (238.0, CY), (238.0, 150.0)]
    pb.circle("primary", src[0], src[1], 24.0)
    pb.node("golden", src[0], src[1], 4.5)
    for tx, ty in targets:
        pb.line("golden", src[0] + 24.0, src[1], tx - 22.0, ty)
        pb.rect("primary", tx - 22.0, ty - 16.0, 44.0, 32.0)
        pb.node("golden", tx - 22.0, ty, 3.0)
    return pb


def plate_modules() -> PlateBuilder:
    """Eight concentric Python package modules orbiting core phiarchitect.fabrica."""
    pb = PlateBuilder()
    pb.circle("primary", CX, CY, 22.0)
    pb.circle("golden", CX, CY, 62.0)
    pb.node("golden", CX, CY, 4.0)
    for k in range(8):
        deg = -90.0 + k * 45.0
        mx, my = polar(CX, CY, 62.0, deg)
        p_in = polar(CX, CY, 22.0, deg)
        pb.line("detail", p_in[0], p_in[1], mx, my)
        pb.rect("primary", mx - 12.0, my - 9.0, 24.0, 18.0)
        pb.node("golden", mx, my, 2.6)
    return pb


def plate_demos() -> PlateBuilder:
    """Executable CLI pipeline stepping from seed parameters to verified output."""
    pb = PlateBuilder()
    xs = (72.0, 130.0, 190.0, 248.0)
    for i, x in enumerate(xs):
        pb.circle("primary" if i in (0, 3) else "detail", x, CY, 20.0)
        pb.node("golden", x, CY, 3.4)
        if i < len(xs) - 1:
            pb.line("golden", x + 20.0, CY, xs[i + 1] - 20.0, CY)
    pb.arc("detail", CX, CY, 88.0, -150.0, -30.0)
    pb.arc("detail", CX, CY, 88.0, 30.0, 150.0)
    return pb


def plate_lesson_overlay() -> PlateBuilder:
    """Rotated parametric overlay polygons locking onto irregular source lines."""
    pb = PlateBuilder()
    for rot, layer in ((0.0, "detail"), (12.0, "golden"), (24.0, "primary")):
        pts = [polar(CX, CY, 58.0, rot + k * 90.0) for k in range(4)]
        pb.polygon(layer, pts)
    pb.circle("golden", CX, CY, 58.0)
    pb.node("golden", CX, CY, 4.0)
    return pb


def plate_lesson_components() -> PlateBuilder:
    """Reusable parametric hardware module instanced across an assembly grid."""
    pb = PlateBuilder()
    for gx in (92.0, 160.0, 228.0):
        for gy in (68.0, 132.0):
            pb.rect("primary", gx - 20.0, gy - 16.0, 40.0, 32.0)
            pb.circle("golden", gx, gy, 8.0)
            pb.node("golden", gx, gy, 2.5)
    pb.line("detail", 92.0, 68.0, 228.0, 132.0)
    pb.line("detail", 92.0, 132.0, 228.0, 68.0)
    return pb


def plate_lesson_layers() -> PlateBuilder:
    """Eight stratified Capas 2.0 activity planes locked to one vertical datum."""
    pb = PlateBuilder()
    pb.line("golden", CX, 24.0, CX, 176.0)
    for k in range(6):
        y = 38.0 + k * 24.0
        pts = [(CX - 76.0, y), (CX, y - 10.0), (CX + 76.0, y), (CX, y + 10.0)]
        pb.polygon("primary" if k in (0, 2, 5) else "detail", pts)
        pb.node("golden", CX, y, 2.8)
    return pb


def plate_lesson_extensions() -> PlateBuilder:
    """Modular IngeTrazo API 2 plugins docking into an untouched core host."""
    pb = PlateBuilder()
    pb.rect("primary", CX - 34.0, CY - 34.0, 68.0, 68.0)
    pb.circle("golden", CX, CY, 18.0)
    for dx, dy in ((-88.0, 0.0), (88.0, 0.0), (0.0, -68.0), (0.0, 68.0)):
        px, py = CX + dx, CY + dy
        pb.rect("detail", px - 22.0, py - 14.0, 44.0, 28.0)
        pb.line("golden", CX + dx * 0.38, CY + dy * 0.50, px - dx * 0.25, py - dy * 0.20)
        pb.node("golden", px, py, 3.0)
    return pb


def main() -> None:
    """Generate all Fabrica SVG plates into ``docsrc/_static/diagrams/``."""
    out_dir = Path(__file__).resolve().parents[1] / "docsrc" / "_static" / "diagrams"
    out_dir.mkdir(parents=True, exist_ok=True)
    catalog: dict[str, tuple[str, PlateBuilder]] = {
        "section_workshop.svg": ("Fabrica Workshop Five Roles Diagram", plate_workshop()),
        "section_modules.svg": ("Fabrica Python Modules Architecture", plate_modules()),
        "section_demos.svg": ("Fabrica Executable CLI Pipeline", plate_demos()),
        "role_surveyor.svg": ("Surveyor Clerk Working Point Datum", plate_role_surveyor()),
        "role_master_builder.svg": (
            "Master Builder Clerk Watertight Solid Cube",
            plate_role_master_builder(),
        ),
        "role_codes_quantities.svg": (
            "Codes and Quantities Deterministic Schedules",
            plate_role_codes(),
        ),
        "role_lighting_photography.svg": (
            "Lighting and Photography Heliodon and Section",
            plate_role_lighting(),
        ),
        "role_docent_manual.svg": (
            "Docent and Manual Single Graph Dual Output",
            plate_role_docent(),
        ),
        "lesson_overlay.svg": (
            "Cut-and-Try Rotated Parametric Overlay Proof",
            plate_lesson_overlay(),
        ),
        "lesson_components.svg": (
            "Modular Reusable Hardware Components Grid",
            plate_lesson_components(),
        ),
        "lesson_layers.svg": (
            "Capas 2.0 Eight Activity Layers and Layer 0 Rule",
            plate_lesson_layers(),
        ),
        "lesson_extensions.svg": (
            "IngeTrazo Extension API 2 Plugin Architecture",
            plate_lesson_extensions(),
        ),
    }
    for filename, (label, builder) in catalog.items():
        target = out_dir / filename
        target.write_text(render_svg(builder.layers, label), encoding="utf-8")
        print(f"wrote {target.name}")


if __name__ == "__main__":
    main()
