# Cross-Tool Modeling Methods, Section Rendering & IngeTrazo `v0.6.5.1` Capabilities

A visual and architectural comparison of four modeling and rendering pipelines driven from one **Foundation Geometry** and **Solid Material** specification in [`phiarchitect/fabrica`](../../README.rst):

- **IngeTrazo (`v0.6.5.1`)** — B-Rep-free push-pull face/hole modeling, `Capas 2.0` hatches, SSAO, sketch strokes, IFC 4.3 takeoff, and **Render Studio (`v0.30.2`)** (`Material.render` channels, Enscape-style AgX looks, clouds, and capped sections with cut-rim outlines).
- **FreeCAD (`1.1.3` / `phi-WORKS/maker`)** — `App::VarSet` parametrics, `Sketcher` constraints, OpenCASCADE B-Rep extrusions/booleans, and `.FCMat` cards.
- **Fabrica WebGL2 Section Explorer** — CPU-analytic triangle-plane section capping, flush screen-space heavy outer cut-line hierarchy (`4.5 px` at all zoom levels), live cut-area takeoff, and dual 2D-hatch / 3D-solid GLSL shaders.
- **Blender (`5.3.0 Beta` Cycles)** — `shader_clip` (camera-ray cut) vs. `boolean_solid` (`EXACT` Boolean slice) with 3D object-space procedural node graphs.

---

## 1. Modeling Methods Compared

Instead of embedding raw vertices inside generator scripts, all specimens in [`specimens.py`](specimens.py) build upward from four explicit layers defined in [`foundation.py`](../../src/phiarchitect/fabrica/foundation.py) and [`materials.py`](../../src/phiarchitect/fabrica/materials.py):

| Layer | Fabrica Foundation Spec | FreeCAD (`1.1.3`) | IngeTrazo (`v0.6.5.1`) | WebGL2 & Blender |
| :--- | :--- | :--- | :--- | :--- |
| **1. Datum & Grid** | `DatumGrid` (`X`, `Y`, `Z` axes) + `DatumPlane` (`XY`, `XZ`, `YZ`) | `Sketcher::SketchObject` placements on `XY`/`XZ`/`YZ` | `00_Foundation_Sketches` construction layer in SI metres | World Z-up metric coordinates (`1 BU = 1 m`) + grid overlay |
| **2. Parametrics** | `ParameterSet` (`ParameterSpec` in m) | `App::VarSet` (`Vars`) length & float properties (mm) | `group.ext["fabrica"]` + `group.ifc` BIM tags | `scene.json` parameters + per-solid `grainAxis` |
| **3. 2D Sketches** | `Sketch2D` (CCW outer loop + CW hole loops) | `Sketcher::SketchObject` closed line loops + inner holes | Native `Mesh.add_face(outer, holes)` caps | Ear-clipped caps + 3D `Sketch2D` wireframe overlay |
| **4. 3D Push-Pull** | `SolidOp` -> watertight compiler (`unpaired_edges == 0`) | `Part::Extrusion` (`Solid=True`, `Shape.isValid()`) | Watertight `Group` + `core.solids.solid_report()` gate | Watertight triangle meshes (`pos`, `nrm`, `edges`) |
| **5. Section Cut** | Plane `(normal, d)` presets | OpenCASCADE B-Rep `Shape.cut(box)` | `SectionPlane` (`fill={"pattern":"layers"}`) + Render Studio `clip_section` | WebGL2: CPU-analytic cap + flush screen-space cut line<br>Blender: `shader_clip` vs. `boolean_solid` |

### Foundation Geometry & Reconciled Quantities

![WebGL2 X-Ray Skeleton over Foundation Sketches](outputs/webgl/renders/webgl_junction_xray_foundation.png)

*WebGL2 `[4] X-Ray Skeleton` view of `tectonic_junction` exposing the green `Sketch2D` profiles (punched window walls, steel W-flange, post, `YZ` beam) and push-pull vectors inside the translucent solids.*

Across both specimens, every tool agrees to within **`0.04%`** volume delta ([`metrics_report.json`](outputs/metrics_report.json)):

- **Tectonic Junction (`14/14` watertight solids)**: Analytical `1.376231 m³` · IngeTrazo `1.376231 m³` · FreeCAD `1.376231 m³` · Blender `1.376231 m³` · Mass `2,123.27 kg` · Embodied Carbon `412.54 kgCO₂e` (`max_delta = 0.03263%`).
- **8×2 Calibration Coupons (`16/16` watertight solids)**: Analytical `0.062671 m³` · IngeTrazo `0.062672 m³` · FreeCAD `0.062671 m³` · Blender `0.062672 m³` · Mass `146.04 kg` · Embodied Carbon `134.94 kgCO₂e` (`max_delta = 0.00747%`).

---

## 2. IngeTrazo `v0.6.5.1` Snapshot Showcase (Viewport + Render Studio `v0.30.2`)

Using [`render_ingetrazo_snaps.py`](render_ingetrazo_snaps.py) (live OpenGL viewport) and [`render_ingetrazo_studio.py`](render_ingetrazo_studio.py) (`plugins/render_studio v0.30.2` driven with `Material.render` channels from `fabrica.materials`), IngeTrazo now produces both live technical drawings and studio PBR renders from the exact same `.igz` file:

| IngeTrazo OpenGL Viewport (SSAO + Shadows) | IngeTrazo Render Studio (`clear` Look + `edge_radius` Bevels + `window` Glass) |
| :---: | :---: |
| ![IngeTrazo OpenGL Iso](outputs/ingetrazo/renders/ingetrazo_junction_iso.png) | ![IngeTrazo Render Studio Clear Iso](outputs/ingetrazo/renders/ingetrazo_studio_clear_iso.png) |

| Render Studio `golden_hour` Section A-A (Capped Hatch + Cut-Rim Outline) | Render Studio `white_model` Architectural Maquette (Clear Glass Kept) |
| :---: | :---: |
| ![IngeTrazo Golden Hour Section AA](outputs/ingetrazo/renders/ingetrazo_studio_golden_section_aa.png) | ![IngeTrazo White Model Section AA](outputs/ingetrazo/renders/ingetrazo_studio_white_model.png) |

| Render Studio `clear` 8×2 Coupons (`brushed` Steel, `bump` Relief, `window` Refraction) | IngeTrazo OpenGL Section A-A (`Layer.hatch` + `section_cut_width = 5.0`) |
| :---: | :---: |
| ![IngeTrazo Render Studio Coupons](outputs/ingetrazo/renders/ingetrazo_studio_coupons.png) | ![IngeTrazo OpenGL Section AA](outputs/ingetrazo/renders/ingetrazo_junction_section_aa_layers.png) |

---

## 3. Cross-Tool Section Comparison (`Section A-A` & `material_coupons`)

### `Section A-A (X = 0.65 m)` Across IngeTrazo, FreeCAD, WebGL2, and Blender

| IngeTrazo `v0.6.5.1` (Hand-Drawn Sketch Style + Hatched Shadows) | FreeCAD `1.1.3` (True B-Rep Boolean Cut `section_AA`) |
| :---: | :---: |
| ![IngeTrazo Sketch Style](outputs/ingetrazo/renders/ingetrazo_junction_sketch_style.png) | ![FreeCAD Section AA](outputs/freecad/renders/tectonic_junction_section_AA.png) |

| WebGL2 Explorer (`[1] Drafting Hatch` + Solid `4.5 px` Outer Cut Line on Paper) | WebGL2 Explorer (Zoomed 2.5× Close-Up — Flush, Constant `4.5 px` Screen Width) |
| :---: | :---: |
| ![WebGL2 Drafting Hatch](outputs/webgl/renders/webgl_junction_drafting_hatch.png) | ![WebGL2 Zoom Check](outputs/webgl/renders/webgl_junction_zoom_check.png) |

| WebGL2 Explorer (`[2] 3D Material Cut` + Solid Crisp White Cut Line + Takeoff) | Blender Cycles `boolean_solid` (3D Aggregate, CLT Plies, End-Grain Rings) |
| :---: | :---: |
| ![WebGL2 3D Material Cut](outputs/webgl/renders/webgl_junction_3d_solid.png) | ![Blender Boolean Solid](outputs/blender/renders/tectonic_junction_boolean_solid_section_aa.png) |

### Why Solid Caps Matter: Blender `shader_clip` vs. `boolean_solid`

![Blender Shader Clip](outputs/blender/renders/tectonic_junction_shader_clip_section_aa.png)

*In `shader_clip` (above), `Is Camera Ray` clipping leaves the cut face open to dark interior backfaces (`sealed envelope`), hiding concrete aggregate, CLT plies, and Douglas Fir growth rings. In WebGL2's analytic cap, IngeTrazo's Render Studio `clip_section`, and Blender's `boolean_solid`, capping the cut face reveals internal solid structure and—with a heavy outer cut-line perimeter (`4.5 px` solid screen-space contour vs. `1.35 px` interior material seams)—reads immediately as an architectural detail drawing.*

### `8×2` Calibration Coupons (`Z = 0.09 m` / `90 mm`)

| IngeTrazo OpenGL (`Layer.hatch` + AO) | FreeCAD `1.1.3` (B-Rep `Z = 90 mm` Cut) | WebGL2 (`[2] 3D Material Cut` + Solid Cut Lines) |
| :---: | :---: | :---: |
| ![IngeTrazo Coupons](outputs/ingetrazo/renders/ingetrazo_coupons_section.png) | ![FreeCAD Coupons](outputs/freecad/renders/material_coupons_section_z90.png) | ![WebGL2 Coupons](outputs/webgl/renders/webgl_coupons_3d_cut.png) |

---

## 4. IngeTrazo `v0.6.5.1` Rendering Capabilities & Remaining Roadmap

### Implemented Now (`fabrica` -> IngeTrazo `v0.6.5.1`)
- **`Material.render` Channel Emission** ([`materials.py`](../../src/phiarchitect/fabrica/materials.py)): `to_ingetrazo_dict()` now outputs `edge_radius`, `bump`, `brushed`, `coat`, `thin`, `roughness`, `metallic`, and `ior` across `v0.6.5.1`'s expanded 18-finish palette (`brushed` steel, `window` thin glass, beveled edges).
- **Automated Render Studio Suite** ([`render_ingetrazo_studio.py`](render_ingetrazo_studio.py)): Drives `core.render_blender.write_job` + `plugins.render_studio.presets` (`clear`, `golden_hour`, `white_model`) + `plugins.render_studio.section` (`cap=True`, `outline_width=4.5`) cleanly in headless Cycles.

### Remaining Upstream Opportunities in `phi-WORKS/ingetrazo`
1. **Live OpenGL PBR Evaluation (`resources/shaders/basic.frag`)**: `Material.maps` (`normal`, `roughness`, `metallic`, `opacity`, `.pbr.json` Poly Haven / ambientCG discovery) and `Material.render` currently evaluate only in Blender/Render Studio; adding normal/roughness sampling and hemisphere IBL to `basic.frag` would narrow the live-viewport gap.
2. **3D Anisotropic Solid-Cut Shaders (`studio_scene.py` / `basic.frag`)**: Render Studio's `clip_section` currently caps cut faces with a single material/hatch/flat fill (`style`: `"material"|"flat"|"hatch"|"drawing"`). Forwarding per-solid `grain_axis` + `solid_shader_kind` would let Boolean section faces automatically expose end-grain growth rings vs. rip-grain and concrete aggregate.
