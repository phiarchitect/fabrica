# SPDX-License-Identifier: GPL-3.0-or-later
"""Fabrica Site — 8-Activity Layers, Site Boundaries & Solid Gate for IngeTrazo.

Native IngeTrazo Extension API 2 (``setup(app)``) plugin providing:
* One-click scaffolding of Fabrica's 8 canonical ``Capas 2.0`` activity layers mapped to
  Yeomans Scale of Permanence, Brand 6S, UniFormat, and IFC4.3.
* Import of generic georeferenced site catalogs (site boundaries and pitched buildings)
  stored in ``app.document_data()`` with 1-step undo.
* Live architectural area summary and automated ``core.solids.solid_report`` manifold
  gate (``unpaired == 0``).
* Viewport boundary overlays + Sheet Composer vector site annotations.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_FAB_SRC = Path(__file__).resolve().parent.parent / "src"
if _FAB_SRC.is_dir() and str(_FAB_SRC) not in sys.path:
    sys.path.insert(0, str(_FAB_SRC))

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.bim import tag_group
from core.group import Group
from core.history import SnapshotImport
from core.mesh import Mesh

from phiarchitect.fabrica.ingetrazo_kit import (
    add_boundary_ribbon_m,
    add_pitched_building_m,
    audit_scene_solids,
    register_fabrica_materials,
    scaffold_activity_layers,
)

KEY = "fabrica_site"


def _draw_site_overlays(app: Any, viewport: Any, painter: QPainter) -> None:
    """Paint site boundary outlines stored in ``app.document_data()``."""
    data = app.document_data(default={}) or {}
    boundaries = data.get("boundaries", [])
    if not boundaries or not hasattr(app, "world_to_pixels"):
        return
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    for bnd in boundaries:
        ring = bnd.get("ring_xyz_m") or []
        if len(ring) < 3:
            continue
        px, py, in_front = app.world_to_pixels(ring)
        is_sub = bool(bnd.get("subject"))
        pen = QPen(
            QColor(50, 230, 120, 230) if is_sub else QColor(220, 226, 232, 130),
            2.2 if is_sub else 1.0,
        )
        painter.setPen(pen)
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            if in_front[i] and in_front[j]:
                painter.drawLine(QPointF(px[i], py[i]), QPointF(px[j], py[j]))


def _sheet_site_annotations(app: Any, _scene: Any, _sheet: Any) -> dict[str, Any]:
    """Emit crisp vector site boundary lines and labels onto Sheet Composer PDFs."""
    data = app.document_data(default={}) or {}
    polylines: list[dict[str, Any]] = []
    texts: list[dict[str, Any]] = []
    for bnd in data.get("boundaries", []):
        ring = bnd.get("ring_xyz_m") or []
        if len(ring) < 3:
            continue
        is_sub = bool(bnd.get("subject"))
        col = (0.12, 0.56, 0.28) if is_sub else (0.55, 0.55, 0.55)
        closed = [*ring, ring[0]]
        polylines.append({"points": closed, "color": col, "width": 0.35 if is_sub else 0.15})
        cent = bnd.get("centroid_xyz_m")
        if is_sub and cent:
            lbl = str(bnd.get("name", "")).strip()
            if lbl:
                texts.append({"position": tuple(cent), "text": lbl, "color": col})
    return {"polylines": polylines, "texts": texts}


def setup(app: Any) -> None:
    """Register Fabrica Site panel, activity-layer scaffolder, solid gate, and overlays."""
    panel = QWidget()
    lay = QVBoxLayout(panel)
    lay.setContentsMargins(6, 6, 6, 6)

    hdr = QLabel("<b>Fabrica Site & Activity Kit</b><br/>Capas 2.0 · IFC4.3 · Solid Gate")
    hdr.setWordWrap(True)
    lay.addWidget(hdr)

    report = QTextEdit()
    report.setReadOnly(True)
    report.setMinimumHeight(170)

    def _refresh_summary() -> None:
        scene = app.scene
        if scene is None:
            return
        data = app.document_data(default={}) or {}
        boundaries = [b for b in data.get("boundaries", []) if b.get("subject")]
        site_sf = sum(float(b.get("area_sf", 0.0)) for b in boundaries)
        bldg_sf = sum(
            float(b.get("area_sf", 0.0)) for b in data.get("buildings", []) if b.get("subject")
        )
        trees = [
            (getattr(g, "ext", None) or {}).get("fabrica_trees")
            for g in getattr(scene, "groups", [])
            if isinstance((getattr(g, "ext", None) or {}).get("fabrica_trees"), dict)
        ]
        lines = [
            f"Layers: {len(getattr(scene, 'layers', []))} | Groups: {len(getattr(scene, 'groups', []))}",
            f"Subject Site Boundaries: {len(boundaries)} ({site_sf:,.0f} SF / {site_sf / 43560.0:.2f} ac)",
            f"Subject Buildings: {bldg_sf:,.0f} SF",
            f"Trees: {len(trees)} total",
        ]
        report.setPlainText("\n".join(lines))

    def _scaffold_layers() -> None:
        vp = app.viewport
        if vp is None:
            return

        def mutate(scene: Any) -> None:
            scaffold_activity_layers(scene)
            register_fabrica_materials(scene)

        vp.history.execute(SnapshotImport(mutate))
        vp.notify_scene_changed()
        _refresh_summary()

    def _run_solid_audit() -> None:
        scene = app.scene
        if scene is None:
            return
        res = audit_scene_solids(scene)
        msg = (
            f"Solid Gate Audit:\n"
            f"  Groups checked: {res['group_count']}\n"
            f"  Watertight (unpaired==0): {res['solid_count']}\n"
            f"  Non-solid: {res['non_solid_count']}\n"
            f"  Total Solid Volume: {res['total_volume_m3']:,.1f} m3"
        )
        if res["non_solid_names"]:
            msg += "\n  Flagged: " + ", ".join(res["non_solid_names"][:10])
        report.setPlainText(msg)

    def _import_site_catalog() -> None:
        vp = app.viewport
        if vp is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            app.window, "Import Fabrica Site Catalog JSON", "", "JSON Files (*.json)"
        )
        if not path:
            return
        cat = json.loads(Path(path).read_text())

        def mutate(scene: Any) -> None:
            scaffold_activity_layers(scene)
            mats = register_fabrica_materials(scene)
            m_bnd = Mesh()
            for bnd in cat.get("boundaries", []):
                z_p = float(bnd.get("z_med_m", 0.0))
                add_boundary_ribbon_m(
                    m_bnd,
                    bnd["ring_xy_m"],
                    lambda _x, _y, zv=z_p: zv,
                    mats["fab_boundary_subject"]
                    if bnd.get("subject")
                    else mats["fab_boundary_context"],
                )
            g_bnd = Group(mesh=m_bnd, name="Site_Boundaries")
            g_bnd.layer = "01_Site_Terrain_Access"
            tag_group(g_bnd, "IfcSite", "Site_Boundaries")
            scene.groups.append(g_bnd)

            for b in cat.get("buildings", []):
                bm = Mesh()
                is_sub = bool(b.get("subject"))
                add_pitched_building_m(
                    bm,
                    b["ring_xy_m"],
                    float(b["z_base_m"]),
                    float(b["eave_h_m"]),
                    float(b["ridge_h_m"]),
                    mats["fab_wall_siding"] if is_sub else mats["fab_wall_context"],
                    mats["fab_roof_comp"] if is_sub else mats["fab_roof_context"],
                )
                bg = Group(mesh=bm, name=str(b.get("id", "building")))
                bg.layer = "05_Envelope_And_Roof"
                bg.ext = {KEY: {"kind": "building", "site_id": b.get("site_id", "")}}
                tag_group(bg, "IfcBuilding", bg.name)
                scene.groups.append(bg)

        vp.history.execute(SnapshotImport(mutate))
        app.set_document_data(
            {"boundaries": cat.get("boundaries", []), "buildings": cat.get("buildings", [])}
        )
        vp.notify_scene_changed()
        _refresh_summary()

    btn_layers = QPushButton("Scaffold 8 Activity Layers")
    btn_layers.clicked.connect(_scaffold_layers)
    btn_load = QPushButton("Import Site Catalog JSON…")
    btn_load.clicked.connect(_import_site_catalog)
    btn_audit = QPushButton("Audit Solids (unpaired == 0)")
    btn_audit.clicked.connect(_run_solid_audit)
    btn_refresh = QPushButton("Refresh Site Summary")
    btn_refresh.clicked.connect(_refresh_summary)

    for btn in (btn_layers, btn_load, btn_audit, btn_refresh):
        lay.addWidget(btn)
    lay.addWidget(report)

    dock = app.add_panel("Fabrica Site", panel)
    app.on_document_changed(_refresh_summary)
    app.add_overlay(lambda vp, painter: _draw_site_overlays(app, vp, painter))
    if hasattr(app, "add_sheet_annotations"):
        app.add_sheet_annotations(lambda sc, sh: _sheet_site_annotations(app, sc, sh))
    app.add_menu_action(
        "Fabrica Site…",
        lambda: app.show_panel(dock),
        tip="Scaffold Fabrica 8-Activity layers, import site catalogs, and run solid audits.",
    )
