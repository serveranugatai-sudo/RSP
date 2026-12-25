// Writes the Block F model and its surroundings to render/scene.json, for Blender.
// Run from the project folder: node render/export.mjs
import { writeFileSync } from 'node:fs';
import { InstancedMesh, Mesh, Points, Matrix4, Color } from 'three';
import { createServer } from 'vite';

// The model draws its textures on a canvas. Only the shapes matter here, so ignore the drawing.
const context = new Proxy({}, { get: () => () => ({ addColorStop() {} }), set: () => true });
globalThis.document = { createElement: () => ({ getContext: () => context }) };

const vite = await createServer({ configFile: false, appType: 'custom', server: { middlewareMode: true, ws: false }, logLevel: 'error' });
const { buildBuilding, seeded, ROOM_LIGHTS } = await vite.ssrLoadModule('/render/model/building.ts');
const { buildSite } = await vite.ssrLoadModule('/render/model/site.ts');
const { default: project } = await vite.ssrLoadModule('/src/lib/project.json');
await vite.close();
const building = buildBuilding(project.tower.floors, project.tower.name);
const site = buildSite(seeded(11), ROOM_LIGHTS);

const round = (n) => Math.round(n * 1e4) / 1e4;
const objects = [];
for (const [part, root] of [['building', building.group], ['site', site]]) {
  root.updateMatrixWorld(true);
  root.traverse((object) => {
    if (object instanceof Points || !(object instanceof Mesh)) return;
    const points = object.geometry.getAttribute('position');
    const geometry = {
      type: object.geometry.type,
      vertices: Array.from(points.array, round),
      faces: object.geometry.index ? Array.from(object.geometry.index.array) : null,
    };
    const base = {
      part,
      material: [object.material].flat()[0].type,
      color: [object.material].flat()[0].color.getHexString(),
      textured: Boolean([object.material].flat()[0].map),
      geometry,
      panes: object === building.glass,
    };
    const matrix = new Matrix4();
    const color = new Color();
    const instances = [];
    for (let i = 0; i < (object instanceof InstancedMesh ? object.count : 1); i++) {
      matrix.copy(object.matrixWorld);
      if (object instanceof InstancedMesh) {
        object.getMatrixAt(i, matrix);
        matrix.premultiply(object.matrixWorld);
        if (object.instanceColor) object.getColorAt(i, color);
      }
      const pane = base.panes ? building.panes[i] : null;
      instances.push({
        m: matrix.elements.map(round),
        c: object instanceof InstancedMesh && object.instanceColor ? color.getHexString() : null,
        ...(pane && { floor: pane.floor, glass: pane.glass, lit: pane.lit !== pane.dark }),
      });
    }
    objects.push({ ...base, instances });
  });
}
writeFileSync('render/scene.json', JSON.stringify({ top: building.top, signX: building.signX, lamps: building.group.children.filter((o) => o instanceof Points).flatMap((o) => Array.from(o.geometry.getAttribute('position').array, round)), objects }));
for (const o of objects) console.log(o.part, o.geometry.type, o.material, o.color, 'x' + o.instances.length, o.panes ? 'panes' : '');

// Footprints and heights, for the clickable outlines on the website's sky view.
const extruded = objects.filter((o) => o.geometry.type === 'ExtrudeGeometry');
const places = Object.fromEntries(extruded.map((o, i) => {
  const v = o.geometry.vertices;
  const points = new Map();
  let height = 0;
  for (let k = 0; k < v.length; k += 3) {
    const [x, y] = [v[k], v[k + 1]].map((n) => Math.round(n * 10) / 10);
    points.set(x + ',' + y, [x, y]);
    height = Math.max(height, v[k + 2]);
  }
  return ['ABCDE'[i], { height: Math.round(height + 2), outline: [...points.values()] }];
}));
places.F = { height: 44, outline: [[-24.5, -11.8], [24.5, -11.8], [24.5, 11.8], [-24.5, 11.8]] };
places.Club = { height: 16.5, outline: [[46.1, 11.0], [61.4, 6.5], [57.9, -5.4], [42.6, -0.9]] };
writeFileSync('src/lib/places.json', JSON.stringify(places) + '\n');
