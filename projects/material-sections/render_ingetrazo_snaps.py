"""Capture real OpenGL viewport snaps from IngeTrazo ``v0.6.5.1``.

Uses an isolated temporary XDG/QSettings root so user preferences are untouched.
Run under Xvfb:
    xvfb-run -a /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/material-sections/render_ingetrazo_snaps.py
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="ingetrazo-snaps-"))
os.environ["XDG_DATA_HOME"] = str(_TMP / "data")
os.environ["XDG_CONFIG_HOME"] = str(_TMP / "config")
os.environ["XDG_CACHE_HOME"] = str(_TMP / "cache")
os.environ["INGETRAZO_USER_LIBRARY"] = str(_TMP / "user-lib")
os.environ["INGETRAZO_AI_REGISTRY"] = str(_TMP / "ai-reg")
os.environ["INGETRAZO_CATEGORIES_DB"] = str(_TMP / "cats.sqlite")

INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")
PROJ_DIR = Path(__file__).resolve().parent
IGZ_OUT = PROJ_DIR / "outputs" / "ingetrazo"
RENDER_DIR = IGZ_OUT / "renders"

if str(INGETRAZO_ROOT) not in sys.path:
    sys.path.insert(0, str(INGETRAZO_ROOT))

from PySide6.QtCore import QSettings  # noqa: E402

QSettings.setDefaultFormat(QSettings.IniFormat)
for _scope in (QSettings.UserScope, QSettings.SystemScope):
    QSettings.setPath(QSettings.IniFormat, _scope, str(_TMP / "qs"))

from PySide6.QtGui import QVector3D  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from views.document_thumbnail import _opaque  # noqa: E402
from views.headless import DialogRefuser, build_hidden_window, open_quietly  # noqa: E402


def _snap(
    app: QApplication,
    window: object,
    out_path: Path,
    width: int = 1280,
    height: int = 768,
) -> None:
    vp = window.viewport
    vp.camera.aspect = width / height
    vp.update()
    app.processEvents()
    img = vp.render_image(width, height, overlays=False)
    if img is None or img.isNull():
        raise RuntimeError(f"Viewport.render_image returned null for {out_path.name}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ok = _opaque(img).save(str(out_path), "PNG")
    if not ok:
        raise RuntimeError(f"Failed saving PNG to {out_path}")
    print(f"Saved {out_path} ({out_path.stat().st_size} bytes)")


def main() -> None:
    """Open generated .igz models in headless IngeTrazo and capture 4 OpenGL snaps."""
    app = QApplication.instance() or QApplication([])
    refuser = DialogRefuser()
    app.installEventFilter(refuser)
    window = build_hidden_window(app)

    try:
        # 1–3: Tectonic Junction
        junction_igz = IGZ_OUT / "tectonic_junction.igz"
        if not open_quietly(window, junction_igz):
            raise RuntimeError(f"Could not open {junction_igz}")
        vp = window.viewport
        scene = vp.scene
        scene.show_axes = False
        scene.shadows.enabled = True
        scene.shadows.month = 6
        scene.shadows.hour = 14
        scene.shadows.minute = 30
        scene.display_style.ambient_occlusion = True
        scene.display_style.ao_distance = 0.35
        scene.display_style.ao_intensity = 1.25
        scene.display_style.section_fill = True
        scene.display_style.section_fill_pattern = "layers"
        scene.display_style.section_cut_width = 5.0

        # Shot 1: Iso full solid assembly (cuts OFF)
        scene.show_section_cuts = False
        vp.camera.perspective = True
        vp.camera.target = QVector3D(0.80, 0.58, 0.65)
        vp.camera.distance = 2.65
        vp.camera.yaw = -0.82
        vp.camera.pitch = 0.44
        _snap(app, window, RENDER_DIR / "ingetrazo_junction_iso.png")

        # Shot 2: Section A-A (X=0.65) with native Layer Hatches + AO + heavy cut line
        scene.show_section_cuts = True
        for sp in scene.section_planes:
            sp.active = "A-A" in (sp.name or "")
            sp.hidden = True
        vp.camera.perspective = True
        vp.camera.target = QVector3D(0.32, 0.58, 0.70)
        vp.camera.distance = 2.95
        vp.camera.yaw = 0.68
        vp.camera.pitch = 0.44
        _snap(app, window, RENDER_DIR / "ingetrazo_junction_section_aa_layers.png")

        # Shot 3: Architectural Hand-Drawn Sketch Style + Hatched Shadows + Section A-A
        scene.display_style.hand_drawn = True
        scene.display_style.hand_style = "sketch"
        scene.display_style.hand_amount = 4
        scene.display_style.hand_double = True
        scene.display_style.shadow_fill = "hatch"
        _snap(app, window, RENDER_DIR / "ingetrazo_junction_sketch_style.png")

        # 4: Material Coupons (8x2 matrix, horizontal Plan Z=0.09 cut with layer hatches)
        coupons_igz = IGZ_OUT / "material_coupons.igz"
        if not open_quietly(window, coupons_igz):
            raise RuntimeError(f"Could not open {coupons_igz}")
        vp = window.viewport
        scene = vp.scene
        scene.show_axes = False
        scene.shadows.enabled = True
        scene.display_style.ambient_occlusion = True
        scene.display_style.ao_distance = 0.15
        scene.display_style.ao_intensity = 1.2
        scene.display_style.section_fill = True
        scene.display_style.section_fill_pattern = "layers"
        scene.show_section_cuts = True
        for sp in scene.section_planes:
            sp.active = "Z=0.09" in (sp.name or "")
            sp.hidden = True
        vp.camera.perspective = True
        vp.camera.target = QVector3D(1.26, 0.14, 0.05)
        vp.camera.distance = 2.45
        vp.camera.yaw = -0.95
        vp.camera.pitch = 0.68
        _snap(app, window, RENDER_DIR / "ingetrazo_coupons_section.png")
    finally:
        window.close()
        shutil.rmtree(_TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
