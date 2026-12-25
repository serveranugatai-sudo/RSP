import { contains, project, type Camera, type Point } from './camera';
import places from './places.json';

/** The outer edge round a set of points. */
function hull(points: Point[]) {
  const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const half = (list: Point[]) => {
    const edge: Point[] = [];
    for (const p of list) {
      while (edge.length > 1) {
        const [a, b] = edge.slice(-2);
        if ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) > 0) break;
        edge.pop();
      }
      edge.push(p);
    }
    return edge.slice(0, -1);
  };
  return [...half(sorted), ...half(sorted.reverse())];
}

const middles = Object.entries(places).map(([id, { outline, height }]) => ({
  id,
  outline,
  height,
  middle: [0, 1].map((i) => outline.reduce((sum, p) => sum + p[i], 0) / outline.length),
}));

/** Clickable outlines on an aerial view, furthest first so nearer buildings sit on top. */
export const outlinesFrom = (camera: Camera) =>
  middles
    .map(({ id, outline, height, middle }) => ({
      id,
      points: hull(outline.flatMap(([x, y]) => [project(camera, [x, y, 0]), project(camera, [x, y, height])])),
      tag: project(camera, [middle[0], middle[1], height + 5]),
      distance: Math.hypot(middle[0] - camera.eye[0], middle[1] - camera.eye[1]),
    }))
    .sort((a, b) => b.distance - a.distance);

export const placeAt = (camera: Camera, x: number, y: number) =>
  outlinesFrom(camera).findLast(({ points }) => contains(points, x, y))?.id ?? null;
