"""Writes public/views/shape.bin.gz: a light copy of the scene's shapes, without colours.

The website bends the finished pictures over these shapes to show the angles between them.
Called by scene.py (WHAT = shape). Layout: header length (uint32), JSON header, then the arrays
the header names, all int16 in units of header["unit"] metres except the uint32 "faces".
"""
import gzip
import json
import math
import struct

import numpy as np

# Too thin, too small or too flat against a wall to matter for bending.
SKIPPED = ("house windows", "house lights", "far rails", "part 1f1712", "bike", "gate iron",
           "lane iron", "lane yellow", "gate bulb", "club groove", "club jaali", "fine", "gate E rails", "gate E frame", "garden stepping", "far lit", "far dark", "land", "field")
LIMIT = 1950  # metres; int16 at 6 cm reaches this far
UNIT = 0.06


def write(path, scene, depsgraph, plants, view_sets):
    """view_sets: one set per picture of the names of objects hidden in it."""
    masks, order = {}, []

    def group(obj):
        mask = tuple(obj.name in hidden for hidden in view_sets)
        if mask not in masks:
            masks[mask] = len(order)
            order.append(mask)
        return masks[mask]

    points, faces, blobs, count = [], [], [], 0
    shapes = {}
    for obj in scene.objects:
        if obj.type != "MESH" or obj.name.startswith(SKIPPED) or all(obj.name in h for h in view_sets):
            continue
        world = np.array(obj.matrix_world)
        if obj.data.name in plants:
            if obj.data.name not in shapes:
                v = np.empty(len(obj.data.vertices) * 3, np.float32)
                obj.data.vertices.foreach_get("co", v)
                v = v.reshape(-1, 3)
                shapes[obj.data.name] = (v.mean(0), v.std(0) * 1.75)
            middle, size = shapes[obj.data.name]
            at = world[:3, :3] @ middle + world[:3, 3]
            scale = np.linalg.norm(world[:3, 0])
            if np.abs(at).max() < LIMIT:
                blobs.append([*(at / UNIT), size[:2].mean() * scale / UNIT, size[2] * scale / UNIT, group(obj)])
            continue
        mesh = obj.evaluated_get(depsgraph).to_mesh()
        mesh.calc_loop_triangles()
        v = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", v)
        f = np.empty(len(mesh.loop_triangles) * 3, np.int32)
        mesh.loop_triangles.foreach_get("vertices", f)
        v = v.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
        f = f.reshape(-1, 3)
        f = f[(np.abs(v[f]).max((1, 2)) < LIMIT)]
        if not len(f):
            continue
        whole, back = np.unique(np.round(v / UNIT).astype(np.int32), axis=0, return_inverse=True)
        f = back.reshape(-1)[f]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        used, f = np.unique(f, return_inverse=True)
        whole = whole[used]
        points.append(np.column_stack([whole, np.full(len(whole), group(obj))]))
        faces.append(f.reshape(-1, 3) + count)
        count += len(whole)
    arrays = {
        "faces": np.concatenate(faces).astype("<u4"),
        "points": np.concatenate(points).astype("<i2"),
        "blobs": np.array(blobs).round().astype("<i2"),
    }
    header = {"unit": UNIT, "views": len(view_sets), "hidden": ["".join("01"[x] for x in m) for m in order],
              "arrays": {k: int(a.size) for k, a in arrays.items()}}
    text = json.dumps(header).encode()
    text += b" " * (-(len(text)) % 4)
    with gzip.open(path, "wb") as file:
        file.write(struct.pack("<I", len(text)) + text + b"".join(a.tobytes() for a in arrays.values()))
    print("shape", {k: a.shape for k, a in arrays.items()}, "groups", len(order))
