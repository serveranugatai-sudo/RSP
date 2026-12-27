import ground from './ground.json';
import { HOURS, indiaTime, momentAt, nearest, sunTimes, type Hour } from './day';

/**
 * The walk from Gate 3 to Block F. render/scene.py takes its all-round pictures from the same file.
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
export const waysFrom = (id: string) => ground.ways.flatMap(([a, b]) => (a === id ? [b] : b === id ? [a] : []));
export const headingTo = ([ax, ay]: Spot, [bx, by]: Spot) => Math.atan2(ay - by, bx - ax);
export const distance = ([ax, ay]: Spot, [bx, by]: Spot) => Math.hypot(bx - ax, by - ay);

/** The times of day the walk has pictures for. */
export const TIMES: { hour: Hour; name: string }[] = [
  { hour: 'forenoon', name: 'Day' },
  { hour: 'sunset', name: 'Sunset' },
  { hour: 'dusk', name: 'Evening' },
  { hour: 'night', name: 'Night' },
];
/** The one closest to the time in Ranchi now. */
export function timeNow(): Hour {
  const hour = HOURS[nearest(momentAt(indiaTime(), sunTimes()))];
  return ({ dawn: 'dusk', sunrise: 'sunset', golden: 'sunset', sunset: 'sunset', dusk: 'dusk', night: 'night' } as Partial<Record<Hour, Hour>>)[hour] ?? 'forenoon';
}
/** Pictures go by hour and stop: "night/temple". */
export const groundUrl = (small: boolean, id: string) => `/tour/${small ? 'small' : 'large'}/${id}.webp`;
