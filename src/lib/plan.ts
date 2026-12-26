import { flat, middleOf, rooms, type Spot } from './flat';
import plan from './flat-1105-plan.json';

/**
 * Flat 1105 as a drawing. Everything is written in the brochure plan's own pixels (x west, y north) and drawn
 * north up, in the same frame as the picture render/flat.py takes from straight above.
 */
export const FRAME = { x: -124, y: -104, width: 244, height: 208 };
export type Rect = number[]; // x from, to, y from, to

export const on = ([x, y]: Spot): Spot => [flat.middle[0] - x, flat.middle[1] - y];
export const box = ([x1, x2, y1, y2]: Rect) => ({ x: flat.middle[0] - x2, y: flat.middle[1] - y2, width: x2 - x1, height: y2 - y1 });

export const metres = (pixels: number) => pixels / flat.scale;
/** 10'6" */
export function feet(pixels: number) {
  const inches = Math.round(metres(pixels) / 0.0254);
  return inches < 12 ? `${inches}"` : `${Math.floor(inches / 12)}'${inches % 12}"`;
}

export const solid = plan.solid as Rect[];
/** The shelf outside the south bedroom's window is not part of any room. */
export const shelf = plan.rooms.ledge as Rect[];
export const hollow = Object.values(plan.rooms).flat() as Rect[];
export const balconies = flat.balconies as Rect[];

const long = ([x1, x2, y1, y2]: Rect) => Math.max(x2 - x1, y2 - y1);

const DOOR_NAMES = ['Kitchen', 'South bedroom', 'South bathroom', 'North bathroom', 'North bedroom', 'Club-side bedroom', 'Corner bedroom', 'Common bathroom', 'Front door'];
export const doors = plan.doors.map(({ gap, hinge, open }, i) => {
  const [x1, x2, y1, y2] = gap;
  const wide = long(gap);
  const across = x2 - x1 > y2 - y1;
  const a = (open * Math.PI) / 180;
  const [hx, hy] = on(hinge as Spot);
  const tip: Spot = [hx - wide * Math.cos(a), hy + wide * Math.sin(a)];
  // The leaf shuts along the wall, towards the far side of the gap.
  const shut: Spot = across ? [hx + (hinge[0] - x1 < x2 - hinge[0] ? -wide : wide), hy] : [hx, hy + (hinge[1] - y1 < y2 - hinge[1] ? -wide : wide)];
  const sweep = (shut[0] - hx) * (tip[1] - hy) - (shut[1] - hy) * (tip[0] - hx) > 0 ? 1 : 0;
  const n = (p: Spot) => p.map((v) => v.toFixed(1)).join();
  return { code: `D${i + 1}`, name: DOOR_NAMES[i], gap, width: wide, leaf: `M${n([hx, hy])}L${n(tip)}`, swing: `M${n(tip)}A${wide},${wide} 0 0 ${1 - sweep} ${n(shut)}`, middle: on([(x1 + x2) / 2, (y1 + y2) / 2]) };
});

const GLASS_NAMES = ['Lounge to main balcony', 'Corner bedroom to balcony', 'Club-side bedroom to balcony', 'Kitchen', 'Corner bedroom', 'Common bathroom', 'South bedroom, west', 'South bathroom', 'North bathroom', 'North bedroom', 'South bedroom, south'];
export const windows = plan.glass.map(({ gap, from }, i) => ({
  code: from ? `W${i - 2}` : `S${i + 1}`,
  name: GLASS_NAMES[i],
  sliding: !from,
  gap,
  width: long(gap),
  middle: on([(gap[0] + gap[1]) / 2, (gap[2] + gap[3]) / 2]),
  across: gap[1] - gap[0] > gap[3] - gap[2],
}));

/** What each room is, for its colour and for its number on the builder's drawing. */
const KIND: Record<string, string> = { drawing: 'living', dining: 'living', lounge: 'living', kitchen: 'kitchen', corner: 'bed', club: 'bed', south: 'bed', north: 'bed', 'bath-south': 'bath', 'bath-north': 'bath', bath: 'bath', balcony: 'open', 'balcony-corner': 'open', 'balcony-club': 'open' };
/** Dining runs into the rooms beside it, so its printed size has no walls to measure between. */
const OPEN = ['dining'];
export const spaces = rooms.map((room, i) => {
  const [x1, x2, y1, y2] = room.area[0];
  const printed = room.size.split(' × ');
  const drawn = [feet(y2 - y1), feet(x2 - x1)]; // The brochure writes north to south first.
  const inches = (size: string) => { const [f, n] = size.match(/\d+/g)!.map(Number); return f * 12 + n; };
  const off = printed.map((size, k) => inches(drawn[k]) - inches(size));
  return {
    // Small rooms only have space for the short name.
    ...room, number: i + 1, called: /^(bath|balcony-)/.test(room.id) ? room.short : room.name, kind: KIND[room.id], middle: on(middleOf(room)), printed, drawn, off, open: OPEN.includes(room.id),
    metric: [y2 - y1, x2 - x1].map((v) => metres(v).toFixed(2)),
    differs: !OPEN.includes(room.id) && off.some((n) => Math.abs(n) > 6),
  };
});

/** Fixed things a builder puts in, and loose furniture that only shows how a room could be used. */
export const fixed: Rect[] = [
  [197.5, 240, 186, 196.8], [197.5, 208.3, 186, 231], [226, 237.5, 188, 195], [199, 206.5, 213, 226],
  [309.3, 319.7, 279.6, 287], [309.3, 319.7, 289, 296.4], [201.3, 211.7, 287.7, 295.1], [297, 304.5, 268.5, 284.5],
  [339.8, 346.2, 284.3, 287], [339.8, 346.2, 289, 291.7], [168.6, 171.4, 292.3, 298.7],
];
export const wardrobes: Rect[] = [[232, 242, 234.3, 267], [225, 234.8, 327, 366.8], [300.3, 321.5, 188.3, 196.7], [361, 369.8, 339, 366.8]];
export const showers: Rect[] = [[322, 336, 274, 287], [322, 336, 289, 302], [182, 199, 287.7, 300.7]];
/** Bowls and basins: middle, then half their width and height. */
export const bowls: number[][] = [[343, 280.2, 3.1, 4.3], [343, 295.8, 3.1, 4.3], [175.5, 295.5, 4.3, 3.1], [314.5, 283.2, 3, 2.2], [314.5, 292.8, 3, 2.2], [206.5, 291.5, 3, 2.2], [300.6, 276.5, 2.2, 3]];
/** Beds: their outline, and the side the head is on. */
export const beds: { at: Rect; head: 's' | 'w' | 'e' }[] = [
  { at: [191, 221, 235.9, 270.9], head: 's' }, { at: [177.7, 207.7, 314.7, 349.7], head: 's' },
  { at: [313.5, 348.5, 209.5, 239.5], head: 'w' }, { at: [308.7, 343.7, 329.8, 359.8], head: 'e' },
];
export const pillowsOf = ({ at: [x1, x2, y1, y2], head }: (typeof beds)[number]): Rect[] => {
  const [mx, my] = [(x1 + x2) / 2, (y1 + y2) / 2];
  if (head === 's') return [[x1 + 2, mx - 1, y1 + 2, y1 + 8.5], [mx + 1, x2 - 2, y1 + 2, y1 + 8.5], [x1, x2, y1 + 12, y1 + 12.01]];
  const [a, b, fold] = head === 'w' ? [x2 - 8.5, x2 - 2, x2 - 12] : [x1 + 2, x1 + 8.5, x1 + 12];
  return [[a, b, y1 + 2, my - 1], [a, b, my + 1, y2 - 2], [fold, fold + 0.01, y1, y2]];
};
export const loose: Rect[] = [
  [238.5, 249, 325, 354], [251, 285, 356, 366.8], [284, 295.8, 211.5, 240], [262, 279, 272, 300], [244.6, 254, 252, 262.5],
  [300.5, 305.3, 330.5, 348.5], [364.5, 369.8, 316, 337], [183, 221, 279.5, 285], [172, 209, 361.5, 366.8], [299.6, 304.6, 213, 238],
  ...[[258.5, 279.5], [258.5, 292.5], [282.5, 279.5], [282.5, 292.5], [270.5, 267.8], [270.5, 304.2], [262, 194], [280, 194]].map(([x, y]) => [x - 3, x + 3, y - 3, y + 3]),
];
/** Round tables: middle and radius. */
export const tables: number[][] = [[265, 339, 7.1], [272, 226, 6.1], [271, 194, 4.5]];

/** Rows of measurements outside the walls: where the row is, and the spots it measures between. */
export const chains: { way: 'x' | 'y'; at: number; from: number; spans: [number, number][] }[] = [
  { way: 'x', at: 380, from: 370.5, spans: [[168.5, 235], [238, 305.5], [307.5, 370]] },
  { way: 'x', at: 396, from: 370.5, spans: [[165.5, 372.5]] },
  { way: 'x', at: 168, from: 178, spans: [[167, 195], [197.5, 240], [243, 296], [299.5, 349.5]] },
  { way: 'y', at: 134, from: 143, spans: [[186, 231], [234, 285], [287.5, 311], [313.5, 367]] },
  { way: 'y', at: 120, from: 143, spans: [[179.5, 369.5]] },
  { way: 'y', at: 384, from: 373.5, spans: [[197, 262], [264.5, 287], [289, 311], [313.5, 367]] },
];
