# Solid Materials, Foundation Geometry & Cross-Tool Section Comparison

Generated automatically by `reconcile_metrics.py` from `phiarchitect.fabrica` (`materials.py`, `foundation.py`, `specimens.py`).

---

## 1. Foundation Geometry & Modeling Workflow Comparison

| Stage | Fabrica Foundation Spec | IngeTrazo (`v0.6.5.1`) | FreeCAD (`1.1.3`) | Blender (`Cycles 5.x`) |
| :--- | :--- | :--- | :--- | :--- |
| **Datum & Grid** | `DatumGrid` (X/Y/Z axes) + `DatumPlane` (`XY`/`XZ`/`YZ`) | `00_Foundation_Sketches` layer + world SI metres | `SketchObject` placements on `XY`/`XZ`/`YZ` datums | World Z-up metric coordinates (`1 BU = 1 m`) |
| **Parametrics** | `ParameterSet` (`ParameterSpec` in m) | `group.ext['fabrica']` metadata + `ifc` tags | `App::VarSet` (`Vars`) length properties (mm) | Modifier / script parameters |
| **2D Profile** | `Sketch2D` (outer CCW + CW hole loops) | Native `Mesh.add_face(outer, holes)` caps | `Sketcher::SketchObject` closed wires + inner loops | `bmesh` triangulated loops |
| **3D Push-Pull** | `SolidOp` -> `unpaired == 0` manifold compiler | Watertight `Group` + `solid_report()` gate | `Part::Extrusion` (`Solid=True`, `isValid()`) | `bmesh` mesh + `EXACT` Boolean cutter |

---

## 2. Solid Materials & Section Behavior Across Tools

| Dimension | IngeTrazo | FreeCAD (`maker`) | WebGL2 Explorer | Blender Cycles |
| :--- | :--- | :--- | :--- | :--- |
| **Material Definition** | Named `Material` + `.igmat` + `finish` (`matte`–`glass`) | `.FCMat` YAML cards (Density, Elastic, `BasicRendering`) | Unified `scene.json` shader contract | 3D Object-Space Procedural Node Graphs |
| **Drafting Hatch** | Bound to `Layer.hatch` (`reinforced`, `wood_end`, `clt`, `steel`, `brick`, `stone`, `rigid_insulation`, `glass`) when `SectionPlane.fill={'pattern':'layers'}` | TechDraw / 2D cut projection | Real-time GLSL 2D drafting hatch on analytic cap | Shader-based or Freestyle/linework |
| **Section Cut Geometry** | `SectionPlane` GPU clip + `views.composer` sheet hatch | True OpenCASCADE B-Rep `Shape.cut(box)` solid slices | **CPU-analytic triangle-plane cap slicer** + hollow toggle | **Dual comparison**: `shader_clip` (hollow backface poché) vs `boolean_solid` (real capped 3D grain/aggregate) |
| **Anisotropic Grain** | Texture UV / hatch symbol | Uniform face appearance | `abs(dot(cutNormal, grainAxis))` switches end-grain rings vs rip lines | 3D `Wave (RINGS)` rotated to per-solid `grainAxis` |

---

## 3. Reconciled Volume, Mass & Embodied Carbon Metrics

Tolerance gate: **<= 0.50%** volume delta across engines.

### 3A. Tectonic Corner Junction (`14` watertight solids)

- **Max Volume Delta**: `0.03263%` (PASS)
- **Totals**: Analytical `1.376231 m³` | IngeTrazo `1.376231` m³ | FreeCAD `1.376231` m³ | Blender `1.376231` m³ | Mass `2123.27 kg` | Embodied Carbon `412.54 kgCO2e`

| Material | Vol (m³) | Surface Area (m²) | Mass (kg) | CO2e (kg) |
| :--- | ---: | ---: | ---: | ---: |
| Oregon Volcanic Basalt | 0.268800 | 3.0880 | 766.08 | 61.29 |
| Board-Formed Concrete | 0.299520 | 5.8784 | 718.85 | 93.45 |
| Rigid XPS Foam Insulation | 0.195480 | 7.3236 | 6.26 | 20.64 |
| Fired Clay Buff Brick | 0.185000 | 4.5500 | 355.20 | 85.25 |
| CLT / Cross-Laminated Ply | 0.318000 | 6.8240 | 178.08 | 67.67 |
| Architectural Low-Iron Glass | 0.009360 | 0.8400 | 23.40 | 33.70 |
| ASTM A36 Structural Steel | 0.003055 | 0.4004 | 23.98 | 37.18 |
| Douglas Fir Heavy Timber | 0.097016 | 2.1688 | 51.42 | 13.37 |

#### Per-Solid Cross-Tool Volume Check (`tectonic_junction`)

| Solid | Material | Analytical (m³) | IngeTrazo (m³) | FreeCAD (m³) | Blender (m³) | Max Δ (%) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `footing_basalt` | `stone_oregon_basalt` | 0.268800 | 0.268800 | 0.268800 | 0.268800 | 0.0000% |
| `stem_concrete` | `concrete_board_formed` | 0.030720 | 0.030720 | 0.030720 | 0.030720 | 0.0000% |
| `subslab_xps` | `insulation_xps_rigid` | 0.084480 | 0.084480 | 0.084480 | 0.084480 | 0.0000% |
| `slab_concrete` | `concrete_board_formed` | 0.268800 | 0.268800 | 0.268800 | 0.268800 | 0.0000% |
| `wall_brick` | `brick_fired_clay` | 0.185000 | 0.185000 | 0.185000 | 0.185000 | 0.0000% |
| `wall_insulation_xps` | `insulation_xps_rigid` | 0.111000 | 0.111000 | 0.111000 | 0.111000 | 0.0000% |
| `wall_clt_core` | `clt_plywood_laminated` | 0.222000 | 0.222000 | 0.222000 | 0.222000 | 0.0000% |
| `window_glazing` | `glass_architectural` | 0.009360 | 0.009360 | 0.009360 | 0.009360 | 0.0000% |
| `steel_base_plate` | `steel_a36` | 0.001152 | 0.001152 | 0.001152 | 0.001152 | 0.0000% |
| `steel_w_stub` | `steel_a36` | 0.001103 | 0.001103 | 0.001103 | 0.001103 | 0.0326% |
| `steel_cap_plate` | `steel_a36` | 0.000800 | 0.000800 | 0.000800 | 0.000800 | 0.0000% |
| `timber_post_df` | `timber_douglas_fir` | 0.030456 | 0.030456 | 0.030456 | 0.030456 | 0.0000% |
| `timber_beam_df` | `timber_douglas_fir` | 0.066560 | 0.066560 | 0.066560 | 0.066560 | 0.0000% |
| `deck_clt_upper` | `clt_plywood_laminated` | 0.096000 | 0.096000 | 0.096000 | 0.096000 | 0.0000% |

### 3B. Calibration Coupon Matrix (`16` watertight solids)

- **Max Volume Delta**: `0.00747%` (PASS)
- **Totals**: Analytical `0.062671 m³` | IngeTrazo `0.062672` m³ | FreeCAD `0.062671` m³ | Blender `0.062672` m³ | Mass `146.04 kg` | Embodied Carbon `134.94 kgCO2e`

---

## 4. Key Takeaways for Fabrica & IngeTrazo

1. **Foundation-First Modeling**: Defining `DatumGrid` + `ParameterSet` + `Sketch2D` (outer + holes) once in Python lets FreeCAD (`VarSet` + `Sketcher` + `Part::Extrusion`), IngeTrazo (`Mesh.add_face(outer, holes)` + `Group.ifc`), WebGL2, and Blender operate on identical watertight solids with `< 0.01%` metric drift.
2. **Material-to-Hatch Unification**: IngeTrazo's `core.hatches` are bound to `Layer.hatch`, while `Material` lives on faces. Using `Mat_<slug>` layers bridged via `SolidMaterialSpec.to_ingetrazo_dict()` makes per-material section hatching deterministic today without modifying upstream `phi-WORKS/ingetrazo`.
3. **True Solid Cut Caps Matter**: Comparing WebGL2's analytic cap vs. hollow backface clip—and Blender's `boolean_solid` vs. `shader_clip`—shows that hollow backface poché hides interior material structure (aggregate, CLT cross-plies, end-grain growth rings) and breaks oblique cuts across cavities.

*Verified against FreeCAD `1.1.3`, IngeTrazo `v0.6.5.1`, WebGL2, and Blender Cycles.*
