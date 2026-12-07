// Renders each purchased component from the B31 assembly as a still for the bill of materials.
// Build and run: npm run parts  (writes PNG data URLs that tools/viewer/render-parts.cjs saves).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

// Optional view direction per part; the default looks at the front, up and to the left.
export const VIEWS = {'adapter': [.55, .55, -1]};
// Parts that read best upright, as they sit in the handset.
export const UPRIGHT = new Set(['display', 'battery', 'front-shell', 'rear-shell', 'display-carrier']);
export const PARTS = {
  'main-board': ['LILYGO H707'],
  'display': ['Panel glass', 'E-paper active', 'Display flex envelope', 'FPC contacts'],
  'adapter': ['DESPI-C02 PCB', 'DESPI low profile parts', 'DESPI ZIF envelope'],
  'battery': ['LP803860 battery gauge'],
  'lte-antenna': ['Taoglas FXP40 antenna'],
  'gps-antenna': ['Siretta Echo 27 GPS patch'],
  'vibration-motor': ['Adafruit 1201 vibration motor'],
  'motor-driver': ['Pololu 2990 driver'],
  'microphone': ['Adafruit 3421 mic'],
  'amplifier': ['MAX98357A'],
  'speaker': ['Same Sky speaker'],
  'switch': ['Talk switch'],
  'shell-fasteners': ['M2 screw L', 'M2 nut L'],
  'board-screw': ['Board screw 1'],
  'resistor': ['Ladder Up 20k'],
  'front-shell': ['Front shell'],
  'rear-shell': ['Rear shell'],
  'keys': ['Talk key', 'Up key', 'Select key', 'Down key'],
  'display-carrier': ['Display carrier'],
};

const W = 960, H = 720;
const renderer = new THREE.WebGLRenderer({antialias: true, alpha: true, preserveDrawingBuffer: true});
renderer.setSize(W, H, false);
renderer.setClearColor(0, 0);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.append(renderer.domElement);
const scene = new THREE.Scene();
scene.add(new THREE.HemisphereLight(0xfffcf4, 0xb7c5c6, 2.2));
for (const [x, y, z, p] of [[-1, 2, 2, 2.4], [1, .3, 1, 1.2], [1, 1, -1, .8]]) {
  const l = new THREE.DirectionalLight(0xffffff, p); l.position.set(x, y, z); scene.add(l);
}

window.renderParts = async url => {
  const gltf = await new GLTFLoader().loadAsync(url);
  const root = gltf.scene; scene.add(root);
  root.updateMatrixWorld(true);
  const meshes = []; root.traverse(n => n.isMesh && meshes.push(n));
  const out = {};
  for (const [slug, names] of Object.entries(PARTS)) {
    const picked = meshes.filter(m => names.includes(m.name.replace(/_/g, ' ')) || names.includes(m.name));
    if (!picked.length) { out[slug] = null; continue; }
    meshes.forEach(m => { m.visible = picked.includes(m); });
    picked.forEach(m => { const mat = m.material; mat.transparent = false; mat.opacity = 1; mat.depthWrite = true; });
    const box = new THREE.Box3(); picked.forEach(m => box.expandByObject(m));
    const centre = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());
    const radius = size.length() / 2;
    const dir = new THREE.Vector3(...(VIEWS[slug] || window.VIEW || [-.55, .55, 1])).normalize();
    const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, radius * .01, radius * 10);
    camera.position.copy(centre).addScaledVector(dir, radius * 3);
    camera.up.set(0, 1, 0); camera.lookAt(centre); camera.updateMatrixWorld(true);
    // Fit the projected bounding box with a margin.
    const bounds = () => {
      const pts = [];
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z])
        pts.push(new THREE.Vector3(x, y, z).applyMatrix4(camera.matrixWorldInverse));
      const xs = pts.map(c => c.x), ys = pts.map(c => c.y);
      const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
      return [x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2];
    };
    let [w, h, cx, cy] = bounds();
    if (h > w * 1.6 && !UPRIGHT.has(slug)) {
      // Lay long, narrow parts on their side so every tile reads at a similar size.
      camera.up.set(-1, 0, 0); camera.lookAt(centre); camera.updateMatrixWorld(true);
      [w, h, cx, cy] = bounds();
    }
    const scale = Math.max(w / W, h / H) * 1.18;
    camera.left = cx - scale * W / 2; camera.right = cx + scale * W / 2;
    camera.top = cy + scale * H / 2; camera.bottom = cy - scale * H / 2;
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    out[slug] = renderer.domElement.toDataURL('image/png');
  }
  return out;
};
