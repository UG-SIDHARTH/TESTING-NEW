import { Simulation3DSpec } from "@apollon/schemas";
import { ComponentType, useEffect, useMemo, useRef } from "react";
import { StyleSheet, View } from "react-native";
import { WebView, WebViewMessageEvent } from "react-native-webview";

const TypedWebView = WebView as unknown as ComponentType<Record<string, unknown>>;

export interface ThreeSurfaceProps {
  simulation: Simulation3DSpec;
  playbackProgress: number;
  selectedObjectId: string | null;
  isDark: boolean;
  onSelectObject: (id: string) => void;
}

function buildHtmlSurface(simJson: string, isDark: boolean): string {
  const bg = isDark ? "#050505" : "#F6F6F6";
  return `<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <style>html, body, canvas { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: ${bg}; }</style>
</head>
<body>
  <canvas id="scene"></canvas>
  <script type="module">
    import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.174.0/build/three.module.js';
    import { OrbitControls } from 'https://cdn.jsdelivr.net/npm/three@0.174.0/examples/jsm/controls/OrbitControls.js';

    const sim = ${simJson};
    const canvas = document.getElementById('scene');
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('${bg}');
    const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 500);
    camera.position.set(12, 9, 14);
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    scene.add(new THREE.AmbientLight(0xffffff, 0.75));
    const dl = new THREE.DirectionalLight(0xffffff, 0.85);
    dl.position.set(12, 18, 10);
    scene.add(dl, new THREE.GridHelper(24, 24), new THREE.AxesHelper(6));

    for (const traj of sim.trajectory_points || []) {
      const pts = traj.map(f => new THREE.Vector3(f[1], f[2], f[3]));
      if (pts.length >= 2) {
        scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x2563eb })));
      }
    }

    let mover = null;
    const meshes = [];
    (sim.objects || []).forEach((obj, idx) => {
      const m = new THREE.Mesh(
        new THREE.SphereGeometry(obj.radius || 0.35, 20, 20),
        new THREE.MeshStandardMaterial({ color: obj.color })
      );
      m.position.set(...obj.position);
      m.userData = { id: obj.id };
      scene.add(m);
      meshes.push(m);
      if (idx === 0 || ['spacecraft', 'probe', 'projectile'].includes(obj.id)) mover = m;
    });

    window.addEventListener('message', (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'progress' && mover && sim.trajectory_points?.[0]?.length) {
          const t = sim.trajectory_points[0];
          const i = Math.min(t.length - 1, Math.max(0, Math.round(msg.value * (t.length - 1))));
          mover.position.set(t[i][1], t[i][2], t[i][3]);
        }
      } catch {}
    });

    const rc = new THREE.Raycaster();
    const ptr = new THREE.Vector2();
    canvas.addEventListener('click', (e) => {
      ptr.x = (e.clientX / window.innerWidth) * 2 - 1;
      ptr.y = -(e.clientY / window.innerHeight) * 2 + 1;
      rc.setFromCamera(ptr, camera);
      const hits = rc.intersectObjects(meshes);
      if (hits.length > 0 && window.ReactNativeWebView) {
        window.ReactNativeWebView.postMessage(JSON.stringify({ type: 'select', id: hits[0].object.userData.id }));
      }
    });

    function loop() { requestAnimationFrame(loop); controls.update(); renderer.render(scene, camera); }
    loop();
  </script>
</body>
</html>`;
}

export function ThreeSurface({
  simulation,
  playbackProgress,
  isDark,
  onSelectObject,
}: ThreeSurfaceProps) {
  const webRef = useRef<{ postMessage: (msg: string) => void } | null>(null);
  const html = useMemo(() => buildHtmlSurface(JSON.stringify(simulation), isDark), [simulation, isDark]);

  useEffect(() => {
    webRef.current?.postMessage(JSON.stringify({ type: "progress", value: playbackProgress }));
  }, [playbackProgress]);

  const handleMessage = (ev: WebViewMessageEvent) => {
    try {
      const msg = JSON.parse(ev.nativeEvent.data) as { type?: string; id?: string };
      if (msg.type === "select" && msg.id) {
        onSelectObject(msg.id);
      }
    } catch {
      // Ignore malformed bridge events.
    }
  };

  return (
    <View style={styles.container}>
      <TypedWebView
        ref={webRef}
        originWhitelist={["*"]}
        source={{ html }}
        onMessage={handleMessage}
        javaScriptEnabled
        style={styles.webview}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, minHeight: 320, width: "100%" },
  webview: { flex: 1, backgroundColor: "transparent" },
});
