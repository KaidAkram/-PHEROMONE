import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';

type Point = { x: number; z: number };
export type BuildingMass = { x: number; z: number; w: number; d: number; h: number; base: number; tone: number };

/** Original miniature scenery. Streets and trees never enter the solver cost matrix. */
export function CityDistricts({ points, lightTheme }: { points: Point[]; lightTheme: boolean }) {
  const roads = useRef<THREE.InstancedMesh>(null);
  const trees = useRef<THREE.InstancedMesh>(null);
  const trunks = useRef<THREE.InstancedMesh>(null);
  const locations = useMemo(() => {
    const result: Point[] = [];
    for (const [cx, cz] of [[-9.8, -9.5], [9.6, 9.5], [-9.5, 9.8]]) {
      for (let i = 0; i < 7; i++) {
        const x = cx + ((i % 3) - 1) * .65;
        const z = cz + (Math.floor(i / 3) - 1) * .63;
        if (points.every(p => Math.hypot(p.x - x, p.z - z) > 1.1)) result.push({ x, z });
      }
    }
    return result;
  }, [points]);
  useEffect(() => {
    const dummy = new THREE.Object3D();
    for (let i = 0; i < 24; i++) {
      const c = -11.55 + (i % 12) * 2.1;
      dummy.position.set(i < 12 ? c : 0, .012, i < 12 ? 0 : c);
      dummy.scale.set(i < 12 ? .32 : 24.4, .018, i < 12 ? 24.4 : .32);
      dummy.updateMatrix(); roads.current?.setMatrixAt(i, dummy.matrix);
    }
    if (roads.current) roads.current.instanceMatrix.needsUpdate = true;
    locations.forEach((p, i) => {
      dummy.position.set(p.x, .23, p.z); dummy.scale.set(.045, .45, .045); dummy.updateMatrix();
      trunks.current?.setMatrixAt(i, dummy.matrix);
      dummy.position.set(p.x, .58, p.z); dummy.scale.set(.24, .38 + (i % 3) * .06, .24); dummy.updateMatrix();
      trees.current?.setMatrixAt(i, dummy.matrix);
    });
    if (trees.current) trees.current.instanceMatrix.needsUpdate = true;
    if (trunks.current) trunks.current.instanceMatrix.needsUpdate = true;
  }, [locations]);
  return <group>
    <instancedMesh ref={roads} args={[undefined, undefined, 24]} receiveShadow>
      <boxGeometry /><meshStandardMaterial color={lightTheme ? '#C5D0D1' : '#263E4C'} roughness={1} />
    </instancedMesh>
    {locations.length > 0 && <>
      <instancedMesh ref={trunks} args={[undefined, undefined, locations.length]}><boxGeometry /><meshStandardMaterial color="#667064" roughness={1} /></instancedMesh>
      <instancedMesh ref={trees} args={[undefined, undefined, locations.length]} castShadow><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color={lightTheme ? '#7F9D87' : '#668F7D'} roughness={1} /></instancedMesh>
    </>}
    {points[0] && <group position={[points[0].x, .028, points[0].z]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[3.5, 3.2]} /><meshStandardMaterial color={lightTheme ? '#D4E0D8' : '#365448'} roughness={1} /></mesh>
      {[-1, 0, 1].map(i => <mesh key={i} position={[i * .7, .012, 1.16]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[.035, .65]} /><meshBasicMaterial color="#ABC5B5" /></mesh>)}
    </group>}
  </group>;
}

/** A single draw call gives the massing facades readable scale and depth. */
export function CityFacades({ buildings, lightTheme }: { buildings: BuildingMass[]; lightTheme: boolean }) {
  const mesh = useRef<THREE.InstancedMesh>(null);
  const windows = useMemo(() => {
    const rows: { x: number; y: number; z: number; side: boolean }[] = [];
    buildings.forEach((b, index) => {
      if (b.h < .6 || b.w < .5 || b.d < .5) return;
      for (let floor = .26; floor < b.h - .1; floor += .27) {
        for (let x = -.3 * b.w; x <= .31 * b.w; x += .24) {
          if ((index + Math.round(floor * 10) + Math.round(x * 20)) % 4 === 0) continue;
          rows.push({ x: b.x + x, y: b.base + floor, z: b.z + b.d / 2 + .009, side: false });
        }
        for (let z = -.3 * b.d; z <= .31 * b.d; z += .24) rows.push({ x: b.x + b.w / 2 + .009, y: b.base + floor, z: b.z + z, side: true });
      }
    });
    return rows;
  }, [buildings]);
  useEffect(() => {
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    windows.forEach((w, i) => {
      dummy.position.set(w.x, w.y, w.z); dummy.scale.set(w.side ? .016 : .09, .095, w.side ? .09 : .016); dummy.updateMatrix();
      mesh.current?.setMatrixAt(i, dummy.matrix);
      color.set(i % 5 === 0 ? '#D8C6A1' : lightTheme ? '#6B8594' : '#9BB6C5'); mesh.current?.setColorAt(i, color);
    });
    if (mesh.current) { mesh.current.instanceMatrix.needsUpdate = true; if (mesh.current.instanceColor) mesh.current.instanceColor.needsUpdate = true; }
  }, [windows, lightTheme]);
  if (!windows.length) return null;
  return <instancedMesh ref={mesh} args={[undefined, undefined, windows.length]}><boxGeometry /><meshBasicMaterial transparent opacity={lightTheme ? .5 : .72} /></instancedMesh>;
}
