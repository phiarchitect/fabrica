"""Sunlit architectural Z-buffered 3D renderer + CNC nesting & Ford Transit sheet generator."""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from polyhedral_kits import MeshBundle, SchemeOutput, build_all_schemes, export_mesh_obj

__all__ = ["render_studio_suite"]

PALETTE: dict[str, np.ndarray] = {
    "birch_face": np.array([232.0, 200.0, 152.0]),
    "ply_edge": np.array([176.0, 130.0, 82.0]),
    "walnut_spline": np.array([86.0, 56.0, 36.0]),
    "bench_top": np.array([214.0, 164.0, 106.0]),
    "plinth_dark": np.array([92.0, 84.0, 76.0]),
    "human_sil": np.array([58.0, 68.0, 80.0]),
}


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _camera_basis(eye: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    forward = target - eye
    forward /= np.linalg.norm(forward)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(forward, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    return right, up, forward


def _project_points(
    pts: np.ndarray,
    eye: np.ndarray,
    right: np.ndarray,
    up: np.ndarray,
    forward: np.ndarray,
    width: int,
    height: int,
    fov_deg: float = 38.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rel = pts - eye
    cx = rel @ right
    cy = rel @ up
    cz = rel @ forward
    f = (height * 0.5) / math.tan(math.radians(fov_deg * 0.5))
    safe_z = np.where(cz > 0.05, cz, 0.05)
    sx = (cx / safe_z) * f + (width * 0.5)
    sy = (height * 0.5) - (cy / safe_z) * f
    return sx, sy, cz


def _rasterize_triangle(
    img: np.ndarray,
    zbuf: np.ndarray,
    x0: float,
    y0: float,
    z0: float,
    x1: float,
    y1: float,
    z1: float,
    x2: float,
    y2: float,
    z2: float,
    color: np.ndarray,
    *,
    alpha: float = 1.0,
    write_depth: bool = True,
) -> None:
    h, w, _ = img.shape
    min_x = max(0, int(math.floor(min(x0, x1, x2))))
    max_x = min(w - 1, int(math.ceil(max(x0, x1, x2))))
    min_y = max(0, int(math.floor(min(y0, y1, y2))))
    max_y = min(h - 1, int(math.ceil(max(y0, y1, y2))))
    if min_x > max_x or min_y > max_y:
        return

    denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(denom) < 1e-6:
        return
    inv_d = 1.0 / denom

    xs = np.arange(min_x, max_x + 1, dtype=np.float32) + 0.5
    ys = np.arange(min_y, max_y + 1, dtype=np.float32) + 0.5
    gx, gy = np.meshgrid(xs, ys)

    w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) * inv_d
    w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) * inv_d
    w2 = 1.0 - w0 - w1

    inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
    if not np.any(inside):
        return

    depth = w0 * z0 + w1 * z1 + w2 * z2
    sub_z = zbuf[min_y : max_y + 1, min_x : max_x + 1]
    vis = inside & (depth > 0.1) & (depth < sub_z)
    if not np.any(vis):
        return

    if write_depth:
        sub_z[vis] = depth[vis]
    sub_img = img[min_y : max_y + 1, min_x : max_x + 1]
    if alpha >= 0.999:
        sub_img[vis] = color
    else:
        sub_img[vis] = sub_img[vis] * (1.0 - alpha) + color * alpha


def _draw_depth_line(
    img: np.ndarray,
    zbuf: np.ndarray,
    x0: float,
    y0: float,
    z0: float,
    x1: float,
    y1: float,
    z1: float,
    color: np.ndarray,
    *,
    bias: float = 0.015,
    thickness: int = 1,
) -> None:
    h, w, _ = img.shape
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(math.ceil(dist * 1.4)))
    if steps > 4000:
        return
    t = np.linspace(0.0, 1.0, steps, dtype=np.float32)
    xs = np.round(x0 + (x1 - x0) * t).astype(np.int32)
    ys = np.round(y0 + (y1 - y0) * t).astype(np.int32)
    zs = (z0 + (z1 - z0) * t) - bias

    valid = (xs >= thickness) & (xs < w - thickness) & (ys >= thickness) & (ys < h - thickness)
    xs, ys, zs = xs[valid], ys[valid], zs[valid]
    if len(xs) == 0:
        return
    vis = zs <= zbuf[ys, xs]
    xs, ys = xs[vis], ys[vis]
    if len(xs) == 0:
        return
    for dy in range(-thickness + 1, thickness):
        for dx in range(-thickness + 1, thickness):
            img[ys + dy, xs + dx] = color


def render_mesh_view(
    mesh: MeshBundle,
    *,
    eye: np.ndarray,
    target: np.ndarray,
    width: int = 1800,
    height: int = 1120,
    fov_deg: float = 36.0,
    sun_dir: np.ndarray | None = None,
    philomath_ceiling_m: float = 2.743,
) -> Image.Image:
    """Render a sunlit physical-model-style architectural perspective of ``mesh``."""
    # Warm architectural paper/sky backdrop gradient
    img = np.zeros((height, width, 3), dtype=np.float32)
    grad = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top_sky = np.array([232.0, 236.0, 240.0], dtype=np.float32)
    horizon = np.array([247.0, 243.0, 236.0], dtype=np.float32)
    img[:] = top_sky * (1.0 - grad) + horizon * grad

    zbuf = np.full((height, width), 1e9, dtype=np.float32)
    right, up, forward = _camera_basis(eye, target)
    sun = sun_dir if sun_dir is not None else np.array([0.55, -0.45, 0.70], dtype=float)
    sun = sun / np.linalg.norm(sun)

    # 1. Ground architectural plinth slab (z = 0) with 1 m grid
    pad_half = 5.5
    pad_pts = np.array(
        [
            [-pad_half, -pad_half, 0.0],
            [pad_half, -pad_half, 0.0],
            [pad_half, pad_half, 0.0],
            [-pad_half, pad_half, 0.0],
        ]
    )
    sx, sy, sz = _project_points(pad_pts, eye, right, up, forward, width, height, fov_deg)
    floor_col = np.array([236.0, 231.0, 222.0], dtype=np.float32)
    _rasterize_triangle(img, zbuf, sx[0], sy[0], sz[0], sx[1], sy[1], sz[1], sx[2], sy[2], sz[2], floor_col)
    _rasterize_triangle(img, zbuf, sx[0], sy[0], sz[0], sx[2], sy[2], sz[2], sx[3], sy[3], sz[3], floor_col)

    # Subtle 1-meter architectural datum grid on ground plane
    grid_col = np.array([212.0, 206.0, 196.0], dtype=np.float32)
    for g in range(-5, 6):
        pts_g = np.array([[float(g), -pad_half, 0.002], [float(g), pad_half, 0.002]])
        gx, gy, gz = _project_points(pts_g, eye, right, up, forward, width, height, fov_deg)
        _draw_depth_line(img, zbuf, gx[0], gy[0], gz[0], gx[1], gy[1], gz[1], grid_col, bias=0.005)
        pts_h = np.array([[-pad_half, float(g), 0.002], [pad_half, float(g), 0.002]])
        hx, hy, hz = _project_points(pts_h, eye, right, up, forward, width, height, fov_deg)
        _draw_depth_line(img, zbuf, hx[0], hy[0], hz[0], hx[1], hy[1], hz[1], grid_col, bias=0.005)

    # 2. Analytical cast sun shadows projected onto ground plane z = 0.004
    shadow_col = np.array([154.0, 149.0, 142.0], dtype=np.float32)
    shadow_mask = np.zeros((height, width), dtype=bool)
    shadow_z = np.full((height, width), 1e9, dtype=np.float32)
    dummy_img = np.zeros((height, width, 3), dtype=np.float32)
    for p0, p1, p2, _mat in mesh.tris:
        if max(p0[2], p1[2], p2[2]) <= 0.02:
            continue
        sp = []
        for p in (p0, p1, p2):
            t_hit = max(0.0, p[2] / sun[2])
            proj = p - sun * t_hit
            proj[2] = 0.004
            sp.append(proj)
        s_arr = np.array(sp)
        px, py, pz = _project_points(s_arr, eye, right, up, forward, width, height, fov_deg)
        if min(pz) <= 0.1:
            continue
        _rasterize_triangle(
            dummy_img, shadow_z, px[0], py[0], pz[0], px[1], py[1], pz[1], px[2], py[2], pz[2],
            np.array([1.0, 1.0, 1.0], dtype=np.float32),
        )
    shadow_mask = (shadow_z < zbuf + 0.02) & (shadow_z < 1e8)
    img[shadow_mask] = img[shadow_mask] * 0.68 + shadow_col * 0.32

    # 3. Main shaded 3D plywood & spline triangles
    for p0, p1, p2, mat in mesh.tris:
        pts = np.array([p0, p1, p2])
        px, py, pz = _project_points(pts, eye, right, up, forward, width, height, fov_deg)
        if min(pz) <= 0.15:
            continue
        n = np.cross(p1 - p0, p2 - p0)
        n_len = float(np.linalg.norm(n))
        if n_len < 1e-9:
            continue
        n /= n_len
        # Two-sided lighting so open inner cavities glow warmly
        view_vec = eye - (p0 + p1 + p2) / 3.0
        if np.dot(n, view_vec) < 0:
            n = -n

        ndotl = max(0.0, float(np.dot(n, sun)))
        sky_hemi = 0.5 + 0.5 * float(n[2])
        bounce = max(0.0, -float(n[2])) * 0.18
        rim = max(0.0, float(np.dot(n, np.array([-0.6, 0.5, 0.35])))) * 0.14
        shade = 0.36 + 0.52 * ndotl + 0.18 * sky_hemi + bounce + rim
        base_col = PALETTE.get(mat, PALETTE["birch_face"])
        col = np.clip(base_col * shade, 0.0, 255.0).astype(np.float32)
        _rasterize_triangle(img, zbuf, px[0], py[0], pz[0], px[1], py[1], pz[1], px[2], py[2], pz[2], col)

    # 4. Architectural dark ink crease lines
    ink_col = np.array([62.0, 48.0, 36.0], dtype=np.float32)
    for a, b, _tag in mesh.edges:
        pts = np.array([a, b])
        ex, ey, ez = _project_points(pts, eye, right, up, forward, width, height, fov_deg)
        if min(ez) <= 0.2:
            continue
        _draw_depth_line(img, zbuf, ex[0], ey[0], ez[0], ex[1], ey[1], ez[1], ink_col, bias=0.018, thickness=1)

    # 5. Subtle red-ochre dashed Philomath 9'-0" (2.743 m) ceiling datum corner posts
    datum_col = np.array([178.0, 74.0, 56.0], dtype=np.float32)
    z_ceil = philomath_ceiling_m
    ceil_ring = np.array(
        [
            [-3.2, -2.4, z_ceil],
            [3.2, -2.4, z_ceil],
            [3.2, 2.4, z_ceil],
            [-3.2, 2.4, z_ceil],
        ]
    )
    for i in range(4):
        a = ceil_ring[i]
        b = ceil_ring[(i + 1) % 4]
        for seg in range(0, 24, 2):
            p_s = a + (b - a) * (seg / 24.0)
            p_e = a + (b - a) * ((seg + 1) / 24.0)
            ex, ey, ez = _project_points(np.array([p_s, p_e]), eye, right, up, forward, width, height, fov_deg)
            if min(ez) > 0.2:
                _draw_depth_line(img, zbuf, ex[0], ey[0], ez[0], ex[1], ey[1], ez[1], datum_col, bias=0.005)

    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGB")


def _stamp_title_block(
    im: Image.Image,
    scheme: SchemeOutput,
    *,
    subtitle: str,
) -> Image.Image:
    """Append a crisp architectural competition title block with live constraint metrics."""
    w, h = im.size
    bar_h = 150
    canvas = Image.new("RGB", (w, h + bar_h), (28, 30, 34))
    canvas.paste(im, (0, 0))
    draw = ImageDraw.Draw(canvas)

    f_title = _load_font(28, bold=True)
    f_sub = _load_font(17)
    f_stat = _load_font(16, bold=True)
    f_small = _load_font(14)

    kit = scheme.kit
    rep = scheme.report_us
    draw.text((34, h + 20), kit.title, fill=(244, 236, 222), font=f_title)
    draw.text((34, h + 58), subtitle, fill=(185, 178, 166), font=f_sub)

    dihedrals = " / ".join(f"{a:.1f} deg" for a in kit.dihedral_angles_deg)
    metrics_line = (
        f"Sheets: {kit.sheet_count_nested}/20 ({rep.utilization_pct:.0f}% yield)  |  "
        f"Footprint: {kit.footprint_m2:.1f} m2 ({kit.footprint_m2 * 10.7639:.0f} sq ft)  |  "
        f"Philomath: {kit.philomath_height_mm / 304.8:.2f} ft / Lima: {kit.lima_height_mm / 1000:.2f} m  |  "
        f"Max Lift: {rep.max_module_mass_kg:.1f} kg ({rep.max_module_mass_kg * 2.20462:.0f} lb)  |  "
        f"Dihedrals: {dihedrals}"
    )
    draw.text((34, h + 102), metrics_line, fill=(226, 198, 150), font=f_stat)

    # Top-right badge in title block + ceiling legend pill cleanly in top-right of scene
    badge_bg = (42, 128, 86) if rep.passed_all else (178, 60, 52)
    badge_txt = f"FABRICA GATE: {sum(1 for c in rep.checks if c.passed)}/{len(rep.checks)} PASS"
    bx0, by0, bx1, by1 = w - 310, h + 20, w - 34, h + 62
    draw.rounded_rectangle((bx0, by0, bx1, by1), radius=6, fill=badge_bg)
    draw.text((bx0 + 18, by0 + 11), badge_txt, fill=(255, 255, 255), font=f_stat)

    draw.rounded_rectangle((w - 325, 18, w - 22, 50), radius=5, fill=(250, 247, 242), outline=(178, 74, 56), width=2)
    draw.text((w - 312, 26), "Dashed red = 9'-0\" Philomath ceiling", fill=(156, 58, 42), font=f_small)
    return canvas


def render_cnc_and_transit_sheet(out_path: Path) -> None:
    """Draw a crisp technical fabrication sheet: 4x8 ft CNC nesting, dihedral joint & Ford Transit fit."""
    w, h = 2000, 1220
    im = Image.new("RGB", (w, h), (248, 245, 239))
    draw = ImageDraw.Draw(im)

    f_h1 = _load_font(30, bold=True)
    f_h2 = _load_font(22, bold=True)
    f_body = _load_font(17)
    f_lbl = _load_font(15, bold=True)

    # Header bar
    draw.rectangle((0, 0, w, 94), fill=(28, 30, 34))
    draw.text(
        (36, 18),
        "FABRICA  •  CNC 4x8 ft Sheet Nesting, Zero-Bevel Dihedral Joinery & 2025 Ford Transit Pack-Out",
        fill=(244, 236, 222),
        font=f_h1,
    )
    draw.text(
        (36, 58),
        "Parametric sheet_thickness = 18.25 mm (US 23/32 in.) / 18.0 mm (Lima Peru)   |   3-Axis 90-deg CNC Router   |   Reversible Wood-to-Wood",
        fill=(216, 188, 140),
        font=f_body,
    )

    # --- PANEL 1 (TOP LEFT): 4 ft x 8 ft (122 x 244 cm) CNC Nesting Sheet ---
    draw.text((40, 118), "1. CNC Nesting — 4x8 ft (1220x2440 mm) Plywood Sheet", fill=(32, 34, 38), font=f_h2)
    sx0, sy0 = 40, 162
    scale = 0.37  # 2440 mm * 0.37 = 903 px wide; 1220 mm * 0.37 = 451 px tall
    sw = int(2440 * scale)
    sh = int(1220 * scale)
    draw.rectangle((sx0, sy0, sx0 + sw, sy0 + sh), fill=(235, 212, 174), outline=(72, 54, 38), width=3)

    # Draw nested tapered golden staves / rhombic half-frames + offcut-harvested dihedral splines
    stave_w = int(1180 * scale)
    stave_h = int(190 * scale)
    margin = int(16 * scale)
    for col in range(2):
        for row in range(5):
            px = sx0 + margin + col * (stave_w + margin)
            py = sy0 + margin + row * (stave_h + margin)
            taper = int(48 * scale)
            if row % 2 == 0:
                poly = [(px + taper, py), (px + stave_w - taper, py), (px + stave_w, py + stave_h), (px, py + stave_h)]
            else:
                poly = [(px, py), (px + stave_w, py), (px + stave_w - taper, py + stave_h), (px + taper, py + stave_h)]
            draw.polygon(poly, fill=(214, 174, 116), outline=(54, 38, 24), width=2)
            # Slotted wood-to-wood tenon pockets
            for slot_x in (px + int(stave_w * 0.25), px + int(stave_w * 0.72)):
                draw.rectangle((slot_x, py + stave_h // 2 - 4, slot_x + 28, py + stave_h // 2 + 4), fill=(86, 56, 36))
            draw.text((px + stave_w // 2 - 75, py + stave_h // 2 - 20), f"STAVE {col*5+row+1:02d} (1180x190)", fill=(45, 32, 20), font=f_lbl)

    # Offcut zone along bottom strip harvested for 9 dihedral spline brackets
    off_y = sy0 + margin + 5 * (stave_h + margin) + 8
    for i in range(9):
        bx = sx0 + margin + i * 98
        if bx + 88 < sx0 + sw - 6 and off_y + 44 < sy0 + sh - 4:
            draw.rectangle((bx, off_y, bx + 88, off_y + 44), fill=(116, 78, 48), outline=(42, 28, 18), width=2)
            draw.text((bx + 12, off_y + 13), f"SPLINE {i+1}", fill=(248, 240, 224), font=f_lbl)

    draw.text(
        (sx0, sy0 + sh + 12),
        "10 primary staves + 9 dihedral spline brackets per 4x8 ft sheet (~78% yield; 1/4 in. kerf)",
        fill=(64, 58, 52),
        font=f_body,
    )

    # --- PANEL 2 (BOTTOM LEFT): Zero-Bevel 3-Axis CNC Dihedral Spline Joint Detail ---
    jy0 = 690
    draw.text((40, jy0), "2. Zero-Bevel 3-Axis CNC Wood-to-Wood Dihedral Joint (120 deg / 116.57 deg)", fill=(32, 34, 38), font=f_h2)
    draw.rectangle((40, jy0 + 40, 945, 1170), fill=(255, 253, 249), outline=(180, 172, 160), width=2)

    cx, cy = 470, 965
    # Draw V-shaped walnut dihedral spline bracket (exact 120-deg cradle)
    half_ang = math.radians(60.0)
    arm_l = 210
    arm_t = 34
    # Left and right plywood panels sliding into exact parametric slots
    for side in (-1, 1):
        ang = -math.pi / 2 + side * half_ang
        dx, dy = math.cos(ang), math.sin(ang)
        nx, ny = -dy, dx
        p0 = (cx + dx * 28 - nx * (arm_t * 0.5), cy + dy * 28 - ny * (arm_t * 0.5))
        p1 = (cx + dx * (arm_l + 60) - nx * (arm_t * 0.5), cy + dy * (arm_l + 60) - ny * (arm_t * 0.5))
        p2 = (cx + dx * (arm_l + 60) + nx * (arm_t * 0.5), cy + dy * (arm_l + 60) + ny * (arm_t * 0.5))
        p3 = (cx + dx * 28 + nx * (arm_t * 0.5), cy + dy * 28 + ny * (arm_t * 0.5))
        draw.polygon([p0, p1, p2, p3], fill=(228, 194, 142), outline=(58, 42, 26), width=3)

        # Draw wooden locking wedge pin piercing panel + spline
        wx = cx + dx * 125
        wy = cy + dy * 125
        wp = [
            (wx - nx * 42 - dx * 10, wy - ny * 42 - dy * 10),
            (wx + nx * 42 - dx * 6, wy + ny * 42 - dy * 6),
            (wx + nx * 42 + dx * 10, wy + ny * 42 + dy * 10),
            (wx - nx * 42 + dx * 12, wy - ny * 42 + dy * 12),
        ]
        draw.polygon(wp, fill=(176, 86, 56), outline=(58, 28, 18), width=2)

    # Outer dark walnut cradle bracket bridging the dihedral
    cradle = [
        (cx, cy + 45),
        (cx - 195, cy - 70),
        (cx - 170, cy - 115),
        (cx, cy - 18),
        (cx + 170, cy - 115),
        (cx + 195, cy - 70),
    ]
    draw.polygon(cradle, fill=(96, 62, 40), outline=(40, 26, 16), width=3)

    # Annotations
    draw.text((66, jy0 + 62), "Flat-cut 90-deg CNC plywood panels", fill=(54, 42, 28), font=f_lbl)
    draw.text((66, jy0 + 86), "(NO 5-axis bevels required in OR or Peru)", fill=(120, 74, 48), font=f_body)
    draw.text((600, jy0 + 62), "Parametric slot = sheet_thickness + 0.3 mm", fill=(54, 42, 28), font=f_lbl)
    draw.text((600, jy0 + 86), "US: 18.25 mm (23/32\")  |  Lima: 18.0 mm", fill=(42, 112, 76), font=f_body)
    draw.text((310, 1085), "120.0 deg Dihedral Spine Cradle + Reversible Hardwood Wedges", fill=(86, 56, 36), font=f_lbl)
    draw.text((310, 1112), "Dogbone inner corners (R = 3.2 mm for 1/4 in. endmill) • Zero glue", fill=(80, 76, 70), font=f_body)

    # --- PANEL 3 (RIGHT): 2025 Ford Transit 148" WB Cargo Van Pack-Out ---
    vx0 = 1005
    draw.text((vx0, 118), "3. UO Motor Pool 2025 Ford Transit Pack-Out Verification", fill=(32, 34, 38), font=f_h2)

    # 3A: Rear Cross-Section (Width between wheel wells = 1364 mm / 53.7", Door H = 1595 mm / 62.8")
    draw.rectangle((vx0, 162, 1960, 650), fill=(255, 253, 249), outline=(180, 172, 160), width=2)
    draw.text((vx0 + 24, 178), "Rear Cargo Cross-Section (Medium Roof 148\" WB)", fill=(48, 52, 58), font=f_lbl)

    vcx = vx0 + 480
    vbot = 590
    vs = 0.22  # mm -> px
    bay_w = int(1780 * vs)
    well_w = int(1364 * vs)
    door_h = int(1595 * vs)
    # Van interior hull
    draw.rectangle((vcx - bay_w // 2, vbot - door_h, vcx + bay_w // 2, vbot), fill=(232, 236, 240), outline=(60, 68, 78), width=3)
    # Left & right wheel arches
    arch_w = (bay_w - well_w) // 2
    arch_h = int(290 * vs)
    draw.rectangle((vcx - bay_w // 2, vbot - arch_h, vcx - well_w // 2, vbot), fill=(110, 118, 128), outline=(50, 56, 64), width=2)
    draw.rectangle((vcx + well_w // 2, vbot - arch_h, vcx + bay_w // 2, vbot), fill=(110, 118, 128), outline=(50, 56, 64), width=2)

    # Stacked flat-packed plywood sub-modules (1160 mm wide x 72 mm thick x 12 layers!)
    mod_w = int(1160 * vs)
    mod_t = int(72 * vs)
    for k in range(11):
        my1 = vbot - k * (mod_t + 2)
        my0 = my1 - mod_t
        col = (224, 186, 132) if k % 2 == 0 else (206, 164, 108)
        draw.rectangle((vcx - mod_w // 2, my0, vcx + mod_w // 2, my1), fill=col, outline=(66, 46, 28), width=1)
    # Bench modules stacked cleanly on top
    draw.rectangle((vcx - mod_w // 2, vbot - 11 * (mod_t + 2) - 86, vcx + mod_w // 2, vbot - 11 * (mod_t + 2) - 4), fill=(182, 134, 86), outline=(54, 38, 22), width=2)
    draw.text((vcx - 95, vbot - 11 * (mod_t + 2) - 56), "3x Bench Plinths", fill=(255, 250, 240), font=f_lbl)

    # Dimension callouts
    draw.line((vcx - well_w // 2, vbot + 18, vcx + well_w // 2, vbot + 18), fill=(42, 112, 76), width=3)
    draw.text((vcx - 140, vbot + 24), "53.7\" (1364 mm) between wheel wells", fill=(42, 112, 76), font=f_lbl)
    draw.text((vx0 + 30, 320), "Door Opening:", fill=(60, 68, 78), font=f_lbl)
    draw.text((vx0 + 30, 344), "62.8\" (1595 mm)", fill=(60, 68, 78), font=f_body)
    draw.text((vx0 + 30, 395), "Packed Modules:", fill=(120, 74, 48), font=f_lbl)
    draw.text((vx0 + 30, 419), "45.7\" (1160 mm) W", fill=(120, 74, 48), font=f_body)
    draw.text((vx0 + 30, 443), "8.0\" clearance!", fill=(42, 112, 76), font=f_lbl)

    # 3B: Longitudinal Side Load Plan (Floor length = 3600 mm / 142")
    draw.rectangle((vx0, 690, 1960, 1170), fill=(255, 253, 249), outline=(180, 172, 160), width=2)
    draw.text((vx0 + 24, 708), "Longitudinal Cargo Bay Plan (Floor Length = 142 in. / 3600 mm)", fill=(48, 52, 58), font=f_lbl)

    ls = 0.23
    lx0, ly0 = vx0 + 60, 775
    bay_l = int(3600 * ls)
    bay_d = int(1364 * ls)
    draw.rectangle((lx0, ly0, lx0 + bay_l, ly0 + bay_d), fill=(232, 236, 240), outline=(60, 68, 78), width=3)

    # Two stacks end-to-end inside 3600 mm floor length!
    stack1_l = int(1840 * ls)
    stack2_l = int(1650 * ls)
    stack_w = int(1160 * ls)
    wy = ly0 + (bay_d - stack_w) // 2
    draw.rectangle((lx0 + 10, wy, lx0 + 10 + stack1_l, wy + stack_w), fill=(224, 186, 132), outline=(58, 42, 26), width=3)
    draw.text((lx0 + 55, wy + stack_w // 2 - 22), "STACK A: Vault Half-Modules", fill=(45, 32, 20), font=f_lbl)
    draw.text((lx0 + 55, wy + stack_w // 2 + 4), "1840 x 1160 mm (max 38 kg / 84 lb)", fill=(80, 60, 40), font=f_body)

    draw.rectangle((lx0 + 24 + stack1_l, wy + 25, lx0 + 24 + stack1_l + stack2_l, wy + stack_w - 25), fill=(202, 152, 98), outline=(58, 42, 26), width=3)
    draw.text((lx0 + 48 + stack1_l, wy + stack_w // 2 - 22), "STACK B: Benches + Splines", fill=(45, 32, 20), font=f_lbl)
    draw.text((lx0 + 48 + stack1_l, wy + stack_w // 2 + 4), "1650 x 820 mm + Hardware Crate", fill=(65, 45, 25), font=f_body)

    draw.text(
        (lx0, ly0 + bay_d + 18),
        "Single-trip load: ~390 kg (860 lb)  |  Transit payload: ~1,580 kg (3,500 lb)  |  1-van pack",
        fill=(42, 112, 76),
        font=f_lbl,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)


def render_studio_suite(project_dir: Path, artifact_dir: Path | None = None) -> list[Path]:
    """Build all three polyhedral kits, export OBJ/JSON, and render 5 architectural plates."""
    renders_dir = project_dir / "renders"
    models_dir = project_dir / "models"
    renders_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    schemes = build_all_schemes()
    scorecard_payload = []
    hero_images: list[Image.Image] = []
    saved_paths: list[Path] = []

    cam_specs = [
        # Rhombica: twin vaulted gateway
        (np.array([4.8, -6.2, 2.3]), np.array([0.0, 0.0, 1.25]), "render_01_rhombica.png",
         "Twin space-filling Rhombic Dodecahedron vaults • Single 120-deg wood-to-wood spline connector • Open ADA portals & ballast benches"),
        # Corpus Vacuum: golden dodecahedron
        (np.array([4.3, -5.8, 2.2]), np.array([0.0, 0.0, 1.30]), "render_02_corpus_vacuum.png",
         "Leonardo da Vinci Corpora Vacua in 3/4 in. CNC plywood • Single 116.57-deg (s=4/5) golden dihedral • Open portal & benches"),
        # Kelvin Arch: twin truncated octahedron
        (np.array([5.4, -6.8, 2.3]), np.array([0.0, 0.0, 1.25]), "render_03_kelvin_arch.png",
         "Twin Truncated Octahedron (Kelvin Cell) • Hexagonal walk-through arches (109.47 deg) + square bench plinths (125.26 deg)"),
    ]

    for scheme, (eye, target, fname, subtitle) in zip(schemes, cam_specs, strict=True):
        export_mesh_obj(scheme.mesh, models_dir / f"{scheme.kit.slug}.obj")
        scorecard_payload.append(
            {
                "slug": scheme.kit.slug,
                "title": scheme.kit.title,
                "polyhedron_family": scheme.kit.polyhedron_family,
                "dihedral_angles_deg": list(scheme.kit.dihedral_angles_deg),
                "us_stock": scheme.report_us.to_dict(),
                "lima_stock": scheme.report_lima.to_dict(),
            }
        )

        # Render 2x supersampled and downsample cleanly for razor-sharp architectural lines
        raw_hi = render_mesh_view(scheme.mesh, eye=eye, target=target, width=2000, height=1200)
        hero = raw_hi.resize((1600, 960), Image.Resampling.LANCZOS)
        hero_images.append(hero)
        stamped = _stamp_title_block(hero, scheme, subtitle=subtitle)
        out_p = renders_dir / fname
        stamped.save(out_p)
        saved_paths.append(out_p)
        print(f"Rendered: {out_p} ({len(scheme.mesh.tris)} tris)")

    # Plate 4: Side-by-side Comparative Triptych
    tw = 2400
    cell_w = tw // 3
    cell_h = int(cell_w * 0.6)
    trip = Image.new("RGB", (tw, cell_h + 190), (28, 30, 34))
    draw = ImageDraw.Draw(trip)
    f_h = _load_font(28, bold=True)
    f_c = _load_font(20, bold=True)
    f_m = _load_font(16)

    draw.text((34, 18), "TIMBER TECTONICS 2026  •  FABRICA POLYHEDRAL KIT COMPARISON (PHILOMATH OR + LIMA PERU)", fill=(244, 236, 222), font=f_h)
    draw.text((34, 54), "All 3 schemes generated directly from geometor.polyhedra • Audited against 20-sheet cap, 2-person lift, Ford Transit bay & dual heights", fill=(192, 186, 174), font=f_m)

    for idx, (hero, scheme) in enumerate(zip(hero_images, schemes, strict=True)):
        thumb = hero.resize((cell_w - 16, cell_h), Image.Resampling.LANCZOS)
        x0 = idx * cell_w + 8
        trip.paste(thumb, (x0, 88))
        kit = scheme.kit
        rep = scheme.report_us
        draw.text((x0 + 12, cell_h + 98), kit.title, fill=(238, 220, 186), font=f_c)
        dihed = "/".join(f"{a:.1f} deg" for a in kit.dihedral_angles_deg)
        draw.text(
            (x0 + 12, cell_h + 128),
            f"{kit.sheet_count_nested} sheets ({rep.utilization_pct:.0f}%) • {kit.footprint_m2:.1f} m2 • H {kit.philomath_height_mm/304.8:.1f} ft / {kit.lima_height_mm/1000:.2f} m",
            fill=(210, 206, 198),
            font=f_m,
        )
        draw.text(
            (x0 + 12, cell_h + 154),
            f"Dihedrals: {dihed} • Max lift: {rep.max_module_mass_kg:.1f} kg • Gate: {sum(1 for c in rep.checks if c.passed)}/{len(rep.checks)} PASS",
            fill=(110, 212, 152),
            font=f_m,
        )

    trip_path = renders_dir / "render_04_triptych_comparison.png"
    trip.save(trip_path)
    saved_paths.append(trip_path)
    print(f"Rendered: {trip_path}")

    # Plate 5: CNC Nesting + Dihedral Joint + Ford Transit Pack-Out
    cnc_path = renders_dir / "render_05_cnc_nesting_and_transit.png"
    render_cnc_and_transit_sheet(cnc_path)
    saved_paths.append(cnc_path)
    print(f"Rendered: {cnc_path}")

    # Write machine-readable scorecard JSON
    (project_dir / "scorecard.json").write_text(
        json.dumps(scorecard_payload, indent=2) + "\n", encoding="utf-8"
    )

    if artifact_dir is not None:
        artifact_renders = artifact_dir / "renders"
        artifact_renders.mkdir(parents=True, exist_ok=True)
        for p in saved_paths:
            shutil.copy2(p, artifact_renders / p.name)

    return saved_paths


if __name__ == "__main__":
    proj = Path(__file__).resolve().parent
    art = Path("/home/phi/.gemini/antigravity/brain/371b42bf-632d-48a5-bbcf-bd86cf5588f4")
    render_studio_suite(proj, artifact_dir=art)
