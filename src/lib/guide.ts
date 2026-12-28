import type { Hour } from './day';
import * as flat from './flat';
import { groundUrl, headingTo, stopOf } from './ground';
import project from './project.json';
import { roomUrl } from './rooms';

/**
 * The guided tour: twelve scenes from the air, along the walk and through the flat, from morning to night.
 * Each uses a finished picture, named by hour and stop ("noon/porch") or by room ("flat/drawing").
 */
export interface Scene {
  id: string;
  title: string;
  words: string;
  /** Seconds on screen. */
  long: number;
  hour: Hour;
  /** Its picture; none for the view from the air. */
  picture?: string;
  /** Where the camera looks: heading, and radians up. */
  look: number;
  tilt: number;
  /** Which way it pans. */
  way: 1 | -1;
  /** One step on from the scene before, so the camera walks there; otherwise the picture fades. */
  near?: boolean;
  /** Where to go on alone from here. */
  href: string;
  link: string;
}

const HOME = flat.flat.id;

function stop(id: string, hour: Hour, title: string, words: string, way: 1 | -1 = 1, near = false): Scene {
  const { at, look } = stopOf(id)!;
  return { id, title, words, long: 9, hour, picture: `${hour}/${id}`, look: headingTo(at, look), tilt: 0, way, near, href: id === 'gate-3' ? '/tour/' : `/tour/#${id}`, link: 'Look round here' };
}

function room(id: string, title: string, words: string, way: 1 | -1 = 1): Scene {
  const { at, look, down = 0 } = flat.roomOf(id)!;
  return { id: `flat-${id}`, title, words, long: 9, hour: 'morning', picture: `flat/${id}`, look: flat.headingTo(at, look), tilt: (-down * Math.PI) / 180, way, href: `/flat/${HOME}/`, link: `Step into Flat ${HOME}` };
}

const air = { long: 10, look: 0, tilt: 0, way: 1, href: '/', link: 'Choose a block' } as const;

export const scenes: Scene[] = [
  { ...air, id: 'start', hour: 'forenoon', title: project.name, words: 'Six blocks and a Club house, near Bahu Bazar in Ranchi.' },
  stop('gate-3', 'morning', 'Gate 3', 'The main entrance, between Blocks C and E.'),
  stop('temple', 'forenoon', 'The temple garden', 'A lawn, benches and the temple, in the corner of Block E.', -1),
  stop('north-lane', 'noon', 'Block F', 'Twelve floors, with parking along the lane and under the building.'),
  stop('porch', 'afternoon', 'The porch', 'Marble steps up to the lobby.', 1, true),
  stop('lobby', 'afternoon', 'The lobby', 'The guard’s desk, with two lifts further in.', -1, true),
  room('drawing', `Flat ${HOME}`, `A ${flat.flat.type} on floor ${flat.flat.floor}, ${flat.flat.area.built} sq ft built-up.`),
  room('balcony', 'The main balcony', 'One of three in this flat.', -1),
  stop('roof', 'sunset', 'The roof garden', 'Lawns and a pergola on top of Block F.'),
  stop('club-lawn', 'dusk', 'The Club house', 'Its lawn faces the end of Block F.'),
  stop('pool', 'night', 'The pool', 'Behind the Club house, inside its own wall.', -1),
  { ...air, id: 'end', hour: 'night', title: 'Your turn', words: 'Pick a block, or walk in through Gate 3.' },
];

export const sceneUrl = (small: boolean, picture: string) => {
  const [first, id] = picture.split('/');
  return first === 'flat' ? roomUrl(small, id) : groundUrl(small, picture);
};
