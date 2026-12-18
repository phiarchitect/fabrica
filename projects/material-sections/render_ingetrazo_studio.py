"""Render IngeTrazo ``v0.6.5.1`` Render Studio (``v0.30.2``) snapshots headlessly.

Drives IngeTrazo's own ``core.render_blender.write_job``,
``plugins.render_studio.presets``, ``plugins.render_studio.section``, and
``plugins/render_studio/blender/studio_scene.py`` inside Blender Cycles to
showcase ``Material.render`` channels (``edge_radius``, ``brushed``, ``bump``,
``coat``, ``thin``), Enscape-style AgX looks, clouds, and capped Render Studio
sections with cut-rim outlines.

Run with IngeTrazo's Python 3.11 + Blender (``BypassSandbox: true``):
    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/material-sections/render_ingetrazo_studio.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

_TMP = Path(tempfile.mkdtemp(prefix="ingetrazo-studio-"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_DATA_HOME"] = str(_TMP / "data")
os.environ["XDG_CONFIG_HOME"] = str(_TMP / "config")
os.environ["XDG_CACHE_HOME"] = str(_TMP / "cache")

INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")
PROJ_DIR = Path(__file__).resolve().parent
IGZ_OUT = PROJ_DIR / "outputs" / "ingetrazo"
RENDER_DIR = IGZ_OUT / "renders"

if str(INGETRAZO_ROOT) not in sys.path:
    sys.path.insert(0, str(INGETRAZO_ROOT))

from core import render_blender as rb  # noqa: E402
from core.camera import OrbitCamera  # noqa: E402
from core.scene import Scene  # noqa: E402
from formats import igz  # noqa: E402
from plugins.render_studio import presets as rs_presets  # noqa: E402
from plugins.render_studio import section as rs_section  # noqa: E402
from PySide6.QtGui import QVector3D  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


def _render_shot(
    *,
    blender_cmd: list[str],
    igz_path: Path,
    out_png: Path,
    preset_key: str,
    target: tuple[float, float, float],
    distance: float,
    yaw: float,
    pitch: float,
    show_section: bool,
    section_name_substr: str = "A-A",
    section_opts: dict[str, Any] | None = None,
    width: int = 1280,
    height: int = 768,
    samples: int = 32,
) -> None:
    scene = Scene()
    igz.load_into(scene, igz_path)
    scene.show_axes = False
    scene.show_section_cuts = show_section
    scene.shadows.enabled = True
    scene.shadows.month = 6
    scene.shadows.hour = 14
    scene.shadows.minute = 30

    if show_section:
        for sp in scene.section_planes:
            sp.active = section_name_substr in (sp.name or "")
            sp.hidden = True

    cam = OrbitCamera()
    cam.perspective = True
    cam.aspect = width / height
    cam.target = QVector3D(*target)
    cam.distance = distance
    cam.yaw = yaw
    cam.pitch = pitch

    studio_block, ambience = rs_presets.studio(preset_key)
    if show_section:
        sec_block = rs_section.job_block(scene, section_opts)
        if sec_block is not None:
            studio_block["section"] = sec_block

    work = _TMP / f"job_{out_png.stem}"
    work.mkdir(parents=True, exist_ok=True)
    job_path = rb.write_job(
        scene,
        cam,
        work,
        engine="cycles",
        quality=0,
        width=width,
        height=height,
        ground=True,
        ambience=ambience,
        sun_scale=float(studio_block.get("sun_scale", 1.0)) / 3.0,
    )

    job = json.loads(job_path.read_text(encoding="utf-8"))
    job["samples"] = samples
    job["studio"] = studio_block
    out_png.parent.mkdir(parents=True, exist_ok=True)
    job["output"] = str(out_png)
    job_path.write_text(json.dumps(job, indent=2), encoding="utf-8")

    # Copy render_scene.py + studio_scene.py side-by-side into work folder
    shutil.copyfile(rb.render_script(), work / "render_scene.py")
    studio_script = (
        INGETRAZO_ROOT / "plugins" / "render_studio" / "blender" / "studio_scene.py"
    )
    shutil.copyfile(studio_script, work / "studio_scene.py")

    cmd = [
        *blender_cmd,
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
    """Render 4 IngeTrazo v0.6.5.1 Render Studio shots."""
    _app = QApplication.instance() or QApplication([])
    found = rb.find_blender()
    if found is None:
        raise RuntimeError("Blender binary not found via IngeTrazo core.render_blender")

    junction_igz = IGZ_OUT / "tectonic_junction.igz"
    coupons_igz = IGZ_OUT / "material_coupons.igz"

    try:
        # 1. Clear Day Iso (Material.render edge_radius, brushed steel, window glass, clouds, AgX)
        _render_shot(
            blender_cmd=found.command,
            igz_path=junction_igz,
            out_png=RENDER_DIR / "ingetrazo_studio_clear_iso.png",
            preset_key="clear",
            target=(0.80, 0.58, 0.65),
            distance=2.65,
            yaw=-0.82,
            pitch=0.44,
            show_section=False,
            samples=28,
        )

        # 2. Golden Hour Section A-A (capped drawing-style section + heavy cut-rim outline)
        _render_shot(
            blender_cmd=found.command,
            igz_path=junction_igz,
            out_png=RENDER_DIR / "ingetrazo_studio_golden_section_aa.png",
            preset_key="golden_hour",
            target=(0.32, 0.58, 0.70),
            distance=2.95,
            yaw=0.68,
            pitch=0.42,
            show_section=True,
            section_name_substr="A-A",
            section_opts={
                "cap": True,
                "style": "hatch",
                "color": [0.76, 0.72, 0.66],
                "pattern": "diagonal",
                "line": [0.10, 0.08, 0.07],
                "spacing": 0.045,
                "line_width": 0.14,
                "outline": True,
                "outline_color": [0.03, 0.04, 0.06],
                "outline_width": 4.5,
                "light": "open",
            },
            samples=28,
        )

        # 3. White Model Architectural Maquette Section A-A (clear glass preserved + dark cap)
        _render_shot(
            blender_cmd=found.command,
            igz_path=junction_igz,
            out_png=RENDER_DIR / "ingetrazo_studio_white_model.png",
            preset_key="white_model",
            target=(0.32, 0.58, 0.70),
            distance=2.95,
            yaw=0.68,
            pitch=0.42,
            show_section=True,
            section_name_substr="A-A",
            section_opts={
                "cap": True,
                "style": "flat",
                "color": [0.18, 0.19, 0.21],
                "outline": True,
                "outline_color": [0.04, 0.05, 0.06],
                "outline_width": 4.5,
                "light": "open",
            },
            samples=28,
        )

        # 4. 8x2 Calibration Coupons (Clear Day PBR & Bevel Comparison)
        _render_shot(
            blender_cmd=found.command,
            igz_path=coupons_igz,
            out_png=RENDER_DIR / "ingetrazo_studio_coupons.png",
            preset_key="clear",
            target=(1.26, 0.14, 0.08),
            distance=2.55,
            yaw=-0.95,
            pitch=0.62,
            show_section=False,
            samples=28,
        )
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
