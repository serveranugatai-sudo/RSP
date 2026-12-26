/**
 * The day in Ranchi. Pictures exist for ten moments of it (render/hours.py); any time in
 * between is a blend of the two nearest. A moment is a number: 0 is night, 1 dawn, 1.5 half
 * way from dawn to sunrise, and 10 is night again.
 */
export const HOURS = ['night', 'dawn', 'sunrise', 'morning', 'forenoon', 'noon', 'afternoon', 'golden', 'sunset', 'dusk'] as const;
export type Hour = (typeof HOURS)[number];

const LATITUDE = 23.34;
const LONGITUDE = 85.31;
const OFFSET = 5.5; // India, all year
const RAD = Math.PI / 180;

/** The time of day in India, in hours. */
export const indiaTime = (now = new Date()) => (((now.getTime() / 3600000 + OFFSET) % 24) + 24) % 24;

/** Sunrise and sunset in Ranchi, in hours of Indian time, good to a few minutes. */
export function sunTimes(now = new Date()): [number, number] {
  const day = Math.floor((now.getTime() / 3600000 + OFFSET) / 24);
  const year = (2 * Math.PI * ((day + 10.5) % 365.2422)) / 365.2422; // 0 at the winter solstice
  const tilt = -23.44 * RAD * Math.cos(year + 0.033 * Math.sin(year - 0.21));
  const b = year - 10 * (2 * Math.PI / 365.2422) - 80 * (2 * Math.PI / 365.2422);
  const wobble = (9.87 * Math.sin(2 * b) - 7.53 * Math.cos(b) - 1.5 * Math.sin(b)) / 60;
  const noon = 12 + OFFSET - LONGITUDE / 15 - wobble;
  // The sun shows while its middle is still 0.83 degrees below the horizon.
  const half = Math.acos((Math.sin(-0.833 * RAD) - Math.sin(LATITUDE * RAD) * Math.sin(tilt)) / (Math.cos(LATITUDE * RAD) * Math.cos(tilt))) / RAD / 15;
  return [noon - half, noon + half];
}

/** When each moment falls. The middle ones are shares of daylight, matching the suns in hours.py. */
function moments([rise, set]: [number, number]) {
  const light = set - rise;
  return [rise - 1.1, rise - 0.4, rise + 0.04 * light, rise + 0.153 * light, rise + 0.336 * light, rise + 0.55 * light, rise + 0.727 * light, rise + 0.86 * light, rise + 0.955 * light, set + 0.4, set + 1.1];
}

export function momentAt(time: number, sun: [number, number]) {
  const at = moments(sun);
  if (time <= at[0] || time >= at[10]) return 0;
  const i = at.findIndex((next, k) => time < next && k > 0) - 1;
  return i + (time - at[i]) / (at[i + 1] - at[i]);
}

/** The pictures that make up a moment: how much of the second lies over the first. */
export function blendAt(moment: number): { from: Hour; to: Hour; share: number } {
  const whole = Math.floor(moment);
  let share = moment - whole;
  share = share < 0.01 ? 0 : share > 0.99 ? 1 : share;
  return { from: HOURS[whole % 10], to: HOURS[(whole + 1) % 10], share };
}

/** How far to take the blue out of the pictures, for each hour: the night sky is strong beside a warm building. */
const CALM = [1, 0.5, 0.15, 0, 0, 0, 0, 0, 0.35, 0.9];
/** The colour change for that moment, the same for pictures, turns and flights. */
export function toneAt(moment: number) {
  const { from, to, share } = blendAt(moment);
  const calm = CALM[HOURS.indexOf(from)] * (1 - share) + CALM[HOURS.indexOf(to)] * share;
  return calm < 0.01 ? 'none' : `saturate(${(1 - 0.36 * calm).toFixed(3)}) sepia(${(0.13 * calm).toFixed(3)})`;
}

export const nearest = (moment: number) => Math.round(moment) % 10;

export function nameAt(time: number, [rise, set]: [number, number]) {
  const parts: [number, string][] = [
    [rise - 0.9, 'Night'], [rise - 0.1, 'Dawn'], [rise + 0.9, 'Sunrise'], [11.25, 'Morning'], [13, 'Midday'],
    [set - 1.6, 'Afternoon'], [set - 0.6, 'Late afternoon'], [set + 0.15, 'Sunset'], [set + 2.5, 'Evening'],
  ];
  return parts.find(([end]) => time < end)?.[1] ?? 'Night';
}

export function clockText(time: number) {
  const minutes = Math.round(time * 60) % 1440;
  const hour = Math.floor(minutes / 60);
  return `${hour % 12 || 12}:${String(minutes % 60).padStart(2, '0')} ${hour < 12 ? 'am' : 'pm'}`;
}
