"""Build the interactive WebGL2 Solid Material & Section Explorer bundle.

Compiles both specimen models into ``viewer/scene.json`` alongside ``viewer/index.html``.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

PROJ_DIR = Path(__file__).resolve().parent
FAB_ROOT = PROJ_DIR.parents[1]
FAB_SRC = FAB_ROOT / "src"

for p in (str(FAB_SRC), str(PROJ_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from specimens import (  # noqa: E402
    SECTION_PRESETS,
    build_coupon_matrix_model,
    build_tectonic_junction_model,
    build_wood_samples_model,
)

from phiarchitect.fabrica.foundation import (  # noqa: E402
    CompiledSolid,
    FoundationModel,
    compile_foundation_model,
    compute_foundation_metrics,
)
from phiarchitect.fabrica.materials import (  # noqa: E402
    ALL_MATERIALS,
    to_shader_dict,
)


def _tri_normal(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
) -> tuple[float, float, float]:
    ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx / ln, ny / ln, nz / ln) if ln > 1e-12 else (0.0, 0.0, 1.0)


def _serialize_solid(cs: CompiledSolid) -> dict[str, Any]:
    pos: list[float] = []
    nrm: list[float] = []
    for i0, i1, i2 in cs.triangles:
        p0 = cs.vertices[i0]
        p1 = cs.vertices[i1]
        p2 = cs.vertices[i2]
        n = _tri_normal(p0, p1, p2)
        for p in (p0, p1, p2):
            pos.extend((round(p[0], 5), round(p[1], 5), round(p[2], 5)))
            nrm.extend((round(n[0], 5), round(n[1], 5), round(n[2], 5)))

    edges: list[float] = []
    for a, b in cs.crease_edges:
        edges.extend(
            (
                round(a[0], 5),
                round(a[1], 5),
                round(a[2], 5),
                round(b[0], 5),
                round(b[1], 5),
                round(b[2], 5),
            )
        )

    m = cs.metrics
    return {
        "name": m.name,
        "materialSlug": m.material_slug,
        "ifcClass": m.ifc_class,
        "trade": m.trade,
        "grainAxis": [round(v, 5) for v in cs.grain_axis],
        "operationNote": cs.op.operation_note,
        "volumeM3": round(m.volume_m3, 6),
        "surfaceAreaM2": round(m.surface_area_m2, 6),
        "massKg": round(m.mass_kg, 4),
        "carbonKg": round(m.embodied_carbon_kgco2, 4),
        "bboxMin": [round(v, 5) for v in m.bbox_min],
        "bboxMax": [round(v, 5) for v in m.bbox_max],
        "sketch": {
            "name": cs.op.sketch.name,
            "plane": cs.op.sketch.plane.to_dict(),
            "outer3d": [[round(v, 5) for v in p] for p in cs.base_loop_3d],
            "holes3d": [
                [[round(v, 5) for v in p] for p in hole] for hole in cs.hole_loops_3d
            ],
            "centroid3d": [round(v, 5) for v in cs.sketch_centroid_3d],
            "extrudeVec": [round(v, 5) for v in cs.extrude_vector],
        },
        "pos": pos,
        "nrm": nrm,
        "edges": edges,
    }


def _serialize_model(model: FoundationModel) -> dict[str, Any]:
    compiled = compile_foundation_model(model)
    metrics = compute_foundation_metrics(model, compiled)
    all_mins = [cs.metrics.bbox_min for cs in compiled]
    all_maxs = [cs.metrics.bbox_max for cs in compiled]
    bounds = [
        round(min(b[0] for b in all_mins), 4),
        round(min(b[1] for b in all_mins), 4),
        round(min(b[2] for b in all_mins), 4),
        round(max(b[0] for b in all_maxs), 4),
        round(max(b[1] for b in all_maxs), 4),
        round(max(b[2] for b in all_maxs), 4),
    ]
    default_presets = {
        "tectonic_junction": "section_aa",
        "material_coupons": "mid_y",
        "wood_samples": "transverse_y",
    }
    return {
        "name": model.name,
        "title": model.title,
        "description": model.description,
        "bounds": bounds,
        "grid": model.grid.to_dict(),
        "parameters": model.parameters.to_dict(),
        "metrics": metrics.to_dict(),
        "presets": SECTION_PRESETS[model.name],
        "defaultPreset": default_presets.get(model.name, "mid_y"),
        "solids": [_serialize_solid(cs) for cs in compiled],
    }


def main() -> None:
    """Export ``viewer/scene.json`` for the interactive WebGL2 Section Explorer."""
    viewer_dir = PROJ_DIR / "viewer"
    viewer_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "schema": "fabrica-material-sections-v1",
        "materials": {slug: to_shader_dict(spec) for slug, spec in ALL_MATERIALS.items()},
        "models": {
            "tectonic_junction": _serialize_model(build_tectonic_junction_model()),
            "material_coupons": _serialize_model(build_coupon_matrix_model()),
            "wood_samples": _serialize_model(build_wood_samples_model()),
        },
    }

    out_path = viewer_dir / "scene.json"
    out_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
