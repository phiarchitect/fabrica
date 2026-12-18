# IngeTrazo `0.6.5.1` — Local Runtime, Materials, Solid Sections & Extensions Reference

**Version:** `0.6.5.1` (`2026-12-10`, upstream `ingelibre/ingetrazo` @ `aa5370f1`)  
**Repository:** [phi-WORKS/ingetrazo](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo)  
**Canonical Entry:** `ingetrazo` ([~/.local/bin/ingetrazo](file:///home/phi/.local/bin/ingetrazo) → [ingetrazo](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/ingetrazo))  
**Desktop Launcher:** `IngeTrazo 0.6.5.1` ([~/.local/share/applications/ingetrazo.desktop](file:///home/phi/.local/share/applications/ingetrazo.desktop))

---

## 1. Environment & Build Summary

- **Python Runtime:** [phi-WORKS/ingetrazo/.venv](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv) (`Python 3.13.10` pinned via [.python-version](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/.python-version); Python 3.12+ is required for IngeTrazo's Rust topological & snap kernels to match CPython's compensated `sum()` bit-for-bit).
- **Core Packages:** `PySide6 6.11.3`, `numpy 2.5.5`, `openskp 1.8.0` (both `.skp` import and **File ▸ Export ▸ SKP 2017**), `ezdxf 1.4.5`, `manifold3d 3.5.5` (`<4`), `trimesh`, `shapely`, `pytest 9.1.1`, `ingetrazo-core 0.1.0`.
- **Engine:** **`Rust`** (`ingetrazo_core 0.1.0` compiled in release mode via `rustc 1.100.1` + `maturin 1.16.0`; instant Python fallback anytime via `INGETRAZO_RUST=0 ingetrazo` or uninstall via `~/.photon/init/ingetrazo.sh --rollback-rust`).
- **MCP AI Bridge:** [scripts/ingetrazo_mcp.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/scripts/ingetrazo_mcp.py) (documented in [docs/ai-bridge.md](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/docs/ai-bridge.md)).
- **Self-Check Command:** `ingetrazo --check` (verified `OK`, `engine : Rust`, `extensions : all load`).
- **Bootstrap & Update Scripts:** [~/.photon/init/rust.sh](file:///home/phi/.photon/init/rust.sh) + [~/.photon/init/ingetrazo.sh](file:///home/phi/.photon/init/ingetrazo.sh) (reproduces Python 3.13 `.venv`, `requirements.txt`, CLI wrapper, versioned `.desktop` entry, and `libxcb-cursor0` check; supports `--with-rust`, `--rollback-rust`, `--sync-launchers`, and `--link-fabrica`).

---

## 2. Materials, PBR Finishes & Render Studio (`0.6.5.1`)

Source modules: [core/materials.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/core/materials.py), [core/finish.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/core/finish.py), [core/material_maps.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/core/material_maps.py).

- **Named Material Registry (`scene.materials`):**
  - `Material(name, color, texture, opacity, finish, render, maps)` assigns durable identity instead of bare RGB floats.
  - Per-face `attrs["mat"] = name` travels alongside baked `attrs["color"]`, `attrs["texture"]`, and `attrs["opacity"]` across Push/Pull, plane rebuilds, `.skp` import/export, `.igz` save, and glTF/GLB export.
- **18 Built-In Render Finishes (`core.finish.GROUPS`):**
  - **General:** `matte`, `satin`, `gloss`, `varnished`, `glow`
  - **Metal:** `metal`, `brushed`, `mirror`, `metallic_paint`
  - **Glass & Water:** `glass`, `window`, `frosted`, `water`
  - **Fabrics & Plants:** `fabric`, `velvet`, `leather`, `curtain`, `leaves` *(Render Studio `0.30.2` also recognizes leaf/foliage names automatically as `Foliage`)*
- **PBR Maps & Overrides:** `Material.render` holds per-channel overrides (`roughness`, `emission`, `emission_k`, `coat`, `specular`, `edge_radius`, `sheen`, `translucency`, `brushed`, `thin`, `own_light`); `Material.maps` stores relief/bump, roughness, metallic, and cutout/opacity maps.
- **Portability:** Finishes travel in glTF/GLB both as standard glTF channels and as `extras["ingetrazo_finish"]`. Built-in **Render Studio `0.30.2`** is now the primary Blender renderer alongside `Quick Render`.

---

## 3. Solid Elements, Section Cuts & Native Hatching (`0.6.5.1`)

Reference docs: [docs/cut-and-hatches.md](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/docs/cut-and-hatches.md), [docs/hatches.md](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/docs/hatches.md), [core/hatches.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/core/hatches.py), [core/solids.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/core/solids.py).

- **Hermeticity Gate (`unpaired == 0`):** Every architectural/BIM group intended for volume takeoff or section cut fills must be strictly 2-manifold (`solid_report` / `audit_scene_solids`).
  - *Modeling gotcha:* Separate disjoint sub-boxes (such as window jambs, casing headers, trim, or mullions inside a single `Mesh`) by **`>= 3 mm` (`0.003 m`)** so `Mesh` vertex welding does not fuse touching faces into non-manifold internal edges.
- **Layer-Driven Section Fills & Pens (`Capas 2.0`):**
  - Each layer carries a **Cut pen** (e.g. structural walls `0.50–0.70 mm`, partitions `0.35 mm`, openings `0.25 mm`) and a native **Hatch** from **78 built-in patterns**:
    - General: `SOLID`, `DIAG`, `DIAG-DASH`, `DIAG-2`, `CROSS`, `GRID`, `DOTS`, `PLUS`, `HEX`
    - Masonry (`start_x`/`start_y` + real brick/joint sizes): `BRICK-AUTO` (auto bond by wall thickness), `BRICK`, `BRICK-EN`, `BRICK-FL`, `BLOCK`, `AAC`, `ASHLAR`, `STONE`, `RUBBLE`, `RAMMED`, `TILE`
    - Concrete & Ground: `CONC`, `CONC-R` (reinforced slabs/beams/columns), `CONC-LEAN`, `SAND`, `GRAVEL`, `EARTH`, `FILL`, `CLAY`, `ROCK`
    - Insulation & Finishes: `INSUL` & `INSUL-ZZ` (auto-fitted to cavity thickness), `INSUL-R` (rigid EPS/XPS/PIR), `WATERPROOF`, `PLASTER`, `ACOUSTIC`, `ROOF-TILE`
    - Wood (`cross_across_grain`): `WOOD`, `WOOD-GRAIN`, `WOOD-BOARDS`, `WOOD-END`, `WOOD-X` (cuts *across* studs/joists/beams automatically render an `X` cross; cuts *along* keep grain), `PLY`, `OSB`, `CLT`
    - `.pat` import/export is also supported for line patterns.
- **3D & Sheet Cuts:**
  - Enable **Show hatches in model cuts** (`Styles ▸ Edit ▸ Modeling settings ▸ Fill ▸ Layers' hatches`) to inspect real section hatches directly in the 3D viewport, or override per section plane (including **group-scoped section planes** inside components/groups!).
  - Live editable booleans (`tools/live_cut_tool.py`), US papers (`ANSI A–E`, `ARCH A–E`), imperial architectural/engineering scales (`1/16"`–`3" = 1'-0"`), and DXF export separating `<layer>-CORTE`, `<layer>-TRAMA`, and `<layer>-FONDO`.

---

## 4. BIM & IFC Upgrades (`0.6.4.1`–`0.6.5.1`)

Source: [core/bim.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/core/bim.py), [core/takeoff.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/core/takeoff.py).

- **+39 IFC4 Classes:** Expanded coverage for building elements, slabs, roofs, plumbing, electrical/MEP (`IfcLightFixture`, `IfcOutlet`, `IfcDistributionBoard`, etc.), with custom proxy names preserved.
- **Element Status (`Pset_<Class>Common.Status`):** Supports `NEW`, `EXISTING`, `DEMOLISH`, `TEMPORARY`, `OTHER`, `NOTKNOWN`, `UNSET`.
- **Reliable BIM Takeoff:** Walls measure by true side plane or curved/L axis (not naive max-face area), slabs measure whole even when split by lines, CSV/IFC/JSON (`get_takeoff`) report both gross and net area, and invalid shapes flag `—` instead of silent bad numbers.

---

## 5. Extension API 2 (`views/extension_api.py` & `fabrica` Plugins)

Reference: [views/extension_api.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/views/extension_api.py), [docs/plugins.md](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/docs/plugins.md), [phiarchitect/fabrica/extensions/](file:///home/phi/PROJECTS/phiarchitect/fabrica/extensions).

- **Installed User Plugins (`~/.local/share/ingetrazo/plugins/`):** Symlinked to `fabrica_site.py` and `fabrica_trees.py`.
- **Core Capabilities (`API_VERSION = 2`):**
  - `app.document_data()` / `app.set_document_data()` — JSON-safe per-plugin `.igz` state with 1-step undo.
  - `group.ext[key]` + `app.add_outliner_kind()` — parametric metadata surviving copy/save/retag independently of `group.ifc`.
  - `core/scene_extras.py` — per-scene plugin state stored in `.igz`.
  - `app.register_resource_type()` + `.iglib` export/import bundles (`core/resource_bundle.py`).
  - `app.add_panel()`, `app.add_overlay()`, `app.add_pickable()`, `app.add_snap_provider()`, `app.add_sheet_annotations(fn)`.
- **Important Contract Note for `fabrica` Extensions (`0.6.5.1`):**
  - `app.add_sheet_annotations(fn)` expects `fn(scene, sheet)` to return a **`list[dict]`** with `0..255` RGB tuples (`[{"line": [...], "width_mm": 0.25, "color": (r, g, b)}, {"text": "...", "at": p, "priority": 2}]`) — see [tests/test_sheet_extension_annotations.py](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/tests/test_sheet_extension_annotations.py). (`fabrica_site.py` and `fabrica_trees.py` currently return a legacy `{"polylines": ..., "texts": ...}` dict with `0..1` floats and should be updated to list-of-dicts.)
