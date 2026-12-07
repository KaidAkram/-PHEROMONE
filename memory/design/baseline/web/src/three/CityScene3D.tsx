import { useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Html, Line, OrbitControls } from '@react-three/drei';
import * as THREE from 'three';
import {
  getRouteStyle,
  type CandidatesScoredPayload,
  type EdgePheromone,
  type Instance,
  type QualityPreset,
  type RouteDetail,
} from '../contracts/types';
import { RouteMap2D } from '../components/RouteMap2D';
import { WebGLErrorBoundary, detectWebGLSupport } from '../components/WebGLErrorBoundary';

export type CameraMode = 'narrative' | 'orbit' | 'overhead';
export type SceneMode = 'city' | 'macro_ants';

export interface CityScene3DProps {
  instance: Instance;
  routes: number[][];
  routeDetails?: RouteDetail[];
  pheromoneEdges?: EdgePheromone[];
  candidates?: CandidatesScoredPayload | null;
  selectedNode?: number | null;
  onSelectNode?: (index: number) => void;
  quality: QualityPreset;
  cameraMode?: CameraMode;
  sceneMode?: SceneMode;
  narrativePose?: { position: [number, number, number]; target: [number, number, number] };
  showDepotCustomers?: boolean;
  showRoutes?: boolean;
  showPheromone?: boolean;
  showDemandLabels?: boolean;
  showRejectedCandidates?: boolean;
  showCityDecoration?: boolean;
  showVehicles?: boolean;
  pheromoneScale?: 'linear' | 'log';
  truckSpeed?: number;
  animateVehicles?: boolean;
  reducedMotion?: boolean;
  height?: number | string;
  onFpsSample?: (fps: number) => void;
  title?: string;
}

interface Vec2 {
  x: number;
  z: number;
}

function projectNodesToWorld(instance: Instance, span = 18): Vec2[] {
  const hasCoords = instance.nodes.every((n) => n.x != null && n.y != null);
  const raw = hasCoords
    ? instance.nodes.map((n) => ({ x: n.x as number, y: n.y as number }))
    : instance.nodes.map((_, idx) => {
        if (idx === 0) return { x: 0, y: 0 };
        const a = ((idx - 1) / Math.max(1, instance.nodes.length - 1)) * Math.PI * 2;
        return { x: Math.cos(a) * 50, y: Math.sin(a) * 50 };
      });

  let minX = Infinity,
    maxX = -Infinity,
    minY = Infinity,
    maxY = -Infinity;
  for (const p of raw) {
    minX = Math.min(minX, p.x);
    maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y);
    maxY = Math.max(maxY, p.y);
  }
  const cx = (minX + maxX) / 2;
  const cy = (minY + maxY) / 2;
  const maxSpan = Math.max(1e-3, maxX - minX, maxY - minY);
  const scale = span / maxSpan;
  return raw.map((p) => ({
    x: (p.x - cx) * scale,
    z: -(p.y - cy) * scale,
  }));
}

function seededRand(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function ArchitecturalBuildings({
  nodePoints,
  count,
}: {
  nodePoints: Vec2[];
  count: number;
}) {
  const meshRef = useRef<THREE.InstancedMesh | null>(null);

  const transforms = useMemo(() => {
    const rand = seededRand(20261202);
    const list: { x: number; z: number; w: number; d: number; h: number }[] = [];
    let attempts = 0;
    while (list.length < count && attempts < count * 12) {
      attempts++;
      const gx = Math.round((rand() - 0.5) * 24) * 1.15;
      const gz = Math.round((rand() - 0.5) * 24) * 1.15;
      if (Math.abs(gx) > 13 || Math.abs(gz) > 13) continue;
      const tooClose = nodePoints.some((np) => Math.hypot(np.x - gx, np.z - gz) < 1.35);
      if (tooClose) continue;
      const distFromCenter = Math.hypot(gx, gz);
      const h = Math.max(0.35, (1.6 - distFromCenter * 0.06) * (0.4 + rand() * 1.35));
      list.push({
        x: gx,
        z: gz,
        w: 0.48 + rand() * 0.42,
        d: 0.48 + rand() * 0.42,
        h,
      });
    }
    return list;
  }, [nodePoints, count]);

  // Single merged quad-edge BufferGeometry (12 architectural edges per block, zero diagonal triangle lines)
  const edgesGeometry = useMemo(() => {
    const verts: number[] = [];
    for (const b of transforms) {
      const hw = b.w / 2;
      const hd = b.d / 2;
      const x0 = b.x - hw;
      const x1 = b.x + hw;
      const y0 = 0.01;
      const y1 = b.h + 0.005;
      const z0 = b.z - hd;
      const z1 = b.z + hd;
      const segs = [
        // Top quad
        x0, y1, z0, x1, y1, z0,
        x1, y1, z0, x1, y1, z1,
        x1, y1, z1, x0, y1, z1,
        x0, y1, z1, x0, y1, z0,
        // Vertical corner pillars
        x0, y0, z0, x0, y1, z0,
        x1, y0, z0, x1, y1, z0,
        x1, y0, z1, x1, y1, z1,
        x0, y0, z1, x0, y1, z1,
      ];
      verts.push(...segs);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    return geo;
  }, [transforms]);

  useEffect(() => {
    return () => {
      edgesGeometry.dispose();
    };
  }, [edgesGeometry]);

  useEffect(() => {
    const mesh = meshRef.current;
    if (!mesh) return;
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    transforms.forEach((b, idx) => {
      dummy.position.set(b.x, b.h / 2, b.z);
      dummy.scale.set(b.w, b.h, b.d);
      dummy.updateMatrix();
      mesh.setMatrixAt(idx, dummy.matrix);
      const shade = 0.08 + (idx % 5) * 0.018;
      color.setRGB(shade * 0.68, shade * 1.0, shade * 1.65);
      mesh.setColorAt(idx, color);
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [transforms]);

  if (transforms.length === 0) return null;

  return (
    <group>
      <instancedMesh ref={meshRef} args={[undefined, undefined, transforms.length]} receiveShadow castShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial roughness={0.72} metalness={0.28} />
      </instancedMesh>
      <lineSegments geometry={edgesGeometry}>
        <lineBasicMaterial color="#6C92F4" transparent opacity={0.34} />
      </lineSegments>
    </group>
  );
}

function DeliveryTruck({
  points,
  segmentDistances,
  color,
  phaseOffset,
  speed,
  animate,
}: {
  points: THREE.Vector3[];
  segmentDistances: number[];
  color: string;
  phaseOffset: number;
  speed: number;
  animate: boolean;
}) {
  const groupRef = useRef<THREE.Group | null>(null);
  const progressRef = useRef(phaseOffset % 1);

  const cumDist = useMemo(() => {
    const segs =
      segmentDistances.length === points.length - 1
        ? segmentDistances
        : points.slice(0, -1).map((p, i) => p.distanceTo(points[i + 1]));
    const cum: number[] = [0];
    let total = 0;
    for (const s of segs) {
      total += Math.max(s, 0.001);
      cum.push(total);
    }
    return { cum, total: Math.max(total, 0.001) };
  }, [points, segmentDistances]);

  useFrame((_, delta) => {
    const g = groupRef.current;
    if (!g || points.length < 2) return;
    if (animate) {
      progressRef.current = (progressRef.current + delta * 0.065 * speed) % 1;
    }
    const targetDist = progressRef.current * cumDist.total;
    let segIdx = 0;
    while (segIdx < cumDist.cum.length - 2 && cumDist.cum[segIdx + 1] < targetDist) {
      segIdx++;
    }
    const segStart = cumDist.cum[segIdx];
    const segEnd = cumDist.cum[segIdx + 1];
    const alpha = Math.max(0, Math.min(1, (targetDist - segStart) / Math.max(1e-4, segEnd - segStart)));
    const a = points[segIdx];
    const b = points[segIdx + 1];
    g.position.lerpVectors(a, b, alpha);
    g.position.y = 0.28;
    const dx = b.x - a.x;
    const dz = b.z - a.z;
    if (Math.hypot(dx, dz) > 1e-4) {
      g.rotation.y = Math.atan2(dx, dz);
    }
  });

  return (
    <group ref={groupRef}>
      {/* Stylized Truck Cargo Box + Cab */}
      <mesh position={[0, 0.08, -0.06]}>
        <boxGeometry args={[0.26, 0.2, 0.42]} />
        <meshStandardMaterial color="#EDEFE9" roughness={0.35} metalness={0.2} />
      </mesh>
      <mesh position={[0, 0.05, 0.21]}>
        <boxGeometry args={[0.23, 0.14, 0.14]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.65} roughness={0.3} />
      </mesh>
    </group>
  );
}

function MacroAntMetaphor({ animate }: { animate: boolean }) {
  const antsRef = useRef<THREE.Group | null>(null);

  const branches = useMemo(() => {
    const upper = [
      new THREE.Vector3(-8, 0.1, 0),
      new THREE.Vector3(-4, 0.12, -1.2),
      new THREE.Vector3(0, 0.14, -3.1),
      new THREE.Vector3(4, 0.12, -2.0),
      new THREE.Vector3(8, 0.1, 0),
    ];
    const lower = [
      new THREE.Vector3(-8, 0.1, 0),
      new THREE.Vector3(-3, 0.12, 2.5),
      new THREE.Vector3(1, 0.12, 4.4),
      new THREE.Vector3(5, 0.12, 2.8),
      new THREE.Vector3(8, 0.1, 0),
    ];
    return {
      upperPts: new THREE.CatmullRomCurve3(upper).getPoints(48),
      lowerPts: new THREE.CatmullRomCurve3(lower).getPoints(48),
    };
  }, []);

  useFrame(({ clock }) => {
    if (!antsRef.current || !animate) return;
    const t = clock.getElapsedTime();
    antsRef.current.children.forEach((child, idx) => {
      const useUpper = idx % 4 !== 0; // Positive feedback concentrates 75% on shorter upper branch
      const pts = useUpper ? branches.upperPts : branches.lowerPts;
      const u = ((t * 0.16 + idx * 0.13) % 1);
      const posIdx = Math.min(pts.length - 2, Math.floor(u * (pts.length - 1)));
      const frac = u * (pts.length - 1) - posIdx;
      const p = new THREE.Vector3().lerpVectors(pts[posIdx], pts[posIdx + 1], frac);
      child.position.set(p.x, 0.22, p.z);
      const dx = pts[posIdx + 1].x - pts[posIdx].x;
      const dz = pts[posIdx + 1].z - pts[posIdx].z;
      child.rotation.y = Math.atan2(dx, dz);
    });
  });

  return (
    <group>
      {/* Nest & Food Source */}
      <mesh position={[-8, 0.35, 0]}>
        <cylinderGeometry args={[0.9, 1.3, 0.65, 24]} />
        <meshStandardMaterial color="#152330" roughness={0.8} />
      </mesh>
      <mesh position={[8, 0.35, 0]}>
        <octahedronGeometry args={[0.75, 0]} />
        <meshStandardMaterial color="#38E8B0" emissive="#38E8B0" emissiveIntensity={0.6} />
      </mesh>

      {/* Reinforced short path vs fading long detour */}
      <Line points={branches.upperPts} color="#38E8B0" lineWidth={5} transparent opacity={0.92} />
      <Line points={branches.lowerPts} color="#FFAD5C" lineWidth={1.8} transparent opacity={0.38} dashed dashSize={0.4} gapSize={0.25} />

      {/* Stylized 3-segment Ant Explorers */}
      <group ref={antsRef}>
        {Array.from({ length: 12 }, (_, idx) => (
          <group key={idx}>
            <mesh position={[0, 0, -0.18]}>
              <sphereGeometry args={[0.14, 10, 10]} />
              <meshStandardMaterial color="#FFAD5C" emissive="#FFAD5C" emissiveIntensity={0.75} />
            </mesh>
            <mesh position={[0, 0.02, 0]}>
              <sphereGeometry args={[0.09, 10, 10]} />
              <meshStandardMaterial color="#EDEFE9" />
            </mesh>
            <mesh position={[0, 0.02, 0.15]}>
              <sphereGeometry args={[0.1, 10, 10]} />
              <meshStandardMaterial color="#FFAD5C" />
            </mesh>
          </group>
        ))}
      </group>
    </group>
  );
}

function CameraAndPerfRig({
  cameraMode,
  narrativePose,
  reducedMotion,
  onFpsSample,
}: {
  cameraMode: CameraMode;
  narrativePose?: { position: [number, number, number]; target: [number, number, number] };
  reducedMotion: boolean;
  onFpsSample?: (fps: number) => void;
}) {
  const { camera } = useThree();
  const targetVec = useMemo(() => new THREE.Vector3(), []);
  const posVec = useMemo(() => new THREE.Vector3(), []);
  const frameStats = useRef({ frames: 0, elapsed: 0 });

  useFrame((_, delta) => {
    frameStats.current.frames += 1;
    frameStats.current.elapsed += delta;
    if (frameStats.current.elapsed >= 1.0) {
      onFpsSample?.(Math.round(frameStats.current.frames / frameStats.current.elapsed));
      frameStats.current.frames = 0;
      frameStats.current.elapsed = 0;
    }

    if (cameraMode === 'overhead') {
      posVec.set(0, 26, 0.01);
      targetVec.set(0, 0, 0);
      camera.position.lerp(posVec, reducedMotion ? 1 : 0.12);
      camera.lookAt(targetVec);
    } else if (cameraMode === 'narrative' && narrativePose) {
      posVec.set(...narrativePose.position);
      targetVec.set(...narrativePose.target);
      camera.position.lerp(posVec, reducedMotion ? 1 : 0.08);
      camera.lookAt(targetVec);
    }
  });

  if (cameraMode === 'orbit') {
    return <OrbitControls enableDamping dampingFactor={0.07} maxPolarAngle={Math.PI / 2.12} minDistance={6} maxDistance={38} />;
  }
  return null;
}

export function CityScene3D(props: CityScene3DProps) {
  const [webglOk, setWebglOk] = useState<boolean>(() => detectWebGLSupport());
  const worldPoints = useMemo(() => projectNodesToWorld(props.instance, 18), [props.instance]);

  const maxTau = useMemo(
    () => (props.pheromoneEdges ?? []).reduce((m, e) => Math.max(m, e.tau), 1e-12),
    [props.pheromoneEdges]
  );

  const candMap = useMemo(() => {
    const map = new Map<number, { feasible: boolean; reason: string | null }>();
    if (props.candidates) {
      for (const c of props.candidates.candidates) {
        map.set(c.node, { feasible: c.feasible, reason: c.mask_reason });
      }
    }
    return map;
  }, [props.candidates]);

  useEffect(() => {
    setWebglOk(detectWebGLSupport());
  }, []);

  if (props.quality === '2d' || !webglOk) {
    return (
      <div>
        {!webglOk && props.quality !== '2d' && (
          <div className="badge badge-amber" style={{ marginBottom: '0.5rem' }}>
            WebGL unavailable — automatic 2D accessible vector mode active
          </div>
        )}
        <RouteMap2D
          instance={props.instance}
          routes={props.routes}
          routeDetails={props.routeDetails}
          pheromoneEdges={props.pheromoneEdges}
          candidates={props.candidates}
          selectedNode={props.selectedNode}
          onSelectNode={props.onSelectNode}
          showDepotCustomers={props.showDepotCustomers}
          showRoutes={props.showRoutes}
          showPheromone={props.showPheromone}
          showDemandLabels={props.showDemandLabels}
          showRejectedCandidates={props.showRejectedCandidates}
          pheromoneScale={props.pheromoneScale}
          title={props.title}
          height={typeof props.height === 'number' ? props.height : 430}
        />
      </div>
    );
  }

  const dpr: [number, number] = props.quality === 'high' ? [1, 2] : props.quality === 'balanced' ? [1, 1.5] : [1, 1];
  const buildingCount = props.quality === 'high' ? 180 : props.quality === 'balanced' ? 110 : 48;
  const allowShadows = props.quality === 'high';
  const cameraMode = props.cameraMode ?? 'orbit';
  const animate = !(props.reducedMotion ?? false) && (props.animateVehicles ?? true);

  return (
    <WebGLErrorBoundary
      fallback={(err) => (
        <div>
          <div className="badge badge-amber" style={{ marginBottom: '0.5rem' }}>
            3D WebGL fallback ({err ?? 'context error'}) — 2D vector map active
          </div>
          <RouteMap2D
            instance={props.instance}
            routes={props.routes}
            pheromoneEdges={props.pheromoneEdges}
            candidates={props.candidates}
            selectedNode={props.selectedNode}
            onSelectNode={props.onSelectNode}
            height={typeof props.height === 'number' ? props.height : 430}
          />
        </div>
      )}
    >
      <div
          style={{
          position: 'relative',
          width: '100%',
          height: props.height ?? 460,
          borderRadius: 10,
          overflow: 'hidden',
          border: '1px solid rgba(148, 179, 255, 0.2)',
          background: '#070B14',
        }}
      >
        <Canvas
          shadows={allowShadows}
          dpr={dpr}
          camera={{
            position: props.narrativePose?.position ?? [15, 14, 17],
            fov: 40,
            near: 0.2,
            far: 140,
          }}
          gl={{ antialias: props.quality !== 'low', toneMapping: THREE.ACESFilmicToneMapping }}
        >
          <color attach="background" args={['#070B14']} />
          <fog attach="fog" args={['#070B14', 22, 62]} />

          <ambientLight intensity={0.54} color="#9CC4FF" />
          <directionalLight
            position={[14, 22, 12]}
            intensity={1.35}
            color="#EDEFE9"
            castShadow={allowShadows}
          />
          <pointLight position={[-10, 8, -10]} intensity={0.78} color="#38E8B0" />
          <pointLight position={[10, 6, 10]} intensity={0.55} color="#4F7BFF" />

          {/* Obsidian-Cobalt Architectural Plinth */}
          <mesh position={[0, -0.35, 0]} receiveShadow>
            <boxGeometry args={[28, 0.7, 28]} />
            <meshStandardMaterial color="#09101E" roughness={0.85} metalness={0.28} />
          </mesh>
          <gridHelper args={[26, 26, '#213B6B', '#111E36']} position={[0, 0.01, 0]} />

          {props.sceneMode === 'macro_ants' ? (
            <MacroAntMetaphor animate={animate} />
          ) : (
            <>
              {(props.showCityDecoration ?? true) && (
                <ArchitecturalBuildings nodePoints={worldPoints} count={buildingCount} />
              )}

              {/* Independent Pheromone Network Layer (y = 0.08) */}
              {(props.showPheromone ?? true) &&
                (props.pheromoneEdges ?? []).map((ed) => {
                  const a = worldPoints[ed.u];
                  const b = worldPoints[ed.v];
                  if (!a || !b) return null;
                  const ratio =
                    props.pheromoneScale === 'log'
                      ? Math.log10(1 + (9 * ed.tau) / maxTau)
                      : Math.min(1, ed.tau / maxTau);
                  if (ratio < 0.04) return null;
                  return (
                    <Line
                      key={`tau3d-${ed.u}-${ed.v}`}
                      points={[
                        [a.x, 0.08, a.z],
                        [b.x, 0.08, b.z],
                      ]}
                      color="#38E8B0"
                      lineWidth={1 + ratio * 3.8}
                      transparent
                      opacity={0.14 + ratio * 0.65}
                    />
                  );
                })}

              {/* Validated Piecewise Routes (y = 0.16) */}
              {(props.showRoutes ?? true) &&
                props.routes.map((stops, rIdx) => {
                  if (!stops.length) return null;
                  const st = getRouteStyle(rIdx);
                  const full = [0, ...stops, 0];
                  if (full.some((idx) => !worldPoints[idx])) return null;
                  const vecs = full.map((idx) => {
                    const wp = worldPoints[idx] ?? { x: 0, z: 0 };
                    return new THREE.Vector3(wp.x, 0.16, wp.z);
                  });
                  const segDists = props.routeDetails?.[rIdx]?.segment_distances ?? [];
                  return (
                    <group key={`r3d-${rIdx}`}>
                      <Line
                        points={vecs}
                        color={st.color}
                        lineWidth={2.4}
                        dashed={st.dashArray !== 'none'}
                        dashSize={0.5}
                        gapSize={0.25}
                      />
                      {(props.showVehicles ?? true) && (
                        <DeliveryTruck
                          points={vecs}
                          segmentDistances={segDists}
                          color={st.color}
                          phaseOffset={rIdx * 0.23}
                          speed={props.truckSpeed ?? 1.0}
                          animate={animate}
                        />
                      )}
                    </group>
                  );
                })}

              {/* Rejected Candidate Highlight */}
              {(props.showRejectedCandidates ?? true) &&
                props.candidates &&
                worldPoints[props.candidates.current_node] &&
                props.candidates.candidates.map((cand) => {
                  const from = worldPoints[props.candidates!.current_node];
                  const to = worldPoints[cand.node];
                  if (!from || !to) return null;
                  if (!cand.feasible && cand.mask_reason === 'exceeds_capacity') {
                    return (
                      <Line
                        key={`rej3d-${cand.node}`}
                        points={[
                          [from.x, 0.24, from.z],
                          [to.x, 0.24, to.z],
                        ]}
                        color="#F87171"
                        lineWidth={1.8}
                        dashed
                        dashSize={0.35}
                        gapSize={0.25}
                      />
                    );
                  }
                  if (cand.feasible && cand.node === props.candidates!.chosen_node) {
                    return (
                      <Line
                        key={`cho3d-${cand.node}`}
                        points={[
                          [from.x, 0.26, from.z],
                          [to.x, 0.26, to.z],
                        ]}
                        color="#FFAD5C"
                        lineWidth={3.4}
                      />
                    );
                  }
                  return null;
                })}

              {/* Depot Monolith & Pickable Customer Pins */}
              {(props.showDepotCustomers ?? true) &&
                props.instance.nodes.map((node) => {
                  const wp = worldPoints[node.index];
                  if (!wp) return null;
                  const isSel = props.selectedNode === node.index;
                  const candInfo = candMap.get(node.index);

                  if (node.is_depot) {
                    return (
                      <group
                        key="depot3d"
                        position={[wp.x, 0, wp.z]}
                        onClick={(e) => {
                          e.stopPropagation();
                          props.onSelectNode?.(0);
                        }}
                      >
                        <mesh position={[0, 0.65, 0]} castShadow>
                          <boxGeometry args={[0.85, 1.3, 0.85]} />
                          <meshStandardMaterial
                            color="#1A2C40"
                            emissive="#5CB8FF"
                            emissiveIntensity={isSel ? 0.85 : 0.35}
                            roughness={0.25}
                            metalness={0.65}
                          />
                        </mesh>
                        <mesh position={[0, 0.04, 0]} rotation={[-Math.PI / 2, 0, 0]}>
                          <ringGeometry args={[0.72, 0.88, 32]} />
                          <meshBasicMaterial color="#5CB8FF" transparent opacity={0.8} />
                        </mesh>
                      </group>
                    );
                  }

                  const pinH = 0.25 + (node.demand / Math.max(1, props.instance.capacity)) * 1.1;
                  const pinColor =
                    props.candidates?.current_node === node.index
                      ? '#FFAD5C'
                      : candInfo && !candInfo.feasible && candInfo.reason === 'exceeds_capacity'
                        ? '#F87171'
                        : isSel
                          ? '#FFAD5C'
                          : '#38E8B0';

                  return (
                    <group
                      key={`node3d-${node.index}`}
                      position={[wp.x, 0, wp.z]}
                      onClick={(e) => {
                        e.stopPropagation();
                        props.onSelectNode?.(node.index);
                      }}
                    >
                      <mesh position={[0, pinH / 2, 0]} castShadow>
                        <cylinderGeometry args={[0.16, 0.22, pinH, 12]} />
                        <meshStandardMaterial
                          color="#152330"
                          emissive={pinColor}
                          emissiveIntensity={isSel ? 0.95 : 0.45}
                          roughness={0.35}
                        />
                      </mesh>
                      {isSel && (
                        <mesh position={[0, 0.04, 0]} rotation={[-Math.PI / 2, 0, 0]}>
                          <ringGeometry args={[0.35, 0.48, 24]} />
                          <meshBasicMaterial color="#FFAD5C" />
                        </mesh>
                      )}
                      {(props.showDemandLabels ?? false) &&
                        (props.instance.nodes.length <= 12 ||
                          isSel ||
                          props.candidates?.current_node === node.index ||
                          Boolean(candInfo && !candInfo.feasible && candInfo.reason === 'exceeds_capacity') ||
                          candInfo?.feasible) && (
                        <Html position={[0, pinH + 0.35, 0]} center distanceFactor={16}>
                          <div
                            className="font-mono"
                            style={{
                              background: 'rgba(8,12,18,0.86)',
                              border: '1px solid rgba(237,239,233,0.18)',
                              borderRadius: 4,
                              padding: '1px 5px',
                              fontSize: '10px',
                              color: '#EDEFE9',
                              whiteSpace: 'nowrap',
                              pointerEvents: 'none',
                            }}
                          >
                            #{node.index} q={node.demand}
                          </div>
                        </Html>
                      )}
                    </group>
                  );
                })}
            </>
          )}

          <CameraAndPerfRig
            cameraMode={cameraMode}
            narrativePose={props.narrativePose}
            reducedMotion={props.reducedMotion ?? false}
            onFpsSample={props.onFpsSample}
          />
        </Canvas>
      </div>
    </WebGLErrorBoundary>
  );
}
