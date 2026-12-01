import { Simulation3DSpec } from "@apollon/schemas";
import { useEffect, useRef } from "react";
import { StyleSheet, View } from "react-native";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

export interface ThreeSurfaceProps {
  simulation: Simulation3DSpec;
  playbackProgress: number;
  selectedObjectId: string | null;
  isDark: boolean;
  onSelectObject: (id: string) => void;
}

export function ThreeSurface({
  simulation,
  playbackProgress,
  selectedObjectId,
  isDark,
  onSelectObject,
}: ThreeSurfaceProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const animatedMeshRef = useRef<THREE.Mesh | null>(null);
  const objectMeshesRef = useRef<Map<string, THREE.Mesh>>(new Map());
  const onSelectRef = useRef(onSelectObject);
  useEffect(() => {
    onSelectRef.current = onSelectObject;
  }, [onSelectObject]);

  // Rebuild Three.js scene when simulation geometry changes
  useEffect(() => {
    const container = hostRef.current;
    if (!container) {
      return;
    }

    const width = Math.max(container.clientWidth || 640, 300);
    const height = Math.max(container.clientHeight || 360, 260);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(isDark ? 0x050505 : 0xf6f6f6);

    const camera = new THREE.PerspectiveCamera(50, width / height, 0.1, 500);
    camera.position.set(12, 9, 14);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.enablePan = true;
    controls.enableZoom = true;

    const ambient = new THREE.AmbientLight(0xffffff, 0.75);
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.85);
    dirLight.position.set(12, 18, 10);
    scene.add(ambient, dirLight);

    const grid = new THREE.GridHelper(24, 24, isDark ? 0x444444 : 0xcccccc, isDark ? 0x222222 : 0xe5e5e5);
    const axes = new THREE.AxesHelper(6);
    scene.add(grid, axes);

    // Trajectory curves
    for (const traj of simulation.trajectory_points) {
      const pts = traj.map((frame) => new THREE.Vector3(frame[1], frame[2], frame[3]));
      if (pts.length >= 2) {
        const geom = new THREE.BufferGeometry().setFromPoints(pts);
        const mat = new THREE.LineBasicMaterial({ color: 0x2563eb });
        scene.add(new THREE.Line(geom, mat));
      }
    }

    // Vector field arrows
    if (simulation.field_vectors) {
      for (const fv of simulation.field_vectors) {
        const origin = new THREE.Vector3(fv[0], fv[1], fv[2]);
        const dirVec = new THREE.Vector3(fv[3], fv[4], fv[5]);
        const mag = dirVec.length();
        if (mag > 1e-6) {
          const arrowLen = Math.min(1.4, 0.3 + 0.45 * Math.log1p(mag));
          const arrow = new THREE.ArrowHelper(
            dirVec.clone().normalize(),
            origin,
            arrowLen,
            simulation.objects[0]?.color === "#DC2626" ? 0xdc2626 : 0x2563eb
          );
          scene.add(arrow);
        }
      }
    }

    // Scene objects
    const meshMap = new Map<string, THREE.Mesh>();
    objectMeshesRef.current = meshMap;
    animatedMeshRef.current = null;

    simulation.objects.forEach((obj, idx) => {
      const geom = new THREE.SphereGeometry(obj.radius ?? 0.35, 24, 24);
      const mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(obj.color),
        emissive: obj.id === selectedObjectId ? new THREE.Color(0x333333) : new THREE.Color(0x000000),
      });
      const mesh = new THREE.Mesh(geom, mat);
      mesh.position.set(obj.position[0], obj.position[1], obj.position[2]);
      mesh.userData = { objectId: obj.id };
      scene.add(mesh);
      meshMap.set(obj.id, mesh);
      if (idx === 0 || obj.id === "spacecraft" || obj.id === "probe" || obj.id === "projectile") {
        animatedMeshRef.current = mesh;
      }
    });

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const handleClick = (ev: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(Array.from(meshMap.values()));
      if (hits.length > 0) {
        const hitId = hits[0].object.userData?.objectId as string | undefined;
        if (hitId) {
          onSelectRef.current(hitId);
        }
      }
    };
    renderer.domElement.addEventListener("click", handleClick);

    const handleResize = () => {
      const w = Math.max(container.clientWidth || 640, 300);
      const h = Math.max(container.clientHeight || 360, 260);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", handleResize);

    let rafId = 0;
    const renderLoop = () => {
      rafId = window.requestAnimationFrame(renderLoop);
      controls.update();
      renderer.render(scene, camera);
    };
    renderLoop();

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", handleResize);
      renderer.domElement.removeEventListener("click", handleClick);
      controls.dispose();
      renderer.dispose();
    };
  }, [simulation, isDark, selectedObjectId]);

  // Update moving object position along verified trajectory frames on timeline scrub/playback
  useEffect(() => {
    const mesh = animatedMeshRef.current;
    const traj = simulation.trajectory_points[0];
    if (!mesh || !traj || traj.length === 0) {
      return;
    }
    const idx = Math.min(traj.length - 1, Math.max(0, Math.round(playbackProgress * (traj.length - 1))));
    const frame = traj[idx];
    mesh.position.set(frame[1], frame[2], frame[3]);
  }, [playbackProgress, simulation]);

  return (
    <View style={styles.container}>
      <div
        ref={hostRef}
        style={{ width: "100%", height: "100%", minHeight: 320, touchAction: "none" }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    minHeight: 320,
    width: "100%",
    overflow: "hidden",
  },
});
