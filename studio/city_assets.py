"""Procedural Blender geometry builders for PHEROMONE city & swarm scenes.

All geometry is generated procedurally from instance coordinates and solver
trace artifacts. Decorative architectural blocks are collision-checked against
customer and depot coordinates so no building obscures data nodes. Decorative
city layouts never determine solver distances; route paths strictly trace
graph connections.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, Sequence

try:
    import bmesh  # type: ignore
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
except ImportError:  # pragma: no cover - expected when Blender is not installed
    bmesh = None
    bpy = None
    Vector = None

from studio import materials


@dataclass(frozen=True)
class CoordBounds:
    """2D bounding box of CVRP node coordinates for stage normalization."""

    min_x: float
    max_x: float
    min_y: float
    max_y: float

    @property
    def span_x(self) -> float:
        return max(1e-6, self.max_x - self.min_x)

    @property
    def span_y(self) -> float:
        return max(1e-6, self.max_y - self.min_y)

    @property
    def max_span(self) -> float:
        return max(self.span_x, self.span_y)


def compute_bounds(nodes: Sequence[dict[str, Any]]) -> CoordBounds:
    """Compute bounding box from CVRP instance nodes with (x, y) coordinates."""
    xs = [float(n["x"]) for n in nodes if n.get("x") is not None]
    ys = [float(n["y"]) for n in nodes if n.get("y") is not None]
    if not xs or not ys:
        return CoordBounds(-10.0, 10.0, -10.0, 10.0)
    return CoordBounds(min(xs), max(xs), min(ys), max(ys))


def coord_to_world(
    x: float,
    y: float,
    bounds: CoordBounds,
    world_span: float = 20.0,
    z: float = 0.0,
) -> tuple[float, float, float]:
    """Map instance (x, y) coordinates deterministically to Blender tabletop coordinates."""
    cx = 0.5 * (bounds.min_x + bounds.max_x)
    cy = 0.5 * (bounds.min_y + bounds.max_y)
    scale = world_span / bounds.max_span
    return ((float(x) - cx) * scale, (float(y) - cy) * scale, float(z))


def _require_bpy() -> tuple[Any, Any]:
    if bpy is None or bmesh is None:
        raise RuntimeError(
            "Blender `bpy`/`bmesh` modules are unavailable. Execute via Blender CLI."
        )
    return bpy, bmesh


def ensure_collection(name: str, parent: Any = None) -> Any:
    """Create or retrieve a Blender collection and link it under parent or scene root."""
    b, _ = _require_bpy()
    col = b.data.collections.get(name)
    if col is None:
        col = b.data.collections.new(name)
        target_parent = parent if parent is not None else b.context.scene.collection
        target_parent.children.link(col)
    return col


def _link_object(obj: Any, collection: Any) -> Any:
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def _create_mesh_object(name: str, bm: Any, collection: Any, material: Any = None) -> Any:
    b, _ = _require_bpy()
    mesh = b.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = b.data.objects.new(name, mesh)
    _link_object(obj, collection)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def build_city_base_slab(collection: Any, span: float = 30.0) -> Any:
    """Build beveled obsidian architectural plinth under the city model."""
    _b, bm_mod = _require_bpy()
    bm = bm_mod.new()
    bm_mod.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= span
        v.co.y *= span
        v.co.z = (v.co.z - 0.5) * 0.65
    bm_mod.ops.bevel(bm, geom=bm.edges[:], offset=0.06, segments=2, affect="EDGES")
    mat = materials.build_obsidian_ground_material(grid_scale=28.0)
    return _create_mesh_object("CityBasePlinth", bm, collection, mat)


def build_city_blocks(
    collection: Any,
    node_world_positions: Sequence[tuple[float, float, float]],
    seed: int = 42,
    grid_radius: float = 11.5,
    step: float = 1.9,
    clearance: float = 1.35,
    detail: str = "high",
) -> list[Any]:
    """Generate procedural architectural blocks strictly outside node clearance radii."""
    _b, bm_mod = _require_bpy()
    rng = random.Random(seed)
    mat = materials.build_graphite_building_material()
    created: list[Any] = []

    coords: list[float] = []
    cur = -grid_radius
    while cur <= grid_radius + 1e-6:
        coords.append(cur)
        cur += step

    idx = 0
    for gx in coords:
        for gy in coords:
            jx = gx + rng.uniform(-0.22, 0.22)
            jy = gy + rng.uniform(-0.22, 0.22)
            if any(math.hypot(jx - nx, jy - ny) < clearance for nx, ny, _ in node_world_positions):
                continue
            if detail == "low" and (idx % 2 == 1):
                idx += 1
                continue

            width = rng.uniform(0.62, 1.15)
            depth = rng.uniform(0.62, 1.15)
            radial_dist = math.hypot(jx, jy)
            height_cap = max(0.35, 2.2 - 0.11 * radial_dist)
            height = rng.uniform(0.28, height_cap)

            bm = bm_mod.new()
            bm_mod.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co.x = v.co.x * width + jx
                v.co.y = v.co.y * depth + jy
                v.co.z = (v.co.z + 0.5) * height
            if detail == "high":
                bm_mod.ops.bevel(bm, geom=bm.edges[:], offset=0.03, segments=2, affect="EDGES")
            obj = _create_mesh_object(f"ArchBlock_{idx:03d}", bm, collection, mat)
            created.append(obj)
            idx += 1
    return created


def build_depot_monolith(
    collection: Any,
    location: tuple[float, float, float],
    beacon_height: float = 1.8,
) -> list[Any]:
    """Build central depot hub: chamfered graphite base + electric blue beacon ring & core."""
    _b, bm_mod = _require_bpy()
    x, y, z = location
    created: list[Any] = []

    # Hexagonal stepped podium
    bm_base = bm_mod.new()
    bm_mod.ops.create_cone(
        bm_base, cap_ends=True, cap_tris=False, segments=6, radius1=0.72, radius2=0.52, depth=0.36
    )
    for v in bm_base.verts:
        v.co.x += x
        v.co.y += y
        v.co.z += z + 0.18
    created.append(
        _create_mesh_object(
            "Depot_Podium",
            bm_base,
            collection,
            materials.build_graphite_building_material(metallic=0.3, roughness=0.35),
        )
    )

    # Beacon pillar
    bm_core = bm_mod.new()
    bm_mod.ops.create_cone(
        bm_core,
        cap_ends=True,
        cap_tris=False,
        segments=12,
        radius1=0.14,
        radius2=0.08,
        depth=beacon_height,
    )
    for v in bm_core.verts:
        v.co.x += x
        v.co.y += y
        v.co.z += z + 0.36 + beacon_height * 0.5
    created.append(
        _create_mesh_object(
            "Depot_BeaconCore",
            bm_core,
            collection,
            materials.build_depot_beacon_material(),
        )
    )
    return created


def build_customer_pins(
    collection: Any,
    nodes: Sequence[dict[str, Any]],
    bounds: CoordBounds,
    demand_max: float,
    state_by_index: dict[int, str] | None = None,
) -> list[Any]:
    """Build height-scaled customer delivery pins reflecting demand relative to max demand."""
    _b, bm_mod = _require_bpy()
    state_by_index = state_by_index or {}
    created: list[Any] = []
    denom = max(1e-6, float(demand_max))

    for node in nodes:
        if node.get("is_depot"):
            continue
        idx = int(node["index"])
        wx, wy, wz = coord_to_world(float(node["x"]), float(node["y"]), bounds, z=0.0)
        demand = float(node.get("demand", 1.0))
        norm_demand = max(0.2, min(1.0, demand / denom))
        pin_height = 0.38 + 0.85 * norm_demand
        pin_state = state_by_index.get(idx, "active")

        bm = bm_mod.new()
        bm_mod.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=12,
            radius1=0.18,
            radius2=0.11,
            depth=pin_height,
        )
        for v in bm.verts:
            v.co.x += wx
            v.co.y += wy
            v.co.z += wz + pin_height * 0.5

        obj = _create_mesh_object(
            f"CustomerPin_{idx:03d}",
            bm,
            collection,
            materials.build_customer_pin_material(pin_state),
        )
        created.append(obj)
    return created


def build_stylized_truck(
    collection: Any,
    name: str,
    location: tuple[float, float, float],
    heading_rad: float,
    vehicle_index: int,
) -> Any:
    """Create a stylized logistics truck body distinct from ant explorer silhouettes."""
    b, bm_mod = _require_bpy()
    bm = bm_mod.new()
    # Cargo box
    bm_mod.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.42
        v.co.y *= 0.24
        v.co.z = (v.co.z + 0.5) * 0.22 + 0.05
    # Forward cab nose
    res = bm_mod.ops.create_cube(bm, size=1.0)
    for v in res["verts"]:
        v.co.x = v.co.x * 0.16 + 0.27
        v.co.y *= 0.21
        v.co.z = (v.co.z + 0.5) * 0.16 + 0.04
    bm_mod.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=2, affect="EDGES")

    obj = _create_mesh_object(
        name, bm, collection, materials.build_vehicle_body_material(vehicle_index)
    )
    obj.location = location
    obj.rotation_euler = (0.0, 0.0, heading_rad)
    return obj


def build_stylized_ant_explorer(
    collection: Any,
    name: str,
    location: tuple[float, float, float],
    heading_rad: float,
) -> list[Any]:
    """Create stylized 3-segment explorer ant silhouette strictly for Shot 03 metaphor."""
    _b, bm_mod = _require_bpy()
    chitin_mat = materials.build_ant_chitin_material()
    mint_mat = materials.build_emissive_material(
        "PHEROMONE_AntAntennaMint", materials.PALETTE["pheromone_mint"], emission_strength=4.2
    )
    parts: list[Any] = []

    segments = [
        ("Gaster", (-0.28, 0.0, 0.14), (0.20, 0.13, 0.12)),
        ("Thorax", (0.0, 0.0, 0.15), (0.14, 0.09, 0.09)),
        ("Head", (0.20, 0.0, 0.16), (0.11, 0.10, 0.09)),
    ]
    bm_body = bm_mod.new()
    for _label, (ox, oy, oz), (sx, sy, sz) in segments:
        res = bm_mod.ops.create_icosphere(bm_body, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            v.co.x = v.co.x * sx + ox
            v.co.y = v.co.y * sy + oy
            v.co.z = v.co.z * sz + oz
    body_obj = _create_mesh_object(f"{name}_Body", bm_body, collection, chitin_mat)
    body_obj.location = location
    body_obj.rotation_euler = (0.0, 0.0, heading_rad)
    parts.append(body_obj)

    # Glowing antennae pair
    bm_ant = bm_mod.new()
    for side in (-1.0, 1.0):
        res = bm_mod.ops.create_cone(
            bm_ant, cap_ends=True, segments=6, radius1=0.015, radius2=0.005, depth=0.22
        )
        for v in res["verts"]:
            vx, vy, vz = v.co.x, v.co.y, v.co.z
            v.co.x = 0.28 + vz * 0.75
            v.co.y = side * (0.06 + abs(vz) * 0.35) + vy
            v.co.z = 0.22 + vx + abs(vz) * 0.25
    ant_obj = _create_mesh_object(f"{name}_Antennae", bm_ant, collection, mint_mat)
    ant_obj.location = location
    ant_obj.rotation_euler = (0.0, 0.0, heading_rad)
    parts.append(ant_obj)
    return parts


def _build_polyline_curve(
    collection: Any,
    name: str,
    points_3d: Sequence[tuple[float, float, float]],
    bevel_depth: float,
    material: Any,
) -> Any:
    """Create a strictly piecewise-linear 3D curve so routes track exact graph edges."""
    b, _ = _require_bpy()
    curve_data = b.data.curves.new(name=f"{name}_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = 3

    spline = curve_data.splines.new(type="POLY")
    spline.points.add(len(points_3d) - 1)
    for idx, (px, py, pz) in enumerate(points_3d):
        spline.points[idx].co = (px, py, pz, 1.0)

    obj = b.data.objects.new(name, curve_data)
    _link_object(obj, collection)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def build_pheromone_tube(
    collection: Any,
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    tau_norm: float,
    z_offset: float = 0.06,
) -> Any:
    """Build glowing pheromone tube whose radius and emission scale with normalized tau."""
    clamped = max(0.0, min(1.0, float(tau_norm)))
    radius = 0.012 + 0.055 * clamped
    mat = materials.build_pheromone_material(clamped)
    pts = [
        (p0[0], p0[1], p0[2] + z_offset),
        (p1[0], p1[1], p1[2] + z_offset),
    ]
    return _build_polyline_curve(collection, name, pts, bevel_depth=radius, material=mat)


def build_route_path(
    collection: Any,
    name: str,
    points_3d: Sequence[tuple[float, float, float]],
    vehicle_index: int,
    is_baseline: bool = False,
    z_offset: float = 0.14,
) -> Any:
    """Build piecewise-linear validated CVRP vehicle route path above pheromone layer."""
    elevated = [(px, py, pz + z_offset) for px, py, pz in points_3d]
    mat = materials.build_route_ribbon_material(vehicle_index, is_baseline=is_baseline)
    depth = 0.028 if is_baseline else 0.036
    return _build_polyline_curve(collection, name, elevated, bevel_depth=depth, material=mat)


def build_muted_candidate_edge(
    collection: Any,
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    z_offset: float = 0.08,
) -> Any:
    """Build low-contrast dashed/muted slate line for masked or rejected CVRP candidates."""
    mat = materials.build_muted_edge_material()
    pts = [(p0[0], p0[1], p0[2] + z_offset), (p1[0], p1[1], p1[2] + z_offset)]
    return _build_polyline_curve(collection, name, pts, bevel_depth=0.014, material=mat)


def build_camera_rig(
    collection: Any,
    name: str,
    start_pos: Sequence[float],
    end_pos: Sequence[float],
    target_pos: Sequence[float],
    lens_mm: float = 38.0,
    frame_start: int = 1,
    frame_end: int = 192,
) -> tuple[Any, Any]:
    """Create a smooth TRACK_TO camera rig keyed across [frame_start, frame_end]."""
    b, _ = _require_bpy()
    target = b.data.objects.new(f"{name}_Target", None)
    target.empty_display_type = "PLAIN_AXES"
    target.location = tuple(float(v) for v in target_pos)
    _link_object(target, collection)

    cam_data = b.data.cameras.new(name=f"{name}_Data")
    cam_data.lens = float(lens_mm)
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250.0
    cam = b.data.objects.new(name, cam_data)
    _link_object(cam, collection)

    constraint = cam.constraints.new(type="TRACK_TO")
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"

    cam.location = tuple(float(v) for v in start_pos)
    cam.keyframe_insert(data_path="location", frame=frame_start)
    cam.location = tuple(float(v) for v in end_pos)
    cam.keyframe_insert(data_path="location", frame=frame_end)

    if cam.animation_data and cam.animation_data.action:
        for fcurve in cam.animation_data.action.fcurves:
            for kp in fcurve.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

    b.context.scene.camera = cam
    return cam, target


def build_three_point_lighting(collection: Any) -> list[Any]:
    """Add crisp architectural key, cool rim, and soft fill lights."""
    b, _ = _require_bpy()
    specs = [
        ("KeyLight_WarmIvory", "AREA", (14.0, -12.0, 18.0), 1600.0, 12.0, (0.98, 0.96, 0.92)),
        ("RimLight_CoolBlue", "AREA", (-16.0, 14.0, 11.0), 1200.0, 10.0, (0.45, 0.72, 1.0)),
        ("FillLight_Graphite", "POINT", (0.0, 0.0, 14.0), 320.0, 8.0, (0.65, 0.85, 0.80)),
    ]
    lights: list[Any] = []
    for lname, ltype, loc, energy, size, color in specs:
        ldata = b.data.lights.new(name=f"{lname}_Data", type=ltype)
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "size"):
            ldata.size = size
        lobj = b.data.objects.new(lname, ldata)
        lobj.location = loc
        _link_object(lobj, collection)
        lights.append(lobj)
    return lights
