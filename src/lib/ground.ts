import ground from './ground.json';

/**
 * The walk from Gate 3 to Block F, its roof, the Club house and back round the site. render/scene.py takes its all-round pictures from the same file.
 * Places are metres on the ground, x east and y north; headings as in rooms.ts, clockwise from east.
 */
export type Spot = [number, number];
export interface Stop {
  id: string;
  name: string;
  about: string;
  at: Spot;
  /** Camera height above the scene's zero; the paving lies about 1.6 m under it. */
  eye: number;
  look: Spot;
}
export const stops = ground.stops as Stop[];
export const stopOf = (id: string | null) => stops.find((stop) => stop.id === id);
/** Pairs of stops with a clear way between them; the one from the lifts to the roof goes up. */
export const ways = ground.ways;
export const waysFrom = (id: string) => ways.flatMap(([a, b]) => (a === id ? [b] : b === id ? [a] : []));
export const headingTo = ([ax, ay]: Spot, [bx, by]: Spot) => Math.atan2(ay - by, bx - ax);
export const distance = ([ax, ay]: Spot, [bx, by]: Spot) => Math.hypot(bx - ax, by - ay);

/** Pictures go by hour and stop: "night/temple". */
export const groundUrl = (small: boolean, id: string) => `/tour/${small ? 'small' : 'large'}/${id}.webp`;
