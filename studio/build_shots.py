"""Build all 8 procedural Blender scenes from studio/manifest.json and trace artifacts.

Usage (inside Blender 4.x/5.x):
    blender --background --python studio/build_shots.py -- --manifest studio/manifest.json --shots all

Usage (standalone Python validation without Blender):
    python studio/build_shots.py --validate-only --manifest studio/manifest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    import bpy  # type: ignore
except ImportError:  # pragma: no cover - expected outside Blender
    bpy = None

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from studio import city_assets, materials  # noqa: E402


STANDALONE_PREVIEW_INSTANCE: dict[str, Any] = {
    "schema_version": "1.0",
    "id": "standalone_geometry_preview",
    "name": "Standalone Geometry Preview (NOT A BENCHMARK RESULT)",
    "provenance_note": "SYNTHETIC_STANDALONE_GEOMETRY_PREVIEW",
    "capacity": 20,
    "nodes": [
        {"index": 0, "original_id": "D0", "x": 0.0, "y": 0.0, "demand": 0, "is_depot": True},
        {"index": 1, "original_id": "C1", "x": -6.0, "y": 5.0, "demand": 5, "is_depot": False},
        {"index": 2, "original_id": "C2", "x": -4.0, "y": 8.0, "demand": 6, "is_depot": False},
        {"index": 3, "original_id": "C3", "x": 2.0, "y": 7.0, "demand": 4, "is_depot": False},
        {"index": 4, "original_id": "C4", "x": 7.0, "y": 4.0, "demand": 8, "is_depot": False},
        {"index": 5, "original_id": "C5", "x": 6.0, "y": -5.0, "demand": 7, "is_depot": False},
        {"index": 6, "original_id": "C6", "x": -1.0, "y": -6.0, "demand": 5, "is_depot": False},
        {"index": 7, "original_id": "C7", "x": -7.0, "y": -3.0, "demand": 9, "is_depot": False},
    ],
    "baseline_routes": [
        {"vehicle_index": 0, "stops": [0, 1, 5, 0]},
        {"vehicle_index": 1, "stops": [0, 4, 7, 0]},
        {"vehicle_index": 2, "stops": [0, 2, 3, 6, 0]},
    ],
    "aco_routes": [
        {"vehicle_index": 0, "stops": [0, 1, 2, 3, 0]},
        {"vehicle_index": 1, "stops": [0, 4, 5, 0]},
        {"vehicle_index": 2, "stops": [0, 6, 7, 0]},
    ],
    "pheromone_edges": [
        [0, 1, 0.85], [1, 2, 0.92], [2, 3, 0.88], [3, 0, 0.78],
        [0, 4, 0.81], [4, 5, 0.90], [5, 0, 0.83],
        [0, 6, 0.74], [6, 7, 0.86], [7, 0, 0.77],
        [1, 5, 0.14], [4, 7, 0.12],
    ],
    "masked_demo_nodes": [4, 7],
    "anchor_node": 1,
}


def compute_sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    with manifest_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def resolve_trace_payload(
    shot_spec: dict[str, Any],
    trace_dir: Path | None = None,
) -> tuple[dict[str, Any], str, str | None]:
    """Resolve instance/route/pheromone data from artifacts, or return labeled preview."""
    trace_source = shot_spec.get("trace_source", {})
    candidate_paths: list[Path] = []
    if trace_dir is not None and trace_source.get("artifact_path"):
        candidate_paths.append(trace_dir / Path(trace_source["artifact_path"]).name)
    for key in ("artifact_path", "fallback_offline_path"):
        rel = trace_source.get(key)
        if rel:
            candidate_paths.append(REPO_ROOT / rel)

    for path in candidate_paths:
        if path.exists() and path.is_file():
            raw = path.read_bytes()
            parsed = json.loads(raw.decode("utf-8"))
            normalized, used_preview_fallback = _extract_scene_data(parsed, shot_spec)
            provenance = (
                "SYNTHETIC_PARTIAL_PREVIEW_FALLBACK"
                if used_preview_fallback
                else "ARTIFACT_TRACE"
            )
            return normalized, provenance, str(path.relative_to(REPO_ROOT))

    return dict(STANDALONE_PREVIEW_INSTANCE), "SYNTHETIC_STANDALONE_GEOMETRY_PREVIEW", None


def _extract_scene_data(
    parsed: dict[str, Any], shot_spec: dict[str, Any]
) -> tuple[dict[str, Any], bool]:
    """Normalize solver RunResult/Trace bundle into scene geometry coordinates & edges."""
    if "traces" in parsed and isinstance(parsed["traces"], dict):
        trace_id = shot_spec.get("trace_source", {}).get("trace_id", "")
        if trace_id in parsed["traces"]:
            parsed = parsed["traces"][trace_id]
        elif parsed["traces"]:
            first_key = sorted(parsed["traces"].keys())[0]
            parsed = parsed["traces"][first_key]

    used_preview_fallback = False
    instance = parsed.get("instance", parsed)
    raw_nodes = instance.get("nodes")
    if isinstance(raw_nodes, list) and raw_nodes:
        nodes = raw_nodes
    else:
        nodes = STANDALONE_PREVIEW_INSTANCE["nodes"]
        used_preview_fallback = True
    capacity = float(instance.get("capacity", 20.0))

    best_sol = parsed.get("best_solution") or {}
    if best_sol.get("routes"):
        aco_routes = best_sol["routes"]
    elif parsed.get("aco_routes"):
        aco_routes = parsed["aco_routes"]
    else:
        aco_routes = STANDALONE_PREVIEW_INSTANCE["aco_routes"]
        used_preview_fallback = True

    baseline_routes = (
        parsed.get("baseline_solution", {}).get("routes")
        or parsed.get("baseline_routes")
        or aco_routes
    )

    pheromone_edges: list[list[Any]] = []
    top_edges = parsed.get("final_pheromone_top_edges")
    if isinstance(top_edges, list) and top_edges:
        max_tau = max(float(e.get("tau", 1.0)) for e in top_edges) or 1.0
        for edge in top_edges:
            pheromone_edges.append([int(edge["u"]), int(edge["v"]), float(edge["tau"]) / max_tau])
    elif isinstance(parsed.get("final_pheromone_matrix"), list):
        mat = parsed["final_pheromone_matrix"]
        max_tau = max((float(v) for row in mat for v in row), default=1.0) or 1.0
        n = len(mat)
        for i in range(n):
            for j in range(i + 1, n):
                norm = float(mat[i][j]) / max_tau
                if norm > 0.08:
                    pheromone_edges.append([i, j, norm])
    else:
        pheromone_edges = STANDALONE_PREVIEW_INSTANCE["pheromone_edges"]
        used_preview_fallback = True

    return (
        {
            "schema_version": parsed.get("schema_version", "1.0"),
            "id": instance.get("id", "artifact_instance"),
            "name": instance.get("name", "Artifact Instance"),
            "capacity": capacity,
            "nodes": nodes,
            "baseline_routes": baseline_routes,
            "aco_routes": aco_routes,
            "pheromone_edges": pheromone_edges,
            "masked_demo_nodes": parsed.get("masked_demo_nodes", [4, 7]),
            "anchor_node": parsed.get("anchor_node", 1),
        },
        used_preview_fallback,
    )


def _reset_empty_scene() -> Any:
    """Clear active Blender scene cleanly before constructing a shot."""
    if bpy is None:
        raise RuntimeError("Blender `bpy` is required to reset or build scenes.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def _node_world_lookup(
    nodes: list[dict[str, Any]], bounds: city_assets.CoordBounds
) -> dict[int, tuple[float, float, float]]:
    return {
        int(n["index"]): city_assets.coord_to_world(float(n["x"]), float(n["y"]), bounds, z=0.0)
        for n in nodes
        if n.get("x") is not None and n.get("y") is not None
    }


def _configure_render_defaults(scene: Any, manifest: dict[str, Any], shot_spec: dict[str, Any]) -> None:
    res_w, res_h = manifest.get("master_resolution", [1920, 1080])
    f_start, f_end = shot_spec.get("frame_range", [1, 192])
    scene.render.resolution_x = int(res_w)
    scene.render.resolution_y = int(res_h)
    scene.render.resolution_percentage = 100
    scene.render.fps = int(shot_spec.get("fps", manifest.get("fps", 24)))
    scene.frame_start = int(f_start)
    scene.frame_end = int(f_end)

    # Prefer EEVEE Next (Blender 4.2+/5.x) with fallback to classic EEVEE.
    engine_names = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in engine_names:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in engine_names:
        scene.render.engine = "BLENDER_EEVEE"

    scene.view_settings.view_transform = "AgX" if "AgX" in {
        i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items
    } else "Filmic"
    scene.view_settings.look = "None"


def _build_base_city_stage(
    scene: Any,
    scene_data: dict[str, Any],
    shot_spec: dict[str, Any],
    detail: str = "high",
    pin_states: dict[int, str] | None = None,
) -> tuple[dict[int, tuple[float, float, float]], Any]:
    """Construct shared obsidian plinth, blocks, depot, customer pins, lighting, and camera."""
    nodes = scene_data["nodes"]
    bounds = city_assets.compute_bounds(nodes)
    world_pos = _node_world_lookup(nodes, bounds)

    env_col = city_assets.ensure_collection("01_Environment")
    city_col = city_assets.ensure_collection("02_City_Nodes")
    cam_col = city_assets.ensure_collection("04_Camera_Lights")

    materials.configure_world_atmosphere(scene, enable_subtle_haze=False)
    city_assets.build_city_base_slab(env_col, span=32.0)
    city_assets.build_city_blocks(
        env_col, list(world_pos.values()), seed=42, detail=detail
    )

    depot_pos = world_pos.get(0, (0.0, 0.0, 0.0))
    city_assets.build_depot_monolith(city_col, depot_pos)
    demand_max = max((float(n.get("demand", 1.0)) for n in nodes if not n.get("is_depot")), default=1.0)
    city_assets.build_customer_pins(
        city_col, nodes, bounds, demand_max=demand_max, state_by_index=pin_states
    )

    cam_spec = shot_spec["camera"]
    f_start, f_end = shot_spec["frame_range"]
    city_assets.build_camera_rig(
        cam_col,
        name=f"Camera_{shot_spec['shot_id']}",
        start_pos=cam_spec["start_pos"],
        end_pos=cam_spec["end_pos"],
        target_pos=cam_spec["target_pos"],
        lens_mm=cam_spec["lens_mm"],
        frame_start=f_start,
        frame_end=f_end,
    )
    city_assets.build_three_point_lighting(cam_col)
    return world_pos, city_col


def _place_route_geometry(
    world_pos: dict[int, tuple[float, float, float]],
    routes: list[dict[str, Any]],
    is_baseline: bool = False,
    spawn_trucks: bool = True,
) -> None:
    route_col = city_assets.ensure_collection("03_Routes_Pheromones")
    for r_idx, route in enumerate(routes):
        stops = [int(s) for s in route.get("stops", [])]
        pts = [world_pos[s] for s in stops if s in world_pos]
        if len(pts) < 2:
            continue
        v_idx = int(route.get("vehicle_index", r_idx))
        city_assets.build_route_path(
            route_col,
            name=f"{'Baseline' if is_baseline else 'ACO'}_Route_{v_idx:02d}",
            points_3d=pts,
            vehicle_index=v_idx,
            is_baseline=is_baseline,
        )
        if spawn_trucks:
            p0, p1 = pts[0], pts[1]
            mid = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.05)
            heading = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            city_assets.build_stylized_truck(
                route_col, f"Truck_V{v_idx:02d}", mid, heading, vehicle_index=v_idx
            )


def _place_pheromone_layer(
    world_pos: dict[int, tuple[float, float, float]],
    edges: list[list[Any]],
) -> None:
    phero_col = city_assets.ensure_collection("03_Routes_Pheromones")
    for idx, (u, v, tau_norm) in enumerate(edges):
        if int(u) in world_pos and int(v) in world_pos:
            city_assets.build_pheromone_tube(
                phero_col,
                name=f"PheromoneEdge_{idx:03d}_{u}_{v}",
                p0=world_pos[int(u)],
                p1=world_pos[int(v)],
                tau_norm=float(tau_norm),
            )


def build_single_shot(
    shot_spec: dict[str, Any],
    manifest: dict[str, Any],
    scene_data: dict[str, Any],
    provenance_tag: str,
    source_rel_path: str | None,
    output_dir: Path,
) -> Path:
    """Construct and save one complete Blender .blend shot and provenance JSON."""
    if bpy is None:
        raise RuntimeError("Cannot execute build_single_shot outside Blender.")

    shot_id = shot_spec["shot_id"]
    scene = _reset_empty_scene()
    _configure_render_defaults(scene, manifest, shot_spec)

    if shot_id == "shot_01_city_wakes":
        world_pos, _ = _build_base_city_stage(scene, scene_data, shot_spec)
        depot = world_pos.get(0, (0.0, 0.0, 0.0))
        fleet_col = city_assets.ensure_collection("03_Routes_Pheromones")
        for v_idx in range(3):
            city_assets.build_stylized_truck(
                fleet_col,
                f"ParkedTruck_V{v_idx:02d}",
                (depot[0] + 0.85 * (v_idx - 1), depot[1] - 0.9, 0.05),
                heading_rad=math.pi * 0.5,
                vehicle_index=v_idx,
            )

    elif shot_id == "shot_02_problem_overhead":
        world_pos, _ = _build_base_city_stage(scene, scene_data, shot_spec)
        _place_route_geometry(world_pos, scene_data["baseline_routes"], is_baseline=True)

    elif shot_id == "shot_03_macro_ant_fork":
        # Illustrative biological metaphor stage: macro fork with stylized ant explorers.
        env_col = city_assets.ensure_collection("01_Environment")
        meta_col = city_assets.ensure_collection("03_Illustrative_Metaphor")
        cam_col = city_assets.ensure_collection("04_Camera_Lights")
        materials.configure_world_atmosphere(scene, enable_subtle_haze=False)
        city_assets.build_city_base_slab(env_col, span=22.0)
        nest = (-3.5, 0.0, 0.0)
        fork_a = (0.0, 1.8, 0.0)
        fork_b = (0.5, -2.6, 0.0)
        food = (4.2, 0.0, 0.0)
        city_assets.build_depot_monolith(meta_col, nest, beacon_height=0.9)
        city_assets.build_pheromone_tube(meta_col, "Metaphor_ShortBranch_01", nest, fork_a, 0.92)
        city_assets.build_pheromone_tube(meta_col, "Metaphor_ShortBranch_02", fork_a, food, 0.92)
        city_assets.build_pheromone_tube(meta_col, "Metaphor_LongBranch_01", nest, fork_b, 0.25)
        city_assets.build_pheromone_tube(meta_col, "Metaphor_LongBranch_02", fork_b, food, 0.25)
        city_assets.build_stylized_ant_explorer(meta_col, "ExplorerAnt_01", (-1.8, 0.9, 0.05), 0.45)
        city_assets.build_stylized_ant_explorer(meta_col, "ExplorerAnt_02", (1.8, 1.0, 0.05), -0.40)
        city_assets.build_stylized_ant_explorer(meta_col, "ExplorerAnt_03", (-1.5, -1.3, 0.05), -0.58)
        cam_spec = shot_spec["camera"]
        f_start, f_end = shot_spec["frame_range"]
        city_assets.build_camera_rig(
            cam_col, f"Camera_{shot_id}", cam_spec["start_pos"], cam_spec["end_pos"],
            cam_spec["target_pos"], cam_spec["lens_mm"], f_start, f_end,
        )
        city_assets.build_three_point_lighting(cam_col)

    elif shot_id == "shot_04_capacity_decision":
        masked = set(scene_data.get("masked_demo_nodes", []))
        anchor = int(scene_data.get("anchor_node", 1))
        states = {
            int(n["index"]): ("masked" if int(n["index"]) in masked else ("served" if int(n["index"]) == anchor else "active"))
            for n in scene_data["nodes"]
            if not n.get("is_depot")
        }
        world_pos, _ = _build_base_city_stage(scene, scene_data, shot_spec, pin_states=states)
        cand_col = city_assets.ensure_collection("03_Routes_Pheromones")
        p_anchor = world_pos.get(anchor, (0.0, 0.0, 0.0))
        for idx, p_other in world_pos.items():
            if idx in (0, anchor):
                continue
            if idx in masked:
                city_assets.build_muted_candidate_edge(cand_col, f"MaskedEdge_{anchor}_{idx}", p_anchor, p_other)
            else:
                city_assets.build_pheromone_tube(cand_col, f"FeasibleEdge_{anchor}_{idx}", p_anchor, p_other, 0.78)

    elif shot_id == "shot_05_pheromone_evaporation":
        world_pos, _ = _build_base_city_stage(scene, scene_data, shot_spec)
        _place_pheromone_layer(world_pos, scene_data["pheromone_edges"])

    elif shot_id in ("shot_06_fleet_convergence", "shot_08_your_turn"):
        states = {int(n["index"]): "served" for n in scene_data["nodes"] if not n.get("is_depot")}
        world_pos, _ = _build_base_city_stage(scene, scene_data, shot_spec, pin_states=states)
        _place_pheromone_layer(world_pos, scene_data["pheromone_edges"])
        _place_route_geometry(world_pos, scene_data["aco_routes"], is_baseline=False)

    elif shot_id == "shot_07_evidence_comparison":
        world_pos, _ = _build_base_city_stage(scene, scene_data, shot_spec, detail="low")
        _place_route_geometry(world_pos, scene_data["aco_routes"], is_baseline=False, spawn_trucks=False)

    else:
        raise ValueError(f"Unknown shot_id in manifest: {shot_id!r}")

    output_dir.mkdir(parents=True, exist_ok=True)
    blend_path = output_dir / f"{shot_id}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    meta_path = output_dir / f"{shot_id}.meta.json"
    meta_payload = {
        "shot_id": shot_id,
        "blend_file": str(blend_path.relative_to(REPO_ROOT)),
        "provenance": provenance_tag,
        "trace_source_path": source_rel_path,
        "is_illustrative_metaphor": bool(shot_spec["trace_source"].get("is_illustrative_metaphor")),
        "manifest_sha256": compute_sha256_bytes((REPO_ROOT / "studio/manifest.json").read_bytes()),
    }
    meta_path.write_text(json.dumps(meta_payload, indent=2), encoding="utf-8")
    return blend_path


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = argv[1:]
    parser = argparse.ArgumentParser(description="Build procedural PHEROMONE Blender shots.")
    parser.add_argument("--manifest", type=Path, default=REPO_ROOT / "studio/manifest.json")
    parser.add_argument("--shots", default="all", help="Comma-separated shot IDs or 'all'")
    parser.add_argument("--trace-dir", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "studio/scenes")
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate manifest, trace resolution, and geometry coordinate mapping without Blender.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv)
    manifest = load_manifest(args.manifest)
    all_shots = manifest["shots"]
    if args.shots != "all":
        selected_ids = {s.strip() for s in args.shots.split(",") if s.strip()}
        shots = [s for s in all_shots if s["shot_id"] in selected_ids]
    else:
        shots = all_shots

    if not shots:
        print("[studio.build_shots] No matching shots found.", file=sys.stderr)
        return 1

    if args.validate_only or bpy is None:
        print(
            json.dumps(
                {
                    "mode": "validate_only" if args.validate_only else "no_blender_runtime",
                    "blender_available": bpy is not None,
                    "manifest_shots": len(shots),
                    "resolved": [
                        {
                            "shot_id": s["shot_id"],
                            "provenance": resolve_trace_payload(s, args.trace_dir)[1],
                            "source_path": resolve_trace_payload(s, args.trace_dir)[2],
                            "world_bounds_span": round(
                                city_assets.compute_bounds(resolve_trace_payload(s, args.trace_dir)[0]["nodes"]).max_span,
                                4,
                            ),
                        }
                        for s in shots
                    ],
                },
                indent=2,
            )
        )
        return 0 if args.validate_only else 2

    for shot_spec in shots:
        scene_data, provenance_tag, source_rel = resolve_trace_payload(shot_spec, args.trace_dir)
        out_blend = build_single_shot(
            shot_spec, manifest, scene_data, provenance_tag, source_rel, args.output_dir
        )
        print(f"[studio.build_shots] Built {shot_spec['shot_id']} -> {out_blend} ({provenance_tag})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
