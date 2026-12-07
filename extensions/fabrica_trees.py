# SPDX-License-Identifier: GPL-3.0-or-later
"""Fabrica Trees — Hybrid C + B + D Pacific Northwest Botanical Extension for IngeTrazo.

Native IngeTrazo Extension API 2 (``setup(app)``) plugin providing:
* Side-tray tab to plant watertight Approach B maquette or Approach C sprig trees
  seated on ``scene.terrain.height_at(x, y)`` in one undo step (``SnapshotImport``).
* Parametric ``group.ext["fabrica_trees"]`` persistence surviving copy/save/reopen
  independently of ``group.ifc``.
* Right-click context actions to edit tree parameters in place or toggle planning status
  (``existing`` / ``prune`` / ``target_remove`` / ``proposed``).
* Custom Browser/Outliner kind displaying species, height, crown radius, and status.
* Viewport overlay drawing directional felling/lean arrows and red priority halos, plus
  vector sheet annotations for Sheet Composer PDFs.
* One-click batch import of LiDAR CHM or field-survey ``trees_meta.json`` manifests.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

# Resolve sibling fabrica/src cleanly whether loaded in-place or via symlink.
_FAB_SRC = Path(__file__).resolve().parent.parent / "src"
if _FAB_SRC.is_dir() and str(_FAB_SRC) not in sys.path:
    sys.path.insert(0, str(_FAB_SRC))

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.history import SnapshotImport

from phiarchitect.fabrica.botany import (
    COASTAL_OREGON_SPECIES,
    SPECIES_CATALOG,
    WILLAMETTE_VALLEY_SPECIES,
    TreeSpec,
)
from phiarchitect.fabrica.ingetrazo_kit import (
    register_fabrica_materials,
    scaffold_activity_layers,
    stamp_tree_group_m,
)

KEY = "fabrica_trees"
STATUSES = ("existing", "prune", "target_remove", "proposed")
MODES = ("maquette", "sprigs")


def _terrain_z_fn(scene: Any):
    """Return a ground elevation lookup bound to ``scene.terrain`` when available."""
    terrain = getattr(scene, "terrain", None)

    def _lookup(x_m: float, y_m: float) -> float:
        if terrain is not None and hasattr(terrain, "height_at"):
            val = terrain.height_at(x_m, y_m)
            if val is not None:
                return float(val)
        return 0.0

    return _lookup


def _draw_tree_overlays(app: Any, viewport: Any, painter: QPainter) -> None:
    """Paint felling/lean arrows and red priority halos over Fabrica tree groups."""
    scene = getattr(viewport, "scene", None) or app.scene
    if scene is None:
        return
    points_3d: list[list[float]] = []
    meta_rows: list[tuple[int, dict[str, Any]]] = []
    for grp in getattr(scene, "groups", []):
        ext = (getattr(grp, "ext", None) or {}).get(KEY)
        if not isinstance(ext, dict):
            continue
        x = float(ext.get("x_m", 0.0))
        y = float(ext.get("y_m", 0.0))
        z = float(ext.get("z_m", 0.0)) + 0.35
        status = ext.get("status", "existing")
        az = ext.get("lean_az_deg")
        if status != "target_remove" and az is None:
            continue
        base_idx = len(points_3d)
        points_3d.append([x, y, z])
        if az is not None:
            rad = math.radians(float(az))
            ln = max(4.0, float(ext.get("height_m", 12.0)) * 0.38)
            points_3d.append([x + ln * math.sin(rad), y + ln * math.cos(rad), z])
        meta_rows.append((base_idx, ext))

    if not points_3d or not hasattr(app, "world_to_pixels"):
        return
    px, py, in_front = app.world_to_pixels(points_3d)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    for base_idx, ext in meta_rows:
        if not in_front[base_idx]:
            continue
        x0, y0 = float(px[base_idx]), float(py[base_idx])
        if ext.get("status") == "target_remove":
            painter.setPen(QPen(QColor(245, 72, 58, 235), 2.5))
            painter.drawEllipse(QPointF(x0, y0), 11.0, 11.0)
            painter.drawText(QPointF(x0 + 13.0, y0 - 4.0), str(ext.get("tree_id", "")))
        if ext.get("lean_az_deg") is not None and base_idx + 1 < len(px) and in_front[base_idx + 1]:
            x1, y1 = float(px[base_idx + 1]), float(py[base_idx + 1])
            painter.setPen(QPen(QColor(56, 224, 112, 235), 2.4))
            painter.drawLine(QPointF(x0, y0), QPointF(x1, y1))
            painter.setBrush(QColor(56, 224, 112, 235))
            painter.drawEllipse(QPointF(x1, y1), 3.5, 3.5)


def _sheet_tree_annotations(scene: Any, _sheet: Any) -> dict[str, Any]:
    """Emit vector canopy circles and tree ID labels for Sheet Composer PDFs."""
    polylines: list[dict[str, Any]] = []
    texts: list[dict[str, Any]] = []
    for grp in getattr(scene, "groups", []):
        ext = (getattr(grp, "ext", None) or {}).get(KEY)
        if not isinstance(ext, dict):
            continue
        x = float(ext.get("x_m", 0.0))
        y = float(ext.get("y_m", 0.0))
        z = float(ext.get("z_m", 0.0))
        r = max(0.5, float(ext.get("crown_radius_m", 3.0)))
        status = ext.get("status", "existing")
        col = (0.88, 0.22, 0.18) if status == "target_remove" else (0.18, 0.48, 0.24)
        ring = [
            (x + r * math.cos(math.tau * k / 20), y + r * math.sin(math.tau * k / 20), z)
            for k in range(21)
        ]
        polylines.append({"points": ring, "color": col, "width": 0.20})
        texts.append({"position": (x, y, z), "text": str(ext.get("tree_id", "")), "color": col})
    return {"polylines": polylines, "texts": texts}


def _outliner_kind(group: Any) -> dict[str, Any] | None:
    ext = (getattr(group, "ext", None) or {}).get(KEY)
    if not isinstance(ext, dict):
        return None
    slug = str(ext.get("species", "sitka_spruce"))
    prof = SPECIES_CATALOG.get(slug)
    label = prof.common_name if prof else slug
    props = [
        ("Species", label),
        ("Height", f"{float(ext.get('height_m', 0.0)):.1f} m"),
        ("Crown R", f"{float(ext.get('crown_radius_m', 0.0)):.1f} m"),
        ("Status", str(ext.get("status", "existing"))),
    ]
    if ext.get("lean_az_deg") is not None:
        props.append(("Lean Az", f"{float(ext['lean_az_deg']):.0f} deg"))
    return {"type": f"Tree · {label}", "props": props}


def setup(app: Any) -> None:
    """Register Fabrica Trees panel, context menu, outliner kind, and viewport overlays."""
    panel = QWidget()
    root_lay = QVBoxLayout(panel)
    root_lay.setContentsMargins(6, 6, 6, 6)

    form = QFormLayout()
    id_edit = QLineEdit("tree-001")
    sp_combo = QComboBox()
    for slug in (*COASTAL_OREGON_SPECIES, *WILLAMETTE_VALLEY_SPECIES):
        prof = SPECIES_CATALOG[slug]
        sp_combo.addItem(f"{prof.common_name} ({prof.region.replace('_', ' ')})", slug)

    h_spin = QDoubleSpinBox()
    h_spin.setRange(1.0, 80.0)
    h_spin.setValue(20.0)
    h_spin.setSuffix(" m")

    r_spin = QDoubleSpinBox()
    r_spin.setRange(0.5, 25.0)
    r_spin.setValue(5.5)
    r_spin.setSuffix(" m")

    x_spin = QDoubleSpinBox()
    x_spin.setRange(-5000.0, 5000.0)
    x_spin.setValue(0.0)
    x_spin.setSuffix(" m")

    y_spin = QDoubleSpinBox()
    y_spin.setRange(-5000.0, 5000.0)
    y_spin.setValue(0.0)
    y_spin.setSuffix(" m")

    status_combo = QComboBox()
    status_combo.addItems(list(STATUSES))

    mode_combo = QComboBox()
    mode_combo.addItems(list(MODES))

    lean_az_spin = QDoubleSpinBox()
    lean_az_spin.setRange(-1.0, 360.0)
    lean_az_spin.setValue(-1.0)
    lean_az_spin.setSpecialValueText("None")
    lean_az_spin.setSuffix(" deg")

    form.addRow("Tree ID", id_edit)
    form.addRow("Species", sp_combo)
    form.addRow("Height", h_spin)
    form.addRow("Crown R", r_spin)
    form.addRow("X (East)", x_spin)
    form.addRow("Y (North)", y_spin)
    form.addRow("Status", status_combo)
    form.addRow("Mode", mode_combo)
    form.addRow("Lean Az", lean_az_spin)
    root_lay.addLayout(form)

    status_lbl = QLabel("Ready — Coastal Oregon & Willamette Valley botanical kit.")
    status_lbl.setWordWrap(True)

    def _sync_radius_from_species() -> None:
        slug = sp_combo.currentData()
        prof = SPECIES_CATALOG.get(slug)
        if prof:
            r_spin.setValue(round(h_spin.value() / prof.canonical_hr, 2))

    sp_combo.currentIndexChanged.connect(_sync_radius_from_species)

    def _plant_one() -> None:
        vp = app.viewport
        if vp is None:
            return
        slug = str(sp_combo.currentData())
        az = None if lean_az_spin.value() < 0 else float(lean_az_spin.value())
        spec = TreeSpec(
            tree_id=id_edit.text().strip() or f"{slug}-01",
            x_m=float(x_spin.value()),
            y_m=float(y_spin.value()),
            height_m=float(h_spin.value()),
            crown_radius_m=float(r_spin.value()),
            species=slug,
            status=status_combo.currentText(),
            lean_deg=8.0 if az is not None else 0.0,
            lean_az_deg=az,
            source="gui_extension",
        )
        mode = mode_combo.currentText()

        def mutate(scene: Any) -> None:
            scaffold_activity_layers(scene)
            register_fabrica_materials(scene)
            stamp_tree_group_m(scene, spec, _terrain_z_fn(scene), mode=mode)

        vp.history.execute(SnapshotImport(mutate))
        vp.notify_scene_changed()
        status_lbl.setText(f"Planted {spec.tree_id} ({slug}, {spec.height_m:.1f} m).")

    def _import_manifest() -> None:
        vp = app.viewport
        if vp is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            app.window, "Import Fabrica Trees JSON", "", "JSON Files (*.json)"
        )
        if not path:
            return
        raw = json.loads(Path(path).read_text())
        items = raw.get("trees", raw) if isinstance(raw, dict) else raw
        mode = mode_combo.currentText()

        def mutate(scene: Any) -> None:
            scaffold_activity_layers(scene)
            register_fabrica_materials(scene)
            proto_cache: dict[tuple[str, str, str], Any] = {}
            tz_fn = _terrain_z_fn(scene)
            for idx, it in enumerate(items):
                z_fallback = float(it.get("z_m", 0.0))

                def _z(x: float, y: float, zf: float = z_fallback) -> float:
                    val = tz_fn(x, y)
                    return val if abs(val) > 1e-6 else zf

                sp = TreeSpec(
                    tree_id=str(it.get("tree_id", f"tree-{idx + 1:03d}")),
                    x_m=float(it["x_m"]),
                    y_m=float(it["y_m"]),
                    height_m=float(it["height_m"]),
                    crown_radius_m=float(it["crown_radius_m"]),
                    species=str(it.get("species", "sitka_spruce")),
                    status=str(it.get("status", "existing")),
                    lean_deg=float(it.get("lean_deg", 0.0)),
                    lean_az_deg=it.get("lean_az_deg"),
                    zone=str(it.get("zone", "")),
                    site_id=str(it.get("site_id", it.get("property_id", ""))),
                    source=str(it.get("source", "import")),
                    note=str(it.get("note", "")),
                )
                stamp_tree_group_m(scene, sp, _z, mode=mode, proto_cache=proto_cache)

        vp.history.execute(SnapshotImport(mutate))
        vp.notify_scene_changed()
        status_lbl.setText(f"Imported {len(items)} trees from {Path(path).name}.")

    btn_row = QHBoxLayout()
    btn_plant = QPushButton("Plant Tree")
    btn_plant.clicked.connect(_plant_one)
    btn_imp = QPushButton("Import JSON…")
    btn_imp.clicked.connect(_import_manifest)
    btn_row.addWidget(btn_plant)
    btn_row.addWidget(btn_imp)
    root_lay.addLayout(btn_row)
    root_lay.addWidget(status_lbl)
    root_lay.addStretch(1)

    dock = app.add_panel("Fabrica Trees", panel)

    def _toggle_selected_status(grp: Any) -> None:
        vp = app.viewport
        if vp is None:
            return
        ext = dict((getattr(grp, "ext", None) or {}).get(KEY) or {})
        if not ext:
            return
        cur = str(ext.get("status", "existing"))
        nxt = "target_remove" if cur != "target_remove" else "existing"
        spec = TreeSpec(
            tree_id=str(ext.get("tree_id", grp.name)),
            x_m=float(ext["x_m"]),
            y_m=float(ext["y_m"]),
            height_m=float(ext["height_m"]),
            crown_radius_m=float(ext["crown_radius_m"]),
            species=str(ext.get("species", "sitka_spruce")),
            status=nxt,
            lean_deg=float(ext.get("lean_deg", 0.0)),
            lean_az_deg=ext.get("lean_az_deg"),
            zone=str(ext.get("zone", "")),
            site_id=str(ext.get("site_id", ext.get("property_id", ""))),
            note=str(ext.get("note", "")),
        )
        z_m = float(ext.get("z_m", 0.0))
        mode = str(ext.get("mode", "maquette"))

        def mutate(scene: Any) -> None:
            if grp in scene.groups:
                scene.groups.remove(grp)
            stamp_tree_group_m(scene, spec, lambda _x, _y: z_m, mode=mode)

        vp.history.execute(SnapshotImport(mutate))
        vp.notify_scene_changed()

    def _context_menu(menu: Any, selection: Any) -> None:
        groups = [g for g in (selection or []) if isinstance((getattr(g, "ext", None) or {}).get(KEY), dict)]
        if not groups:
            return
        sub = menu.addMenu("Fabrica Trees")
        sub.addAction(
            "Toggle Target Remove / Existing",
            lambda: QTimer.singleShot(0, lambda: _toggle_selected_status(groups[0])),
        )
        sub.addAction("Open Fabrica Trees Panel", lambda: app.show_panel(dock))

    app.add_outliner_kind(_outliner_kind)
    app.add_context_menu(_context_menu)
    app.add_overlay(lambda vp, painter: _draw_tree_overlays(app, vp, painter))
    if hasattr(app, "add_sheet_annotations"):
        app.add_sheet_annotations(_sheet_tree_annotations)
    app.add_menu_action(
        "Fabrica Trees…",
        lambda: app.show_panel(dock),
        tip="Plant and edit Pacific NW Hybrid C+B+D botanical trees.",
    )
