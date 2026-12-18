# Fabrica Wood Material & Cross-Platform Rendering Report

A comparative study of **five calibrated wood materials**—structural Pacific Northwest timber, laminated CLT, and three Da Vinci / Pacioli workshop hardwoods—across **IngeTrazo (`v0.6.5.1`)**, **IngeTrazo Render Studio (`v0.30.2`)**, **FreeCAD (`1.1.3`)**, **Interactive WebGL2**, and **Blender (`5.3.0` Cycles)**.

Every render plate in this report comes from one shared parametric specimen (`wood_samples`, **10/10 watertight solids**, `0.035315–0.035316 m³`, `24.01 kg`, `7.1 kgCO₂e`) defined in `projects/material-sections/specimens.py`, using `src/phiarchitect/fabrica/materials.py` and `src/phiarchitect/fabrica/blender_materials.py`.

---

## 1. The Five Calibrated Wood Materials

| Slug | Name | Density (`kg/m³`) | E (`MPa`) | Carbon (`kgCO₂e/kg`) | Finish / Roughness / Coat | Hatch | `grain_scale` / `pore_scale` | End-Grain Scale / Roughness |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- | :--- | :--- |
| `timber_douglas_fir` | Douglas Fir Heavy Timber | 530 | 12,400 | 0.26 | `satin` · `0.44` · coat `0.06` | `wood_end` | `1.15` / `110` | `5.2` / `0.58` |
| `clt_plywood_laminated` | CLT / Cross-Laminated Ply | 560 | 9,500 | 0.38 | `satin` · `0.52` · coat `0.00` | `clt` | `19 mm` alternating plies | Banded `SAW` + fiber noise |
| `wood_boxwood_oiled` | Oiled European Boxwood *(Pacioli)* | 950 | 13,800 | 0.30 | `varnished` · `0.36` · coat `0.06` | `wood_end` | `1.60` / `160` | `12.0` / `0.58` |
| `wood_walnut_oiled` | Oiled Black Walnut *(Pacioli)* | 640 | 11,600 | 0.28 | `satin` · `0.54` · coat `0.04` | `wood_end` | `1.50` / `150` | `11.0` / `0.60` |
| `wood_beech_steamed` | Steamed European Beech *(Pacioli)* | 720 | 14,300 | 0.27 | `satin` · `0.46` · coat `0.03` | `wood_end` | `4.20` / `260` | `22.0` / `0.58` |

Single-source material artifacts generated in `projects/material-sections/materials/`:
- **IngeTrazo `.igmat`**: `fabrica_architectural_solids.igmat` + `fabrica_fine_woods.igmat`
- **FreeCAD `.FCMat`**: `timber_douglas_fir.FCMat`, `clt_plywood_laminated.FCMat`, `wood_boxwood_oiled.FCMat`, `wood_walnut_oiled.FCMat`, `wood_beech_steamed.FCMat`

---

## 2. Anatomy of Solid Wood in 3D & Section

A believable architectural wood shader must resolve three physical regimes simultaneously from a single `grain_axis`:

1. **Longitudinal Grain** (`abs(dot(normal, grain_axis)) ≈ 0`) — `SAW`-profile growth bands + narrow stretched longitudinal pores + satin/linseed coat (`0.03–0.06`).
2. **Transverse End-Grain (`Y=0.14`)** (`abs(dot(normal, grain_axis)) → 1`) — off-center concentric annual growth rings with darker oil absorption (`end_grain_dark_rgb` / `end_grain_light_rgb`), higher diffuse roughness (`0.58–0.60`), and stronger open-pore bump (`0.20–0.24`).
3. **45° Oblique Miter & Laminated CLT (`oblique_45`)** — diagonal section cuts stretch circular growth rings into true ellipses and reveal crossed veneer laminations across adjacent CLT plies.

Three implementation lessons resolved during verification:
- **Per-Piece Centroid Origin (`obj.location = centroid`)**: Anchors the pith inside each individual block instead of world origin `(0, 0, 0)`.
- **Pure Rotation `align_map` Before Scaling**: Prevents Blender `POINT`-mode non-uniform scaling from shearing growth rings across rotated beams/posts.
- **Smooth `abs(dot(object_normal, grain_axis))` Mask (`[0.55, 0.85]`)**: Automatically transitions beveled corners and Boolean slice planes between long-grain and concentric end-grain rings with zero UV seams.

---

## 3. Promoted Plates Across All Five Engines

- **Blender `5.3.0` Cycles — Transverse End-Grain (`Y=0.14`)**: `docsrc/_static/wood-samples/wood_samples_boolean_solid_transverse_y.png`
- **Blender `5.3.0` Cycles — Oblique Miter (`45°`)**: `docsrc/_static/wood-samples/wood_samples_boolean_solid_oblique_45.png`
- **IngeTrazo `v0.6.5.1` OpenGL Viewport**: `docsrc/_static/wood-samples/wood_samples_ingetrazo_opengl.png`
- **IngeTrazo Render Studio `v0.30.2` Cycles**: `docsrc/_static/wood-samples/wood_samples_ingetrazo_studio.png`
- **FreeCAD `1.1.3` OpenCASCADE B-Rep (`Y=140 mm`)**: `docsrc/_static/wood-samples/wood_samples_freecad_section.png`
- **WebGL2 Section Explorer — `[2] 3D Material Cut`**: `docsrc/_static/wood-samples/wood_samples_webgl_3d_cut.png`
- **WebGL2 Section Explorer — `[1] Drafting Hatch`**: `docsrc/_static/wood-samples/wood_samples_webgl_drafting_hatch.png`

---

## 4. Cross-Platform Rendering Comparison & Recommendations

| Platform | Wood Surface Strategy | Wood Section Strategy | End-Grain / Orientation Awareness | Ideal Role |
| :--- | :--- | :--- | :--- | :--- |
| **IngeTrazo OpenGL (`0.6.5.1`)** | Flat diffuse + SSAO + shadows | Vector `Layer.hatch` (`wood_end`, `clt`) + `5 px` cut ink | Layer hatch choice (`WOOD-GRAIN` vs `WOOD-END`) | **Stage 1 Early Inspection** (datums, hatches, BIM) |
| **IngeTrazo Render Studio (`0.30.2`)** | `finish` (`varnished`/`satin`), `Material.render`, `.pbr.json` UV maps | Cap styles (`flat`, `hatch`, `material`) + `croquis_engine` | Smooth surface coat/roughness; flat un-grained cut cap without UV maps | **Lane A Cloud Stills** (architectural daylight/sketch decks) |
| **FreeCAD (`1.1.3`)** | `.FCMat` `BasicRendering` | Exact B-Rep Boolean `Shape.cut` | Physical properties only; uniform face color | **Stage 2 Fabrication** (STEP, joinery, mass/CoG) |
| **WebGL2 GLSL** | Directional/hemisphere lighting + creases | Analytic cap + GLSL hatch or 3D GLSL grain + `4.5 px` cut ribbon | Analytic `abs(dot(cutNormal, grainAxis))` | **Interactive Inspection** (live slider + `cm²` takeoff) |
| **Blender Cycles (`blender_materials.py`)** | Pacioli `Wave (BANDS)` + stretched `Noise` pores + coat & bump | `EXACT` Boolean slice + 3D volumetric `Wave (RINGS)` | Continuous volumetric `abs(dot(object_normal, grain_axis))` | **Lane B Cloud Hero & QHD Sweeps** |

### Recommended Next Steps
1. Pass each solid's local bounding-box center into WebGL2's GLSL shader so multi-piece timber benches center pith rings inside every solid individually (matching Blender's `obj.location = centroid` behavior).
2. Bake seamless 1024×1024 PBR texture sets (`color`, `normal`, `roughness`, `.pbr.json`) from `build_pacioli_wood_shader()` if richer exterior UV wood grain is desired inside IngeTrazo Render Studio Lane A without touching upstream `phi-WORKS/ingetrazo`.
3. Expand `FINE_WOOD_MATERIALS` with Pacific Northwest exterior/architectural species such as `wood_western_red_cedar` and `wood_oregon_white_oak`.
