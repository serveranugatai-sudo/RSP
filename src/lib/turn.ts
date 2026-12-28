import { createBender, loadShape, type Bender, type Source } from './bend';
import blocks from './blocks.json';
import { HEIGHT, SMALL_WIDTH, WIDTH, blockCamera, contains, dot, project, skyCamera, towerCamera, type Camera, type Point, type Vector } from './camera';
import { blendAt, HOURS, type Hour } from './day';
import settings from './turn.json';
import views from './views.json';

/**
 * A view that turns when dragged or scrolled: a block, the club house, or the whole site from the air.
 * Finished pictures exist every few degrees; bend.ts draws the angles in between, so the
 * turn is continuous. Block F may come to rest anywhere; Blocks A to E settle on the nearest picture.
 */
/** Where pictures live: one folder for every hour, and one for the lit rooms. */
export type Look = Hour | 'glow';

export interface TurnOptions<Target> {
  /** The whole site, or the id of what stands in the middle. */
  scene: 'sky' | 'Club' | Tall;
  /** The moment of the day to start with; see day.ts. */
  moment: number;
  canvas: HTMLCanvasElement;
  /** Use the lighter, squarer images made for phones. */
  small: boolean;
  reducedMotion: boolean;
  /** What stands at a point of the full-size picture. */
  pick(camera: Camera, x: number, y: number): Target | null;
  onHover(target: Target | null): void;
  onSelect(target: Target): void;
  /** Called whenever the view has moved. */
  onMove?(camera: Camera): void;
  /** Where the marked floor's label belongs, in canvas pixels. */
  onLabel?(x: number, y: number): void;
  onReady(): void;
  onError(): void;
}

export interface Turn {
  mark(selected: number | null, hovered: number | null): void;
  /** Turns by a share of a full circle; positive is anticlockwise seen from above. */
  turnBy(share: number): void;
  /** Moves the sun; the view follows as soon as the pictures are there. */
  setMoment(moment: number): void;
  /** Fetches the view on screen at every hour, before someone moves the sun. */
  prepareDay(): void;
  /** Turns to a side, as a share of a full circle from the first view. */
  face(share: number): void;
  /** Turns back to the first view, where the flights begin and end. */
  home(): Promise<void>;
  /** Out of sight: gives graphics memory back, keeping the view it rests on. */
  rest(): void;
  /** Someone is back: the rest of the turn may load again. */
  stay(): void;
  destroy(): void;
}

/** A block with floors to choose from: its outer walls, and how its storeys stack. */
interface Body {
  corners: Point[]; // Anticlockwise.
  firstFloor: number;
  floorHeight: number;
  floors: number;
  reach: number;
}
export type Tall = 'F' | keyof typeof blocks;
export const BODIES = { ...blocks, F: settings.tower } as unknown as Record<Tall, Body>;
export const isTall = (id: string | null): id is Tall => !!id && id in BODIES;

interface Scene {
  frames: number;
  camera(position: number): Camera;
  /** Which column of the shape file's hidden list belongs to a picture. */
  row(frame: number): number;
  /** How many steps apart the finished pictures are. */
  every: number;
  shape: string;
}
/** Blocks whose pictures come from the model of 28 December's evening; the rest still wait for theirs. */
const RENEWED = ['A', 'B', 'C', 'E'];
// Each of the first three shape files lists the views round Block F, then the one from the air, then the club house.
const SCENES: Record<TurnOptions<unknown>['scene'], Scene> = {
  F: { frames: settings.frames, camera: towerCamera, row: (frame) => frame, every: settings.every, shape: 'shape' },
  sky: { frames: views.sky.frames, camera: skyCamera, row: () => settings.frames, every: 1, shape: 'shape-sky' },
  Club: { frames: views.blocks.Club.frames, camera: (at) => blockCamera('Club', at), row: (frame) => settings.frames + 1 + frame, every: 1, shape: 'shape-club' },
  // Blocks A to E share one, their views in that order.
  ...(Object.fromEntries(
    Object.keys(blocks).map((id, i) => {
      const { frames } = views.blocks[id as keyof typeof blocks];
      return [id, { frames, camera: (at: number) => blockCamera(id, at), row: (frame: number) => i * frames + frame, every: 1, shape: RENEWED.includes(id) ? 'shape-blocks-new' : 'shape-blocks' }];
    }),
  ) as Record<keyof typeof blocks, Scene>),
};

const savesData = () => !!(navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData;

export const pictureUrl = (look: Look, small: boolean, name: string) => `/views/${look}/${small ? 'small' : 'large'}/${name}`;

/** A picture of a turn; the first one also serves as the still picture of its place. */
export function viewUrl(look: Look, scene: TurnOptions<unknown>['scene'], frame: number, small: boolean) {
  const number = String(frame).padStart(2, '0');
  return pictureUrl(look, small, scene === 'F' ? `${number}.webp` : frame ? `${scene.toLowerCase()}-${number}.webp` : `${scene}.webp`);
}

/** The sides of a floor that face the camera, as outlines in full-size picture pixels. */
function floorSides(camera: Camera, body: Body, floor: number) {
  const [low, high] = floorHeights(body, floor);
  return body.corners.flatMap((a, i) => {
    const b = body.corners[(i + 1) % body.corners.length];
    const outside = (b[0] - a[0]) * (camera.eye[1] - a[1]) < (b[1] - a[1]) * (camera.eye[0] - a[0]);
    if (!outside) return [];
    const points = [project(camera, [...a, low]), project(camera, [...b, low]), project(camera, [...b, high]), project(camera, [...a, high])];
    return [{ a, b, points }];
  });
}

function floorHeights(body: Body, floor: number): [number, number] {
  const low = body.firstFloor + (floor - 1) * body.floorHeight;
  return [low, low + body.floorHeight];
}

/** The floor at a point of the picture. An L-shaped block has walls behind other walls, so the nearest one counts. */
export function floorAt(camera: Camera, id: Tall, x: number, y: number) {
  const body = BODIES[id];
  const [side, rise] = [(x / WIDTH - 0.5) / camera.lens, ((HEIGHT / 2 - y) / WIDTH - camera.shift) / camera.lens];
  const way = camera.forward.map((f, i) => f + camera.right[i] * side + camera.up[i] * rise) as Vector;
  let found: number | null = null;
  let nearest = Infinity;
  for (let floor = 1; floor <= body.floors; floor++) {
    for (const { a, b, points } of floorSides(camera, body, floor)) {
      if (!contains(points, x, y)) continue;
      const across: Vector = [b[1] - a[1], a[0] - b[0], 0];
      const distance = dot([a[0] - camera.eye[0], a[1] - camera.eye[1], 0], across) / dot(way, across);
      if (distance < nearest) [found, nearest] = [floor, distance];
    }
  }
  return found;
}

/** The outline of a flat on its floor of Block F, along the outer walls it has on the side facing the camera; empty from behind. */
export function flatOutline(camera: Camera, floor: number, walls: Point[]): Point[] {
  const seen = walls.slice(1).map((b, i) => {
    const a = walls[i];
    return (b[0] - a[0]) * (camera.eye[1] - a[1]) < (b[1] - a[1]) * (camera.eye[0] - a[0]);
  });
  const shown = walls.filter((_, i) => seen[i - 1] || seen[i]);
  const [low, high] = floorHeights(BODIES.F, floor);
  return [...shown.map((p) => project(camera, [...p, low])), ...shown.toReversed().map((p) => project(camera, [...p, high]))];
}

/** Sharp pictures kept on the graphics card at once. */
const KEPT = 18;
/** Sharp pictures being unpacked, or waiting for the graphics card, at once. */
const WAITING = 12;
/** Pictures further apart than this are never bent into one another: buildings would tear. */
const WIDEST = 21; // degrees
/** Above this many degrees a second, nobody can tell a sharp picture from a soft one. */
const FAST = 130;
const AS_IS = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' } as const;

export function createTurn<Target>(options: TurnOptions<Target>): Turn {
  const { canvas, small, reducedMotion, scene } = options;
  const { frames, camera: cameraAt, row, every, shape: shapeName } = SCENES[scene];
  const body = isTall(scene) ? BODIES[scene] : null;
  const settles = body !== null && scene !== 'F';
  const wrap = (n: number) => ((n % frames) + frames) % frames;
  const cropWidth = small ? SMALL_WIDTH : WIDTH;
  const litEvery = settings.litEvery;

  /** The moment on screen, and the one it moves towards. */
  let moment = options.moment;
  let aim = moment;
  /** Where the sun's next small step goes; its pictures are needed before it can be taken. */
  let ahead = moment;
  const urlOf = (time: Look, frame: number) => viewUrl(time, scene, frame, small);
  /** The hours that make up a moment: one, or two to blend. */
  function hoursAt(at: number): Hour[] {
    const { from, to, share } = blendAt(at);
    return share === 0 ? [from] : share === 1 ? [to] : [from, to];
  }

  let bender: Bender | null = null;
  let destroyed = false;

  // Pictures go from the network (files) through decoding (arriving) to the graphics card (sources).
  const files = new Map<string, Promise<Blob | null>>();
  const arriving = new Map<string, Promise<boolean>>();
  /** Unpacked and waiting for the graphics card. Each takes 6 MB, so never the same one twice, and never many. */
  const decoded = new Map<string, { frame: number; picture: ImageBitmap }>();
  /** A small copy of every angle, so even the fastest turn always has a true picture near it. */
  const soft = new Map<string, Source & { frame: number }>();
  const softDecoded: { url: string; frame: number; picture: ImageBitmap }[] = [];
  const degrees = 360 / frames;
  const sources = new Map<string, Source & { frame: number; used: number }>();
  let clock = 0;

  /** Ends when someone leaves the view, so the rest of its turn does not hold up the next place. */
  let staying = new AbortController();
  let away = false;
  function fetchFile(url: string, waits = false) {
    let file = files.get(url);
    if (!file) {
      file = fetch(url, waits ? { priority: 'low', signal: staying.signal } : {})
        .then((response) => (response.ok && response.headers.get('content-type')?.startsWith('image/') ? response.blob() : null))
        .catch(() => null);
      files.set(url, file);
      void file.then((blob) => blob || files.delete(url));
    }
    return file;
  }

  /** Brings a picture to the graphics card; true once it is there or waiting its turn. */
  function bring(frame: number, time: Look) {
    const url = urlOf(time, frame);
    if (sources.has(url) || decoded.has(url)) return Promise.resolve(true);
    if (arriving.size + decoded.size >= WAITING) return Promise.resolve(false);
    let coming = arriving.get(url);
    if (!coming) {
      coming = decode(url, frame).finally(() => arriving.delete(url));
      arriving.set(url, coming);
    }
    return coming;
  }

  async function decode(url: string, frame: number) {
    const blob = await fetchFile(url);
    const picture = blob && !destroyed && (await createImageBitmap(blob, AS_IS).catch(() => null));
    if (!picture) {
      // Memory can run short for a moment. Ask again soon, or the view would stay soft.
      if (blob && !destroyed && retries-- > 0) setTimeout(wake, 800);
      return false;
    }
    if (destroyed) {
      picture.close();
      return false;
    }
    decoded.set(url, { frame, picture });
    wake();
    return true;
  }

  let softTurn = false;
  let retries = 30;
  /** At most one upload for each drawn picture, so the turn never stutters. */
  function upload() {
    if (!bender) return;
    const small = softDecoded.shift();
    if (small) {
      if (!soft.has(small.url)) soft.set(small.url, { ...bender.source(small.picture, cameraAt(small.frame), row(small.frame), false), frame: small.frame });
      small.picture.close();
      // Turn about with the sharp ones while the view moves, so neither kind waits for all of the other.
      if (moving && (softTurn = !softTurn)) return;
    }
    // The picture nearest the view goes first; ones the turn has already left behind are dropped.
    const hours = new Set([...hoursAt(moment), ...hoursAt(ahead), ...hoursAt(aim), 'glow'].map((hour) => `/views/${hour}/`));
    const away = (frame: number) => Math.abs((((frame - position + frames * 1.5) % frames) + frames) % frames - frames / 2) * degrees;
    let next: string | null = null;
    for (const [url, { frame, picture }] of decoded) {
      if ((moving && away(frame) >= 40) || ![...hours].some((start) => url.startsWith(start))) {
        picture.close();
        decoded.delete(url);
      } else if (!next || away(frame) < away(decoded.get(next)!.frame)) next = url;
    }
    if (!next) return;
    const { frame, picture } = decoded.get(next)!;
    decoded.delete(next);
    sources.set(next, { ...bender.source(picture, cameraAt(frame), row(frame), true), frame, used: ++clock });
    picture.close();
    while (sources.size > KEPT) {
      const [url, oldest] = [...sources].reduce((a, b) => (a[1].used < b[1].used ? a : b));
      bender.release(oldest);
      sources.delete(url);
    }
  }

  /** Files that have arrived, by time of day, so fast turns know what they can show. */
  const here = new Set<string>();
  const failed = new Set<string>();

  /** Fetches the turn coarsely first, so an early drag already shows every side. */
  let requested = '';
  let turned = false;
  async function loadTurn() {
    if (away) return;
    turned = true;
    const wanted = hoursAt(aim);
    const key = wanted.join();
    if (requested === key) return;
    requested = key;
    // Small copies of hours that are over make room for the new ones.
    const kept = new Set([...wanted, ...hoursAt(moment)].map((hour) => `/views/${hour}/`));
    for (const [url, source] of soft) {
      if ([...kept].some((start) => url.startsWith(start))) continue;
      bender?.release(source);
      soft.delete(url);
    }
    const all = Array.from({ length: frames }, (_, i) => i).filter((i) => i % every === 0);
    const order = [8, 4, 2, 1]
      .flatMap((gap) => all.filter((i) => i % gap === 0 && (gap === 8 || i % (gap * 2) !== 0)))
      .flatMap((frame) => wanted.map((hour) => [frame, hour] as const));
    const worker = async () => {
      while (order.length && !destroyed && requested === key) {
        const [frame, hour] = order.shift()!;
        const url = urlOf(hour, frame);
        const blob = await fetchFile(url, true);
        if (destroyed || requested !== key) return;
        if (!blob) {
          failed.add(url);
          continue;
        }
        here.add(url);
        if (frame % (frames / 36) === 0 && !soft.has(url)) {
          // Unpacked pictures are large, so wait while enough are queued: a hidden page draws none of them.
          while (softDecoded.length > 5 && !destroyed && requested === key) await new Promise((done) => setTimeout(done, 60));
          if (destroyed || requested !== key) return;
          const size = { resizeWidth: small ? 320 : 480, resizeHeight: small ? 320 : 300, resizeQuality: 'medium' } as const;
          const picture = await createImageBitmap(blob, { ...AS_IS, ...size }).catch(() => null);
          if (picture && (destroyed || requested !== key)) picture.close();
          else if (picture) softDecoded.push({ url, frame, picture });
          wake();
        }
        if (moving) wake();
      }
    };
    await Promise.all(Array.from({ length: 4 }, worker));
  }

  /** Where the turn is, in pictures, how fast it goes and where it is heading. */
  let position = 0;
  /** Where the picture on screen was drawn from; differs from position only while loading. */
  let shown = 0;
  let speed = 0;
  let goal = 0;
  let pull = 9;
  let moving = false;
  let selected: number | null = null;
  let hovered: number | null = null;
  let dim = 0;
  let glow = 0;
  let lastMarked: number | null = null;
  let request = 0;
  let last = 0;
  let arrived: (() => void) | null = null;
  let layout = { scale: 1, left: 0, top: 0 };

  const toCanvas = ([x, y]: Point): Point => [
    layout.left + (x - (WIDTH - cropWidth) / 2) * layout.scale,
    layout.top + y * layout.scale,
  ];

  /** The closest usable picture at or beyond a position, going one way. */
  function neighbour(start: number, way: 1 | -1, usable: (url: string) => boolean) {
    const hours = hoursAt(moment);
    for (let gap = 0; gap < frames; gap++) {
      const frame = wrap(start + gap * way);
      if (hours.every((hour) => usable(urlOf(hour, frame)))) return { gap, frame };
    }
    return null;
  }

  /** Asks for a view at the hours on screen. */
  const bringView = (frame: number) => hoursAt(moment).forEach((hour) => failed.has(urlOf(hour, frame)) || void bring(frame, hour));

  /** The finished pictures the view rests on, or lies between. */
  function resting() {
    const before = Math.floor(position / every) * every;
    return position === before ? [wrap(before)] : [wrap(before), wrap(before + every)];
  }

  /** Moves the sun a little, unless the pictures for that are still on their way. */
  function moveSun(ease: number) {
    if (moment === aim) return false;
    // The short way round: past midnight rather than back through the day.
    const way = ((aim - moment + 15) % 10) - 5;
    const next = Math.abs(way) < 0.004 ? aim : (moment + way * ease + 10) % 10;
    ahead = next;
    const missing = [...new Set([...hoursAt(next), ...hoursAt(aim)])].flatMap((hour) =>
      resting().filter((frame) => !sources.has(urlOf(hour, frame)) && !(moving && soft.has(urlOf(hour, frame)))).map((frame) => [frame, hour] as const),
    );
    for (const [frame, hour] of missing) void bring(frame, hour);
    const needed = hoursAt(next);
    if (missing.some(([, hour]) => needed.includes(hour))) return false;
    moment = next;
    return true;
  }

  /** Asks for the pictures on either side, and the ones the turn is heading for. */
  function askAhead() {
    const at = Math.floor(position);
    const fetched = (url: string) => here.has(url) || sources.has(url);
    if (Math.abs(speed) * degrees > FAST) return;
    for (const near of [neighbour(at, -1, fetched), neighbour(at + 1, 1, fetched)]) if (near) bringView(near.frame);
    if (Number.isInteger(position) && !moving) return;
    if (Math.abs(speed) * degrees > FAST) return;
    const before = Math.floor(position / every) * every;
    for (const frame of [wrap(before), wrap(before + every)]) bringView(frame);
    if (Math.abs(speed) < 0.5) return;
    const way = Math.sign(speed);
    const lead = Math.min(3, 1 + Math.ceil(Math.abs(speed) * 0.12));
    for (let i = 1; i <= lead; i++) {
      const ahead = neighbour(way > 0 ? at + 1 + i : at - i, way > 0 ? 1 : -1, fetched);
      if (ahead) bringView(ahead.frame);
    }
  }

  function draw(still: boolean) {
    if (!bender) return false;
    const at = Math.floor(position);
    const pair = (usable: (url: string) => boolean) => {
      const from = neighbour(at, -1, usable);
      const to = neighbour(at + 1, 1, usable);
      return from && to && { from, to, span: from.gap + to.gap + 1 };
    };
    const close = WIDEST / degrees;
    let found = pair((url) => sources.has(url));
    if (!found || found.span > close) found = pair((url) => sources.has(url) || soft.has(url));
    if (!found) return false;
    const { from, to, span } = found;
    const sourceOf = (url: string) => {
      const sharp = sources.get(url);
      if (sharp) sharp.used = ++clock;
      return sharp ?? soft.get(url)!;
    };
    const day = blendAt(moment);
    const [now, next] = day.share === 1 ? [day.to, day.to] : [day.from, day.share ? day.to : day.from];
    const later = now === next ? 0 : day.share;
    const pairOf = (frame: number) => ({ now: sourceOf(urlOf(now, frame)), next: sourceOf(urlOf(next, frame)) });
    let [a, b] = [pairOf(from.frame), pairOf(to.frame)];
    let between = (position - at + from.gap) / span;
    let seen = position;
    if (span > close) {
      // Still loading: show the nearest true picture as it is rather than a torn one.
      const back = between < 0.5;
      seen = back ? at - from.gap : at + 1 + to.gap;
      if (back) b = a;
      else a = b;
      between = back ? 0 : 1;
    }
    shown = seen;
    const camera = cameraAt(seen);

    let lit: (Source & { used: number }) | null = null;
    if (body && lastMarked && glow > 0) {
      const frame = wrap(Math.round(seen / litEvery) * litEvery);
      lit = sources.get(urlOf('glow', frame)) ?? null;
      if (lit) lit.used = clock;
      else if (still) void bring(frame, 'glow');
    }
    const [low, high] = body && lastMarked ? floorHeights(body, lastMarked) : [0, 0];
    bender.draw(camera, a, b, between * between * (3 - 2 * between), later, (layout.scale * canvas.width) / canvas.clientWidth, { low, high, glow, dim, lit });

    options.onMove?.(camera);
    if (body && lastMarked && glow > 0 && options.onLabel) {
      const points = floorSides(camera, body, lastMarked).flatMap((side) => side.points).map(toCanvas);
      const right = Math.max(...points.map(([x]) => x));
      const edge = points.filter(([x]) => right - x < 1);
      options.onLabel(right, edge.reduce((sum, [, y]) => sum + y, 0) / edge.length);
    }
    return true;
  }

  function step(now: number) {
    request = 0;
    let rest = Math.min((now - last) / 1000, 0.1);
    last = now;
    moving = false;

    if (position !== goal || speed) {
      if (reducedMotion) {
        position = goal;
        speed = 0;
      }
      // A spring without bounce: speed never jumps, so neither starts nor stops are felt.
      for (; rest > 0; rest -= 0.004) {
        const dt = Math.min(rest, 0.004);
        speed += (pull * pull * (goal - position) - 2 * pull * speed) * dt;
        position += speed * dt;
      }
      if (Math.abs(goal - position) < 0.002 && Math.abs(speed) < 0.02) {
        position = goal;
        speed = 0;
      } else moving = true;
    }

    // Blocks A to E have a view every ten degrees, and thin things tear halfway, so a stopped turn glides on to a true view.
    if (settles && !pressed && !moving && position !== Math.round(position)) {
      head(Math.round(position), 3.5);
      moving = true;
    }

    const marked = hovered ?? selected;
    if (marked) lastMarked = marked;
    const ease = reducedMotion ? 1 : 0.2;
    let changing = moving;
    const approach = (value: number, end: number) => {
      if (Math.abs(end - value) < 0.01) return end;
      changing = true;
      return value + (end - value) * ease;
    };
    glow = approach(glow, marked ? 1 : 0);
    dim = approach(dim, selected ? 1 : 0);

    upload();
    if (moveSun(reducedMotion ? 1 : 0.14)) changing = true;
    askAhead();
    draw(!pressed && !moving);
    if (position === goal && !speed && arrived) {
      arrived();
      arrived = null;
    }
    if (changing || decoded.size || softDecoded.length) wake();
  }

  function wake() {
    if (request || destroyed || !bender) return;
    if (performance.now() - last > 100) last = performance.now();
    request = requestAnimationFrame(step);
  }

  function resize() {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    const ratio = Math.min(devicePixelRatio, 2);
    canvas.width = Math.round(w * ratio);
    canvas.height = Math.round(h * ratio);
    const scale = Math.max(w / cropWidth, h / HEIGHT);
    layout = { scale, left: (w - cropWidth * scale) / 2, top: (h - HEIGHT * scale) / 2 };
    // Setting the size clears the canvas, so repaint before the browser shows it.
    draw(true);
  }
  const observer = new ResizeObserver(resize);

  function targetAt(event: PointerEvent) {
    const rect = canvas.getBoundingClientRect();
    const x = (event.clientX - rect.left - layout.left) / layout.scale + (WIDTH - cropWidth) / 2;
    const y = (event.clientY - rect.top - layout.top) / layout.scale;
    return options.pick(cameraAt(shown), x, y);
  }

  function head(to: number, strength: number) {
    goal = to;
    pull = strength;
    arrived?.();
    arrived = null;
    wake();
  }

  let pressed: { x: number; y: number; from: number; moved: boolean; trail: { x: number; time: number }[] } | null = null;
  const events = new AbortController();
  const on = <K extends keyof HTMLElementEventMap>(type: K, handler: (e: HTMLElementEventMap[K]) => void) =>
    canvas.addEventListener(type, handler, { signal: events.signal });
  // Sideways drags turn the view; vertical swipes still scroll the page.
  canvas.style.touchAction = 'pan-y';
  const perPixel = () => (frames * 0.5) / Math.max(canvas.clientWidth, 320);

  on('pointerdown', (e) => {
    if (e.button || !e.isPrimary) return;
    pressed = { x: e.clientX, y: e.clientY, from: position, moved: false, trail: [{ x: e.clientX, time: e.timeStamp }] };
    head(position, 26);
    canvas.setPointerCapture(e.pointerId);
    void loadTurn();
  });
  on('pointermove', (e) => {
    if (!pressed) {
      if (e.pointerType !== 'mouse') return;
      const target = targetAt(e);
      canvas.style.cursor = target ? 'pointer' : 'grab';
      options.onHover(target);
      return;
    }
    if (!pressed.moved) {
      if (Math.hypot(e.clientX - pressed.x, e.clientY - pressed.y) <= 6) return;
      // Start from here, so passing the threshold is not felt as a jump.
      Object.assign(pressed, { moved: true, x: e.clientX, from: position });
      options.onHover(null);
    }
    pressed.trail = [...pressed.trail.filter(({ time }) => e.timeStamp - time < 90), { x: e.clientX, time: e.timeStamp }];
    head(pressed.from - (e.clientX - pressed.x) * perPixel(), 26);
  });
  on('pointerup', (e) => {
    const press = pressed;
    pressed = null;
    wake();
    if (!press) return;
    if (press.moved) {
      // A flick glides on and slows down gently; a slow release stops where it is.
      const recent = press.trail.filter(({ time }) => e.timeStamp - time < 90);
      const span = recent.length > 1 ? recent.at(-1)!.time - recent[0].time : 0;
      const flick = span && !reducedMotion ? (-(recent.at(-1)!.x - recent[0].x) / span) * 1000 * perPixel() : 0;
      const limit = frames * 0.3;
      if (flick) head(position + Math.max(-limit, Math.min(limit, flick * 0.5)), 4.2);
      return;
    }
    const target = targetAt(e);
    if (target) options.onSelect(target);
  });
  on('pointercancel', () => {
    pressed = null;
    wake();
  });
  on('pointerleave', () => !pressed && options.onHover(null));
  canvas.addEventListener(
    'wheel',
    (e) => {
      // Leave pinch-zoom alone, and let the page scroll whenever it has somewhere to go.
      if (e.ctrlKey || document.documentElement.scrollHeight > innerHeight + 1) return;
      e.preventDefault();
      void loadTurn();
      const delta = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
      const pixels = Math.max(-240, Math.min(240, e.deltaMode ? delta * 33 : delta));
      head(goal + (pixels * frames) / 1800, 6.5);
      options.onHover(null);
    },
    { passive: false, signal: events.signal },
  );
  // The graphics card can drop the view when it is busy. Show the still picture, then start again.
  on('webglcontextlost' as keyof HTMLElementEventMap, (e) => {
    if (destroyed) return;
    e.preventDefault();
    bender = null;
    sources.clear();
    soft.clear();
    decoded.forEach(({ picture }) => picture.close());
    decoded.clear();
    observer.disconnect();
    options.onError();
  });
  on('webglcontextrestored' as keyof HTMLElementEventMap, () => void begin());

  const begin = () => loadShape(shapeName)
    .then(async (shape) => {
      const first = wrap(Math.round(position / every) * every);
      if (!(await Promise.all(hoursAt(moment).map((hour) => bring(first, hour)))).every(Boolean)) throw new Error('First picture is missing');
      if (destroyed) return;
      bender = createBender(canvas, shape, cropWidth, body);
      while (decoded.size) upload();
      requested = '';
      observer.observe(canvas);
      resize();
      options.onReady();
      wake();
      // On data-saver connections, fetch the other sides only once someone turns the view.
      if (!savesData()) void loadTurn();
    })
    .catch((error) => {
      if (destroyed) return;
      console.error('Turning view unavailable', error);
      options.onError();
    });
  for (const hour of hoursAt(moment)) void bring(0, hour);
  void begin();

  return {
    mark(nextSelected, nextHovered) {
      selected = nextSelected;
      hovered = nextHovered;
      wake();
    },
    turnBy(share) {
      void loadTurn();
      head(goal + share * frames, 5);
    },
    face(share) {
      void loadTurn();
      head((Math.round(position / frames) + share) * frames, 2.6);
    },
    setMoment(next) {
      if (next === aim) return;
      aim = next;
      if (turned) void loadTurn();
      wake();
    },
    prepareDay() {
      const frames = resting();
      const middle = Math.round(aim);
      for (const step of [0, 1, -1, 2, -2, 3, -3, 4, -4, 5]) for (const frame of frames) void fetchFile(urlOf(HOURS[(middle + step + 20) % 10], frame));
    },
    home() {
      head(Math.round(position / frames) * frames, 5.5);
      return new Promise((resolve) => {
        arrived = resolve;
        wake();
      });
    },
    rest() {
      away = true;
      requested = '';
      staying.abort();
      staying = new AbortController();
      const kept = new Set(resting().flatMap((frame) => hoursAt(moment).map((hour) => urlOf(hour, frame))));
      for (const [url, source] of sources) {
        if (kept.has(url)) continue;
        bender?.release(source);
        sources.delete(url);
      }
    },
    stay() {
      if (!away) return;
      away = false;
      if (turned || (bender && !savesData())) void loadTurn();
      wake();
    },
    destroy() {
      destroyed = true;
      staying.abort();
      cancelAnimationFrame(request);
      observer.disconnect();
      events.abort();
      [...decoded.values(), ...softDecoded].forEach(({ picture }) => picture.close());
      bender?.destroy();
    },
  };
}
