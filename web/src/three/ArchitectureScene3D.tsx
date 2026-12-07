import { useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Html, Line, OrbitControls, RoundedBox } from '@react-three/drei';
import * as THREE from 'three';
import {
  ARCH_EDGES,
  ARCH_LAYERS,
  ARCH_MODULES,
  type ArchFlowMode,
  type ArchModuleSpec,
} from '../data/architectureGraph';

export type ArchCameraPreset = 'isometric' | 'front' | 'top';

export interface ArchitectureScene3DProps {
  selectedId: string;
  hoveredId: string | null;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
  flowMode: ArchFlowMode;
  explode: number;
  cameraPreset: ArchCameraPreset;
  cameraTrigger: number;
  autoRotate: boolean;
  packetsPlaying: boolean;
  showLabels: boolean;
  reducedMotion: boolean;
}

function getModuleWorldPos(mod: ArchModuleSpec, explode: number): [number, number, number] {
  const layer = ARCH_LAYERS.find((l) => l.id === mod.layerId) ?? ARCH_LAYERS[0];
  return [mod.position[0], layer.baseY * explode + mod.size[1] * 0.5 + 0.1, mod.position[1]];
}

const PRESET_VIEWS: Record<ArchCameraPreset, { pos: [number, number, number]; target: [number, number, number] }> = {
  isometric: { pos: [11.2, 6.6, 13.0], target: [-0.4, 0, 0] },
  front: { pos: [0.0, 0.8, 15.2], target: [0, 0, 0] },
  top: { pos: [0.01, 15.4, 4.4], target: [0, 0, 0] },
};

function ArchCameraController({
  preset,
  trigger,
  selectedPos,
  focusSelected,
  autoRotate,
  reducedMotion,
}: {
  preset: ArchCameraPreset;
  trigger: number;
  selectedPos: [number, number, number] | null;
  focusSelected: boolean;
  autoRotate: boolean;
  reducedMotion: boolean;
}) {
  const controlsRef = useRef<any>(null);
  const { camera } = useThree();
  const desiredPos = useRef(new THREE.Vector3(...PRESET_VIEWS.isometric.pos));
  const desiredTarget = useRef(new THREE.Vector3(...PRESET_VIEWS.isometric.target));
  const animating = useRef(false);

  useEffect(() => {
    const view = PRESET_VIEWS[preset];
    if (focusSelected && selectedPos) {
      desiredTarget.current.set(selectedPos[0] * 0.65, selectedPos[1], selectedPos[2] * 0.5);
      desiredPos.current.set(selectedPos[0] * 0.75 + 4.8, selectedPos[1] + 2.9, selectedPos[2] * 0.6 + 6.4);
    } else {
      desiredPos.current.set(...view.pos);
      desiredTarget.current.set(...view.target);
    }
    if (reducedMotion) {
      camera.position.copy(desiredPos.current);
      if (controlsRef.current) {
        controlsRef.current.target.copy(desiredTarget.current);
        controlsRef.current.update();
      }
      animating.current = false;
    } else {
      animating.current = true;
    }
  }, [preset, trigger, focusSelected, selectedPos, camera, reducedMotion]);

  useFrame((_, delta) => {
    if (!controlsRef.current) return;
    if (animating.current) {
      const k = Math.min(1, delta * 5.2);
      camera.position.lerp(desiredPos.current, k);
      controlsRef.current.target.lerp(desiredTarget.current, k);
      controlsRef.current.update();
      if (
        camera.position.distanceTo(desiredPos.current) < 0.04 &&
        controlsRef.current.target.distanceTo(desiredTarget.current) < 0.04
      ) {
        animating.current = false;
      }
    } else if (autoRotate && !reducedMotion) {
      controlsRef.current.update();
    }
  });

  return (
    <OrbitControls
      ref={controlsRef}
      enableDamping
      dampingFactor={0.08}
      minDistance={5.5}
      maxDistance={26}
      maxPolarAngle={Math.PI * 0.495}
      autoRotate={autoRotate && !reducedMotion}
      autoRotateSpeed={0.65}
      onStart={() => {
        animating.current = false;
      }}
    />
  );
}

function ConduitTube({
  curve,
  color,
  active,
  selectedLink,
  playing,
  phaseOffset,
}: {
  curve: THREE.CatmullRomCurve3;
  color: string;
  active: boolean;
  selectedLink: boolean;
  playing: boolean;
  phaseOffset: number;
}) {
  const tubeGeo = useMemo(() => new THREE.TubeGeometry(curve, 32, selectedLink ? 0.055 : active ? 0.036 : 0.02, 8, false), [curve, active, selectedLink]);
  const orbRef = useRef<THREE.Mesh>(null);
  const progressRef = useRef(phaseOffset % 1);

  useEffect(() => () => tubeGeo.dispose(), [tubeGeo]);

  useFrame((_, delta) => {
    if (!orbRef.current) return;
    if (playing && active) {
      progressRef.current = (progressRef.current + delta * (selectedLink ? 0.55 : 0.34)) % 1;
    }
    const p = curve.getPointAt(progressRef.current);
    orbRef.current.position.copy(p);
  });

  const opacity = selectedLink ? 0.94 : active ? 0.62 : 0.12;

  return (
    <group>
      <mesh geometry={tubeGeo}>
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={selectedLink ? 1.15 : active ? 0.45 : 0.05}
          transparent
          opacity={opacity}
          roughness={0.25}
          metalness={0.35}
        />
      </mesh>
      {active && (
        <mesh ref={orbRef}>
          <sphereGeometry args={[selectedLink ? 0.11 : 0.072, 12, 12]} />
          <meshStandardMaterial
            color="#ffffff"
            emissive={color}
            emissiveIntensity={selectedLink ? 2.2 : 1.4}
            roughness={0.1}
          />
        </mesh>
      )}
    </group>
  );
}

function ModuleMonolith({
  mod,
  worldPos,
  selected,
  hovered,
  connected,
  inFlow,
  showLabel,
  onSelect,
  onHover,
}: {
  mod: ArchModuleSpec;
  worldPos: [number, number, number];
  selected: boolean;
  hovered: boolean;
  connected: boolean;
  inFlow: boolean;
  showLabel: boolean;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
}) {
  const [w, h, d] = mod.size;
  const highlighted = selected || hovered || connected;
  const dim = !inFlow && !highlighted;
  const targetY = worldPos[1] + (selected ? 0.14 : hovered ? 0.08 : 0);

  return (
    <group
      position={[worldPos[0], targetY, worldPos[2]]}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(mod.id);
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        document.body.style.cursor = 'pointer';
        onHover(mod.id);
      }}
      onPointerOut={(e) => {
        e.stopPropagation();
        document.body.style.cursor = 'auto';
        onHover(null);
      }}
    >
      {/* Main architectural slate body */}
      <RoundedBox args={[w, h, d]} radius={0.07} smoothness={3} castShadow receiveShadow>
        <meshStandardMaterial
          color={selected ? '#213a4f' : '#162434'}
          roughness={0.36}
          metalness={0.42}
          transparent={dim}
          opacity={dim ? 0.28 : 0.96}
        />
      </RoundedBox>

      {/* Emissive top crest bar */}
      <mesh position={[0, h * 0.5 + 0.025, 0]}>
        <boxGeometry args={[w * 0.92, 0.05, d * 0.88]} />
        <meshStandardMaterial
          color={mod.accent}
          emissive={mod.accent}
          emissiveIntensity={selected ? 1.35 : hovered || connected ? 0.9 : inFlow ? 0.45 : 0.08}
          transparent={dim}
          opacity={dim ? 0.25 : 0.95}
          roughness={0.2}
        />
      </mesh>

      {/* Base selection ring */}
      {selected && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -h * 0.5 - 0.04, 0]}>
          <ringGeometry args={[Math.max(w, d) * 0.54, Math.max(w, d) * 0.63, 36]} />
          <meshBasicMaterial color="#b6dfc3" side={THREE.DoubleSide} transparent opacity={0.85} />
        </mesh>
      )}

      {(showLabel || selected || hovered) && (
        <Html position={[0, h * 0.5 + 0.28, 0]} center style={{ pointerEvents: 'none' }}>
          <div
            style={{
              background: selected ? 'rgba(12, 20, 33, 0.96)' : 'rgba(12, 20, 33, 0.86)',
              border: `1px solid ${selected ? '#B6DFC3' : hovered ? mod.accent : 'rgba(175,197,215,0.34)'}`,
              color: selected ? '#B6DFC3' : '#EEF2ED',
              borderRadius: 4,
              padding: '3px 7px',
              fontSize: selected ? 11 : 10,
              fontFamily: 'JetBrains Mono, monospace',
              fontWeight: selected ? 700 : 500,
              whiteSpace: 'nowrap',
              boxShadow: '0 4px 12px rgba(0,0,0,0.4)',
            }}
          >
            {mod.shortName}
          </div>
        </Html>
      )}
    </group>
  );
}

function TierDeck({
  tier,
  baseY,
  accent,
  name,
  hasActiveModule,
  showLabel,
}: {
  tier: number;
  baseY: number;
  accent: string;
  name: string;
  hasActiveModule: boolean;
  showLabel: boolean;
}) {
  const halfW = 5.1;
  const halfD = 1.95;
  const borderPts: [number, number, number][] = [
    [-halfW, 0.04, -halfD],
    [halfW, 0.04, -halfD],
    [halfW, 0.04, halfD],
    [-halfW, 0.04, halfD],
    [-halfW, 0.04, -halfD],
  ];

  return (
    <group position={[0, baseY, 0]}>
      <mesh receiveShadow>
        <boxGeometry args={[halfW * 2, 0.08, halfD * 2]} />
        <meshStandardMaterial
          color={hasActiveModule ? '#132234' : '#0f1a29'}
          transparent
          opacity={hasActiveModule ? 0.86 : 0.72}
          roughness={0.5}
          metalness={0.3}
        />
      </mesh>
      <Line
        points={borderPts}
        color={hasActiveModule ? accent : '#344c63'}
        lineWidth={hasActiveModule ? 1.8 : 1.0}
      />
      {showLabel && (
        <Html position={[-halfW - 1.05, 0.08, 0]} center style={{ pointerEvents: 'none' }}>
          <div
            style={{
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 9.5,
              letterSpacing: '0.07em',
              color: hasActiveModule ? accent : '#7c94a8',
              background: 'rgba(9, 16, 26, 0.9)',
              padding: '2px 7px',
              borderRadius: 3,
              border: `1px solid ${hasActiveModule ? accent : 'rgba(124,148,168,0.28)'}`,
              whiteSpace: 'nowrap',
            }}
          >
            T{tier} · {name.replace(/^L\d+\s+/, '')}
          </div>
        </Html>
      )}
    </group>
  );
}

function ArchitectureStageContent(props: ArchitectureScene3DProps & { focusSelected: boolean; onInvalidate?: () => void }) {
  const {
    selectedId,
    hoveredId,
    onSelect,
    onHover,
    flowMode,
    explode,
    cameraPreset,
    cameraTrigger,
    autoRotate,
    packetsPlaying,
    showLabels,
    reducedMotion,
    focusSelected,
  } = props;

  const modulePositions = useMemo(() => {
    const map: Record<string, [number, number, number]> = {};
    for (const m of ARCH_MODULES) {
      map[m.id] = getModuleWorldPos(m, explode);
    }
    return map;
  }, [explode]);

  const activeFocusId = hoveredId ?? selectedId;
  const connectedSet = useMemo(() => {
    const s = new Set<string>();
    for (const e of ARCH_EDGES) {
      if (e.from === activeFocusId) s.add(e.to);
      if (e.to === activeFocusId) s.add(e.from);
    }
    return s;
  }, [activeFocusId]);

  const conduitEntries = useMemo(() => {
    return ARCH_EDGES.map((edge, idx) => {
      const fromMod = ARCH_MODULES.find((m) => m.id === edge.from)!;
      const toMod = ARCH_MODULES.find((m) => m.id === edge.to)!;
      const p0 = modulePositions[edge.from];
      const p1 = modulePositions[edge.to];
      const start = new THREE.Vector3(p0[0], p0[1] + fromMod.size[1] * 0.5, p0[2]);
      const end = new THREE.Vector3(p1[0], p1[1] - toMod.size[1] * 0.5, p1[2]);
      const mid = start.clone().lerp(end, 0.5);
      // Slight radial arc outward so vertical pipes never intersect cleanly through neighboring boxes
      mid.z += (idx % 2 === 0 ? 0.55 : -0.55);
      const c1 = start.clone().lerp(mid, 0.65).add(new THREE.Vector3(0, 0.35, 0));
      const c2 = end.clone().lerp(mid, 0.65).add(new THREE.Vector3(0, -0.35, 0));
      const curve = new THREE.CatmullRomCurve3([start, c1, mid, c2, end]);
      const inFlow = flowMode === 'all' || edge.flows.includes(flowMode);
      const selectedLink = edge.from === activeFocusId || edge.to === activeFocusId;
      return { edge, curve, inFlow, selectedLink, phase: idx * 0.19 };
    });
  }, [modulePositions, flowMode, activeFocusId]);

  const selectedMod = ARCH_MODULES.find((m) => m.id === selectedId);
  const selectedLayerId = selectedMod?.layerId;

  return (
    <>
      <color attach="background" args={['#09101a']} />
      <fog attach="fog" args={['#09101a', 18, 38]} />
      <ambientLight intensity={0.75} />
      <directionalLight position={[10, 14, 12]} intensity={1.35} color="#ffffff" castShadow />
      <directionalLight position={[-9, -6, -8]} intensity={0.45} color="#6da7c9" />
      <pointLight position={[0, 5, 4]} intensity={0.6} color="#b6dfc3" distance={22} />

      <gridHelper args={[28, 28, '#233b52', '#132132']} position={[0, -3.9 * explode, 0]} />

      {/* 4 structural corner telemetry pillars linking all 5 tiers */}
      {[
        [-5.1, -1.95],
        [5.1, -1.95],
        [5.1, 1.95],
        [-5.1, 1.95],
      ].map(([cx, cz], i) => (
        <mesh key={i} position={[cx, 0, cz]}>
          <cylinderGeometry args={[0.028, 0.028, 6.9 * explode, 8]} />
          <meshStandardMaterial color="#2b455e" metalness={0.6} roughness={0.35} />
        </mesh>
      ))}

      {ARCH_LAYERS.map((layer) => (
        <TierDeck
          key={layer.id}
          tier={layer.tier}
          baseY={layer.baseY * explode}
          accent={layer.accent}
          name={layer.shortLabel}
          hasActiveModule={selectedLayerId === layer.id}
          showLabel={showLabels}
        />
      ))}

      {conduitEntries.map(({ edge, curve, inFlow, selectedLink, phase }) => (
        <ConduitTube
          key={edge.id}
          curve={curve}
          color={selectedLink ? '#B6DFC3' : edge.color}
          active={inFlow || selectedLink}
          selectedLink={selectedLink}
          playing={packetsPlaying && !reducedMotion}
          phaseOffset={phase}
        />
      ))}

      {ARCH_MODULES.map((mod) => (
        <ModuleMonolith
          key={mod.id}
          mod={mod}
          worldPos={modulePositions[mod.id]}
          selected={mod.id === selectedId}
          hovered={mod.id === hoveredId}
          connected={connectedSet.has(mod.id)}
          inFlow={flowMode === 'all' || mod.flows.includes(flowMode)}
          showLabel={showLabels}
          onSelect={onSelect}
          onHover={onHover}
        />
      ))}

      <ArchCameraController
        preset={cameraPreset}
        trigger={cameraTrigger}
        selectedPos={modulePositions[selectedId] ?? null}
        focusSelected={focusSelected}
        autoRotate={autoRotate}
        reducedMotion={reducedMotion}
      />
    </>
  );
}

function DemandInvalidator({ deps }: { deps: unknown[] }) {
  const { invalidate } = useThree();
  useEffect(() => {
    invalidate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invalidate, ...deps]);
  return null;
}

export function ArchitectureScene3D(props: ArchitectureScene3DProps & { focusSelected: boolean }) {
  const [contextLost, setContextLost] = useState(false);
  const continuous = (props.packetsPlaying || props.autoRotate) && !props.reducedMotion;

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative' }}>
      <Canvas
        shadows
        frameloop={continuous ? 'always' : 'demand'}
        dpr={[1, 2]}
        camera={{ position: PRESET_VIEWS.isometric.pos, fov: 40, near: 0.1, far: 100 }}
        onCreated={({ gl }) => {
          const el = gl.domElement;
          el.addEventListener('webglcontextlost', (e) => {
            e.preventDefault();
            setContextLost(true);
          });
          el.addEventListener('webglcontextrestored', () => setContextLost(false));
        }}
      >
        <DemandInvalidator
          deps={[
            props.selectedId,
            props.hoveredId,
            props.flowMode,
            props.explode,
            props.cameraPreset,
            props.cameraTrigger,
            props.focusSelected,
            props.showLabels,
          ]}
        />
        <ArchitectureStageContent {...props} />
      </Canvas>
      {contextLost && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'grid',
            placeItems: 'center',
            background: '#09101a',
            color: '#b6dfc3',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 13,
          }}
        >
          WebGL context lost — switch to 2D Blueprint above or reload page.
        </div>
      )}
    </div>
  );
}

export default ArchitectureScene3D;
