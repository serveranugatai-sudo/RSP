import { createBender, loadShape, type Bender, type Source } from './bend';
import { HEIGHT, SMALL_WIDTH, WIDTH, contains, project, skyCamera, towerCamera, type Camera, type Point } from './camera';
import settings from './turn.json';
import views from './views.json';

/**
 * A view that turns when dragged or scrolled: the tower, or the whole site from the air.
 * Finished pictures exist every few degrees; bend.ts draws the angles in between, so the
 * turn is continuous and may come to rest anywhere.
 */
export type Look = 'day' | 'sunset' | 'night';

export interface TurnOptions<Target> {
  scene: 'tower' | 'sky';
  look: Look;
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
  /** Changes the time of day, fading once the new picture is there. */
  setLook(look: Look): void;
  /** Turns back to the first view, where the flights begin and end. */
  home(): Promise<void>;
  destroy(): void;
}

const { tower } = settings;
const SCENES = {
  /** every: how many steps apart the finished pictures are, which differs by time of day. */
  tower: { frames: settings.frames, camera: towerCamera, row: (frame: number) => frame, every: (look: Look) => settings.every[look] },
  // The last row of the shape file is the view from the air.
  sky: { frames: views.sky.frames, camera: skyCamera, row: () => settings.frames, every: () => 1 },
};

export const pictureUrl = (look: Look, small: boolean, name: string) => `/views/${look}/${small ? 'small' : 'large'}/${name}`;

export const imageUrl = (look: Look, frame: number, small: boolean, lit = false) =>
  pictureUrl(look, small, `${String(frame).padStart(2, '0')}${lit ? '-lit' : ''}.webp`);

const skyUrl = (look: Look, frame: number, small: boolean) =>
  pictureUrl(look, small, frame ? `sky-${String(frame).padStart(2, '0')}.webp` : 'sky.webp');

/** The sides of a floor that face the camera, as outlines in full-size picture pixels. */
function floorSides(camera: Camera, floor: number): Point[][] {
  const { halfWidth: w, halfDepth: d } = tower;
  const [low, high] = floorHeights(floor);
  const corners: Point[] = [[-w, -d], [w, -d], [w, d], [-w, d]];
  const visible = [camera.eye[1] < -d, camera.eye[0] > w, camera.eye[1] > d, camera.eye[0] < -w];
  return corners.flatMap((a, i) => {
    if (!visible[i]) return [];
    const b = corners[(i + 1) % 4];
    return [[project(camera, [...a, low]), project(camera, [...b, low]), project(camera, [...b, high]), project(camera, [...a, high])]];
  });
}

function floorHeights(floor: number): [number, number] {
  const low = tower.firstFloor + (floor - 1) * tower.floorHeight;
  return [low, low + tower.floorHeight];
}

export function floorAt(camera: Camera, x: number, y: number, floors: number) {
  for (let floor = 1; floor <= floors; floor++) {
    if (floorSides(camera, floor).some((side) => contains(side, x, y))) return floor;
  }
  return null;
}

/** Sharp pictures kept on the graphics card at once. */
const KEPT = 10;
/** Pictures further apart than this are never bent into one another: buildings would tear. */
const WIDEST = 21; // degrees
/** Above this many degrees a second, nobody can tell a sharp picture from a soft one. */
const FAST = 130;
const AS_IS = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' } as const;

export function createTurn<Target>(options: TurnOptions<Target>): Turn {
  const { canvas, small, reducedMotion, scene } = options;
  const { frames, camera: cameraAt, row, every } = SCENES[scene];
  const wrap = (n: number) => ((n % frames) + frames) % frames;
  const cropWidth = small ? SMALL_WIDTH : WIDTH;
  const litEvery = settings.litEvery;

  let look = options.look;
  const urlOf = (time: Look, frame: number, lit: boolean) =>
    scene === 'sky' ? skyUrl(time, frame, small) : imageUrl(time, frame, small, lit);

  let bender: Bender | null = null;
  let destroyed = false;

  // Pictures go from the network (files) through decoding (arriving) to the graphics card (sources).
  const files = new Map<string, Promise<Blob | null>>();
  const arriving = new Map<string, Promise<boolean>>();
  const decoded: { url: string; frame: number; picture: ImageBitmap }[] = [];
  /** A small copy of every angle, so even the fastest turn always has a true picture near it. */
  const soft = new Map<string, Source & { frame: number }>();
  const softDecoded: { url: string; frame: number; picture: ImageBitmap }[] = [];
  const degrees = 360 / frames;
  const sources = new Map<string, Source & { frame: number; used: number }>();
  let clock = 0;

  function fetchFile(url: string) {
    let file = files.get(url);
    if (!file) {
      file = fetch(url).then(
        (response) => (response.ok && response.headers.get('content-type')?.startsWith('image/') ? response.blob() : null),
        () => null,
      );
      files.set(url, file);
      void file.then((blob) => blob || files.delete(url));
    }
    return file;
  }

  /** Brings a picture to the graphics card; true once it is there or waiting its turn. */
  function bring(frame: number, lit = false, time = look) {
    const url = urlOf(time, frame, lit);
    if (sources.has(url)) return Promise.resolve(true);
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
    if (!picture) return false;
    decoded.push({ url, frame, picture });
    wake();
    return true;
  }

  /** At most one upload for each drawn picture, so the turn never stutters. */
  function upload() {
    if (!bender) return;
    const small = softDecoded.shift();
    if (small) {
      if (!soft.has(small.url)) soft.set(small.url, { ...bender.source(small.picture, cameraAt(small.frame), row(small.frame), false), frame: small.frame });
      small.picture.close();
      if (moving) return;
    }
    const next = decoded.shift();
    if (!next) return;
    // Skip pictures the turn has already left behind.
    const away = Math.abs(((next.frame - position + frames * 1.5) % frames + frames) % frames - frames / 2);
    if (!sources.has(next.url) && (away * degrees < 40 || !moving)) {
      sources.set(next.url, { ...bender.source(next.picture, cameraAt(next.frame), row(next.frame), true), frame: next.frame, used: ++clock });
      while (sources.size > KEPT) {
        const [url, oldest] = [...sources].reduce((a, b) => (a[1].used < b[1].used ? a : b));
        bender.release(oldest);
        sources.delete(url);
      }
    }
    next.picture.close();
  }

  /** Files that have arrived, by time of day, so fast turns know what they can show. */
  const here = new Set<string>();
  const failed = new Set<string>();

  /** Fetches the turn coarsely first, so an early drag already shows every side. */
  let requested: Look | null = null;
  async function loadTurn() {
    if (requested === look) return;
    requested = look;
    const wanted = look;
    const all = Array.from({ length: frames }, (_, i) => i).filter((i) => i % every(wanted) === 0);
    const order = [8, 4, 2, 1].flatMap((gap) => all.filter((i) => i % gap === 0 && (gap === 8 || i % (gap * 2) !== 0)));
    const worker = async () => {
      while (order.length && !destroyed && look === wanted) {
        const frame = order.shift()!;
        const url = urlOf(wanted, frame, false);
        const blob = await fetchFile(url);
        if (!blob) {
          failed.add(url);
          continue;
        }
        here.add(url);
        if (frame % (frames / 36) === 0 && !soft.has(url)) {
          const size = { resizeWidth: small ? 320 : 480, resizeHeight: small ? 320 : 300, resizeQuality: 'medium' } as const;
          const picture = await createImageBitmap(blob, { ...AS_IS, ...size }).catch(() => null);
          if (picture) softDecoded.push({ url, frame, picture });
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
  let leaving = Infinity;
  let fading = false;
  let layout = { scale: 1, left: 0, top: 0 };

  const toCanvas = ([x, y]: Point): Point => [
    layout.left + (x - (WIDTH - cropWidth) / 2) * layout.scale,
    layout.top + y * layout.scale,
  ];

  /** The closest usable picture at or beyond a position, going one way. */
  function neighbour(start: number, way: 1 | -1, usable: (url: string) => boolean) {
    for (let gap = 0; gap < frames; gap++) {
      const url = urlOf(look, wrap(start + gap * way), false);
      if (usable(url)) return { url, gap, frame: wrap(start + gap * way) };
    }
    return null;
  }

  /** Asks for the pictures on either side, and the ones the turn is heading for. */
  function askAhead() {
    const at = Math.floor(position);
    const fetched = (url: string) => here.has(url) || sources.has(url);
    if (Math.abs(speed) * degrees > FAST) return;
    for (const near of [neighbour(at, -1, fetched), neighbour(at + 1, 1, fetched)]) if (near) void bring(near.frame);
    if (Number.isInteger(position) && !moving) return;
    if (Math.abs(speed) * degrees > FAST) return;
    const gap = every(look);
    const before = Math.floor(position / gap) * gap;
    for (const frame of [wrap(before), wrap(before + gap)]) if (!failed.has(urlOf(look, frame, false))) void bring(frame);
    if (Math.abs(speed) < 0.5) return;
    const way = Math.sign(speed);
    const lead = Math.min(3, 1 + Math.ceil(Math.abs(speed) * 0.12));
    for (let i = 1; i <= lead; i++) {
      const ahead = neighbour(way > 0 ? at + 1 + i : at - i, way > 0 ? 1 : -1, fetched);
      if (ahead) void bring(ahead.frame);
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
    let [a, b] = [sourceOf(from.url), sourceOf(to.url)];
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
    if (scene === 'tower' && lastMarked && glow > 0) {
      const frame = wrap(Math.round(seen / litEvery) * litEvery);
      lit = sources.get(urlOf(look, frame, true)) ?? null;
      if (lit) lit.used = clock;
      else if (still) void bring(frame, true);
    }
    const [low, high] = lastMarked ? floorHeights(lastMarked) : [0, 0];
    const time = Number.isFinite(leaving) ? Math.max(0, (performance.now() - leaving) / 600) : 0;
    const fade = fading ? (time >= 1 ? 0 : 1 - time * time * (3 - 2 * time)) : 0;
    if (fading && time >= 1) fading = false;
    bender.draw(camera, a, b, between * between * (3 - 2 * between), (layout.scale * canvas.width) / canvas.clientWidth, { low, high, glow, dim, lit }, fade);

    options.onMove?.(camera);
    if (lastMarked && glow > 0 && options.onLabel) {
      const points = floorSides(camera, lastMarked).flat().map(toCanvas);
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
    askAhead();
    draw(!pressed && !moving);
    if (position === goal && !speed && arrived) {
      arrived();
      arrived = null;
    }
    if (changing || decoded.length || softDecoded.length || (fading && Number.isFinite(leaving))) wake();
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
    fading = false;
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
  on('pointercancel', () => (pressed = null));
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
    observer.disconnect();
    options.onError();
  });
  on('webglcontextrestored' as keyof HTMLElementEventMap, () => void begin());

  const begin = () => loadShape()
    .then(async (shape) => {
      if (!(await bring(wrap(Math.round(position / every(look)) * every(look))))) throw new Error('First picture is missing');
      if (destroyed) return;
      bender = createBender(canvas, shape, cropWidth, [tower.halfWidth + 1.2, tower.halfDepth + 1.2]);
      upload();
      requested = null;
      observer.observe(canvas);
      resize();
      options.onReady();
      wake();
      // On data-saver connections, fetch the other sides only once someone turns the view.
      const { connection } = navigator as Navigator & { connection?: { saveData?: boolean } };
      if (!connection?.saveData) void loadTurn();
    })
    .catch((error) => {
      if (destroyed) return;
      console.error('Turning view unavailable', error);
      options.onError();
    });
  void bring(0);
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
    setLook(next) {
      if (next === look) return;
      const previous = look;
      // Keep showing the old time of day until the new pictures have arrived.
      const gap = every(next);
      const at = Math.floor(goal / gap) * gap;
      const needed = goal === at ? [at] : [at, at + gap];
      void Promise.all(needed.map((frame) => bring(wrap(frame), false, next))).then((all) => {
        if (destroyed || look !== previous || !bender) return;
        if (all.includes(false)) return;
        while (decoded.length) upload();
        if (draw(false)) {
          bender.keep();
          fading = true;
          leaving = performance.now();
        }
        look = next;
        for (const [url, source] of soft) {
          if (url.startsWith(`/views/${next}/`)) continue;
          bender.release(source);
          soft.delete(url);
        }
        softDecoded.splice(0).forEach(({ picture }) => picture.close());
        requested = null;
        void loadTurn();
        wake();
      });
    },
    home() {
      head(Math.round(position / frames) * frames, 5.5);
      return new Promise((resolve) => {
        arrived = resolve;
        wake();
      });
    },
    destroy() {
      destroyed = true;
      cancelAnimationFrame(request);
      observer.disconnect();
      events.abort();
      [...decoded, ...softDecoded].forEach(({ picture }) => picture.close());
      bender?.destroy();
    },
  };
}
