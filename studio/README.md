# PHEROMONE Studio — Procedural Scene Builders & Media Pipeline

> **Blender Execution Status (`ADR-003`): `UNEXECUTED_BLENDER_MISSING`**  
> Host inspection confirmed `blender.exe` is **not installed** on this Windows workstation (`Python 3.13.13`, `ffmpeg 8.1.2`, and `playwright 1.65.1` Chromium ARE installed).  
> Consequently, **zero `.blend` binary files and zero Blender-rendered frames/videos have been generated**. All Blender Python modules in `studio/` are syntactically verified, recipe-validated outside Blender, and ready for execution if Blender 4.x/5.x is installed. Browser-based WebGL media captures are handled by `studio/capture_webgl_media.py` and strictly labeled `webgl_playwright_capture`.

---

## 1. Directory Inventory

| File | Purpose | Host Execution State |
|---|---|---|
| [`studio/manifest.json`](manifest.json) | 8-shot storyboard (`66s`, `1584` frames @ `24 fps`), camera rigs, safe areas, HTML cue bindings, teaser cut | Verified valid JSON |
| [`studio/materials.py`](materials.py) | Procedural Blender `Principled BSDF` shader builders (sRGB-to-linear calibrated palette) | Syntax-verified (`py_compile`); requires `bpy` at render time |
| [`studio/city_assets.py`](city_assets.py) | Procedural plinth, collision-checked city blocks, depot beacon, demand pins, stylized trucks, Shot 03 ant explorer silhouette, pheromone tubes, piecewise-linear routes | Syntax-verified (`py_compile`); coordinate math verified standalone |
| [`studio/build_shots.py`](build_shots.py) | Builds `.blend` scenes from `manifest.json` + trace JSON artifacts (with labeled standalone preview fallback) | Verified via `--validate-only`; Blender `.blend` export unexecuted |
| [`studio/render_pipeline.py`](render_pipeline.py) | SHA-256 hash cache, static hold-frame trimming, Blender EEVEE launcher, `ffmpeg` H.264/VP9/9:16 encoder | Verified via `--dry-run`; safely reports `UNEXECUTED_BLENDER_MISSING` |
| [`studio/capture_webgl_media.py`](capture_webgl_media.py) | Real Playwright (`1.65.1`) + `ffmpeg` (`8.1.2`) capture script driving `/present?chapter=N` & `/` routes | Ready for Phase 3 execution against `http://127.0.0.1:4173` |

---

## 2. Storyboard Overview (8 Shots, 66 Seconds @ 24 fps)

| # | `shot_id` | Duration | Frames | Provenance Mode | Purpose |
|---|---|---|---|---|---|
| 1 | `shot_01_city_wakes` | 8s | 1–192 | `COMPUTED_INSTANCE_LAYOUT` | Obsidian city plinth wakes; depot beacon & demand pins initialize |
| 2 | `shot_02_problem_overhead` | 8s | 1–192 | `VALIDATED_BASELINE_SOLUTION` | Overhead reveal of Nearest Neighbor crossing arcs & capacity coupling |
| 3 | `shot_03_macro_ant_fork` | 8s | 1–192 | `ILLUSTRATIVE_BIOLOGICAL_METAPHOR` | Close-up ant explorers branching across short/long trails (explicit metaphor) |
| 4 | `shot_04_capacity_decision` | 10s | 1–240 | `RECORDED_TRACE_STEP` | Frozen junction step: muted infeasible nodes (`q_j > Q_rem`) vs roulette `p_ij` |
| 5 | `shot_05_pheromone_evaporation` | 8s | 1–192 | `RECORDED_PHEROMONE_MATRIX` | Pheromone mint trail thickness/glow separated from best-route layer |
| 6 | `shot_06_fleet_convergence` | 9s | 1–216 | `VALIDATED_RUN_COMPARISON` | Ascending reveal of Hybrid ACO + 2-opt/relocate routes vs baseline |
| 7 | `shot_07_evidence_comparison` | 9s | 1–216 | `REPRODUCIBLE_BENCHMARK_ARTIFACTS` | Multi-seed convergence bands, Pareto trade-offs, and honest limitations |
| 8 | `shot_08_your_turn` | 6s | 1–144 | `VALIDATED_RUN_FINALE` | Final pull-back to launch `/lab`, `/research`, and reproducible artifacts |

Master aspect ratio: `1920x1080` (`16:9`). Vertical adaptation (`1080x1920`, `9:16`) crops cleanly inside the central `608px`-wide horizontal action zone with `220px` top / `280px` bottom HTML title clearance.

---

## 3. Commands Reference

### Standalone Checks (No Blender Required)
```powershell
python -m py_compile studio\*.py
python -m json.tool studio\manifest.json > $null
python studio\build_shots.py --validate-only
python studio\render_pipeline.py --dry-run
```

### Blender Execution (When Blender 4.x / 5.x Is Installed)
```powershell
# Build all 8 .blend scenes from real trace artifacts:
blender --background --python studio\build_shots.py -- --manifest studio\manifest.json --shots all --trace-dir artifacts\traces

# Render hash-cached EEVEE frames + encode H.264 MP4 & VP9 WebM via ffmpeg:
python studio\render_pipeline.py --quality preview --shots shot_01_city_wakes
python studio\render_pipeline.py --quality master --shots all --resume
```

### WebGL + Playwright + ffmpeg Capture (Active Host Pipeline)
Start the production frontend preview server (`npm run preview -- --port 4173` inside `web/`), then capture crisp WebGL posters and optional clips:
```powershell
# Capture 1920x1080 WebGL posters for all 8 chapters + desktop/mobile route checks:
python studio\capture_webgl_media.py --base-url http://127.0.0.1:4173 --mode posters

# Capture posters + H.264 MP4 / VP9 WebM clips + 16:9 & 9:16 teaser cuts:
python studio\capture_webgl_media.py --base-url http://127.0.0.1:4173 --mode full --build-teaser
```
All files written under `studio/renders/webgl/` include SHA-256 checksums and `"provenance": "webgl_playwright_capture"`, `"blender_rendered": false` in `studio/renders/webgl/capture_manifest.json`.

---

## 4. Visual Tokens & Asset Attribution

- **Palette**: Obsidian `#080C12`, Graphite `#152330`, Pheromone Mint `#38E8B0`, Electric Blue `#5CB8FF`, Amber `#FFAD5C`, Ivory `#EDEFE9`, Muted Slate `#4A5A6B`.
- **Attribution**: Procedural scene architecture and manifest-driven staging inspired by [`CertifiedCodeBoy/Robotics-project`](https://github.com/CertifiedCodeBoy/Robotics-project) (commit `dc8062817fd6ebf587fd0ab2c3a766510c0228da`, `ADR-002`). Zero external meshes, textures, code, or copyrighted audio are copied; every geometry builder in `city_assets.py` and shader helper in `materials.py` is original Python code.
