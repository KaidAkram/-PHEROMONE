import { useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Html, Line, OrbitControls } from '@react-three/drei';
import * as THREE from 'three';
import {
  getRouteStyle,
  getRouteColor,
  type CandidatesScoredPayload,
  type EdgePheromone,
  type Instance,
  type QualityPreset,
  type RouteDetail,
} from '../contracts/types';
import { RouteMap2D } from '../components/RouteMap2D';
import { WebGLErrorBoundary, detectWebGLSupport } from '../components/WebGLErrorBoundary';
import {
  ExternalCityLandmarksGLB,
  ExternalDepotGLB,
  ExternalSwarmDroneGLB,
  ExternalVehicleGLB,
  preloadPheromoneModels,
} from './ExternalModels';

export type CameraMode = 'narrative' | 'orbit' | 'overhead';
export type SceneMode = 'city' | 'macro_ants';

export interface CityScene3DProps {
  instance: Instance;
  routes: number[][];
  routeDetails?: RouteDetail[];
  pheromoneEdges?: EdgePheromone[];
  candidates?: CandidatesScoredPayload | null;
  selectedNode?: number | null;
  selectedRouteIdx?: number | null;
  followRouteIdx?: number | null;
  onSelectNode?: (index: number) => void;
  onSelectRoute?: (routeIdx: number | null) => void;
  quality: QualityPreset;
  cameraMode?: CameraMode;
  sceneMode?: SceneMode;
  theme?: 'dark' | 'light';
  narrativePose?: { position: [number, number, number]; target: [number, number, number] };
  showDepotCustomers?: boolean;
  showRoutes?: boolean;
  showPheromone?: boolean;
  showDemandLabels?: boolean;
  showRejectedCandidates?: boolean;
  showCityDecoration?: boolean;
  showVehicles?: boolean;
  /** Visual separation only; never modifies route costs or node coordinates. */
  routeLift?: number;
  pheromoneScale?: 'linear' | 'log';
  truckSpeed?: number;
  animateVehicles?: boolean;
  macroRho?: number;
  macroBoost?: 'upper' | 'lower' | null;
  onMacroBranchClick?: (branch: 'upper' | 'lower') => void;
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
  lightTheme,
}: {
  nodePoints: Vec2[];
  count: number;
  lightTheme: boolean;
}) {
  const meshRef = useRef<THREE.InstancedMesh | null>(null);

  const transforms = useMemo(() => {
    const rand = seededRand(20261202);
    const list: { x: number; z: number; w: number; d: number; h: number; base: number; tone: number }[] = [];
    const cells: { x: number; z: number; order: number }[] = [];
    for (let row = -5; row <= 5; row++) {
      for (let col = -5; col <= 5; col++) {
        const x = col * 2.1;
        const z = row * 2.1;
        if (Math.abs(col) >= 4 && Math.abs(row) >= 4) continue; // Keep corners open for real GLB skyline towers
        if (nodePoints.some((p, i) => Math.hypot(p.x - x, p.z - z) < (i === 0 ? 2.75 : 1.55))) continue;
        cells.push({ x, z, order: rand() });
      }
    }
    cells.sort((a, b) => a.order - b.order);
    const add = (x: number, z: number, w: number, d: number, h: number, base: number, tone: number) =>
      list.push({ x, z, w, d, h, base, tone });
    cells.slice(0, count).forEach(({ x, z }, idx) => {
      const district = (Math.abs(Math.round(x / 2.1)) + Math.abs(Math.round(z / 2.1))) % 3;
      const h = 0.44 + Math.hypot(x, z) * 0.068 + rand() * 0.45;
      if (district === 0) {
        add(x, z, 1.48, 1.22, 0.44, 0, idx % 3);
        add(x, z, 1.08, 0.26, 0.14, 0.44, 3);
      } else if (district === 1) {
        add(x, z, 1.32, 1.32, 0.22, 0, 0);
        add(x - 0.16, z, 0.84, 1.1, h, 0.22, 1);
        add(x - 0.16, z, 0.62, 0.88, 0.16, h + 0.22, 3);
      } else {
        add(x - 0.56, z, 0.28, 1.38, h * 0.62, 0, 2);
        add(x + 0.56, z, 0.28, 1.38, h * 0.62, 0, 2);
        add(x, z - 0.54, 0.82, 0.28, h * 0.62, 0, 2);
      }
    });
    return list;
  }, [nodePoints, count]);

  const edgesGeometry = useMemo(() => {
    const verts: number[] = [];
    for (const b of transforms) {
      const hw = b.w / 2;
      const hd = b.d / 2;
      const x0 = b.x - hw;
      const x1 = b.x + hw;
      const y0 = b.base + 0.012;
      const y1 = b.base + b.h + 0.012;
      const z0 = b.z - hd;
      const z1 = b.z + hd;
      verts.push(
        x0, y1, z0, x1, y1, z0,
        x1, y1, z0, x1, y1, z1,
        x1, y1, z1, x0, y1, z1,
        x0, y1, z1, x0, y1, z0,
        x0, y0, z0, x0, y1, z0,
        x1, y0, z0, x1, y1, z0,
        x1, y0, z1, x1, y1, z1,
        x0, y0, z1, x0, y1, z1
      );
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    return geo;
  }, [transforms]);

  useEffect(() => () => edgesGeometry.dispose(), [edgesGeometry]);

  useEffect(() => {
    const mesh = meshRef.current;
    if (!mesh) return;
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    const palette = lightTheme
      ? ['#E6E8F0', '#DDDFF0', '#EAEBF3', '#D4CEF5']
      : ['#223244', '#2C3E52', '#26384B', '#344B61'];
    transforms.forEach((b, idx) => {
      dummy.position.set(b.x, b.base + b.h / 2, b.z);
      dummy.scale.set(b.w, b.h, b.d);
      dummy.updateMatrix();
      mesh.setMatrixAt(idx, dummy.matrix);
      color.set(palette[b.tone]);
      mesh.setColorAt(idx, color);
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [transforms, lightTheme]);

  if (transforms.length === 0) return null;

  return (
    <group>
      <instancedMesh ref={meshRef} args={[undefined, undefined, transforms.length]} receiveShadow castShadow>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial roughness={lightTheme ? 0.72 : 0.85} metalness={0.08} />
      </instancedMesh>
      <lineSegments geometry={edgesGeometry}>
        <lineBasicMaterial color={lightTheme ? '#8AB1D3' : '#88A8C5'} transparent opacity={lightTheme ? 0.22 : 0.34} />
      </lineSegments>
    </group>
  );
}

function ProceduralTruckFallback({ color }: { color: string }) {
  return (
    <group>
      <mesh position={[0, 0.045, 0]}>
        <boxGeometry args={[0.3, 0.055, 0.64]} />
        <meshStandardMaterial color="#111118" roughness={0.8} />
      </mesh>
      <mesh position={[0, 0.18, -0.1]} castShadow>
        <boxGeometry args={[0.29, 0.24, 0.4]} />
        <meshStandardMaterial color="#FFFFFF" roughness={0.65} />
      </mesh>
      <mesh position={[0, 0.13, 0.22]} castShadow>
        <boxGeometry args={[0.27, 0.2, 0.2]} />
        <meshStandardMaterial color={color} roughness={0.5} />
      </mesh>
      {[-1, 1].flatMap((side) =>
        [-0.19, 0.2].map((z) => (
          <mesh key={`${side}-${z}`} position={[side * 0.155, 0.015, z]} rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.065, 0.065, 0.045, 10]} />
            <meshStandardMaterial color="#000000" roughness={1} />
          </mesh>
        ))
      )}
    </group>
  );
}

function DeliveryTruck({
  routeIdx,
  routeDetail,
  stopsCount,
  points,
  segmentDistances,
  color,
  variant,
  phaseOffset,
  speed,
  animate,
  selected,
  dimmed,
  followTargetRef,
  isFollowed,
  onHover,
  onSelect,
}: {
  routeIdx: number;
  routeDetail?: RouteDetail;
  stopsCount: number;
  points: THREE.Vector3[];
  segmentDistances: number[];
  color: string;
  variant: 'truck' | 'van';
  phaseOffset: number;
  speed: number;
  animate: boolean;
  selected: boolean;
  dimmed: boolean;
  followTargetRef?: React.MutableRefObject<{ active: boolean; pos: THREE.Vector3; dir: THREE.Vector3 }>;
  isFollowed: boolean;
  onHover: (hovered: boolean) => void;
  onSelect: () => void;
}) {
  const groupRef = useRef<THREE.Group | null>(null);
  const progressRef = useRef(phaseOffset % 1);
  const [hovered, setHovered] = useState(false);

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
      progressRef.current = (progressRef.current + delta * 0.075 * speed) % 1;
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
    g.position.y = 0.02;
    const dx = b.x - a.x;
    const dz = b.z - a.z;
    const segLen = Math.hypot(dx, dz);
    if (segLen > 1e-4) {
      g.rotation.y = Math.atan2(dx, dz);
      if (isFollowed && followTargetRef) {
        followTargetRef.current.active = true;
        followTargetRef.current.pos.copy(g.position);
        followTargetRef.current.dir.set(dx / segLen, 0, dz / segLen);
      }
    }
  });

  return (
    <group
      ref={groupRef}
      onPointerOver={(e) => {
        e.stopPropagation();
        setHovered(true);
        onHover(true);
      }}
      onPointerOut={() => {
        setHovered(false);
        onHover(false);
      }}
      onClick={(e) => {
        e.stopPropagation();
        onSelect();
      }}
    >
      <ExternalVehicleGLB
        routeColor={color}
        variant={variant}
        animate={animate}
        speed={speed}
        selected={selected}
        hovered={hovered}
        dimmed={dimmed}
        fallback={<ProceduralTruckFallback color={color} />}
      />
      {(hovered || selected) && (
        <Html position={[0, 1.05, 0]} center zIndexRange={[10, 0]} style={{ pointerEvents: 'none' }}>
          <div
            style={{
              whiteSpace: 'nowrap',
              fontFamily: 'var(--font-mono)',
              fontSize: 11,
              fontWeight: 700,
              padding: '4px 9px',
              borderRadius: 999,
              background: selected ? '#B6DFC3' : '#000000',
              color: selected ? '#000000' : '#FFFFFF',
              border: `1px solid ${selected ? '#000000' : '#8AB1D3'}`,
              boxShadow: '0 8px 20px rgba(0,0,0,0.35)',
            }}
          >
            RTE-0{routeIdx + 1} · {stopsCount} stops{routeDetail ? ` · ${routeDetail.load}/${routeDetail.capacity}` : ''}
          </div>
        </Html>
      )}
    </group>
  );
}

function ProceduralDepotFallback({ selected }: { selected: boolean }) {
  return (
    <group>
      <mesh position={[0, 0.39, -0.16]} castShadow receiveShadow>
        <boxGeometry args={[2.15, 0.72, 1.1]} />
        <meshStandardMaterial color="#FFFFFF" roughness={0.7} />
      </mesh>
      <mesh position={[0, 0.78, -0.16]} castShadow>
        <boxGeometry args={[2.3, 0.09, 1.24]} />
        <meshStandardMaterial color="#111118" roughness={0.8} />
      </mesh>
      <mesh position={[0.77, 0.91, -0.16]}>
        <boxGeometry args={[0.18, 0.22, 0.18]} />
        <meshStandardMaterial color={selected ? '#B6DFC3' : '#8AB1D3'} emissive={selected ? '#B6DFC3' : '#8AB1D3'} emissiveIntensity={0.8} />
      </mesh>
    </group>
  );
}

function PheromoneFlowParticles({
  edges,
  points,
  maxTau,
  pheromoneScale,
  animate,
}: {
  edges: EdgePheromone[];
  points: Vec2[];
  maxTau: number;
  pheromoneScale: 'linear' | 'log';
  animate: boolean;
}) {
  const meshRef = useRef<THREE.InstancedMesh | null>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const color = useMemo(() => new THREE.Color(), []);

  const topEdges = useMemo(() => {
    return edges
      .map((ed) => {
        const a = points[ed.u];
        const b = points[ed.v];
        if (!a || !b) return null;
        const ratio =
          pheromoneScale === 'log'
            ? Math.log10(1 + (9 * ed.tau) / maxTau)
            : Math.min(1, ed.tau / maxTau);
        if (ratio < 0.08) return null;
        return { a, b, ratio };
      })
      .filter((x): x is { a: Vec2; b: Vec2; ratio: number } => x !== null)
      .sort((x, y) => y.ratio - x.ratio)
      .slice(0, 26);
  }, [edges, points, maxTau, pheromoneScale]);

  useFrame(({ clock }) => {
    const mesh = meshRef.current;
    if (!mesh || topEdges.length === 0) return;
    const t = animate ? clock.getElapsedTime() : 0.35;
    topEdges.forEach((edge, idx) => {
      const u = (t * (0.28 + edge.ratio * 0.25) + idx * 0.17) % 1;
      const x = THREE.MathUtils.lerp(edge.a.x, edge.b.x, u);
      const z = THREE.MathUtils.lerp(edge.a.z, edge.b.z, u);
      const scale = 0.055 + edge.ratio * 0.055;
      dummy.position.set(x, 0.14 + Math.sin(u * Math.PI) * 0.12, z);
      dummy.scale.setScalar(scale);
      dummy.updateMatrix();
      mesh.setMatrixAt(idx, dummy.matrix);
      color.set(edge.ratio > 0.55 ? '#B6DFC3' : '#8AB1D3');
      mesh.setColorAt(idx, color);
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  });

  if (topEdges.length === 0) return null;

  return (
    <instancedMesh ref={meshRef} args={[undefined, undefined, topEdges.length]}>
      <sphereGeometry args={[1, 10, 10]} />
      <meshBasicMaterial toneMapped={false} />
    </instancedMesh>
  );
}

function RouteLayerStems({ points, lift }: { points: Vec2[]; lift: number }) {
  const geometry = useMemo(() => {
    const vertices = points.flatMap(p => [p.x, 0.18, p.z, p.x, 0.18 + lift, p.z]);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
    return geo;
  }, [points, lift]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return <lineSegments geometry={geometry}><lineBasicMaterial color="#91B7C3" transparent opacity={0.4} /></lineSegments>;
}

function DraftingPlinth({ lightTheme }: { lightTheme: boolean }) {
  const geometry = useMemo(() => {
    const points: number[] = [];
    for (let i = -12; i <= 12; i += 2) {
      points.push(-12, 0.018, i, 12, 0.018, i, i, 0.018, -12, i, 0.018, 12);
      points.push(i, 0.022, -12.75, i, 0.022, -12.5, -12.75, 0.022, i, -12.5, 0.022, i);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
    return g;
  }, []);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <group>
      <mesh position={[0, -0.16, 0]} receiveShadow>
        <boxGeometry args={[26, 0.3, 26]} />
        <meshStandardMaterial color={lightTheme ? '#F4F5FA' : '#172637'} roughness={0.94} metalness={0.04} />
      </mesh>
      <mesh position={[0, -0.36, 0]}>
        <boxGeometry args={[25.4, 0.13, 25.4]} />
        <meshStandardMaterial color={lightTheme ? '#DCDFEA' : '#0C1421'} roughness={1} />
      </mesh>
      <lineSegments geometry={geometry}>
        <lineBasicMaterial color={lightTheme ? '#8AB1D3' : '#789AB9'} transparent opacity={lightTheme ? 0.16 : 0.2} />
      </lineSegments>
      <Line
        points={[
          [-12.5, 0.022, -12.5],
          [12.5, 0.022, -12.5],
          [12.5, 0.022, 12.5],
          [-12.5, 0.022, 12.5],
          [-12.5, 0.022, -12.5],
        ]}
        color={lightTheme ? '#8AB1D3' : '#B6DFC3'}
        transparent
        opacity={0.45}
        lineWidth={1.1}
      />
    </group>
  );
}

function NodeLabels({
  instance,
  points,
  candidates,
  selectedNode,
  hoveredNode,
  showAll,
  limit,
  staticMode,
}: {
  instance: Instance;
  points: Vec2[];
  candidates: CandidatesScoredPayload | null | undefined;
  selectedNode: number | null | undefined;
  hoveredNode: number | null;
  showAll: boolean;
  limit: number;
  staticMode: boolean;
}) {
  const { camera, size } = useThree();
  const [visible, setVisible] = useState<number[]>([]);
  const lastCheck = useRef(-Infinity);
  const visibleKey = useRef('');
  const projected = useMemo(() => new THREE.Vector3(), []);

  useFrame(({ clock }) => {
    if (!staticMode && clock.elapsedTime - lastCheck.current < 0.16) return;
    lastCheck.current = clock.elapsedTime;
    const ordered = instance.nodes
      .map((node) => ({
        node,
        priority:
          node.index === hoveredNode
            ? 1200
            : node.index === selectedNode
              ? 1000
              : node.index === candidates?.current_node
                ? 900
                : node.is_depot
                  ? 800
                  : node.index === candidates?.chosen_node
                    ? 700
                    : 0,
      }))
      .filter(({ node, priority }) => showAll || priority >= 900 || node.index === selectedNode || node.index === hoveredNode)
      .sort((a, b) => b.priority - a.priority || a.node.index - b.node.index);

    const occupied: { x: number; y: number }[] = [];
    const keep: number[] = [];
    for (const { node } of ordered) {
      if (keep.length >= limit) break;
      const p = points[node.index];
      if (!p) continue;
      const h = node.is_depot ? 1.85 : 0.75 + Math.min(1, node.demand / Math.max(1, instance.capacity)) * 0.72;
      projected.set(p.x, h, p.z).project(camera);
      if (projected.z < -1 || projected.z > 1) continue;
      const x = (projected.x * 0.5 + 0.5) * size.width;
      const y = (-projected.y * 0.5 + 0.5) * size.height;
      if (x < 55 || x > size.width - 55 || y < 20 || y > size.height - 28) continue;
      if (occupied.some((r) => Math.abs(r.x - x) < 114 && Math.abs(r.y - y) < 30)) continue;
      occupied.push({ x, y });
      keep.push(node.index);
    }
    const key = keep.join(',');
    if (key !== visibleKey.current) {
      visibleKey.current = key;
      setVisible(keep);
    }
  });

  return (
    <group>
      {visible.map((index) => {
        const node = instance.nodes[index];
        const p = points[index];
        if (!node || !p) return null;
        const h = node.is_depot ? 1.85 : 0.75 + Math.min(1, node.demand / Math.max(1, instance.capacity)) * 0.72;
        const selected = index === selectedNode || index === hoveredNode;
        return (
          <Html key={index} position={[p.x, h, p.z]} center zIndexRange={[8, 0]} style={{ pointerEvents: 'none' }}>
            <div
              style={{
                whiteSpace: 'nowrap',
                fontFamily: 'var(--font-mono)',
                fontSize: 12,
                lineHeight: 1.3,
                fontWeight: 600,
                padding: '4px 9px',
                borderRadius: 999,
                background: selected ? '#B6DFC3' : 'rgba(0,0,0,0.92)',
                color: selected ? '#000000' : '#FFFFFF',
                border: `1px solid ${selected ? '#000000' : 'rgba(125,57,235,0.65)'}`,
                boxShadow: '0 6px 20px rgba(0,0,0,0.28)',
              }}
            >
              {node.is_depot ? 'Depot 0' : `#${index} · q ${node.demand}`}
            </div>
          </Html>
        );
      })}
    </group>
  );
}

function DroneFallback({ color }: { color: string }) {
  return (
    <group>
      <mesh position={[0, 0, -0.14]}>
        <sphereGeometry args={[0.14, 10, 10]} />
        <meshStandardMaterial color={color} roughness={0.6} />
      </mesh>
      <mesh position={[0, 0.02, 0.08]}>
        <sphereGeometry args={[0.1, 10, 10]} />
        <meshStandardMaterial color="#FFFFFF" roughness={0.5} />
      </mesh>
    </group>
  );
}

function MacroAntMetaphor({
  animate,
  rho = 0.15,
  boostBranch = null,
  onBranchClick,
}: {
  animate: boolean;
  rho?: number;
  boostBranch?: 'upper' | 'lower' | null;
  onBranchClick?: (branch: 'upper' | 'lower') => void;
}) {
  const antsRef = useRef<THREE.Group | null>(null);
  const [hoveredBranch, setHoveredBranch] = useState<'upper' | 'lower' | null>(null);

  const upperShare = useMemo(() => {
    // Low rho (0) retains initial random-lock asymmetry; balanced rho (0.15..0.35) converges cleanly on shorter upper path
    let base = rho <= 0.02 ? 0.42 : rho < 0.1 ? 0.72 : rho <= 0.35 ? 0.86 : 0.64;
    if (boostBranch === 'upper') base = Math.min(0.95, base + 0.12);
    if (boostBranch === 'lower') base = Math.max(0.22, base - 0.34);
    return base;
  }, [rho, boostBranch]);

  const branches = useMemo(() => {
    const upper = [
      new THREE.Vector3(-8, 0.25, 0),
      new THREE.Vector3(-4, 0.38, -1.2),
      new THREE.Vector3(0, 0.55, -2.9),
      new THREE.Vector3(4, 0.38, -1.8),
      new THREE.Vector3(8, 0.25, 0),
    ];
    const lower = [
      new THREE.Vector3(-8, 0.25, 0),
      new THREE.Vector3(-3, 0.3, 2.6),
      new THREE.Vector3(1, 0.42, 4.7),
      new THREE.Vector3(5, 0.3, 2.9),
      new THREE.Vector3(8, 0.25, 0),
    ];
    const uCurve = new THREE.CatmullRomCurve3(upper);
    const lCurve = new THREE.CatmullRomCurve3(lower);
    return {
      upperPts: uCurve.getPoints(56),
      lowerPts: lCurve.getPoints(56),
      uTube: new THREE.TubeGeometry(uCurve, 48, 0.06 + upperShare * 0.12, 10, false),
      lTube: new THREE.TubeGeometry(lCurve, 48, 0.06 + (1 - upperShare) * 0.12, 10, false),
    };
  }, [upperShare]);

  useEffect(() => () => {
    branches.uTube.dispose();
    branches.lTube.dispose();
  }, [branches]);

  useFrame(({ clock }) => {
    if (!antsRef.current || !animate) return;
    const t = clock.getElapsedTime();
    const upperSlots = Math.round(upperShare * 10);
    antsRef.current.children.forEach((child, idx) => {
      const useUpper = idx < upperSlots;
      const pts = useUpper ? branches.upperPts : branches.lowerPts;
      const spd = hoveredBranch === (useUpper ? 'upper' : 'lower') ? 0.24 : 0.16;
      const u = (t * spd + idx * 0.11) % 1;
      const posIdx = Math.min(pts.length - 2, Math.floor(u * (pts.length - 1)));
      const frac = u * (pts.length - 1) - posIdx;
      const p = new THREE.Vector3().lerpVectors(pts[posIdx], pts[posIdx + 1], frac);
      child.position.set(p.x, p.y + 0.16 + Math.sin(t * 4.5 + idx) * 0.06, p.z);
      const dx = pts[posIdx + 1].x - pts[posIdx].x;
      const dz = pts[posIdx + 1].z - pts[posIdx].z;
      child.rotation.y = Math.atan2(dx, dz);
    });
  });

  const upperCount = Math.round(upperShare * 10);
  return (
    <group>
      <group position={[-8, 0, 0]}>
        <ExternalDepotGLB selected={false} lightTheme={false} fallback={<ProceduralDepotFallback selected={false} />} />
      </group>
      <group position={[8, 0, 0]}>
        <mesh position={[0, 0.65, 0]}>
          <octahedronGeometry args={[0.82, 0]} />
          <meshStandardMaterial color="#B6DFC3" emissive="#B6DFC3" emissiveIntensity={0.7} roughness={0.25} />
        </mesh>
        <mesh position={[0, 0.04, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[0.95, 1.15, 32]} />
          <meshBasicMaterial color="#B6DFC3" transparent opacity={0.7} />
        </mesh>
      </group>

      {/* Interactive Upper Bridge (Short Optimal Arc) */}
      <mesh
        geometry={branches.uTube}
        onPointerOver={(e) => { e.stopPropagation(); setHoveredBranch('upper'); document.body.style.cursor = 'pointer'; }}
        onPointerOut={() => { setHoveredBranch(null); document.body.style.cursor = 'auto'; }}
        onClick={(e) => { e.stopPropagation(); onBranchClick?.('upper'); }}
      >
        <meshStandardMaterial
          color="#B6DFC3"
          emissive="#B6DFC3"
          emissiveIntensity={hoveredBranch === 'upper' || boostBranch === 'upper' ? 1.5 : 0.75}
          transparent
          opacity={0.45 + upperShare * 0.5}
        />
      </mesh>
      <Line points={branches.upperPts} color="#B6DFC3" lineWidth={2.2 + upperShare * 3} transparent opacity={0.95} />

      {/* Interactive Lower Bridge (Long Detour Arc) */}
      <mesh
        geometry={branches.lTube}
        onPointerOver={(e) => { e.stopPropagation(); setHoveredBranch('lower'); document.body.style.cursor = 'pointer'; }}
        onPointerOut={() => { setHoveredBranch(null); document.body.style.cursor = 'auto'; }}
        onClick={(e) => { e.stopPropagation(); onBranchClick?.('lower'); }}
      >
        <meshStandardMaterial
          color="#8AB1D3"
          emissive="#8AB1D3"
          emissiveIntensity={hoveredBranch === 'lower' || boostBranch === 'lower' ? 1.5 : 0.75}
          transparent
          opacity={0.35 + (1 - upperShare) * 0.55}
        />
      </mesh>
      <Line points={branches.lowerPts} color="#8AB1D3" lineWidth={1.5 + (1 - upperShare) * 3} transparent opacity={0.75} dashed dashSize={0.4} gapSize={0.25} />

      {/* Live Percentage Callouts on Bridges */}
      <Html position={[0, 1.25, -3.1]} center style={{ pointerEvents: 'none' }}>
        <div style={{ fontFamily: 'var(--font-mono)', fontSize: 11, fontWeight: 700, padding: '3px 9px', borderRadius: 999, background: '#B6DFC3', color: '#000000' }}>
          Short Bridge · {Math.round(upperShare * 100)}% flow
        </div>
      </Html>
      <Html position={[0.8, 1.15, 4.9]} center style={{ pointerEvents: 'none' }}>
        <div style={{ fontFamily: 'var(--font-mono)', fontSize: 11, fontWeight: 700, padding: '3px 9px', borderRadius: 999, background: 'rgba(125,57,235,0.92)', color: '#FFFFFF' }}>
          Detour · {Math.round((1 - upperShare) * 100)}% flow
        </div>
      </Html>

      <group ref={antsRef}>
        {Array.from({ length: 10 }, (_, idx) => {
          const isUpper = idx < upperCount;
          const droneColor = isUpper ? '#B6DFC3' : '#8AB1D3';
          return (
            <group key={idx}>
              <ExternalSwarmDroneGLB color={droneColor} fallback={<DroneFallback color={droneColor} />} />
            </group>
          );
        })}
      </group>
    </group>
  );
}

function CameraAndPerfRig({
  cameraMode,
  narrativePose,
  followTargetRef,
  followActive,
  reducedMotion,
  onFpsSample,
}: {
  cameraMode: CameraMode;
  narrativePose?: { position: [number, number, number]; target: [number, number, number] };
  followTargetRef?: React.MutableRefObject<{ active: boolean; pos: THREE.Vector3; dir: THREE.Vector3 }>;
  followActive?: boolean;
  reducedMotion: boolean;
  onFpsSample?: (fps: number) => void;
}) {
  const { camera, size, invalidate, pointer } = useThree();
  const targetVec = useMemo(() => new THREE.Vector3(), []);
  const posVec = useMemo(() => new THREE.Vector3(), []);
  const frameStats = useRef({ frames: 0, elapsed: 0 });
  const framingAspect = size.width < 480 ? 1.75 : 1.35;
  const aspectReady = size.width > 0 && size.height > 0;
  const framingScale = aspectReady
    ? Math.min(2.6, Math.max(1, framingAspect / Math.max(0.3, size.width / size.height)))
    : 1;
  const previousScale = useRef<number | null>(null);
  const previousMode = useRef<CameraMode | null>(null);
  const orbitRef = useRef<{ target: THREE.Vector3; update: () => void } | null>(null);

  useEffect(() => {
    if (!aspectReady) return;
    if (cameraMode === 'orbit') {
      const ratio = previousScale.current === null ? framingScale : framingScale / previousScale.current;
      if (previousMode.current === null || previousMode.current === 'orbit') {
        const target = orbitRef.current?.target ?? targetVec.set(0, 0, 0);
        camera.position.sub(target).multiplyScalar(ratio).add(target);
        orbitRef.current?.update();
      }
    }
    previousScale.current = framingScale;
    previousMode.current = cameraMode;
    invalidate();
  }, [aspectReady, camera, cameraMode, framingScale, invalidate, targetVec]);

  useFrame((_, delta) => {
    frameStats.current.frames += 1;
    frameStats.current.elapsed += delta;
    if (frameStats.current.elapsed >= 1.0) {
      onFpsSample?.(Math.round(frameStats.current.frames / frameStats.current.elapsed));
      frameStats.current.frames = 0;
      frameStats.current.elapsed = 0;
    }

    if (followActive && followTargetRef?.current.active) {
      const tPos = followTargetRef.current.pos;
      const tDir = followTargetRef.current.dir;
      posVec.set(tPos.x - tDir.x * 5.2 + 1.8, 3.8, tPos.z - tDir.z * 5.2 + 1.8);
      camera.position.lerp(posVec, reducedMotion ? 1 : 1 - Math.exp(-5 * delta));
      targetVec.set(tPos.x + tDir.x * 1.4, 0.35, tPos.z + tDir.z * 1.4);
      camera.lookAt(targetVec);
    } else if (cameraMode === 'overhead') {
      posVec.set(0, 26 * framingScale, 0.01);
      targetVec.set(0, 0, 0);
      camera.position.lerp(posVec, reducedMotion ? 1 : 1 - Math.exp(-7 * delta));
      camera.lookAt(targetVec);
    } else if (cameraMode === 'narrative' && narrativePose) {
      posVec.set(...narrativePose.position);
      targetVec.set(...narrativePose.target);
      posVec.sub(targetVec).multiplyScalar(framingScale).add(targetVec);
      if (!reducedMotion) {
        posVec.x += pointer.x * 0.8;
        posVec.y += pointer.y * 0.35;
      }
      camera.position.lerp(posVec, reducedMotion ? 1 : 1 - Math.exp(-5 * delta));
      camera.lookAt(targetVec);
    }
  }, -1);

  if (cameraMode === 'orbit' && !followActive) {
    return (
      <OrbitControls
        ref={(controls) => {
          orbitRef.current = controls;
        }}
        enableDamping
        dampingFactor={0.07}
        maxPolarAngle={Math.PI / 2.12}
        minDistance={6}
        maxDistance={38 * framingScale}
        enableZoom
      />
    );
  }
  return null;
}

export function CityScene3D(props: CityScene3DProps) {
  const stageRef = useRef<HTMLDivElement | null>(null);
  const [stageVisible, setStageVisible] = useState(true);
  const [documentVisible, setDocumentVisible] = useState(() => !document.hidden);
  const [webglOk, setWebglOk] = useState<boolean>(() => detectWebGLSupport());
  const [hoveredNode, setHoveredNode] = useState<number | null>(null);
  const [hoveredRoute, setHoveredRoute] = useState<number | null>(null);
  const followTargetRef = useRef({ active: false, pos: new THREE.Vector3(), dir: new THREE.Vector3(0, 0, 1) });
  const lightTheme = props.theme === 'light';
  const worldPoints = useMemo(() => projectNodesToWorld(props.instance, 18), [props.instance]);

  useEffect(() => {
    const element = stageRef.current;
    if (!element) return;
    const observer = new IntersectionObserver(([entry]) => setStageVisible(entry.isIntersecting), { rootMargin: '100px' });
    observer.observe(element);
    const onVisibility = () => setDocumentVisible(!document.hidden);
    document.addEventListener('visibilitychange', onVisibility);
    return () => { observer.disconnect(); document.removeEventListener('visibilitychange', onVisibility); };
  }, [webglOk, props.quality]);

  useEffect(() => {
    try {
      preloadPheromoneModels();
    } catch {
      // Optional preload; Scene uses Suspense fallbacks
    }
  }, []);

  useEffect(() => {
    document.body.style.cursor = hoveredNode != null || hoveredRoute != null ? 'pointer' : 'auto';
    return () => {
      document.body.style.cursor = 'auto';
    };
  }, [hoveredNode, hoveredRoute]);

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

  if (props.quality === '2d' || !webglOk) {
    return (
      <div style={typeof props.height === 'string' ? { height: '100%', minHeight: 0, display: 'flex', flexDirection: 'column' } : undefined}>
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
          theme={props.theme}
          title={props.title}
          height={typeof props.height === 'number' ? props.height : 430}
          fitContainer={typeof props.height === 'string'}
        />
      </div>
    );
  }

  const dpr: [number, number] = props.quality === 'high' ? [1, 2] : props.quality === 'balanced' ? [1, 1.5] : [1, 1];
  const buildingCount = props.quality === 'high' ? 72 : props.quality === 'balanced' ? 52 : 28;
  const allowShadows = props.quality === 'high';
  const cameraMode = props.cameraMode ?? 'orbit';
  const animate = stageVisible && documentVisible && !(props.reducedMotion ?? false) && (props.animateVehicles ?? true);
  const canvasBg = lightTheme ? '#ECEEF6' : '#101B29';

  return (
    <WebGLErrorBoundary
      fallback={(err) => (
        <div style={typeof props.height === 'string' ? { height: '100%', minHeight: 0, display: 'flex', flexDirection: 'column' } : undefined}>
          <div className="badge badge-amber" style={{ marginBottom: '0.5rem' }}>
            3D WebGL fallback ({err ?? 'context error'}) — 2D vector map active
          </div>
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
            theme={props.theme}
            title={props.title}
            height={typeof props.height === 'number' ? props.height : 430}
            fitContainer={typeof props.height === 'string'}
          />
        </div>
      )}
    >
      <div
        ref={stageRef}
        className="city-scene-stage"
        style={{
          position: 'relative',
          width: '100%',
          height: props.height ?? 460,
          borderRadius: 2,
          overflow: 'hidden',
          border: lightTheme ? '1px solid #DCDFE9' : '1px solid rgba(168,194,213,0.19)',
          background: canvasBg,
        }}
      >
        <Canvas
          frameloop={props.reducedMotion || !stageVisible || !documentVisible ? 'demand' : 'always'}
          shadows={allowShadows}
          dpr={dpr}
          camera={{
            position: props.narrativePose?.position ?? [15, 14, 17],
            fov: 40,
            near: 0.2,
            far: 140,
          }}
          gl={{ antialias: props.quality !== 'low', toneMapping: THREE.ACESFilmicToneMapping }}
          onCreated={({ gl }) => {
            gl.domElement.addEventListener(
              'webglcontextlost',
              (event) => {
                event.preventDefault();
                setWebglOk(false);
              },
              { once: true }
            );
          }}
        >
          <color attach="background" args={[canvasBg]} />
          <fog attach="fog" args={[canvasBg, 34, 76]} />

          <ambientLight intensity={lightTheme ? 1.05 : 0.78} color={lightTheme ? '#FFFFFF' : '#E6E6F2'} />
          <hemisphereLight args={[lightTheme ? '#FFFFFF' : '#F0ECFF', lightTheme ? '#D0D5E4' : '#152537', lightTheme ? 0.85 : 0.65]} />
          <directionalLight
            position={[-9, 19, 11]}
            intensity={lightTheme ? 1.55 : 1.75}
            color="#FFFFFF"
            castShadow={allowShadows}
            shadow-mapSize-width={2048}
            shadow-mapSize-height={2048}
            shadow-camera-left={-16}
            shadow-camera-right={16}
            shadow-camera-top={16}
            shadow-camera-bottom={-16}
            shadow-normalBias={0.04}
          />
          <directionalLight position={[12, 10, -12]} intensity={0.75} color="#8AB1D3" />
          <pointLight position={[0, 8, 0]} intensity={0.45} distance={26} color="#B6DFC3" />

          <DraftingPlinth lightTheme={lightTheme} />
          {(props.routeLift ?? 0) > 0 && <RouteLayerStems points={worldPoints} lift={props.routeLift ?? 0} />}

          {props.sceneMode === 'macro_ants' ? (
            <MacroAntMetaphor
              animate={animate}
              rho={props.macroRho ?? 0.15}
              boostBranch={props.macroBoost ?? null}
              onBranchClick={props.onMacroBranchClick}
            />
          ) : (
            <>
              {(props.showCityDecoration ?? true) && (
                <>
                  <ArchitecturalBuildings nodePoints={worldPoints} count={buildingCount} lightTheme={lightTheme} />
                  {props.quality !== 'low' && <ExternalCityLandmarksGLB lightTheme={lightTheme} />}
                </>
              )}

              {/* Independent Pheromone Network Layer + Volumetric Elevation Arches & Animated Trail Particles */}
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
                  const elevate = props.showRoutes === false ? 0.15 + ratio * 1.1 : 0.08;
                  const midX = (a.x + b.x) / 2;
                  const midZ = (a.z + b.z) / 2;
                  const arcPts: [number, number, number][] =
                    props.showRoutes === false && ratio > 0.25
                      ? [[a.x, 0.08, a.z], [midX, elevate, midZ], [b.x, 0.08, b.z]]
                      : [[a.x, 0.08, a.z], [b.x, 0.08, b.z]];
                  return (
                    <Line
                      key={`tau3d-${ed.u}-${ed.v}`}
                      points={arcPts}
                      color={ratio > 0.55 ? '#B6DFC3' : '#8AB1D3'}
                      lineWidth={(props.showRoutes === false ? 1.2 : 0.75) + ratio * 1.8}
                      transparent
                      opacity={lightTheme ? 0.18 + ratio * 0.42 : 0.14 + ratio * 0.44}
                    />
                  );
                })}

              {(props.showPheromone ?? true) && (props.pheromoneEdges?.length ?? 0) > 0 && (
                <PheromoneFlowParticles
                  edges={props.pheromoneEdges ?? []}
                  points={worldPoints}
                  maxTau={maxTau}
                  pheromoneScale={props.pheromoneScale ?? 'linear'}
                  animate={animate}
                />
              )}

              {/* Validated Piecewise Routes + Interactive Clickable External GLB Vehicles */}
              {(props.showRoutes ?? true) &&
                props.routes.map((stops, rIdx) => {
                  if (!stops.length) return null;
                  const st = getRouteStyle(rIdx);
                  const routeColor = getRouteColor(rIdx, lightTheme);
                  const isSelRoute = props.selectedRouteIdx === rIdx;
                  const dimmed = props.selectedRouteIdx != null && !isSelRoute;
                  const full = [0, ...stops, 0];
                  if (full.some((idx) => !worldPoints[idx])) return null;
                  const vecs = full.map((idx) => {
                    const wp = worldPoints[idx] ?? { x: 0, z: 0 };
                    return new THREE.Vector3(wp.x, (isSelRoute ? 0.22 : 0.18) + (props.routeLift ?? 0), wp.z);
                  });
                  const segDists = props.routeDetails?.[rIdx]?.segment_distances ?? [];
                  return (
                    <group key={`r3d-${rIdx}`}>
                      <Line
                        points={vecs}
                        color={routeColor}
                        lineWidth={dimmed ? 1.0 : isSelRoute ? 4.2 : 2.5}
                        transparent={dimmed}
                        opacity={dimmed ? 0.22 : 0.96}
                        depthTest={false}
                        renderOrder={3}
                        dashed={st.dashArray !== 'none'}
                        dashSize={rIdx % 3 === 2 ? 0.18 : 0.52}
                        gapSize={rIdx % 3 === 2 ? 0.2 : 0.22}
                      />
                      {(props.showVehicles ?? true) && (
                        <DeliveryTruck
                          routeIdx={rIdx}
                          routeDetail={props.routeDetails?.[rIdx]}
                          stopsCount={stops.length}
                          points={vecs}
                          segmentDistances={segDists}
                          color={routeColor}
                          variant={rIdx % 2 === 0 ? 'truck' : 'van'}
                          phaseOffset={rIdx * 0.23}
                          speed={props.truckSpeed ?? 1.0}
                          animate={animate}
                          selected={isSelRoute}
                          dimmed={dimmed}
                          isFollowed={props.followRouteIdx === rIdx}
                          followTargetRef={followTargetRef}
                          onHover={(h) => setHoveredRoute(h ? rIdx : (prev) => (prev === rIdx ? null : prev))}
                          onSelect={() => props.onSelectRoute?.(isSelRoute ? null : rIdx)}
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
                          [from.x, 0.25, from.z],
                          [to.x, 0.25, to.z],
                        ]}
                        color="#EF4444"
                        lineWidth={2.0}
                        depthTest={false}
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
                          [from.x, 0.28, from.z],
                          [to.x, 0.28, to.z],
                        ]}
                        color="#B6DFC3"
                        lineWidth={3.8}
                        depthTest={false}
                      />
                    );
                  }
                  return null;
                })}

              {/* External GLB Warehouse Depot & Pickable Architectural Customer Nodes */}
              {(props.showDepotCustomers ?? true) &&
                props.instance.nodes.map((node) => {
                  const wp = worldPoints[node.index];
                  if (!wp) return null;
                  const isSel = props.selectedNode === node.index || hoveredNode === node.index;
                  const candInfo = candMap.get(node.index);

                  if (node.is_depot) {
                    return (
                      <group
                        key="depot3d"
                        position={[wp.x, 0, wp.z]}
                        onPointerOver={(e) => {
                          e.stopPropagation();
                          setHoveredNode(0);
                        }}
                        onPointerOut={() => setHoveredNode((prev) => (prev === 0 ? null : prev))}
                        onClick={(e) => {
                          e.stopPropagation();
                          props.onSelectNode?.(0);
                        }}
                      >
                        <ExternalDepotGLB
                          selected={isSel}
                          lightTheme={lightTheme}
                          fallback={<ProceduralDepotFallback selected={isSel} />}
                        />
                      </group>
                    );
                  }

                  const pinH = 0.34 + Math.min(1, node.demand / Math.max(1, props.instance.capacity)) * 0.72;
                  const pinColor =
                    props.candidates?.current_node === node.index
                      ? '#B6DFC3'
                      : candInfo && !candInfo.feasible && candInfo.reason === 'exceeds_capacity'
                        ? '#EF4444'
                        : isSel
                          ? '#B6DFC3'
                          : '#8AB1D3';

                  return (
                    <group
                      key={`node3d-${node.index}`}
                      position={[wp.x, 0, wp.z]}
                      scale={isSel ? 1.18 : 1}
                      onPointerOver={(e) => {
                        e.stopPropagation();
                        setHoveredNode(node.index);
                      }}
                      onPointerOut={() => setHoveredNode((prev) => (prev === node.index ? null : prev))}
                      onClick={(e) => {
                        e.stopPropagation();
                        props.onSelectNode?.(node.index);
                      }}
                    >
                      <mesh position={[0, 0.03, 0]}>
                        <cylinderGeometry args={[0.28, 0.32, 0.05, 6]} />
                        <meshStandardMaterial color={lightTheme ? '#DCDFE9' : '#181926'} roughness={0.65} />
                      </mesh>
                      <mesh position={[0, pinH / 2 + 0.04, 0]} castShadow>
                        <cylinderGeometry args={[0.14, 0.21, pinH, 8]} />
                        <meshStandardMaterial
                          color={pinColor}
                          emissive={isSel ? pinColor : '#000000'}
                          emissiveIntensity={isSel ? 0.75 : 0.15}
                          roughness={0.42}
                        />
                      </mesh>
                      <mesh position={[0, pinH + 0.09, 0]}>
                        <cylinderGeometry args={[0.18, 0.18, 0.06, 8]} />
                        <meshStandardMaterial color={isSel ? '#B6DFC3' : lightTheme ? '#000000' : '#FFFFFF'} roughness={0.35} />
                      </mesh>
                      {isSel && (
                        <mesh position={[0, 0.05, 0]} rotation={[-Math.PI / 2, 0, 0]}>
                          <ringGeometry args={[0.38, 0.54, 28]} />
                          <meshBasicMaterial color="#B6DFC3" />
                        </mesh>
                      )}
                    </group>
                  );
                })}
              {(props.showDepotCustomers ?? true) && (
                <NodeLabels
                  instance={props.instance}
                  points={worldPoints}
                  candidates={props.candidates}
                  selectedNode={props.selectedNode}
                  hoveredNode={hoveredNode}
                  showAll={props.showDemandLabels ?? false}
                  staticMode={Boolean(props.reducedMotion)}
                  limit={props.quality === 'high' ? 10 : props.quality === 'balanced' ? 7 : 4}
                />
              )}
            </>
          )}

          <CameraAndPerfRig
            cameraMode={cameraMode}
            narrativePose={props.narrativePose}
            followTargetRef={followTargetRef}
            followActive={props.followRouteIdx != null}
            reducedMotion={props.reducedMotion ?? false}
            onFpsSample={props.onFpsSample}
          />
        </Canvas>
        <div
          style={{
            position: 'absolute',
            bottom: 12,
            left: 14,
            right: 14,
            pointerEvents: 'none',
            display: 'flex',
            justifyContent: 'space-between',
            gap: 10,
            flexWrap: 'wrap',
            fontSize: 12,
            lineHeight: 1.5,
          }}
        >
          <span
            style={{
              padding: '4px 11px',
              borderRadius: 999,
              background: lightTheme ? 'rgba(255,255,255,0.92)' : 'rgba(0,0,0,0.85)',
              color: lightTheme ? '#000000' : '#FFFFFF',
              border: `1px solid ${lightTheme ? '#DCDFE9' : 'rgba(168,194,213,0.19)'}`,
              fontFamily: 'var(--font-mono)',
              fontSize: 11,
            }}
          >
            {props.sceneMode === 'macro_ants'
              ? 'Illustrative feedback model · not CVRP output'
              : props.instance.edge_weight_type === 'EXPLICIT'
                ? 'Schematic Layout · Matrix Costs'
                : 'Synthetic geometry · graph distances · illustrative fleet motion'}
          </span>
        </div>
      </div>
    </WebGLErrorBoundary>
  );
}
