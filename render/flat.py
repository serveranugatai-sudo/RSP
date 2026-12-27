"""Flat 05 of Block F (1105 on the 11th floor), traced from the brochure's typical floor plan.

A scene of its own, without the rest of the site:
  blender -b --python-exit-code 1 -P render/flat.py -- FOLDER WIDTH HEIGHT SAMPLES VIEW
VIEW is turn (from above, from every side; turn:0,30 for some) or rooms (all round from inside each room;
rooms:kitchen,club for some) or map (once, from straight above, for the floor map page). src/lib/flat-1105.json says where, and the website reads the same file.
render/flat.sh makes the website's pictures from them.

Every place is written in the plan picture's own pixels (1100 x 686): x runs west, y runs north, K to a
metre. The rooms are cut out of a solid block, so what remains is the walls.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

FLAT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "lib", "flat-1105.json"), encoding="utf8"))
out, wide, tall, samples, wanted = sys.argv[sys.argv.index("--") + 1:][:5]
view, _, names = wanted.partition(":")
out = os.path.abspath(out)
os.makedirs(out, exist_ok=True)
K, MIDDLE = FLAT["scale"], FLAT["middle"]  # 5.14 pixels to a foot, from the sizes printed in the rooms.
CEILING = 2.9
INSIDE = view == "rooms"
CUT = CEILING if INSIDE else 1.5  # Walls are cut here so the rooms can be seen.
HEAD = 2.1
SKY, EXPOSURE = 3.0, 1.2

# What the brochure's plan shows. The floor map page draws from the same file.
PLAN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "lib", "flat-1105-plan.json"), encoding="utf8"))
SOLID = [tuple(r) for r in PLAN["solid"]]
ROOMS = {name: [tuple(r) for r in rects] for name, rects in PLAN["rooms"].items()}
# Doorways: x from, to, y from, to; then where the leaf hangs and the way it stands open, in degrees.
DOORS = [(tuple(d["gap"]), tuple(d["hinge"]), d["open"]) for d in PLAN["doors"]]
# Glass: x from, to, y from, to, bottom, top. Bottom 0 is a sliding door to a balcony.
GLASS = [(*g["gap"], g["from"], g["to"]) for g in PLAN["glass"]]
BALCONIES = [tuple(r) for r in FLAT["balconies"]]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def at(x, y, up=0.0):
    return Vector(((MIDDLE[0] - x) / K, (y - MIDDLE[1]) / K, up))


# ---------------------------------------------------------------- materials
made = {}


def material(name, color, rough=0.5, metal=0.0, glow=0.0, pattern=None, sheen=0.0, coat=0.0, bumps=(), through=0.0):
    if name in made:
        return made[name]
    m = made[name] = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Coat Weight"].default_value = coat
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = glow
    if through:  # Thin cloth that daylight shines through.
        thin = nodes.new("ShaderNodeBsdfTranslucent")
        thin.inputs["Color"].default_value = (*color, 1)
        both = nodes.new("ShaderNodeMixShader")
        both.inputs[0].default_value = through
        links.new(b.outputs[0], both.inputs[1])
        links.new(thin.outputs[0], both.inputs[2])
        links.new(both.outputs[0], nodes["Material Output"].inputs["Surface"])
    last = None
    for size, depth in bumps:  # Bumps of a size (per metre) and depth (metres): plaster, weave, pile.
        where = nodes.new("ShaderNodeNewGeometry")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = size, 5
        links.new(where.outputs["Position"], noise.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = depth
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        if last:
            links.new(last.outputs[0], bump.inputs["Normal"])
        links.new(bump.outputs[0], b.inputs["Normal"])
        last = bump
    if pattern:
        # Floors take their pattern from the room itself, so tiles run on from one piece to the next.
        flat = pattern[0] in ("tiles", "planks", "wall tiles")
        place = nodes.new("ShaderNodeNewGeometry" if flat else "ShaderNodeTexCoord")
        spot = place.outputs["Position" if flat else "Object"]
        size = nodes.new("ShaderNodeMapping")
        links.new(spot, size.inputs[0])
        ramp = nodes.new("ShaderNodeMix")
        ramp.data_type = "RGBA"
        ramp.inputs[6].default_value = (*color, 1)
        ramp.inputs[7].default_value = (*pattern[1], 1)
        if pattern[0] == "wall tiles":  # Standing: along the wall and up.
            apart, join = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeCombineXYZ")
            along = nodes.new("ShaderNodeMath")
            links.new(spot, apart.inputs[0])
            links.new(apart.outputs[0], along.inputs[0])
            links.new(apart.outputs[1], along.inputs[1])
            links.new(along.outputs[0], join.inputs[0])
            links.new(apart.outputs[2], join.inputs[1])
            brick = nodes.new("ShaderNodeTexBrick")
            brick.offset = 0
            for key, value in (("Scale", 1.0), ("Brick Width", pattern[2][0]), ("Row Height", pattern[2][1]), ("Mortar Size", 0.0025), ("Bias", 0.0)):
                brick.inputs[key].default_value = value
            brick.inputs["Color1"].default_value = (*color, 1)
            brick.inputs["Color2"].default_value = (*(c * 0.90 for c in color), 1)
            links.new(join.outputs[0], brick.inputs["Vector"])
            links.new(brick.outputs["Color"], ramp.inputs[6])
            links.new(brick.outputs["Fac"], ramp.inputs[0])
        elif pattern[0] == "tiles":
            brick = nodes.new("ShaderNodeTexBrick")
            brick.offset = 0
            for key, value in (("Scale", 1.0), ("Brick Width", pattern[2]), ("Row Height", pattern[2]), ("Mortar Size", 0.004)):
                brick.inputs[key].default_value = value
            links.new(size.outputs[0], brick.inputs["Vector"])
            links.new(brick.outputs["Fac"], ramp.inputs[0])
        elif pattern[0] == "planks":
            brick = nodes.new("ShaderNodeTexBrick")
            brick.offset = 0.37
            for key, value in (("Scale", 1.0), ("Brick Width", 1.5), ("Row Height", 0.16), ("Mortar Size", 0.0015), ("Bias", 0.0)):
                brick.inputs[key].default_value = value
            brick.inputs["Color1"].default_value = (*color, 1)
            brick.inputs["Color2"].default_value = (*pattern[1], 1)
            brick.inputs["Mortar"].default_value = (*(c * 0.35 for c in color), 1)
            links.new(size.outputs[0], brick.inputs["Vector"])
            links.new(brick.outputs["Color"], ramp.inputs[6])
            grain = nodes.new("ShaderNodeTexNoise")
            stretch = nodes.new("ShaderNodeMapping")
            stretch.inputs["Scale"].default_value = (1.2, 22, 22)
            links.new(spot, stretch.inputs[0])
            links.new(stretch.outputs[0], grain.inputs["Vector"])
            less = nodes.new("ShaderNodeMath")
            less.operation = "MULTIPLY"
            less.inputs[1].default_value = 0.35
            links.new(grain.outputs["Fac"], less.inputs[0])
            links.new(less.outputs[0], ramp.inputs[0])
        else:  # wood, stone or weave: stretched noise
            noise = nodes.new("ShaderNodeTexNoise")
            size.inputs["Scale"].default_value = pattern[2]
            noise.inputs["Detail"].default_value = 6
            links.new(size.outputs[0], noise.inputs["Vector"])
            links.new(noise.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs[2], b.inputs["Base Color"])
    return m


WALL = material("wall", (0.84, 0.80, 0.74), 0.9, pattern=("plaster", (0.74, 0.69, 0.62), (0.9, 0.9, 0.9)), bumps=((2.2, 0.012), (26, 0.0015)))
TOPS = material("cut wall", (0.115, 0.125, 0.15), 0.9)
FRAME = material("frame", (0.035, 0.038, 0.045), 0.4, 0.6)
TILE = material("ivory tile", (0.80, 0.755, 0.68), 0.16, pattern=("tiles", (0.52, 0.48, 0.42), 0.8), coat=0.3)
OAK = material("oak floor", (0.47, 0.30, 0.17), 0.38, pattern=("planks", (0.36, 0.215, 0.115)))
STONE = material("grey tile", (0.42, 0.42, 0.41), 0.35, pattern=("tiles", (0.22, 0.22, 0.22), 0.4))
DECK = material("balcony tile", (0.44, 0.36, 0.27), 0.6, pattern=("tiles", (0.24, 0.2, 0.15), 0.3))
WALNUT = material("walnut", (0.19, 0.10, 0.055), 0.35, pattern=("wood", (0.10, 0.05, 0.028), (2, 18, 18)))
LINEN = material("linen", (0.80, 0.75, 0.67), 0.95, sheen=0.4, bumps=((420, 0.0012),))
WHITE = material("white cloth", (0.88, 0.86, 0.82), 0.92, sheen=0.3, bumps=((420, 0.001), (9, 0.004)))
SAGE = material("sage", (0.23, 0.29, 0.21), 0.95, sheen=0.5, bumps=((300, 0.002),))
SHEER = material("sheer curtain", (0.88, 0.84, 0.77), 0.9, through=0.55, bumps=((500, 0.0008),))
LIGHT_OAK = material("light oak", (0.56, 0.39, 0.235), 0.45, pattern=("wood", (0.42, 0.275, 0.15), (3, 3, 0.35)), bumps=((60, 0.0006),))
MIRROR = material("mirror", (0.92, 0.93, 0.93), 0.015, 1.0)
OLIVE = material("olive leaf", (0.16, 0.21, 0.09), 0.7)
RATTAN = material("rattan", (0.50, 0.33, 0.17), 0.8, pattern=("weave", (0.28, 0.17, 0.08), (60, 60, 60)), through=0.35)
BATH = material("bath tile", (0.70, 0.66, 0.58), 0.25, pattern=("wall tiles", (0.50, 0.47, 0.41), (0.30, 0.60)), coat=0.3)
ZELLIGE = material("kitchen tile", (0.62, 0.64, 0.55), 0.18, pattern=("wall tiles", (0.42, 0.44, 0.37), (0.10, 0.10)), coat=0.5, bumps=((14, 0.004),))
SHADE = material("lamp shade", (1.0, 0.80, 0.56), 0.9, glow=2.2)
CREAM = material("sofa", (0.58, 0.51, 0.42), 0.95, sheen=0.5)
RUG = material("rug", (0.60, 0.53, 0.43), 1, pattern=("weave", (0.45, 0.38, 0.30), (9, 9, 9)), sheen=0.5, bumps=((170, 0.008),))
COUNTER = material("counter", (0.055, 0.058, 0.062), 0.14, pattern=("stone", (0.14, 0.14, 0.145), (7, 7, 7)), coat=0.4)
CABINET = material("cabinet", (0.33, 0.37, 0.33), 0.45)
CHINA = material("china", (0.93, 0.93, 0.92), 0.08, coat=0.6)
STEEL = material("steel", (0.62, 0.63, 0.64), 0.25, 1.0)
BRASS = material("brass", (0.72, 0.50, 0.22), 0.28, 1.0)
SCREEN = material("screen", (0.008, 0.009, 0.012), 0.08)
LEAF = material("leaf", (0.07, 0.19, 0.055), 0.6)
POT = material("pot", (0.55, 0.50, 0.44), 0.7)
LAMP = material("lamp", (1.0, 0.74, 0.42), 0.5, glow=5)
TEAL = material("teal", (0.045, 0.16, 0.17), 0.95, sheen=0.4)
RUST = material("rust", (0.42, 0.15, 0.065), 0.95, sheen=0.4)
OCHRE = material("ochre", (0.55, 0.33, 0.09), 0.95, sheen=0.4)
PANE = material("glass", (0.9, 0.96, 0.96), 0.02)
clear = PANE.node_tree  # Sunlight passes straight through; only a faint reflection stays.
parts = [clear.nodes.new(kind) for kind in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeMixShader")]
parts[1].inputs["Roughness"].default_value, parts[2].inputs[0].default_value = 0.02, 0.06
clear.links.new(parts[0].outputs[0], parts[2].inputs[1])
clear.links.new(parts[1].outputs[0], parts[2].inputs[2])
clear.links.new(parts[2].outputs[0], clear.nodes["Material Output"].inputs["Surface"])


# ---------------------------------------------------------------- shapes
def box(rect, low, high, look, soft=0.0, turn=0.0):
    """A box over a rectangle of the plan; soft rounds its edges."""
    x1, x2, y1, y2 = rect
    a, b = at(x1, y1), at(x2, y2)
    half = Vector((abs(a.x - b.x) / 2, abs(a.y - b.y) / 2, (high - low) / 2))
    corners = [(sx * half.x, sy * half.y, sz * half.z) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mesh = bpy.data.meshes.new("box")
    mesh.from_pydata(corners, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    mesh.materials.append(look)
    thing = bpy.data.objects.new("box", mesh)
    thing.location = ((a.x + b.x) / 2, (a.y + b.y) / 2, (low + high) / 2)
    thing.rotation_euler.z = turn
    scene.collection.objects.link(thing)
    if soft:
        bevel = thing.modifiers.new("soft", "BEVEL")
        bevel.width, bevel.segments = min(soft, min(half) * 0.95), 4
        mesh.shade_smooth()
    return thing


def round_thing(x, y, low, high, radius, look, top=None):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=radius, radius2=radius if top is None else top, depth=high - low, location=at(x, y, (low + high) / 2))
    thing = bpy.context.object
    thing.data.materials.append(look)
    thing.data.shade_auto_smooth() if hasattr(thing.data, "shade_auto_smooth") else None
    return thing


def ball(x, y, up, radius, look):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=at(x, y, up))
    bpy.context.object.data.materials.append(look)
    bpy.context.object.data.shade_smooth()


def walls():
    """The solid block less its rooms, doorways and windows, in as few boxes as the grid allows."""
    openings = [(d[0], 0, HEAD) for d in DOORS] + [(g[:4], g[4], g[5]) for g in GLASS] + [((325, 349.5, 186.4, 188.1), 0.9, CEILING)]
    rooms = [r for rects in ROOMS.values() for r in rects]
    everything = SOLID + rooms + [o[0] for o in openings]
    xs = sorted({v for r in everything for v in r[:2]})
    ys = sorted({v for r in everything for v in r[2:4]})
    inside = lambda r, x, y: r[0] < x < r[1] and r[2] < y < r[3]
    for y1, y2 in zip(ys, ys[1:]):
        row = []
        for x1, x2 in zip(xs, xs[1:]):
            x, y = (x1 + x2) / 2, (y1 + y2) / 2
            spans = []
            if any(inside(r, x, y) for r in SOLID) and not any(inside(r, x, y) for r in rooms):
                hole = next(((low, high) for r, low, high in openings if inside(r, x, y)), None)
                spans = [(0, CUT)] if not hole else [s for s in ((0, min(hole[0], CUT)), (hole[1], CUT)) if s[1] - s[0] > 0.01]
            if row and row[-1][1] == x1 and row[-1][2] == spans:
                row[-1][1] = x2
            else:
                row.append([x1, x2, spans])
        for x1, x2, spans in row:
            for low, high in spans:
                box((x1, x2, y1, y2), low, high, WALL)
                if high == CUT < CEILING:
                    box((x1, x2, y1, y2), CUT, CUT + 0.012, TOPS)


FLOORS = {"living": TILE, "kitchen": TILE, "niche": OAK, "ledge": DECK}
for name, rects in ROOMS.items():
    for i, rect in enumerate(rects):
        look = FLOORS.get(name, STONE if name.startswith("toilet") else OAK)
        box(rect, -0.1, 0.0 + i * 0.0004, look)
for rect in SOLID:
    box(rect, -0.25, -0.004, WALL)
for rect, _, _ in DOORS:
    box(rect, -0.1, 0.003, WALNUT if rect[0] == 288 else TILE)
walls()

leaves = []  # What stands in the way of someone right behind a door.
for (x1, x2, y1, y2), (hx, hy), angle in DOORS:
    high = min(HEAD - 0.03, CUT)
    length = max(x2 - x1, y2 - y1) - 1.0
    if INSIDE and x1 == 288:
        angle = 180  # The front door is shut.
    a = math.radians(angle)
    tip = (hx + length * math.cos(a), hy - length * math.sin(a))
    leaf = box((hx - length / 2, hx + length / 2, hy - 0.35, hy + 0.35), 0.01, high, WALNUT)
    middle = at((hx + tip[0]) / 2, (hy + tip[1]) / 2)
    leaf.location.x, leaf.location.y = middle.x, middle.y
    way = at(*tip) - at(hx, hy)
    leaf.rotation_euler.z = math.atan2(way.y, way.x)
    leaves.append((leaf, middle))
    if INSIDE and x1 == 288:
        box((x1 + 0.4, x2 - 0.4, y1 + 0.6, y2 - 0.6), 0, HEAD - 0.02, WALNUT)
    if INSIDE:  # A frame round the doorway, and a handle.
        along_x = x2 - x1 > y2 - y1
        for p in (x1, x2) if along_x else (y1, y2):
            box((p - 0.5, p + 0.5, y1 - 0.2, y2 + 0.2) if along_x else (x1 - 0.2, x2 + 0.2, p - 0.5, p + 0.5), 0, HEAD - 0.04, WALNUT)
        box((x1, x2, y1 - 0.2, y2 + 0.2) if along_x else (x1 - 0.2, x2 + 0.2, y1, y2), HEAD - 0.04, HEAD + 0.03, WALNUT)
        grip = at(hx, hy).lerp(at(*tip), 0.88)
        for side in (-1, 1):
            knob = box((hx - 1, hx + 1, hy - 0.16, hy + 0.16), 0.99, 1.01, BRASS)
            off = Vector((-way.y, way.x)).normalized() * 0.055 * side
            knob.location.x, knob.location.y = grip.x + off.x - way.normalized().x * 0.05, grip.y + off.y - way.normalized().y * 0.05
            knob.rotation_euler.z = leaf.rotation_euler.z
            leaves.append((knob, middle))

for x1, x2, y1, y2, low, high in GLASS:
    along_x = x2 - x1 > y2 - y1
    x, y = (x1 + x2) / 2, (y1 + y2) / 2
    high = min(high, CUT)
    thin = lambda p, q, w: (p, q, y - w, y + w) if along_x else (x - w, x + w, p, q)
    start, end = (x1, x2) if along_x else (y1, y2)
    if high > low:
        box(thin(start, end, 0.12), low, high, PANE)
        for spot in (start + 0.45, (start + end) / 2, end - 0.45):
            box(thin(spot - 0.45, spot + 0.45, 0.6), low, high, FRAME)
        box(thin(start, end, 0.6), low, low + 0.05, FRAME)
        if low:
            box(thin(start, end, 1.9), low - 0.03, low, WALL)

for x1, x2, y1, y2 in BALCONIES:
    box((x1, x2, y1, y2), -0.2, -0.03, DECK)
    edges = [("x", x1, x2, y1), ("y", y1, y2, x1), ("x", x1, x2, y2), ("y", y1, y2, x2)]
    for way, start, end, fixed in edges:
        middle = (start + end) / 2
        spot = (middle, fixed) if way == "x" else (fixed, middle)
        grow = [(spot[0] + dx, spot[1] + dy) for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4))]
        hits = [any(r[0] <= px <= r[1] and r[2] <= py <= r[3] for r in SOLID) for px, py in (grow[2:] if way == "x" else grow[:2])]
        if any(hits):
            continue  # The flat itself is on this side.
        if INSIDE and fixed in (311.5, 368):  # The club side's balcony has a wall at both ends, as in the photo.
            box((start - 1.2, end, fixed - 1, fixed + 1), -0.2, CEILING, WALL)
            continue
        rect = lambda p, q, w: (p, q, fixed - w, fixed + w) if way == "x" else (fixed - w, fixed + w, p, q)
        box(rect(start, end, 1.2), -0.2, 0.35 - (0.001 if way == "y" else 0), WALL)
        low = 0.001 if way == "y" else 0  # Where two rails meet, they must not share a face.
        box(rect(start, end, 0.5), 1.02, 1.07 - low, FRAME)
        count = max(2, round((end - start) / 2.1))
        for i in range(count + 1):
            p = start + (end - start) * i / count
            box(rect(p - 0.15 + low, p + 0.15 - low, 0.15 - low), 0.35, 1.03 - low, FRAME)


# ---------------------------------------------------------------- furniture
def pillow(x, y, up, wide, tall, thick, look, lean=0.0, spin=0.0):
    """A stuffed pillow with pinched corners and a few creases, standing or lying; the bed's head is south."""
    n, points, faces = 28, [], []
    for side in (1, -1):
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = i / n * 2 - 1, j / n * 2 - 1
                full = max(0, (1 - u ** 4) * (1 - v ** 4)) ** 0.5
                pinch = 1 - 0.07 * (1 - abs(v)) * abs(u) ** 3, 1 - 0.07 * (1 - abs(u)) * abs(v) ** 3
                crease = 0.10 * math.sin(7 * u + 3 * v * u + wide * 9) * math.cos(5 * v + x) * (abs(u * v) ** 0.5)
                points.append((u * wide / 2 * pinch[0], v * tall / 2 * pinch[1], side * thick / 2 * full * (1 + crease)))
    for s in (0, 1):
        for j in range(n):
            for i in range(n):
                a = s * (n + 1) ** 2 + j * (n + 1) + i
                quad = (a, a + 1, a + n + 2, a + n + 1)
                faces.append(quad if s == 0 else quad[::-1])
    mesh = bpy.data.meshes.new("pillow")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(look)
    mesh.shade_smooth()
    thing = bpy.data.objects.new("pillow", mesh)
    thing.location = at(x, y, up)
    thing.rotation_euler = (lean, 0, spin)
    scene.collection.objects.link(thing)


def drape(x1, x2, y1, y2, up, look, onto, thick, frames=42, tucked=False):
    """Drops a cloth over things and keeps the shape it falls into."""
    a, b = at(x1, y1), at(x2, y2)
    wide, long = abs(a.x - b.x), abs(a.y - b.y)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=round(wide / 0.035), y_subdivisions=round(long / 0.035), size=1, location=((a.x + b.x) / 2, (a.y + b.y) / 2, up))
    cloth = bpy.context.object
    cloth.scale = (wide, long, 1)
    bpy.ops.object.transform_apply(location=False, scale=True)
    if tucked:  # Rounded at the foot, so its corners hang clear of the floor.
        shape = bmesh.new()
        shape.from_mesh(cloth.data)
        beyond = lambda v: (max(abs(v.co.x) - wide / 2 + 0.36, 0) / 0.36, max(v.co.y - long / 2 + 0.31, 0) / 0.31)
        bmesh.ops.delete(shape, geom=[v for v in shape.verts if min(beyond(v)) > 0 and math.hypot(*beyond(v)) > 1.02], context="VERTS")
        shape.to_mesh(cloth.data)
        shape.free()
    choose = random.Random(4)
    for v in cloth.data.vertices:  # Not quite flat, so it creases like cloth and not like card.
        v.co.z += 0.02 * math.sin(v.co.x * 9 + v.co.y * 4) + 0.012 * math.sin(v.co.y * 13 - v.co.x * 5) + choose.uniform(-0.002, 0.002)
    for thing in onto:
        thing.modifiers.new("solid", "COLLISION")
        thing.collision.thickness_outer = 0.012
        thing.collision.cloth_friction = 25
    if tucked:  # Held along its upper edge, under the pillows.
        held = cloth.vertex_groups.new(name="held")
        edge = min(v.co.y for v in cloth.data.vertices)
        held.add([v.index for v in cloth.data.vertices if v.co.y < edge + 0.05 and abs(v.co.x) < wide / 2 - 0.42], 1, "ADD")
    fall = cloth.modifiers.new("cloth", "CLOTH")
    s = fall.settings
    s.quality, s.mass, s.tension_stiffness, s.compression_stiffness, s.bending_stiffness = 7, 0.35, 12, 12, 0.08
    if tucked:
        s.vertex_group_mass = "held"
    s.shrink_min = -0.09  # A little too large for its shape, which makes the creases.
    fall.collision_settings.distance_min = 0.01
    fall.collision_settings.use_self_collision = True
    fall.point_cache.frame_end = frames
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
    mesh = bpy.data.meshes.new_from_object(cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(cloth)
    mesh.materials.clear()
    mesh.materials.append(look)
    mesh.shade_smooth()
    fallen = bpy.data.objects.new("cloth", mesh)
    fallen.location = ((a.x + b.x) / 2, (a.y + b.y) / 2, up)
    scene.collection.objects.link(fallen)
    body = fallen.modifiers.new("body", "SOLIDIFY")
    body.thickness, body.offset = thick, 1
    fallen.modifiers.new("round", "SUBSURF").render_levels = 2
    for thing in onto:
        thing.modifiers.remove(thing.modifiers["solid"])
    scene.frame_set(1)
    return fallen


def made_bed(x1, x2, y1, y2, accent, over):
    """The bed you stand beside: slatted headboard, real folds, pillows leaning on one another. Head to the south."""
    m = lambda metres: metres * K
    base = box((x1 - 0.8, x2 + 0.8, y1, y2 + 0.8), 0.16, 0.3, LIGHT_OAK, 0.012)
    for x in (x1 + 1, x2 - 1):
        for y in (y1 + 3, y2 - 2):
            box((x - 0.6, x + 0.6, y - 0.6, y + 0.6), 0, 0.17, LIGHT_OAK)
    mattress = box((x1 + 0.3, x2 - 0.3, y1 + 1.2, y2), 0.3, 0.55, WHITE, 0.07)
    start, end = x1 - m(over[0]), x2 + m(over[1])
    box((start, end, y1 - 0.75, y1 - 0.35), 0.1, 1.12, LIGHT_OAK)
    count = 46
    for i in range(count):
        p = start + (end - start) * (i + 0.5) / count
        box((p - 0.27, p + 0.27, y1 - 0.4, y1 + 0.15), 0.1, 1.12, LIGHT_OAK, 0.008)
    box((start - 0.2, end + 0.2, y1 - 0.8, y1 + 0.35), 1.12, 1.15, LIGHT_OAK, 0.006)
    ground_there = box((x1 - 20, x2 + 20, y1 - 5, y2 + 20), -0.05, 0.018, RUG)
    quilt = drape(x1 - m(0.36), x2 + m(0.36), y1 + m(0.52), y2 + m(0.27), 0.605, WHITE, [mattress, base, ground_there], 0.022, tucked=True)
    solid = quilt.copy()
    solid.data = bpy.data.meshes.new_from_object(quilt.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    solid.modifiers.clear()
    scene.collection.objects.link(solid)
    drape(x1 - m(0.42), x2 + m(0.42), y2 - m(0.72), y2 - m(0.10), 0.72, accent, [solid, ground_there], 0.008)
    bpy.data.objects.remove(solid)
    bpy.data.objects.remove(ground_there)
    middle, quarter = (x1 + x2) / 2, (x2 - x1) / 4
    for x in (middle - quarter, middle + quarter):
        pillow(x, y1 + 3.0, 0.83, 0.70, 0.58, 0.20, LINEN, math.radians(108), 0.03 if x > middle else -0.04)
        pillow(x + 0.6, y1 + 6.2, 0.76, 0.68, 0.46, 0.19, WHITE, math.radians(120), -0.05 if x > middle else 0.05)
    pillow(middle - 1.5, y1 + 9.4, 0.71, 0.58, 0.32, 0.15, accent, math.radians(126), 0.07)


def curtain(a, b, high=2.5):
    """A sheer curtain hanging in folds between two places on the plan."""
    high = min(high, CUT)
    start, end = at(*a), at(*b)
    way = end - start
    across = Vector((-way.y, way.x, 0)).normalized()
    long = way.length
    folds, points, faces = max(3, round(long / 0.085)), [], []
    n, levels = folds * 12, 14
    for k in range(levels + 1):
        h = k / levels
        for i in range(n + 1):
            t = i / n
            deep = (0.030 + 0.014 * math.sin(i * 0.37)) * (1.12 - 0.35 * h)
            spot = start + way * (t + 0.006 * math.sin(9 * h + i * 0.2)) + across * (deep * math.sin(t * folds * math.tau) + 0.008 * math.sin(4 * h + i))
            points.append((spot.x, spot.y, 0.015 + h * (high - 0.015)))
    for k in range(levels):
        for i in range(n):
            p = k * (n + 1) + i
            faces.append((p, p + 1, p + n + 2, p + n + 1))
    mesh = bpy.data.meshes.new("curtain")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(SHEER)
    mesh.shade_smooth()
    scene.collection.objects.link(bpy.data.objects.new("curtain", mesh))


def table_lamp(x, y, up):
    ball(x, y, up + 0.10, 0.085, POT)
    round_thing(x, y, up + 0.17, up + 0.24, 0.018, BRASS)
    round_thing(x, y, up + 0.22, up + 0.42, 0.15, SHADE, 0.115)
    lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 4, (1.0, 0.66, 0.38), 0.06
    lamp.location = at(x, y, up + 0.47)
    scene.collection.objects.link(lamp)


def picture(x, y, low, high, wide, shapes):
    """A framed print on a wall that faces north; shapes are outlines in shares of the sheet."""
    half = wide / 2 * K
    box((x - half, x + half, y, y + 0.55), low, high, LIGHT_OAK, 0.004)
    edge = 0.045
    box((x - half + edge * K, x + half - edge * K, y + 0.4, y + 0.58), low + edge, high - edge, LINEN)
    middle = at(x, y + 0.6)
    for i, (outline, look) in enumerate(shapes):
        points = [(middle.x + (u - 0.5) * (wide - 2 * edge - 0.04), middle.y + 0.0015 * (i + 1), low + edge + 0.02 + v * (high - low - 2 * edge - 0.04)) for u, v in outline]
        mesh = bpy.data.meshes.new("print")
        mesh.from_pydata(points, [], [tuple(range(len(points)))])
        mesh.materials.append(look)
        scene.collection.objects.link(bpy.data.objects.new("print", mesh))


def arch(x, wide, low, high):
    return [(x - wide / 2, low)] + [(x - wide / 2 * math.cos(math.pi * i / 24), high - wide / 2 + wide / 2 * math.sin(math.pi * i / 24)) for i in range(25)] + [(x + wide / 2, low)]


def sofa(x1, x2, y1, y2, back, seats, look=CREAM, cushions=(TEAL, OCHRE)):
    dx, dy = back
    box((x1 + 0.5, x2 - 0.5, y1 + 0.5, y2 - 0.5), 0.1, 0.36, look, 0.05)
    deep = 3.4
    behind = (x1, x2, y1, y1 + deep) if dy < 0 else (x1, x2, y2 - deep, y2) if dy > 0 else (x1, x1 + deep, y1, y2) if dx < 0 else (x2 - deep, x2, y1, y2)
    box(behind, 0.12, 0.82, look, 0.08)
    ends = ((x1, x1 + 2.6, y1, y2), (x2 - 2.6, x2, y1, y2)) if dy else ((x1, x2, y1, y1 + 2.6), (x1, x2, y2 - 2.6, y2))
    for end in ends:
        box(end, 0.12, 0.6, look, 0.06)
    start, end = (x1 + 2.7, x2 - 2.7) if dy else (y1 + 2.7, y2 - 2.7)
    for i in range(seats):
        p, q = start + (end - start) * i / seats + 0.1, start + (end - start) * (i + 1) / seats - 0.1
        seat = (p, q, y1 + (deep if dy < 0 else 0), y2 - (deep if dy > 0 else 0)) if dy else (x1 + (deep if dx < 0 else 0), x2 - (deep if dx > 0 else 0), p, q)
        box(seat, 0.32, 0.48, look, 0.05)
    for i, look2 in enumerate(cushions):
        c = start + 3.4 if i == 0 else end - 3.4
        inner = deep + 1.1
        spot = (c, y1 + inner if dy < 0 else y2 - inner) if dy else (x1 + inner if dx < 0 else x2 - inner, c)
        pillow = box((spot[0] - (3 if dy else 1.1), spot[0] + (3 if dy else 1.1), spot[1] - (1.1 if dy else 3), spot[1] + (1.1 if dy else 3)), 0.46, 0.82, look2, 0.07)
        pillow.rotation_euler.z = 0.12 if i else -0.1


def chair(x, y, face, look=TEAL):
    """face: the way the seat looks, as (dx, dy) on the plan."""
    box((x - 3.6, x + 3.6, y - 3.6, y + 3.6), 0.42, 0.49, look, 0.03)
    bx, by = x - face[0] * 3.3, y - face[1] * 3.3
    box((bx - (0.5 if face[0] else 3.5), bx + (0.5 if face[0] else 3.5), by - (0.5 if face[1] else 3.5), by + (0.5 if face[1] else 3.5)), 0.47, 0.88, look, 0.03)
    for sx in (-3, 3):
        for sy in (-3, 3):
            box((x + sx - 0.35, x + sx + 0.35, y + sy - 0.35, y + sy + 0.35), 0, 0.43, WALNUT)


def wardrobe(x1, x2, y1, y2, doors):
    high = min(2.3, CUT - 0.02)
    box((x1, x2, y1, y2), 0, high, WALNUT, 0.006)
    if CUT < 2.3:  # Cut like the walls, with the clothes showing.
        box((x1 + 0.5, x2 - 0.5, y1 + 0.5, y2 - 0.5), high - 0.01, high + 0.004, material("wardrobe inside", (0.30, 0.19, 0.115), 0.7))
        along_x = x2 - x1 > y2 - y1
        start, end = (x1, x2) if along_x else (y1, y2)
        choose = random.Random(int(x1))
        p = start + 1.2
        while p < end - 1.2:
            look = choose.choice([WHITE, LINEN, TEAL, RUST, FRAME, CREAM, OCHRE])
            box((p, p + 0.7, y1 + 1.6, y2 - 1.6) if along_x else (x1 + 1.6, x2 - 1.6, p, p + 0.7), high, high + 0.03, look, 0.01)
            p += choose.choice([1.0, 1.0, 1.3, 2.4])


def plant(x, y, size=1.0):
    round_thing(x, y, 0, 0.36 * size, 0.13 * size, POT, 0.18 * size)
    choose = random.Random(int(x * 7 + y))
    faces, points = [], []
    for _ in range(int(110 * size)):
        a, tilt, reach = choose.uniform(0, math.tau), choose.uniform(0.25, 1.35), choose.uniform(0.25, 0.55) * size
        root = at(x, y, 0.36 * size)
        tip = root + Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt) * 1.5)) * reach
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.035 * size
        middle = root.lerp(tip, 0.6) + Vector((0, 0, 0.05))
        n = len(points)
        points += [root, middle + side, tip, middle - side]
        faces.append((n, n + 1, n + 2, n + 3))
    mesh = bpy.data.meshes.new("leaves")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(LEAF)
    scene.collection.objects.link(bpy.data.objects.new("leaves", mesh))


def tv(rect, console, up=0.95):
    if console:
        box(console, 0.12, 0.48, WALNUT, 0.015)
    box(rect, up, up + 0.68, SCREEN, 0.01)


def books(x, y, up):
    box((x - 1.6, x + 1.6, y - 1.1, y + 1.1), up, up + 0.025, TEAL)
    box((x - 1.3, x + 1.3, y - 1.0, y + 0.9), up + 0.025, up + 0.05, OCHRE, turn=0.2)


from contextlib import contextmanager


@contextmanager
def turned(x, y, degrees):
    """Builds something as if its back stood to the south, then turns it round a spot: 90 puts the back east, -90 west, 180 north."""
    before = set(scene.objects)
    yield
    bpy.context.view_layer.update()
    middle = at(x, y)
    turn = Matrix.Translation(middle) @ Matrix.Rotation(math.radians(degrees), 4, "Z") @ Matrix.Translation(-middle)
    for obj in set(scene.objects) - before:
        obj.matrix_world = turn @ obj.matrix_world


def bedroom_set(x, y, back, accent, sides="ew", over=(0.42, 0.42)):
    """A bed with its tables and lamps round a middle; sides and over are to its left and right, seen from the foot."""
    with turned(x, y, back):
        made_bed(x - 15, x + 15, y - 17.5, y + 17.5, accent, over)
        for side, spot in (("e", x - 19.3), ("w", x + 19.3)):
            if side in sides:
                box((spot - 3.2, spot + 3.2, y - 17.8, y - 11.8), 0.2, 0.5, LIGHT_OAK, 0.012)
                box((spot - 2.8, spot + 2.8, y - 12, y - 11.6), 0.36, 0.365, FRAME)
                for sx in (-2.5, 2.5):
                    box((spot + sx - 0.4, spot + sx + 0.4, y - 15, y - 14.2), 0, 0.21, LIGHT_OAK)
                table_lamp(spot, y - 15, 0.5)


def closet(x1, x2, y1, y2, front, doors):
    """A fitted wardrobe up to 2.4 m; front is the side its doors are on. Cut like the walls, its clothes show."""
    if CUT < 2.3:
        return wardrobe(x1, x2, y1, y2, doors)
    box((x1, x2, y1, y2), 0, 2.4, LIGHT_OAK, 0.004)
    along_x = front[0] == "y"
    face = {"x1": x1, "x2": x2, "y1": y1, "y2": y2}[front]
    out_by = 0.12 if front[1] == "2" else -0.12
    start, end = (x1, x2) if along_x else (y1, y2)
    place = lambda p, q, a, b: (p, q, *sorted((face + a, face + b))) if along_x else (*sorted((face + a, face + b)), p, q)
    for i in range(1, doors):
        p = start + (end - start) * i / doors
        box(place(p - 0.05, p + 0.05, 0, out_by), 0.06, 2.36, FRAME)
        if i % 2:
            for dx in (-0.75, 0.75):
                box(place(p + dx - 0.12, p + dx + 0.12, 0, out_by * 4), 0.95, 1.45, BRASS)


def lining(rect, high, look):
    """Tiles the walls of a room, round its doors and windows."""
    x1, x2, y1, y2 = rect
    holes = [(d[0], 0, HEAD) for d in DOORS] + [(g[:4], g[4], g[5]) for g in GLASS]
    high = min(high, CUT)
    for along_x, fixed, start, end, way in ((True, y1, x1, x2, 1), (True, y2, x1, x2, -1), (False, x1, y1, y2, 1), (False, x2, y1, y2, -1)):
        mine = []
        for r, low, top in holes:
            a, b, c, d = r if along_x else (r[2], r[3], r[0], r[1])
            if c - 0.5 <= fixed <= d + 0.5 and b > start and a < end:
                mine.append((max(a, start), min(b, end), low, top))
        cuts = sorted({start, end, *(m[0] for m in mine), *(m[1] for m in mine)})
        for p, q in zip(cuts, cuts[1:]):
            hole = next((m for m in mine if m[0] < (p + q) / 2 < m[1]), None)
            for low, top in ((0, high),) if not hole else ((0, min(hole[2], high)), (hole[3], high)):
                if top - low > 0.02:
                    a, b = sorted((fixed, fixed + way * 0.18))
                    box((p, q, a, b) if along_x else (a, b, p, q), low, top, look)


def skirting():
    """A low white edge along the walls of the dry rooms, and none across doorways or from one part of a room to the next."""
    open_floor = [r for rects in ROOMS.values() for r in rects] + [d[0] for d in DOORS] + [g[:4] for g in GLASS if not g[4]]
    clear = lambda x, y: any(a < x < b and c < y < d for a, b, c, d in open_floor)
    done = set()  # Parts of the living area share walls.
    for name in ("living", "south bedroom", "north bedroom", "club bedroom", "corner bedroom"):
        for x1, x2, y1, y2 in ROOMS[name]:
            for along_x, fixed, start, end, way in ((True, y1, x1, x2, 1), (True, y2, x1, x2, -1), (False, x1, y1, y2, 1), (False, x2, y1, y2, -1)):
                run, p = None, start
                while p <= end:
                    beyond, middle = fixed - way * 0.6, p + 0.25
                    wall = middle < end and not (clear(middle, beyond) if along_x else clear(beyond, middle))
                    spot = (along_x, round(fixed), round(middle * 4))
                    wall = wall and spot not in done
                    if wall:
                        done.add(spot)
                    if wall and run is None:
                        run = p
                    if not wall and run is not None:
                        a, b = sorted((fixed, fixed + way * 0.2))
                        box((run, p, a, b) if along_x else (a, b, run, p), 0, 0.08, WHITE)
                        run = None
                    p += 0.5


def toilet(x, y):
    """Against a wall to the south at y."""
    box((x - 3.2, x + 3.2, y, y + 2.7), 0.36, 0.80, CHINA, 0.035)
    box((x - 3.3, x + 3.3, y - 0.05, y + 2.9), 0.80, 0.83, CHINA, 0.012)
    round_thing(x, y + 2.6, 0.832, 0.84, 0.022, STEEL)
    n, rings = 40, ((0.0, 0.62, 0.72), (0.05, 0.60, 0.70), (0.22, 0.66, 0.78), (0.37, 0.96, 0.98), (0.40, 1.0, 1.0), (0.425, 1.0, 1.0), (0.43, 0.96, 0.97))
    points, faces = [], []
    middle = at(x, y + 6.6)
    for up, wide, deep in rings:
        for i in range(n):
            a = math.tau * i / n
            points.append((middle.x + 0.185 * wide * math.cos(a), middle.y + 0.265 * deep * math.sin(a) - (1 - deep) * 0.06, up))
    for r in range(len(rings) - 1):
        for i in range(n):
            faces.append((r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i))
    faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    mesh = bpy.data.meshes.new("toilet")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(CHINA)
    mesh.shade_smooth()
    thing = bpy.data.objects.new("toilet", mesh)
    scene.collection.objects.link(thing)
    thing.modifiers.new("edge", "EDGE_SPLIT").split_angle = math.radians(50)
    box((x - 1.6, x + 1.6, y + 2.2, y + 4), 0.2, 0.42, CHINA, 0.03)


def vanity(x, y, wide=0.62):
    """A basin on a floating oak shelf with a round mirror, against a wall to the south at y."""
    half = wide / 2 * K
    box((x - half, x + half, y, y + 7.4), 0.50, 0.78, LIGHT_OAK, 0.008)
    box((x - half, x + half, y + 7.3, y + 7.5), 0.635, 0.642, FRAME)
    box((x - half - 0.1, x + half + 0.1, y - 0.1, y + 7.7), 0.78, 0.805, COUNTER, 0.003)
    round_thing(x, y + 4, 0.805, 0.93, 0.15, CHINA, 0.195)
    round_thing(x, y + 4, 0.929, 0.932, 0.165, material("basin shade", (0.55, 0.55, 0.54), 0.3))
    round_thing(x, y + 1.1, 0.805, 1.06, 0.013, BRASS)
    box((x - 0.2, x + 0.2, y + 0.9, y + 3.2), 1.045, 1.065, BRASS)
    if CUT > 1.9:
        for radius, depth, look in ((0.30, 0.3, BRASS), (0.285, 0.42, MIRROR)):
            plate = round_thing(x, y, 0, depth / K, radius, look)
            plate.rotation_euler.x = math.pi / 2
            plate.location = at(x, y + depth / 2, 1.55)
        for dx in (-7, 7):
            ball(x + dx, y + 1.5, 1.6, 0.05, SHADE)
    round_thing(x + half - 1.4, y + 2, 0.805, 0.93, 0.03, OCHRE, 0.027)


def shower(x, y, screen=None):
    """A rain shower on a wall to the south at y; screen is where its glass stands."""
    if CUT > 2.1:
        box((x - 0.18, x + 0.18, y + 0.1, y + 5.2), 2.08, 2.10, BRASS)
        round_thing(x, y + 5, 2.05, 2.08, 0.12, BRASS)
        box((x - 0.2, x + 0.2, y, y + 0.4), 1.1, 2.1, BRASS)
    box((x - 1.4, x + 1.4, y, y + 0.9), 1.05, 1.12, BRASS, 0.01)
    if screen:
        box((screen - 0.12, screen + 0.12, y, y + 13), 0.02, min(2.0, CUT), PANE)
        box((screen - 0.2, screen + 0.2, y + 12.8, y + 13.1), 0.02, min(2.0, CUT), BRASS)
        box((screen - 0.2, screen + 0.2, y, y + 13.1), 0.0, 0.02, BRASS)
        if CUT > 2:
            box((screen - 0.2, screen + 0.2, y, y + 13.1), 2.0, 2.02, BRASS)


def dry_branches(x, y, up, size=1.0):
    """A vase with a few leafy twigs."""
    ball(x, y, up + 0.10 * size, 0.10 * size, POT)
    round_thing(x, y, up + 0.16 * size, up + 0.25 * size, 0.045 * size, POT, 0.035 * size)
    choose = random.Random(int(x * 3 + y))
    points, faces = [], []
    for _ in range(7):
        a, lean = choose.uniform(0, math.tau), choose.uniform(0.15, 0.5)
        spot, way = at(x, y, up + 0.22 * size), Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        for step in range(16):
            following = spot + way * 0.04 * size
            side = Vector((-way.y, way.x, 0)).normalized() * 0.0025
            n = len(points)
            points += [spot - side, spot + side, following + side, following - side]
            faces.append((n, n + 1, n + 2, n + 3))
            if step > 3:
                for s in (-1, 1):
                    leaf = (way.cross(Vector((0, 0, 1))).normalized() * s + way * 0.7 + Vector((choose.uniform(-.4, .4), choose.uniform(-.4, .4), 0))).normalized()
                    wide = leaf.cross(way).normalized() * 0.011 * size + Vector((0, 0, 0.004))
                    n = len(points)
                    points += [following, following + leaf * 0.03 * size + wide, following + leaf * 0.065 * size, following + leaf * 0.03 * size - wide]
                    faces.append((n, n + 1, n + 2, n + 3))
            spot, way = following, (way + Vector((choose.uniform(-0.12, 0.12), choose.uniform(-0.12, 0.12), 0))).normalized()
    mesh = bpy.data.meshes.new("twigs")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(OLIVE)
    scene.collection.objects.link(bpy.data.objects.new("twigs", mesh))


def slats(x1, x2, y, low, high):
    """An oak slat wall on a wall to the south at y."""
    high = min(high, CUT)
    box((x1, x2, y, y + 0.25), low, high, material("slat ground", (0.05, 0.04, 0.035), 0.9))
    count = round((x2 - x1) / 0.72)
    for i in range(count):
        p = x1 + (x2 - x1) * (i + 0.5) / count
        box((p - 0.23, p + 0.23, y, y + 0.62), low, high, LIGHT_OAK, 0.004)


def hill(base, height, across, wave):
    return [(0, 0), *((i / 24, base + height * math.sin(across + wave * i / 24)) for i in range(25)), (1, 0)]


def disc(x, y, radius):
    return [(x + radius * math.cos(math.tau * i / 40) * 0.62, y + radius * math.sin(math.tau * i / 40)) for i in range(40)]


ARCHES = [(arch(0.32, 0.42, 0.0, 0.86), RUST), (arch(0.32, 0.26, 0.0, 0.62), OCHRE), (arch(0.70, 0.36, 0.0, 0.58), SAGE), (arch(0.70, 0.19, 0.0, 0.36), LINEN)]
HILLS = [(disc(0.68, 0.70, 0.17), OCHRE), (hill(0.42, 0.10, 0.4, 5), SAGE), (hill(0.26, 0.09, 2.6, 5), TEAL), (hill(0.11, 0.06, 0.2, 6), RUST)]
MOONS = [(disc(0.30, 0.52, 0.36), TEAL), (disc(0.43, 0.60, 0.30), LINEN), (disc(0.70, 0.40, 0.24), OCHRE)]
SHORE = [(disc(0.30, 0.66, 0.2), RUST), (hill(0.34, 0.05, 0, 7), CREAM), (hill(0.20, 0.05, 1.5, 7), OCHRE)]


def art(x, y, back, shapes, wide=0.95, low=1.4, high=2.05):
    if CUT > high:
        with turned(x, y, back):
            picture(x, y, low, high, wide, shapes)


# ---------------------------------------------------------------- bedrooms
CORNER, CLUB = (206, 253.4), (192.7, 332.2)
box((183, 229.5, 249, 278.5), 0.002, 0.018, RUG, 0.006)
bedroom_set(*CORNER, 0, SAGE)
books(185.6, 239.6, 0.5)
closet(232, 242, 234.3, 267, "x1", 4)
box((183, 221, 279.5, 285), 0.22, 0.72, LIGHT_OAK, 0.012)
tv((198, 216, 284.2, 284.9), None)
dry_branches(186, 282.3, 0.72, 0.9)
chair(196, 276.5, (0, 1), LINEN)
art(206, 234, 0, ARCHES, 1.15, 1.42, 2.12)
curtain((170.4, 243), (170.4, 250.5))
curtain((170.4, 270), (170.4, 277))
curtain((169.8, 236.3), (174, 236.3))

box((171, 219, 330, 357.5), 0.002, 0.018, RUG, 0.006)
bedroom_set(*CLUB, 0, RUST, over=(0.35, 0.42))
closet(225, 234.8, 327, 366.8, "x1", 5)
box((172, 209, 361.5, 366.8), 0.22, 0.72, LIGHT_OAK, 0.012)
tv((184, 202, 366, 366.8), None)
dry_branches(176, 364, 0.72, 0.9)
art(192.7, 313.5, 0, HILLS, 1.05, 1.42, 2.08)
curtain((170.3, 319.8), (170.3, 325))
curtain((170.3, 354), (170.3, 361))
chair(177.5, 356, (0, 1), LINEN)

SOUTH, NORTH = (331, 224.5), (326.2, 344.8)
box((304.5, 330, 203, 246), 0.002, 0.018, RUG, 0.006)
bedroom_set(*SOUTH, -90, OCHRE)
closet(300.3, 321.5, 188.3, 196.7, "y2", 3)
box((299.6, 304.6, 213, 238), 0.22, 0.60, LIGHT_OAK, 0.012)
tv((299.7, 300.4, 217, 235), None)
dry_branches(307, 241.5, 0.0, 1.1)
curtain((326.5, 199), (331, 199))
curtain((343, 199), (347.5, 199))

box((330, 354, 325, 363), 0.002, 0.018, RUG, 0.006)
bedroom_set(*NORTH, 90, TEAL, "e", (0.36, 0.02))
closet(361, 369.8, 339, 366.8, "x1", 3)
box((364.5, 369.8, 316, 337), 0.68, 0.72, LIGHT_OAK, 0.006)
for y in (316.6, 336.4):
    box((364.8, 369.6, y - 0.4, y + 0.4), 0, 0.68, LIGHT_OAK)
chair(361, 326.5, (1, 0), LINEN)
table_lamp(367.4, 319.5, 0.72)
books(367, 330, 0.72)
art(307.5, 344.8, 90, MOONS, 1.0, 1.42, 2.08)
curtain((351, 315.4), (355, 315.4))

# ---------------------------------------------------------------- drawing hall, dining and lounge
box((251, 283, 322, 353), 0.002, 0.020, RUG, 0.006)
sofa(238.5, 249, 325, 354, (-1, 0), 2, cushions=())
sofa(251, 285, 356, 366.8, (0, 1), 3, cushions=())
with turned(268, 361, 180):
    pillow(257, 361 - 0.4, 0.70, 0.48, 0.46, 0.17, SAGE, math.radians(106), 0.08)
    pillow(263, 361 + 0.8, 0.66, 0.42, 0.38, 0.15, LINEN, math.radians(112), -0.12)
    pillow(279, 361 - 0.4, 0.70, 0.48, 0.46, 0.17, RUST, math.radians(106), -0.08)
with turned(243.7, 339.5, 90):
    pillow(233.5, 339.5 - 0.4, 0.70, 0.48, 0.46, 0.17, OCHRE, math.radians(106), 0.08)
    pillow(253.5, 339.5 - 0.4, 0.70, 0.48, 0.46, 0.17, LINEN, math.radians(106), -0.08)
box((239.5, 247.5, 357.5, 365.5), 0.2, 0.5, LIGHT_OAK, 0.012)
table_lamp(243.5, 361.5, 0.5)
round_thing(265, 339, 0.32, 0.36, 0.42, WALNUT)
round_thing(265, 339, 0.02, 0.32, 0.16, WALNUT, 0.10)
round_thing(273.5, 344, 0.42, 0.45, 0.25, COUNTER)
round_thing(273.5, 344, 0.02, 0.42, 0.03, BRASS)
books(262, 337, 0.36)
dry_branches(267.5, 341, 0.36, 0.7)
with turned(305.5, 340, -90):  # Television on a slat wall.
    slats(296, 315, 340, 0, 2.6)
    box((296.5, 314.5, 340.5, 345), 0.25, 0.5, WALNUT, 0.01)
    box((297.5, 313.5, 340.6, 341.4), 0.86, min(1.42, CUT), SCREEN, 0.008)
plant(242.5, 318.5, 1.15)
art(268, 367, 180, SHORE, 1.3, 1.35, 2.1)

box((262, 279, 272, 300), 0.71, 0.75, WALNUT, 0.02)
for y in (277, 295):
    box((264, 277, y - 0.9, y + 0.9), 0.03, 0.71, WALNUT, 0.01)
for y in (279.5, 292.5):
    chair(258.5, y, (1, 0), SAGE)
    chair(282.5, y, (-1, 0), SAGE)
chair(270.5, 267.5, (0, 1), SAGE)
chair(270.5, 304.5, (0, -1), SAGE)
dry_branches(270.5, 286, 0.75, 0.8)
for x, y in ((265, 279.5), (276, 279.5), (265, 292.5), (276, 292.5), (270.5, 275), (270.5, 297)):
    round_thing(x, y, 0.75, 0.758, 0.135, CHINA)
    round_thing(x, y, 0.758, 0.764, 0.095, SAGE)
if CUT > 2:
    for y in (279, 286, 293):  # Three lamps over the table.
        round_thing(270.5, y, 1.86, CEILING, 0.004, FRAME)
        round_thing(270.5, y, 1.62, 1.86, 0.13, RATTAN, 0.05)
        ball(270.5, y, 1.66, 0.045, SHADE)
with turned(304.5, 276.5, -90):
    vanity(304.5, 276.5, 0.95)
box((244.6, 254, 252, 262.5), 0.02, min(1.78, CUT - 0.02), STEEL, 0.02)
if CUT > 2:
    box((253.9, 254.15, 252.2, 262.3), 1.17, 1.18, FRAME)
    box((254, 254.6, 253, 253.5), 0.7, 1.1, FRAME)
    box((254, 254.6, 253, 253.5), 1.25, 1.6, FRAME)
art(244.5, 274, 90, MOONS, 0.8)

box((258, 283, 212, 241), 0.002, 0.020, RUG, 0.006)
sofa(284, 295.8, 211.5, 240, (1, 0), 2, cushions=())
with turned(289.9, 225.7, -90):
    pillow(280.2, 225.7 - 1.0, 0.70, 0.48, 0.46, 0.17, TEAL, math.radians(106), 0.08)
    pillow(299.6, 225.7 - 1.0, 0.70, 0.48, 0.46, 0.17, OCHRE, math.radians(106), -0.08)
round_thing(272, 226, 0.33, 0.37, 0.36, WALNUT)
round_thing(272, 226, 0.02, 0.33, 0.14, WALNUT, 0.09)
books(271, 226, 0.37)
plant(249.5, 239.5, 1.1)
art(296, 225.7, -90, HILLS, 1.15, 1.35, 2.05)
curtain((246, 212.6), (251.5, 212.6))
curtain((289.5, 212.6), (295, 212.6))

# ---------------------------------------------------------------- kitchen
for rect in ((197.5, 240, 186, 196), (197.5, 207.5, 186, 231)):
    box(rect, 0.08, 0.86, CABINET, 0.003)
for p in (213, 220.5, 228, 235.5):
    box((p - 0.06, p + 0.06, 196, 196.08), 0.1, 0.84, FRAME)
for p in (201.8, 208.3, 218.0, 226.6):
    box((207.5, 207.58, p - 0.06, p + 0.06), 0.1, 0.84, FRAME)
box((208, 240, 196, 196.35), 0.74, 0.76, BRASS)
box((207.5, 207.85, 197, 230), 0.74, 0.76, BRASS)
box((197.5, 240, 186, 196.8), 0.86, 0.9, COUNTER)
box((197.5, 208.3, 186, 231), 0.86, 0.9005, COUNTER)
box((226, 237.5, 188, 195), 0.893, 0.904, STEEL, 0.004)
box((227, 236.5, 188.9, 194.2), 0.9, 0.9065, material("sink", (0.2, 0.2, 0.21), 0.3, 0.9))
round_thing(231.7, 187.2, 0.9, 1.22, 0.012, BRASS)
box((231.5, 231.9, 187, 190.6), 1.2, 1.22, BRASS)
box((199, 206.5, 213, 226), 0.9, 0.912, SCREEN, 0.004)
for y in (216.2, 222.8):
    for x in (201, 204.6):
        round_thing(x, y, 0.912, 0.925, 0.065, STEEL)
round_thing(203, 201, 0.9, 1.0, 0.12, POT, 0.16)
for dx, dy in ((-1, 0), (1, 0.6), (0.2, -1)):
    ball(203 + dx, 201 + dy, 1.02, 0.042, OCHRE)
for x, jar in ((211, 0.2), (213, 0.16), (214.8, 0.13)):
    round_thing(x, 188.3, 0.9, 0.9 + jar, 0.045, LINEN)
    round_thing(x, 188.3, 0.9 + jar, 0.915 + jar, 0.047, LIGHT_OAK)
if CUT > 2:
    for rect in ((197.5, 240, 186, 186.14), (197.5, 197.64, 186, 231)):
        parts = [(rect[0], 213, *rect[2:]), (230, rect[1], *rect[2:])] if rect[1] == 240 else [rect]
        for part in parts:
            box(part, 0.9, 1.5, ZELLIGE)
    box((213, 230, 186, 186.14), 0.9, 1.09, ZELLIGE)
    for rect in ((197.5, 212, 186, 191.8), (231, 240, 186, 191.8), (197.5, 203.3, 186, 212.5), (197.5, 203.3, 226.5, 231)):
        box(rect, 1.5, 2.3, LIGHT_OAK, 0.004)
    for p in (198.5, 205.5):
        box((203.3, 203.38, p - 0.06, p + 0.06), 1.52, 2.28, FRAME)
    box((197.5, 206, 213.5, 225.5), 1.62, 1.72, STEEL, 0.006)
    box((197.5, 202, 216.5, 222.5), 1.72, CEILING, STEEL)
    strip = bpy.data.objects.new("under the cupboards", bpy.data.lights.new("strip", "AREA"))
    strip.data.shape, strip.data.size, strip.data.size_y = "RECTANGLE", 0.05, 1.4
    strip.data.energy, strip.data.color = 5, (1, 0.8, 0.58)
    strip.location = at(200, 199, 1.49)
    scene.collection.objects.link(strip)

if CUT > 2:
    for up in (1.35, 1.72):
        box((211, 233, 227.4, 231), up, up + 0.035, LIGHT_OAK, 0.004)
    for x, jar in ((213.5, 0.2), (216, 0.15), (218.3, 0.18)):
        round_thing(x, 229.3, 1.385, 1.385 + jar, 0.05, SAGE if jar == 0.15 else LINEN)
    for i in range(5):
        round_thing(225, 229.2, 1.385 + i * 0.014, 1.394 + i * 0.014, 0.11, CHINA)
    dry_branches(229.5, 229.3, 1.755, 0.6)
    round_thing(214.5, 229.3, 1.755, 1.88, 0.075, POT, 0.09)
    books(221, 229.4, 1.755)

# ---------------------------------------------------------------- bathrooms
for name in ("toilet a", "toilet b", "toilet c"):
    lining(ROOMS[name][0], 2.4, BATH)
with turned(328.5, 287, 180):
    toilet(314.0, 287.2)
    vanity(342.5, 287.2)
    shower(327.5, 287.2, 321)
toilet(343, 289)
vanity(314.5, 289)
shower(329.5, 289, 336)
with turned(168.7, 295.5, 90):
    toilet(168.7, 295.5)
vanity(206.5, 287.7)
shower(190, 287.7)

def cove(x1, x2, y1, y2, wide=6.5, watts=26):
    """A lowered border round a ceiling with light hidden along its inner edge."""
    a, b, c, d = x1 + wide, x2 - wide, y1 + wide, y2 - wide
    low = CEILING - 0.14
    for rect in ((x1, x2, y1, c), (x1, x2, d, y2), (x1, a, c, d), (b, x2, c, d)):
        box(rect, low, low + 0.035, material("cove", (0.90, 0.89, 0.86), 0.95))
    for rect in ((a - 0.4, b + 0.4, c - 0.4, c), (a - 0.4, b + 0.4, d, d + 0.4), (a - 0.4, a, c, d), (b, b + 0.4, c, d)):
        box(rect, low + 0.035, low + 0.065, material("cove", (0.90, 0.89, 0.86), 0.95))
    for x, y, along, across in (((a + b) / 2, c - 1.4, b - a, 0), ((a + b) / 2, d + 1.4, b - a, 0), (a - 1.4, (c + d) / 2, 0, d - c), (b + 1.4, (c + d) / 2, 0, d - c)):
        strip = bpy.data.objects.new("cove light", bpy.data.lights.new("cove light", "AREA"))
        strip.data.shape, strip.data.size, strip.data.size_y = "RECTANGLE", max(along / K, 0.03), max(across / K, 0.03)
        strip.data.energy, strip.data.color = watts * (along + across) / (2 * (b - a + d - c)), (1, 0.87, 0.70)
        strip.location, strip.rotation_euler = at(x, y, low + 0.045), (math.pi, 0, 0)  # Shines upwards.
        strip.visible_camera = False
        scene.collection.objects.link(strip)


COVES = [(238, 305.5, 313, 367), (244, 296, 212, 262), (168.5, 242, 234, 285), (168.5, 235, 313.5, 367), (299.5, 349.5, 197, 262), (307.5, 370, 313.5, 367)]
if INSIDE:
    for rect in COVES:
        cove(*rect)
if CUT > 2:  # Small lights in the ceiling.
    for x, y in ((241.3, 325), (302.2, 325), (241.3, 355), (302.2, 355), (250, 270), (293, 300), (247.3, 222), (292.7, 222), (218, 205), (232, 222), (178, 237.3), (232, 237.3), (178, 281.7), (228, 281.7),
                 (178, 316.8), (225, 316.8), (178, 363.7), (225, 363.7), (302.8, 208), (346.2, 208), (302.8, 251), (346.2, 251), (318, 316.8), (359, 316.8), (318, 363.7), (359, 363.7),
                 (318, 276), (342, 276), (318, 300), (342, 300), (180, 299), (205, 299), (228, 299)):
        up = CEILING - (0.14 if any(a < x < b and c < y < d for a, b, c, d in COVES) else 0)
        round_thing(x, y, up - 0.012, up, 0.055, CHINA)
        round_thing(x, y, up - 0.014, up - 0.011, 0.042, SHADE)
    for x, y, watts in ((328, 276, 17), (328, 300, 17), (192, 300, 17), (229, 299, 10), (270, 336, 18), (225, 210, 14)):
        spot = bpy.data.objects.new("ceiling light", bpy.data.lights.new("ceiling light", "AREA"))
        spot.data.energy, spot.data.size, spot.data.color = watts, 0.5, (1, 0.90, 0.78)
        spot.location = at(x, y, CEILING - 0.05)
        spot.visible_camera = spot.visible_glossy = False
        scene.collection.objects.link(spot)

# Balconies.
for x, way in ((262, (1, 0)), (280, (-1, 0))):
    chair(x, 194, way, LINEN)
round_thing(271, 194, 0.44, 0.47, 0.27, WALNUT)
round_thing(271, 194, -0.03, 0.44, 0.03, FRAME)
plant(247.5, 183.5, 1.0)
plant(291.5, 183.5, 1.0)
plant(*((192, 211) if INSIDE else (171, 211)), 0.9)  # Not in the way of the view of the club house.
plant(148, 317, 1.0)
plant(148, 362, 1.0)
chair(153, 338, (1, 0), LINEN)

# ---------------------------------------------------------------- light and cameras
world = scene.world = bpy.data.worlds.new("sky")
world.use_nodes = True
nodes, links = world.node_tree.nodes, world.node_tree.links
ground = nodes["Background"]
ground.inputs[0].default_value, ground.inputs[1].default_value = (0.93, 0.95, 1.0, 1), 0.55
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.03, (1.0, 0.90, 0.76)
sun.rotation_euler = Vector((-0.55, 0.62, -0.95)).to_track_quat("-Z", "Y").to_euler()  # From the south-east.
scene.collection.objects.link(sun)

camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
scene.camera = camera
render, cycles = scene.render, scene.cycles
render.engine = "CYCLES"
cards = bpy.context.preferences.addons["cycles"].preferences
cards.compute_device_type = "CUDA"
cards.get_devices()
for card in cards.devices:
    card.use = card.type == "CUDA"
cycles.device = "GPU"
cycles.samples, cycles.use_denoising, cycles.max_bounces = int(samples), True, 8
render.resolution_x, render.resolution_y = int(wide), int(tall)
render.use_persistent_data = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = EXPOSURE if INSIDE else 0.25


def save(name):
    """Skips finished pictures, so a stopped run picks up where it left off."""
    path = os.path.join(out, name + ".png")
    if not os.path.exists(path):
        render.filepath = path[:-4] + ".draft.png"
        bpy.ops.render.render(write_still=True)
        os.replace(render.filepath, path)
        print("saved", name, flush=True)


if view == "map":
    # Straight down and without perspective, so the drawings lie exactly over it: 244 x 208 plan pixels, north up.
    render.film_transparent = True
    render.image_settings.color_mode = "RGBA"
    camera.data.type, camera.data.ortho_scale = "ORTHO", 244 / K
    camera.location, camera.rotation_euler = (-2 / K, 0, 30), (0, 0, 0)
    save("map")
elif not INSIDE:
    # From above. Only the flat and its shadow are drawn, so the website puts it on its own ground.
    table = box((-600, 1100, -600, 1100), -0.5, -0.25, material("table", (0.80, 0.785, 0.75), 0.95))
    table.is_shadow_catcher = True
    render.film_transparent = True
    render.image_settings.color_mode = "RGBA"
    turn = FLAT["turn"]
    target, tilt = at(*turn["target"], 0.4), math.radians(turn["tilt"])
    camera.data.lens, camera.data.shift_y = 36 * turn["lens"], -turn["shift"]
    chosen = [int(n) for n in names.split(",")] if names else range(turn["frames"])
    for i in chosen:
        a = math.radians(turn["start"] + 360 * i / turn["frames"])
        camera.location = target + Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt))) * turn["distance"]
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        save(f"turn-{i:03d}")
else:
    ceiling = material("ceiling", (0.93, 0.92, 0.89), 0.95)
    for i, (x1, x2, y1, y2) in enumerate(SOLID[:5]):  # Each a hair lower than the last, so they never share a face.
        box((x1, x2, y1, y2), CEILING - 0.002 * i, CEILING + 0.1, ceiling)
    for i, (x1, x2, y1, y2) in enumerate(BALCONIES):  # The balconies of the floor above.
        box((x1, x2, y1, y2), CEILING + 0.001 * i, CEILING + 0.12, ceiling)
    for rect in ((388, 392, 185, 312), (372, 392, 311, 315)):  # Flat 06, across the light well.
        box(rect, -12, 6, material("outer wall", (0.72, 0.66, 0.56), 0.9))
    skirting()
    # The real neighbourhood, seen from this height, is both the view and the daylight.
    # A balcony has its own, because what stands close by, such as the club house, looks different from each.
    sky = nodes.new("ShaderNodeTexEnvironment")
    links.new(sky.outputs[0], ground.inputs[0])

    def look_out(room):
        layers = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layers")
        sky.image = bpy.data.images.load(os.path.join(layers, f"view-{room}.exr" if "balcony" in room else "view-1105.exr"), check_existing=True)

    ground.inputs[1].default_value = SKY
    sun.data.energy, sun.data.color = 9.0, (1.0, 0.83, 0.64)
    sun.rotation_euler = Vector((-0.80, 0.42, -0.44)).to_track_quat("-Z", "Y").to_euler()  # An hour or two after sunrise.
    camera.data.type, camera.data.panorama_type = "PANO", "EQUIRECTANGULAR"
    render.image_settings.color_mode = "RGB"
    chosen = names.split(",") if names else [room["id"] for room in FLAT["rooms"]]
    for room in FLAT["rooms"]:
        if room["id"] in chosen:
            camera.location = at(*room["at"], FLAT["eye"])
            scene.view_settings.exposure = EXPOSURE - (0.5 if "balcony" in room["id"] else 0)
            look_out(room["id"])
            for part, middle in leaves:
                part.hide_render = (middle.xy - camera.location.xy).length < 1.0
            camera.rotation_euler = (math.pi / 2, 0, -math.pi / 2)  # The middle of the picture looks east.
            save(room["id"])
