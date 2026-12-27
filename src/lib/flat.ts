import flat from './flat-1105.json';

/**
 * Flat 1105: where its rooms and cameras are. render/flat.py reads the same file, so the
 * pictures and everything drawn over them agree. Places are in pixels of the brochure's plan, whose
 * x runs west and y north. Headings are in radians, clockwise from east; the middle of each room's picture looks east.
 */
export type Spot = [number, number];
export interface Room {
  id: string;
  name: string;
  /** For pictures too small for the whole name. */
  short: string;
  size: string;
  at: Spot;
  look: Spot;
  /** How far down to look at first, in degrees; level if left out. */
  down?: number;
  area: number[][];
}

export { flat };
export const rooms = flat.rooms as Room[];
export const roomOf = (id: string | null) => rooms.find((room) => room.id === id);

/** Metres east and north of the flat's middle. */
export const place = ([x, y]: Spot): Spot => [(flat.middle[0] - x) / flat.scale, (y - flat.middle[1]) / flat.scale];

export function headingTo(from: Spot, to: Spot) {
  const [[ax, ay], [bx, by]] = [place(from), place(to)];
  return Math.atan2(ay - by, bx - ax);
}

export function distance(from: Spot, to: Spot) {
  const [[ax, ay], [bx, by]] = [place(from), place(to)];
  return Math.hypot(bx - ax, by - ay);
}

/** The doors of a room: where each leads, and where it is. */
export function doorsOf(id: string) {
  return (flat.doors as [string, string, Spot][]).flatMap(([a, b, at]) => (a === id ? [{ to: b, at }] : b === id ? [{ to: a, at }] : []));
}

/** The middle of a room's largest part. */
export function middleOf(room: Room): Spot {
  const size = ([x1, x2, y1, y2]: number[]) => (x2 - x1) * (y2 - y1);
  const [x1, x2, y1, y2] = room.area.reduce((a, b) => (size(a) >= size(b) ? a : b));
  return [(x1 + x2) / 2, (y1 + y2) / 2];
}

/** Where a spot of the flat is on a picture of it from above, as shares of the picture's width and height. */
export function onPicture(frame: number, [px, py]: Spot, up: number): Spot {
  const { frames, start, tilt, distance: away, lens, shift, target, width, height } = flat.turn;
  const a = ((start + (360 * frame) / frames) * Math.PI) / 180;
  const t = (tilt * Math.PI) / 180;
  const [[x, y], [tx, ty]] = [place([px, py]), place(target as Spot)];
  const [dx, dy, dz] = [x - tx, y - ty, up - 0.4];
  const right = -Math.sin(a) * dx + Math.cos(a) * dy;
  const rise = -(Math.cos(a) * dx + Math.sin(a) * dy) * Math.sin(t) + dz * Math.cos(t);
  const near = away - ((Math.cos(a) * dx + Math.sin(a) * dy) * Math.cos(t) + dz * Math.sin(t));
  return [0.5 + (lens * right) / near, 0.5 - ((lens * rise) / near + shift) * (width / height)];
}
