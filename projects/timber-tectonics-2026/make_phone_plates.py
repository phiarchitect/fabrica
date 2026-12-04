"""Generate phone-proportioned single-subject images for mobile studio review.

Converts wide desktop renders and 2-panel diptychs into crisp, near-square / 5:4
single-subject mobile plates under ``docsrc/_static/timber-tectonics-2026/phone/``:
  - Strips redundant desktop dark title bars (native phone HTML handles readable text)
  - Auto-trims excess pale margins around each pavilion/joint so geometry fills the screen
  - Splits the wide Iteration 8 macro plate into 3 dedicated phone-readable plates:
      * Exploded 90-deg notched connector
      * Locked 90-deg notched connector
      * 2-row tall grid of all 5 flat CNC star templates (N1-N5)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

_PROJ_DIR = Path(__file__).resolve().parent
if str(_PROJ_DIR) not in sys.path:
    sys.path.insert(0, str(_PROJ_DIR))

from phyllo_notched_nodes import _build_notched_star_2d  # noqa: E402
from renderer import _load_font  # noqa: E402

__all__ = ["generate_phone_plates"]


def _crop_studio_render(
    src_path: Path,
    *,
    strip_bottom_px: int = 152,
    strip_top_px: int = 0,
    target_aspect: float = 1.28,
    pad_frac: float = 0.06,
    out_width: int = 1100,
) -> Image.Image:
    """Strip desktop title block, tighten excess margins around subject, and fit phone aspect."""
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    body = im.crop((0, strip_top_px, w, max(strip_top_px + 100, h - strip_bottom_px)))
    # Cleanly remove the desktop top-right red ceiling legend pill so tight phone crops never clip it
    arr = np.asarray(body, dtype=np.uint8).copy()
    bh, bw, _ = arr.shape
    sky_rgb = arr[4, 4].copy()
    arr[: int(bh * 0.095), int(bw * 0.72) :] = sky_rgb
    body = Image.fromarray(arr)

    # Detect actual timber/figure geometry strictly inside the lower 87% (ignoring thin red ceiling dashes!)
    a16 = arr.astype(np.int16)
    luma = a16.mean(axis=2)
    is_red_dash = (a16[:, :, 0] > 145) & (a16[:, :, 0] - a16[:, :, 2] > 28) & (luma > 110)
    mask = (luma < 192) & (~is_red_dash)
    mask[: int(bh * 0.10), :] = False

    # Ignore 1px ceiling dashes / stray pixels: require >= 14 subject pixels per column/row!
    xs = np.where(mask.sum(axis=0) >= 14)[0]
    ys = np.where(mask.sum(axis=1) >= 14)[0]
    if len(xs) < 40 or len(ys) < 40:
        crop = body
    else:
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        sw = x1 - x0
        sh = y1 - y0
        pad_x = int(sw * pad_frac)
        pad_y = int(sh * (pad_frac * 1.4))
        x0 = max(0, x0 - pad_x)
        x1 = min(bw, x1 + pad_x)
        y0 = max(0, y0 - pad_y)
        y1 = min(bh, y1 + pad_y)

        # Target ~4:3 / 5:4 phone-filling framing!
        cw = x1 - x0
        ch = y1 - y0
        cur_asp = cw / max(ch, 1)
        if cur_asp > target_aspect:
            want_h = min(bh, int(cw / target_aspect))
            extra = want_h - ch
            y0 = max(0, y0 - extra // 2)
            y1 = min(bh, y0 + want_h)
            y0 = max(0, y1 - want_h)
        elif cur_asp < target_aspect * 0.85:
            want_w = min(bw, int(ch * target_aspect))
            extra = want_w - cw
            x0 = max(0, x0 - extra // 2)
            x1 = min(bw, x0 + want_w)
            x0 = max(0, x1 - want_w)

        crop = body.crop((x0, y0, x1, y1))

    new_h = max(1, int(crop.height * (out_width / crop.width)))
    return crop.resize((out_width, new_h), Image.Resampling.LANCZOS)


def _render_phone_templates_card(out_path: Path) -> None:
    """Render a tall, phone-friendly 2-row card showing all 6 solid 4-sided polygon templates N0-N5."""
    # N0 crown quad (16-gon ring chords at +-101.25 deg + CW/CCW ribs at +-19 deg) + N1-N5 exact-diagonal rectangles!
    templates: list[tuple[str, list[float], str]] = [
        ("N0 Crown", [math.radians(-101.25), math.radians(-19.0), math.radians(19.0), math.radians(101.25)], "16-gon Quad"),
        ("N1 • 41.3°", [math.radians(20.65), math.radians(-20.65), math.pi + math.radians(20.65), math.pi - math.radians(20.65)], "271 × 102 mm"),
        ("N2 • 52.1°", [math.radians(26.05), math.radians(-26.05), math.pi + math.radians(26.05), math.pi - math.radians(26.05)], "261 × 127 mm"),
        ("N3 • 59.5°", [math.radians(29.75), math.radians(-29.75), math.pi + math.radians(29.75), math.pi - math.radians(29.75)], "252 × 144 mm"),
        ("N4 • 64.0°", [math.radians(32.0), math.radians(-32.0), math.pi + math.radians(32.0), math.pi - math.radians(32.0)], "246 × 154 mm"),
        ("N5 • 66.4°", [math.radians(33.2), math.radians(-33.2), math.pi + math.radians(33.2), math.pi - math.radians(33.2)], "242 × 159 mm"),
    ]
    w, h = 1100, 960
    canvas = Image.new("RGB", (w, h), (22, 24, 28))
    draw = ImageDraw.Draw(canvas)
    f_h = _load_font(32, bold=True)
    f_s = _load_font(21)
    f_lbl = _load_font(26, bold=True)
    f_sub = _load_font(19)

    draw.text((38, 26), "ALL 6 SOLID 4-SIDED CORNER-SLOTTED CONNECTORS", fill=(244, 236, 222), font=f_h)
    draw.text((38, 70), "Zero V-cutouts, zero skinny fingers — solid rectangles (N1–N5) + crown quad (N0)", fill=(186, 180, 168), font=f_s)
    draw.line([(38, 108), (w - 38, 108)], fill=(56, 62, 72), width=2)

    positions = [
        (205, 310),
        (550, 310),
        (895, 310),
        (205, 695),
        (550, 695),
        (895, 695),
    ]
    scale_px = 960.0
    for (lbl, angs, dim_txt), (cx_t, cy_t) in zip(templates, positions):
        poly = _build_notched_star_2d(
            angs,
            arm_reach_m=0.145,
            slot_width_m=0.020,
            slot_depth_m=0.062,
        )
        poly_px = [(cx_t + x * scale_px, cy_t - y * scale_px) for x, y in poly]
        draw.polygon(poly_px, fill=(122, 86, 60), outline=(242, 224, 190))
        for ang_l in angs:
            dx = math.cos(ang_l) * 155
            dy = math.sin(ang_l) * 155
            draw.line([(cx_t, cy_t), (cx_t + dx, cy_t - dy)], fill=(238, 220, 186), width=2)
        draw.text((cx_t - 78, cy_t + 128), lbl, fill=(244, 236, 222), font=f_lbl)
        draw.text((cx_t - 68, cy_t + 162), dim_txt, fill=(166, 214, 178), font=f_sub)

    draw.text((38, h - 42), "Solid 4-gon rectangles pack edge-to-edge on 4×8 ft plywood at >92% yield • Zero bent parts • Zero hardware", fill=(116, 212, 154), font=f_sub)
    canvas.save(out_path, optimize=True)
    print(f"Phone plate: {out_path}")


def generate_phone_plates(project_dir: Path, docsrc_static_dir: Path) -> list[Path]:
    """Generate all phone-proportioned single-subject plates under ``phone/``."""
    renders = project_dir / "renders"
    out_dir = docsrc_static_dir / "phone"
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # 1. Split wide macro plate render_30 cleanly into 2 big close-up square-ish panels + tall 5-template card!
    im30 = Image.open(renders / "render_30_notched_node_macro.png").convert("RGB")
    # Left panel: (28, 96, 968, 754) -> exploded view; Right panel: (992, 96, 1932, 754) -> locked view
    for name, box in (
        ("02_notched_node_exploded.png", (28, 96, 968, 754)),
        ("03_notched_node_locked.png", (992, 96, 1932, 754)),
    ):
        panel = im30.crop(box)
        pw, ph = panel.size
        out_p = out_dir / name
        panel.resize((1100, int(ph * 1100 / pw)), Image.Resampling.LANCZOS).save(out_p, optimize=True)
        saved.append(out_p)
        print(f"Phone plate: {out_p}")

    p_tmpl = out_dir / "04_notched_node_templates.png"
    _render_phone_templates_card(p_tmpl)
    saved.append(p_tmpl)

    # 2. Split wide render_28 (half-lap vs twin-plate hub) to get a crisp solo Half-Lap macro too!
    im28 = Image.open(renders / "render_28_crossing_detail_compare.png").convert("RGB")
    p_lap = out_dir / "06_deeplap_joint_macro.png"
    lap_crop = im28.crop((28, 100, 968, 805))
    lap_crop.resize((1100, int(lap_crop.height * 1100 / lap_crop.width)), Image.Resampling.LANCZOS).save(p_lap, optimize=True)
    saved.append(p_lap)
    print(f"Phone plate: {p_lap}")

    # 3. Single-subject architectural perspectives & overhead views (strip desktop title block, tighten framing!)
    single_specs = [
        ("01_phyllo_notchnode_persp.png", "render_31_phyllo_notchnode_persp.png", 152, 0, 1.32),
        ("05_phyllo_deeplap_persp.png", "render_26_phyllo_deeplap_persp.png", 152, 0, 1.32),
        ("07_phyllo_bend_persp.png", "render_19_phyllo_bend_persp.png", 152, 0, 1.32),
        ("08_phyllo_bend_top.png", "render_20_phyllo_bend_top.png", 152, 0, 1.18),
        ("09_arborea90_persp.png", "render_23_arborea90_persp.png", 152, 0, 1.28),
        ("10_arborea90_top.png", "render_24_arborea90_canopy_top.png", 152, 0, 1.18),
        ("11_lotus90_persp.png", "render_12_phyllo_vertex90.png", 152, 0, 1.28),
        ("12_lotus90_crown.png", "render_17_lotus90_crown_top.png", 152, 0, 1.18),
        ("13_phyllo_pure_persp.png", "render_14_phyllo_pure_persp.png", 152, 0, 1.32),
        ("14_phyllo_pure_oculus.png", "render_15_phyllo_pure_oculus.png", 152, 0, 1.18),
        ("15_vertex90_vault.png", "render_11_vertex90_vault.png", 152, 0, 1.32),
        ("16_corner90_closeup.png", "render_10_corner90_closeup.png", 152, 0, 1.26),
    ]
    for dst_name, src_name, bot_cut, top_cut, asp in single_specs:
        out_p = out_dir / dst_name
        cropped = _crop_studio_render(
            renders / src_name,
            strip_bottom_px=bot_cut,
            strip_top_px=top_cut,
            target_aspect=asp,
            pad_frac=0.07,
            out_width=1100,
        )
        cropped.save(out_p, optimize=True)
        saved.append(out_p)
        print(f"Phone plate: {out_p} ({cropped.size[0]}x{cropped.size[1]})")

    # 4. Also keep the crisp CNC bent-rib flat pattern (full width, no bottom bar cut needed)
    im21 = Image.open(renders / "render_21_bent_rib_flat_pattern.png").convert("RGB")
    p_flat = out_dir / "17_bent_rib_flat_pattern.png"
    im21.resize((1100, int(im21.height * 1100 / im21.width)), Image.Resampling.LANCZOS).save(p_flat, optimize=True)
    saved.append(p_flat)
    print(f"Phone plate: {p_flat}")

    return saved


if __name__ == "__main__":
    proj = Path(__file__).resolve().parent
    doc_static = proj.parents[1] / "docsrc" / "_static" / "timber-tectonics-2026"
    generate_phone_plates(proj, doc_static)
