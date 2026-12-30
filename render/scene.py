"""Builds a realistic Block F from render/scene.json and renders the turn.

blender -b --python-exit-code 1 -P render/scene.py -- OUT_DIR WIDTH HEIGHT SAMPLES WHAT LOOK
LOOK is day, sunset, evening or night (see looks.py). WHAT is one of:
  all, or a list such as 0,9,18   views of the turn: NN.png, and NN-lit.png with every room
                                  lit, for highlighting a chosen floor
  stills, or stills:sky,A         the sky view and the view of each other block
  aerial, or aerial:0,9           the sky view from every side, sky-NN.png
  around, or around:0,9           the club house from every side, Club.png and club-NN.png;
                                  around:C or around:AB,0,9 does the same for Blocks A to E
  shape                           public/views/shape.bin.gz (see shape.py); renders nothing.
                                  shape:club writes shape-club.bin.gz, for the club house views;
                                  shape:blocks writes shape-blocks.bin.gz, for Blocks A to E
  close:NAME,x,y,z,x,y,z,lens     a close look from one point at another, NAME.png; ';' between several.
                                  A letter after the lens leaves that block out
  outlook:NAME,x,y,z              all round from a flat of Block F, NAME.exr, for the windows in flat.py;
                                  ';' between several
  stand, or stand:gate-3,lobby    all round from the ground tour's stops in ground.json, ID.png
  flight:A                        the camera's flight from the sky to a block, fly-A-NNN.png
Finished files are skipped, so a stopped run picks up where it left off.
"""
import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

out, width, height, samples, wanted, look = sys.argv[sys.argv.index("--") + 1 :][:6]
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import blocka
import blocke
import blockd
import clubhouse
import around
import gate3
import groundfloor
import lane
import lights
import looks
import parking
import roads
import vehicles
import walls

data = json.load(open(os.path.join(here, "scene.json")))
turn_settings = json.load(open(os.path.join(here, "..", "src", "lib", "turn.json")))
views = json.load(open(os.path.join(here, "..", "src", "lib", "views.json")))
block_shapes = json.load(open(os.path.join(here, "..", "src", "lib", "blocks.json")))  # What the website lights up, floor by floor.


def settle(item):
    """Moves what the brochure's plan has in the wrong place: its paving, the blocks beside Block F and the trees round them."""
    kind, number = item["geometry"]["type"], data["objects"].index(item)
    if kind in ("ShapeGeometry", "ExtrudeGeometry"):
        flat = item["geometry"]["vertices"]
        for i in range(0, len(flat), 3):
            x, y = flat[i:i + 2]
            if number in (20, 21, 22):
                x, y = gate3.places(x, y)[0]
            elif number == 23:
                x, y = min(zip(((-33.1, 51.9), (-20.9, 47.8), (-11.6, 69.9), (-22.3, 74.9)), block_shapes["D"]["corners"]), key=lambda pair: math.dist(pair[0], (x, y)))[1]
            elif number == 24:
                x, y = gate3.places(x, y)[1]
            else:
                x, y = gate3.true(x, y)
            flat[i:i + 2] = x, y
    elif kind == "IcosahedronGeometry":
        for instance in item["instances"]:
            x, y = gate3.true(instance["m"][12], -instance["m"][14])
            instance["m"][12], instance["m"][14] = x, -y


for item in data["objects"]:
    settle(item)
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


def painting(name, path):
    """A picture laid on a wall by its own coordinates, weathered a little."""
    n = Nodes(name)
    picture = n.add("ShaderNodeTexImage")
    picture.image = bpy.data.images.load(path)
    n.link(n.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0], picture.inputs["Vector"])
    n.link(picture.outputs["Color"], n.bsdf.inputs["Base Color"])
    return n.set(Roughness=0.8)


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


def paving(name="paving", tint=None, turn=None):
    """Small grey setts with red slabs scattered among them, or all in one tint.

    With `turn` the rows lie across a drive that runs that way, worn and dusty: softer joints and a paler red.
    """
    n = Nodes(name)
    where = n.coords()
    if turn is not None:
        lie = n.add("ShaderNodeMapping")
        lie.inputs["Rotation"].default_value = (0, 0, math.pi / 2 - turn)
        n.link(where, lie.inputs["Vector"])
        where = lie.outputs[0]
    brick = n.add("ShaderNodeTexBrick", Scale=1.0, Mortar_Size=0.012, Brick_Width=0.24, Row_Height=0.16)
    brick.offset = 0
    brick.inputs["Color1"].default_value = (0.17, 0.175, 0.19, 1)
    brick.inputs["Color2"].default_value = (0.24, 0.24, 0.25, 1)
    brick.inputs["Mortar"].default_value = (0.06, 0.06, 0.065, 1)
    if turn is not None:
        brick.inputs["Color1"].default_value, brick.inputs["Color2"].default_value = (0.135, 0.135, 0.125, 1), (0.2, 0.195, 0.18, 1)
        brick.inputs["Mortar"].default_value = (0.095, 0.092, 0.085, 1)
    n.link(where, brick.inputs["Vector"])
    # Red slabs of the same small setts, 2.4 x 1.28 m, scattered in straight rows.
    slabs = n.add("ShaderNodeTexBrick", Scale=1.0, Mortar_Size=0.0, Brick_Width=2.4, Row_Height=1.28)
    slabs.inputs["Color1"].default_value, slabs.inputs["Color2"].default_value = (0, 0, 0, 1), (1, 1, 1, 1)
    n.link(where, slabs.inputs["Vector"])
    patches = n.ramp(slabs.outputs["Color"], [(0.80, (1, 1, 1)), (0.81, (1.75, 0.80, 0.58))] if turn is None else [(0.55, (1, 1, 1)), (0.56, (1.4, 0.88, 0.74))])
    mix = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs[0].default_value = 0.8
    n.link(brick.outputs["Color"], mix.inputs[6])
    if tint:
        mix.inputs[7].default_value = (*tint, 1)
    else:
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


def courses(name, hex_color, length, tall, joint=0.4, flat=False):
    """Stone laid in rows, on walls facing any way, or on the ground if flat."""
    n = Nodes(name)
    color = linear(hex_color)
    brick = n.add("ShaderNodeTexBrick", Scale=1.0, Mortar_Size=0.008, Brick_Width=length, Row_Height=tall)
    brick.inputs["Color1"].default_value = (*shade(color, 0.75), 1)
    brick.inputs["Color2"].default_value = (*shade(color, 1.15), 1)
    brick.inputs["Mortar"].default_value = (*shade(color, joint), 1)
    where = n.coords()
    if not flat:
        split = n.add("ShaderNodeSeparateXYZ")
        n.link(where, split.inputs[0])
        run = n.add("ShaderNodeMath", operation="ADD")
        n.link(split.outputs["X"], run.inputs[0])
        n.link(split.outputs["Y"], run.inputs[1])
        join = n.add("ShaderNodeCombineXYZ")
        n.link(run.outputs[0], join.inputs["X"])
        n.link(split.outputs["Z"], join.inputs["Y"])
        where = join.outputs[0]
    n.link(where, brick.inputs["Vector"])
    n.link(brick.outputs["Color"], n.bsdf.inputs["Base Color"])
    n.set(Roughness=0.35)
    n.bump(brick.outputs["Color"], 0.5, 0.02)
    return n


def granite_mix(name):
    """Small rough granite slabs, pale and dark grey mixed, as in the temple court."""
    n = Nodes(name)
    brick = n.add("ShaderNodeTexBrick", Scale=1.0, Mortar_Size=0.004, Brick_Width=0.3, Row_Height=0.15)
    brick.inputs["Color1"].default_value, brick.inputs["Color2"].default_value = (0.10, 0.115, 0.13, 1), (0.47, 0.50, 0.53, 1)
    brick.inputs["Mortar"].default_value = (0.07, 0.075, 0.08, 1)
    brick.inputs["Bias"].default_value = 0.15
    n.link(n.coords(), brick.inputs["Vector"])
    grain = n.ramp(n.noise(28, 8), [(0.35, (0.7, 0.7, 0.72)), (0.65, (1.15, 1.15, 1.15))])
    mix = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs[0].default_value = 1
    n.link(brick.outputs["Color"], mix.inputs[6])
    n.link(grain, mix.inputs[7])
    n.link(mix.outputs[2], n.bsdf.inputs["Base Color"])
    n.set(Roughness=0.55)
    n.bump(n.noise(30, 6), 0.3, 0.01)
    return n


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
    "6d6a68": courses("slate planter", "59636d", 0.6, 0.18, 0.4).mat,
    "9fae62": grass("hedge edge", (0.03, 0.07, 0.015), (0.08, 0.15, 0.03)).mat,
    "fff3cf": emitter("garden light", (1, 0.82, 0.55), 6).mat,
}
DARK_GLASS = curtained_glass().mat
DARK_BALCONY = plaster("balcony wall", "a8977c", 0.2).mat
LIT_GLASS = lit_room("lit window", 1.5, True).mat
LIT_BALCONY = plaster("lit balcony wall", "d8c6a6", 0.1).mat
FAR_WALL = plaster("other blocks", "dccbab", 0.05).haze().mat
E_TRIM = plaster("block E piers", "6d6156", 0.1).haze().mat  # Grey taupe, as in the daylight photos.
FAR_CREAM = plaster("other blocks balcony", "e2d2b2", 0.05).haze().mat
FAR_RAIL = plain("other blocks railing", "17130f", 0.4, 0.6).haze().mat
FAR_DARK = dark_glass().haze().mat
FAR_LIT = lit_room("far window", 0.7, False).haze().mat
ALL_LIT = emitter("lit window everywhere", (1, 0.72, 0.36), 1.5).mat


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


def smooth_mesh(name, parts):
    mesh = join_parts(name, parts)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(38))
    return mesh


def vehicle_materials(name, hex_color):
    n = Nodes(name).set(Base_Color=(*linear(hex_color), 1), Roughness=0.25, Metallic=0.2, Coat_Weight=1.0, Coat_Roughness=0.03)
    return {"paint": n.mat, "glass": CAR_GLASS, "trim": CAR_TRIM, "tyre": TYRE, "rim": CAR_RIM, "alloy": CAR_ALLOY, "head": HEADLAMP, "tail": TAIL_LAMP, "plate": CAR_PLATE, "seat": CAR_TRIM}


CAR_TRIM = plain("car trim", "121316", 0.45).mat
CAR_RIM = plain("car rim", "2a2c30", 0.4, 0.5).mat
CAR_ALLOY = plain("car alloy", "b4b8bc", 0.25, 0.9).mat
CAR_PLATE = plain("car plate", "e4e4dc", 0.5).mat


def car_mesh(name, hex_color):
    mesh = smooth_mesh(name, vehicles.car(vehicle_materials(name, hex_color), tall=int(hex_color, 16) % 3 == 0))
    mesh.transform(Matrix.Diagonal((lane.SWIFT / 4.11, 1, 1, 1)))  # As long as a Swift.
    return mesh


bike_shapes = {}


def bike_at(x, y, turn, floor=0.35, paint="bike"):
    """Parks a motorbike or a scooter."""
    kind = vehicles.scooter if int(abs(x * 7 + y * 13)) % 5 < 2 else vehicles.motorbike
    if (kind, paint) not in bike_shapes:
        tone = {"bike": "8a1518", "blue": "1c2f5c", "iron": "17181b"}[paint]
        bike_shapes[kind, paint] = smooth_mesh("motorbike " + paint, kind(vehicle_materials("motorbike " + paint, tone)))
    obj = bpy.data.objects.new("motorbike", bike_shapes[kind, paint])
    obj.location, obj.rotation_euler.z = (x, y, floor), turn
    scene.collection.objects.link(obj)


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
roof_floors = [tiles("grey roof tiles", "9a9ca0").mat, *[tiles("clay roof tiles", "b48c6c").mat] * 3]
lawn = grass("roof lawn", (0.035, 0.09, 0.012), (0.08, 0.17, 0.03), 2.5).mat
SITE_MATERIALS = {
    "3b424d": plaster("asphalt", "3a3d42", 0.3, 0).haze().mat,
    "8a7668": tiles("lake edge", "9a8474").haze().mat,
    "1f6f93": plain("lake", "15241d", 0.05).haze().mat,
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
    elif kind == "ShapeGeometry" and item["color"] in ("3b424d", "8a7668", "1f6f93"):
        continue  # The road and lake as the brochure draws them; roads.py has them from the map.
    elif kind == "ShapeGeometry":
        ground = shape("ground " + item["color"], item, SITE_MATERIALS[item["color"]])
        paved.append(ground)
    elif item["material"] == "MeshBasicMaterial":
        continue  # The simple windows of the other blocks; blocka.py, blockd.py and blocke.py build theirs.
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
outlines.append(roads.BANK)

# Vegetable plots south of the club house, as in the photo.
field = [(38.8, 4.6), (76, 1.6), (84, -29), (37.5, -36)]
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

    def add(self, x, y, distance, turn=None):
        w, d = (rng.uniform(9, 20), rng.uniform(8, 16)) if turn is None else (rng.uniform(9.5, 13), rng.uniform(9, 13))
        storeys = rng.choice((1, 2, 2, 3, 3, 4, 5, 7 if distance > 350 else 3))
        h = storeys * 3.1 + 0.8
        base = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rng.uniform(0, 1.57) if turn is None else turn, 4, "Z")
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
    if (distance < 260 and covered(x, y)) or roads.near(x, y, 9) or any(inside(x, y, area) for area in roads.CLEAR):
        continue
    houses += 1
    house_spots.append((x, y))
    if distance > 230:
        far_houses.add(x, y, distance)
    else:
        # The camera passes through this ring, so each house can be hidden on its own.
        single = Houses()
        single.add(x, y, distance)
        near_houses.append(((x, y), single.build()))
# The real lanes have houses in a row on both sides.
row_houses = []
for x, y, turn in roads.frontages():
    distance = math.hypot(x, y)
    if covered(x, y) or roads.near(x, y, 5.5) or distance < 62 or any(inside(x, y, area) for area in roads.CLEAR):
        continue
    if min(math.hypot(x - a, y - b) for a, b in row_houses or [(1e9, 0)]) < 13.5 or min(math.hypot(x - a, y - b) for a, b in house_spots) < 19:
        continue
    row_houses.append((x, y))
    if distance > 230:
        far_houses.add(x, y, distance, turn)
    else:
        single = Houses()
        single.add(x, y, distance, turn)
        near_houses.append(((x, y), single.build()))
# Between the lane and Block C's wall there is no house (the user's mark on the view from gate 3, 27 December).
OPEN_GROUND = [(-113, 3), (-90, 3), (-90, 42), (-106, 42), (-111, 36)]
for house in [h for h in near_houses if inside(*h[0], OPEN_GROUND)]:
    near_houses.remove(house)
    for part in house[1]:
        bpy.data.objects.remove(part)
house_spots += row_houses
print("houses along the lanes:", len(row_houses))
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
bracket = plain("floodlight bracket", "17130f", 0.4, 0.6).mat
points = np.array(data["lamps"]).reshape(-1, 3)
for x, y, z in points:
    long_front = abs(z) > 10 or (15.5 < x < 23 and z < 0)  # The second is where the front steps back.
    outward = Vector((0, 1 if z > 0 else -1)) if long_front else Vector((1 if x > 0 else -1, 0))
    where = place(x + outward.x * 1.5, y + 0.1, z + outward.y * 1.5)
    spot = lamp("SPOT", where, 3200, WARM, spot_size=math.radians(96), spot_blend=0.9, shadow_soft_size=0.12)
    aim = place(x - outward.x * 0.6, y - 14, z - outward.y * 0.6) - where
    spot.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    # The lamp itself hangs on a bent bracket from the roof's edge.
    for name, material, out_by, up, (w, h, d) in (("bulb", bulb, -0.2, -0.13, (0.26, 0.05, 0.26)), ("bracket", bracket, -0.2, -0.06, (0.32, 0.1, 0.32)),
                                                  ("bracket", bracket, -0.6, -0.06, (0.8, 0.06, 0.06) if outward.x else (0.06, 0.06, 0.8)), ("bracket", bracket, -1.0, -0.45, (0.08, 0.9, 0.08))):
        boxes(name, [{"m": [w, 0, 0, 0, 0, h, 0, 0, 0, 0, d, 0, x + outward.x * out_by, y + up, z + outward.y * out_by, 1], "c": "ffffff"}], material)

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
        # Under the roof edge between the crowns, and along the moulding at each crown's foot.
        cap = abs(y - TOP - 1.05) < 0.02 and abs(size[1] - 0.14) < 0.01
        slab = abs(y - TOP - 0.6) < 0.02 and abs(size[1] - 0.12) < 0.01 and size[2] > 4
        foot_line = abs(y - TOP - 0.08) < 0.02 and abs(size[1] - 0.22) < 0.01
        if not (crown or ledge or cap or slab or foot_line):
            continue
        long_side = slab or size[0] > size[2]
        way = np.array([0, np.sign(z)] if long_side else [np.sign(x), 0])
        reach = (size[2] if long_side else size[0]) / 2 - 0.14
        length = (size[0] if long_side else size[2]) - (0.05 if cap or slab else 0.5)
        spot_x, spot_z = x + way[0] * reach, z + way[1] * reach
        under = y + size[1] / 2 + 0.02 if foot_line else y - size[1] / 2 - 0.025
        lines.append({"m": [length if long_side else 0.07, 0, 0, 0, 0, 0.04, 0, 0, 0, 0, 0.07 if long_side else length, 0, spot_x, under, spot_z, 1], "c": "ffffff"})
        if ledge:
            for side in (-2.1, 2.1):
                foot = (x + (side if long_side else way[0] * 0.75), 9.75, z + (way[1] * 0.75 if long_side else side))
                up = lamp("SPOT", place(*foot), 2600, WARM, spot_size=math.radians(24), spot_blend=1.0, shadow_soft_size=0.05)
                rise = place(foot[0] - way[0] * 1.1, 41, foot[2] - way[1] * 1.1) - place(*foot)
                up.rotation_euler = rise.to_track_quat("-Z", "Y").to_euler()
    boxes("led strip", lines, strip)


# Street lamps along the drive.
post_material = plain("lamp post", "2a2c30", 0.4, 0.7).mat
for x, z in ((-24, 16.4), (-8, 16.8), (7, 17.0), (24, 16.8), (33.6, 8), (31.0, -14.0), (-33, 4), (-12.7, -22.0), (1.75, -20.3), (16.7, -16.6)):
    boxes("lamp post", [{"m": [0.12, 0, 0, 0, 0, 5, 0, 0, 0, 0, 0.12, 0, x, 2.8, z, 1], "c": "ffffff"}], post_material)
    boxes("lamp head", [{"m": [0.5, 0, 0, 0, 0, 0.14, 0, 0, 0, 0, 0.3, 0, x, 5.35, z, 1], "c": "ffffff"}], emitter("lamp head", (1, 0.8, 0.52), 25).mat)
    lamp("POINT", place(x, 5.0, z), 900, (1, 0.74, 0.44), shadow_soft_size=0.2)

club_materials = {
    "stone": plaster("club stone", "d9b48e", 0.06).mat,
    "groove": plaster("club groove", "9a7a5c", 0.05).mat,
    "red": plaster("club red", "7c4238", 0.06).mat,
    "tile": plaster("club tile", "9c3a30", 0.1).mat,
    "roof": plaster("club roof", "8f8a82", 0.1).mat,
    "dark": plain("club steel", "17171a", 0.4, 0.5).mat,
    "apron": plain("club apron", "a9a59d", 0.4).mat,
    "wall": plaster("boundary wall", "cfc6b6", 0.08).mat,
    "coping": plaster("wall coping", "8d8478", 0.1).mat,
    "flood": emitter("white floodlight", (0.86, 0.92, 1.0), 40).mat,
    "granite": courses("granite", "3d4249", 0.9, 0.3, 0.35).mat,
    "bench": plaster("bench stone", "a9a295", 0.12).mat,
    "deck": tiles("pool deck", "b9ab96").mat,
    "pool": plain("pool water", "1f7f9c", 0.05).mat,
    "poolside": plain("pool edge", "dfe2df", 0.4).mat,
    "rail": plain("pool rail", "c9ced2", 0.2, 0.9).mat,
    "stepping": plain("stepping stone", "b9b4a8", 0.7).mat,
    "paving": SITE_MATERIALS["ffffff"],
    "lawn": grass("club grass", (0.04, 0.10, 0.015), (0.10, 0.19, 0.035), 2.5).mat,
}
club_materials["glow"] = emitter("side door", (1, 0.86, 0.66), 0.3).mat
club_materials["jaali"] = club_materials["stone"]
club_materials["steel"] = club_materials["dark"]
metal_letters = plain("metal letters", "e4e6e8", 0.3, 0.5).mat
before_club = set(scene.collection.objects)
clubhouse.build(boxes, club_materials, LIT_GLASS, dark_glass().mat, lamp, place,
                lambda text, size, spot, turn: emissive_text(text, size, metal_letters, spot, 0.03, turn, "C:/Windows/Fonts/arialbd.ttf"))
club_parts = list(set(scene.collection.objects) - before_club)

# The lane between Blocks D, E and F, and the drive. Whatever was planted there makes way first;
# doing it here leaves the random placing of everything else as it was.
plants = {mesh.name for mesh in TREES + PALMS + BUSHES}
for obj in list(scene.collection.objects):
    x, y = obj.location.x, obj.location.y
    if obj.data and obj.data.name in plants and (roads.near(x, y, 0.8) or walls.near(x, y, 0.7) or any(inside(x, y, area) for area in (roads.BANK, *roads.CLEAR)) or any(abs(x - a) < 8 and abs(y - b) < 8 for a, b in row_houses)):
        if obj in tall_plants:
            tall_plants.remove(obj)
        bpy.data.objects.remove(obj)
    elif obj.data and obj.data.name in plants and any(
        inside(x, y, area) for area in (lane.plot(), lane.LANE, lane.PATH, lane.BAYS, lane.GREEN, clubhouse.footprint(1), clubhouse.pool_yard(), clubhouse.forecourt(), parking.YARD, parking.PASSAGE, [clubhouse.ground(*p) for p in clubhouse.LAWN], gate3.PLAZA, gate3.WAY_IN, gate3.OUTLOOK, walls.ROUND_D, *around.WAYS)
    ):
        if obj in tall_plants:
            tall_plants.remove(obj)
        bpy.data.objects.remove(obj)
    elif obj in tall_plants and inside(x, y, parking.OUTLOOK):
        tall_plants.remove(obj)
        bpy.data.objects.remove(obj)  # It would hide the playground from the turning view.
    elif obj.name.startswith("car") and (x > WIDTH / 2 or y < -12):
        bpy.data.objects.remove(obj)  # The basement ramp and its drive are laid out in parking.py.
    elif obj.name.startswith("car") and math.hypot(x + 16, y - 16.5) < 1:
        # Parked beside the lane instead of across the ramp.
        obj.location = (-17.4, 27.5, obj.location.z)
        obj.rotation_euler.z = math.radians(78)
    elif obj.name.startswith("car") and abs(x) < WIDTH / 2 and y > 14:
        # Parked in the bays across the drive, nose out.
        x = {-6: 3.6, 2: 6.3, 12: 11.6}[round(x)]
        obj.location = (x, lane.edge(x) - 0.1 - lane.SWIFT / 2, obj.location.z)
        obj.rotation_euler.z = math.radians(-84)
lane_materials = {
    "ledge": plaster("bay edge", "dcc6a4", 0.12).mat,
    "iron": plain("lane iron", "17171a", 0.5).mat,
    "yellow": plain("bump yellow", "d9a520", 0.6).mat,
    "paving": SITE_MATERIALS["ffffff"],
    "grey setts": paving("grey setts", (1, 1, 1)).mat,
    "red setts": paving("red setts", (1.75, 0.80, 0.62)).mat,
    "grass": SITE_MATERIALS["3f6b3c"],
}
lane.build(boxes, plant, TREES, BUSHES, lane_materials)
lane.drive(boxes, add_mesh, plant, TREES, PALMS, BUSHES, lane_materials, bike_at)


car_shapes = {}


def parked(x, y, turn, color, floor=0.3):
    if color not in car_shapes:
        car_shapes[color] = car_mesh("car " + color, color)
    obj = bpy.data.objects.new("car", car_shapes[color])
    obj.location, obj.rotation_euler.z = place(x, floor, -y), turn
    scene.collection.objects.link(obj)


# The club house garden and forecourt, then the parking level and the ramp beside it.
for obj in [o for o in scene.collection.objects if o.name.startswith("ground 3f6b3c") and o.data.vertices[0].co.x > 0]:
    bpy.data.objects.remove(obj)
forecourt = clubhouse.garden(boxes, add_mesh, plant, TREES, PALMS, BUSHES, club_materials, lamp, place)
parking_materials = {
    "paving": SITE_MATERIALS["ffffff"],
    "concrete": plaster("yard concrete", "8d8982", 0.2, 0).mat,
    "coping": club_materials["coping"],
    "fence": plaster("play fence", "6f5a48", 0.12).mat,
    "render": plaster("plant room", "bfa98a", 0.12).mat,
    "roof": plaster("plant roof", "7f7a72", 0.2).mat,
    "steel": plain("pump steel", "8f979c", 0.35, 0.6).mat,
    "window": plain("plant room window", "9fc0e6", 0.2).mat,
    "room": emitter("lit plant room", (0.8, 0.9, 1.0), 1.0).mat,
    "baluster": plaster("balusters", "d8cfbd", 0.1).mat,
    "rail": plain("red railing", "6e2a22", 0.5).mat,
    "purple": plain("play purple", "3a2a8c", 0.35).mat,
    "bench": club_materials["bench"],
    "teal": plain("generator", "14706c", 0.4).mat,
    "pale": plain("pale paint", "dfe3e4", 0.5).mat,
    "rust": plain("exhaust", "6e4a34", 0.8).mat,
    "lime": plain("gym green", "3fae2a", 0.35).mat,
    "blue": plain("play blue", "27356b", 0.4).mat,
    "red": plain("play red", "b3221f", 0.35).mat,
    "orange": plain("play orange", "d8782a", 0.5).mat,
    "mirror": plain("mirror", "e8eef2", 0.03, 1.0).mat,
    "white": plaster("parking plaster", "e6e4de", 0.06).mat,
    "slate": courses("slate", "4b535c", 0.6, 0.18, 0.3).mat,
    "granite": club_materials["granite"],
    "ribbed": courses("ribbed stone", "55585b", 1.4, 0.06, 0.75).mat,
    "marble": plain("black marble", "1d2024", 0.08).mat,
    "setts": courses("setts", "55575c", 0.24, 0.16, 0.6, flat=True).mat,
    "inside": emitter("lit lobby", (0.95, 0.97, 1.0), 1.6).mat,
    "frame": plain("white frame", "eceff1", 0.3).mat,
    "downlight": emitter("downlight", (1, 0.97, 0.9), 30).mat,
    "tank": plain("water tank", "1b55b8", 0.35).mat,
    "tube": emitter("tube", (0.95, 0.98, 1.0), 9).mat,
    "sign": plain("blue sign", "1c3fae", 0.4).mat,
    "wall": plaster("ramp wall", "d5c4a6", 0.08).mat,
    "lattice": plain("red lattice", "8a3a2c", 0.7).mat,
    "shade": plain("lattice shade", "241310", 0.9).mat,
    "line": plain("bay line", "e8e6dc", 0.6).mat,
    "yellow": lane_materials["yellow"],
    "iron": lane_materials["iron"],
}
for x in (-21.6, -11.6, -7.4, 2.8, 7.1):  # The planters along the right side, green again after the clearing above.
    for i in range(6):
        plant(BUSHES[i % 3], x - 1.6 + i * 0.64, 0.95, DEPTH / 2 + 0.7, rng.uniform(0.5, 0.8))
for x in (-21.6, -11.6, -7.4, 2.8, 7.1):  # And those along the lane.
    for i in range(6):
        plant(BUSHES[i % 3], x - 1.6 + i * 0.64, 0.95, -DEPTH / 2 - 0.7, rng.uniform(0.5, 0.8))
for i, (x, y) in enumerate(((15.2, 11.1), (15.7, 11.1), (16.15, 10.8), (16.2, 10.1), (16.25, 9.4), (16.4, 8.7), (16.3, 7.9), (17.0, 7.6), (17.6, 7.2), (16.4, 7.2))):  # The planter round the step.
    plant(BUSHES[i % 3], x, 0.7, -y, 0.42 + 0.06 * (i % 4))

def octagon_tiles():
    """Beige tiles, each with an eight-sided ring and a small star, as in the driveways under Block F."""
    n = Nodes("octagon tiles")
    square = n.add("ShaderNodeVectorMath", operation="FRACTION")
    n.link(n.coords((1 / 0.45, 1 / 0.45, 1)), square.inputs[0])
    split = n.add("ShaderNodeSeparateXYZ")
    n.link(square.outputs[0], split.inputs[0])

    def math_node(operation, a, b):
        node = n.add("ShaderNodeMath", operation=operation)
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                n.link(value, socket)
        return node.outputs[0]

    u, v = (math_node("ABSOLUTE", math_node("SUBTRACT", split.outputs[axis], 0.5), 0) for axis in "XY")
    square_out = math_node("MAXIMUM", u, v)
    eight = math_node("MAXIMUM", square_out, math_node("MULTIPLY", math_node("ADD", u, v), 0.7071))
    pale, mid, dark = linear("c9b79d"), linear("a08c74"), linear("6f6052")
    ring = n.ramp(eight, [(0, dark), (0.05, dark), (0.06, pale), (0.17, pale), (0.18, mid), (0.23, mid), (0.24, pale), (0.37, pale), (0.38, dark), (0.42, dark), (0.43, pale)])
    grout = n.ramp(square_out, [(0.488, (1, 1, 1)), (0.494, (0.45, 0.42, 0.38))])
    mix = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs[0].default_value = 1
    n.link(ring, mix.inputs[6])
    n.link(grout, mix.inputs[7])
    n.link(mix.outputs[2], n.bsdf.inputs["Base Color"])
    return n.set(Roughness=0.22)


def veined_marble():
    """Dark green-grey marble with long white streaks, polished."""
    n = Nodes("veined marble").set(Roughness=0.06)
    veins = n.add("ShaderNodeTexNoise", Scale=2.2, Detail=9, Distortion=1.4)
    n.link(n.coords((0.5, 3.2, 1)), veins.inputs["Vector"])
    n.link(n.ramp(veins.outputs[0], [(0.40, (0.012, 0.017, 0.016)), (0.55, (0.035, 0.045, 0.042)), (0.64, (0.11, 0.125, 0.115)), (0.72, (0.34, 0.34, 0.31))]), n.bsdf.inputs["Base Color"])
    return n


def clear_glass():
    """Thin glass you can see through, without the cost of real refraction."""
    n = Nodes("clear glass").set(Base_Color=(0.02, 0.025, 0.028, 1), Roughness=0.02)
    through = n.add("ShaderNodeBsdfTransparent", Color=(0.93, 0.96, 0.95, 1))
    facing = n.add("ShaderNodeFresnel", IOR=1.45)
    # Seen from behind, a face would turn into a black mirror at a slant, as if one were inside the glass.
    behind = n.add("ShaderNodeMath", operation="MULTIPLY_ADD")
    behind.inputs[1].default_value, behind.inputs[2].default_value = 1 / 1.45 - 1.45, 1.45
    n.link(n.add("ShaderNodeNewGeometry").outputs["Backfacing"], behind.inputs[0])
    n.link(behind.outputs[0], facing.inputs["IOR"])
    mix = n.add("ShaderNodeMixShader")
    n.link(facing.outputs[0], mix.inputs[0])
    n.link(through.outputs[0], mix.inputs[1])
    n.link(n.bsdf.outputs[0], mix.inputs[2])
    n.link(mix.outputs[0], n.output.inputs["Surface"])
    return n


floor_materials = {
    **{name: parking_materials[name] for name in ("slate", "granite", "ribbed", "marble", "setts", "frame", "coping", "sign", "iron", "red", "teal", "shade")},
    "white": plaster("indoor plaster", "e4e2da", 0.05).mat,
    "skirt": plain("column skirting", "a08f7c", 0.4).mat,
    "bay floor": tiles("bay floor tiles", "b9a88f").set(Roughness=0.3).mat,
    "octagons": octagon_tiles().mat,
    "veined": veined_marble().mat,
    "slate edge": plain("slate edge", "2c3238", 0.3).mat,
    "black tile": plain("indoor black tile", "15161a", 0.15).mat,
    "dark ribs": courses("dark ribbed stone", "3a3733", 1.4, 0.05, 0.7).mat,
    "lift stone": plaster("lift stone", "6a7075", 0.18, 0).set(Roughness=0.35).mat,
    "steel": plain("brushed steel", "aeb2b5", 0.28, 0.9).mat,
    "ochre": plaster("yellow cover back", "b98025", 0.05).mat,
    "ochre light": plain("yellow cover", "e0a83c", 0.45).mat,
    "brown trim": plain("yellow cover frame", "4a3628", 0.4).mat,
    "glow strip": emitter("indoor warm strip", (1, 0.72, 0.4), 9).mat,
    "cream": plaster("ground floor cream", "cdbc9c", 0.08).mat,
    "mould": plaster("window mould", "7d6a52", 0.12).mat,
    "soil": plain("planter soil", "2a2119", 0.9).mat,
    "end brick": courses("Block F end brick", "6e5049", 0.23, 0.075, 0.45).mat,
    "red screen": plain("Block F red screen", "8d2b25", 0.5).mat,
    "end grey": plaster("Block F end wall", "8b8178", 0.1).mat,
    "purple": plain("indoor purple panel", "3a2b45", 0.3).mat,
    "brown": plain("indoor brown panel", "3d2a24", 0.35).mat,
    "wood": plain("desk wood", "4a2618", 0.4).mat,
    "pane": dark_glass().mat,
    "clear": clear_glass().mat,
    "lit pane": emitter("indoor pane", (0.86, 0.92, 1.0), 0.9).mat,
    "tube": emitter("indoor tube", (0.95, 0.98, 1.0), 9).mat,
    "cove": emitter("indoor cove", (0.86, 0.88, 1.0), 6).mat,
    "downlight": emitter("indoor downlight", (1, 0.97, 0.9), 30).mat,
}

corners = turn_settings["tower"]["corners"]


def fit_tower(objects):
    """Gives Block F and what belongs to it their true shape. Shared shapes, such as cars, only move."""
    bpy.context.view_layer.update()
    for obj in objects:
        if obj.type == "MESH" and obj.data.users == 1 and obj.matrix_world == Matrix.Identity(4):
            for vertex in obj.data.vertices:
                vertex.co.x, vertex.co.y = parking.fit(vertex.co.x, vertex.co.y, corners)
        else:
            x, y = obj.location.x, obj.location.y
            (x1, y1), (x2, y2) = parking.fit(x - 0.5, y, corners), parking.fit(x + 0.5, y, corners)
            obj.location.x, obj.location.y = parking.fit(x, y, corners)
            if obj.rotation_mode == "XYZ" and obj.type != "LIGHT":
                obj.rotation_euler.z += math.atan2(y2 - y1, x2 - x1)


def on_tower(obj):
    corner = [obj.matrix_world @ Vector(c) for c in obj.bound_box] if obj.type != "LIGHT" else [obj.location]
    return max(abs(c.x) for c in corner) < 26.8 and max(abs(c.y) for c in corner) < 14.5 and not obj.name.startswith(("ground", "land", "lane", "drive", "bays", "band", "forecourt"))


bpy.context.view_layer.update()
fit_tower([obj for obj in scene.collection.objects if on_tower(obj)])
for i in range(12):  # Greenery in the planters that step down beside the ramp.
    x, y = parking.fit(24.15, 2.95 - i // 3 * 1.7 - i % 3 * 0.55, corners)
    plant(BUSHES[i % 3], x, 1.0 - i // 3 * 0.09, -y, rng.uniform(0.42, 0.55))
already = set(scene.collection.objects)
parking.right_side(boxes, add_mesh, plant, TREES, PALMS, BUSHES, parking_materials, lamp, place, parked)
for obj in set(scene.collection.objects) - already:
    obj.location.y += parking.NEARER
already = set(scene.collection.objects)
parking.build(boxes, add_mesh, parking_materials, lamp, place)
outdoors = set(scene.collection.objects)
groundfloor.build(boxes, add_mesh, floor_materials, lamp, place, parked, bike_at)
for obj in set(scene.collection.objects) - outdoors:
    if obj.type == "LIGHT":
        obj.data["indoors"] = True  # These stay on all day.


for i in range(24):  # Small shrubs in the planter at Block F's end.
    plant(BUSHES[i % 3], -24.25 + 0.18 * (i % 2 * 2 - 1), 0.98, 2.7 - i * 0.54, 0.34 + 0.05 * (i * 7 % 4))
fit_tower(set(scene.collection.objects) - already)


def cut_out(obj, hole):
    """Removes an area from a flat surface. hole: its corners, anticlockwise, with no inward corner."""
    hole = [Vector((x, y, 0)) - Vector((*obj.location.xy, 0)) for x, y in hole]
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    for a, b in zip(hole, hole[1:] + hole[:1]):
        bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces], plane_co=a, plane_no=(b.y - a.y, a.x - b.x, 0))
    outline = [(p.x, p.y) for p in hole]
    gone = [f for f in mesh.faces if inside(f.calc_center_median().x, f.calc_center_median().y, outline)]
    bmesh.ops.delete(mesh, geom=gone, context="FACES")
    mesh.to_mesh(obj.data)
    mesh.free()


for obj in list(scene.collection.objects):
    if obj == forecourt or obj.name.startswith(("land", "ground ffffff", "side drive")):
        for west, east, south, north in (parking.PIT, parking.PIT_SIDE):
            cut_out(obj, [parking.fit(x, y, corners) for x, y in ((west, south), (east, south), (east, north), (west, north))])
    if obj.name.startswith(("land", "ground ffffff")):
        cut_out(obj, around.basement())
    if obj.name.startswith("land"):
        cut_out(obj, roads.LAKE[::-1])  # The steps go down to the water.
    if obj.name.startswith("ground ffffff"):
        # The paving on the plan reaches past today's boundary walls: along the drive and round the club house.
        cut_out(obj, [(-9.8, -30), (34, -30), (34, -19.1), (-9.8, -19.1)])
        cut_out(obj, [walls.ROUND_D[0], walls.ROUND_D[1], (-60, 84), (-67, 55)])  # Past the wall on Block D's side facing gate 3.
        cut_out(obj, [(33, -30), (75, -30), (75, -5.0), (36.8, -1.6), (34.9, -8.5), (33, -16)])
        # And past the wall by the lake: cut along the wall, then everything on the lake's side goes.
        shift = Vector((*obj.location.xy, 0))
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        for (x1, y1), (x2, y2) in zip(roads.DRIVE_WALL, roads.DRIVE_WALL[1:]):
            if math.hypot(x2 - x1, y2 - y1) > 0.01:
                bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces], plane_co=Vector((x1, y1, 0)) - shift, plane_no=(y2 - y1, x1 - x2, 0))
        lakeside = [*roads.DRIVE_WALL, roads.LAKE_MIDDLE]
        bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if inside(f.calc_center_median().x + shift.x, f.calc_center_median().y + shift.y, lakeside)], context="FACES")
        mesh.to_mesh(obj.data)
        mesh.free()


sign_ink = plain("block sign", "17120e", 0.5).mat
already = set(scene.collection.objects)
gate3.build(boxes, add_mesh, plant, PALMS, BUSHES, {
    "iron": lane_materials["iron"],
    "skirting": plaster("dark stone", "4a4541", 0.12).mat,
    "stone": tiles("stone panels", "b3aa98").mat,
    "marble": plaster("temple stone", "e9cdc2", 0.05).mat,
    "door": plain("temple door", "7d4a22", 0.45).mat,
    "panel wood": plain("temple door carving", "a87340", 0.45).mat,
    "granite": parking_materials["granite"],
    "shrine": emitter("temple shrine", (1, 0.76, 0.42), 1.6).mat,
    "gold": plain("temple gold", "c98a34", 0.35, 0.6).mat,
    "temple glow": emitter("temple lamp", (1, 0.60, 0.14), 5).mat,
    "plaza": tiles("temple steps", "b9b0a2").mat,
    "ledge": plaster("block c ledge", "4a4541", 0.12).mat,
    "red": plaster("grooved panel", "8f4a3c", 0.08).mat,
    "street": plaster("lane concrete", "8d877e", 0.3, 0).haze().mat,
    "paving": lane_materials["paving"],
    "bay": emitter("parking bay", (1, 0.95, 0.86), 0.55).mat,
    "E bay": emitter("parking bay", (1, 0.95, 0.86), 0.55).mat,
    "E wall": FAR_CREAM,
    "E lit": LIT_GLASS,
    "E trim": E_TRIM,
    "E rails": FAR_RAIL,
    "E frame": plain("far frame", "d9d6cf", 0.4).mat,
    "E ac": plain("far cooler", "cfd2d4", 0.5).mat,
}, dark_glass().mat, FAR_LIT, lamp, bulb, lambda text, size, spot, turn, **font: emissive_text(text, size, sign_ink, spot, 0.03, turn, **font), parked, place)
# Everything standing there comes and goes with its block, so nothing is left hanging in the air
# in the views where Block C or E would stand in front of the tower.
for obj in set(scene.collection.objects) - already:
    if obj.name.startswith(("gate bay", "gate red", "gate ledge")):
        block_parts[2].append(obj)
    elif obj.get("block") == 3 or obj.name.startswith("gate D"):
        block_parts[3].append(obj)
    elif not (obj.name.startswith(("street", "entrance", "car")) or obj.data.name in plants):
        block_parts[4].append(obj)

# Blocks C and E begin above an open parking level; the walls of the closed rooms are in around.py.
for solid in (block_parts[2][0], block_parts[3][0], block_parts[4][0]):
    for vertex in solid.data.vertices:
        if vertex.co.z < 0.5:
            vertex.co.z = around.BASE
around_materials = {
    **floor_materials,
    **{name: parking_materials[name] for name in ("red", "orange", "mirror", "yellow", "coping")},
    "E plaster": FAR_CREAM,
    "paving": SITE_MATERIALS["ffffff"],
    "panel": plaster("rough cream panel", "cdbd9f", 0.3).mat,
    "brown": plaster("brown plaster", "66574a", 0.1).mat,
    "post": plain("dark window surround", "2b2724", 0.5).mat,
    "dark stone": plaster("dark foot", "4a4541", 0.12).mat,
    "kerb": plaster("hedge kerb", "8a857c", 0.15).mat,
    "soil": plaster("soil", "2e2118", 0.4).mat,
    "slab stone": courses("grey slabs", "a09b92", 0.62, 0.3, 0.6).mat,
    "ribs": courses("thin stone ribs", "a89a7e", 1.6, 0.035, 0.35).mat,
    "cream ribs": courses("cream stone ribs", "d3c4a0", 1.8, 0.035, 0.45).mat,
    "cream brick": courses("dark pier brick", "5a4238", 0.3, 0.09, 0.4).mat,
    "wall stone": courses("grey wall stone", "8f897f", 0.6, 0.16, 0.6).mat,
    "mosaic": tiles("basin mosaic", "3c3834").mat,
    "path": granite_mix("temple path granite").mat,
    "lawn": lawn,
    "red brick": courses("red brick posts", "9c3f2c", 0.24, 0.075, 0.5).mat,
    "runner": plaster("temple runner", "4b443d", 0.1).mat,
    "bench wood": plain("bench slats", "b98d5a", 0.5).mat,
    "pink": tiles("pink brick", "a8674c").mat,
    "clay": tiles("cottage roof", "a8432f").mat,
    "red post": plaster("red posts", "a8432f", 0.1).mat,
    "pot": plaster("pink pot", "cf9d96", 0.1).mat,
    "trunk": plaster("tree trunk pipe", "56302a", 0.3).mat,
    "waste green": plain("wet waste sign", "2f7d3f", 0.5).mat,
    "waste blue": plain("dry waste sign", "2348a0", 0.5).mat,
    "concrete": plaster("bare concrete wall", "85827b", 0.35).mat,
    "frond": plain("areca leaves", "4f7f1f", 0.5).mat,
    "cover": plaster("drain cover", "4d4f52", 0.3).mat,
    "cover edge": plain("drain cover edge", "1c1c1e", 0.6).mat,
    "lit room": lit_room("room behind a window", 0.8, True).mat,
    "lantern": emitter("lantern", (1, 0.58, 0.13), 2.6).mat,
    "glow": emitter("wall lamp", (1, 0.82, 0.55), 30).mat,
}
sign_white = plain("sign letters", "f1f1ec", 0.4).mat
outdoors = set(scene.collection.objects)
around.build(boxes, add_mesh, plant, TREES, PALMS, BUSHES, around_materials, lamp, place,
             lambda text, size, spot, turn: emissive_text(text, size, sign_white, spot, 0.004, turn), parked, bike_at)
parked(lane.FIRST + 2.6, lane.edge(lane.FIRST) - 1.7, 0.0, "1c2f6c")  # The Swift along the red strip's near end.
blockd.build(boxes, add_mesh, plant, PALMS, BUSHES, {
    **{name: around_materials[name] for name in ("frame", "bay floor", "white", "skirt", "shade", "iron", "red", "pot", "glow", "paving")},
    "cream": FAR_CREAM, "trim": plaster("block D trim", "65513f", 0.1).haze().mat, "brown": plaster("block D piers", "5b4d42", 0.1).haze().mat,
    "cap": plaster("roof coping", "857b6d", 0.12).haze().mat, "slab": plaster("roof slab", "a8a297", 0.25).haze().mat,
    "terrace": tiles("block D terrace", "9d8578").mat, "glass": DARK_GLASS, "lit": LIT_GLASS,
}, place, lambda text, size, spot, turn: emissive_text(text, size, sign_ink, spot, 0.03, turn), parked, lamp)
for obj in set(scene.collection.objects) - outdoors:
    for letter, block in (("C", 2), ("D", 3), ("E", 4)):
        if obj.name.startswith(letter + " ") or obj.get(letter):
            block_parts[block].append(obj)
        if obj.get(letter) and obj[letter] != "night":
            obj.data["indoors"] = True

roads.build(boxes, add_mesh, plant, TREES, PALMS, BUSHES, {
    "asphalt": SITE_MATERIALS["3b424d"],
    "panel": club_materials["wall"],
    "granite": parking_materials["slate"],
    "grass": grass("bank grass", (0.03, 0.055, 0.018), (0.075, 0.095, 0.035), 0.12).haze().mat,
    "ledger": courses("split stone", "938d7f", 0.23, 0.045, 0.38).mat,
    "drive setts": paving("drive setts", turn=roads.WAY_1).mat,
    "cut metal": plaster("pale cut metal", "ddd6c6", 0.05).mat,
    "post grey": plain("number plate", "a9b0b3", 0.4).mat,
    "promenade": courses("lake walk", "8a7a68", 0.2, 0.1, 0.7, True).haze().mat,
    "tread": plaster("red lake steps", "8f3f3a", 0.3).haze().mat,
    "riser": plaster("cream lake steps", "d9cda4", 0.35).haze().mat,
    "mud": plaster("lake shore", "3b352a", 0.5).haze().mat,
    "mural": painting("lake murals", os.path.join(here, "murals.jpg")).mat,
    "water": SITE_MATERIALS["1f6f93"],
    "paving": SITE_MATERIALS["ffffff"],
    "street": plaster("road concrete", "8d877e", 0.3, 0).haze().mat,
    "dirt": plaster("road dust", "8a7458", 0.35, 0).haze().mat,
    "line": plain("road line", "d9d6cc", 0.7).mat,
    "kerb": club_materials["coping"],
    "iron": lane_materials["iron"],
    "pole": plaster("concrete pole", "8f8b84", 0.2).mat,
    "post": plaster("blue post", "3f86b8", 0.12).mat,
    "clad": courses("gate cladding", "8a7768", 1.2, 0.18, 0.3).mat,
    "pier": plaster("gate pillar", "b9b1a3", 0.06).mat,
    "groove": plaster("gate groove", "5a4638", 0.08).mat,
    "brown": plaster("gate top", "5b4334", 0.08).mat,
    "stone": courses("gate stone", "b8a888", 0.4, 0.15, 0.5).mat,
    "slate": parking_materials["slate"],
    "skirting": plaster("gate skirting", "4a4541", 0.12).mat,
    "clay": tiles("clay hut roof", "a8432f").mat,
    "gate green": plain("green gate", "16382c", 0.45, 0.2).mat,
    "glass": dark_glass().mat,
    "lamp": emitter("lane lamp", (1, 0.8, 0.52), 25).mat,
    "glow dim": emitter("guard room", (0.86, 0.92, 1.0), 1.2).mat,
    "glow": emitter("gate light", (1, 0.86, 0.66), 14).mat,
    "red": parking_materials["red"],
    "white": parking_materials["white"],
    **{"paint " + name: plaster("wall " + name, tone, 0.15).mat for name, tone in (
        ("blue", "5b93b5"), ("green", "6f9c6a"), ("cream", "d8cba8"), ("ochre", "c79a4e"), ("pink", "c08a86"))},
}, lamp, parked, lambda text, size, spot, turn, ink=None: emissive_text(text, size, sign_ink if ink else metal_letters, spot, 0.004 if ink else 0.03, turn, "C:/Windows/Fonts/arialbd.ttf"), place)

for obj in [o for o in scene.collection.objects if o.name.startswith("road bank")]:
    cut_out(obj, roads.BANK[::-1])  # The grass beside Pragati Path ends at the lake's walk.

block_a = {
    "plaster": plaster("blocks A and B", "e2cfab", 0.06).haze().mat, "tan": plaster("A frames", "704f38", 0.06).haze().mat,
    "tan wall": plaster("A lower corner", "94704f", 0.15).haze().mat, "rust": plaster("A recess", "846757", 0.16).haze().mat,
    "trim": plaster("A mouldings", "4d3a32", 0.06).haze().mat, "ribs": plaster("A ribbed strip", "5a3a34", 0.08).haze().mat,
    "rib edge": plain("A rib edges", "3a2724", 0.7).haze().mat, "back": plaster("A balcony wall", "c9b594", 0.08).haze().mat,
    "dark": plain("A window frames", "2a2320", 0.45).haze().mat, "iron": FAR_RAIL, "glass": DARK_GLASS, "lit": LIT_GLASS,
    "led": strip, "bulb": bulb, "bracket": bracket,
    "shade": plain("A shade", "15120f", 0.8).haze().mat, "white": around_materials["white"], "skirt": around_materials["skirt"],
    "bay floor": around_materials["bay floor"], "cover cloth": plaster("car cover", "3a3b3f", 0.2).mat,
    "shutter": plain("shutter", "8d9296", 0.45, 0.5).mat, "tank": plain("roof tank", "1b1c1f", 0.5).haze().mat,
    "roof": plaster("A roof", "a39a8c", 0.3).haze().mat,
    **{f"board {i}": plaster(f"shop board {i}", tone, 0.05).mat for i, tone in enumerate(("2f3a36", "5b2f2a", "2b3445"))},
    "awning a": plaster("awning light", "d9cdb8", 0.12).mat, "awning b": plaster("awning dark", "a88f78", 0.12).mat,
}
block_a |= {  # Block B's raised end and the generator behind it.
    "setts": paving("B slope setts", turn=roads.WAY_1).mat, "slate": parking_materials["slate"], "red": parking_materials["red"],
    "generator": plain("generator white", "dfe0da", 0.5).mat, "generator blue": plain("generator blue", "2b4f94", 0.45).mat,
    "generator green": plain("generator green", "2f8f5f", 0.5).mat,
}
block_a["blind"] = plain("green blind", "2f6b3a", 0.7).haze().mat
for obj in [o for o in block_parts[2] if not (o.name.startswith("C ") or o.get("C"))]:  # Block C's old walls; its parking level stays.
    block_parts[2].remove(obj)
    bpy.data.objects.remove(obj)
for block, outline, options in ((0, blocka.A, {"faces": blocka.A_SIDES}), (1, blocka.B, {"faces": blocka.B_SIDES, "floors": 6, "split": 3})):
    bpy.data.objects.remove(block_parts[block][0])
    already = set(scene.collection.objects)
    blocka.build("AB"[block], outline, boxes, add_mesh, plant, PALMS, BUSHES, block_a, lamp, place,
                 lambda text, size, spot, turn: emissive_text(text, size, sign_ink, spot, 0.03, turn), parked, shops=block == 0, **options)
    block_parts[block][:] = set(scene.collection.objects) - already
    for obj in block_parts[block]:
        if obj.type == "LIGHT" and not obj.get("night"):
            obj.data["indoors"] = True
block_words = lambda text, size, spot, turn: emissive_text(text, size, sign_ink, spot, 0.03, turn)
for block, outline, options in (
    (2, blocka.C, {"split": 3, "faces": blocka.C_SIDES}),
    (3, [gate3.ground(*p) for p in (blockd.LEFT, blockd.RIGHT, blockd.FAR_RIGHT, blockd.FAR_LEFT)], {"faces": (None, "long", "short", None), "whole": False}),
):
    already = set(scene.collection.objects)
    blocka.build("ABCD"[block], outline, boxes, add_mesh, plant, PALMS, BUSHES, block_a, lamp, place, block_words, parked, floors=6, **options)
    block_parts[block] += set(scene.collection.objects) - already
# Block E's five other sides, its roof and the lights Block F has, wherever its front has none yet.
e_ring = block_shapes["E"]["corners"]
already = set(scene.collection.objects)
blocke.build(e_ring, boxes, {
    "wall": FAR_CREAM, "trim": E_TRIM, "cap": plaster("E roof edge", "5b5149", 0.08).haze().mat, "back": block_a["back"], "glass": DARK_GLASS,
    "lit": LIT_GLASS, "rails": FAR_RAIL, "dark": block_a["dark"], "white": plain("E white frames", "e4e2dc", 0.4).haze().mat,
    "ac": plain("far cooler", "cfd2d4", 0.5).mat, "frosted": FAR_LIT, "led": strip,
}, lamp, place)
block_parts[4] += set(scene.collection.objects) - already
already = set(scene.collection.objects)
standing = [tuple(o.location)[:2] for o in block_parts[4] if o.type == "LIGHT" and o.data.type == "SPOT"]
e_lights = {}


def e_box(material, x, y, turn, wide, deep, low, high):
    c, s = math.cos(turn), math.sin(turn)
    e_lights.setdefault(material, []).append({"m": [c * wide, 0, -s * wide, 0, 0, high - low, 0, 0, -s * deep, 0, -c * deep, 0, x, (low + high) / 2, -y, 1], "c": "ffffff"})


lights.tall_block([blocka.Side(a, b, -1, e_box) for a, b in zip(e_ring, e_ring[1:] + e_ring[:1])], gate3.TOP, lamp, place, standing)
for part, items in e_lights.items():
    boxes(f"E {part}", items, block_a[part])
block_parts[4] += set(scene.collection.objects) - already
for obj in [o for o in tall_plants if any(inside(o.location.x, o.location.y, area) for area in (blocka.around(blocka.A, 2.5), blocka.around(blocka.B, 2.0), *roads.PAVED))]:
    tall_plants.remove(obj)
    bpy.data.objects.remove(obj)

walls.build(boxes, {"wall": club_materials["wall"], "coping": club_materials["coping"], "base": plaster("wall base", "6b645c", 0.12).mat})

# The paving stands above the ground, so it gets solid edges.
for obj in scene.collection.objects:
    if obj.name.startswith(("ground ffffff", "entrance", "road square", "road apron")):
        solid = obj.modifiers.new("edge", "SOLIDIFY")
        solid.thickness, solid.offset = 0.28, -1 if obj.data.polygons[0].normal.z > 0 else 1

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
render.use_persistent_data = not os.environ.get("LEAN")  # LEAN: lets go of the scene after every picture, for a PC short of memory.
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
for backend in () if os.environ.get("NO_GPU") else os.environ.get("GPU", "CUDA,OPTIX").split(","):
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

turning = None  # The block being circled, if any.
BLOCK_ROOMS = {}


def light_rooms(glass):
    """Puts one kind of glass in every window of Block F, or of the block being circled."""
    if turning is None:
        switchable.data.materials[0] = glass
        return
    for obj, dark in BLOCK_ROOMS[turning]:
        obj.data.materials[0] = ALL_LIT if glass is LIT_GLASS else dark


whole_day = None
if look == "hours":
    import hours

    fixed_sun = True
    whole_day = hours.Day(scene, dusk, int(samples), (DARK_GLASS, LIT_GLASS), light_rooms, progress)
    switchable.lightgroup = "rooms"
else:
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


def clear_the_way(flight=None):
    """Hides the same trees and houses in every flight, so none vanish halfway."""
    look_from(math.radians(turn_settings["startAngle"]))
    show_blocks([1] * len(block_parts), faded=True)
    lines = [(Vector(views["blocks"]["Club"]["position"]), Vector(views["blocks"]["Club"]["target"]))]  # The one place with a flight.
    if flight == "Club":
        spot = Vector(views["blocks"]["Club"]["target"])
        # Trees right outside its wall would cover the ground floor from one side or another.
        for obj in tall_plants:
            if obj.data not in PALMS and obj.location.x > 30 and (obj.location - spot).to_2d().length < 30:
                obj.hide_render = True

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


def round_club(i):
    """View i of the circle round the club house; view 0 is where its flight lands.

    What stands in the way is hidden from the camera only, so its shadows stay put all the way round.
    """
    spot = views["blocks"]["Club"]
    middle, offset = Vector(spot["target"]), Vector(spot["position"]) - Vector(spot["target"])
    where = middle + Matrix.Rotation(math.tau * i / spot["frames"], 3, "Z") @ offset
    set_pose((where, (middle - where).to_track_quat("-Z", "Y"), 36 * spot["lens"], 0.0))
    ahead = (middle - where).to_2d()
    reach = ahead.length
    ahead.normalize()

    def unseen(x, y, spread):
        """Nearer than the garden and inside the picture."""
        away = Vector((x, y)) - where.to_2d()
        depth, side = away.dot(ahead), abs(away.dot(Vector((ahead.y, -ahead.x))))
        return -spread < depth < reach - 20 and side < max(depth, 0) * 0.55 + spread

    for obj in tall_plants:
        obj.visible_camera = not unseen(obj.location.x, obj.location.y, 4 * obj.scale.z)
    for (x, y), parts in near_houses:
        for obj in parts:
            obj.visible_camera = not unseen(x, y, 11)
    # Block F stands inside the circle's west side; it leaves the picture before it goes.
    behind = (where - middle).to_2d().dot(middle.to_2d()) > 0
    for obj in tower_parts:
        obj.visible_camera = behind


def gather_neighbours():
    """What may stand between the camera and Blocks A to E: a name, an outline, a height and the objects."""
    bpy.context.view_layer.update()
    # The temple and the name wall came with Block E's front, but they stay when it goes.
    temple = Vector(gate3.ground(*gate3.TEMPLE))
    staying = ("gate plaza", "gate marble", "gate door", "gate gold", "gate temple glow", "gate stone", "gate skirting", "spire", "finial")

    def stays(obj):
        return obj.name.startswith(staying) or (obj.type == "LIGHT" and (obj.location.to_2d() - temple).length < 5) or (obj.type == "FONT" and "BLOCK" not in obj.data.body)

    kept = [o for o in block_parts[4] if stays(o) and not o.name.startswith(("gate stone", "gate skirting")) and o.type != "FONT"]
    pots = [o for o in scene.objects if o.type == "MESH" and o.data.name in plants and o.location.z > 2.5]
    found = []
    for i, (name, shape) in enumerate(block_shapes.items()):
        ring = np.array(shape["corners"])
        wider = ring.mean(0) + (ring - ring.mean(0)) * 1.2
        own = [o for o in block_parts[i] if name != "E" or not stays(o)]
        own += [o for o in pots if o not in own and within(np.array(o.location)[None, :2], wider)[0]]  # Plants on its balconies and terraces.
        found.append((name, ring, 4.5 + shape["floors"] * shape["floorHeight"], own))
    found.append(("temple", np.array([(temple.x + a, temple.y + b) for a, b in ((-3, -3), (3, -3), (3, 3), (-3, 3))]), 11.0, kept))
    roof_garden = [o for o in scene.objects if o.type == "MESH" and o.data.name in plants and abs(o.matrix_world.translation.x) < 29
                   and abs(o.matrix_world.translation.y) < 14.5 and o.matrix_world.translation.z > 3]
    found.append(("F", np.array(turn_settings["tower"]["corners"]), 44.0, find_tower() + roof_garden))

    def around(parts):
        parts = [o for o in parts if o.type != "LIGHT"]
        corners = np.array([obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box])
        (x1, y1, _), (x2, y2, top) = corners.min(0), corners.max(0)
        return np.array([(x1, y1), (x2, y1), (x2, y2), (x1, y2)]), float(top)

    found.append(("Club", *around([o for o in club_parts if o.type == "MESH" and o.dimensions.z > 5]), club_parts))
    for (x, y), parts in near_houses:
        found.append(("house", *around(parts), parts))
    for obj in tall_plants:
        found.append(("tree", *around([obj]), [obj]))
    return found


def within(points, outline):
    """Which points lie inside an outline; points may have any number of leading dimensions."""
    x, y = points[..., 0], points[..., 1]
    result = np.zeros(x.shape, bool)
    for (x1, y1), (x2, y2) in zip(outline, np.roll(outline, -1, 0)):
        if y1 != y2:
            result ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return result


def round_block(name, i):
    """View i of the circle round one of Blocks A to E.

    Whatever stands before the block is taken away.
    """
    spot = views["blocks"][name]
    middle, offset = Vector(spot["target"]), Vector(spot["position"]) - Vector(spot["target"])
    where = middle + Matrix.Rotation(math.tau * i / spot["frames"], 3, "Z") @ offset
    set_pose((where, (middle - where).to_track_quat("-Z", "Y"), 36 * spot["lens"], 0.0))
    eye, ahead = np.array(where), np.array((middle - where).to_2d().normalized())
    outline, tall = np.array(block_shapes[name]["corners"]), 3 + block_shapes[name]["floors"] * block_shapes[name]["floorHeight"]
    edges = np.concatenate([a + (b - a) * np.linspace(0, 1, 12, False)[:, None] for a, b in zip(outline, np.roll(outline, -1, 0))])
    goals = np.concatenate([np.c_[edges, np.full(len(edges), z)] for z in (3.5, tall / 2, tall)])
    steps = np.linspace(0, 0.97, 90)[:, None, None]
    lines = eye + (goals - eye) * steps
    front = ((edges - eye[:2]) @ ahead).min()
    aside = np.array((ahead[1], -ahead[0]))
    for other, shape, height, parts in NEIGHBOURS:
        if other == name:
            hidden = False
        else:
            away = shape - eye[:2]
            depth, side = away @ ahead, np.abs(away @ aside)
            pictured = ((depth > 0) & (side < np.maximum(depth, 0) * 0.55 + 8)).any()
            if other in ("house", "tree"):  # Houses and trees go as soon as they stand on the near side.
                hidden = pictured and depth.min() < front - 3
            else:
                blocked = (within(lines, shape) & (lines[..., 2] < height)).any(0).mean()
                hidden = blocked > 0.04 or (pictured and depth.min() < front * 0.6) or np.linalg.norm(away, axis=1).min() < 14
            if other == "temple":  # Low enough to look over, but it would cut into Block D's corner.
                hidden = name == "D" and pictured and depth.min() < front
        for obj in parts:
            if other == "tree":
                obj.visible_camera = not bool(hidden)  # Its shadow stays.
            else:
                obj.hide_render = bool(hidden)  # A building would leave a black patch where no light reaches the ground.
        for obj in PODIUM.get(other, ()):
            obj.hide_render = not hidden and obj not in parts
        if other == "E":
            for obj, power in UNDER_ROOF:  # By power, since every night picture unhides all lamps.
                obj.data.energy = 0 if hidden else power


UNDER_ROOF = []  # Lamps of Block E's entrance hall; with the block away they would shine on its flat roof.
PODIUM = {}  # What stays of a block that is taken away: its open parking level, so its ground is not one wide yard.
CUT = float(os.environ.get("CUT", 2.4))  # Below the beams, so only pillars, walls and cars stand there.


def make_podium(name, parts):
    """Copies what a block has below its first floor."""
    PODIUM[name] = []
    for obj in parts:
        if obj.type == "LIGHT" and obj.location.z < 3.2 and obj.data.get("indoors"):
            PODIUM[name].append(obj)
        if obj.type != "MESH" or min((obj.matrix_world @ Vector(c)).z for c in obj.bound_box) > CUT - 0.2:
            continue
        if obj.data.name in plants:
            PODIUM[name].append(obj)
            continue
        low = bmesh.new()
        low.from_mesh(obj.data)
        low.transform(obj.matrix_world)
        cut = bmesh.ops.bisect_plane(low, geom=[*low.verts, *low.edges, *low.faces], plane_co=(0, 0, CUT), plane_no=(0, 0, 1), clear_outer=True)["geom_cut"]
        for face in bmesh.ops.edgenet_fill(low, edges=[e for e in cut if isinstance(e, bmesh.types.BMEdge)])["faces"]:
            face.normal_update()
            if face.normal.z < 0:  # A top that faces down comes out black.
                face.normal_flip()
        if low.faces:
            mesh = bpy.data.meshes.new("podium " + name)
            low.to_mesh(mesh)
            for material in obj.data.materials:
                mesh.materials.append(FAR_CREAM if material.name == "indoor plaster" else material)  # White boxes would shine in the sun.
            copy = bpy.data.objects.new("podium " + name, mesh)
            copy.lightgroup = obj.lightgroup
            copy.hide_render = True
            scene.collection.objects.link(copy)
            PODIUM[name].append(copy)
        low.free()
    if name == "E":  # Its closed rooms get a flat roof; without one they look like a ruin.
        side = around.lane_side
        ring = [gate3.ground(*p) for p in (*around.E_FRONT, (640, 250), side(14.4, 10.35), side(26, 10.35))]
        UNDER_ROOF.extend((o, o.data.energy) for o in parts if o.type == "LIGHT" and CUT < o.location.z < 3.2 and within(np.array(o.location[:2]), np.array(ring)))
        print("lamps above Block E's flat roof", [(o.name, power) for o, power in UNDER_ROOF])
        mesh = bpy.data.meshes.new("podium roof")
        mesh.from_pydata([(x, y, z) for z in (CUT - 0.1, CUT + 0.02) for x, y in ring], [], [(9, 8, 7, 6, 5), (0, 1, 2, 3, 4)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)])
        mesh.materials.append(FAR_CREAM)
        roof = bpy.data.objects.new("podium E roof", mesh)
        roof.hide_render = True
        scene.collection.objects.link(roof)
        PODIUM[name].append(roof)


def ready_for_blocks():
    """Everything stands; round_block then hides what is in the way."""
    global NEIGHBOURS
    show_blocks([1] * len(block_parts), faded=True)
    for obj in [*tall_plants, *(o for _, parts in near_houses for o in parts)]:
        obj.hide_render = False
    NEIGHBOURS = gather_neighbours()
    for name, _, _, parts in NEIGHBOURS:
        if name in block_shapes:
            make_podium(name, parts)
    for i, name in enumerate(block_shapes):
        BLOCK_ROOMS[name] = [(o, o.data.materials[0]) for o in block_parts[i] if o.type == "MESH" and len(o.data.materials) and o.data.materials[0].name.startswith(("dark glass", "curtained glass"))]
        for obj, _ in BLOCK_ROOMS[name]:
            obj.lightgroup = "rooms"  # Dark glass gives no light of its own, so this only counts once the rooms are lit.
        print(name, "windows", [o.name for o, _ in BLOCK_ROOMS[name]])


def find_tower():
    """Everything above the ground that belongs to Block F and nothing else."""
    bpy.context.view_layer.update()  # Until then, new objects still count as standing at the middle.
    found = []
    for obj in scene.objects:
        if obj.type not in ("MESH", "FONT") or obj.data.name in plants:
            continue
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        if max(abs(c.x) for c in corners) < 29 and max(abs(c.y) for c in corners) < 14.5 and max(c.z for c in corners) > 3:
            found.append(obj)
    return found


def save(name, glow=False):
    path = os.path.join(os.path.abspath(out), name)
    if whole_day:
        if not os.path.exists(path[:-4] + ".json"):
            whole_day.render(path[:-4], glow)
        return
    if os.path.exists(path):
        return
    render.filepath = path[:-4] + ".draft.png"
    bpy.ops.render.render(write_still=True)
    os.replace(render.filepath, path)
    progress("saved " + name)


def tour(kind, names):
    clear_the_way()
    if kind == "stills":
        for name in names.split(",") if names else ["sky", *(b for b in views["blocks"] if b != "Club")]:
            set_pose(pose_at(views["sky"]) if name == "sky" else pose_for(name))
            save(f"{name}.png")
        return
    start, end = pose_at(views["sky"]), pose_for(names)
    clear_the_way(names)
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
    """Names of the hidden objects in every view of the turn, then from the air, then round the club house."""
    sets = []
    for frame in range(turn_settings["frames"]):
        angle = math.radians(turn_settings["startAngle"] + frame * 360 / turn_settings["frames"])
        look_from(angle)
        show_blocks([block_strength(outline, angle) for outline in solids], faded=True)
        sets.append({o.name for o in scene.objects if o.hide_render})
    clear_the_way()
    sets.append({o.name for o in scene.objects if o.hide_render})
    clear_the_way("Club")
    for i in range(views["blocks"]["Club"]["frames"]):
        round_club(i)
        sets.append({o.name for o in scene.objects if o.hide_render or not o.visible_camera})
    return sets


kind, _, names = wanted.partition(":")
if kind == "skies":
    whole_day.paint_skies(os.path.abspath(out))
    sys.exit(0)
if kind in ("stills", "flight"):
    tour(kind, names)
    sys.exit(0)
if kind == "close":
    for shot in names.split(";"):
        name, *numbers = shot.split(",")
        gone = "ABCDE".index(numbers.pop()) if numbers[-1] in "ABCDE" else None
        show_blocks([float(i != gone) for i in range(len(block_parts))], faded=True)
        numbers = [float(n) for n in numbers]
        set_pose(pose_at({"position": numbers[:3], "target": numbers[3:6], "lens": numbers[6]}))
        save(f"{name}.png")
    sys.exit(0)
if kind == "outlook":
    # All round from one point of Block F with the block itself out of the way: what the windows there look onto.
    show_blocks([1] * len(block_parts), faded=True)
    for obj in find_tower() + [o for o in scene.objects if o.type == "MESH" and o.data.name in plants and abs(o.matrix_world.translation.x) < 29
                               and abs(o.matrix_world.translation.y) < 14.5 and o.matrix_world.translation.z > 3]:  # Its roof garden too.
        obj.hide_render = True
    camera_data.type, camera_data.panorama_type = "PANO", "EQUIRECTANGULAR"
    render.image_settings.file_format, render.image_settings.color_depth = "OPEN_EXR", "16"
    for shot in names.split(";"):
        name, *spot = shot.split(",")
        path = os.path.join(os.path.abspath(out), f"{name}.exr")
        if os.path.exists(path):
            continue
        set_pose((Vector([float(n) for n in spot]), Vector((1, 0, 0)).to_track_quat("-Z", "Y"), camera_data.lens, 0.0))
        render.filepath = path[:-4] + ".draft.exr"
        bpy.ops.render.render(write_still=True)
        os.replace(render.filepath, path)
        progress("saved " + name)
    sys.exit(0)
if kind == "stand":
    show_blocks([1] * len(block_parts), faded=True)
    camera_data.type, camera_data.panorama_type = "PANO", "EQUIRECTANGULAR"
    camera_data.clip_start = 0.02
    stops = json.load(open(os.path.join(here, "..", "src", "lib", "ground.json"), encoding="utf-8"))["stops"]
    for stop in stops:
        if not names or stop["id"] in names.split(","):
            # The middle of the picture looks east, as in the flat's rooms.
            set_pose((Vector((*stop["at"], stop["eye"])), Vector((1, 0, 0)).to_track_quat("-Z", "Y"), camera_data.lens, 0.0))
            save(f"{stop['id']}.png")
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
if kind == "around" and names[:1] and names[:1] in "ABCDE":
    # Blocks A to E from every side; every second view also with all rooms lit, for the chosen floor.
    ready_for_blocks()
    letters, _, some = names.partition(",")
    for turning in letters:
        for i in [int(n) for n in some.split(",")] if some else range(views["blocks"][turning]["frames"]):
            round_block(turning, i)
            save(f"{turning.lower()}-{i:02d}.png" if i else f"{turning}.png", glow=i % turn_settings["litEvery"] == 0)
    sys.exit(0)
if kind == "around":
    # The club house from every side, like the tower.
    clear_the_way("Club")
    tower_parts = find_tower()
    for i in [int(n) for n in names.split(",")] if names else range(views["blocks"]["Club"]["frames"]):
        round_club(i)
        save(f"club-{i:02d}.png" if i else "Club.png")
    sys.exit(0)
if kind == "shape" and names == "blocks":
    import shape

    ready_for_blocks()
    hidden = []
    for turning in block_shapes:
        for i in range(views["blocks"][turning]["frames"]):
            round_block(turning, i)
            hidden.append({o.name for o in scene.objects if o.hide_render or not o.visible_camera})
    shape.write(os.path.join(here, "..", "public", "views", "shape-blocks.bin.gz"), scene, bpy.context.evaluated_depsgraph_get(), plants, hidden)
    sys.exit(0)
if kind == "shape":
    import shape

    tower_parts = find_tower()
    hidden = hidden_in_each_view()
    shape.write(os.path.join(here, "..", "public", "views", f"shape-{names}.bin.gz" if names else "shape.bin.gz"), scene, bpy.context.evaluated_depsgraph_get(), plants, hidden)
    sys.exit(0)

frames = range(turn_settings["frames"]) if wanted == "all" else [int(f) for f in wanted.split(",")]
for frame in frames:
    angle = math.radians(turn_settings["startAngle"] + frame * 360 / turn_settings["frames"])
    look_from(angle)
    strengths = [block_strength(outline, angle) for outline in solids]
    if whole_day:
        path = os.path.join(os.path.abspath(out), f"{frame:02d}")
        if frame % turn_settings["litEvery"] == 0 and not os.path.exists(path + ".json"):
            show_blocks(strengths, faded=True)
            whole_day.render(path, glow=True)
        continue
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
