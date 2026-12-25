import {
  BoxGeometry,
  BufferGeometry,
  CircleGeometry,
  Color,
  DirectionalLight,
  Float32BufferAttribute,
  Fog,
  Group,
  HemisphereLight,
  InstancedMesh,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  PerspectiveCamera,
  Points,
  PointsMaterial,
  Raycaster,
  Scene,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { buildBuilding, buildSign, DEPTH, FLOOR_H, ROOM_LIGHTS, seeded, STILT_H, WIDTH } from './building';
import { buildSite } from './site';

const SELECTED_GLASS = new Color(0xffe58a);
const SELECTED_BALCONY = new Color(0xc98a45);

export interface TowerOptions {
  canvas: HTMLCanvasElement;
  floors: number;
  signText: string;
  towerName: string;
  reducedMotion: boolean;
  onHover(floor: number | null): void;
  onSelect(floor: number): void;
  /** Where the marked floor's label belongs, in canvas pixels. */
  onLabel(x: number, y: number): void;
  onReady(): void;
}

export interface Tower {
  mark(selected: number | null, hovered: number | null): void;
  destroy(): void;
}

function buildGrounds() {
  const group = new Group();
  const random = seeded(11);
  const soil = new MeshLambertMaterial({ color: 0x222d42, transparent: true });
  // Fades out with distance, so there is no hard line at the horizon.
  soil.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vGround;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGround = position.xy;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vGround;')
      .replace(
        '#include <color_fragment>',
        '#include <color_fragment>\ndiffuseColor.a *= 1.0 - smoothstep(110.0, 380.0, length(vGround));',
      );
  };
  const ground = new Mesh(new CircleGeometry(400, 48), soil);
  ground.renderOrder = -1;
  ground.rotation.x = -Math.PI / 2;
  group.add(ground);

  group.add(buildSite(random, ROOM_LIGHTS));

  // Ranchi's lights on the horizon.
  const positions: number[] = [];
  const colors: number[] = [];
  for (let i = 0; i < 700; i++) {
    const angle = random() * Math.PI * 2;
    const distance = 190 + random() * 130;
    positions.push(Math.cos(angle) * distance, 0.5 + random() ** 3 * 13, Math.sin(angle) * distance);
    const c = ROOM_LIGHTS[Math.floor(random() * ROOM_LIGHTS.length)].clone().multiplyScalar(0.25 + random() * 0.5);
    colors.push(c.r, c.g, c.b);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setAttribute('color', new Float32BufferAttribute(colors, 3));
  group.add(new Points(geometry, new PointsMaterial({ size: 0.9, vertexColors: true, fog: false })));
  return group;
}

/** Throws if the browser cannot create a WebGL context. */
export function createTower(options: TowerOptions): Tower {
  const { canvas, floors, reducedMotion } = options;
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));

  const scene = new Scene();
  scene.fog = new Fog(0x15213d, 240, 520);
  scene.add(new HemisphereLight(0xc3c6d6, 0x8a6a4c, 1.9));
  const moon = new DirectionalLight(0xffeed6, 1.5);
  moon.position.set(28, 45, 50);
  scene.add(moon);

  const { group: building, glass, panes, top, signX } = buildBuilding(floors, options.towerName);
  scene.add(building, buildGrounds(), buildSign(options.signText, top, signX));

  const band = new Mesh(
    new BoxGeometry(WIDTH + 1.2, FLOOR_H, DEPTH + 1.2),
    new MeshBasicMaterial({ color: 0xffc45c, transparent: true, opacity: 0, depthWrite: false, toneMapped: false }),
  );
  scene.add(band);

  const camera = new PerspectiveCamera(20, 1, 10, 900);
  const centreY = (top + 5) / 2;
  const target = new Vector3(0, centreY, 0);
  camera.position.copy(new Vector3(0.6, 0.62, 1).normalize().multiplyScalar(120).add(target));

  const controls = new OrbitControls(camera, canvas);
  controls.target.copy(target);
  controls.enableZoom = false;
  controls.enablePan = false;
  controls.enableDamping = !reducedMotion;
  controls.minPolarAngle = Math.PI * 0.22;
  controls.maxPolarAngle = Math.PI * 0.495;
  // Keeps the other blocks, which stand behind and to the left, from covering the tower.
  controls.minAzimuthAngle = -Math.PI * 0.22;
  controls.maxAzimuthAngle = Math.PI * 0.9;
  controls.rotateSpeed = 0.6;
  // Sideways drags turn the tower; vertical swipes still scroll the page.
  canvas.style.touchAction = 'pan-y';

  let selected: number | null = null;
  let hovered: number | null = null;
  let fitDistance = 120;
  let frame = 0;
  let last = 0;
  let ready = false;
  const glow = new Float32Array(floors + 1);
  let dim = 0;
  const colour = new Color();
  const offset = new Vector3();
  const point = new Vector3();

  const floorY = (floor: number) => STILT_H + (floor - 0.5) * FLOOR_H;

  function step(now: number) {
    frame = 0;
    const dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    const ease = reducedMotion ? 1 : 1 - Math.exp(-dt * 9);
    let moving = false;
    const approach = (value: number, goal: number, tolerance: number) => {
      if (Math.abs(goal - value) < tolerance) return goal;
      moving = true;
      return value + (goal - value) * ease;
    };

    const marked = hovered ?? selected;
    for (let f = 1; f <= floors; f++) {
      glow[f] = approach(glow[f], f === marked ? 1 : f === selected ? 0.6 : 0, 0.004);
    }
    dim = approach(dim, selected ? 0.72 : hovered ? 0.4 : 0, 0.004);
    panes.forEach((pane, i) => {
      colour
        .copy(pane.lit)
        .lerp(pane.dark, dim)
        .lerp(pane.glass ? SELECTED_GLASS : SELECTED_BALCONY, glow[pane.floor]);
      glass.setColorAt(i, colour);
    });
    glass.instanceColor!.needsUpdate = true;
    if (marked) {
      band.position.y = approach(band.position.y, floorY(marked), 0.01);
      band.material.opacity = approach(band.material.opacity, 0.2, 0.002);
    } else {
      band.material.opacity = approach(band.material.opacity, 0, 0.002);
    }
    band.visible = band.material.opacity > 0;

    const goalY = selected ? centreY + (floorY(selected) - centreY) * 0.35 : centreY;
    controls.target.y = approach(controls.target.y, goalY, 0.01);
    offset.copy(camera.position).sub(controls.target);
    offset.setLength(approach(offset.length(), fitDistance * (selected ? 0.93 : 1), 0.02));
    camera.position.copy(controls.target).add(offset);
    if (controls.update()) moving = true;

    renderer.render(scene, camera);

    if (marked) {
      // Label hangs off the tower's right-hand edge as seen on screen.
      let x = -Infinity;
      let y = 0;
      for (const sx of [-1, 1]) {
        for (const sz of [-1, 1]) {
          point.set((sx * (WIDTH + 1.2)) / 2, band.position.y, (sz * (DEPTH + 1.2)) / 2).project(camera);
          if (point.x > x) {
            x = point.x;
            y = point.y;
          }
        }
      }
      options.onLabel(((x + 1) / 2) * canvas.clientWidth, ((1 - y) / 2) * canvas.clientHeight);
    }
    if (!ready) {
      ready = true;
      options.onReady();
    }
    if (moving) wake();
  }

  /** Frames are drawn only while something is moving, to spare phone batteries. */
  function wake() {
    if (!frame) {
      if (performance.now() - last > 100) last = performance.now();
      frame = requestAnimationFrame(step);
    }
  }

  function resize() {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    const half = Math.tan((camera.fov * Math.PI) / 360);
    const next = Math.max((top + 25) / 2 / half, 30 / (half * camera.aspect)) + 20;
    if (!ready) camera.position.sub(controls.target).setLength(next).add(controls.target);
    fitDistance = next;
    wake();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);

  const hitBox = new Mesh(new BoxGeometry(WIDTH + 0.6, floors * FLOOR_H, DEPTH + 0.6));
  hitBox.position.y = STILT_H + (floors * FLOOR_H) / 2;
  hitBox.updateMatrixWorld();
  const raycaster = new Raycaster();
  const pointer = new Vector2();
  function floorAt(event: PointerEvent) {
    const rect = canvas.getBoundingClientRect();
    pointer.set(
      ((event.clientX - rect.left) / rect.width) * 2 - 1,
      1 - ((event.clientY - rect.top) / rect.height) * 2,
    );
    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObject(hitBox)[0];
    if (!hit) return null;
    return Math.min(floors, Math.max(1, Math.floor((hit.point.y - STILT_H) / FLOOR_H) + 1));
  }

  let pressed: { x: number; y: number } | null = null;
  const events = new AbortController();
  const on = <K extends keyof HTMLElementEventMap>(type: K, handler: (e: HTMLElementEventMap[K]) => void) =>
    canvas.addEventListener(type, handler, { signal: events.signal });
  on('pointerdown', (e) => (pressed = { x: e.clientX, y: e.clientY }));
  on('pointercancel', () => (pressed = null));
  on('pointermove', (e) => {
    if (e.pointerType !== 'mouse' || e.buttons) return;
    const floor = floorAt(e);
    canvas.style.cursor = floor ? 'pointer' : 'grab';
    options.onHover(floor);
  });
  on('pointerleave', () => options.onHover(null));
  on('pointerup', (e) => {
    const start = pressed;
    pressed = null;
    if (!start || Math.hypot(e.clientX - start.x, e.clientY - start.y) > 6) return;
    const floor = floorAt(e);
    if (floor) options.onSelect(floor);
  });
  controls.addEventListener('change', wake);
  controls.addEventListener('start', wake);
  resize();

  return {
    mark(nextSelected, nextHovered) {
      const wasMarked = hovered ?? selected;
      selected = nextSelected;
      hovered = nextHovered;
      const marked = hovered ?? selected;
      if (marked && !wasMarked) band.position.y = floorY(marked);
      wake();
    },
    destroy() {
      cancelAnimationFrame(frame);
      observer.disconnect();
      events.abort();
      controls.dispose();
      scene.traverse((object) => {
        if (object instanceof Mesh || object instanceof Points) {
          object.geometry.dispose();
          for (const material of [object.material].flat()) {
            material.map?.dispose();
            material.dispose();
          }
        }
        if (object instanceof InstancedMesh) object.dispose();
      });
      renderer.dispose();
    },
  };
}
