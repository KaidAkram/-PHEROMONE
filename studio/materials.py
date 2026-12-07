"""Procedural Blender shader material builders for PHEROMONE.

This module defines the architectural miniature palette and procedural shader
node trees for Blender 4.x/5.x EEVEE/Cycles scenes. It imports cleanly outside
Blender (e.g., for static palette checks and `py_compile`), while raising an
explicit RuntimeError if shader construction is invoked without `bpy`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

try:
    import bpy  # type: ignore
except ImportError:  # pragma: no cover - expected when Blender is not installed
    bpy = None


PALETTE: dict[str, str] = {
    "obsidian": "#080C12",
    "graphite": "#152330",
    "pheromone_mint": "#38E8B0",
    "electric_blue": "#5CB8FF",
    "amber": "#FFAD5C",
    "ivory": "#EDEFE9",
    "muted_slate": "#4A5A6B",
}

ROUTE_PALETTE: list[dict[str, str]] = [
    {"name": "route_v1", "hex": "#38E8B0", "line_style": "solid"},
    {"name": "route_v2", "hex": "#5CB8FF", "line_style": "dashed"},
    {"name": "route_v3", "hex": "#FFAD5C", "line_style": "dotted"},
    {"name": "route_v4", "hex": "#EDEFE9", "line_style": "dash_dot"},
    {"name": "route_v5", "hex": "#A78BFA", "line_style": "long_dash"},
]


@dataclass(frozen=True)
class LinearRGBA:
    """Linear-space RGBA color suitable for Blender shader nodes."""

    r: float
    g: float
    b: float
    a: float = 1.0

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.r, self.g, self.b, self.a)


def _srgb_channel_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_color: str, alpha: float = 1.0) -> LinearRGBA:
    """Convert an sRGB hex string (#RRGGBB) into linear RGBA floats."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Expected 6-digit hex color, got: {hex_color!r}")
    r_srgb = int(cleaned[0:2], 16) / 255.0
    g_srgb = int(cleaned[2:4], 16) / 255.0
    b_srgb = int(cleaned[4:6], 16) / 255.0
    return LinearRGBA(
        r=_srgb_channel_to_linear(r_srgb),
        g=_srgb_channel_to_linear(g_srgb),
        b=_srgb_channel_to_linear(b_srgb),
        a=float(alpha),
    )


def _require_bpy() -> Any:
    if bpy is None:
        raise RuntimeError(
            "Blender `bpy` module is unavailable. Run inside Blender (`blender --background --python ...`)."
        )
    return bpy


def _set_input(node: Any, names: tuple[str, ...], value: Any) -> bool:
    """Set the first matching node socket name (handles Blender 3.x vs 4.x/5.x)."""
    for sock_name in names:
        sock = node.inputs.get(sock_name)
        if sock is not None:
            sock.default_value = value
            return True
    return False


def ensure_principled_material(name: str) -> tuple[Any, Any, Any]:
    """Create or reset a node-based Principled BSDF material and return (mat, nodes, bsdf)."""
    b = _require_bpy()
    mat = b.data.materials.get(name)
    if mat is None:
        mat = b.data.materials.new(name=name)
    mat.use_nodes = True
    tree = mat.node_tree
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (360, 0)
    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat, nodes, bsdf


def build_obsidian_ground_material(
    name: str = "PHEROMONE_ObsidianGround",
    grid_scale: float = 24.0,
) -> Any:
    """Matte obsidian tabletop plinth with subtle cartographic grid lines."""
    mat, nodes, bsdf = ensure_principled_material(name)
    links = mat.node_tree.links

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-760, 0)

    brick = nodes.new(type="ShaderNodeTexBrick")
    brick.location = (-500, 120)
    brick.offset = 0.0
    brick.squash = 1.0
    brick.inputs["Scale"].default_value = grid_scale
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = hex_to_linear_rgba(PALETTE["obsidian"]).as_tuple()
    brick.inputs["Color2"].default_value = hex_to_linear_rgba(PALETTE["obsidian"]).as_tuple()
    brick.inputs["Mortar"].default_value = hex_to_linear_rgba(PALETTE["graphite"]).as_tuple()
    links.new(tex_coord.outputs["Object"], brick.inputs["Vector"])

    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.location = (-500, -160)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 4.0
    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.location = (-260, -160)
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.92, 0.92, 0.92, 1.0)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.25)
    return mat


def build_graphite_building_material(
    name: str = "PHEROMONE_GraphiteBuilding",
    metallic: float = 0.16,
    roughness: float = 0.48,
) -> Any:
    """Architectural miniature massing block material in dark graphite."""
    mat, _nodes, bsdf = ensure_principled_material(name)
    _set_input(bsdf, ("Base Color",), hex_to_linear_rgba(PALETTE["graphite"]).as_tuple())
    _set_input(bsdf, ("Metallic",), metallic)
    _set_input(bsdf, ("Roughness",), roughness)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.4)
    return mat


def build_emissive_material(
    name: str,
    hex_color: str,
    emission_strength: float = 3.5,
    roughness: float = 0.25,
    alpha: float = 1.0,
) -> Any:
    """Create a controlled emissive material suitable for pheromone trails and pins."""
    mat, _nodes, bsdf = ensure_principled_material(name)
    rgba = hex_to_linear_rgba(hex_color, alpha=alpha).as_tuple()
    _set_input(bsdf, ("Base Color",), rgba)
    _set_input(bsdf, ("Roughness",), roughness)
    _set_input(bsdf, ("Emission Color", "Emission"), rgba)
    _set_input(bsdf, ("Emission Strength",), float(emission_strength))
    if alpha < 0.999:
        _set_input(bsdf, ("Alpha",), float(alpha))
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def build_pheromone_material(tau_norm: float, name: str | None = None) -> Any:
    """Pheromone mint tube shader scaled smoothly by normalized pheromone strength [0, 1]."""
    clamped = max(0.0, min(1.0, float(tau_norm)))
    mat_name = name or f"PHEROMONE_Trail_{int(round(clamped * 100)):03d}"
    strength = 0.6 + 5.4 * (clamped ** 1.3)
    alpha = 0.22 + 0.78 * clamped
    return build_emissive_material(
        name=mat_name,
        hex_color=PALETTE["pheromone_mint"],
        emission_strength=strength,
        roughness=0.22,
        alpha=alpha,
    )


def build_route_ribbon_material(
    vehicle_index: int,
    is_baseline: bool = False,
) -> Any:
    """Route spline material keyed deterministically to vehicle index (with baseline variant)."""
    if is_baseline:
        return build_emissive_material(
            name="PHEROMONE_RouteBaselineAmber",
            hex_color=PALETTE["amber"],
            emission_strength=2.2,
            roughness=0.30,
            alpha=0.88,
        )
    spec = ROUTE_PALETTE[vehicle_index % len(ROUTE_PALETTE)]
    return build_emissive_material(
        name=f"PHEROMONE_Route_{spec['name']}_{spec['line_style']}",
        hex_color=spec["hex"],
        emission_strength=2.8,
        roughness=0.24,
        alpha=0.96,
    )


def build_muted_edge_material(name: str = "PHEROMONE_MutedCandidateEdge") -> Any:
    """Low-contrast muted slate shader for infeasible/masked or rejected candidate arcs."""
    return build_emissive_material(
        name=name,
        hex_color=PALETTE["muted_slate"],
        emission_strength=0.18,
        roughness=0.65,
        alpha=0.35,
    )


def build_depot_beacon_material(name: str = "PHEROMONE_DepotBeacon") -> Any:
    """Electric blue beacon material for the central depot hub."""
    return build_emissive_material(
        name=name,
        hex_color=PALETTE["electric_blue"],
        emission_strength=4.8,
        roughness=0.18,
        alpha=1.0,
    )


def build_customer_pin_material(state: str = "active") -> Any:
    """Customer delivery pin shader: 'active' (amber), 'served' (mint), 'masked' (muted slate), 'ivory'."""
    mapping = {
        "active": (PALETTE["amber"], 2.4, 1.0),
        "served": (PALETTE["pheromone_mint"], 2.8, 1.0),
        "masked": (PALETTE["muted_slate"], 0.15, 0.55),
        "ivory": (PALETTE["ivory"], 1.8, 1.0),
    }
    if state not in mapping:
        raise ValueError(f"Unsupported customer pin state: {state!r}")
    hex_col, strength, alpha = mapping[state]
    return build_emissive_material(
        name=f"PHEROMONE_CustomerPin_{state}",
        hex_color=hex_col,
        emission_strength=strength,
        roughness=0.28,
        alpha=alpha,
    )


def build_vehicle_body_material(vehicle_index: int) -> Any:
    """Clean anodized chassis + ivory cab trim material for stylized delivery trucks."""
    spec = ROUTE_PALETTE[vehicle_index % len(ROUTE_PALETTE)]
    mat, _nodes, bsdf = ensure_principled_material(f"PHEROMONE_TruckBody_v{vehicle_index}")
    _set_input(bsdf, ("Base Color",), hex_to_linear_rgba(spec["hex"]).as_tuple())
    _set_input(bsdf, ("Metallic",), 0.35)
    _set_input(bsdf, ("Roughness",), 0.32)
    _set_input(bsdf, ("Emission Color", "Emission"), hex_to_linear_rgba(spec["hex"]).as_tuple())
    _set_input(bsdf, ("Emission Strength",), 0.45)
    return mat


def build_ant_chitin_material(name: str = "PHEROMONE_AntChitin") -> Any:
    """Dark satin chitin shell for stylized Shot 03 ant explorer silhouettes."""
    mat, _nodes, bsdf = ensure_principled_material(name)
    _set_input(bsdf, ("Base Color",), hex_to_linear_rgba(PALETTE["graphite"]).as_tuple())
    _set_input(bsdf, ("Metallic",), 0.42)
    _set_input(bsdf, ("Roughness",), 0.24)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    return mat


def configure_world_atmosphere(scene: Any, enable_subtle_haze: bool = False) -> None:
    """Configure deep obsidian world background with optional restrained atmospheric depth."""
    b = _require_bpy()
    if scene.world is None:
        scene.world = b.data.worlds.new("PHEROMONE_World")
    world = scene.world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputWorld")
    out.location = (320, 0)
    bg = nodes.new(type="ShaderNodeBackground")
    bg.location = (40, 80)
    bg.inputs["Color"].default_value = hex_to_linear_rgba(PALETTE["obsidian"]).as_tuple()
    bg.inputs["Strength"].default_value = 0.85
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    if enable_subtle_haze:
        vol = nodes.new(type="ShaderNodeVolumePrincipled")
        vol.location = (40, -120)
        vol.inputs["Color"].default_value = hex_to_linear_rgba(PALETTE["graphite"]).as_tuple()
        vol.inputs["Density"].default_value = 0.004
        vol.inputs["Anisotropy"].default_value = 0.35
        links.new(vol.outputs["Volume"], out.inputs["Volume"])
