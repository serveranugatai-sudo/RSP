import { WIDTH, HEIGHT, type Camera, type Point } from './camera';

/**
 * Draws a view from any angle by bending the two nearest finished pictures over the real
 * shapes of the site (public/views/shape.bin.gz, written by render/shape.py). Each picture
 * only colours what its own camera could see, so nothing appears twice.
 */
export interface Source {
  /** Sharp pictures come and go; a soft, small copy of every angle stays. */
  sharp: boolean;
  camera: Camera;
  /** Which column of the shape file's hidden list belongs to this picture. */
  row: number;
  color: WebGLTexture;
  depth: WebGLTexture;
}

export interface Mark {
  low: number;
  high: number;
  glow: number;
  dim: number;
  /** The rooms of every floor, lit, on black. */
  lit: Source | null;
}

/** One view at two times of day; share is how much of the second shows. */
export interface Pair {
  now: Source;
  next: Source;
}

interface Shape {
  unit: number;
  hidden: string[];
  views: number;
  faces: Uint32Array;
  points: Int16Array;
  blobs: Int16Array;
}

const shapes = new Map<string, Promise<Shape>>();
/** Views rendered at different times need the shapes the site had then, so a scene may have a file of its own. */
export function loadShape(name: string) {
  const known = shapes.get(name);
  if (known) return known;
  const shape = (async (): Promise<Shape> => {
    const response = await fetch(`/views/${name}.bin.gz`);
    if (!response.ok || !response.body) throw new Error('Shapes are missing');
    let bytes = await response.arrayBuffer();
    // Some servers unpack .gz files on the way, so look before unpacking.
    if (new DataView(bytes).getUint16(0) === 0x1f8b) {
      bytes = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    }
    const length = new DataView(bytes).getUint32(0, true);
    const header = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 4, length)));
    const { faces, points, blobs } = header.arrays;
    let at = 4 + length;
    return {
      ...header,
      faces: new Uint32Array(bytes, at, faces),
      points: new Int16Array(bytes, (at += faces * 4), points),
      blobs: new Int16Array(bytes, (at += points * 2), blobs),
    };
  })();
  shapes.set(name, shape);
  shape.catch(() => shapes.delete(name));
  return shape;
}

const [NEAR, FAR] = [5, 60000];
const DEPTH_WIDTH = { sharp: 1024, soft: 512 };

const VERTEX = `#version 300 es
precision highp float;
precision highp sampler2D;
layout(location=0) in vec4 a; // point and hidden-list row
layout(location=1) in vec3 middle; // plants: place, size, row
layout(location=2) in vec3 size;
uniform int kind; // 0 sky, 1 ground, 2 buildings, 3 plants
uniform float unit;
uniform vec3 eye, right, up, forward;
uniform vec4 frame; // clip = side * frame.xy / depth + frame.zw
uniform sampler2D hidden;
uniform ivec2 rows;
out vec3 world;
flat out float loose; // plants and ground overlap softly, walls do not
void main() {
  loose = kind == 1 || kind == 3 ? 4.0 : 0.0;
  if (kind == 0) {
    vec2 side = (a.xy - frame.zw) / frame.xy;
    world = eye + (forward + right * side.x + up * side.y) * 50000.0;
    gl_Position = vec4(a.xy, 0.99999, 1);
    return;
  }
  float row = a.w;
  if (kind == 1) world = vec3(a.xy * 40000.0, 0);
  else if (kind == 2) world = a.xyz * unit;
  else {
    world = (middle + a.xyz * size.xxy) * unit;
    row = size.z;
  }
  if (kind > 1 && texelFetch(hidden, ivec2(int(row), rows.x), 0).r > 0.5 && texelFetch(hidden, ivec2(int(row), rows.y), 0).r > 0.5) {
    gl_Position = vec4(2, 2, 2, 1);
    return;
  }
  vec3 offset = world - eye;
  float depth = dot(offset, forward);
  gl_Position = vec4(dot(offset, right) * frame.x + depth * frame.z, dot(offset, up) * frame.y + depth * frame.w,
    depth * ${((FAR + NEAR) / (FAR - NEAR)).toFixed(9)} - ${((2 * FAR * NEAR) / (FAR - NEAR)).toFixed(6)}, depth);
}`;

const FRAGMENT = `#version 300 es
precision highp float;
precision highp sampler2D;
in vec3 world;
flat in float loose;
out vec4 color;
struct View { vec3 eye, right, up, forward; vec4 frame; };
uniform View views[3];
uniform sampler2D pictures[5]; // two views, the lit rooms, then the same two views later in the day
uniform sampler2D depths[2];
uniform vec2 texel[2];
uniform float share, lod, later;
uniform vec4 floorBand; // low, high, glow, dim
uniform vec2 tower[12]; // corners, in order
uniform int corners;
uniform float reach; // how far balconies stand out from the walls
uniform bool hasLit;

vec3 look(View v) {
  vec3 offset = world - v.eye;
  float depth = dot(offset, v.forward);
  vec2 side = vec2(dot(offset, v.right), dot(offset, v.up)) / depth * v.frame.xy + v.frame.zw;
  return vec3(side.x * 0.5 + 0.5, 0.5 - side.y * 0.5, depth);
}
/** On the building or its balconies. The outline may have inner corners. */
bool onTower(vec2 at) {
  bool inside = false;
  for (int i = 0; i < corners; i++) {
    vec2 a = tower[i], b = tower[(i + 1) % corners], way = b - a, off = at - a;
    if (length(off - way * clamp(dot(off, way) / dot(way, way), 0.0, 1.0)) < reach) return true;
    if ((a.y > at.y) != (b.y > at.y) && at.x < way.x * off.y / way.y + a.x) inside = !inside;
  }
  return inside;
}
float metres(float d) { return ${(2 * FAR * NEAR).toFixed(1)} / (${(FAR + NEAR).toFixed(1)} - (d * 2.0 - 1.0) * ${(FAR - NEAR).toFixed(1)}); }
/** How much a picture knows about this spot: little if something stood in front of it there. */
float known(sampler2D depths, vec2 texel, vec3 at) {
  if (at.z < 1.0) return 0.0;
  vec2 edge = smoothstep(vec2(0), vec2(0.015), min(at.xy, 1.0 - at.xy));
  vec2 uv = vec2(at.x, 1.0 - at.y);
  float nearest = min(
    min(texture(depths, uv + texel * vec2(1, 0.4)).r, texture(depths, uv - texel * vec2(1, 0.4)).r),
    min(texture(depths, uv + texel * vec2(-0.4, 1)).r, texture(depths, uv - texel * vec2(-0.4, 1)).r));
  // The shapes are open at the windows, so sky and far town count only where no near building stands beside them.
  if (at.z > 500.0) for (int i = 0; i < 5; i++) {
    float turn = float(i) * 2.4, reach = 0.006 + 0.004 * float(i);
    float beside = texture(depths, uv + vec2(cos(turn), 1.4 * sin(turn)) * reach).r;
    if (metres(beside) < 300.0) nearest = min(nearest, beside);
  }
  // Past 800 m everything counts as equally far; depths are too coarse out there.
  float away = min(at.z, 800.0);
  float behind = away - metres(nearest);
  float slack = 0.5 + loose + away * away * 0.00006;
  return 0.001 + edge.x * edge.y * (1.0 - smoothstep(slack, slack * 2.0, behind));
}
/** Where something hid the sky or the far town, the nearest open piece beside it: at one height it looks much the same. */
void clear(sampler2D depths, vec2 texel, inout vec3 at, inout float knows) {
  if (at.z < 500.0) return;
  for (int i = 2; i < 40; i++) {
    vec3 beside = vec3(at.x + float(i / 2) * (i % 2 == 0 ? 0.025 : -0.025), clamp(at.y, 0.02, 0.98), at.z);
    if (beside.x < 0.02 || beside.x > 0.98) continue;
    float there = known(depths, texel, beside);
    if (there > 0.4) {
      at = beside;
      knows = there * 0.9;
      return;
    }
  }
}
void main() {
  vec3 a = look(views[0]), b = look(views[1]);
  float ka = known(depths[0], texel[0], a), kb = known(depths[1], texel[1], b);
  if (max(ka, kb) < 0.5) {
    clear(depths[0], texel[0], a, ka);
    clear(depths[1], texel[1], b, kb);
  }
  float wa = (1.0 - share) * ka, wb = share * kb;
  vec3 ca = textureLod(pictures[0], a.xy, lod).rgb, cb = textureLod(pictures[1], b.xy, lod).rgb;
  if (later > 0.0) {
    ca = mix(ca, textureLod(pictures[3], a.xy, lod).rgb, later);
    cb = mix(cb, textureLod(pictures[4], b.xy, lod).rgb, later);
  }
  vec3 c = (ca * wa + cb * wb) / max(wa + wb, 1e-6);
  if (floorBand.z > 0.0 || floorBand.w > 0.0) {
    bool on = onTower(world.xy) && world.z > floorBand.x && world.z < floorBand.y;
    if (on) {
      if (hasLit) c = 1.0 - (1.0 - c) * (1.0 - textureLod(pictures[2], look(views[2]).xy, lod).rgb * floorBand.z);
      c = mix(c, vec3(1, 0.77, 0.38), floorBand.z * (hasLit ? 0.12 : 0.26));
      float line = min(world.z - floorBand.x, floorBand.y - world.z) / max(fwidth(world.z), 1e-4);
      c = mix(c, vec3(1, 0.8, 0.42), floorBand.z * 0.9 * (1.0 - smoothstep(1.0, 2.0, line)));
    } else c = mix(c, vec3(0.03, 0.055, 0.12), 0.3 * floorBand.w);
  }
  color = vec4(c, 1);
}`;

/** A rounded blob for plants. */
function ball() {
  const t = (1 + Math.sqrt(5)) / 2;
  const n = Math.hypot(1, t);
  const corners = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]];
  const faces = [0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8, 3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1];
  return new Float32Array(faces.flatMap((i) => [...corners[i].map((v) => v / n), 0]));
}

export type Bender = ReturnType<typeof createBender>;

/** crop: the part of the full-size picture, from its middle, that the picture files cover. */
export function createBender(canvas: HTMLCanvasElement, shape: Shape, cropWidth: number, body: { corners: Point[]; reach: number } | null) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' })!;
  if (!gl) throw new Error('WebGL 2 is not supported');

  function build(fragment: string) {
    const program = gl.createProgram();
    for (const [type, code] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, fragment]] as const) {
      const shader = gl.createShader(type)!;
      gl.shaderSource(shader, code);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      throw new Error(gl.getAttachedShaders(program)!.map((s) => gl.getShaderInfoLog(s)).join('\n') || 'Shader failed');
    }
    const places = new Map<string, WebGLUniformLocation | null>();
    return {
      program,
      at(name: string) {
        if (!places.has(name)) places.set(name, gl.getUniformLocation(program, name));
        return places.get(name)!;
      },
    };
  }
  type Program = ReturnType<typeof build>;
  const main = build(FRAGMENT);
  const shadow = build('#version 300 es\nvoid main() {}');

  const fill = (data: AllowSharedBufferSource, target: number = gl.ARRAY_BUFFER) => {
    gl.bindBuffer(target, gl.createBuffer());
    gl.bufferData(target, data, gl.STATIC_DRAW);
  };
  const vertexArray = (set: () => void) => {
    const array = gl.createVertexArray();
    gl.bindVertexArray(array);
    set();
    gl.bindVertexArray(null);
    return array;
  };
  const attribute = (index: number, count: number, type: number, stride = 0, offset = 0, divisor = 0) => {
    gl.enableVertexAttribArray(index);
    gl.vertexAttribPointer(index, count, type, false, stride, offset);
    gl.vertexAttribDivisor(index, divisor);
  };
  const flat = vertexArray(() => {
    fill(new Float32Array([-1, -1, 0, 0, 1, -1, 0, 0, -1, 1, 0, 0, 1, 1, 0, 0]));
    attribute(0, 4, gl.FLOAT);
  });
  const buildings = vertexArray(() => {
    fill(shape.points);
    attribute(0, 4, gl.SHORT);
    fill(shape.faces, gl.ELEMENT_ARRAY_BUFFER);
  });
  const round = ball();
  const plants = vertexArray(() => {
    fill(round);
    attribute(0, 4, gl.FLOAT);
    fill(shape.blobs);
    attribute(1, 3, gl.SHORT, 12, 0, 1);
    attribute(2, 3, gl.SHORT, 12, 6, 1);
  });

  const texture = (filter: number, small = filter) => {
    const made = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, made);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, small);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return made;
  };
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  const hidden = texture(gl.NEAREST);
  const count = shape.hidden.length;
  const table = new Uint8Array(count * shape.views);
  shape.hidden.forEach((mask, i) => {
    for (let view = 0; view < shape.views; view++) table[view * count + i] = mask[view] === '1' ? 255 : 0;
  });
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, count, shape.views, 0, gl.RED, gl.UNSIGNED_BYTE, table);
  const framebuffer = gl.createFramebuffer();
  const depthHeight = (width: number) => Math.round((width * HEIGHT) / cropWidth);
  /** Emptied sources, reused because making new textures causes hitches. */
  const spare: { sharp: boolean; color: WebGLTexture; depth: WebGLTexture }[] = [];
  gl.enable(gl.DEPTH_TEST);
  gl.depthFunc(gl.LEQUAL);

  const pictureFrame = (camera: Camera) => [
    (2 * WIDTH * camera.lens) / cropWidth, (2 * WIDTH * camera.lens) / HEIGHT, 0, (2 * WIDTH * camera.shift) / HEIGHT,
  ] as const;

  function shapes(program: Program, camera: Camera, frame: readonly number[], rows: [number, number], sky: boolean) {
    gl.useProgram(program.program);
    gl.uniform1f(program.at('unit'), shape.unit);
    for (const axis of ['eye', 'right', 'up', 'forward'] as const) gl.uniform3fv(program.at(axis), camera[axis]);
    gl.uniform4fv(program.at('frame'), frame);
    gl.uniform2i(program.at('rows'), ...rows);
    gl.uniform1i(program.at('hidden'), 7);
    gl.activeTexture(gl.TEXTURE7);
    gl.bindTexture(gl.TEXTURE_2D, hidden);
    const kind = (n: number) => gl.uniform1i(program.at('kind'), n);
    kind(2);
    gl.bindVertexArray(buildings);
    gl.drawElements(gl.TRIANGLES, shape.faces.length, gl.UNSIGNED_INT, 0);
    kind(3);
    gl.bindVertexArray(plants);
    gl.drawArraysInstanced(gl.TRIANGLES, 0, round.length / 4, shape.blobs.length / 6);
    gl.bindVertexArray(flat);
    kind(1);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    if (sky) {
      kind(0);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    gl.bindVertexArray(null);
  }

  return {
    /** Sends a picture to the graphics card and notes how far away everything in it is. */
    source(picture: ImageBitmap, camera: Camera, row: number, sharp: boolean): Source {
      const width = DEPTH_WIDTH[sharp ? 'sharp' : 'soft'];
      const height = depthHeight(width);
      const at = spare.findIndex((old) => old.sharp === sharp);
      let { color, depth }: { color?: WebGLTexture; depth?: WebGLTexture } = at < 0 ? {} : spare.splice(at, 1)[0];
      gl.activeTexture(gl.TEXTURE0);
      if (!color || !depth) {
        color = texture(gl.LINEAR, gl.LINEAR_MIPMAP_LINEAR);
        gl.texStorage2D(gl.TEXTURE_2D, sharp ? 3 : 1, gl.RGBA8, picture.width, picture.height);
        depth = texture(gl.NEAREST);
        gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, width, height);
      }
      gl.bindTexture(gl.TEXTURE_2D, color);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, picture);
      if (sharp) gl.generateMipmap(gl.TEXTURE_2D);
      gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth, 0);
      gl.viewport(0, 0, width, height);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      shapes(shadow, camera, pictureFrame(camera), [row, row], false);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return { sharp, camera, row, color, depth };
    },
    release(source: Source) {
      spare.push({ sharp: source.sharp, color: source.color, depth: source.depth });
    },
    /** scale: canvas pixels per full-size picture pixel. */
    draw(camera: Camera, first: Pair, second: Pair, share: number, later: number, scale: number, mark: Mark) {
      const [from, to] = [first.now, second.now];
      const { width, height } = canvas;
      gl.viewport(0, 0, width, height);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.useProgram(main.program);
      [from, to, mark.lit ?? from].forEach((source, i) => {
        gl.activeTexture(gl.TEXTURE0 + i);
        gl.bindTexture(gl.TEXTURE_2D, source.color);
        gl.uniform1i(main.at(`pictures[${i}]`), i);
        for (const axis of ['eye', 'right', 'up', 'forward'] as const) gl.uniform3fv(main.at(`views[${i}].${axis}`), source.camera[axis]);
        gl.uniform4fv(main.at(`views[${i}].frame`), pictureFrame(source.camera));
        if (i > 1) return;
        gl.activeTexture(gl.TEXTURE3 + i);
        gl.bindTexture(gl.TEXTURE_2D, source.depth);
        gl.uniform1i(main.at(`depths[${i}]`), 3 + i);
      });
      [first.next, second.next].forEach((source, i) => {
        gl.activeTexture(gl.TEXTURE5 + i);
        gl.bindTexture(gl.TEXTURE_2D, source.color);
        gl.uniform1i(main.at(`pictures[${3 + i}]`), 5 + i);
      });
      gl.uniform1f(main.at('later'), later);
      gl.uniform1f(main.at('share'), share);
      const texels = [from, to].flatMap(({ sharp }) => {
        const width = DEPTH_WIDTH[sharp ? 'sharp' : 'soft'];
        return [1 / width, 1 / depthHeight(width)];
      });
      gl.uniform2fv(main.at('texel'), texels);
      if (body) {
        gl.uniform2fv(main.at('tower'), body.corners.flat());
        gl.uniform1i(main.at('corners'), body.corners.length);
        gl.uniform1f(main.at('reach'), body.reach);
      }
      gl.uniform4f(main.at('floorBand'), mark.low, mark.high, mark.glow, mark.dim);
      gl.uniform1i(main.at('hasLit'), mark.lit ? 1 : 0);
      const w = 2 * WIDTH * scale;
      gl.activeTexture(gl.TEXTURE0);
      const wide = cropWidth < WIDTH ? 840 / cropWidth : 1; // picture file pixels per full-size pixel
      gl.uniform1f(main.at('lod'), Math.max(0, Math.log2(wide / scale) - 0.3));
      shapes(main, camera, [
        (w * camera.lens) / width, (w * camera.lens) / height, 0, (w * camera.shift) / height,
      ], [from.row, to.row], true);
    },
    destroy() {
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    },
  };
}
