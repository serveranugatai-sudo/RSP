"""Builds a realistic Block F from render/scene.json and renders the turn.

blender -b --python-exit-code 1 -P render/scene.py -- OUT_DIR WIDTH HEIGHT SAMPLES WHAT LOOK
LOOK is day, sunset, evening or night (see looks.py). WHAT is one of:
  all, or a list such as 0,9,18   views of the turn: NN.png, and NN-lit.png with every room
                                  lit, for highlighting a chosen floor
  stills, or stills:sky,A         the sky view and the view of each other block
  aerial, or aerial:0,9           the sky view from every side, sky-NN.png
  shape                           public/views/shape.bin.gz (see shape.py); renders nothing
  flight:A                        the camera's flight from the sky to a block, fly-A-NNN.png
Finished files are skipped, so a stopped run picks up where it left off.
"""
import json
import math
import os
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

out, width, height, samples, wanted, look = sys.argv[sys.argv.index("--") + 1 :][:6]
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import clubhouse
import gate3
import lane
import looks

data = json.load(open(os.path.join(here, "scene.json")))
turn_settings = json.load(open(os.path.join(here, "..", "src", "lib", "turn.json")))
views = json.load(open(os.path.join(here, "..", "src", "lib", "views.json")))
rng = random.Random(7)
rng_rooms = random.Random(3)
nrng = np.random.default_rng(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

TOP = data["top"]
WIDTH, DEPTH, STILT = 48.0, 22.0, 3.4
# The web model is y-up; Blender is z-up.
UP = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)


STARTED = time.time()


def progress(what):
    print(f"[{time.time() - STARTED:6.1f}s] {what}", flush=True)


def linear(hex_color):
    c = [int(hex_color[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


def place(x, y, z):
    return Vector((x, -z, y))


# ---------------------------------------------------------------- materials

progress("materials")

class Nodes:
    """Small helper that keeps node set-up readable."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.bsdf = next(n for n in self.tree.nodes if n.type == "BSDF_PRINCIPLED")
        self.output = next(n for n in self.tree.nodes if n.type == "OUTPUT_MATERIAL")

    def add(self, kind, **inputs):
        node = self.tree.nodes.new(kind)
        for key, value in inputs.items():
            name = key.replace("_", " ")
            if name in node.inputs:
                node.inputs[name].default_value = value
            else:
                setattr(node, key, value)
        return node

    def link(self, a, b):
        self.tree.links.new(a, b)

    def set(self, **inputs):
        for key, value in inputs.items():
            self.bsdf.inputs[key.replace("_", " ")].default_value = value
        return self

    def coords(self, scale=(1, 1, 1)):
        geometry = self.add("ShaderNodeNewGeometry")
        mapping = self.add("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = scale
        self.link(geometry.outputs["Position"], mapping.inputs["Vector"])
        return mapping.outputs["Vector"]

    def noise(self, scale, detail=6, stretch=(1, 1, 1)):
        node = self.add("ShaderNodeTexNoise", Scale=scale, Detail=detail)
        self.link(self.coords(stretch), node.inputs["Vector"])
        return node.outputs["Fac"] if "Fac" in node.outputs else node.outputs[0]

    def ramp(self, value, stops):
        node = self.add("ShaderNodeValToRGB")
        ramp = node.color_ramp
        while len(ramp.elements) < len(stops):
            ramp.elements.new(0.5)
        for element, (position, color) in zip(ramp.elements, stops):
            element.position = position
            element.color = (*color, 1)
        self.link(value, node.inputs[0])
        return node.outputs["Color"]

    def bump(self, value, strength, distance=0.02, round_edges=0.0):
        node = self.add("ShaderNodeBump", Strength=strength, Distance=distance)
        self.link(value, node.inputs["Height"])
        if round_edges:
            bevel = self.add("ShaderNodeBevel", Radius=round_edges)
            bevel.samples = 4
            self.link(bevel.outputs[0], node.inputs["Normal"])
        self.link(node.outputs[0], self.bsdf.inputs["Normal"])

    def haze(self, start=160, end=1100, color=(0.055, 0.075, 0.15), limit=0.92):
        """Fades distant things into evening haze, without a costly volume."""
        distance = self.add("ShaderNodeCameraData").outputs["View Distance"]
        fade = self.add("ShaderNodeMapRange")
        for name, value in (("From Min", start), ("From Max", end), ("To Max", limit)):
            fade.inputs[name].default_value = value
        self.link(distance, fade.inputs["Value"])
        air = self.add("ShaderNodeEmission", Color=(*color, 1), Strength=1.0)
        mix = self.add("ShaderNodeMixShader")
        surface = self.output.inputs["Surface"].links[0].from_socket
        self.link(fade.outputs[0], mix.inputs[0])
        self.link(surface, mix.inputs[1])
        self.link(air.outputs[0], mix.inputs[2])
        self.link(mix.outputs[0], self.output.inputs["Surface"])
        return self


def shade(color, factor):
    return tuple(min(1, c * factor) for c in color)


def plaster(name, hex_color, stains=0.25, edges=0.02):
    n = Nodes(name)
    color = linear(hex_color)
    # Vertical streaks from rain, under a blotchy tone.
    streaks = n.ramp(n.noise(0.9, 8, (1, 1, 0.07)), [(0.35, shade(color, 1 - stains)), (0.62, shade(color, 1.05))])
    blotch = n.ramp(n.noise(0.35, 5), [(0.3, (0.86, 0.86, 0.88)), (0.7, (1, 1, 1))])
    mix = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs[0].default_value = 1
    n.link(streaks, mix.inputs[6])
    n.link(blotch, mix.inputs[7])
    n.link(mix.outputs[2], n.bsdf.inputs["Base Color"])
    n.set(Roughness=0.85)
    n.bump(n.noise(22, 8), 0.35, 0.012, edges)
    return n


def plain(name, hex_color, roughness=0.7, metallic=0.0):
    return Nodes(name).set(Base_Color=(*linear(hex_color), 1), Roughness=roughness, Metallic=metallic)


def vertex_color(n):
    return n.add("ShaderNodeVertexColor", layer_name="col").outputs["Color"]


def dark_glass():
    n = Nodes("dark glass").set(Base_Color=(0.012, 0.016, 0.022, 1), Roughness=0.04, IOR=1.6)
    n.bump(n.noise(0.7, 2), 0.05, 0.05)
    return n


def curtained_glass():
    """Clear, reflective glass with pale curtains drawn part of the way behind it."""
    n = Nodes("curtained glass").set(Roughness=0.35)
    folds = n.ramp(n.noise(9, 2, (1, 1, 0.03)), [(0.35, (0.10, 0.09, 0.075)), (0.65, (0.30, 0.27, 0.22))])
    # Snapped to storeys, so each curtain hangs straight but no two floors match.
    storey = n.add("ShaderNodeVectorMath", operation="SNAP")
    storey.inputs[1].default_value = (0.02, 0.02, 3.1)
    shifted = n.add("ShaderNodeVectorMath", operation="SUBTRACT")
    shifted.inputs[1].default_value = (0, 0, STILT)
    n.link(n.coords(), shifted.inputs[0])
    n.link(shifted.outputs[0], storey.inputs[0])
    spread = n.add("ShaderNodeTexNoise", Scale=0.6, Detail=0)
    n.link(storey.outputs[0], spread.inputs["Vector"])
    drawn = n.ramp(spread.outputs[0], [(0.50, (0.02, 0.025, 0.032)), (0.52, (1, 1, 1))])
    mix = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs[0].default_value = 1
    n.link(folds, mix.inputs[6])
    n.link(drawn, mix.inputs[7])
    n.link(mix.outputs[2], n.bsdf.inputs["Base Color"])
    n.set(Coat_Weight=1.0, Coat_Roughness=0.015, Coat_IOR=1.9)
    return n


def lit_room(name, strength, folds):
    """A room behind curtains: soft folds, brighter near the ceiling light."""
    n = Nodes(name).set(Base_Color=(0.02, 0.02, 0.02, 1), Roughness=0.08)
    pattern = n.ramp(n.noise(7 if folds else 1.5, 3, (1, 1, 0.05 if folds else 1)), [(0.3, (0.38,) * 3), (0.7, (1, 1, 1))])
    mix = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs[0].default_value = 1
    n.link(vertex_color(n), mix.inputs[6])
    n.link(pattern, mix.inputs[7])
    n.link(mix.outputs[2], n.bsdf.inputs["Emission Color"])
    n.set(Emission_Strength=strength)
    return n


def paving():
    n = Nodes("paving")
    brick = n.add("ShaderNodeTexBrick", Scale=1.0, Mortar_Size=0.012, Brick_Width=0.42, Row_Height=0.2)
    brick.inputs["Color1"].default_value = (0.17, 0.175, 0.19, 1)
    brick.inputs["Color2"].default_value = (0.24, 0.24, 0.25, 1)
    brick.inputs["Mortar"].default_value = (0.06, 0.06, 0.065, 1)
    n.link(n.coords(), brick.inputs["Vector"])
    checker = n.add("ShaderNodeTexVoronoi", Scale=0.32, distance="CHEBYCHEV")
    n.link(n.coords(), checker.inputs["Vector"])
    patches = n.ramp(checker.outputs["Distance"], [(0.30, (1.35, 0.78, 0.62)), (0.31, (1, 1, 1))])
    mix = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs[0].default_value = 0.8
    n.link(brick.outputs["Color"], mix.inputs[6])
    n.link(patches, mix.inputs[7])
    n.link(mix.outputs[2], n.bsdf.inputs["Base Color"])
    damp = n.ramp(n.noise(0.18, 6), [(0.35, (0.28,) * 3), (0.65, (0.75,) * 3)])
    n.link(damp, n.bsdf.inputs["Roughness"])
    n.bump(brick.outputs["Color"], 0.4, 0.02)
    return n


def tiles(name, hex_color):
    n = Nodes(name)
    color = linear(hex_color)
    brick = n.add("ShaderNodeTexBrick", Scale=1.0, Mortar_Size=0.015, Brick_Width=0.6, Row_Height=0.6)
    brick.offset = 0
    brick.inputs["Color1"].default_value = (*shade(color, 0.85), 1)
    brick.inputs["Color2"].default_value = (*color, 1)
    brick.inputs["Mortar"].default_value = (*shade(color, 0.35), 1)
    n.link(n.coords(), brick.inputs["Vector"])
    n.link(brick.outputs["Color"], n.bsdf.inputs["Base Color"])
    return n.set(Roughness=0.5)


def grass(name, dark, light, scale=1.2):
    n = Nodes(name)
    n.link(n.ramp(n.noise(scale, 10), [(0.35, dark), (0.65, light)]), n.bsdf.inputs["Base Color"])
    n.set(Roughness=0.95)
    n.bump(n.noise(14, 6), 1.0, 0.12)
    return n


def leaves(name, dark, light):
    n = Nodes(name)
    info = n.add("ShaderNodeObjectInfo").outputs["Random"]
    tone = n.ramp(info, [(0.0, dark), (1.0, light)])
    n.link(tone, n.bsdf.inputs["Base Color"])
    n.set(Roughness=0.55)
    glow = n.add("ShaderNodeBsdfTranslucent")
    n.link(tone, glow.inputs["Color"])
    mix = n.add("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.35
    n.link(n.bsdf.outputs[0], mix.inputs[1])
    n.link(glow.outputs[0], mix.inputs[2])
    n.link(mix.outputs[0], n.output.inputs["Surface"])
    return n


def emitter(name, color, strength):
    return Nodes(name).set(Base_Color=(0, 0, 0, 1), Emission_Color=(*color, 1), Emission_Strength=strength)


MATERIALS = {
    "cbb796": plaster("cream plaster", "eadabb", 0.04).mat,
    "5d4a39": plaster("brown plaster", "684c39", 0.07).mat,
    "3a2d24": plaster("dark plaster", "33271f", 0.08).mat,
    "8d8a86": plaster("shaft wall", "b5aea2", 0.12).mat,
    "8f7f67": plaster("window reveal", "7b634c", 0.06).mat,
    "1f1712": plain("railing", "17130f", 0.4, 0.6).mat,
    "b9b4a8": plain("door frame", "d9d6cf", 0.35).mat,
    "c3cbd0": plain("parking floor", "cfd2d2", 0.25).mat,
    "b9c9d3": plaster("parking wall", "e4e2dc", 0.12).mat,
    "9fae62": grass("hedge edge", (0.03, 0.07, 0.015), (0.08, 0.15, 0.03)).mat,
    "fff3cf": emitter("garden light", (1, 0.82, 0.55), 6).mat,
}
DARK_GLASS = curtained_glass().mat
DARK_BALCONY = plaster("balcony wall", "a8977c", 0.2).mat
LIT_GLASS = lit_room("lit window", 1.5, True).mat
LIT_BALCONY = plaster("lit balcony wall", "d8c6a6", 0.1).mat
FAR_WALL = plaster("other blocks", "dccbab", 0.05).haze().mat
FAR_TRIM = plaster("other blocks trim", "654a38", 0.07).haze().mat
FAR_CREAM = plaster("other blocks balcony", "e2d2b2", 0.05).haze().mat
FAR_RAIL = plain("other blocks railing", "17130f", 0.4, 0.6).haze().mat
FAR_DARK = dark_glass().haze().mat
FAR_LIT = lit_room("far window", 0.7, False).haze().mat


def material_for(hex_color):
    if hex_color not in MATERIALS:
        MATERIALS[hex_color] = plaster("paint " + hex_color, hex_color, 0.15).mat
    return MATERIALS[hex_color]


# ---------------------------------------------------------------- geometry

progress("geometry")

def add_mesh(name, vertices, faces, material, colors=None, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in vertices], [], [tuple(f) for f in faces])
    mesh.materials.append(material)
    if colors is not None:
        attribute = mesh.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
        flat = np.repeat(np.asarray(colors, float), [len(f) for f in faces], axis=0)
        attribute.data.foreach_set("color", np.c_[flat, np.ones(len(flat))].ravel())
    if smooth:
        mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


CUBE = np.array([[x, y, z, 1] for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)])
CUBE_FACES = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])


def matrix_of(instance):
    return UP @ np.array(instance["m"]).reshape(4, 4).T


def boxes(name, instances, material, colored=False):
    if not instances:
        return
    vertices, faces, colors = [], [], []
    for i, instance in enumerate(instances):
        vertices.append((CUBE @ matrix_of(instance).T)[:, :3])
        faces.append(CUBE_FACES + i * 8)
        colors += [linear(instance["c"])] * 6
    return add_mesh(name, np.concatenate(vertices), np.concatenate(faces), material, colors if colored else None)


def shape(name, item, material):
    points = np.array(item["geometry"]["vertices"]).reshape(-1, 3)
    order = item["geometry"]["faces"] or range(len(points))
    world = (np.c_[points, np.ones(len(points))] @ matrix_of(item["instances"][0]).T)[:, :3]
    return add_mesh(name, world, np.array(order).reshape(-1, 3), material)


# ---------------------------------------------------------------- plants and cars

progress("plants and cars")

LEAF = [
    leaves("leaves", (0.035, 0.09, 0.018), (0.12, 0.20, 0.04)).mat,
    leaves("palm leaves", (0.03, 0.08, 0.015), (0.08, 0.16, 0.03)).mat,
]
BARK = plaster("bark", "5c4a38", 0.5).mat


def leaf_cloud(centres, radius, per_clump, size):
    """Thousands of small leaves gathered round clump centres."""
    n = len(centres) * per_clump
    direction = nrng.normal(size=(n, 3))
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    middle = np.repeat(centres, per_clump, axis=0) + direction * (radius * nrng.uniform(0.35, 1, n) ** 0.5)[:, None] * [1, 1, 0.8]
    normal = direction + nrng.normal(scale=0.7, size=(n, 3))
    side = np.cross(normal, nrng.normal(size=(n, 3)))
    side /= np.linalg.norm(side, axis=1)[:, None]
    along = np.cross(normal, side)
    along /= np.linalg.norm(along, axis=1)[:, None]
    s = size * nrng.uniform(0.6, 1.3, n)[:, None]
    corners = np.stack([middle - along * s, middle + side * s * 0.45, middle + along * s, middle - side * s * 0.45], 1)
    return corners.reshape(-1, 3), np.arange(n * 4).reshape(-1, 4)


def tube(points, radii, sides=7):
    vertices, faces = [], []
    for (x, y, z), r in zip(points, radii):
        vertices += [(x + r * math.cos(a), y + r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, sides, False)]
    for i in range(len(points) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    return vertices, faces


def join_parts(name, parts):
    """One mesh from (vertices, faces, material) parts."""
    vertices, faces, slots, materials = [], [], [], []
    for part_vertices, part_faces, material in parts:
        base = len(vertices)
        vertices += [tuple(v) for v in part_vertices]
        faces += [tuple(int(i) + base for i in f) for f in part_faces]
        slots += [len(materials)] * len(part_faces)
        materials.append(material)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    for material in materials:
        mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", slots)
    return mesh


def broadleaf(name, clumps, per_clump):
    """About 6 m tall, standing on the origin."""
    centres = nrng.normal(size=(clumps, 3))
    centres /= np.linalg.norm(centres, axis=1)[:, None]
    centres = centres * nrng.uniform(0.5, 1, clumps)[:, None] * [2.1, 2.1, 1.7] + [0, 0, 3.6]
    trunk = tube([(0, 0, 0), (0.08, 0, 1.2), (0, 0.1, 2.4), (0, 0, 3.4)], [0.2, 0.15, 0.11, 0.05])
    return join_parts(name, [(*leaf_cloud(centres, 0.95, per_clump, 0.17), LEAF[0]), (*trunk, BARK)])


def palm(name):
    vertices, faces = [], []
    crown = 5.2
    for f in range(17):
        angle = f * 2.4
        lift = 0.9 - f * 0.075
        reach = 2.5 + 0.4 * math.sin(f)
        for step in range(26):
            t = (step + 1) / 26
            r, z = reach * t, crown + lift * 2 * t - 2.6 * t * t
            centre = np.array([r * math.cos(angle), r * math.sin(angle), z])
            across = np.array([-math.sin(angle), math.cos(angle), 0])
            forward = np.array([math.cos(angle), math.sin(angle), lift - 1.6 * t]) * 0.35
            length = 0.75 * math.sin(math.pi * (0.12 + 0.85 * t))
            for side in (-1, 1):
                tip = centre + across * side * length + forward * length + np.array([0, 0, -0.35 * length])
                base = len(vertices)
                vertices += [centre, centre + forward * 0.12, tip]
                faces.append((base, base + 1, base + 2))
    trunk = tube([(0, 0, 0), (0.12, 0, 1.8), (0.1, 0, 3.6), (0, 0, crown)], [0.24, 0.17, 0.14, 0.13])
    return join_parts(name, [(vertices, faces, LEAF[1]), (*trunk, BARK)])


def bush(name):
    return join_parts(name, [(*leaf_cloud(nrng.normal(scale=0.28, size=(7, 3)), 0.42, 160, 0.11), LEAF[0])])


TREES = [broadleaf(f"tree {i}", 20, 330) for i in range(4)]
PALMS = [palm(f"palm {i}") for i in range(2)]
BUSHES = [bush(f"bush {i}") for i in range(3)]


def plant(mesh, x, y, z, scale):
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj.location = place(x, y, z)
    obj.rotation_euler.z = rng.uniform(0, 6.28)
    obj.scale = (scale * rng.uniform(0.9, 1.1), scale * rng.uniform(0.9, 1.1), scale)
    scene.collection.objects.link(obj)
    return obj


TYRE = plain("tyre", "101010", 0.8).mat
CAR_GLASS = plain("car glass", "0a0d11", 0.03).mat
HEADLAMP = plain("headlamp", "dfe6ee", 0.1).mat
TAIL_LAMP = plain("tail lamp", "7a0d10", 0.2).mat


def car_mesh(name, hex_color):
    """A small hatchback, 4.1 m long, nose towards +x."""
    n = Nodes(name).set(Base_Color=(*linear(hex_color), 1), Roughness=0.25, Metallic=0.2)
    if "Coat Weight" in n.bsdf.inputs:
        n.set(Coat_Weight=1.0, Coat_Roughness=0.03)
    lower = [(-2.0, 0.35), (-2.05, 0.7), (-1.95, 0.98), (-0.9, 1.02), (0.8, 0.98), (1.75, 0.82), (2.03, 0.62), (2.0, 0.35)]
    upper = [(-1.85, 0.98), (-1.45, 1.42), (-0.6, 1.52), (0.2, 1.48), (1.0, 0.96)]

    def loft(profile, half, inset):
        """Side profile swept across the car, pulled in towards the top."""
        low, high = min(z for _, z in profile), max(z for _, z in profile)
        rows = []
        for share, pull in ((-1, 0.92), (-0.86, 1), (0.86, 1), (1, 0.92)):
            rows.append([
                (x * pull, share * (half - inset * (z - low) / (high - low)), low + (z - low) * (1 if abs(share) < 1 else 0.96))
                for x, z in profile
            ])
        k = len(profile)
        vertices = [v for row in rows for v in row]
        faces = [
            (r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for r in range(3) for i in range(k)
        ]
        return vertices, faces + [tuple(range(k))[::-1], tuple(range(3 * k, 4 * k))]

    parts = [(*loft(lower, 0.88, 0.05), n.mat), (*loft(upper, 0.78, 0.18), CAR_GLASS)]
    roof = [(-1.4, 1.43), (-0.6, 1.54), (0.15, 1.5), (0.1, 1.46), (-0.6, 1.49), (-1.36, 1.39)]
    parts.append((*loft(roof, 0.62, 0), n.mat))

    def block(x, y, z, w, d, h, material):
        parts.append(([(x + a[0] * w, y + a[1] * d, z + a[2] * h) for a in CUBE], CUBE_FACES, material))

    for side in (-1, 1):
        block(1.93, side * 0.62, 0.72, 0.16, 0.34, 0.14, HEADLAMP)
        block(-1.98, side * 0.66, 0.84, 0.14, 0.26, 0.18, TAIL_LAMP)
        for x in (-1.25, 1.28):
            ring = [(x + 0.32 * math.cos(a), 0.32 + 0.32 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, False)]
            wheel = [(a, side * w, b) for w in (0.68, 0.9) for a, b in ring]
            sides = [(i, (i + 1) % 18, 18 + (i + 1) % 18, 18 + i) for i in range(18)]
            parts.append((wheel, sides + [tuple(range(18)), tuple(range(18, 36))], TYRE))
            hub = [(x + 0.19 * math.cos(a), side * 0.91, 0.32 + 0.19 * math.sin(a)) for a in np.linspace(0, 6.28, 10, False)]
            parts.append((hub, [tuple(range(10))], MATERIALS["b9b4a8"]))
    return join_parts(name, parts)


# ---------------------------------------------------------------- helpers for placing things

def inside(x, y, outline):
    hit = False
    for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def outline_of(item):
    """Base polygon of an extruded block: its side walls follow the two triangulated caps."""
    points = np.array(item["geometry"]["vertices"]).reshape(-1, 3)
    corners = (len(points) + 12) // 12
    return [tuple(points[6 * (corners - 2) + 6 * i][:2]) for i in range(corners)]


# ---------------------------------------------------------------- the exported model

progress("the exported model")

# The rounded lettering of "Apna Awas" on the real signs.
ROUNDED = "C:/Windows/Fonts/comicbd.ttf"


def emissive_text(text, size, material, location, extrude, turn=0.0, font="C:/Windows/Fonts/impact.ttf"):
    curve = bpy.data.curves.new(text, "FONT")
    curve.body = text
    curve.size = size
    curve.extrude = extrude
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.space_line = 0.85
    curve.space_character = 1.08
    if os.path.exists(font):
        curve.font = bpy.data.fonts.load(font)
    curve.materials.append(material)
    obj = bpy.data.objects.new(text, curve)
    obj.location = location
    obj.rotation_euler = (math.pi / 2, 0, turn)
    scene.collection.objects.link(obj)
    return obj


paved = []
solids = []
block_parts = []
tall_plants = []
roof_floors = [tiles("grey roof tiles", "9a9ca0").mat, tiles("clay roof tiles", "b48c6c").mat]
lawn = grass("roof lawn", (0.035, 0.09, 0.012), (0.08, 0.17, 0.03), 2.5).mat
SITE_MATERIALS = {
    "3b424d": plaster("asphalt", "3a3d42", 0.3, 0).haze().mat,
    "8a7668": tiles("lake edge", "9a8474").haze().mat,
    "1f6f93": plain("lake", "0f3448", 0.06).haze().mat,
    "ffffff": paving().mat,
    "3f6b3c": lawn,
    "2f6f9f": plain("badminton court", "2b659a", 0.6).mat,
}

for item in data["objects"]:
    kind, instances = item["geometry"]["type"], item["instances"]
    if item["panes"]:
        unlit = [p for p in instances if not p["lit"]]
        lit = [p for p in instances if p["lit"]]
        # These carry room colours too, so the lit version of each frame can switch them on.
        rooms = [{**p, "c": rng.choice(("ffd36e", "ffe0a0", "ffc870", "fff0d0"))} for p in unlit if p["glass"]]
        switchable = boxes("dark glass", rooms, DARK_GLASS, True)
        boxes("dark balcony", [p for p in unlit if not p["glass"]], DARK_BALCONY)
        boxes("lit glass", [{**p, "c": rng_rooms.choice(("ffcf78", "ffdc9a", "ffc266", "ffe7b8"))} for p in lit if p["glass"]], LIT_GLASS, True)
        boxes("lit balcony", [p for p in lit if not p["glass"]], LIT_BALCONY)
    elif item["part"] == "building" and kind == "BoxGeometry":
        by_color = {}
        for instance in instances:
            by_color.setdefault(instance["c"], []).append(instance)
        for color, group in by_color.items():
            boxes("part " + color, group, material_for(color))
    elif item["part"] == "building" and kind == "PlaneGeometry":
        if item["material"] == "MeshLambertMaterial":
            shape("roof floor", item, roof_floors.pop(0))
        elif instances[0]["m"][13] > TOP:
            shape("roof lawn", item, lawn)
        else:
            x, y, z = instances[0]["m"][12:15]
            emissive_text("BLOCK-F", 0.62, plain("lettering", "17120e", 0.5).mat, place(x, y, z + 0.02), 0.03)
            # The same name at the opposite corner, facing Blocks D and E.
            emissive_text("BLOCK-F", 0.62, plain("lettering", "17120e", 0.5).mat, place(-x, y, -z - 0.02), 0.03, math.pi)
    elif item["part"] == "building" and kind == "ConeGeometry":
        for instance in instances:
            shape("umbrella", {**item, "instances": [instance]}, plain("canvas", "efece2", 0.8).mat)
    elif kind == "IcosahedronGeometry" and item["part"] == "building":
        for instance in instances:
            x, y, z = instance["m"][12:15]
            plant(rng.choice(BUSHES), x, y, z, 0.8 if y < TOP else 0.6)
    elif kind == "IcosahedronGeometry":
        for i, instance in enumerate(instances):
            x, _, z = instance["m"][12:15]
            size = math.hypot(*instance["m"][0:3])
            near = abs(x) < WIDTH / 2 + 26 and abs(z) < DEPTH / 2 + 26
            tall_plants.append(plant(rng.choice(PALMS if i % 3 == 0 else TREES), x, 0.3, z, (0.34 if near else 0.62) * size))
    elif kind == "ExtrudeGeometry":
        solid = shape("other block", item, FAR_WALL)
        solids.append(outline_of(item))
        block_parts.append([solid])
    elif kind == "ShapeGeometry":
        ground = shape("ground " + item["color"], item, SITE_MATERIALS[item["color"]])
        paved.append(ground)
    elif item["material"] == "MeshBasicMaterial":
        far_panes = instances
    else:  # Cars: three boxes each, body first.
        meshes = {}
        for body in instances[::3]:
            color = body["c"]
            if color not in meshes:
                meshes[color] = car_mesh("car " + color, color)
            obj = bpy.data.objects.new("car", meshes[color])
            x, _, z = body["m"][12:15]
            obj.location = place(x, 0.3, z)
            along = body["m"][0] > 3
            obj.rotation_euler.z = (0 if along else math.pi / 2) + rng.choice((0, math.pi)) + rng.uniform(-0.04, 0.04)
            scene.collection.objects.link(obj)

for obj in list(scene.collection.objects):
    if obj.name.startswith("car"):
        bevel = obj.modifiers.new("bevel", "BEVEL")
        bevel.width = 0.05
        bevel.segments = 3

# The other blocks: balconies, brown piers and crowns in the same family as Block F.
def edge_distance(x, y, outline):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]):
        dx, dy = x2 - x1, y2 - y1
        length = dx * dx + dy * dy or 1
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / length))
        best = min(best, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return best


by_block = [[] for _ in solids]
for pane in far_panes:
    x, y = pane["m"][12], -pane["m"][14]
    by_block[min(range(len(solids)), key=lambda i: edge_distance(x, y, solids[i]))].append(pane)

for block, panes in enumerate(by_block):
    trays, rails, trim = [], [], []
    roof = max(p["m"][13] for p in panes) + 1.4
    middle = np.mean(solids[block], axis=0)
    for pane in panes:
        m = np.array(pane["m"]).reshape(4, 4).T
        wide = np.linalg.norm(m[:3, 0]) > 2
        if not wide:
            continue
        along = m[:3, 0] / np.linalg.norm(m[:3, 0])
        out_way = np.array([-along[2], 0, along[0]])
        if inside(m[0, 3] + out_way[0], -(m[2, 3] + out_way[2]), solids[block]):
            out_way = -out_way

        def part(u, y, o, w, h, d):
            matrix = np.eye(4)
            matrix[:3, 0], matrix[:3, 1], matrix[:3, 2] = along * w, [0, h, 0], out_way * d
            matrix[:3, 3] = m[:3, 3] + along * u + out_way * o + [0, y, 0]
            return {"m": matrix.T.ravel().tolist(), "c": "ffffff"}

        trays += [part(0, -1.15, 0.55, 3, 0.7, 1.1)]
        rails += [part(0, -0.02, 1.06, 2.9, 0.07, 0.06)]
        rails += [part(-1.4 + 0.28 * i, -0.4, 1.06, 0.045, 0.75, 0.045) for i in range(11)]
        if m[1, 3] < 5.5:
            tall = roof - 3
            rise = 3 + tall / 2 - m[1, 3]
            trim += [part(side * 1.75, rise, 0.55, 0.5, tall, 1.15) for side in (-1, 1)]
            trim += [part(0, roof + 0.6 - m[1, 3], 0.4, 4.5, 1.7, 1.7)]
    block_parts[block] += [o for o in (
        boxes("far dark", [p for p in panes if p["c"] == "1a2130"], FAR_DARK),
        boxes("far lit", [p for p in panes if p["c"] != "1a2130"], FAR_LIT, True),
        boxes("far trays", trays, FAR_CREAM),
        boxes("far rails", rails, FAR_RAIL),
        boxes("far trim", trim, FAR_TRIM),
    ) if o]
    shed = [5, 0, 0, 0, 0, 2.6, 0, 0, 0, 0, 4, 0, float(middle[0]), roof + 1.2, float(-middle[1]), 1]
    if inside(middle[0], middle[1], solids[block]):
        block_parts[block].append(boxes("roof shed", [{"m": shed, "c": "ffffff"}], FAR_TRIM))

# Rooftop sign, on the corner nearest Block E and turned towards the lane, as in the photos from Block D:
# the name in warm letters, "Apna Awas" in red above it and the blue house logo on top.
def build_sign():
    size, turn = 0.5, math.radians(-140)
    middle = (-data["signX"] - 0.1, -(DEPTH / 2 - 1.9))
    across, outward = (math.cos(turn), -math.sin(turn)), (math.sin(turn), math.cos(turn))

    def at(u, up, out=0.0):
        """A point on the sign: metres across, height on the full-size drawing, metres towards the viewer."""
        return place(middle[0] + across[0] * u * size + outward[0] * out, TOP + 3.0 + (up - 2.5) * size,
                     middle[1] + across[1] * u * size + outward[1] * out)

    def bar(material, u, up, out, wide, tall, deep):
        spot = at(u, up, out)
        m = [across[0] * wide, 0, across[1] * wide, 0, 0, tall, 0, 0, outward[0] * deep, 0, outward[1] * deep, 0,
             spot.x, spot.z, -spot.y, 1]
        boxes("sign part", [{"m": m, "c": "ffffff"}], material)

    back = MATERIALS["1f1712"]
    red = emitter("sign red", (1, 0.012, 0.012), 1.1).mat
    warm = emitter("sign", (1, 0.60, 0.20), 2.8).mat
    for text, tall, up, front, font in (
        ("GAURI SAVITRI\nHERITAGE", 2.05, 4.5, warm, "C:/Windows/Fonts/impact.ttf"),
        ("Apna Awas", 1.45, 7.15, red, ROUNDED),
    ):
        emissive_text(text, tall * size, front, at(0, up), 0.02, turn, font)
        emissive_text(text, tall * size, back, at(0, up, -0.1), 0.03, turn, font)
    bar(red, 0, 6.4, 0, 6.2 * size, 0.09, 0.06)
    for scale, out, material in (
        (1.12, -0.06, back),
        (1.09, 0.0, emitter("sign blue", (0.03, 0.02, 1), 1.6).mat),
        (0.8, 0.03, emitter("sign white", (0.55, 0.66, 1), 0.8).mat),
    ):
        outline = [(-0.85, -1.05), (0.85, -1.05), (0.85, 0.45), (0, 1.25), (-0.85, 0.45)]
        add_mesh("sign logo", [at(x * scale, 9.2 + y * scale, out) for x, y in outline], [tuple(range(5))], material)
    emissive_text("AE", 1.25 * size, plain("logo letters", "0c0840", 0.5).mat, at(0, 9.05, 0.06), 0.01, turn, "C:/Windows/Fonts/timesbd.ttf")
    for u in (-3.4, 0, 3.4):
        bar(back, u, 1.9, -0.3, 0.08, 4.2, 0.08)
    for up in (3.6, 5.4):
        bar(back, 0, up, -0.25, 7.4 * size, 0.07, 0.07)


build_sign()

# ---------------------------------------------------------------- surroundings

progress("surroundings")

add_mesh("land", [(-1500, -1500, 0), (1500, -1500, 0), (1500, 1500, 0), (-1500, 1500, 0)], [(0, 1, 2, 3)],
         grass("land", (0.03, 0.055, 0.018), (0.075, 0.095, 0.035), 0.12).haze().mat)


outlines = [[(v.co.x, v.co.y) for v in ground.data.vertices] for ground in paved]
outlines.append(clubhouse.footprint(3))

# Vegetable plots south of the club house, as in the photo.
field = [(34, -17), (76, -8), (84, -40), (42, -50)]
outlines.append(field)
add_mesh("field", [(x, y, 0.06) for x, y in field], [(0, 1, 2, 3)], plaster("tilled earth", "5b4632", 0.3, 0).mat)
for bed in range(6):
    for row in range(5):
        for step in range(22):
            along, across = 0.05 + (bed + (row + 0.5) / 6.2) * 0.152, 0.06 + step * 0.041
            top = [field[0][i] + (field[1][i] - field[0][i]) * along for i in (0, 1)]
            low = [field[3][i] + (field[2][i] - field[3][i]) * along for i in (0, 1)]
            x, y = (top[i] + (low[i] - top[i]) * across for i in (0, 1))
            plant(BUSHES[bed % 3], x + rng.uniform(-0.1, 0.1), 0.1, -y, 0.62 if bed % 2 else 0.8)

# The row of palms and trees along the north side of the drive.
for i in range(17):
    plant(PALMS[i % 2] if i % 3 else TREES[i % 4], -27 + i * 3.3, 0.3, -21.6 - (i % 2) * 0.9, 1.0 if i % 3 else 0.95)


def covered(x, y):
    """Whether a spot is on the drives, lake, road or another block."""
    return any(inside(x, y, outline) for outline in outlines) or any(
        min(p[0] for p in s) - 3 < x < max(p[0] for p in s) + 3 and min(p[1] for p in s) - 3 < y < max(p[1] for p in s) + 3
        for s in solids
    )


RADIUS = turn_settings["radius"]
near_houses = []

placed = 0
while placed < 900:
    angle, distance = rng.uniform(0, 2 * math.pi), 20 + 330 * rng.random() ** 0.7
    x, y = math.cos(angle) * distance, math.sin(angle) * distance
    if covered(x, y) or (abs(x) < WIDTH / 2 + 16 and abs(y) < DEPTH / 2 + 16):
        continue
    tall_plants.append(plant(rng.choice(TREES + TREES + PALMS), x, 0, -y, rng.uniform(0.8, 1.5)))
    placed += 1

progress("houses")

# Low planting all round, outside the drives.
for _ in range(1500):
    x, z = rng.uniform(-62, 62), rng.uniform(-50, 50)
    if not covered(x, -z) and not (abs(x) < WIDTH / 2 + 5 and abs(z) < DEPTH / 2 + 5):
        plant(rng.choice(BUSHES), x, 0.1, z, rng.uniform(0.9, 2.4))

# Low houses of the lanehood, with some lights on.
ROOMS = [(1, 0.62, 0.28), (1, 0.8, 0.5), (0.75, 0.88, 1), (1, 0.55, 0.2)]
PAINTS = [(0.42, 0.34, 0.24), (0.38, 0.22, 0.14), (0.4, 0.38, 0.34), (0.3, 0.33, 0.3), (0.45, 0.4, 0.3)]
house_paint = Nodes("house paint").set(Roughness=0.9)
house_paint.link(vertex_color(house_paint), house_paint.bsdf.inputs["Base Color"])
house_paint = house_paint.haze().mat
house_light = lit_room("house light", 1.0, False).haze(260, 1500).mat


class Houses:
    """A batch of low houses with windows, some of them lit."""

    def __init__(self):
        self.walls, self.faces, self.colors, self.dark, self.bright, self.lights = [], [], [], [], [], []

    def add(self, x, y, distance):
        w, d = rng.uniform(9, 20), rng.uniform(8, 16)
        storeys = rng.choice((1, 2, 2, 3, 3, 4, 5, 7 if distance > 350 else 3))
        h = storeys * 3.1 + 0.8
        base = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rng.uniform(0, 1.57), 4, "Z")
        k = len(self.walls)
        self.walls += [tuple(base @ Vector((c[0] * w, c[1] * d, (c[2] + 0.5) * h))) for c in CUBE]
        self.faces += (CUBE_FACES + k).tolist()
        self.colors += [rng.choice(PAINTS)] * 6
        for quarter, half, run in ((0, d / 2, w), (1, w / 2, d), (2, d / 2, w), (3, w / 2, d)):
            turn = base @ Matrix.Rotation(quarter * math.pi / 2, 4, "Z")
            for storey in range(storeys):
                for column in range(int(run // 3.2)):
                    u = -run / 2 + 1.7 + column * 3.2
                    corners = ((-0.6, 1), (0.6, 1), (0.6, 2.4), (-0.6, 2.4))
                    quad = [tuple(turn @ Vector((u + a, -half - 0.05, storey * 3.1 + b))) for a, b in corners]
                    if rng.random() < 0.26:
                        self.bright += quad
                        self.lights.append(rng.choice(ROOMS))
                    else:
                        self.dark += quad

    def build(self):
        made = [add_mesh("houses", self.walls, self.faces, house_paint, self.colors)]
        if self.dark:
            made.append(add_mesh("house windows", self.dark, np.arange(len(self.dark)).reshape(-1, 4), FAR_DARK))
        if self.bright:
            made.append(add_mesh("house lights", self.bright, np.arange(len(self.bright)).reshape(-1, 4), house_light, self.lights))
        return made


far_houses = Houses()
houses = 0
house_spots = []
while houses < 1500:
    angle, distance = rng.uniform(0, 2 * math.pi), 95 + 900 * rng.random() ** 0.8
    x, y = math.cos(angle) * distance, math.sin(angle) * distance
    if distance < 260 and covered(x, y):
        continue
    houses += 1
    house_spots.append((x, y))
    if distance > 185:
        far_houses.add(x, y, distance)
    else:
        # The camera passes through this ring, so each house can be hidden on its own.
        single = Houses()
        single.add(x, y, distance)
        near_houses.append(((x, y), single.build()))
far_houses.build()

# Trees between the houses. A separate random stream keeps everything above where it was.
grove = random.Random(21)
spots = np.array(house_spots)
planted = 0
while planted < 3200:
    angle, distance = grove.uniform(0, 2 * math.pi), 95 + 560 * grove.random() ** 0.75
    x, y = math.cos(angle) * distance, math.sin(angle) * distance
    if np.min(np.hypot(spots[:, 0] - x, spots[:, 1] - y)) < 12 or (distance < 260 and covered(x, y)):
        continue
    tree = plant(grove.choice(TREES), x, 0, -y, grove.uniform(0.9, 1.9))
    if distance < RADIUS + 90:
        tall_plants.append(tree)
    planted += 1

# ---------------------------------------------------------------- light

progress("light")


def lamp(kind, location, energy, color, **settings):
    light = bpy.data.lights.new(kind.lower(), kind)
    light.energy = energy
    light.color = color
    for key, value in settings.items():
        setattr(light, key, value)
    obj = bpy.data.objects.new(light.name, light)
    obj.location = location
    scene.collection.objects.link(obj)
    return obj


WARM = (1, 0.66, 0.34)
bulb = emitter("floodlight", (1, 0.85, 0.6), 40).mat
points = np.array(data["lamps"]).reshape(-1, 3)
for x, y, z in points:
    outward = Vector((0, 1 if z > 10 else -1 if z < -10 else 0)) if abs(z) > 10 else Vector((1 if x > 0 else -1, 0))
    where = place(x + outward.x * 1.5, y + 0.1, z + outward.y * 1.5)
    spot = lamp("SPOT", where, 3200, WARM, spot_size=math.radians(96), spot_blend=0.9, shadow_soft_size=0.12)
    aim = place(x - outward.x * 0.6, y - 14, z - outward.y * 0.6) - where
    spot.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    boxes("bulb", [{"m": [0.3, 0, 0, 0, 0, 0.16, 0, 0, 0, 0, 0.3, 0, x + outward.x * 0.9, y + 0.3, z + outward.y * 0.9, 1], "c": "ffffff"}], bulb)

# Hidden light strips under the crowns and lower ledges, and slim uplights on the brown piers.
strip = emitter("led strip", (1, 0.62, 0.28), 14).mat
for item in data["objects"]:
    if item["part"] != "building" or item["geometry"]["type"] != "BoxGeometry" or item["panes"]:
        continue
    lines = []
    for box in item["instances"]:
        m = np.array(box["m"]).reshape(4, 4).T
        size = np.linalg.norm(m[:3, :3], axis=0)
        x, y, z = m[:3, 3]
        crown = abs(y - 43.1) < 0.12 and max(size[0], size[2]) > 6 and abs(size[1] - 0.18) < 0.01
        ledge = abs(y - 9.3) < 0.12 and max(size[0], size[2]) > 4.4 and abs(size[1] - 0.14) < 0.01
        if not (crown or ledge):
            continue
        long_side = size[0] > size[2]
        way = np.array([0, np.sign(z)] if long_side else [np.sign(x), 0])
        reach = (size[2] if long_side else size[0]) / 2 - 0.14
        length = max(size[0], size[2]) - 0.5
        spot_x, spot_z = x + way[0] * reach, z + way[1] * reach
        under = y - size[1] / 2 - 0.025
        lines.append({"m": [length if long_side else 0.07, 0, 0, 0, 0, 0.04, 0, 0, 0, 0, 0.07 if long_side else length, 0, spot_x, under, spot_z, 1], "c": "ffffff"})
        if ledge:
            for side in (-2.1, 2.1):
                foot = (x + (side if long_side else way[0] * 0.75), 9.75, z + (way[1] * 0.75 if long_side else side))
                up = lamp("SPOT", place(*foot), 2600, WARM, spot_size=math.radians(24), spot_blend=1.0, shadow_soft_size=0.05)
                rise = place(foot[0] - way[0] * 1.1, 41, foot[2] - way[1] * 1.1) - place(*foot)
                up.rotation_euler = rise.to_track_quat("-Z", "Y").to_euler()
    boxes("led strip", lines, strip)

# White tubes over the parking level.
for x in np.linspace(-20, 20, 7):
    for z in (-8.6, 8.6):
        lamp("AREA", place(x, STILT - 0.5, z), 95, (1, 0.86, 0.68), size=1.6)
for z in (-6, 0, 6):
    for x in (-21.8, 21.8):
        lamp("AREA", place(x, STILT - 0.5, z), 75, (1, 0.86, 0.68), size=1.6)

# Street lamps along the drive.
post_material = plain("lamp post", "2a2c30", 0.4, 0.7).mat
for x, z in ((-24, 20), (-8, 20.4), (8, 20.6), (21, 20.5), (31, 8), (30.5, -8), (-33, 4), (-16, -20), (0, -25.2), (16, -25.2)):
    boxes("lamp post", [{"m": [0.12, 0, 0, 0, 0, 5, 0, 0, 0, 0, 0.12, 0, x, 2.8, z, 1], "c": "ffffff"}], post_material)
    boxes("lamp head", [{"m": [0.5, 0, 0, 0, 0, 0.14, 0, 0, 0, 0, 0.3, 0, x, 5.35, z, 1], "c": "ffffff"}], emitter("lamp head", (1, 0.8, 0.52), 25).mat)
    lamp("POINT", place(x, 5.0, z), 900, (1, 0.74, 0.44), shadow_soft_size=0.2)

clubhouse.build(boxes, {
    "stone": plaster("club stone", "d9b48e", 0.06).mat,
    "groove": plaster("club groove", "9a7a5c", 0.05).mat,
    "red": plaster("club red", "8a3f33", 0.06).mat,
    "tile": plaster("club tile", "9c3a30", 0.1).mat,
    "roof": plaster("club roof", "8f8a82", 0.1).mat,
    "dark": plain("club steel", "17171a", 0.4, 0.5).mat,
    "apron": plain("club apron", "a9a59d", 0.4).mat,
    "wall": plaster("boundary wall", "cfc6b6", 0.08).mat,
}, LIT_GLASS, dark_glass().mat, lamp, place)

# The lane between Blocks D, E and F, and the drive. Whatever was planted there makes way first;
# doing it here leaves the random placing of everything else as it was.
plants = {mesh.name for mesh in TREES + PALMS + BUSHES}
for obj in list(scene.collection.objects):
    x, y = obj.location.x, obj.location.y
    if obj.data and obj.data.name in plants and any(
        inside(x, y, area) for area in (lane.plot(), lane.LANE, lane.PATH, lane.BAYS, lane.GREEN, clubhouse.footprint(1), gate3.PLAZA, gate3.WAY_IN, gate3.OUTLOOK)
    ):
        if obj in tall_plants:
            tall_plants.remove(obj)
        bpy.data.objects.remove(obj)
    elif obj.name.startswith("car") and math.hypot(x + 16, y - 16.5) < 1:
        # Parked beside the lane instead of across the ramp.
        obj.location = (-17.4, 27.5, obj.location.z)
        obj.rotation_euler.z = math.radians(78)
    elif obj.name.startswith("car") and abs(x) < WIDTH / 2 and y > 14:
        # Parked in the bays across the drive, nose out.
        obj.location = ({-6: 5.8, 2: 10.4, 12: 19.6}[round(x)], 21.9, obj.location.z)
        obj.rotation_euler.z = math.radians(-70)
lane_materials = {
    "ledge": plaster("bay edge", "dcc6a4", 0.12).mat,
    "iron": plain("lane iron", "17171a", 0.5).mat,
    "yellow": plain("bump yellow", "d9a520", 0.6).mat,
    "tiles": tiles("ramp tiles", "cfd2d2").mat,
    "paving": SITE_MATERIALS["ffffff"],
    "terracotta": tiles("bay tiles", "a8674c").mat,
    "bike": plain("bike paint", "8a1518", 0.25).mat,
}
lane.build(boxes, plant, TREES, BUSHES, lane_materials)
lane.drive(boxes, add_mesh, plant, TREES, PALMS, BUSHES, lane_materials)


def parked(x, y, turn, color):
    obj = bpy.data.objects.new("car", car_mesh("car " + color, color))
    obj.location, obj.rotation_euler.z = place(x, 0.3, -y), turn
    scene.collection.objects.link(obj)


sign_ink = plain("block sign", "17120e", 0.5).mat
already = set(scene.collection.objects)
gate3.build(boxes, add_mesh, plant, PALMS, BUSHES, {
    "iron": lane_materials["iron"],
    "skirting": plaster("dark stone", "4a4541", 0.12).mat,
    "stone": tiles("stone panels", "b3aa98").mat,
    "marble": plaster("temple marble", "e9dcc8", 0.05).mat,
    "door": plain("temple door", "7a3416", 0.45).mat,
    "gold": plain("temple gold", "c98a34", 0.35, 0.6).mat,
    "plaza": tiles("temple steps", "b9b0a2").mat,
    "ledge": plaster("block c ledge", "4a4541", 0.12).mat,
    "red": plaster("grooved panel", "8f4a3c", 0.08).mat,
    "street": plaster("lane concrete", "8d877e", 0.3, 0).haze().mat,
    "paving": lane_materials["paving"],
    "bay": emitter("parking bay", (1, 0.95, 0.86), 0.55).mat,
}, dark_glass().mat, FAR_LIT, lamp, bulb, lambda text, size, spot, turn, **font: emissive_text(text, size, sign_ink, spot, 0.03, turn, **font), parked, place)
# Everything standing there comes and goes with its block, so nothing is left hanging in the air
# in the views where Block C or E would stand in front of the tower.
for obj in set(scene.collection.objects) - already:
    if obj.name.startswith(("gate bay", "gate red", "gate ledge")):
        block_parts[2].append(obj)
    elif not (obj.name.startswith(("street", "entrance", "car")) or obj.data.name in plants):
        block_parts[4].append(obj)

# Soft evening light that travels with the camera, so every side is shaped the same way.
dusk = lamp("SUN", (0, 0, 100), 0.6, (0.80, 0.82, 0.95), angle=math.radians(50))

world = bpy.data.worlds.new("evening")
scene.world = world
world.use_nodes = True
tree = world.node_tree
background = next(n for n in tree.nodes if n.type == "BACKGROUND")
coords = tree.nodes.new("ShaderNodeTexCoord")
split = tree.nodes.new("ShaderNodeSeparateXYZ")
ramp = tree.nodes.new("ShaderNodeValToRGB")
stops = [(0.0, (0.060, 0.070, 0.12)), (0.035, (0.20, 0.15, 0.17)), (0.12, (0.085, 0.12, 0.26)), (0.32, (0.022, 0.050, 0.155)), (1.0, (0.006, 0.014, 0.055))]
while len(ramp.color_ramp.elements) < len(stops):
    ramp.color_ramp.elements.new(0.5)
for element, (position, color) in zip(ramp.color_ramp.elements, stops):
    element.position = position
    element.color = (*color, 1)
clouds = tree.nodes.new("ShaderNodeTexNoise")
clouds.inputs["Scale"].default_value = 2.6
clouds.inputs["Detail"].default_value = 9
stretch = tree.nodes.new("ShaderNodeMapping")
stretch.inputs["Scale"].default_value = (1, 1, 4.5)
thin = tree.nodes.new("ShaderNodeValToRGB")
thin.color_ramp.elements[0].position = 0.5
thin.color_ramp.elements[1].position = 0.78
thin.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1)
mix = tree.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.inputs[7].default_value = (0.13, 0.13, 0.21, 1)
link = tree.links.new
link(coords.outputs["Generated"], split.inputs[0])
link(split.outputs["Z"], ramp.inputs[0])
link(coords.outputs["Generated"], stretch.inputs["Vector"])
link(stretch.outputs[0], clouds.inputs["Vector"])
link(clouds.outputs[0], thin.inputs[0])
link(thin.outputs["Color"], mix.inputs[0])
link(ramp.outputs["Color"], mix.inputs[6])
link(mix.outputs[2], background.inputs["Color"])
background.inputs["Strength"].default_value = 1.25

# ---------------------------------------------------------------- camera and render

progress("camera and render")

camera_data = bpy.data.cameras.new("camera")
camera = bpy.data.objects.new("camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
# The camera stays level and the lens shifts instead, which keeps the walls upright.
camera_data.sensor_width = 36
camera_data.lens = 36 * turn_settings["lens"]
camera_data.shift_y = -turn_settings["shift"]
camera_data.clip_end = 4000


def look_from(angle):
    """Moves the camera round the tower and hides whatever stands in between."""
    toward = Vector((-math.sin(angle), math.cos(angle)))
    right = Vector((math.cos(angle), math.sin(angle)))
    position = -toward * RADIUS
    camera.location = (position.x, position.y, turn_settings["cameraHeight"])
    camera.rotation_euler = (math.pi / 2, 0, angle)
    beam = (toward * 0.9 + right * 0.32).to_3d()
    beam.z = -0.5
    if not fixed_sun:
        dusk.rotation_euler = beam.to_track_quat("-Z", "Y").to_euler()

    def seen(x, y):
        offset = Vector((x, y)) - position
        return offset.dot(toward), abs(offset.dot(right))

    for obj in tall_plants:
        # Closer than 60 m, trees this low sit under the picture and only matter from the air.
        depth = seen(obj.location.x, obj.location.y)[0]
        obj.hide_render = depth < 88 and (depth > 60 or obj.scale.z > 1.5)
    for (x, y), parts in near_houses:
        depth, _ = seen(x, y)
        for obj in parts:
            obj.hide_render = depth < 135


def block_strength(outline, angle):
    """How visible another block is: 1 behind the tower, 0 while it is on the camera's side.

    Blocks that leave the picture on their way round switch while nobody can see them.
    One that never leaves fades instead, so nothing pops in or out during the turn.
    """
    def view(at):
        toward = Vector((-math.sin(at), math.cos(at)))
        right = Vector((math.cos(at), math.sin(at)))
        return [((Vector(p) + toward * RADIUS).dot(toward), (Vector(p) + toward * RADIUS).dot(right)) for p in outline]

    def in_picture(at):
        return any(depth > 5 and abs(side) / depth < 0.42 for depth, side in view(at))

    def middle(at):
        return sum(depth for depth, _ in view(at)) / len(outline)

    step = math.radians(5)
    if not all(in_picture(i * step) for i in range(72)):
        # Follow it both ways until it leaves the picture, and judge that whole crossing at once.
        crossing = [middle(angle)]
        for way in (step, -step):
            at = angle
            while in_picture(at):
                crossing.append(middle(at))
                at += way
        return 1 if sum(crossing) / len(crossing) > RADIUS else 0
    # Half-faded only on views the turn never rests on, so nobody is left looking at a ghost.
    first, last = turn_settings["fadeFrames"]
    frame = round((math.degrees(angle) - turn_settings["startAngle"]) * turn_settings["frames"] / 360)
    return 0.5 if frame in (first, last) else 0 if first < frame < last else 1


render = scene.render
render.engine = "CYCLES"
render.resolution_x, render.resolution_y = int(width), int(height)
render.use_persistent_data = True
render.image_settings.file_format = "PNG"
cycles = scene.cycles
cycles.samples = int(samples)
cycles.use_adaptive_sampling = True
cycles.adaptive_threshold = 0.02
cycles.use_denoising = True
cycles.max_bounces = 6
cycles.sample_clamp_indirect = 6
preferences = bpy.context.preferences.addons["cycles"].preferences
# CUDA kernels ship ready-made; OptiX ones take minutes to compile on first use.
for backend in ("CUDA", "OPTIX"):
    try:
        preferences.compute_device_type = backend
    except TypeError:
        continue
    preferences.get_devices()
    chosen = [d for d in preferences.devices if d.type == backend]
    if chosen:
        for device in preferences.devices:
            device.use = device.type == backend
        cycles.device = "GPU"
        progress(f"rendering on {chosen[0].name} with {backend}")
        break
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 1.0

fixed_sun = looks.apply(look, scene, dusk)
room_glow = LIT_GLASS.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
usual_glow = room_glow.default_value
os.makedirs(out, exist_ok=True)


# ---------------------------------------------------------------- the sky view and flights

def pose_at(spot):
    """Camera place, turn, lens and shift for a view in views.json."""
    where = Vector(spot["position"])
    turned = (Vector(spot["target"]) - where).to_track_quat("-Z", "Y")
    return where, turned, 36 * spot["lens"], 0.0


def pose_for(block):
    if block != "F":
        return pose_at(views["blocks"][block])
    look_from(math.radians(turn_settings["startAngle"]))
    return camera.location.copy(), camera.rotation_euler.to_quaternion(), 36 * turn_settings["lens"], -turn_settings["shift"]


def set_pose(pose):
    camera.location, turned, camera_data.lens, camera_data.shift_y = pose
    camera.rotation_euler = turned.to_euler()


def clear_the_way():
    """Hides the same trees and houses in every flight, so none vanish halfway."""
    look_from(math.radians(turn_settings["startAngle"]))
    show_blocks([1] * len(block_parts), faded=True)
    lines = [(Vector(v["position"]), Vector(v["target"])) for v in views["blocks"].values()]

    def in_the_way(x, y, tall, spread):
        for start, end in lines:
            along = end - start
            for t in np.linspace(0, 0.85, 40):
                p = start + along * t
                if p.z - 8 < tall and math.hypot(p.x - x, p.y - y) < spread:
                    return True
        return False

    for obj in tall_plants:
        if in_the_way(obj.location.x, obj.location.y, 7 * obj.scale.z, 7):
            obj.hide_render = True
    for (x, y), parts in near_houses:
        if in_the_way(x, y, 14, 17):
            for obj in parts:
                obj.hide_render = True


def save(name):
    path = os.path.join(os.path.abspath(out), name)
    if os.path.exists(path):
        return
    render.filepath = path[:-4] + ".draft.png"
    bpy.ops.render.render(write_still=True)
    os.replace(render.filepath, path)
    progress("saved " + name)


def tour(kind, names):
    clear_the_way()
    if kind == "stills":
        for name in names.split(",") if names else ["sky", *views["blocks"]]:
            set_pose(pose_at(views["sky"]) if name == "sky" else pose_for(name))
            save(f"{name}.png")
        return
    start, end = pose_at(views["sky"]), pose_for(names)
    clear_the_way()
    block = views["blocks"].get(names, {})
    count = round(block.get("seconds", views["seconds"]) * views["fps"])
    sky_target, target = Vector(views["sky"]["target"]), Vector(block.get("target", (0, 0, 0)))
    out_from, out_to = start[0] - sky_target, end[0] - target
    for i in range(count):
        t = i / (count - 1)
        ease = t * t * t * (t * (6 * t - 15) + 10)
        if "orbit" in block:
            # Circles round while keeping the block in view, for views from the far side.
            first = math.atan2(out_from.y, out_from.x)
            sweep = (math.atan2(out_to.y, out_to.x) - first) % math.tau - (math.tau if block["orbit"] == "clockwise" else 0)
            angle = first + sweep * ease
            reach = out_from.xy.length * (1 - ease) + out_to.xy.length * ease
            middle = sky_target.lerp(target, ease)
            where = middle + Vector((math.cos(angle) * reach, math.sin(angle) * reach, out_from.z * (1 - ease) + out_to.z * ease))
            set_pose((where, (middle - where).to_track_quat("-Z", "Y"), start[2] + (end[2] - start[2]) * ease, 0.0))
            save(f"fly-{names}-{i:03d}.png")
            continue
        swing = Vector((26, -8, 0)) * math.sin(math.pi * ease)
        set_pose((
            start[0].lerp(end[0], ease) + swing, start[1].slerp(end[1], ease),
            start[2] + (end[2] - start[2]) * ease, start[3] + (end[3] - start[3]) * ease,
        ))
        save(f"fly-{names}-{i:03d}.png")




def show_blocks(strengths, faded):
    for strength, parts in zip(strengths, block_parts):
        for obj in parts:
            obj.hide_render = strength == 0 or (strength < 1 and not faded)


def mix(path, other, amount):
    """Blends a second picture into the first one and removes the second."""
    pictures = [bpy.data.images.load(p) for p in (path, other)]
    pixels = []
    for picture in pictures:
        picture.colorspace_settings.name = "Non-Color"
        values = np.empty(len(picture.pixels), dtype=np.float32)
        picture.pixels.foreach_get(values)
        pixels.append(values)
    pictures[0].pixels.foreach_set(pixels[0] * (1 - amount) + pixels[1] * amount)
    pictures[0].file_format = "PNG"
    pictures[0].save(filepath=path)
    for picture in pictures:
        bpy.data.images.remove(picture)
    os.remove(other)


def hidden_in_each_view():
    """Names of the hidden objects in every view of the turn, and last in the views from the air."""
    sets = []
    for frame in range(turn_settings["frames"]):
        angle = math.radians(turn_settings["startAngle"] + frame * 360 / turn_settings["frames"])
        look_from(angle)
        show_blocks([block_strength(outline, angle) for outline in solids], faded=True)
        sets.append({o.name for o in scene.objects if o.hide_render})
    clear_the_way()
    return sets + [{o.name for o in scene.objects if o.hide_render}]


kind, _, names = wanted.partition(":")
if kind in ("stills", "flight"):
    tour(kind, names)
    sys.exit(0)
if kind == "aerial":
    # The aerial view from every side, circling the point the sky view looks at.
    clear_the_way()
    middle, offset = Vector(views["sky"]["target"]), Vector(views["sky"]["position"]) - Vector(views["sky"]["target"])
    for i in [int(n) for n in names.split(",")] if names else range(1, views["sky"]["frames"]):  # view 0 is sky.png
        where = middle + Matrix.Rotation(math.tau * i / views["sky"]["frames"], 3, "Z") @ offset
        set_pose((where, (middle - where).to_track_quat("-Z", "Y"), 36 * views["sky"]["lens"], 0.0))
        save(f"sky-{i:02d}.png")
    sys.exit(0)
if kind == "shape":
    import shape

    hidden = hidden_in_each_view()
    shape.write(os.path.join(here, "..", "public", "views", "shape.bin.gz"), scene, bpy.context.evaluated_depsgraph_get(), plants, hidden)
    sys.exit(0)

frames = range(0, turn_settings["frames"], turn_settings["every"].get(look, 1)) if wanted == "all" else [int(f) for f in wanted.split(",")]
for frame in frames:
    angle = math.radians(turn_settings["startAngle"] + frame * 360 / turn_settings["frames"])
    look_from(angle)
    strengths = [block_strength(outline, angle) for outline in solids]
    fading = [s for s in strengths if 0 < s < 1]
    for suffix, glass in (("", DARK_GLASS), ("-lit", LIT_GLASS)):
        # The tower only comes to rest on these views, so the others need no lit version.
        if suffix and frame % turn_settings["litEvery"]:
            continue
        path = os.path.join(os.path.abspath(out), f"{frame:02d}{suffix}.png")
        if os.path.exists(path):
            continue
        switchable.data.materials[0] = glass
        # By day the rooms need far more light before a chosen floor stands out.
        room_glow.default_value = max(usual_glow, looks.CHOSEN_GLOW[look]) if suffix else usual_glow
        # The lit version is only ever shown inside the tower's outline.
        render.use_border = bool(suffix)
        render.border_min_x, render.border_max_x, render.border_min_y, render.border_max_y = 0.2, 0.8, 0.1, 0.95
        # A finished file only ever appears under its final name, so a stopped run can resume.
        draft = path[:-4] + ".draft.png"
        show_blocks(strengths, faded=False)
        render.filepath = draft
        bpy.ops.render.render(write_still=True)
        if fading and not suffix:
            with_block = path[:-4] + ".with.png"
            show_blocks(strengths, faded=True)
            render.filepath = with_block
            bpy.ops.render.render(write_still=True)
            mix(draft, with_block, fading[0])
        os.replace(draft, path)
        progress(f"saved {os.path.basename(path)}")
