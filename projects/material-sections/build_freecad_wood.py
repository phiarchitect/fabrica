"""Build FreeCAD B-Rep Boolean section & metrics for the 5-species ``wood_samples`` bench.

Run via ``maker/scripts/run_freecad.sh`` (FreeCAD 1.1.3):
    /home/phi/PROJECTS/phi-WORKS/maker/scripts/run_freecad.sh \
        /home/phi/PROJECTS/phiarchitect/fabrica/projects/material-sections/build_freecad_wood.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
FAB_SRC = PROJ_DIR.parents[1] / "src"
for p in (str(FAB_SRC), str(PROJ_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_freecad as bf  # noqa: E402
import FreeCAD  # noqa: E402
import Part  # noqa: E402
from specimens import build_wood_samples_model  # noqa: E402

from phiarchitect.fabrica.materials import FINE_WOOD_MATERIALS, to_fcmat_yaml  # noqa: E402


def main() -> None:
    """Export fine-wood .FCMat cards, master .FCStd, Y=140 mm Boolean section cut & render."""
    out_dir = PROJ_DIR / "outputs" / "freecad"
    mat_dir = out_dir / "materials"
    renders_dir = out_dir / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    mat_dir.mkdir(parents=True, exist_ok=True)
    renders_dir.mkdir(parents=True, exist_ok=True)

    for slug, spec in FINE_WOOD_MATERIALS.items():
        (mat_dir / f"{slug}.FCMat").write_text(to_fcmat_yaml(spec), encoding="utf-8")

    wood_model = build_wood_samples_model()
    master_res = bf._build_master_model(wood_model, out_dir, renders_dir)

    # Transverse End-Grain Y = 0.14 m (140 mm): remove Y > 140 mm
    cut_y = Part.makeBox(4000.0, 4000.0, 4000.0)
    cut_y.Placement = FreeCAD.Placement(
        FreeCAD.Vector(-1000.0, 140.0, -1000.0), FreeCAD.Rotation()
    )
    sec_res = bf._build_boolean_section_doc(
        wood_model,
        "transverse_y140",
        cut_y,
        out_dir,
        renders_dir,
        view_type="Rear",
    )

    # Promote friendly filename expected by report & gallery
    src_png = Path(str(sec_res["render_png"]))
    dst_png = renders_dir / "wood_samples_freecad_section.png"
    if src_png.is_file():
        dst_png.write_bytes(src_png.read_bytes())

    report = {
        "freecad_version": ".".join(str(x) for x in FreeCAD.Version()[:3]),
        "master": master_res,
        "section": sec_res,
        "promoted_png": str(dst_png),
    }
    report_path = out_dir / "wood_samples_metrics.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {report_path}")
    print(
        f"wood_samples FreeCAD: {master_res['valid_count']}/{master_res['solid_count']} valid, "
        f"vol={master_res['total_volume_m3']} m3"
    )


if __name__ == "__main__":
    main()
