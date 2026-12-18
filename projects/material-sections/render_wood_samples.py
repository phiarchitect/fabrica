"""Capture IngeTrazo OpenGL & Render Studio wood sample plates for ``wood_samples.igz``.

Usage:
    # OpenGL viewport (sandboxed via xvfb-run):
    xvfb-run -a /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/material-sections/render_wood_samples.py \
        --mode opengl

    # Render Studio Cycles (needs Blender host binary):
    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/material-sections/render_wood_samples.py \
        --mode studio
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="ingetrazo-wood-"))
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

from core import render_blender as rb  # noqa: E402
from core.camera import OrbitCamera  # noqa: E402
from core.scene import Scene  # noqa: E402
from formats import igz  # noqa: E402
from plugins.render_studio import presets as rs_presets  # noqa: E402
from plugins.render_studio import section as rs_section  # noqa: E402
from PySide6.QtGui import QVector3D  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from views.document_thumbnail import _opaque  # noqa: E402
from views.headless import DialogRefuser, build_hidden_window, open_quietly  # noqa: E402


def _configure_wood_scene(scene: object, target_cam: object) -> None:
    scene.show_axes = False  # type: ignore[attr-defined]
    scene.shadows.enabled = True  # type: ignore[attr-defined]
    scene.shadows.month = 6  # type: ignore[attr-defined]
    scene.shadows.hour = 14  # type: ignore[attr-defined]
    scene.shadows.minute = 30  # type: ignore[attr-defined]
    scene.display_style.ambient_occlusion = True  # type: ignore[attr-defined]
    scene.display_style.ao_distance = 0.25  # type: ignore[attr-defined]
    scene.display_style.ao_intensity = 1.25  # type: ignore[attr-defined]
    scene.display_style.section_fill = True  # type: ignore[attr-defined]
    scene.display_style.section_fill_pattern = "layers"  # type: ignore[attr-defined]
    scene.display_style.section_cut_width = 5.0  # type: ignore[attr-defined]
    scene.show_section_cuts = True  # type: ignore[attr-defined]

    for sp in scene.section_planes:  # type: ignore[attr-defined]
        sp.active = "Transverse" in (sp.name or "")
        sp.hidden = True

    target_cam.perspective = True  # type: ignore[attr-defined]
    target_cam.aspect = 1440 / 810  # type: ignore[attr-defined]
    target_cam.target = QVector3D(0.60, 0.20, 0.08)  # type: ignore[attr-defined]
    target_cam.distance = 1.62  # type: ignore[attr-defined]
    target_cam.yaw = 1.18  # type: ignore[attr-defined]
    target_cam.pitch = 0.42  # type: ignore[attr-defined]


def _render_opengl(app: QApplication) -> None:
    refuser = DialogRefuser()
    app.installEventFilter(refuser)
    window = build_hidden_window(app)
    try:
        igz_path = IGZ_OUT / "wood_samples.igz"
        if not open_quietly(window, igz_path):
            raise RuntimeError(f"Could not open {igz_path}")
        vp = window.viewport
        _configure_wood_scene(vp.scene, vp.camera)
        vp.update()
        app.processEvents()
        img = vp.render_image(1440, 810, overlays=False)
        if img is None or img.isNull():
            raise RuntimeError("Viewport.render_image returned null for wood_samples")
        RENDER_DIR.mkdir(parents=True, exist_ok=True)
        out_png = RENDER_DIR / "wood_samples_ingetrazo_opengl.png"
        if not _opaque(img).save(str(out_png), "PNG"):
            raise RuntimeError(f"Failed saving PNG to {out_png}")
        print(f"Saved {out_png} ({out_png.stat().st_size} bytes)")
    finally:
        window.close()


def _render_studio() -> None:
    found = rb.find_blender()
    if found is None:
        raise RuntimeError("Blender binary not found via IngeTrazo core.render_blender")

    scene = Scene()
    igz.load_into(scene, IGZ_OUT / "wood_samples.igz")
    cam = OrbitCamera()
    _configure_wood_scene(scene, cam)

    studio_block, ambience = rs_presets.studio("clear")
    sec_block = rs_section.job_block(
        scene,
        {
            "cap": True,
            "style": "material",
            "outline": True,
            "outline_color": [0.04, 0.04, 0.05],
            "outline_width": 3.5,
            "light": "open",
        },
    )
    if sec_block is not None:
        studio_block["section"] = sec_block

    work = _TMP / "job_wood_studio"
    work.mkdir(parents=True, exist_ok=True)
    job_path = rb.write_job(
        scene,
        cam,
        work,
        engine="cycles",
        quality=0,
        width=1440,
        height=810,
        ground=True,
        ambience=ambience,
        sun_scale=float(studio_block.get("sun_scale", 1.0)) / 3.0,
    )
    out_png = RENDER_DIR / "wood_samples_ingetrazo_studio.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    job = json.loads(job_path.read_text(encoding="utf-8"))
    job["samples"] = 48
    job["studio"] = studio_block
    job["output"] = str(out_png)
    job_path.write_text(json.dumps(job, indent=2), encoding="utf-8")

    shutil.copyfile(rb.render_script(), work / "render_scene.py")
    shutil.copyfile(
        INGETRAZO_ROOT / "plugins" / "render_studio" / "blender" / "studio_scene.py",
        work / "studio_scene.py",
    )

    cmd = [
        *found.command,
        "-b",
        "--factory-startup",
        "--python",
        str(work / "studio_scene.py"),
        "--",
        str(job_path),
    ]
    res = subprocess.run(cmd, env=rb.clean_env(), check=True, text=True)
    if res.returncode != 0 or not out_png.is_file():
        raise RuntimeError(f"Render Studio failed for {out_png.name}")
    print(f"Saved {out_png} ({out_png.stat().st_size} bytes)")


def main() -> None:
    """Capture IngeTrazo OpenGL and/or Render Studio wood plates."""
    ap = argparse.ArgumentParser(description="Render wood_samples plates from IngeTrazo.")
    ap.add_argument("--mode", choices=("opengl", "studio", "both"), default="opengl")
    args = ap.parse_args()

    if args.mode in ("studio", "both"):
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance() or QApplication([])
    try:
        if args.mode in ("opengl", "both"):
            _render_opengl(app)
        if args.mode in ("studio", "both"):
            _render_studio()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
