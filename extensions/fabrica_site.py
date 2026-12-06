# SPDX-License-Identifier: GPL-3.0-or-later
"""Fabrica Site — 8-Activity Layers, Parcel Overlays & Stewardship Takeoffs for IngeTrazo.

Native IngeTrazo Extension API 2 (``setup(app)``) plugin providing:
* One-click scaffolding of Fabrica's 8 canonical ``Capas 2.0`` activity layers mapped to
  Yeomans Scale of Permanence, Brand 6S, UniFormat, and IFC4.3.
* Import of reconciled site catalogs (official parcels, de-canopied pitched buildings,
  yurts, and site boundaries) stored in ``app.document_data()`` with 1-step undo.
* Live stewardship takeoff table (managed parcel SF, building footprint SF, tree counts)
  and automated ``core.solids.solid_report`` manifold gate (``unpaired == 0``).
* Viewport parcel overlays + Sheet Composer vector parcel annotations.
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
    add_parcel_ribbon_m,
    add_pitched_building_m,
    add_yurt_m,
    audit_scene_solids,
    register_fabrica_materials,
    scaffold_activity_layers,
)

KEY = "fabrica_site"
M2_TO_SF = 10.7639104167


def _draw_site_overlays(app: Any, viewport: Any, painter: QPainter) -> None:
    """Paint parcel boundary outlines and labels stored in ``app.document_data()``."""
    data = app.document_data(default={}) or {}
    parcels = data.get("parcels", [])
    if not parcels or not hasattr(app, "world_to_pixels"):
        return
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    for parcel in parcels:
        ring = parcel.get("ring_xyz_m") or []
        if len(ring) < 3:
            continue
        px, py, in_front = app.world_to_pixels(ring)
        is_m = bool(parcel.get("managed"))
        pen = QPen(QColor(50, 230, 120, 230) if is_m else QColor(220, 226, 232, 130), 2.2 if is_m else 1.0)
        painter.setPen(pen)
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            if in_front[i] and in_front[j]:
                painter.drawLine(QPointF(px[i], py[i]), QPointF(px[j], py[j]))


def _sheet_site_annotations(app: Any, _scene: Any, _sheet: Any) -> dict[str, Any]:
    """Emit crisp vector parcel lines and taxlot labels onto Sheet Composer PDFs."""
    data = app.document_data(default={}) or {}
    polylines: list[dict[str, Any]] = []
    texts: list[dict[str, Any]] = []
    for parcel in data.get("parcels", []):
        ring = parcel.get("ring_xyz_m") or []
        if len(ring) < 3:
            continue
        is_m = bool(parcel.get("managed"))
        col = (0.12, 0.56, 0.28) if is_m else (0.55, 0.55, 0.55)
        closed = [*ring, ring[0]]
        polylines.append({"points": closed, "color": col, "width": 0.35 if is_m else 0.15})
        cent = parcel.get("centroid_xyz_m")
        if is_m and cent:
            lbl = f"{parcel.get('name', '')} ({parcel.get('taxlot', '')})".strip()
            texts.append({"position": tuple(cent), "text": lbl, "color": col})
    return {"polylines": polylines, "texts": texts}


def setup(app: Any) -> None:
    """Register Fabrica Site panel, activity-layer scaffolder, solid gate, and overlays."""
    panel = QWidget()
    lay = QVBoxLayout(panel)
    lay.setContentsMargins(6, 6, 6, 6)

    hdr = QLabel("<b>Fabrica Site & Activity Kit</b><br/>Capas 2.0 · IFC4.3 · Stewardship Takeoff")
    hdr.setWordWrap(True)
    lay.addWidget(hdr)

    report = QTextEdit()
    report.setReadOnly(True)
    report.setMinimumHeight(170)

    def _refresh_takeoff() -> None:
        scene = app.scene
        if scene is None:
            return
        data = app.document_data(default={}) or {}
        parcels = [p for p in data.get("parcels", []) if p.get("managed")]
        lot_sf = sum(float(p.get("area_sf", 0.0)) for p in parcels)
        bldg_sf = sum(float(b.get("area_sf", 0.0)) for b in data.get("buildings", []) if b.get("managed"))
        trees = [
            (getattr(g, "ext", None) or {}).get("fabrica_trees")
            for g in getattr(scene, "groups", [])
            if isinstance((getattr(g, "ext", None) or {}).get("fabrica_trees"), dict)
        ]
        n_target = sum(1 for t in trees if t.get("status") == "target_remove")
        n_prop = sum(1 for t in trees if t.get("status") == "proposed")
        lines = [
            f"Layers: {len(getattr(scene, 'layers', []))} | Groups: {len(getattr(scene, 'groups', []))}",
            f"Managed Parcels: {len(parcels)} ({lot_sf:,.0f} SF / {lot_sf / 43560.0:.2f} ac)",
            f"Managed Buildings: {bldg_sf:,.0f} SF",
            f"Est. Open/Mowable: {max(0.0, lot_sf - bldg_sf):,.0f} SF",
            f"Trees: {len(trees)} total ({n_target} target remove, {n_prop} proposed)",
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
        _refresh_takeoff()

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
            # Parcel ribbons group
            m_par = Mesh()
            for p in cat.get("parcels", []):
                z_p = float(p.get("z_med_m", 0.0))
                add_parcel_ribbon_m(
                    m_par,
                    p["ring_xy_m"],
                    lambda _x, _y, zv=z_p: zv,
                    mats["fab_parcel_managed"] if p.get("managed") else mats["fab_parcel_context"],
                )
            g_par = Group(mesh=m_par, name="Site_Parcels")
            g_par.layer = "01_Site_Terrain_Access"
            tag_group(g_par, "IfcSite", "Site_Parcels")
            scene.groups.append(g_par)

            # Buildings
            for b in cat.get("buildings", []):
                bm = Mesh()
                is_m = bool(b.get("managed"))
                add_pitched_building_m(
                    bm,
                    b["ring_xy_m"],
                    float(b["z_base_m"]),
                    float(b["eave_h_m"]),
                    float(b["ridge_h_m"]),
                    mats["fab_wall_siding"] if is_m else mats["fab_wall_context"],
                    mats["fab_roof_comp"] if is_m else mats["fab_roof_context"],
                )
                bg = Group(mesh=bm, name=str(b.get("id", "building")))
                bg.layer = "05_Envelope_And_Roof"
                bg.ext = {KEY: {"kind": "building", "property_id": b.get("property_id", "")}}
                tag_group(bg, "IfcBuilding", bg.name)
                scene.groups.append(bg)

            for y in cat.get("yurts", []):
                ym = Mesh()
                add_yurt_m(
                    ym,
                    float(y["cx_m"]),
                    float(y["cy_m"]),
                    float(y["z_base_m"]),
                    float(y["radius_m"]),
                    float(y.get("wall_h_m", 2.2)),
                    float(y.get("roof_rise_m", 1.65)),
                    mats["fab_yurt_canvas"],
                    mats["fab_roof_metal"],
                    mats["fab_yurt_dome"],
                )
                yg = Group(mesh=ym, name=str(y.get("name", "Yurt_30ft")))
                yg.layer = "05_Envelope_And_Roof"
                tag_group(yg, "IfcBuilding", yg.name)
                scene.groups.append(yg)

        vp.history.execute(SnapshotImport(mutate))
        app.set_document_data({"parcels": cat.get("parcels", []), "buildings": cat.get("buildings", [])})
        vp.notify_scene_changed()
        _refresh_takeoff()

    btn_layers = QPushButton("Scaffold 8 Activity Layers")
    btn_layers.clicked.connect(_scaffold_layers)
    btn_load = QPushButton("Import Site Catalog JSON…")
    btn_load.clicked.connect(_import_site_catalog)
    btn_audit = QPushButton("Audit Solids (unpaired == 0)")
    btn_audit.clicked.connect(_run_solid_audit)
    btn_refresh = QPushButton("Refresh Stewardship Takeoff")
    btn_refresh.clicked.connect(_refresh_takeoff)

    for btn in (btn_layers, btn_load, btn_audit, btn_refresh):
        lay.addWidget(btn)
    lay.addWidget(report)

    dock = app.add_panel("Fabrica Site", panel)
    app.on_document_changed(_refresh_takeoff)
    app.add_overlay(lambda vp, painter: _draw_site_overlays(app, vp, painter))
    if hasattr(app, "add_sheet_annotations"):
        app.add_sheet_annotations(lambda sc, sh: _sheet_site_annotations(app, sc, sh))
    app.add_menu_action(
        "Fabrica Site…",
        lambda: app.show_panel(dock),
        tip="Scaffold Fabrica 8-Activity layers, import parcels, and run solid takeoffs.",
    )
