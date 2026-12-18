"""Canonical solid architectural material definitions for ``phiarchitect.fabrica``.

Unifies physical properties (density, elasticity, thermal conductivity, embodied carbon),
surface PBR appearance (IngeTrazo ``Material``/``finish``, FreeCAD ``.FCMat``, glTF/WebGL2),
and section appearance (IngeTrazo drafting hatch patterns, cut poché colors, and 3D solid
procedural shader descriptors) into a single pure-Python specification.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from .vocabulary import TradeDivision

__all__ = [
    "ALL_MATERIALS",
    "CORE_ARCHITECTURAL_MATERIALS",
    "FINE_WOOD_MATERIALS",
    "INGETRAZO_VALID_FINISHES",
    "SOLID_SHADER_KINDS",
    "PhysicalProperties",
    "SectionAppearance",
    "SolidMaterialSpec",
    "SurfaceAppearance",
    "WoodGrainRecipe",
    "get_material",
    "to_fcmat_yaml",
    "to_ingetrazo_dict",
    "to_shader_dict",
]

INGETRAZO_VALID_FINISHES: tuple[str, ...] = (
    "matte",
    "satin",
    "gloss",
    "varnished",
    "glow",
    "metal",
    "brushed",
    "mirror",
    "metallic_paint",
    "glass",
    "window",
    "frosted",
    "water",
    "fabric",
    "velvet",
    "leather",
    "curtain",
    "leaves",
)

SOLID_SHADER_KINDS: tuple[str, ...] = (
    "concrete_aggregate",
    "timber_grain",
    "laminated_ply",
    "machined_metal",
    "fired_masonry",
    "volcanic_stone",
    "rigid_foam",
    "architectural_glass",
)


@dataclass(frozen=True, slots=True)
class PhysicalProperties:
    """Physical and environmental properties of a solid building material.

    Attributes:
        density_kg_m3: Bulk mass density in kg/m^3.
        youngs_modulus_mpa: Elastic modulus in MPa, or ``None`` if non-structural/unspecified.
        poisson_ratio: Poisson's ratio, or ``None`` if unspecified.
        thermal_conductivity_w_mk: Thermal conductivity in W/(m*K).
        embodied_carbon_kgco2_kg: Cradle-to-gate embodied carbon factor in kg CO2e / kg.
    """

    density_kg_m3: float
    youngs_modulus_mpa: float | None
    poisson_ratio: float | None
    thermal_conductivity_w_mk: float
    embodied_carbon_kgco2_kg: float

    def to_dict(self) -> dict[str, object]:
        """Serialize physical properties to a JSON-safe dictionary."""
        return {
            "density_kg_m3": self.density_kg_m3,
            "youngs_modulus_mpa": self.youngs_modulus_mpa,
            "poisson_ratio": self.poisson_ratio,
            "thermal_conductivity_w_mk": self.thermal_conductivity_w_mk,
            "embodied_carbon_kgco2_kg": self.embodied_carbon_kgco2_kg,
        }


@dataclass(frozen=True, slots=True)
class SurfaceAppearance:
    """Exterior surface PBR and rendering appearance of a material.

    Attributes:
        base_color: Linear/sRGB-normalized diffuse RGB triple in ``0..1``.
        roughness: Surface roughness in ``0..1``.
        metallic: Metalness factor in ``0..1``.
        opacity: Opacity in ``0..1`` (``1.0`` = opaque).
        ior: Index of refraction.
        ingetrazo_finish: IngeTrazo finish key (``core.finish.FINISHES``).
        fcmat_shininess: FreeCAD ``BasicRendering.Shininess`` factor in ``0..1``.
        edge_radius_m: Cycles bevel radius in metres (``0..0.05``) for edge highlights.
        bump: Surface micro-relief strength in ``0..1``.
        brushed: Anisotropic brushed metal strength in ``0..1``.
        coat: Clearcoat varnish weight in ``0..1``.
        thin: Thin-sheet glazing mode (lets direct sun pass without thick refraction).
    """

    base_color: tuple[float, float, float]
    roughness: float
    metallic: float
    opacity: float = 1.0
    ior: float = 1.5
    ingetrazo_finish: str = "matte"
    fcmat_shininess: float = 0.2
    edge_radius_m: float = 0.0
    bump: float = 0.0
    brushed: float = 0.0
    coat: float = 0.0
    thin: bool = False

    def to_dict(self) -> dict[str, object]:
        """Serialize surface appearance to a JSON-safe dictionary."""
        return {
            "base_color": list(self.base_color),
            "roughness": self.roughness,
            "metallic": self.metallic,
            "opacity": self.opacity,
            "ior": self.ior,
            "ingetrazo_finish": self.ingetrazo_finish,
            "fcmat_shininess": self.fcmat_shininess,
            "edge_radius_m": self.edge_radius_m,
            "bump": self.bump,
            "brushed": self.brushed,
            "coat": self.coat,
            "thin": self.thin,
        }


@dataclass(frozen=True, slots=True)
class WoodGrainRecipe:
    """Calibrated procedural woodgrain & end-grain ring parameters (graduated from Pacioli).

    Attributes:
        light_rgb: Earlywood / springwood highlight RGB triple in ``0..1``.
        dark_rgb: Latewood / figure band RGB triple in ``0..1``.
        wave_scale: Longitudinal ``Wave (BANDS)`` growth-band frequency multiplier.
        grain_scale: Overall grain scaling multiplier along and across the timber axis.
        pore_scale: Longitudinal fine pore ``Noise`` frequency.
        bump_strength: Surface pore micro-bump strength on long-grain faces.
        bump_distance_m: Bump displacement distance in metres.
        ring_sharpness: Sharpness weighting between annual rings and fine fibers.
        end_grain_light_rgb: End-grain light ring RGB triple (defaults to darkened ``light_rgb``).
        end_grain_dark_rgb: End-grain dark ring RGB triple (defaults to darkened ``dark_rgb``).
        end_grain_roughness: Base roughness on cross-cut / miter end-grain faces.
        end_grain_coat: Clearcoat weight on porous end-grain faces.
        end_grain_wave_scale: Concentric ``Wave (RINGS)`` scale on end-grain sections.
        end_grain_pore_scale: Cross-cut open-pore ``Noise`` scale.
        end_grain_bump_strength: End-grain micro-relief bump strength.
    """

    light_rgb: tuple[float, float, float]
    dark_rgb: tuple[float, float, float]
    wave_scale: float = 6.5
    grain_scale: float = 1.6
    pore_scale: float = 160.0
    bump_strength: float = 0.14
    bump_distance_m: float = 0.00025
    ring_sharpness: float = 0.72
    end_grain_light_rgb: tuple[float, float, float] | None = None
    end_grain_dark_rgb: tuple[float, float, float] | None = None
    end_grain_roughness: float = 0.58
    end_grain_coat: float = 0.02
    end_grain_wave_scale: float = 12.0
    end_grain_pore_scale: float = 240.0
    end_grain_bump_strength: float = 0.22

    def to_dict(self) -> dict[str, object]:
        """Serialize the woodgrain recipe to a JSON-safe dictionary."""
        return {
            "light_rgb": list(self.light_rgb),
            "dark_rgb": list(self.dark_rgb),
            "wave_scale": self.wave_scale,
            "grain_scale": self.grain_scale,
            "pore_scale": self.pore_scale,
            "bump_strength": self.bump_strength,
            "bump_distance_m": self.bump_distance_m,
            "ring_sharpness": self.ring_sharpness,
            "end_grain_light_rgb": (
                list(self.end_grain_light_rgb)
                if self.end_grain_light_rgb is not None
                else [round(c * 0.70, 4) for c in self.light_rgb]
            ),
            "end_grain_dark_rgb": (
                list(self.end_grain_dark_rgb)
                if self.end_grain_dark_rgb is not None
                else [round(c * 0.65, 4) for c in self.dark_rgb]
            ),
            "end_grain_roughness": self.end_grain_roughness,
            "end_grain_coat": self.end_grain_coat,
            "end_grain_wave_scale": self.end_grain_wave_scale,
            "end_grain_pore_scale": self.end_grain_pore_scale,
            "end_grain_bump_strength": self.end_grain_bump_strength,
        }


@dataclass(frozen=True, slots=True)
class SectionAppearance:
    """Section-cut drafting and 3D solid-interior appearance of a material.

    Attributes:
        ingetrazo_hatch: Key in IngeTrazo ``core/hatches.py`` (``HATCH_ORDER``).
        cut_color: Base cut-face background color in ``0..1`` RGB.
        hatch_ink_color: Line/stipple ink color for drafting hatches in ``0..1`` RGB.
        solid_shader_kind: Procedural 3D solid shader identifier shared by WebGL2 and Blender.
        grain_axis: Unit vector indicating default primary anisotropic grain/extrusion axis.
        ply_thickness_m: Laminate ply thickness in metres (``0.0`` when isotropic/non-layered).
        scale_m: Characteristic pattern repeat scale in metres.
        wood_grain: Optional calibrated procedural grain and end-grain ring recipe.
    """

    ingetrazo_hatch: str
    cut_color: tuple[float, float, float]
    hatch_ink_color: tuple[float, float, float]
    solid_shader_kind: str
    grain_axis: tuple[float, float, float] = (0.0, 0.0, 1.0)
    ply_thickness_m: float = 0.0
    scale_m: float = 0.05
    wood_grain: WoodGrainRecipe | None = None

    def to_dict(self) -> dict[str, object]:
        """Serialize section appearance to a JSON-safe dictionary."""
        return {
            "ingetrazo_hatch": self.ingetrazo_hatch,
            "cut_color": list(self.cut_color),
            "hatch_ink_color": list(self.hatch_ink_color),
            "solid_shader_kind": self.solid_shader_kind,
            "grain_axis": list(self.grain_axis),
            "ply_thickness_m": self.ply_thickness_m,
            "scale_m": self.scale_m,
            "wood_grain": self.wood_grain.to_dict() if self.wood_grain is not None else None,
        }


@dataclass(frozen=True, slots=True)
class SolidMaterialSpec:
    """Complete cross-toolchain solid architectural material specification.

    Attributes:
        slug: Stable snake_case identifier.
        name: Human-readable display name.
        description: Material summary for specs, ``.FCMat`` cards, and tooltips.
        trade: Primary construction trade division.
        ifc_class: Default buildingSMART IFC4 entity class (subset of ``core.bim.IFC_CLASSES``).
        physical: Physical and embodied-carbon metrics.
        surface: Surface PBR properties.
        section: Section hatch and 3D solid-cut shader properties.
        unit_basis: Standard takeoff measurement unit (default ``"m3"``).
    """

    slug: str
    name: str
    description: str
    trade: TradeDivision
    ifc_class: str
    physical: PhysicalProperties
    surface: SurfaceAppearance
    section: SectionAppearance
    unit_basis: str = "m3"

    def to_dict(self) -> dict[str, object]:
        """Serialize the full material specification to a JSON-safe dictionary."""
        return {
            "slug": self.slug,
            "name": self.name,
            "description": self.description,
            "trade": self.trade.value,
            "ifc_class": self.ifc_class,
            "unit_basis": self.unit_basis,
            "physical": self.physical.to_dict(),
            "surface": self.surface.to_dict(),
            "section": self.section.to_dict(),
        }


CORE_ARCHITECTURAL_MATERIALS: dict[str, SolidMaterialSpec] = {
    "concrete_board_formed": SolidMaterialSpec(
        slug="concrete_board_formed",
        name="Board-Formed Concrete",
        description=(
            "Cast-in-place architectural reinforced concrete with crushed basalt aggregate."
        ),
        trade=TradeDivision.CONCRETE,
        ifc_class="IfcSlab",
        physical=PhysicalProperties(
            density_kg_m3=2400.0,
            youngs_modulus_mpa=30000.0,
            poisson_ratio=0.20,
            thermal_conductivity_w_mk=1.70,
            embodied_carbon_kgco2_kg=0.13,
        ),
        surface=SurfaceAppearance(
            base_color=(0.64, 0.63, 0.60),
            roughness=0.88,
            metallic=0.0,
            opacity=1.0,
            ior=1.50,
            ingetrazo_finish="matte",
            fcmat_shininess=0.10,
            edge_radius_m=0.004,
            bump=0.35,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="reinforced",
            cut_color=(0.76, 0.75, 0.72),
            hatch_ink_color=(0.22, 0.22, 0.24),
            solid_shader_kind="concrete_aggregate",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.04,
        ),
    ),
    "timber_douglas_fir": SolidMaterialSpec(
        slug="timber_douglas_fir",
        name="Douglas Fir Heavy Timber",
        description="Kiln-dried Pacific Northwest Douglas Fir structural timber with growth rings.",
        trade=TradeDivision.WOOD_PLASTICS,
        ifc_class="IfcBeam",
        physical=PhysicalProperties(
            density_kg_m3=530.0,
            youngs_modulus_mpa=12400.0,
            poisson_ratio=0.33,
            thermal_conductivity_w_mk=0.12,
            embodied_carbon_kgco2_kg=0.26,
        ),
        surface=SurfaceAppearance(
            base_color=(0.74, 0.54, 0.33),
            roughness=0.44,
            metallic=0.0,
            opacity=1.0,
            ior=1.48,
            ingetrazo_finish="satin",
            fcmat_shininess=0.22,
            edge_radius_m=0.003,
            bump=0.16,
            coat=0.06,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="wood_end",
            cut_color=(0.86, 0.71, 0.50),
            hatch_ink_color=(0.40, 0.24, 0.10),
            solid_shader_kind="timber_grain",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.025,
            wood_grain=WoodGrainRecipe(
                light_rgb=(0.62, 0.34, 0.12),
                dark_rgb=(0.24, 0.10, 0.032),
                wave_scale=4.2,
                grain_scale=1.15,
                pore_scale=110.0,
                bump_strength=0.18,
                end_grain_light_rgb=(0.48, 0.25, 0.085),
                end_grain_dark_rgb=(0.16, 0.065, 0.020),
                end_grain_roughness=0.58,
                end_grain_coat=0.02,
                end_grain_wave_scale=5.2,
                end_grain_pore_scale=140.0,
                end_grain_bump_strength=0.24,
            ),
        ),
    ),
    "clt_plywood_laminated": SolidMaterialSpec(
        slug="clt_plywood_laminated",
        name="CLT / Cross-Laminated Ply",
        description="Cross-laminated timber and structural plywood panel with alternating plies.",
        trade=TradeDivision.WOOD_PLASTICS,
        ifc_class="IfcWall",
        physical=PhysicalProperties(
            density_kg_m3=560.0,
            youngs_modulus_mpa=9500.0,
            poisson_ratio=0.30,
            thermal_conductivity_w_mk=0.13,
            embodied_carbon_kgco2_kg=0.38,
        ),
        surface=SurfaceAppearance(
            base_color=(0.78, 0.65, 0.46),
            roughness=0.52,
            metallic=0.0,
            opacity=1.0,
            ior=1.48,
            ingetrazo_finish="satin",
            fcmat_shininess=0.20,
            edge_radius_m=0.002,
            bump=0.18,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="clt",
            cut_color=(0.88, 0.78, 0.62),
            hatch_ink_color=(0.35, 0.23, 0.12),
            solid_shader_kind="laminated_ply",
            grain_axis=(0.0, 1.0, 0.0),
            ply_thickness_m=0.019,
            scale_m=0.019,
        ),
    ),
    "steel_a36": SolidMaterialSpec(
        slug="steel_a36",
        name="ASTM A36 Structural Steel",
        description="Hot-rolled ASTM A36 structural carbon steel plate and W-flange sections.",
        trade=TradeDivision.METALS,
        ifc_class="IfcColumn",
        physical=PhysicalProperties(
            density_kg_m3=7850.0,
            youngs_modulus_mpa=200000.0,
            poisson_ratio=0.26,
            thermal_conductivity_w_mk=50.0,
            embodied_carbon_kgco2_kg=1.55,
        ),
        surface=SurfaceAppearance(
            base_color=(0.36, 0.39, 0.44),
            roughness=0.30,
            metallic=1.0,
            opacity=1.0,
            ior=2.50,
            ingetrazo_finish="brushed",
            fcmat_shininess=0.45,
            edge_radius_m=0.002,
            brushed=0.65,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="steel",
            cut_color=(0.56, 0.60, 0.66),
            hatch_ink_color=(0.14, 0.16, 0.20),
            solid_shader_kind="machined_metal",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.03,
        ),
    ),
    "brick_fired_clay": SolidMaterialSpec(
        slug="brick_fired_clay",
        name="Fired Clay Buff Brick",
        description="Kiln-fired architectural buff clay masonry in running bond with lime mortar.",
        trade=TradeDivision.MASONRY,
        ifc_class="IfcWall",
        physical=PhysicalProperties(
            density_kg_m3=1920.0,
            youngs_modulus_mpa=15000.0,
            poisson_ratio=0.18,
            thermal_conductivity_w_mk=0.72,
            embodied_carbon_kgco2_kg=0.24,
        ),
        surface=SurfaceAppearance(
            base_color=(0.74, 0.43, 0.30),
            roughness=0.84,
            metallic=0.0,
            opacity=1.0,
            ior=1.52,
            ingetrazo_finish="matte",
            fcmat_shininess=0.12,
            edge_radius_m=0.003,
            bump=0.45,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="brick",
            cut_color=(0.82, 0.56, 0.44),
            hatch_ink_color=(0.34, 0.15, 0.10),
            solid_shader_kind="fired_masonry",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.065,
        ),
    ),
    "stone_oregon_basalt": SolidMaterialSpec(
        slug="stone_oregon_basalt",
        name="Oregon Volcanic Basalt",
        description="Dense dark Pacific Northwest volcanic basalt plinth and ashlar masonry stone.",
        trade=TradeDivision.MASONRY,
        ifc_class="IfcFooting",
        physical=PhysicalProperties(
            density_kg_m3=2850.0,
            youngs_modulus_mpa=62000.0,
            poisson_ratio=0.24,
            thermal_conductivity_w_mk=2.10,
            embodied_carbon_kgco2_kg=0.08,
        ),
        surface=SurfaceAppearance(
            base_color=(0.24, 0.25, 0.27),
            roughness=0.78,
            metallic=0.0,
            opacity=1.0,
            ior=1.54,
            ingetrazo_finish="matte",
            fcmat_shininess=0.15,
            edge_radius_m=0.004,
            bump=0.55,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="stone",
            cut_color=(0.44, 0.45, 0.48),
            hatch_ink_color=(0.14, 0.14, 0.16),
            solid_shader_kind="volcanic_stone",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.05,
        ),
    ),
    "insulation_xps_rigid": SolidMaterialSpec(
        slug="insulation_xps_rigid",
        name="Rigid XPS Foam Insulation",
        description="Extruded polystyrene closed-cell rigid thermal board insulation.",
        trade=TradeDivision.THERMAL_MOISTURE,
        ifc_class="IfcCovering",
        physical=PhysicalProperties(
            density_kg_m3=32.0,
            youngs_modulus_mpa=25.0,
            poisson_ratio=0.35,
            thermal_conductivity_w_mk=0.029,
            embodied_carbon_kgco2_kg=3.30,
        ),
        surface=SurfaceAppearance(
            base_color=(0.88, 0.56, 0.66),
            roughness=0.72,
            metallic=0.0,
            opacity=1.0,
            ior=1.45,
            ingetrazo_finish="matte",
            fcmat_shininess=0.15,
            edge_radius_m=0.001,
            bump=0.10,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="rigid_insulation",
            cut_color=(0.95, 0.78, 0.84),
            hatch_ink_color=(0.56, 0.20, 0.34),
            solid_shader_kind="rigid_foam",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.02,
        ),
    ),
    "glass_architectural": SolidMaterialSpec(
        slug="glass_architectural",
        name="Architectural Low-Iron Glass",
        description="Tempered clear architectural glazing unit with green-tinted cut edges.",
        trade=TradeDivision.OPENINGS,
        ifc_class="IfcWindow",
        physical=PhysicalProperties(
            density_kg_m3=2500.0,
            youngs_modulus_mpa=70000.0,
            poisson_ratio=0.22,
            thermal_conductivity_w_mk=1.00,
            embodied_carbon_kgco2_kg=1.44,
        ),
        surface=SurfaceAppearance(
            base_color=(0.52, 0.78, 0.80),
            roughness=0.03,
            metallic=0.0,
            opacity=0.35,
            ior=1.52,
            ingetrazo_finish="window",
            fcmat_shininess=0.95,
            thin=True,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="glass",
            cut_color=(0.54, 0.84, 0.82),
            hatch_ink_color=(0.12, 0.40, 0.42),
            solid_shader_kind="architectural_glass",
            grain_axis=(0.0, 1.0, 0.0),
            ply_thickness_m=0.0,
            scale_m=0.02,
        ),
    ),
}

#: Calibrated fine millwork & joinery hardwood species graduated from ``geometor/pacioli``.
FINE_WOOD_MATERIALS: dict[str, SolidMaterialSpec] = {
    "wood_boxwood_oiled": SolidMaterialSpec(
        slug="wood_boxwood_oiled",
        name="Oiled European Boxwood",
        description=(
            "Dense fine-grained European boxwood finished with boiled linseed oil "
            "(calibrated from Da Vinci polyhedra studies)."
        ),
        trade=TradeDivision.WOOD_PLASTICS,
        ifc_class="IfcMember",
        physical=PhysicalProperties(
            density_kg_m3=950.0,
            youngs_modulus_mpa=13800.0,
            poisson_ratio=0.35,
            thermal_conductivity_w_mk=0.17,
            embodied_carbon_kgco2_kg=0.30,
        ),
        surface=SurfaceAppearance(
            base_color=(0.74, 0.56, 0.32),
            roughness=0.36,
            metallic=0.0,
            opacity=1.0,
            ior=1.49,
            ingetrazo_finish="varnished",
            fcmat_shininess=0.28,
            edge_radius_m=0.0028,
            bump=0.14,
            coat=0.06,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="wood_end",
            cut_color=(0.68, 0.50, 0.27),
            hatch_ink_color=(0.34, 0.21, 0.10),
            solid_shader_kind="timber_grain",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.018,
            wood_grain=WoodGrainRecipe(
                light_rgb=(0.82, 0.65, 0.39),
                dark_rgb=(0.58, 0.41, 0.21),
                wave_scale=6.5,
                grain_scale=1.6,
                pore_scale=160.0,
                bump_strength=0.14,
                end_grain_light_rgb=(0.48, 0.32, 0.16),
                end_grain_dark_rgb=(0.28, 0.17, 0.08),
                end_grain_roughness=0.58,
                end_grain_coat=0.02,
                end_grain_wave_scale=12.0,
                end_grain_pore_scale=240.0,
                end_grain_bump_strength=0.22,
            ),
        ),
    ),
    "wood_walnut_oiled": SolidMaterialSpec(
        slug="wood_walnut_oiled",
        name="Oiled Black Walnut",
        description=(
            "Warm straight-grained walnut hardwood for interior joinery, reveals, and liners "
            "(graduated from Da Vinci bottega workshop studies)."
        ),
        trade=TradeDivision.WOOD_PLASTICS,
        ifc_class="IfcMember",
        physical=PhysicalProperties(
            density_kg_m3=640.0,
            youngs_modulus_mpa=11600.0,
            poisson_ratio=0.37,
            thermal_conductivity_w_mk=0.14,
            embodied_carbon_kgco2_kg=0.28,
        ),
        surface=SurfaceAppearance(
            base_color=(0.31, 0.19, 0.10),
            roughness=0.54,
            metallic=0.0,
            opacity=1.0,
            ior=1.48,
            ingetrazo_finish="satin",
            fcmat_shininess=0.22,
            edge_radius_m=0.0028,
            bump=0.15,
            coat=0.04,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="wood_end",
            cut_color=(0.34, 0.21, 0.12),
            hatch_ink_color=(0.16, 0.09, 0.04),
            solid_shader_kind="timber_grain",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.020,
            wood_grain=WoodGrainRecipe(
                light_rgb=(0.38, 0.24, 0.14),
                dark_rgb=(0.22, 0.13, 0.065),
                wave_scale=6.0,
                grain_scale=1.5,
                pore_scale=150.0,
                bump_strength=0.15,
                end_grain_light_rgb=(0.28, 0.16, 0.09),
                end_grain_dark_rgb=(0.15, 0.08, 0.04),
                end_grain_roughness=0.60,
                end_grain_coat=0.02,
                end_grain_wave_scale=11.0,
                end_grain_pore_scale=220.0,
                end_grain_bump_strength=0.20,
            ),
        ),
    ),
    "wood_beech_steamed": SolidMaterialSpec(
        slug="wood_beech_steamed",
        name="Steamed European Beech",
        description=(
            "Tight-pored steamed beech hardwood calibrated for structural splines, biscuits, "
            "and precision tenons."
        ),
        trade=TradeDivision.WOOD_PLASTICS,
        ifc_class="IfcMember",
        physical=PhysicalProperties(
            density_kg_m3=720.0,
            youngs_modulus_mpa=14300.0,
            poisson_ratio=0.36,
            thermal_conductivity_w_mk=0.16,
            embodied_carbon_kgco2_kg=0.27,
        ),
        surface=SurfaceAppearance(
            base_color=(0.44, 0.28, 0.15),
            roughness=0.46,
            metallic=0.0,
            opacity=1.0,
            ior=1.48,
            ingetrazo_finish="satin",
            fcmat_shininess=0.24,
            edge_radius_m=0.0020,
            bump=0.18,
            coat=0.03,
        ),
        section=SectionAppearance(
            ingetrazo_hatch="wood_end",
            cut_color=(0.48, 0.30, 0.16),
            hatch_ink_color=(0.24, 0.13, 0.06),
            solid_shader_kind="timber_grain",
            grain_axis=(0.0, 0.0, 1.0),
            ply_thickness_m=0.0,
            scale_m=0.012,
            wood_grain=WoodGrainRecipe(
                light_rgb=(0.48, 0.30, 0.16),
                dark_rgb=(0.29, 0.17, 0.08),
                wave_scale=18.0,
                grain_scale=4.2,
                pore_scale=260.0,
                bump_strength=0.18,
                end_grain_light_rgb=(0.38, 0.23, 0.12),
                end_grain_dark_rgb=(0.22, 0.12, 0.05),
                end_grain_roughness=0.58,
                end_grain_coat=0.02,
                end_grain_wave_scale=22.0,
                end_grain_pore_scale=300.0,
                end_grain_bump_strength=0.24,
            ),
        ),
    ),
}

#: Combined lookup mapping all canonical Fabrica material slugs (core solids + fine hardwoods).
ALL_MATERIALS: dict[str, SolidMaterialSpec] = {
    **CORE_ARCHITECTURAL_MATERIALS,
    **FINE_WOOD_MATERIALS,
}


def get_material(slug: str) -> SolidMaterialSpec:
    """Return a canonical material specification by slug.

    Args:
        slug: Material identifier key in :data:`ALL_MATERIALS`.

    Returns:
        Matching :class:`SolidMaterialSpec`.

    Raises:
        KeyError: If ``slug`` is not registered in :data:`ALL_MATERIALS`.
    """
    return ALL_MATERIALS[slug]


def _fcmat_uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"fabrica.material.{key}"))


def to_fcmat_yaml(spec: SolidMaterialSpec) -> str:
    """Format a :class:`SolidMaterialSpec` as a FreeCAD 1.1 ``.FCMat`` YAML card.

    Args:
        spec: Source material specification.

    Returns:
        YAML string conforming to FreeCAD 1.1's material card schema.
    """
    r, g, b = spec.surface.base_color
    a = spec.surface.opacity
    amb = (round(r * 0.50, 3), round(g * 0.50, 3), round(b * 0.50, 3), a)
    diff = (round(r, 3), round(g, 3), round(b, 3), a)
    spec_rgb = 0.85 if spec.surface.metallic > 0.5 else 0.30
    sp = (spec_rgb, spec_rgb, spec_rgb, 1.0)
    transparency = round(1.0 - a, 3)

    lines = [
        "---",
        "# FreeCAD Material Card (generated by phiarchitect.fabrica.materials)",
        "General:",
        f'  UUID: "{_fcmat_uuid(spec.slug)}"',
        '  Author: "phi ARCHITECT"',
        '  License: "CC-BY-4.0"',
        f'  Name: "{spec.slug}"',
        f'  Description: "{spec.description}"',
        "Models:",
        "  Density:",
        f"    UUID: '{_fcmat_uuid(spec.slug + '.density')}'",
        f'    Density: "{spec.physical.density_kg_m3:.1f} kg/m^3"',
    ]
    if spec.physical.youngs_modulus_mpa is not None and spec.physical.poisson_ratio is not None:
        lines.extend(
            [
                "  LinearElastic:",
                f"    UUID: '{_fcmat_uuid(spec.slug + '.elastic')}'",
                f'    YoungsModulus: "{spec.physical.youngs_modulus_mpa:.1f} MPa"',
                f'    PoissonRatio: "{spec.physical.poisson_ratio:.2f}"',
            ]
        )
    lines.extend(
        [
            "AppearanceModels:",
            "  BasicRendering:",
            f"    UUID: '{_fcmat_uuid(spec.slug + '.render')}'",
            f'    AmbientColor: "({amb[0]}, {amb[1]}, {amb[2]}, {amb[3]})"',
            f'    DiffuseColor: "({diff[0]}, {diff[1]}, {diff[2]}, {diff[3]})"',
            f'    SpecularColor: "({sp[0]}, {sp[1]}, {sp[2]}, {sp[3]})"',
            '    EmissiveColor: "(0.0, 0.0, 0.0, 1.0)"',
            f'    Shininess: "{spec.surface.fcmat_shininess:.2f}"',
            f'    Transparency: "{transparency:.2f}"',
        ]
    )
    return "\n".join(lines) + "\n"


def to_ingetrazo_dict(spec: SolidMaterialSpec) -> dict[str, object]:
    """Convert a :class:`SolidMaterialSpec` to an IngeTrazo material & layer dictionary.

    The returned ``"material"`` dictionary matches ``core.materials.Material.from_dict``
    in ``phi-WORKS/ingetrazo``.

    Args:
        spec: Source material specification.

    Returns:
        Dictionary with ``material``, ``layer_name``, ``hatch``, and ``ifc_class``.
    """
    render_channels: dict[str, float] = {
        "roughness": spec.surface.roughness,
        "metallic": spec.surface.metallic,
        "ior": spec.surface.ior,
    }
    if spec.surface.bump > 0.0:
        render_channels["bump"] = spec.surface.bump
    if spec.surface.edge_radius_m > 0.0:
        render_channels["edge_radius"] = spec.surface.edge_radius_m
    if spec.surface.brushed > 0.0:
        render_channels["brushed"] = spec.surface.brushed
    if spec.surface.coat > 0.0:
        render_channels["coat"] = spec.surface.coat
    if spec.surface.thin:
        render_channels["thin"] = 1.0
        render_channels["transmission"] = 1.0

    mat_dict: dict[str, object] = {
        "name": spec.name,
        "color": list(spec.surface.base_color),
        "finish": spec.surface.ingetrazo_finish,
        "render": render_channels,
    }
    if spec.surface.opacity < 0.999:
        mat_dict["opacity"] = spec.surface.opacity
    return {
        "slug": spec.slug,
        "layer_name": f"Mat_{spec.slug}",
        "hatch": spec.section.ingetrazo_hatch,
        "ifc_class": spec.ifc_class,
        "material": mat_dict,
    }


def to_shader_dict(spec: SolidMaterialSpec) -> dict[str, object]:
    """Export a unified shader contract consumed by WebGL2 and Blender Cycles.

    Args:
        spec: Source material specification.

    Returns:
        JSON-serializable material dictionary for cross-renderer parity.
    """
    return {
        "slug": spec.slug,
        "name": spec.name,
        "trade": spec.trade.value,
        "ifc_class": spec.ifc_class,
        "density_kg_m3": spec.physical.density_kg_m3,
        "embodied_carbon_kgco2_kg": spec.physical.embodied_carbon_kgco2_kg,
        "thermal_conductivity_w_mk": spec.physical.thermal_conductivity_w_mk,
        "base_color": list(spec.surface.base_color),
        "roughness": spec.surface.roughness,
        "metallic": spec.surface.metallic,
        "opacity": spec.surface.opacity,
        "ior": spec.surface.ior,
        "coat": spec.surface.coat,
        "bump": spec.surface.bump,
        "edge_radius_m": spec.surface.edge_radius_m,
        "ingetrazo_finish": spec.surface.ingetrazo_finish,
        "ingetrazo_hatch": spec.section.ingetrazo_hatch,
        "cut_color": list(spec.section.cut_color),
        "hatch_ink_color": list(spec.section.hatch_ink_color),
        "solid_shader_kind": spec.section.solid_shader_kind,
        "grain_axis": list(spec.section.grain_axis),
        "ply_thickness_m": spec.section.ply_thickness_m,
        "scale_m": spec.section.scale_m,
        "wood_grain": (
            spec.section.wood_grain.to_dict() if spec.section.wood_grain is not None else None
        ),
    }
