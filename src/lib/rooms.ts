import { flat } from './flat';

/**
 * Standing in a room and looking all round. Each room is one picture that wraps round the viewer;
 * walking through a door leans towards it, then melts into the next room's picture facing the same way.
 */
export const roomUrl = (small: boolean, id: string) => `/flat/${flat.id}/${small ? 'small' : 'large'}/${id}.webp`;

export interface View {
  heading: number;
  pitch: number;
  /** Half the picture's height at one metre away, and its width over its height. */
  reach: number;
  aspect: number;
}
export interface Rooms {
  /** Steps into a room; false if its picture cannot be shown or another step came first. */
  enter(id: string, heading: number, through?: number, tilt?: number): Promise<boolean>;
  /** Melts into another picture of the same spot, such as the same place by night. */
  swap(id: string): Promise<boolean>;
  /** Fetches rooms someone may walk into next. */
  prepare(ids: string[]): void;
  show(on: boolean): void;
  turnBy(angle: number): void;
  /** Turns gently to a heading, unless the viewer takes over. */
  face(heading: number): void;
  destroy(): void;
}

const VERTEX = `#version 300 es
out vec2 at;
void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0; at = p; gl_Position = vec4(p, 0, 1); }`;
const FRAGMENT = `#version 300 es
precision highp float;
in vec2 at; out vec4 color;
uniform sampler2D now, next;
uniform vec4 view; // heading, pitch, reach, aspect
uniform float share, lean, drift;
const float PI = 3.14159265359;
vec3 look(sampler2D room, float reach) {
  vec3 ray = vec3(at.x * reach * view.w, at.y * reach, 1.0);
  float c = cos(view.y), s = sin(view.y);
  ray = vec3(ray.x, ray.y * c + ray.z * s, ray.z * c - ray.y * s);
  float lon = view.x + atan(ray.x, ray.z);
  float lat = atan(ray.y, length(ray.xz));
  return texture(room, vec2(0.5 + lon / (2.0 * PI), 0.5 - lat / PI)).rgb;
}
void main() {
  vec3 a = look(now, view.z * (1.0 - 0.34 * lean));
  color = vec4(share > 0.0 ? mix(a, look(next, view.z * (1.0 + drift * (1.0 - share))), share) : a, 1);
}`;
/** Rooms kept on the graphics card: the one on show, the next and the last. */
const KEPT = 3;
const LIMIT = 1.15; // radians up or down
const ease = (t: number) => t * t * (3 - 2 * t);
const near = (angle: number, to: number) => angle + Math.round((to - angle) / (2 * Math.PI)) * 2 * Math.PI;

export function createRooms(options: { canvas: HTMLCanvasElement; url?(small: boolean, id: string): string; small: boolean; reducedMotion: boolean; onMove(view: View): void }): Rooms {
  const { canvas, small, reducedMotion, url = roomUrl } = options;
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'low-power' })!;
  if (!gl) throw new Error('No WebGL');
  const events = new AbortController();
  const files = new Map<string, Promise<Blob | null>>();
  const textures = new Map<string, WebGLTexture>();
  let program: WebGLProgram;
  let spots: Record<'now' | 'next' | 'view' | 'share' | 'lean' | 'drift', WebGLUniformLocation | null>;

  function setUp() {
    program = gl.createProgram();
    for (const [kind, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]] as const) {
      const shader = gl.createShader(kind)!;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(program) ?? 'Shader');
    gl.useProgram(program);
    const spot = (name: string) => gl.getUniformLocation(program, name);
    spots = { now: spot('now'), next: spot('next'), view: spot('view'), share: spot('share'), lean: spot('lean'), drift: spot('drift') };
    gl.uniform1i(spots.now, 0);
    gl.uniform1i(spots.next, 1);
  }
  setUp();

  let destroyed = false;
  let shown = false;
  let room: string | null = null;
  let walk: { to: string; from: number; heading: number; pitch: number; tilt: number; still: boolean; start: number; long: number; done(ok: boolean): void } | null = null;
  let trip = 0;
  let [heading, pitch, zoom] = [0, 0, 1];
  let goal = { heading: 0, pitch: 0, zoom: 1 };
  let gentle = false;
  let request = 0;
  let last = 0;
  const fingers = new Map<number, { x: number; y: number }>();
  let pace = { x: 0, y: 0, at: 0 };

  function file(id: string) {
    let found = files.get(id);
    if (!found) {
      found = fetch(url(small, id)).then((r) => (r.ok && r.headers.get('content-type')?.startsWith('image/') ? r.blob() : null), () => null);
      files.set(id, found);
      void found.then((blob) => blob || files.delete(id));
    }
    return found;
  }

  async function bring(id: string) {
    if (textures.has(id)) return true;
    const blob = await file(id);
    const picture = blob && !destroyed ? await createImageBitmap(blob).catch(() => null) : null;
    if (!picture) return false;
    if (destroyed || gl.isContextLost()) {
      picture.close();
      return false;
    }
    if (!textures.has(id)) {
      const texture = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, picture);
      for (const [key, value] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.REPEAT], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) {
        gl.texParameteri(gl.TEXTURE_2D, key, value);
      }
      textures.set(id, texture);
      for (const old of [...textures.keys()]) {
        if (textures.size <= KEPT) break;
        if (old === id || old === room || old === walk?.to) continue;
        gl.deleteTexture(textures.get(old)!);
        textures.delete(old);
      }
    }
    picture.close();
    return true;
  }

  /** About 90 degrees across, but never so tall that walls bend. */
  function lens() {
    const aspect = canvas.clientWidth / Math.max(canvas.clientHeight, 1);
    return { aspect, reach: Math.min(Math.max(1 / aspect, 0.55), 0.92) * zoom };
  }

  function draw() {
    const now = room && textures.get(room);
    if (!now || !canvas.clientWidth) return;
    const ratio = Math.min(devicePixelRatio || 1, 2);
    const [w, h] = [Math.round(canvas.clientWidth * ratio), Math.round(canvas.clientHeight * ratio)];
    if (canvas.width !== w || canvas.height !== h) [canvas.width, canvas.height] = [w, h];
    gl.viewport(0, 0, w, h);
    const { aspect, reach } = lens();
    const t = walk ? Math.min((last - walk.start) / walk.long, 1) : 0;
    const share = walk ? ease(walk.still ? t : Math.min(Math.max((t - 0.4) / 0.6, 0), 1)) : 0;
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, (walk && textures.get(walk.to)) || now);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, now);
    gl.uniform4f(spots.view, heading, pitch, reach, aspect);
    gl.uniform1f(spots.share, share);
    gl.uniform1f(spots.lean, walk && !walk.still ? ease(Math.min(t / 0.9, 1)) : 0);
    gl.uniform1f(spots.drift, walk?.still ? 0 : 0.22);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    options.onMove({ heading, pitch, reach, aspect });
  }

  function step(now: number) {
    request = 0;
    const dt = Math.min((now - last) / 1000, 0.1);
    last = now;
    if (walk) {
      const t = Math.min((now - walk.start) / walk.long, 1);
      const turn = ease(Math.min(t / 0.6, 1));
      heading = walk.from + (walk.heading - walk.from) * turn;
      pitch = walk.pitch + (walk.tilt - walk.pitch) * turn;
      if (t === 1) {
        room = walk.to;
        goal = { heading, pitch, zoom };
        const { done } = walk;
        walk = null;
        done(true);
      }
    } else {
      const k = reducedMotion ? 1 : 1 - Math.exp(-dt * (gentle ? 2.6 : 12));
      heading += (goal.heading - heading) * k;
      pitch += (goal.pitch - pitch) * k;
      zoom += (goal.zoom - zoom) * k;
    }
    draw();
    if (walk || Math.abs(goal.heading - heading) + Math.abs(goal.pitch - pitch) + Math.abs(goal.zoom - zoom) > 0.0004) wake();
  }

  function wake() {
    if (!shown || destroyed || request) return;
    if (!walk) last = performance.now();
    request = requestAnimationFrame(step);
  }

  const on = <K extends keyof HTMLElementEventMap>(type: K, handler: (event: HTMLElementEventMap[K]) => void, passive = true) =>
    canvas.addEventListener(type, handler, { signal: events.signal, passive });
  const clamp = (value: number, limit: number) => Math.max(-limit, Math.min(limit, value));
  const setZoom = (to: number) => (goal.zoom = Math.max(0.45, Math.min(1.15, to)));
  /** The room follows the finger. */
  const perPixel = () => (2 * lens().reach) / Math.max(canvas.clientHeight, 1);
  on('pointerdown', (event) => {
    if (event.pointerType === 'mouse' && event.button) return;
    canvas.setPointerCapture(event.pointerId);
    if (gentle) goal = { heading, pitch, zoom };
    gentle = false;
    fingers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    pace = { x: 0, y: 0, at: event.timeStamp };
  });
  on('pointermove', (event) => {
    const finger = fingers.get(event.pointerId);
    if (!finger || walk) return;
    const other = [...fingers].find(([id]) => id !== event.pointerId)?.[1];
    if (other) {
      const before = Math.hypot(finger.x - other.x, finger.y - other.y);
      setZoom((goal.zoom * before) / Math.max(Math.hypot(event.clientX - other.x, event.clientY - other.y), 1));
    } else {
      const [x, y] = [-(event.clientX - finger.x) * perPixel(), (event.clientY - finger.y) * perPixel()];
      goal.heading += x;
      goal.pitch = clamp(goal.pitch + y, LIMIT);
      const time = Math.max(event.timeStamp - pace.at, 1);
      pace = { x: pace.x * 0.6 + (x / time) * 0.4, y: pace.y * 0.6 + (y / time) * 0.4, at: event.timeStamp };
    }
    fingers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    wake();
  });
  const drop = (event: PointerEvent) => {
    if (!fingers.delete(event.pointerId) || fingers.size || walk) return;
    if (!reducedMotion && event.timeStamp - pace.at < 60) {
      goal.heading += clamp(pace.x * 190, 0.9);
      goal.pitch = clamp(goal.pitch + clamp(pace.y * 120, 0.4), LIMIT);
    }
    wake();
  };
  on('pointerup', drop);
  on('pointercancel', drop);
  on('wheel', (event) => {
    event.preventDefault();
    if (event.ctrlKey || Math.abs(event.deltaY) >= Math.abs(event.deltaX)) setZoom(goal.zoom * Math.exp(clamp(event.deltaY, 120) * 0.0016));
    else goal.heading += event.deltaX * perPixel();
    wake();
  }, false);
  canvas.addEventListener('webglcontextlost', (event) => {
    event.preventDefault();
    textures.clear();
  }, { signal: events.signal });
  canvas.addEventListener('webglcontextrestored', () => {
    setUp();
    const back = room;
    if (back) void bring(back).then(wake);
  }, { signal: events.signal });
  const size = new ResizeObserver(wake);
  size.observe(canvas);

  async function go(id: string, facing: number, through?: number, tilt = 0, still = false) {
    const mine = ++trip;
    gentle = false;
    if (walk) {
      // Another step before this one ended: finish it at once.
      room = walk.to;
      const { done } = walk;
      walk = null;
      done(false);
    }
    const ok = await bring(id);
    if (!ok || mine !== trip || destroyed) return false;
    if (still) [facing, through, tilt] = [heading, heading, pitch];
    if (through === undefined || reducedMotion || !room || room === id || !shown) {
      room = id;
      [heading, pitch, zoom] = [facing, tilt, still ? zoom : 1];
      goal = { heading, pitch, zoom };
      last = performance.now();
      draw();
      return true;
    }
    const target = near(through, heading);
    goal.zoom = zoom;
    return new Promise<boolean>((done) => {
      last = performance.now();
      walk = { to: id, from: heading, heading: target, pitch, tilt, still, start: last, long: still ? 700 : 800 + Math.abs(target - heading) * 220, done };
      wake();
    });
  }

  return {
    enter: (id, facing, through, tilt) => go(id, facing, through, tilt),
    swap: (id) => go(id, heading, heading, pitch, true),
    prepare: (ids) => ids.forEach((id) => void file(id)),
    show(is) {
      shown = is;
      if (is) wake();
    },
    face(to) {
      gentle = true;
      goal.heading = near(to, heading);
      wake();
    },
    turnBy(angle) {
      gentle = false;
      goal.heading += angle;
      wake();
    },
    destroy() {
      destroyed = true;
      events.abort();
      size.disconnect();
      cancelAnimationFrame(request);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    },
  };
}
