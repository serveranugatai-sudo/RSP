import {
  Color,
  ExtrudeGeometry,
  Group,
  IcosahedronGeometry,
  InstancedMesh,
  BoxGeometry,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  Quaternion,
  RepeatWrapping,
  Shape,
  ShapeGeometry,
  Vector3,
} from 'three';
import { drawTexture, WIDTH } from './building';

/**
 * Surroundings of Block F, traced from the brochure's site plan.
 * Points are pixels on that plan (1000 x 777). Scale comes from the parked cars,
 * and the heights of the other blocks are estimates.
 */
type PlanPoint = [number, number];

const METRES_PER_PIXEL = 0.2;
const BLOCK_F: PlanPoint = [628, 503];
const BLOCK_F_ANGLE = (50.3 * Math.PI) / 180;
const FLOOR_H = 3.1;

const BLOCKS: { floors: number; outline: PlanPoint[] }[] = [
  { floors: 6, outline: [[112, 290], [290, 262], [305, 352], [118, 383]] }, // A
  { floors: 7, outline: [[306, 284], [460, 220], [478, 275], [395, 315], [318, 345]] }, // B
  { floors: 6, outline: [[445, 122], [595, 70], [608, 135], [528, 160], [538, 255], [495, 270]] }, // C
  { floors: 6, outline: [[722, 210], [845, 178], [860, 235], [745, 270]] }, // D
  { floors: 10, outline: [[628, 165], [690, 160], [705, 295], [567, 322.6], [562, 264.4], [640, 250]] }, // E, its end by Block C from the photos of 28 December
];

const SITE: PlanPoint[] = [
  [80, 270], [430, 190], [430, 95], [615, 50], [635, 140], [690, 140], [720, 190], [850, 150], [885, 245],
  [705, 325], [745, 400], [700, 430], [745, 520], [770, 575], [863, 733], [805, 761], [720, 635], [610, 652],
  [470, 470], [460, 430], [530, 385], [530, 300], [480, 285], [310, 350], [80, 392],
];
const LAKE: PlanPoint[] = [
  [85, 105], [120, 0], [200, -60], [290, -70], [370, -20], [403, 170], [380, 202], [340, 222], [165, 230], [110, 205], [90, 180],
];
const LAKE_EDGE: PlanPoint[] = [
  [60, 105], [98, -20], [190, -85], [300, -96], [392, -36], [428, 175], [398, 218], [345, 244], [155, 256], [90, 224], [66, 190],
];
const ROAD: PlanPoint[] = [[-30, -400], [30, -400], [48, 265], [80, 495], [130, 1000], [60, 1000], [15, 495], [0, 165]];
const GARDEN: PlanPoint[] = [[745, 632], [803, 609], [821, 652], [765, 677]];
const POOLSIDE_PARK: PlanPoint[] = [[577, 185], [597, 185], [597, 250], [577, 251]];
const TREES: PlanPoint[] = [
  [85, 408], [148, 398], [218, 385], [287, 372], [343, 360], [440, 318], [487, 294], [520, 290], [532, 330], [530, 387],
  [505, 415], [460, 442], [487, 495], [525, 520], [648, 653], [706, 646], [686, 333], [640, 80], [850, 163], [876, 238],
  [596, 205], [614, 228],
];

/** Plan pixels to ground metres, with Block F at the origin and its long side along x. */
function toGround([px, py]: PlanPoint): [number, number] {
  const dx = (px - BLOCK_F[0]) * METRES_PER_PIXEL;
  const dy = (py - BLOCK_F[1]) * METRES_PER_PIXEL;
  const cos = Math.cos(BLOCK_F_ANGLE);
  const sin = Math.sin(BLOCK_F_ANGLE);
  return [dx * cos + dy * sin, dy * cos - dx * sin];
}

/** Shapes are drawn in x/y and laid flat afterwards, which flips z. */
function shapeOf(points: PlanPoint[]) {
  const shape = new Shape();
  points.map(toGround).forEach(([x, z], i) => (i ? shape.lineTo(x, -z) : shape.moveTo(x, -z)));
  return shape;
}

/** Grey brick with a few terracotta patches, as in the driveway photos. One tile covers 6 m. */
function brickPaving() {
  const map = drawTexture(256, 256, (ctx) => {
    ctx.fillStyle = '#5f646c';
    ctx.fillRect(0, 0, 256, 256);
    for (let row = 0; row < 16; row++) {
      for (let col = 0; col < 8; col++) {
        const patch = (row >> 2) * 2 + (col >> 1) === 5;
        const shade = 108 + ((row * 37 + col * 61) % 23);
        ctx.fillStyle = patch ? `rgb(${shade + 32}, ${shade - 12}, ${shade - 22})` : `rgb(${shade}, ${shade + 3}, ${shade + 10})`;
        ctx.fillRect(col * 32 + (row % 2 ? 16 : 0) - 15, row * 16 + 1, 30, 14);
      }
      if (row % 2) ctx.fillRect(241, row * 16 + 1, 15, 14);
    }
  });
  map.wrapS = map.wrapT = RepeatWrapping;
  map.repeat.set(1 / 6, 1 / 6);
  return map;
}

/** Cars parked along the drive around Block F: x, z, and whether they face along x. */
const CARS: [number, number, boolean][] = [
  [-17, 16.6, true], [-9.5, 16.8, true], [3, 16.6, true], [14, 16.8, true],
  [WIDTH / 2 + 3.6, -7, false], [WIDTH / 2 + 3.6, -0.5, false], [WIDTH / 2 + 3.4, 6, false],
  [-16, -16.5, true], [-6, -16.8, true], [2, -16.6, true], [12, -16.8, true],
];
const CAR_COLORS = [0xe9ebee, 0x8d9299, 0x7e1f22, 0xe9ebee, 0x24324a, 0xd9dcdf, 0x1d2025];

function buildCars() {
  const parts = new InstancedMesh(new BoxGeometry(1, 1, 1), new MeshLambertMaterial(), CARS.length * 3);
  const upright = new Quaternion();
  CARS.forEach(([x, z, along], i) => {
    const size = (length: number, height: number, width: number) =>
      along ? new Vector3(length, height, width) : new Vector3(width, height, length);
    const add = (part: number, y: number, scale: Vector3, color: number) => {
      parts.setMatrixAt(i * 3 + part, new Matrix4().compose(new Vector3(x, y, z), upright, scale));
      parts.setColorAt(i * 3 + part, new Color(color));
    };
    const paint = CAR_COLORS[i % CAR_COLORS.length];
    add(0, 0.95, size(4.2, 0.65, 1.75), paint);
    add(1, 1.45, size(2.3, 0.5, 1.5), 0x1a2029);
    add(2, 1.73, size(1.9, 0.08, 1.45), paint);
  });
  return parts;
}

/** The blocks' corners on the ground, in order round each block. */
export const outlines = () => BLOCKS.map(({ outline }) => outline.map(toGround));

export function buildSite(random: () => number, roomLights: Color[]) {
  const group = new Group();

  const flat = (points: PlanPoint[], y: number, color: number) => {
    const mesh = new Mesh(new ShapeGeometry(shapeOf(points)), new MeshLambertMaterial({ color }));
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.y = y;
    group.add(mesh);
    return mesh;
  };
  flat(ROAD, 0.15, 0x3b424d);
  flat(LAKE_EDGE, 0.2, 0x8a7668);
  flat(LAKE, 0.4, 0x1f6f93);
  const site = flat(SITE, 0.3, 0xffffff);
  site.material.map = brickPaving();
  flat(GARDEN, 0.5, 0x3f6b3c);
  flat(POOLSIDE_PARK, 0.5, 0x3f6b3c);

  const wall = new MeshLambertMaterial({ color: 0x4f4c4d });
  const roof = new MeshLambertMaterial({ color: 0x332f30 });
  const panes: { matrix: Matrix4; color: Color }[] = [];
  const up = new Vector3(0, 1, 0);
  const unlit = new Color(0x1a2130);

  for (const { floors, outline } of BLOCKS) {
    const height = 3 + floors * FLOOR_H;
    const mass = new Mesh(new ExtrudeGeometry(shapeOf(outline), { depth: height, bevelEnabled: false }), [roof, wall]);
    mass.rotation.x = -Math.PI / 2;
    group.add(mass);

    outline.map(toGround).forEach(([x1, z1], i, all) => {
      const [x2, z2] = all[(i + 1) % all.length];
      const length = Math.hypot(x2 - x1, z2 - z1);
      const columns = Math.floor(length / 3.6);
      const turn = new Quaternion().setFromAxisAngle(up, -Math.atan2(z2 - z1, x2 - x1));
      for (let c = 0; c < columns; c++) {
        const t = (c + 0.5) / columns;
        const size = new Vector3(c % 3 === 1 ? 2.3 : 1.2, 1.5, 0.2);
        for (let f = 0; f < floors; f++) {
          const place = new Vector3(x1 + (x2 - x1) * t, 3 + f * FLOOR_H + 1.7, z1 + (z2 - z1) * t);
          panes.push({
            matrix: new Matrix4().compose(place, turn, size),
            color:
              random() < 0.2
                ? roomLights[Math.floor(random() * roomLights.length)].clone().multiplyScalar(0.3 + random() * 0.25)
                : unlit,
          });
        }
      }
    });
  }
  const windows = new InstancedMesh(new BoxGeometry(1, 1, 1), new MeshBasicMaterial(), panes.length);
  panes.forEach((pane, i) => {
    windows.setMatrixAt(i, pane.matrix);
    windows.setColorAt(i, pane.color);
  });
  group.add(windows);

  const leaves = new InstancedMesh(
    new IcosahedronGeometry(1, 1),
    new MeshLambertMaterial({ color: 0x3f6140, flatShading: true }),
    TREES.length,
  );
  TREES.forEach((tree, i) => {
    const [x, z] = toGround(tree);
    const s = 1.6 + random() * 0.8;
    const turn = new Quaternion().setFromAxisAngle(up, random() * 6);
    leaves.setMatrixAt(i, new Matrix4().compose(new Vector3(x, s * 1.3, z), turn, new Vector3(s, s * 1.25, s)));
  });
  group.add(leaves);

  group.add(buildCars());

  return group;
}
