import { flat } from './flat';

/**
 * The whole flat from above, turning. One transparent picture every few degrees: the files stay
 * packed in memory, a small copy of each covers fast turns, and only the ones near the view are kept unpacked.
 */
const { frames, width, height } = flat.turn;
const KEPT = 14;
/** Below this width the name lies over the picture's top and the buttons over its foot, so the flat stays between them. */
const STACKED = '(max-width: 639px), (max-width: 1023px) and (min-height: 541px)';
const ROOM = { top: 76, foot: 60 };
const SOFT = { width: 400, height: 300 };
export const turnUrl = (small: boolean, frame: number) => `/flat/${flat.id}/${small ? 'small' : 'large'}/turn-${String(frame).padStart(3, '0')}.webp`;
const wrap = (n: number) => ((Math.round(n) % frames) + frames) % frames;

export interface Orbit {
  /** Draws only while shown. */
  show(on: boolean): void;
  turnBy(share: number): void;
  destroy(): void;
}

export function createOrbit(options: {
  canvas: HTMLCanvasElement;
  small: boolean;
  reducedMotion: boolean;
  onMove(frame: number, box: { left: number; top: number; width: number; height: number }): void;
  onReady(): void;
  onError(): void;
}): Orbit {
  const { canvas, small, reducedMotion } = options;
  const brush = canvas.getContext('2d');
  if (!brush) throw new Error('No canvas');
  const events = new AbortController();
  const files = new Map<number, Promise<Blob | null>>();
  const soft = new Map<number, ImageBitmap>();
  const sharp = new Map<number, ImageBitmap>();
  const coming = new Set<number>();
  let destroyed = false;
  let shown = false;
  let started = false;
  let ready = false;
  let retries = 30;
  let position = 0;
  let goal = 0;
  let request = 0;
  let last = 0;
  let grip: { id: number; x: number; from: number; pace: number; at: number } | null = null;

  function file(frame: number) {
    let found = files.get(frame);
    if (!found) {
      found = fetch(turnUrl(small, frame)).then((r) => (r.ok && r.headers.get('content-type')?.startsWith('image/') ? r.blob() : null), () => null);
      files.set(frame, found);
      void found.then((blob) => blob || files.delete(frame));
    }
    return found;
  }

  async function sharpen(frame: number) {
    if (sharp.has(frame) || coming.has(frame)) return;
    coming.add(frame);
    const blob = await file(frame);
    const picture = blob && !destroyed && shown ? await createImageBitmap(blob).catch(() => null) : null;
    coming.delete(frame);
    if (!picture) {
      // Memory can run short for a moment. Ask again soon, or the view would stay soft.
      if (blob && shown && !destroyed && retries-- > 0) setTimeout(wake, 800);
      return;
    }
    if (destroyed || !shown) return picture.close();
    sharp.set(frame, picture);
    const away = (n: number) => Math.abs(((n - wrap(position) + frames * 1.5) % frames) - frames / 2);
    while (sharp.size > KEPT) {
      const far = [...sharp.keys()].reduce((a, b) => (away(a) > away(b) ? a : b));
      sharp.get(far)!.close();
      sharp.delete(far);
    }
    wake();
  }

  /** Every side, coarsely first, so an early drag already goes all the way round. */
  async function load() {
    started = true;
    const all = Array.from({ length: frames }, (_, i) => i);
    const order = [12, 6, 3, 1].flatMap((gap, n, gaps) => all.filter((i) => i % gap === 0 && (!n || i % gaps[n - 1])));
    let missing = 0;
    const worker = async () => {
      while (order.length && !destroyed) {
        const frame = order.shift()!;
        const blob = await file(frame);
        const picture = blob && !destroyed && (await createImageBitmap(blob, { resizeWidth: SOFT.width, resizeHeight: SOFT.height, resizeQuality: 'medium' }).catch(() => null));
        if (!picture) {
          if (++missing === 3 && !soft.size && !destroyed) options.onError();
        } else if (destroyed) picture.close();
        else {
          soft.set(frame, picture);
          wake();
        }
      }
    };
    await Promise.all(Array.from({ length: 5 }, worker));
  }

  function draw() {
    const here = wrap(position);
    let picture = sharp.get(here);
    let frame = here;
    if (!picture) {
      for (let gap = 0; gap < frames / 2 && !picture; gap++) {
        for (const at of [wrap(here - gap), wrap(here + gap)]) if (!picture && (picture = soft.get(at))) frame = at;
      }
    }
    if (!picture) return;
    const ratio = Math.min(devicePixelRatio || 1, 2);
    const [w, h] = [canvas.clientWidth, canvas.clientHeight];
    if (!w || !h) return;
    if (canvas.width !== Math.round(w * ratio) || canvas.height !== Math.round(h * ratio)) {
      canvas.width = Math.round(w * ratio);
      canvas.height = Math.round(h * ratio);
    }
    // The flat fills most of its picture, so the picture may reach past the edges a little.
    const { fill } = flat.turn;
    const [above, below] = matchMedia(STACKED).matches ? [ROOM.top, ROOM.foot] : [0, 0];
    const free = h - above - below;
    const scale = Math.min(w / (width * fill[0]), free / (height * fill[1]));
    const box = { left: (w - width * scale) / 2, top: above + (free - height * scale) / 2, width: width * scale, height: height * scale };
    brush!.setTransform(ratio, 0, 0, ratio, 0, 0);
    brush!.clearRect(0, 0, w, h);
    brush!.imageSmoothingQuality = 'high';
    brush!.drawImage(picture, box.left, box.top, box.width, box.height);
    options.onMove(frame, box);
    if (!ready) {
      ready = true;
      options.onReady();
    }
  }

  function step(now: number) {
    request = 0;
    const dt = Math.min((now - last) / 1000, 0.1);
    last = now;
    position = reducedMotion || Math.abs(goal - position) < 0.02 ? goal : position + (goal - position) * (1 - Math.exp(-dt * 11));
    draw();
    const here = wrap(position);
    const way = Math.sign(goal - position);
    for (const frame of new Set([here, wrap(here + (way || 1)), wrap(here + (way || -1) * (way ? 2 : 1))])) void sharpen(frame);
    if (position !== goal) wake();
  }

  function wake() {
    if (!shown || destroyed || request) return;
    last = performance.now();
    request = requestAnimationFrame(step);
  }

  const on = <K extends keyof HTMLElementEventMap>(type: K, handler: (event: HTMLElementEventMap[K]) => void, passive = true) =>
    canvas.addEventListener(type, handler, { signal: events.signal, passive });
  /** Once across the picture is half a turn. */
  const perPixel = () => frames / 2 / Math.max(canvas.clientWidth, 1);
  on('pointerdown', (event) => {
    if (grip || (event.pointerType === 'mouse' && event.button)) return;
    canvas.setPointerCapture(event.pointerId);
    grip = { id: event.pointerId, x: event.clientX, from: goal, pace: 0, at: event.timeStamp };
  });
  on('pointermove', (event) => {
    if (grip?.id !== event.pointerId) return;
    const next = grip.from - (event.clientX - grip.x) * perPixel();
    grip.pace = grip.pace * 0.6 + ((next - goal) / Math.max(event.timeStamp - grip.at, 1)) * 0.4;
    grip.at = event.timeStamp;
    goal = next;
    wake();
  });
  const drop = (event: PointerEvent) => {
    if (grip?.id !== event.pointerId) return;
    if (!reducedMotion && event.timeStamp - grip.at < 60) goal += Math.max(-24, Math.min(24, grip.pace * 260));
    goal = Math.round(goal);
    grip = null;
    wake();
  };
  on('pointerup', drop);
  on('pointercancel', drop);
  on('wheel', (event) => {
    const amount = Math.abs(event.deltaX) > Math.abs(event.deltaY) ? event.deltaX : event.deltaY;
    event.preventDefault();
    goal = Math.round(goal + Math.max(-6, Math.min(6, amount * 0.05)) || goal + Math.sign(amount));
    wake();
  }, false);
  const size = new ResizeObserver(wake);
  size.observe(canvas);

  return {
    show(is) {
      shown = is;
      if (is) {
        if (!started) void load();
        wake();
      } else {
        for (const picture of sharp.values()) picture.close();
        sharp.clear();
      }
    },
    turnBy(share) {
      goal = Math.round(goal + share * frames);
      wake();
    },
    destroy() {
      destroyed = true;
      events.abort();
      size.disconnect();
      cancelAnimationFrame(request);
      for (const picture of [...sharp.values(), ...soft.values()]) picture.close();
      sharp.clear();
      soft.clear();
    },
  };
}
