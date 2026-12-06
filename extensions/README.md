# Fabrica Extensions for IngeTrazo (`v0.6.4+` · Extension API 2)

Pure-Python **IngeTrazo Extension API 2 (`setup(app)`)** plugins gathered inside `phiarchitect/fabrica/extensions/`:

- **`fabrica_trees.py`** — Hybrid `C + B + D` Pacific Northwest Botanical Kit (Coastal Oregon & Willamette Valley species, `group.ext["fabrica_trees"]` persistence, click/coordinate planting on `scene.terrain`, LiDAR CHM JSON batch import, viewport felling/lean arrow overlays, and Sheet Composer vector canopy annotations).
- **`fabrica_site.py`** — 8-Activity `Capas 2.0` Layer Scaffolder (aligned to Yeomans Scale, Brand 6S, UniFormat, and IFC4.3), site catalog JSON importer (parcels, de-canopied pitched buildings, yurts), automated `unpaired == 0` solid gate, and live stewardship takeoffs.

## How to Use in IngeTrazo

1. **Recommended (Local Extension Catalog Source)**:
   - Open IngeTrazo → **Extensions ▸ Manage extensions…** → **Sources** → add `/home/phi/PROJECTS/phiarchitect/fabrica/extensions` as a local folder source, then enable `fabrica_trees` and `fabrica_site`.
2. **Or Symlink Directly into User Plugins**:
   ```bash
   mkdir -p ~/.local/share/ingetrazo/plugins
   ln -sf /home/phi/PROJECTS/phiarchitect/fabrica/extensions/fabrica_trees.py ~/.local/share/ingetrazo/plugins/
   ln -sf /home/phi/PROJECTS/phiarchitect/fabrica/extensions/fabrica_site.py ~/.local/share/ingetrazo/plugins/
   ```
3. **Personal Component Library (`My Library`)**:
   - Point IngeTrazo's **Components ▸ My Library** (or `$INGETRAZO_USER_LIBRARY`) to `/home/phi/PROJECTS/phiarchitect/fabrica/library` for instant drag-and-drop Coastal Oregon trees, Willamette Valley trees, `yurt_30ft.igz`, and `garden_shed_8x10.igz`.
