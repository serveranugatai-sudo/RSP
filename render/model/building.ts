import {
  AdditiveBlending,
  BufferGeometry,
  Points,
  PointsMaterial,
  BoxGeometry,
  CanvasTexture,
  Color,
  ConeGeometry,
  Group,
  IcosahedronGeometry,
  InstancedMesh,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  PlaneGeometry,
  Quaternion,
  RepeatWrapping,
  SRGBColorSpace,
  Vector3,
} from 'three';

// Block F as built, read off the site photos. The roof garden and terraces come from
// the brochure, because no photo shows the roof. Metres; proportions are estimates.
export const FLOOR_H = 3.1;
export const STILT_H = 3.4;
export const WIDTH = 48;
export const DEPTH = 22;

/** The wall behind the facade sits this far inside the building's outline. */
const PLATE = 1.2;
const WALL_OUT = 0.7;
const BAY_OUT = 1.2;

const CREAM = 0xcbb796;
const BROWN = 0x5d4a39;
const DEEP_BROWN = 0x3a2d24;
const RAIL = 0x1f1712;

export const DARK_GLASS = new Color(0x141b27);
export const ROOM_LIGHTS = [0xffd36e, 0xffe9b8, 0xdce8ff, 0xffb95c, 0xfff2d8].map((c) => new Color(c));
const COOL_LIGHT = new Color(0x7f9bc4);
const DARK_BALCONY = new Color(0x453a2f);
const BALCONY_TINT = new Color(0x9a7a56);

interface Box {
  position: Vector3;
  size: Vector3;
  color: Color;
}

export interface Pane extends Box {
  floor: number;
  lit: Color;
  /** The colour this pane falls back to when another floor is chosen. */
  dark: Color;
  glass: boolean;
}

/** Repeatable pseudo-random numbers, so the same windows are lit on every visit. */
export function seeded(seed: number) {
  return () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
}

function instanced(boxes: Box[], material: MeshLambertMaterial | MeshBasicMaterial) {
  const mesh = new InstancedMesh(new BoxGeometry(1, 1, 1), material, boxes.length);
  const matrix = new Matrix4();
  const upright = new Quaternion();
  boxes.forEach((box, i) => {
    mesh.setMatrixAt(i, matrix.compose(box.position, upright, box.size));
    mesh.setColorAt(i, box.color);
  });
  return mesh;
}

/** Paints the floodlights and the glow from the parking level: far cheaper than real lights. */
function floodlit(top: number, lamps: Vector3[]) {
  const material = new MeshLambertMaterial();
  material.onBeforeCompile = (shader) => {
    shader.uniforms.lamps = { value: lamps };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPlace;')
      .replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\nvPlace = (modelMatrix * instanceMatrix * vec4(position, 1.0)).xyz;',
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vPlace;\nuniform vec3 lamps[${lamps.length}];`)
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
        float wash = 0.0;
        for (int i = 0; i < ${lamps.length}; i++) {
          float drop = lamps[i].y - vPlace.y;
          float spread = 1.1 + max(drop, 0.0) * 0.32;
          float off = distance(lamps[i].xz, vPlace.xz) / spread;
          wash += step(0.0, drop) * exp(-off * off) * exp(-drop / 9.0);
        }
        float court = exp(-vPlace.y / 2.6) * step(vPlace.y, ${top.toFixed(1)});
        diffuseColor.rgb *= vec3(0.88, 0.87, 0.88) + vec3(1.15, 0.86, 0.5) * min(wash, 1.3) + vec3(0.62, 0.7, 0.76) * court;`,
      );
  };
  return material;
}

type Segment = { kind: 'bay' | 'framed' | 'hooded' | 'plain' | 'shaft' | 'slit' | 'narrow'; w: number };

// Read right to left off the photos of the long side. Widths are relative.
const LONG_SIDE: Segment[] = [
  { kind: 'framed', w: 4 },
  { kind: 'bay', w: 6.6 },
  { kind: 'plain', w: 3 },
  { kind: 'shaft', w: 1.9 },
  { kind: 'hooded', w: 3 },
  { kind: 'bay', w: 6.6 },
  { kind: 'plain', w: 2.8 },
  { kind: 'shaft', w: 1.7 },
  { kind: 'plain', w: 2.8 },
  { kind: 'bay', w: 6.6 },
  { kind: 'framed', w: 2.8 },
  { kind: 'narrow', w: 2.2 },
  { kind: 'slit', w: 1.8 },
  { kind: 'bay', w: 6.6 },
];
// The photos only show this side at a glancing angle.
const SHORT_SIDE: Segment[] = [
  { kind: 'framed', w: 3 },
  { kind: 'bay', w: 6.4 },
  { kind: 'plain', w: 3.2 },
  { kind: 'bay', w: 6.4 },
  { kind: 'framed', w: 3 },
];

/** Balcony floors that share one dark-edged frame. The floors in between stand alone. */
const FRAMED_FLOORS = [[1, 2], [4, 9], [11, 12]];

export function buildBuilding(floors: number, name: string) {
  const group = new Group();
  const walls: Box[] = [];
  const glow: Box[] = [];
  const panes: Pane[] = [];
  const lamps: Vector3[] = [];
  const random = seeded(47);
  const height = floors * FLOOR_H;
  const top = STILT_H + height;
  const middle = STILT_H + height / 2;

  const box = (list: Box[], x: number, y: number, z: number, w: number, h: number, d: number, color: number) =>
    list.push({ position: new Vector3(x, y, z), size: new Vector3(w, h, d), color: new Color(color) });

  /**
   * Draws one face of the building. `turn` counts quarter turns from the front, `u` runs
   * along the face (rightwards) and `out` is measured outwards from the wall behind it.
   */
  function face(turn: number, segments: Segment[], span: number) {
    const wall = (turn % 2 ? WIDTH : DEPTH) / 2 - PLATE;
    const sideways = turn % 2 === 1;
    const at = (u: number, out: number): [number, number] => {
      const b = wall + out;
      return [[u, b], [b, -u], [-u, -b], [-b, u]][turn] as [number, number];
    };
    const put = (
      u: number, y: number, out: number, w: number, h: number, d: number, color: number, list: Box[] = walls,
    ) => {
      const [x, z] = at(u, out);
      box(list, x, y, z, sideways ? d : w, h, sideways ? w : d, color);
    };
    const pane = (floor: number, u: number, y: number, out: number, w: number, h: number, glass: boolean, lit: Color | null) => {
      const [x, z] = at(u, out);
      const dark = glass ? DARK_GLASS : DARK_BALCONY;
      panes.push({
        floor, dark, glass, lit: lit ?? dark, color: lit ?? dark,
        position: new Vector3(x, y, z),
        size: new Vector3(sideways ? 0.08 : w, h, sideways ? w : 0.08),
      });
    };
    const roomLight = (chance: number) =>
      random() < chance
        ? ROOM_LIGHTS[Math.floor(random() * ROOM_LIGHTS.length)].clone().multiplyScalar(0.6 + random() * 0.35)
        : null;

    /** Cream wall with one window per floor. */
    function windows(u: number, w: number, kind: Segment['kind']) {
      put(u, middle + 0.5, WALL_OUT / 2 - 1.5, w, height + 1, WALL_OUT + 3, CREAM);
      put(u, top + 1.05, WALL_OUT / 2, w + 0.05, 0.14, WALL_OUT + 0.3, BROWN);
      for (let floor = 1; floor <= floors; floor++) {
        const y = STILT_H + (floor - 1) * FLOOR_H + 1.7;
        const face = WALL_OUT;
        const edge = kind === 'plain' ? 0.07 : 0.17;
        const ww = kind === 'framed' ? 1.35 : 1.15;
        put(u, y, face + 0.03, ww + edge * 2, 1.6 + edge * 2, kind === 'plain' ? 0.08 : 0.2, kind === 'plain' ? 0x8f7f67 : BROWN);
        pane(floor, u, y, face + (kind === 'plain' ? 0.06 : 0.12), ww, 1.6, true, roomLight(0.2));
        const front = face + (kind === 'plain' ? 0.11 : 0.18);
        put(u, y + 0.32, front, ww, 0.06, 0.05, RAIL);
        put(u, y - 0.24, front, 0.06, 1.1, 0.05, RAIL);
        if (kind === 'hooded') put(u - 0.05, y + 1.02, face + 0.28, ww + 0.75, 0.12, 0.6, BROWN);
      }
    }

    /** One balcony per floor inside a cream surround. */
    function balconies(u: number, w: number, out: number, stile: number) {
      const inner = w - stile * 2;
      for (const side of [-1, 1]) put(u + (side * (w - stile)) / 2, middle, out / 2, stile, height, out, CREAM);
      put(u, top - 0.18, out / 2, inner, 0.36, out, CREAM);
      for (let floor = 1; floor <= floors; floor++) {
        const base = STILT_H + (floor - 1) * FLOOR_H;
        put(u, base + 0.35, out / 2, inner, 0.95, out, CREAM);
        const deck = base + 0.82;
        const tall = FLOOR_H - 0.94;
        const y = deck + tall / 2;
        const lit = roomLight(0.24);
        const door = inner * 0.62;
        const flip = random() < 0.7 ? 1 : -1;
        const doorU = u + flip * (inner - door) * 0.5;
        pane(floor, doorU, y - 0.12, 0.06, door, tall - 0.24, true, lit);
        pane(floor, u - flip * door * 0.5, y, 0.05, inner - door, tall, false, lit && lit.clone().multiply(BALCONY_TINT));
        pane(floor, doorU, deck + tall - 0.12, 0.05, door, 0.24, false, lit && lit.clone().multiply(BALCONY_TINT));
        if (inner > 2) {
          for (const x of [-0.5, 0, 0.5]) put(doorU + x * door, y - 0.12, 0.13, 0.07, tall - 0.24, 0.06, 0xb9b4a8);
        }
        put(u, deck + 0.88, out - 0.12, inner, 0.07, 0.07, RAIL);
        put(u, deck + 0.1, out - 0.12, inner, 0.05, 0.05, RAIL);
        const bars = Math.round(inner / 0.24);
        for (let i = 1; i < bars; i++) put(u - inner / 2 + (i * inner) / bars, deck + 0.48, out - 0.12, 0.04, 0.8, 0.04, RAIL);
      }
      for (const [from, last] of FRAMED_FLOORS) {
        if (from > floors) continue;
        const low = STILT_H + (from - 1) * FLOOR_H + 0.76;
        const high = STILT_H + Math.min(last, floors) * FLOOR_H - 0.06;
        for (const side of [-1, 1]) {
          put(u + side * (inner / 2 + 0.05), (low + high) / 2, out + 0.02, 0.17, high - low + 0.17, 0.12, BROWN);
        }
        for (const y of [low, high]) put(u, y, out + 0.035, inner + 0.27, 0.17, 0.13, BROWN);
      }
    }

    function bay(u: number, w: number) {
      const wide = w * 0.18;
      const slim = w * 0.11;
      const frame = w - wide - slim;
      const left = u - w / 2;
      put(u, middle, -1.5, w, height, 3, CREAM);
      put(left + slim / 2, middle, BAY_OUT / 2 - 0.1, slim, height, BAY_OUT - 0.2, BROWN);
      put(left + w - wide / 2, middle, BAY_OUT / 2 - 0.1, wide, height, BAY_OUT - 0.2, BROWN);
      const centre = left + slim + frame / 2;
      balconies(centre, frame, BAY_OUT, frame * 0.16);
      // Lower two floors push forward, under a moulded ledge.
      const ledge = STILT_H + 2 * FLOOR_H - 0.12;
      for (const side of [-1, 1]) {
        put(centre + side * frame * 0.42, STILT_H + FLOOR_H, BAY_OUT + 0.1, frame * 0.16, FLOOR_H * 2, 0.24, CREAM);
      }
      put(centre, STILT_H + 0.3, BAY_OUT + 0.1, frame * 0.68, 0.6, 0.24, CREAM);
      put(centre, ledge, BAY_OUT / 2 + 0.2, frame + 0.7, 0.16, BAY_OUT + 0.6, CREAM);
      put(centre, ledge - 0.15, BAY_OUT / 2 + 0.15, frame + 0.45, 0.14, BAY_OUT + 0.4, BROWN);
      // Flared moulding, brown crown and its two square vents.
      put(centre, top + 0.08, BAY_OUT / 2 + 0.12, frame + 0.4, 0.22, BAY_OUT + 0.35, CREAM);
      put(u, top + 1.2, BAY_OUT / 2 - 0.4, w, 2.4, BAY_OUT + 0.9, BROWN);
      put(u, top + 2.48, BAY_OUT / 2 - 0.4, w + 0.7, 0.18, BAY_OUT + 1.8, DEEP_BROWN);
      for (const side of [-1, 1]) {
        put(u + side * w * 0.33, top + 1.45, BAY_OUT + 0.07, 0.66, 0.66, 0.1, 0xe0d4ba);
        put(u + side * w * 0.33, top + 1.45, BAY_OUT + 0.13, 0.32, 0.32, 0.06, 0x3a332c);
      }
    }

    /** Service shaft: open and grey, bridged by a beam at every second floor. */
    function shaft(u: number, w: number) {
      for (let floor = 2; floor <= floors; floor += 2) {
        put(u, STILT_H + floor * FLOOR_H - 0.25, 0, w, 0.5, 0.7, CREAM);
      }
      for (let floor = 1; floor <= floors; floor++) {
        pane(floor, u + w * 0.2, STILT_H + (floor - 0.4) * FLOOR_H, -2.72, 0.5, 0.9, true, random() < 0.5 ? COOL_LIGHT : null);
      }
      put(u, top + 0.6, -1, w + 1.2, 0.12, 4.2, DEEP_BROWN);
      for (let i = 0; i < 5; i++) put(u, top + 0.72, -2.6 + i * 0.9, w + 1.2, 0.1, 0.2, BROWN);
    }

    const total = segments.reduce((sum, s) => sum + s.w, 0);
    let right = span / 2;
    segments.forEach(({ kind, w: share }) => {
      const w = (share / total) * span;
      const u = right - w / 2;
      right -= w;
      if (kind === 'bay') bay(u, w);
      else if (kind === 'shaft') shaft(u, w);
      else if (kind === 'narrow') {
        put(u, middle + 0.5, -1.5, w, height + 1, 3, CREAM);
        balconies(u, w, WALL_OUT, w * 0.16);
        put(u, top + 1.05, WALL_OUT / 2, w + 0.05, 0.14, WALL_OUT + 0.3, BROWN);
      } else if (kind === 'slit') {
        put(u, top + 1.05, -0.6, w + 0.05, 0.14, 0.7, BROWN);
        put(u, middle + 0.5, -1.9, w, height + 1, 2.4, CREAM);
        for (let floor = 1; floor <= floors; floor++) {
          pane(floor, u, STILT_H + (floor - 0.4) * FLOOR_H, -0.66, 0.5, 0.7, true, roomLight(0.35));
        }
      } else {
        windows(u, w, kind);
      }
      // A rooftop floodlight over every wall strip between the crowns, so no section stays dark.
      if (kind !== 'bay' && kind !== 'shaft' && kind !== 'narrow') {
        const [x, z] = at(u, WALL_OUT + 0.5);
        lamps.push(new Vector3(x, top + 0.75, z));
      }
    });
    return { at, put, corner: span / 2 - ((segments[0].w / total) * span) / 2 };
  }

  // The body stands behind the facade, far enough back to leave the shafts open.
  box(walls, 0, middle, 0, WIDTH - PLATE * 2, height, DEPTH - PLATE * 2 - 5.6, 0x8d8a86);
  const front = face(0, LONG_SIDE, WIDTH - 1.06);
  face(2, LONG_SIDE, WIDTH - 1.06);
  face(1, SHORT_SIDE, DEPTH - PLATE * 2);
  face(3, SHORT_SIDE, DEPTH - PLATE * 2);

  // Parking level, open at the sides. render/parking.py fills it in.
  // Thin over the lobby, whose ceiling panels are sunk into it, with a deeper brown edge outside.
  box(walls, 0, STILT_H - 0.09, 0, WIDTH - 1, 0.18, DEPTH - 1, BROWN);
  for (const side of [-1, 1]) {
    box(walls, 0, STILT_H - 0.2, side * (DEPTH / 2 - 0.65), WIDTH - 1, 0.4, 0.3, BROWN);
    box(walls, side * (WIDTH / 2 - 0.65), STILT_H - 0.2, 0, 0.3, 0.4, DEPTH - 1.6, BROWN);
  }
  box(walls, 0, 0.42, 0, WIDTH - 0.6, 0.3, DEPTH - 0.6, 0xc3cbd0);
  // Columns stand beside the three driveways, never in them; the same list is in groundfloor.py.
  for (const x of [-23, -19.7, -13.8, -9.5, -5.3, 0.65, 4.9, 9.2, 15.1, 19.2, 23]) {
    for (const z of [-DEPTH / 2 + 1.3, DEPTH / 2 - 1.3]) box(walls, x, STILT_H / 2, z, 0.75, STILT_H, 0.75, CREAM);
  }
  const plants: Vector3[] = [];
  for (const x of [-21.6, -11.6, -7.4, 2.8, 7.1, 17.2, 21.5]) {
    for (const z of [-DEPTH / 2 - 0.7, DEPTH / 2 + 0.7]) {
      if (x > 16 && z > 0) continue; // The basement ramp's wall is here.
      box(walls, x, 0.7, z, 4, 0.7, 1.2, 0x6d6a68);
      for (let i = -2; i <= 2; i++) plants.push(new Vector3(x + i * 0.75, 1.3, z));
    }
  }
  const hedge = new InstancedMesh(new IcosahedronGeometry(0.6, 1), new MeshLambertMaterial({ color: 0x3e6b38 }), plants.length);
  plants.forEach((p, i) => hedge.setMatrixAt(i, new Matrix4().makeRotationY(random() * 6).setPosition(p)));

  const label = new Mesh(
    new PlaneGeometry(2.6, 0.65),
    new MeshBasicMaterial({
      transparent: true,
      map: drawTexture(256, 64, (ctx) => {
        ctx.fillStyle = '#1d1713';
        ctx.font = '600 58px "Barlow Condensed", sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(name.toUpperCase().replace(' ', '-'), 128, 34);
      }),
    }),
  );
  const [labelX, labelZ] = front.at(front.corner, WALL_OUT + 0.06);
  label.position.set(labelX, STILT_H + 0.38, labelZ);

  const halo = drawTexture(64, 64, (ctx) => {
    const light = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    light.addColorStop(0, 'rgba(255, 250, 230, 1)');
    light.addColorStop(0.18, 'rgba(255, 214, 140, 0.8)');
    light.addColorStop(1, 'rgba(255, 170, 80, 0)');
    ctx.fillStyle = light;
    ctx.fillRect(0, 0, 64, 64);
  });
  const floodlights = new Points(
    new BufferGeometry().setFromPoints(lamps),
    new PointsMaterial({ map: halo, size: 3.6, transparent: true, depthWrite: false, blending: AdditiveBlending, fog: false }),
  );

  const roof = buildRoof(top, walls, glow);
  const glass = instanced(panes, new MeshBasicMaterial({ toneMapped: false }));
  group.add(
    instanced(walls, floodlit(top, lamps)),
    instanced(glow, new MeshBasicMaterial({ toneMapped: false })),
    glass, roof, hedge, label, floodlights,
  );
  return { group, glass, panes, top, signX: front.corner };
}

export function drawTexture(width: number, height: number, draw: (ctx: CanvasRenderingContext2D) => void) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext('2d')!);
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

/** Lawns and pergola on the left half, tiled terraces and service rooms on the right. */
function buildRoof(top: number, walls: Box[], glow: Box[]) {
  const group = new Group();
  const random = seeded(23);
  const put = (x: number, y: number, z: number, w: number, h: number, d: number, color: number, list = walls) =>
    list.push({ position: new Vector3(x, top + y, z), size: new Vector3(w, h, d), color: new Color(color) });

  const floor = (from: number, to: number, base: string, line: string, inset = 0) => {
    const map = drawTexture(64, 64, (ctx) => {
      ctx.fillStyle = line;
      ctx.fillRect(0, 0, 64, 64);
      ctx.fillStyle = base;
      ctx.fillRect(3, 3, 58, 58);
    });
    map.wrapS = map.wrapT = RepeatWrapping;
    const w = to - from;
    const d = DEPTH - 1.6;
    map.repeat.set(Math.round(w / 1.1), Math.round(d / 1.1));
    const mesh = new Mesh(new PlaneGeometry(w, d), new MeshLambertMaterial({ map }));
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set((from + to) / 2, top + 0.06 + inset, 0);
    group.add(mesh);
  };
  floor(-22.8, 0.5, '#8d939c', '#666c76');
  floor(0.5, 22.8, '#c39d7c', '#8a6a52');

  // Low walls close the roof edge between the crowns.
  for (const z of [-10.1, 10.1]) put(0, 0.45, z, WIDTH - 2, 0.9, 0.3, CREAM);
  for (const x of [-23, 23]) put(x, 0.45, 0, 0.3, 0.9, DEPTH - 2, CREAM);

  const lawnMap = drawTexture(128, 256, (ctx) => {
    ctx.fillStyle = '#3c6b1c';
    ctx.fillRect(0, 0, 128, 256);
    for (const [x, y] of [[8, 20], [120, 20], [8, 128], [120, 128], [8, 236], [120, 236]]) {
      const light = ctx.createRadialGradient(x, y, 0, x, y, 62);
      light.addColorStop(0, 'rgba(196, 232, 74, 0.95)');
      light.addColorStop(1, 'rgba(120, 180, 40, 0)');
      ctx.fillStyle = light;
      ctx.fillRect(0, 0, 128, 256);
    }
  });
  const lawnMaterial = new MeshBasicMaterial({ map: lawnMap });
  const shrubs: Vector3[] = [];
  const umbrellas: Vector3[] = [];
  const lawn = (x: number, z: number, w: number, d: number) => {
    put(x, 0.14, z, w + 1.5, 0.28, d + 1.5, 0x23262e);
    put(x, 0.24, z, w + 0.5, 0.36, d + 0.5, 0x9fae62);
    const grass = new Mesh(new PlaneGeometry(w, d), lawnMaterial);
    grass.rotation.x = -Math.PI / 2;
    grass.position.set(x, top + 0.46, z);
    group.add(grass);
    for (const sx of [-1, 1]) {
      const count = Math.max(2, Math.round(d / 3.4));
      for (let i = 0; i < count; i++) {
        shrubs.push(new Vector3(x + (sx * w) / 2, top + 0.85, z - d / 2 + 0.4 + (i * (d - 0.8)) / (count - 1)));
      }
      put(x + sx * w * 0.3, 0.9, z - d / 2, 0.12, 1, 0.12, 0xfff3cf, glow);
    }
  };
  lawn(-5.2, 0.6, 7, 14.5);
  lawn(-18, 6, 5, 4.6);
  lawn(-18, -6, 5, 4.6);
  umbrellas.push(new Vector3(-4.6, top, 5), new Vector3(-17.4, top, 6.2), new Vector3(-17.2, top, -6.2));
  for (const z of [-3.4, 0.4]) {
    // Slim garden statues on the main lawn.
    put(-4.6, 0.7, z, 0.7, 0.5, 0.7, 0xe6e4dc);
    put(-4.6, 1.6, z, 0.34, 1.4, 0.34, 0xf4f2ea);
  }

  // Pergola between the two small lawns.
  for (const x of [-20.2, -14.6]) for (const z of [-2.3, 2.3]) put(x, 1.45, z, 0.25, 2.9, 0.25, 0xe8ecf2);
  for (const z of [-2.3, 2.3]) put(-17.4, 2.95, z, 7, 0.22, 0.25, 0xe8ecf2);
  for (let i = 0; i <= 12; i++) put(-20.6 + i * 0.53, 3.12, 0, 0.17, 0.16, 6, 0xf2f5fa);

  // Panelled screen walls along the back of the garden.
  for (const [x, w] of [[-17.4, 6.6], [-5.2, 9.6]]) {
    put(x, 1.5, -9.9, w, 3, 0.35, 0x9a8673);
    put(x, 3.1, -9.9, w + 0.4, 0.22, 0.9, BROWN);
    for (const side of [-1, 1]) put(x + side * w * 0.22, 1.35, -9.7, w * 0.22, 2.3, 0.12, 0x6d5847);
  }

  /** Service room with an overhanging dark roof. */
  const room = (x: number, z: number, w: number, d: number, h: number, doors: number) => {
    put(x, h / 2, z, w, h, d, 0xd0a983);
    put(x, h + 0.14, z, w + 1, 0.28, d + 1, 0x35211a);
    for (let i = 0; i < doors; i++) {
      const u = x - w / 2 + ((i + 0.5) * w) / doors;
      put(u, 1.1, z + d / 2 + 0.04, 1.05, 2.2, 0.1, BROWN);
    }
  };
  room(1.6, 5.4, 2.4, 4, 2.7, 1);
  room(1.6, -1.6, 2.4, 3.6, 3.1, 1);
  room(11, -4.2, 8.4, 4.2, 3.2, 3);
  room(18.2, -8.2, 5, 2.6, 2.8, 2);
  // Lift room, visible above the parapet in the photos.
  room(-11.4, 0, 3.4, 5.4, 4, 1);

  // Dark borders set into the terrace tiles.
  const border = (x: number, z: number, w: number, d: number) => {
    for (const side of [-1, 1]) {
      put(x, 0.12, z + (side * d) / 2, w + 0.7, 0.14, 0.7, 0x23262e);
      put(x + (side * w) / 2, 0.12, z, 0.7, 0.14, d, 0x23262e);
    }
  };
  border(6.8, 6.2, 5, 5.2);
  border(4.9, -7, 4, 3.4);
  border(17.2, 4.6, 5.4, 7.6);

  const bushes = new InstancedMesh(
    new IcosahedronGeometry(0.42, 1),
    new MeshLambertMaterial({ color: 0x3f7a2f }),
    shrubs.length,
  );
  shrubs.forEach((p, i) => bushes.setMatrixAt(i, new Matrix4().makeRotationY(random() * 6).setPosition(p)));
  const shades = new InstancedMesh(
    new ConeGeometry(1.45, 0.65, 8),
    new MeshLambertMaterial({ color: 0xf1efe6, flatShading: true, emissive: 0x3a3830 }),
    umbrellas.length,
  );
  umbrellas.forEach((p, i) => {
    shades.setMatrixAt(i, new Matrix4().makeTranslation(p.x, p.y + 2.9, p.z));
    put(p.x, 1.6, p.z, 0.1, 2.4, 0.1, 0xd8d4c8);
    put(p.x, 1.1, p.z, 1.1, 0.08, 1.1, 0xd8d4c8);
  });
  group.add(bushes, shades);
  return group;
}

/** The lit sign on the front right corner of the roof. */
export function buildSign(text: string, top: number, x: number) {
  const words = text.toUpperCase().split(' ');
  const last = words.pop()!;
  const map = drawTexture(1024, 320, (ctx) => {
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#ffeec2';
    ctx.shadowColor = '#ff9a3d';
    ctx.shadowBlur = 22;
    ctx.font = '600 150px "Barlow Condensed", sans-serif';
    ctx.fillText(words.join(' '), 512, 85, 980);
    ctx.fillText(last, 512, 230, 980);
  });
  const material = new MeshBasicMaterial({ map, transparent: true, depthWrite: false, fog: false, toneMapped: false });
  const group = new Group();
  for (const turn of [0, Math.PI]) {
    const side = new Mesh(new PlaneGeometry(9, 2.8), material);
    side.position.set(x - 1.6, top + 4.5, DEPTH / 2 - (turn ? 1.05 : 1));
    side.rotation.y = turn;
    group.add(side);
  }
  const frame = new MeshLambertMaterial({ color: 0x2c2f36 });
  for (const offset of [-5, -1.6, 1.8]) {
    const post = new Mesh(new BoxGeometry(0.12, 5.6, 0.12), frame);
    post.position.set(x + offset, top + 2.8, DEPTH / 2 - 1.2);
    group.add(post);
  }
  return group;
}
