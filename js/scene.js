// 3D background: a wireframe "core" inside particle rings, a star field and a moving grid floor.
// Uses the global THREE object loaded from the CDN in index.html.

import { reduceMotion } from './utils.js';

const hasThree = () => typeof window.THREE !== 'undefined';

/** Shared animation state. Other modules change speed and colour through the helpers below. */
const state = {
  speed: 1,
  color: hasThree() ? new THREE.Color('#3cf2ff') : null,
  target: hasThree() ? new THREE.Color('#3cf2ff') : null,
};

/** Spin the core faster (e.g. while the AI is working). */
export function setSpeed(speed) {
  state.speed = speed;
}

/** Fade the core towards a new colour (used to reflect the final score). */
export function setTone(hex) {
  if (hasThree()) state.target = new THREE.Color(hex);
}

export function initScene(canvas) {
  if (!hasThree()) return;

  const small = innerWidth < 700; // fewer particles and lower resolution on phones
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, small ? 1.25 : 2));

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x05070d, 0.045);
  const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 200);
  camera.position.set(0, 1.2, 9);

  // --- the core: outer icosahedron, inner icosahedron, soft glow sphere
  const core = new THREE.Group();
  const outer = new THREE.Mesh(
    new THREE.IcosahedronGeometry(1.6, 1),
    new THREE.MeshBasicMaterial({ color: 0x3cf2ff, wireframe: true, transparent: true, opacity: 0.85 }),
  );
  const inner = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.95, 0),
    new THREE.MeshBasicMaterial({ color: 0xff3d9a, wireframe: true, transparent: true, opacity: 0.6 }),
  );
  const glow = new THREE.Mesh(
    new THREE.SphereGeometry(0.7, 24, 24),
    new THREE.MeshBasicMaterial({ color: 0x3cf2ff, transparent: true, opacity: 0.18 }),
  );
  core.add(outer, inner, glow);

  // --- three tilted particle rings around the core
  const rings = [];
  for (let k = 0; k < 3; k++) {
    const count = small ? 260 : 520;
    const radius = 2.4 + k * 0.75;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const angle = Math.random() * Math.PI * 2;
      const jitter = (Math.random() - 0.5) * 0.25;
      positions[i * 3] = Math.cos(angle) * (radius + jitter);
      positions[i * 3 + 1] = (Math.random() - 0.5) * 0.12;
      positions[i * 3 + 2] = Math.sin(angle) * (radius + jitter);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const ring = new THREE.Points(
      geometry,
      new THREE.PointsMaterial({ color: k === 1 ? 0xff3d9a : 0x3cf2ff, size: 0.035, transparent: true, opacity: 0.8 }),
    );
    ring.rotation.x = 0.35 + k * 0.42;
    ring.rotation.z = k * 0.6;
    rings.push(ring);
    core.add(ring);
  }
  scene.add(core);

  // --- star field
  const stars = new THREE.BufferGeometry();
  const starPositions = new Float32Array(1500 * 3);
  for (let i = 0; i < starPositions.length; i++) starPositions[i] = (Math.random() - 0.5) * 80;
  stars.setAttribute('position', new THREE.BufferAttribute(starPositions, 3));
  scene.add(
    new THREE.Points(
      stars,
      new THREE.PointsMaterial({ color: 0x8fb8ff, size: 0.05, transparent: true, opacity: 0.55 }),
    ),
  );

  // --- grid floor that scrolls towards the viewer
  const grid = new THREE.GridHelper(80, 60, 0x3cf2ff, 0x1a3a5a);
  grid.position.y = -3.2;
  grid.material.transparent = true;
  grid.material.opacity = 0.28;
  scene.add(grid);

  // --- camera follows the mouse slightly (parallax)
  let mouseX = 0;
  let mouseY = 0;
  addEventListener('pointermove', (e) => {
    mouseX = e.clientX / innerWidth - 0.5;
    mouseY = e.clientY / innerHeight - 0.5;
  });

  function resize() {
    const w = innerWidth;
    const h = innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    // desktop: core sits far back behind the headline; phones: pushed back and up behind the header
    const desktop = w > 900;
    core.position.set(desktop ? -4.2 : 0, desktop ? 0.4 : 3.2, desktop ? -4 : -6);
    // dim the wireframes so the text in front stays readable
    outer.material.opacity = 0.4;
    inner.material.opacity = 0.3;
    rings.forEach((ring) => (ring.material.opacity = 0.45));
  }
  resize();
  addEventListener('resize', resize);

  // pause rendering when the tab is hidden to save battery
  let running = true;
  document.addEventListener('visibilitychange', () => {
    running = !document.hidden;
    if (running) loop();
  });

  let t = 0;
  function loop() {
    if (!running) return;
    t += 0.01 * state.speed;

    state.color.lerp(state.target, 0.03);
    outer.material.color.copy(state.color);
    glow.material.color.copy(state.color);

    outer.rotation.y = t * 0.6;
    outer.rotation.x = t * 0.25;
    inner.rotation.y = -t * 1.1;
    inner.rotation.z = t * 0.7;
    glow.scale.setScalar(1 + Math.sin(t * 4) * 0.08 * state.speed);
    rings.forEach((ring, k) => (ring.rotation.y = t * (0.25 + k * 0.12) * (k % 2 ? -1 : 1)));
    grid.position.z = (t * 2) % (80 / 60);

    camera.position.x += (mouseX * 1.6 - camera.position.x) * 0.04;
    camera.position.y += (1.2 - mouseY * 1.2 - camera.position.y) * 0.04;
    camera.lookAt(0, 0, 0);

    renderer.render(scene, camera);
    if (!reduceMotion) requestAnimationFrame(loop); // reduced motion: draw one still frame
  }
  loop();
}
