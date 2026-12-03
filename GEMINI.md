# phi ARCHITECT • `fabrica` (`phiarchitect/fabrica`)

**Instrumental Anchor** for grounded AI-augmented architectural practice — capturing repeatable processes, lessons learned, buildable craft vocabulary, and **Engelbart's Augmented Architect Workshop** integrated into today's standard construction trades, building codes, materials, **IngeTrazo** BIM/IFC modeling, and **FreeCAD / `phi-WORKS/maker`** fabrication.

---

## 1. Repository Identity & Twin-Anchor Role

- **Organization**: `phiarchitect` (`phi ARCHITECT`)
- **Package**: `phiarchitect.fabrica` (`src/phiarchitect/fabrica/`)
- **Anchor Role**: **Instrumental Anchor** — distills concrete workflows, verification gates, anti-patterns, and practical terminology from every design and analysis project (`mountangel`, `GOR-9`, `maker`, and new commissions) so our buildable practice compounds over time (Engelbart C-Activity `[3b10u]`).
- **Theoretical Anchor Sibling**: [`phiarchitect/holonica`](file:///home/phi/PROJECTS/phiarchitect/holonica/GEMINI.md) — experimental, speculative living architecture ("bodies living in bodies"), systems theory, and evolving theoretical vocabulary.
- **Scope Boundary**: `fabrica` is deliberately **not** tied to an organic or biomimetic metaphor. It focuses on real-world buildability, standard trade divisions, building codes, deterministic IFC/quantity takeoffs, and conventional craft. Mature ideas proven in `holonica` graduate into `fabrica` once they map cleanly to buildable assemblies and standards.

---

## 2. Key Modules & Paths

- `src/phiarchitect/fabrica/vocabulary.py` — Grounded domain types (`TradeDivision`, `ToolchainTarget`, `DesignRequirement`, `AssemblySpec`, `ProjectBrief`).
- `src/phiarchitect/fabrica/atelier.py` — Canonical Augmented Architect Workshop roles (`ATELIER_ROLES`: `arch-survey`, `arch-model`, `arch-code`, `arch-render`, `arch-docent`) linked to Engelbart's 1962 *Augmenting Human Intellect* loci (`[1a12]`–`[1a18]`, `[3b10t]`).
- `src/phiarchitect/fabrica/lessons.py` — Queryable instrumental lessons ledger (`LESSONS_LEDGER`, `ProcessLesson`) capturing durable workflows and terms from real projects.
- `src/phiarchitect/fabrica/app.py` — `fabrica` CLI (`summary`, `roles`, `trades`, `lessons`, `--json`).
- `docsrc/` — Sphinx Foundation documentation site, workshop charter (`docsrc/workshop/`), processes & lessons learned (`docsrc/lessons/`), glossary, demos, and project log.
- `demos/demo.py` — Sample hillside studio `ProjectBrief` bridging Engelbart `[1a12]`–`[1a16]` to IngeTrazo BIM and FreeCAD Maker assemblies.

---

## 3. Architectural & Engineering Guardrails

1. **Python 3.13 & Clean Standards**:
   - Every Python module begins with a module docstring followed immediately by `from __future__ import annotations`, built-in generic types, Google-style docstrings, and an explicit `__all__`.
2. **Buildable Craft & Tool Integration**:
   - Keep `fabrica` anchored to real trades, code citations, IFC classes, and reproducible verification gates (`unpaired == 0` 2-manifold solids, heliodon glare checks, deterministic quantity takeoffs).
   - Integrate with [`phi-WORKS/ingetrazo`](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/README.md) and [`phi-WORKS/maker`](file:///home/phi/PROJECTS/phi-WORKS/maker/GEMINI.md) without modifying upstream tool repos unless explicitly requested.
3. **Strict Write Boundary**:
   - Do not modify `photon-platform/publish`, `photon-platform/clerk`, `phi-WORKS/ingetrazo`, `phi-WORKS/maker`, or sibling `phiarchitect/holonica` unless explicitly requested.

---

## 4. Verification Commands (Offline Sandbox Safe)

```bash
PYTHONPATH=src pytest tests
ruff check src tests demos
publish build --repo /home/phi/PROJECTS/phiarchitect/fabrica --jobs 4 --json
```
