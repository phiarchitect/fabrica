"""Stage 2 Fabrica Tracing Pack Builder: 20 cm Oregon OSIP aerials, 1 m DSM roof-ridge plates & site_overrides.json.

Strictly isolated inside ``phiarchitect/fabrica/projects/mount-angel-site/``.

Usage:
    # Step A (network): Download 20 cm/px Oregon OSIP 2024/2022 aerial for Abbey hilltop core
    python3 projects/mount-angel-site/make_tracing_pack.py --fetch

    # Step B (offline): Render gridded tracing plates & scaffold site_overrides.json
    /home/phi/PROJECTS/geometor/.venv/bin/python projects/mount-angel-site/make_tracing_pack.py --render
"""

from __future__ import annotations

import argparse
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJ_DIR / "data"
PACK_DIR = PROJ_DIR / "tracing_pack"
PACK_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "phiarchitect-fabrica-gis/0.2 (Mount Angel OSIP tracing pack)"}
FT_TO_M = 0.3048

# Abbey Hilltop Core tracing window relative to Library WP #3 (metres, True North UTM 10N)
# Covers West Seminary & Anselm (-240 m) through Abbey Press & Benedictine Brewery (+330 m)
CORE_DX0, CORE_DX1 = -240.0, 330.0
CORE_DY0, CORE_DY1 = -270.0, 150.0
OSIP_PIXEL_M = 0.20  # 20 cm/px -> 2850 x 2100 px (razor-sharp roof ridges & tree crowns)


def _fetch_bytes(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def run_fetch() -> None:
    """Fetch 20 cm/px Oregon OSIP 2024 (fallback OSIP 2022) orthophoto in UTM 10N."""
    meta = json.loads((DATA_DIR / "bbox_meta.json").read_text(encoding="utf-8"))
    lib_e, lib_n = meta["datum_library_utm10n"]
    ce0 = math.floor(lib_e + CORE_DX0)
    ce1 = math.ceil(lib_e + CORE_DX1)
    cn0 = math.floor(lib_n + CORE_DY0)
    cn1 = math.ceil(lib_n + CORE_DY1)
    px_w = int(round((ce1 - ce0) / OSIP_PIXEL_M))
    px_h = int(round((cn1 - cn0) / OSIP_PIXEL_M))
    print(f"Abbey Core UTM 10N: E=[{ce0}, {ce1}] ({ce1 - ce0} m), N=[{cn0}, {cn1}] ({cn1 - cn0} m) -> {px_w}x{px_h} px")

    candidates = [
        ("OSIP_2024_SL", "https://imagery.oregonexplorer.info/arcgis/rest/services/OSIP_2024/OSIP_2024_SL/ImageServer"),
        ("OSIP_2024_WM", "https://imagery.oregonexplorer.info/arcgis/rest/services/OSIP_2024/OSIP_2024_WM/ImageServer"),
        ("OSIP_2022_SL", "https://imagery.oregonexplorer.info/arcgis/rest/services/OSIP_2022/OSIP_2022_SL/ImageServer"),
        ("OSIP_2022_WM", "https://imagery.oregonexplorer.info/arcgis/rest/services/OSIP_2022/OSIP_2022_WM/ImageServer"),
    ]
    chosen = None
    out_png = PACK_DIR / "campus_osip_20cm_ortho.png"
    for name, base in candidates:
        print(f"Probing {name}...")
        try:
            params = urllib.parse.urlencode(
                {
                    "bbox": f"{ce0},{cn0},{ce1},{cn1}",
                    "bboxSR": "26910",
                    "imageSR": "26910",
                    "size": f"{px_w},{px_h}",
                    "format": "png",
                    "interpolation": "RSP_BilinearInterpolation",
                    "f": "image",
                }
            )
            img = _fetch_bytes(f"{base}/exportImage?{params}", timeout=90)
            # Check PNG signature and non-blank size (2850x2100 real aerial PNG > 1.5 MB)
            print(f"  {name}: {len(img):,} bytes, hdr={img[:8]!r}")
            if img[:4] == b"\x89PNG" and len(img) > 500_000:
                out_png.write_bytes(img)
                chosen = name
                print(f"  >>> SUCCESS: Saved {out_png.name} from {name}")
                break
        except Exception as exc:
            print(f"  ... {name} error: {exc}")

    if chosen is None:
        raise RuntimeError("Could not download non-blank Oregon OSIP imagery from 2024/2022 endpoints.")

    pack_meta = {
        "source": chosen,
        "crs": "EPSG:26910",
        "datum_library_utm10n": [lib_e, lib_n],
        "core_utm10n_bbox": [ce0, cn0, ce1, cn1],
        "local_bounds_m": [round(ce0 - lib_e, 2), round(cn0 - lib_n, 2), round(ce1 - lib_e, 2), round(cn1 - lib_n, 2)],
        "pixel_size_m": OSIP_PIXEL_M,
        "width_px": px_w,
        "height_px": px_h,
    }
    (PACK_DIR / "tracing_pack_meta.json").write_text(json.dumps(pack_meta, indent=2), encoding="utf-8")


def _render_side_by_side_plate(
    *,
    ortho_arr: object,
    chm_crop: object,
    dsm_crop: object,
    bounds_m: tuple[float, float, float, float],
    buildings: list[dict],
    grid_step_m: float,
    title: str,
    out_png: Path,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    x0, y0, x1, y1 = bounds_m
    extent = [x0, x1, y0, y1]

    # Hillshade 1 m DSM so roof ridges, gables, hips, towers, and tree crowns pop in 3D relief
    dy_g, dx_g = np.gradient(dsm_crop, 1.0, 1.0)
    slope = np.arctan(np.hypot(dx_g, dy_g))
    aspect = np.arctan2(-dy_g, dx_g)
    az = math.radians(315.0)
    alt = math.radians(42.0)
    shade = np.clip(
        np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect),
        0.0,
        1.0,
    )
    cmap = plt.get_cmap("turbo")
    chm_norm = np.clip(chm_crop / 30.0, 0.0, 1.0)
    dsm_rgb = np.clip(cmap(chm_norm)[..., :3] * (0.35 + 0.78 * shade[..., None]), 0.0, 1.0)

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(20, 10.2), dpi=150, facecolor="#11151b")
    fig.suptitle(title, color="#f1f3f5", fontsize=13.5, fontweight="bold", y=0.98)

    xs_g = np.linspace(x0, x1, chm_crop.shape[1])
    ys_g = np.linspace(y1, y0, chm_crop.shape[0])

    # Left panel: 20 cm OSIP aerial + metric tracing grid + numbered DOGAMI outlines
    ax_l.imshow(ortho_arr, extent=extent, origin="upper")
    ax_l.set_title("A. 20 cm Oregon OSIP Aerial + Metric Tracing Grid (m from Library WP #3)", color="#e9ecef", fontsize=10.5, pad=6)

    # Right panel: 1 m DSM ridge/height hillshade + 2 m height contours
    ax_r.imshow(dsm_rgb, extent=extent, origin="upper")
    ax_r.contour(xs_g, ys_g, chm_crop, levels=np.arange(4.0, 34.0, 3.0), colors="#ffffff", linewidths=0.5, alpha=0.55)
    ax_r.set_title("B. 1 m DOGAMI DSM Roof-Ridge Relief & 3 m Height Contours (0–30 m)", color="#e9ecef", fontsize=10.5, pad=6)

    for ax, is_aerial in ((ax_l, True), (ax_r, False)):
        ax.set_facecolor("#0f1419")
        # Crisp local coordinate grid
        gx0 = math.ceil(x0 / grid_step_m) * grid_step_m
        gy0 = math.ceil(y0 / grid_step_m) * grid_step_m
        ax.set_xticks(np.arange(gx0, x1 + 0.1, grid_step_m))
        ax.set_yticks(np.arange(gy0, y1 + 0.1, grid_step_m))
        ax.grid(True, color="#ffffff" if is_aerial else "#ffe066", alpha=0.28, lw=0.6)
        ax.tick_params(colors="#ced4da", labelsize=7.5)
        ax.set_xlabel("East from Library WP #3 (m)", color="#adb5bd", fontsize=8.5)
        ax.set_ylabel("North from Library WP #3 (m)", color="#adb5bd", fontsize=8.5)

        for idx, b in enumerate(buildings, start=1):
            cx, cy = b["centroid_xy_m"]
            if not (x0 <= cx <= x1 and y0 <= cy <= y1):
                continue
            r = b["ring_xy_m"]
            ax.plot(
                [pt[0] for pt in [*r, r[0]]],
                [pt[1] for pt in [*r, r[0]]],
                color="#00f0ff" if is_aerial else "#ffffff",
                lw=1.1,
                alpha=0.85,
            )
            tag = f"B{idx:02d}\n{b['roof_mean_ft']:.0f}/{b['roof_max_ft']:.0f}ft"
            ax.text(
                cx,
                cy,
                tag,
                color="#111111" if is_aerial else "#ffffff",
                fontsize=6.5,
                fontweight="bold",
                ha="center",
                va="center",
                bbox={
                    "boxstyle": "round,pad=0.18",
                    "facecolor": "#ffe066" if is_aerial else "#11151b",
                    "edgecolor": "none",
                    "alpha": 0.80,
                },
            )
        ax.scatter([0.0], [0.0], c="#ff4d4d", s=55, edgecolors="white", lw=1.0, zorder=12)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)

    plt.tight_layout(rect=[0, 0, 1, 0.945])
    fig.savefig(out_png, facecolor=fig.get_facecolor())
    plt.close(fig)


def run_render() -> None:
    """Render Stage 2 gridded campus tracing sheets and scaffold site_overrides.json."""
    import numpy as np
    from PIL import Image

    pack_meta = json.loads((PACK_DIR / "tracing_pack_meta.json").read_text(encoding="utf-8"))
    report = json.loads((DATA_DIR / "mount_angel_site_report.json").read_text(encoding="utf-8"))
    bbox_meta = report["bbox_meta"]
    e0, n0, e1, n1 = bbox_meta["utm10n_bbox"]
    lib_e, lib_n = bbox_meta["datum_library_utm10n"]
    ce0, cn0, ce1, cn1 = pack_meta["core_utm10n_bbox"]

    ortho = np.asarray(Image.open(PACK_DIR / "campus_osip_20cm_ortho.png").convert("RGB"))
    dtm_m = np.array(Image.open(DATA_DIR / "mount_angel_dogami_dtm_1m.tif"), dtype=np.float32) * FT_TO_M
    dsm_m = np.array(Image.open(DATA_DIR / "mount_angel_dogami_dsm_1m.tif"), dtype=np.float32) * FT_TO_M
    chm_m = np.maximum(0.0, dsm_m - dtm_m)

    # Slice 1 m DSM/CHM to exact Abbey Core bbox
    c0, c1 = max(0, ce0 - e0), min(dtm_m.shape[1], ce1 - e0)
    r0, r1 = max(0, n1 - cn1), min(dtm_m.shape[0], n1 - cn0)
    chm_core = chm_m[r0:r1, c0:c1]
    dsm_core = dsm_m[r0:r1, c0:c1]

    campus_bldgs = sorted(
        [b for b in report["buildings"] if b["managed"]],
        key=lambda b: b["dist_from_lib_m"],
    )
    lx0, ly0, lx1, ly1 = pack_meta["local_bounds_m"]

    # Plate 1: Full Abbey Hilltop Campus (570 m x 420 m, 40 m grid)
    p1 = PACK_DIR / "01_campus_master_tracing_grid.png"
    _render_side_by_side_plate(
        ortho_arr=ortho,
        chm_crop=chm_core,
        dsm_crop=dsm_core,
        bounds_m=(lx0, ly0, lx1, ly1),
        buildings=campus_bldgs,
        grid_step_m=40.0,
        title=f"MOUNT ANGEL ABBEY CAMPUS — STAGE 2 MASTER TRACING PACK ({pack_meta['source']} @ 20 cm/px + 1 m DSM)",
        out_png=p1,
    )
    print(f"Saved {p1.name}")

    # Plate 2: Tight 1:500 Quad, Library, Church & Monastery Detail ([-170..+150] x [-180..+70] m, 20 m grid)
    zx0, zy0, zx1, zy1 = -170.0, -180.0, 150.0, 70.0
    oh, ow, _ = ortho.shape
    oc0 = max(0, int(round((zx0 - lx0) / (lx1 - lx0) * ow)))
    oc1 = min(ow, int(round((zx1 - lx0) / (lx1 - lx0) * ow)))
    or0 = max(0, int(round((ly1 - zy1) / (ly1 - ly0) * oh)))
    or1 = min(oh, int(round((ly1 - zy0) / (ly1 - ly0) * oh)))

    dc0 = max(0, int(round(lib_e + zx0 - e0)))
    dc1 = min(dtm_m.shape[1], int(round(lib_e + zx1 - e0)))
    dr0 = max(0, int(round(n1 - (lib_n + zy1))))
    dr1 = min(dtm_m.shape[0], int(round(n1 - (lib_n + zy0))))

    p2 = PACK_DIR / "02_quad_church_monastery_detail.png"
    _render_side_by_side_plate(
        ortho_arr=ortho[or0:or1, oc0:oc1],
        chm_crop=chm_m[dr0:dr1, dc0:dc1],
        dsm_crop=dsm_m[dr0:dr1, dc0:dc1],
        bounds_m=(zx0, zy0, zx1, zy1),
        buildings=campus_bldgs,
        grid_step_m=20.0,
        title=f"MOUNT ANGEL QUAD, LIBRARY, CHURCH & MONASTERY — CLOSE-UP ROOF TRACING PLATE (20 m Grid · {pack_meta['source']})",
        out_png=p2,
    )
    print(f"Saved {p2.name}")

    # Scaffold clean declarative site_overrides.json (Stage 3 & Stage 4 schema)
    overrides_path = PROJ_DIR / "site_overrides.json"
    if not overrides_path.exists():
        scaffold = {
            "schema_version": "fabrica.site_overrides/1.0",
            "site": "Mount Angel Abbey Butte (Broad Site)",
            "datum_ref": "Library WP #3 (UTM 10N E=517676.204, N=4989406.901, True North)",
            "tracing_source": pack_meta["source"],
            "notes": (
                "Declarative architectural overrides for progressive LOD 1.5 -> LOD 2.5 refinement. "
                "Entries in 'buildings' cleanly replace listed DOGAMI 'replaces_orbld_ids' with "
                "multi-wing watertight parts. Entries in 'specimen_trees' place exact botanical "
                "specimens and suppress duplicate LiDAR CHM peaks within 'clearance_radius_m'."
            ),
            "campus_catalog_index": [
                {
                    "code": f"B{idx:02d}",
                    "orbld_id": b["orbld_id"],
                    "suggested_name": "",
                    "sq_ft": b["sq_ft"],
                    "roof_mean_ft": b["roof_mean_ft"],
                    "roof_max_ft": b["roof_max_ft"],
                    "centroid_xy_m": b["centroid_xy_m"],
                    "ground_asl_ft": b["ground_asl_ft"],
                    "status": "lod1.5_dogami",
                }
                for idx, b in enumerate(campus_bldgs, start=1)
            ],
            "buildings": [
                {
                    "id": "example_abbey_church_and_tower",
                    "enabled": False,
                    "name": "Mount Angel Abbey Church & Bell Tower (Template)",
                    "replaces_orbld_ids": ["24-1012514"],
                    "parts": [
                        {
                            "part_id": "nave",
                            "roof_type": "gable",
                            "ridge_axis_deg_cw": 116.81,
                            "eave_h_m": 11.5,
                            "ridge_h_m": 17.2,
                            "overhang_m": 0.6,
                            "wall_rgb": [0.89, 0.85, 0.77],
                            "roof_rgb": [0.58, 0.27, 0.19],
                            "ring_xy_m": [],
                        },
                        {
                            "part_id": "bell_tower",
                            "roof_type": "tower_pyramid",
                            "eave_h_m": 26.0,
                            "ridge_h_m": 35.5,
                            "wall_rgb": [0.89, 0.85, 0.77],
                            "roof_rgb": [0.46, 0.34, 0.28],
                            "ring_xy_m": [],
                        },
                    ],
                }
            ],
            "tree_exclusions": [
                {
                    "name": "South Athletic Track & Field",
                    "polygon_xy_m": [],
                    "reason": "Keep athletic oval clear of stray CHM detections",
                }
            ],
            "specimen_trees": [
                {
                    "tree_id": "ma-hero-cedar-01",
                    "enabled": False,
                    "x_m": 0.0,
                    "y_m": -34.0,
                    "height_m": 23.8,
                    "crown_radius_m": 9.5,
                    "species": "cedar_lebanon",
                    "clearance_radius_m": 11.0,
                    "status": "existing",
                    "note": "Template: Monumental Cedar of Lebanon on Library South Lawn",
                }
            ],
        }
        overrides_path.write_text(json.dumps(scaffold, indent=2), encoding="utf-8")
        print(f"Scaffolded {overrides_path.name} ({len(campus_bldgs)} campus buildings indexed)")


def main() -> None:
    """CLI entrypoint supporting --fetch (network) and --render (offline)."""
    parser = argparse.ArgumentParser(description="Mount Angel Stage 2 Hi-Res Tracing Pack.")
    parser.add_argument("--fetch", action="store_true", help="Download 20 cm Oregon OSIP aerial")
    parser.add_argument("--render", action="store_true", help="Render gridded tracing sheets & schema")
    args = parser.parse_args()
    if args.fetch:
        run_fetch()
    if args.render:
        run_render()
    if not args.fetch and not args.render:
        parser.error("Specify --fetch and/or --render")


if __name__ == "__main__":
    main()
