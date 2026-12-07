from pathlib import Path
p=Path('web/src/three/CityScene3D.tsx')
s=p.read_text(encoding='utf-8')
start=s.index('function CameraAndPerfRig(')
end=s.index('export function CityScene3D(', start)
s=s[:start]+'''function CameraAndPerfRig({
  cameraMode, narrativePose, followTargetRef, followActive, reducedMotion, onFpsSample,
  cameraResetKey = 0, cameraZoom = 1, autoRotate = false, focusNode, focusRouteIdx, focusKey,
  worldPoints, routes,
}: {
  cameraMode: CameraMode;
  narrativePose?: CityScene3DProps['narrativePose'];
  followTargetRef: React.MutableRefObject<{ active: boolean; pos: THREE.Vector3; dir: THREE.Vector3 }>;
  followActive: boolean;
  reducedMotion: boolean;
  onFpsSample?: (fps: number) => void;
  cameraResetKey?: number; cameraZoom?: number; autoRotate?: boolean;
  focusNode?: number | null; focusRouteIdx?: number | null; focusKey?: number;
  worldPoints: Vec2[]; routes: number[][];
}) {
  const { camera, size, invalidate, pointer } = useThree();
  const targetVec = useMemo(() => new THREE.Vector3(), []);
  const posVec = useMemo(() => new THREE.Vector3(), []);
  const lastTarget = useRef(new THREE.Vector3());
  const goal = useRef({ position: new THREE.Vector3(), target: new THREE.Vector3(), active: false });
  const frameStats = useRef({ frames: 0, elapsed: 0 });
  const orbitRef = useRef<{ target: THREE.Vector3; update: () => void } | null>(null);
  const previousZoom = useRef(cameraZoom);
  const framingScale = Math.min(2.4, Math.max(1, 1.2 / Math.max(.35, size.width / Math.max(1, size.height))));
  const [px, py, pz] = narrativePose?.position ?? [23, 24, 27];
  const [tx, ty, tz] = narrativePose?.target ?? [0, 0, 0];

  const moveTo = (position: THREE.Vector3, target: THREE.Vector3) => {
    goal.current.position.copy(position); goal.current.target.copy(target); goal.current.active = true;
    invalidate();
  };

  useEffect(() => {
    if (!size.width || !size.height || followActive) return;
    const target = new THREE.Vector3(tx, ty, tz);
    const position = cameraMode === 'overhead'
      ? target.clone().add(new THREE.Vector3(0, 31 * framingScale / cameraZoom, .01))
      : new THREE.Vector3(px, py, pz).sub(target).multiplyScalar(framingScale / cameraZoom).add(target);
    moveTo(position, target);
    previousZoom.current = cameraZoom;
    // Pose coordinates intentionally depend on values, not freshly allocated tuples.
  }, [cameraMode, cameraResetKey, framingScale, px, py, pz, tx, ty, tz, followActive, size.width, size.height]);

  useEffect(() => {
    if (cameraZoom === previousZoom.current || followActive) return;
    const target = orbitRef.current?.target ?? lastTarget.current;
    const position = camera.position.clone().sub(target).multiplyScalar(previousZoom.current / cameraZoom).add(target);
    previousZoom.current = cameraZoom;
    moveTo(position, target);
  }, [cameraZoom, camera, followActive]);

  useEffect(() => {
    if (followActive || (focusNode == null && focusRouteIdx == null)) return;
    const indices = focusNode != null ? [focusNode] : [0, ...(routes[focusRouteIdx ?? -1] ?? [])];
    const selected = indices.map(i => worldPoints[i]).filter((p): p is Vec2 => Boolean(p));
    if (!selected.length) return;
    const bounds = new THREE.Box3().setFromPoints(selected.map(p => new THREE.Vector3(p.x, 0, p.z)));
    const target = bounds.getCenter(new THREE.Vector3());
    target.y = .45;
    const extent = bounds.getSize(new THREE.Vector3());
    const distance = Math.min(40, Math.max(focusNode != null ? 8 : 13, Math.max(extent.x, extent.z) * 1.9)) * framingScale;
    const direction = camera.position.clone().sub(orbitRef.current?.target ?? lastTarget.current).normalize();
    if (direction.lengthSq() < .1) direction.set(.6, .65, .7).normalize();
    moveTo(target.clone().addScaledVector(direction, distance), target);
  }, [focusNode, focusRouteIdx, focusKey, cameraMode, worldPoints, routes, followActive]);

  useFrame((_, delta) => {
    frameStats.current.frames++;
    frameStats.current.elapsed += delta;
    if (frameStats.current.elapsed >= 1) {
      onFpsSample?.(Math.round(frameStats.current.frames / frameStats.current.elapsed));
      frameStats.current = { frames: 0, elapsed: 0 };
    }
    const blend = reducedMotion ? 1 : 1 - Math.exp(-6 * Math.min(delta, .1));
    if (followActive && followTargetRef.current.active) {
      const { pos, dir } = followTargetRef.current;
      posVec.set(pos.x - dir.x * 5.2 + 1.8, pos.y + 3.8, pos.z - dir.z * 5.2 + 1.8);
      targetVec.set(pos.x + dir.x * 1.4, pos.y + .35, pos.z + dir.z * 1.4);
      camera.position.lerp(posVec, blend); lastTarget.current.lerp(targetVec, blend); camera.lookAt(lastTarget.current);
      return;
    }
    if (goal.current.active) {
      camera.position.lerp(goal.current.position, blend);
      lastTarget.current.lerp(goal.current.target, blend);
      if (orbitRef.current && cameraMode === 'orbit') { orbitRef.current.target.copy(lastTarget.current); orbitRef.current.update(); }
      camera.lookAt(lastTarget.current);
      if (camera.position.distanceToSquared(goal.current.position) < .0004 && lastTarget.current.distanceToSquared(goal.current.target) < .0004) goal.current.active = false;
      return;
    }
    if (cameraMode === 'narrative') {
      targetVec.set(tx, ty, tz);
      posVec.set(px, py, pz).sub(targetVec).multiplyScalar(framingScale / cameraZoom).add(targetVec);
      if (!reducedMotion) { posVec.x += pointer.x * .75; posVec.y += pointer.y * .3; }
      camera.position.lerp(posVec, blend); lastTarget.current.copy(targetVec); camera.lookAt(targetVec);
    } else if (cameraMode === 'orbit' && orbitRef.current) lastTarget.current.copy(orbitRef.current.target);
  }, -1);

  return cameraMode === 'orbit' && !followActive ? <OrbitControls
    ref={controls => { orbitRef.current = controls; }}
    enableDamping={!reducedMotion} dampingFactor={.085}
    enableZoom enablePan screenSpacePanning minDistance={4} maxDistance={60 * framingScale}
    minPolarAngle={.12} maxPolarAngle={Math.PI / 2.12}
    autoRotate={autoRotate && !reducedMotion} autoRotateSpeed={.45}
    onStart={() => { goal.current.active = false; }}
  /> : null;
}

''' +s[end:]
p.write_text(s,encoding='utf-8')
