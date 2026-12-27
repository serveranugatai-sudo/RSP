import turn from './turn.json';
import views from './views.json';

export type Vector = [number, number, number];
export type Point = [number, number];

/** A camera exactly as Blender used it, so points on the site can be placed on the pictures. */
export interface Camera {
  eye: Vector;
  right: Vector;
  up: Vector;
  forward: Vector;
  lens: number;
  shift: number;
}

export const [WIDTH, HEIGHT, SMALL_WIDTH] = [turn.width, turn.height, turn.smallWidth];

export const dot = (a: Vector, b: Vector) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const minus = (a: Vector, b: Vector): Vector => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a: Vector, b: Vector): Vector => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const unit = (a: Vector): Vector => {
  const length = Math.hypot(...a);
  return [a[0] / length, a[1] / length, a[2] / length];
};

/** The camera for a turn position; positions between two pictures are fine. */
export function towerCamera(position: number): Camera {
  const angle = ((turn.startAngle + (position * 360) / turn.frames) * Math.PI) / 180;
  const [sin, cos] = [Math.sin(angle), Math.cos(angle)];
  return {
    eye: [sin * turn.radius, -cos * turn.radius, turn.cameraHeight],
    right: [cos, sin, 0],
    up: [0, 0, 1],
    forward: [-sin, cos, 0],
    lens: turn.lens,
    shift: turn.shift,
  };
}

export const skyCamera = (position: number) => circling(views.sky, position);
export const clubCamera = (position: number) => circling(views.blocks.Club, position);
/** The camera of a block that has one picture only. */
export const stillCamera = (id: string) => circling({ ...views.blocks[id as keyof typeof views.blocks], frames: 1 }, 0);

/** The camera after going some way round the point it looks at. */
function circling(spot: { position: number[]; target: number[]; lens: number; frames: number }, position: number): Camera {
  const target = spot.target as Vector;
  const [x, y, z] = minus(spot.position as Vector, target);
  const angle = (position * 2 * Math.PI) / spot.frames;
  const [sin, cos] = [Math.sin(angle), Math.cos(angle)];
  const eye: Vector = [target[0] + x * cos - y * sin, target[1] + x * sin + y * cos, target[2] + z];
  const forward = unit(minus(target, eye));
  const right = unit(cross(forward, [0, 0, 1]));
  return { eye, right, up: cross(right, forward), forward, lens: spot.lens, shift: 0 };
}

/** Where a point on the site lands in the full-size picture. */
export function project(camera: Camera, point: Vector): Point {
  const offset = minus(point, camera.eye);
  const depth = dot(offset, camera.forward);
  return [
    WIDTH * (0.5 + (camera.lens * dot(offset, camera.right)) / depth),
    HEIGHT / 2 - WIDTH * ((camera.lens * dot(offset, camera.up)) / depth + camera.shift),
  ];
}

export function contains(outline: Point[], x: number, y: number) {
  let inside = false;
  outline.forEach(([x1, y1], i) => {
    const [x2, y2] = outline[(i + 1) % outline.length];
    if (y1 > y !== y2 > y && x < ((x2 - x1) * (y - y1)) / (y2 - y1) + x1) inside = !inside;
  });
  return inside;
}
