import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const viewport = document.querySelector('#viewport');
const status = document.querySelector('#viewer-status');
const buttons = [...document.querySelectorAll('[data-layer]')];
const origin = new THREE.Vector3(-0.115, 0.045, 0.215);
const surfaces = new Set(['Frontshell', 'Rearshell', 'Front_shell', 'Rear_shell']);
const glass = new Set(['Panelglass', 'E-paperactive', 'Panel_glass', 'E-paper_active']);
let renderer, scene, camera, orbit, assembly, observer;
let mode = 'transparent';
function draw() { renderer.render(scene, camera); }
function resetView() {
  camera.position.copy(origin);
  orbit.target.set(0,0,0);
  camera.zoom = 1;
  camera.updateProjectionMatrix();
  orbit.update();
  draw();
}
function choose(next) {
  mode = next;
  if (!assembly) return;
  assembly.traverse(node => {
    if (!node.isMesh) return;
    const name = node.name.replace(/[ _]/g, '');
    const shell = surfaces.has(name);
    const display = glass.has(name);
    node.visible = !(mode === 'internals' && (shell || display));
    if (shell || display) {
      const alpha = mode === 'transparent' ? (shell ? 0.18 : 0.055) : 1;
      node.material.transparent = alpha < 1;
      node.material.depthWrite = alpha === 1;
      node.material.opacity = alpha;
      node.material.needsUpdate = true;
      node.renderOrder = alpha < 1 ? (shell ? 3 : 2) : 0;
    }
  });
  for (const button of buttons)
    button.setAttribute('aria-pressed', String(button.dataset.layer === mode));
  draw();
}
function setSize() {
  const {width, height} = viewport.getBoundingClientRect();
  if (!width || !height) return;
  const half = .079;
  camera.left = -half * width/height;
  camera.right = -camera.left;
  camera.top = half;
  camera.bottom = -half;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height, false);
  draw();
}
function unavailable() {
  viewport.dataset.ready = 'false';
  status.textContent = '3D is unavailable here. The cutaway and downloadable model are available below.';
  for (const button of [...buttons,...document.querySelectorAll('[data-camera]')]) button.disabled = true;
}
async function load() {
  try {
    renderer = new THREE.WebGLRenderer({antialias:true, alpha:true});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0, 0);
    renderer.domElement.tabIndex = 0;
    renderer.domElement.setAttribute('aria-label','3D handset. Use the arrow keys to rotate and plus or minus to zoom.');
    viewport.prepend(renderer.domElement);
    scene = new THREE.Scene();
    camera = new THREE.OrthographicCamera(-.1,.1,.08,-.08,.001,2);
    orbit = new OrbitControls(camera, renderer.domElement);
    orbit.enablePan = false; orbit.enableDamping = false;
    orbit.minZoom = .65; orbit.maxZoom = 3.5;
    // Never trap the page: the wheel zooms only with Ctrl or Cmd held, and on
    // touch screens a vertical swipe still scrolls; a sideways drag turns it.
    orbit.enableZoom = false;
    viewport.addEventListener('wheel', event => { orbit.enableZoom = event.ctrlKey || event.metaKey; }, {capture:true, passive:true});
    if (matchMedia('(pointer: coarse)').matches) {
      orbit.enableZoom = true; // Pinch.
      renderer.domElement.style.touchAction = 'pan-y';
    }
    orbit.addEventListener('change',draw);
    scene.add(new THREE.HemisphereLight(0xfffcf4,0xb7c5c6,2.1));
    for (const [x,y,z,power] of [[-1,2,2,2.5],[1,.3,1,1.3],[1,1,-1,.9]]) {
      const light = new THREE.DirectionalLight(0xffffff,power);
      light.position.set(x,y,z);scene.add(light);
    }
    resetView(); setSize();
    const gltf = await new GLTFLoader().loadAsync(new URL('handset.glb', import.meta.url).href);
    assembly = gltf.scene; scene.add(assembly);
    choose(mode); viewport.dataset.ready='true';
    status.textContent = (matchMedia('(pointer: coarse)').matches ? 'Drag sideways to turn it. Pinch to zoom.' : 'Drag to turn it. Hold Ctrl and scroll to zoom.');
    observer=new ResizeObserver(setSize);observer.observe(viewport);
    for(const button of buttons) {
      button.disabled=false;
      button.addEventListener('click',()=>choose(button.dataset.layer));
    }
    function zoom(factor) {
      camera.zoom = THREE.MathUtils.clamp(camera.zoom * factor,orbit.minZoom,orbit.maxZoom);
      camera.updateProjectionMatrix();draw();
    }
    for (const button of document.querySelectorAll('[data-camera]')) {
      button.disabled=false;
      button.addEventListener('click',()=> {
        if(button.dataset.camera === 'reset') resetView();
        else zoom(button.dataset.camera === 'in' ? 1.25 : .8);
      });
    }
    renderer.domElement.addEventListener('keydown',event=>{
      if(!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','+','=','-','Home'].includes(event.key)) return;
      event.preventDefault();
      if(event.key==='Home') resetView();
      else if(['+','=','-'].includes(event.key)) zoom(event.key==='-' ? .8 : 1.25);
      else {
        const rotate = new THREE.Spherical().setFromVector3(camera.position.clone().sub(orbit.target));
        rotate.theta += event.key==='ArrowLeft' ? -.17 : event.key==='ArrowRight' ? .17 : 0;
        rotate.phi += event.key==='ArrowUp' ? -.14 : event.key==='ArrowDown' ? .14 : 0;
        rotate.makeSafe();camera.position.setFromSpherical(rotate).add(orbit.target);orbit.update();
      }
    });
    // Until the reader takes hold of the model, scrolling past it turns the handset
    // slowly on its turntable, so the section shows its depth without a click.
    const section = viewport.closest('section');
    const still = matchMedia('(prefers-reduced-motion: reduce)');
    const home = new THREE.Spherical().setFromVector3(origin);
    let held = false, queued = false;
    const release = () => { held = true; };
    renderer.domElement.addEventListener('pointerdown', release);
    renderer.domElement.addEventListener('wheel', event => { if (event.ctrlKey || event.metaKey) release(); }, {passive:true});
    renderer.domElement.addEventListener('keydown', release);
    for (const button of document.querySelectorAll('[data-camera],[data-layer]')) button.addEventListener('click', release);
    const turn = () => {
      queued = false;
      if (held || still.matches || !section) return;
      const r = section.getBoundingClientRect();
      const p = THREE.MathUtils.clamp((innerHeight - r.top) / (innerHeight + r.height), 0, 1);
      const view = home.clone();
      view.theta += (p - .5) * 3.2;
      view.phi += (.5 - p) * .4;
      view.makeSafe();
      camera.position.setFromSpherical(view);
      orbit.target.set(0,0,0); orbit.update(); draw();
    };
    addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(turn); } }, {passive:true});
    turn();
    renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();unavailable()});
    renderer.domElement.addEventListener('webglcontextrestored',()=>{
      viewport.dataset.ready='true';
      for(const button of [...buttons,...document.querySelectorAll('[data-camera]')]) button.disabled=false;
      status.textContent=(matchMedia('(pointer: coarse)').matches ? 'Drag sideways to turn it. Pinch to zoom.' : 'Drag to turn it. Hold Ctrl and scroll to zoom.'); draw();
    });
  } catch { unavailable(); }
}
load();
