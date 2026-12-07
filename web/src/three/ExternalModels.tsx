import { Component, Suspense, useEffect, useMemo, useRef, type ReactNode } from 'react';
import { useGLTF } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

class ModelErrorBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

interface NormalizedModelResult {
  object: THREE.Group;
  wheels: THREE.Object3D[];
  clips: THREE.AnimationClip[];
}

function normalizeAndCloneGLTF(
  scene: THREE.Object3D,
  animations: THREE.AnimationClip[],
  targetHeight: number,
  rotY = 0,
  tintHex?: string,
): NormalizedModelResult {
  const root = new THREE.Group();
  const clone = scene.clone(true);
  clone.rotation.y = rotY;
  clone.updateMatrixWorld(true);

  const box = new THREE.Box3().setFromObject(clone);
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);

  const maxY = Math.max(size.y, 1e-4);
  const s = targetHeight / maxY;
  clone.scale.multiplyScalar(s);
  clone.updateMatrixWorld(true);

  const scaledBox = new THREE.Box3().setFromObject(clone);
  const scaledCenter = new THREE.Vector3();
  scaledBox.getCenter(scaledCenter);
  clone.position.set(-scaledCenter.x, -scaledBox.min.y, -scaledCenter.z);

  const wheels: THREE.Object3D[] = [];
  clone.traverse((obj) => {
    const lowerName = obj.name.toLowerCase();
    if (lowerName.includes('wheel')) {
      wheels.push(obj);
    }
    if ((obj as THREE.Mesh).isMesh) {
      const mesh = obj as THREE.Mesh;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      if (tintHex && (lowerName.includes('body') || lowerName.includes('door'))) {
        const prev = mesh.material;
        if (!Array.isArray(prev) && prev instanceof THREE.MeshStandardMaterial) {
          const mat = prev.clone();
          mat.color.lerp(new THREE.Color(tintHex), 0.36);
          mat.roughness = Math.min(mat.roughness, 0.55);
          mesh.material = mat;
        }
      }
    }
  });

  root.add(clone);
  return { object: root, wheels, clips: animations };
}

function LoadedDeliveryTruckGLB({
  routeColor,
  variant,
  animate,
  speed,
  selected = false,
  hovered = false,
  dimmed = false,
}: {
  routeColor: string;
  variant: 'truck' | 'van';
  animate: boolean;
  speed: number;
  selected?: boolean;
  hovered?: boolean;
  dimmed?: boolean;
}) {
  const path = variant === 'truck' ? '/models/delivery-truck.glb' : '/models/cargo-van.glb';
  const gltf = useGLTF(path, false, true);
  const wheelSpinRef = useRef(0);

  const normalized = useMemo(
    () => normalizeAndCloneGLTF(gltf.scene, gltf.animations, selected || hovered ? 0.64 : 0.54, 0, routeColor),
    [gltf.scene, gltf.animations, routeColor, selected, hovered]
  );

  useFrame((_, delta) => {
    if (!animate || normalized.wheels.length === 0) return;
    wheelSpinRef.current += delta * 6.5 * speed;
    for (const w of normalized.wheels) {
      w.rotation.x = wheelSpinRef.current;
    }
  });

  const ringColor = selected ? '#B6DFC3' : hovered ? '#FFFFFF' : routeColor;
  return (
    <group scale={hovered ? 1.1 : 1}>
      <primitive object={normalized.object} />
      {/* Route identification beacon & pulsing underglow selection ring */}
      <mesh position={[0, selected || hovered ? 0.72 : 0.6, -0.06]}>
        <boxGeometry args={[0.16, 0.06, 0.16]} />
        <meshStandardMaterial
          color={ringColor}
          emissive={ringColor}
          emissiveIntensity={dimmed ? 0.35 : selected || hovered ? 1.7 : 1.1}
          roughness={0.28}
        />
      </mesh>
      <mesh position={[0, 0.022, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[selected || hovered ? 0.36 : 0.28, selected || hovered ? 0.48 : 0.35, 28]} />
        <meshBasicMaterial color={ringColor} transparent opacity={dimmed ? 0.18 : selected || hovered ? 0.92 : 0.45} />
      </mesh>
    </group>
  );
}

export function ExternalVehicleGLB({
  routeColor,
  variant = 'truck',
  animate,
  speed,
  selected = false,
  hovered = false,
  dimmed = false,
  fallback,
}: {
  routeColor: string;
  variant?: 'truck' | 'van';
  animate: boolean;
  speed: number;
  selected?: boolean;
  hovered?: boolean;
  dimmed?: boolean;
  fallback: ReactNode;
}) {
  return (
    <ModelErrorBoundary fallback={fallback}>
      <Suspense fallback={fallback}>
        <LoadedDeliveryTruckGLB
          routeColor={routeColor}
          variant={variant}
          animate={animate}
          speed={speed}
          selected={selected}
          hovered={hovered}
          dimmed={dimmed}
        />
      </Suspense>
    </ModelErrorBoundary>
  );
}

function LoadedDepotGLB({ selected, lightTheme }: { selected: boolean; lightTheme: boolean }) {
  const gltf = useGLTF('/models/depot-warehouse.glb', false, true);
  const pulseRef = useRef<THREE.Mesh | null>(null);

  const normalized = useMemo(
    () => normalizeAndCloneGLTF(gltf.scene, gltf.animations, 1.55, 0, lightTheme ? '#FFFFFF' : '#1E1B2E'),
    [gltf.scene, gltf.animations, lightTheme]
  );

  useFrame(({ clock }) => {
    if (pulseRef.current) {
      const s = 1 + Math.sin(clock.elapsedTime * 2.6) * 0.06;
      pulseRef.current.scale.set(s, s, 1);
    }
  });

  const accent = selected ? '#B6DFC3' : '#496C87';
  return (
    <group>
      <primitive object={normalized.object} />
      <mesh ref={pulseRef} position={[0, 0.032, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[1.45, 1.62, 40]} />
        <meshBasicMaterial color={accent} transparent opacity={0.85} />
      </mesh>
      <mesh position={[0, 1.72, 0]}>
        <octahedronGeometry args={[0.16, 0]} />
        <meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={1.25} roughness={0.25} />
      </mesh>
    </group>
  );
}

export function ExternalDepotGLB({
  selected,
  lightTheme,
  fallback,
}: {
  selected: boolean;
  lightTheme: boolean;
  fallback: ReactNode;
}) {
  return (
    <ModelErrorBoundary fallback={fallback}>
      <Suspense fallback={fallback}>
        <LoadedDepotGLB selected={selected} lightTheme={lightTheme} />
      </Suspense>
    </ModelErrorBoundary>
  );
}

function LoadedLandmarkPropsGLB({ lightTheme }: { lightTheme: boolean }) {
  const hub = useGLTF('/models/industrial-hub.glb', false, true);
  const towerA = useGLTF('/models/commercial-tower-a.glb', false, true);
  const towerB = useGLTF('/models/commercial-tower-b.glb', false, true);
  const container = useGLTF('/models/shipping-container.glb', false, true);

  const models = useMemo(() => {
    const tintA = lightTheme ? '#F4F4F8' : '#1B1C28';
    const tintB = lightTheme ? '#ECEEF6' : '#151622';
    return {
      hub1: normalizeAndCloneGLTF(hub.scene, [], 1.35, 0.3, tintA).object,
      tA1: normalizeAndCloneGLTF(towerA.scene, [], 2.15, 0, tintB).object,
      tA2: normalizeAndCloneGLTF(towerA.scene, [], 1.85, Math.PI / 2, tintA).object,
      tB1: normalizeAndCloneGLTF(towerB.scene, [], 2.35, -Math.PI / 2, tintB).object,
      tB2: normalizeAndCloneGLTF(towerB.scene, [], 1.9, Math.PI, tintA).object,
      c1: normalizeAndCloneGLTF(container.scene, [], 0.42, 0.25, '#496C87').object,
      c2: normalizeAndCloneGLTF(container.scene, [], 0.42, -0.35, '#B6DFC3').object,
    };
  }, [hub.scene, towerA.scene, towerB.scene, container.scene, lightTheme]);

  return (
    <group>
      <primitive object={models.hub1} position={[-10.4, 0, -9.8]} />
      <primitive object={models.tA1} position={[10.5, 0, -10.2]} />
      <primitive object={models.tA2} position={[-10.6, 0, 10.1]} />
      <primitive object={models.tB1} position={[10.6, 0, 10.3]} />
      <primitive object={models.tB2} position={[0.2, 0, -10.8]} />
      <primitive object={models.c1} position={[-8.8, 0, -10.2]} />
      <primitive object={models.c2} position={[-7.8, 0, -10.4]} />
    </group>
  );
}

export function ExternalCityLandmarksGLB({ lightTheme }: { lightTheme: boolean }) {
  return (
    <ModelErrorBoundary fallback={null}>
      <Suspense fallback={null}>
        <LoadedLandmarkPropsGLB lightTheme={lightTheme} />
      </Suspense>
    </ModelErrorBoundary>
  );
}

function LoadedSwarmDroneGLB({ color }: { color: string }) {
  const gltf = useGLTF('/models/swarm-drone.glb', false, true);
  const mixerRef = useRef<THREE.AnimationMixer | null>(null);

  const normalized = useMemo(
    () => normalizeAndCloneGLTF(gltf.scene, gltf.animations, 0.56, 0, color),
    [gltf.scene, gltf.animations, color]
  );

  useEffect(() => {
    if (!normalized.clips.length) return;
    const mixer = new THREE.AnimationMixer(normalized.object);
    const clip = normalized.clips.find((c) => /walk|idle|run/i.test(c.name)) ?? normalized.clips[0];
    if (clip) {
      mixer.clipAction(clip).play();
    }
    mixerRef.current = mixer;
    return () => {
      mixer.stopAllAction();
    };
  }, [normalized]);

  useFrame((_, delta) => {
    mixerRef.current?.update(delta);
  });

  return <primitive object={normalized.object} />;
}

export function ExternalSwarmDroneGLB({ color, fallback }: { color: string; fallback: ReactNode }) {
  return (
    <ModelErrorBoundary fallback={fallback}>
      <Suspense fallback={fallback}>
        <LoadedSwarmDroneGLB color={color} />
      </Suspense>
    </ModelErrorBoundary>
  );
}

function LoadedMilkTruckHeroGLB({ animate, speed }: { animate: boolean; speed: number }) {
  const gltf = useGLTF('/models/cesium-milk-truck.glb', false, true);
  const mixerRef = useRef<THREE.AnimationMixer | null>(null);

  const normalized = useMemo(
    () => normalizeAndCloneGLTF(gltf.scene, gltf.animations, 0.62, 0),
    [gltf.scene, gltf.animations]
  );

  useEffect(() => {
    if (!normalized.clips.length) return;
    const mixer = new THREE.AnimationMixer(normalized.object);
    mixer.clipAction(normalized.clips[0]).play();
    mixerRef.current = mixer;
    return () => {
      mixer.stopAllAction();
    };
  }, [normalized]);

  useFrame((_, delta) => {
    if (animate) mixerRef.current?.update(delta * speed);
  });

  return <primitive object={normalized.object} />;
}

export function ExternalHeroVehicleShowcaseGLB({
  animate,
  speed,
  fallback,
}: {
  animate: boolean;
  speed: number;
  fallback: ReactNode;
}) {
  return (
    <ModelErrorBoundary fallback={fallback}>
      <Suspense fallback={fallback}>
        <LoadedMilkTruckHeroGLB animate={animate} speed={speed} />
      </Suspense>
    </ModelErrorBoundary>
  );
}

export function preloadPheromoneModels() {
  useGLTF.preload('/models/delivery-truck.glb', false, true);
  useGLTF.preload('/models/cargo-van.glb', false, true);
  useGLTF.preload('/models/depot-warehouse.glb', false, true);
}
