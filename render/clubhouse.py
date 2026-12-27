"""The club house east of Block F, its lawn, forecourt and pergolas, modelled from the site photos."""
import math
import random

import numpy as np

# Middle of the building on the ground (x east-ish, z south-ish), and how far it is turned.
# Its near side lines up with Block F's north front, so from the lane F hides most of it (user's photos of 26 December).
SPOT, TURN = (51.7, -4.1), math.radians(5)
# The plan below was drawn 16 m deep and 12 m wide; measured from above it is slightly smaller.
LONG, ACROSS = 0.97, 0.875
WIDTH, DEPTH, HEIGHT = 12.0, 16.0, 15.6
FRONT = -DEPTH / 2  # The glass front looks back at Block F.


def to_ground(u, v):
    c, s = math.cos(TURN), math.sin(TURN)
    u, v = u * LONG, v * ACROSS
    return SPOT[0] + u * c - v * s, SPOT[1] + u * s + v * c


def footprint(margin=0.0):
    a, b = DEPTH / 2 + margin, WIDTH / 2 + margin
    return [(x, -z) for x, z in (to_ground(*p) for p in ((-a, -b), (a, -b), (a, b), (-a, b)))]


# The lawn in front, as u and v (see build): the kerb runs along its last three sides.
LAWN = [(FRONT - 0.2, -7.3), (FRONT - 7.6, -7.3), (FRONT - 9.2, -3.6), (FRONT - 5.6, 3.4), (FRONT - 0.6, 4.4), (FRONT - 0.2, 4.4)]
END = 18.5  # The boundary wall behind the pool, as u.
POOL = (11.3, 16.0, 4.6)  # u where it begins and ends, and half its length along v. Size estimated.
CORNER = (34.6, -8.5)  # Where the boundary wall turns along the drive: x, then y (north).


def ground(u, v):
    x, z = to_ground(u, v)
    return x, -z


def pool_yard():
    """The walled yard behind the club house, with some room round it."""
    return [ground(u, v) for u, v in ((7, -10), (7, 10), (END + 2, 10), (END + 2, -10))]


def forecourt():
    """The paved area between Block F, the lawn and the boundary wall."""
    return [(24.0, 9.0), (24.0, 13.8), (30.6, 14.6), ground(FRONT - 7.6, -7.6), ground(FRONT, -7.6), ground(FRONT, 6.4), ground(9.5, 6.4),
            ground(9.5, 7.6), ground(-15, 7.6), CORNER, (32.4, -16.0), (20.0, -16.0), (23.5, -9.0), (26.5, 6.0)]


def build(boxes, materials, lit, glass, lamp, place, words):
    """u runs away from Block F, v across the front, y up."""
    groups = {}

    def box(material, u, y, v, du, dy, dv):
        c, s = math.cos(TURN), math.sin(TURN)
        x, z = to_ground(u, v)
        du, dv = du * LONG, dv * ACROSS
        m = [du * c, 0, du * s, 0, 0, dy, 0, 0, -dv * s, 0, dv * c, 0, x, y, z, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffd9a0"})

    def bar(material, u, y, v, run, thick, deep, tilt):
        """A strip lying on the front, tilted in its plane."""
        c, s, a, b = math.cos(TURN), math.sin(TURN), math.cos(tilt), math.sin(tilt)
        x, z = to_ground(u, v)
        run_across, thick_across = a * run * ACROSS, b * thick * ACROSS
        m = [-s * run_across, b * run, c * run_across, 0, s * thick_across, a * thick, -c * thick_across, 0, c * deep, 0, s * deep, 0, x, y, z, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffd9a0"})

    choose = random.Random(4)

    def branch(v, y, angle, length):
        """A carved tree, one limb at a time."""
        end_v, end_y = v + math.cos(angle) * length, y + math.sin(angle) * length
        bar("stone", FRONT - 0.12, (y + end_y) / 2, (v + end_v) / 2, length * 1.1, 0.03 + length * 0.09, 0.09, angle)
        if length > 0.13:
            for side in (-1, 1):
                branch(end_v, end_y, angle + side * choose.uniform(0.35, 0.65), length * choose.uniform(0.66, 0.78))

    # Body, corner towers and roof edge.
    box("stone", 0, HEIGHT / 2, 0, DEPTH - 0.8, HEIGHT - 1.2, WIDTH - 0.8)
    for u in (-DEPTH / 2 + 1.9, DEPTH / 2 - 1.9):
        for side in (-1, 1):
            box("stone", u, HEIGHT / 2 - 0.3, side * (WIDTH / 2 - 1.75), 3.8, HEIGHT - 0.6, 3.5)
            for row in range(30):  # Grooves between the stone courses.
                box("groove", u, 1.0 + row * 0.46, side * (WIDTH / 2 - 1.75), 3.83, 0.035, 3.53)
    for side in (-1, 1):
        box("stone", 0, HEIGHT - 0.1, side * (WIDTH / 2 - 0.15), DEPTH + 0.7, 1.1, 0.35)
        box("stone", side * (DEPTH / 2 - 0.15), HEIGHT - 0.1, 0, 0.35, 1.1, WIDTH + 0.7)
        box("stone", 0, HEIGHT + 0.5, side * (WIDTH / 2 - 0.2), DEPTH + 1.2, 0.14, 0.95)
        box("stone", side * (DEPTH / 2 - 0.2), HEIGHT + 0.495, 0, 0.95, 0.14, WIDTH + 1.19)
        for v in (-1.15, 1.15) if side < 0 else (-4.2, -2.6, 2.6, 4.2):
            box("stone", side * (DEPTH / 2 + 0.05), HEIGHT - 0.1, v, 0.1, 0.72, 0.72)
            box("dark", side * (DEPTH / 2 + 0.1), HEIGHT - 0.1, v, 0.08, 0.42, 0.42)
    box("roof", 0, HEIGHT - 0.6, 0, DEPTH - 0.6, 0.1, WIDTH - 0.6)
    box("stone", 0.5, HEIGHT - 0.35, -0.6, 12, 0.5, 0.3)
    # The front corners rise above the roof edge, with a cornice at two heights.
    for side in (-1, 1):
        box("stone", FRONT + 1.75, HEIGHT + 0.45, side * (WIDTH / 2 - 1.6), 3.9, 1.5, 3.6)
        for y, out in ((HEIGHT - 0.55, 0.35), (HEIGHT + 0.42, 0.2), (HEIGHT + 1.24, 0.5)):
            box("stone", FRONT + 1.75, y, side * (WIDTH / 2 - 1.6), 3.9 + out * 2, 0.16, 3.6 + out * 2)
    # The ledge above the ground floor.
    box("stone", 0.3, 3.35, 0, DEPTH, 0.22, WIDTH + 0.5)
    for side in (-1, 1):
        box("stone", FRONT, 3.35, side * 4.43, 0.5, 0.22, 3.64)

    # The tall glass front in its red frame, under a tiled hood, with a cornice below it.
    box("glass", FRONT - 0.05, 8.8, 0, 0.2, 8.3, 4.0)
    for v in (-2.3, 2.3):
        box("red", FRONT - 0.25, 7.0, v, 0.8, 12.6, 0.6)
    box("red", FRONT - 0.25, 4.45, 0, 0.8, 0.5, 5.2)
    box("red", FRONT - 0.25, 13.1, 0, 0.8, 0.5, 5.2)
    box("stone", FRONT - 0.42, 4.55, 0, 1.0, 0.3, 6.1)
    box("stone", FRONT - 0.42, 4.32, 0, 0.8, 0.16, 5.6)
    for v in (-1.0, 0.0, 1.0):
        box("dark", FRONT - 0.18, 8.8, v, 0.08, 8.3, 0.06)
    for y in (6.7, 8.8, 10.9):
        box("dark", FRONT - 0.18, y, 0, 0.08, 0.08, 4.0)
    for step in range(7):
        box("tile", FRONT - 0.15 - step * 0.2, 14.15 - step * 0.12, 0, 0.24, 0.1, 5.7)
    for i in range(20):  # Rounded tile ribs running down the hood.
        for step in range(7):
            box("tile", FRONT - 0.15 - step * 0.2, 14.22 - step * 0.12, -2.75 + i * 0.29, 0.26, 0.07, 0.1)

    # Honeycomb stone screens either side, in moulded frames, with a carved tree below each.
    for side in (-1, 1):
        middle = side * 4.3
        box("groove", FRONT - 0.03, 8.75, middle, 0.08, 8.0, 1.7)
        for v in (-0.92, 0.92):
            box("stone", FRONT - 0.08, 8.75, middle + v, 0.16, 8.3, 0.14)
        for y in (4.67, 12.83):
            box("stone", FRONT - 0.08, y, middle, 0.16, 0.14, 1.98)
        size = 0.17  # Side of one honeycomb cell.
        for column in range(6):
            for row in range(27):
                v = middle - 0.72 + column * size * 1.5 * 1.13
                y = 4.92 + (row + column % 2 / 2) * size * math.sqrt(3)
                if y > 12.7:
                    continue
                for k in range(3):  # Three sides each; the neighbours bring the rest.
                    a = math.radians(30 + k * 60)
                    bar("jaali", FRONT - 0.1, y + math.sin(a) * size * 0.87, v + math.cos(a) * size * 0.98, size * 1.05, 0.055, 0.09, a + math.pi / 2)
        box("groove", FRONT - 0.03, 1.95, middle, 0.08, 1.9, 1.5)
        for v in (-0.83, 0.83):
            box("stone", FRONT - 0.08, 1.95, middle + v, 0.16, 2.2, 0.14)
        for y in (0.92, 2.98):
            box("stone", FRONT - 0.08, y, middle, 0.16, 0.14, 1.8)
        branch(middle, 1.02, math.pi / 2, 0.5)

    # Entrance: lit glass doors in a red recess, the name above them and a black canopy.
    box("red", FRONT - 0.02, 3.5, 0, 0.2, 1.6, 4.0)
    box("lit", FRONT - 0.1, 1.55, 0, 0.16, 2.4, 3.6)
    for v in (-1.8, -0.9, 0, 0.9, 1.8):
        box("dark", FRONT - 0.2, 1.55, v, 0.08, 2.5, 0.08)
    box("dark", FRONT - 0.2, 2.78, 0, 0.08, 0.1, 3.7)
    for i in range(9):
        box("dark", FRONT - 0.95, 3.95, -2.4 + i * 0.6, 1.5, 0.1, 0.08)
    for u in (0.5, 1.5):
        box("dark", FRONT - u, 3.85, 0, 0.1, 0.12, 5.2)
    x, z = to_ground(FRONT - 0.16, 0)
    words("CLUB HOUSE", 0.5, place(x, 3.32, z), -TURN - math.pi / 2)
    box("apron", FRONT - 1.7, 0.57, 0.2, 3.0, 0.2, 7.4)

    # Side windows, and slits in the recess between them.
    for side in (-1, 1):
        face = side * (WIDTH / 2 - 0.38)
        for floor in range(4):
            y = 2.1 + floor * 3.4
            for u in (-2.9, 2.9):
                box("stone", u, y, face, 1.9, 2.0, 0.24)
                box("glass" if (floor + (u > 0) + (side > 0)) % 3 else "lit", u, y, face + side * 0.08, 1.4, 1.5, 0.2)
                box("dark", u, y, face + side * 0.2, 0.05, 1.5, 0.05)
            box("glass", 0.0, y, face + side * 0.03, 0.45, 1.3, 0.2)
        for u in (-1.1, 1.1):
            box("stone", u, HEIGHT / 2, face + side * 0.12, 0.45, HEIGHT - 2, 0.5)

    for name, parts in groups.items():
        boxes("club " + name, parts, {"glass": glass, "lit": lit}.get(name) or materials[name], name == "lit")

    # Warm light washing up the front, over the lawn and at the door.
    for v in (-3.0, 3.0):
        foot = place(*[(x, 0.8, z) for x, z in [to_ground(FRONT - 1.6, v)]][0])
        top = place(*[(x, 13, z) for x, z in [to_ground(FRONT + 0.6, v)]][0])
        up = lamp("SPOT", foot, 800, (1, 0.78, 0.54), spot_size=math.radians(50), spot_blend=1.0, shadow_soft_size=0.1)
        up.rotation_euler = (top - foot).to_track_quat("-Z", "Y").to_euler()
    x, z = to_ground(FRONT - 1.4, 0)
    lamp("POINT", place(x, 2.7, z), 200, (1, 0.86, 0.68), shadow_soft_size=0.15)
    # The white floodlight on the roof corner that lights the lawn.
    x, z = to_ground(FRONT - 0.5, -5.2)
    fx, fz = to_ground(FRONT - 6, -0.5)
    boxes("fine floodlight", [{"m": [0.4, 0, 0, 0, 0, 0.3, 0, 0, 0, 0, 0.4, 0, x, HEIGHT + 1.6, z, 1], "c": "ffffff"}], materials["flood"])
    flood = lamp("SPOT", place(x, HEIGHT + 1.5, z), 5200, (0.86, 0.92, 1.0), spot_size=math.radians(85), spot_blend=1.0, shadow_soft_size=0.15)
    flood.rotation_euler = (place(fx, 0, fz) - place(x, HEIGHT + 1.5, z)).to_track_quat("-Z", "Y").to_euler()


def garden(boxes, add_mesh, plant, trees, palms, bushes, materials, lamp, place):
    """The lawn, granite kerb, two pergolas, planting and boundary wall."""
    choose = random.Random(8)
    groups = {}

    def beam(material, a, b, y, tall, thick, extend=0.0):
        """A block from a to b, given as u and v."""
        (x1, z1), (x2, z2) = to_ground(*a), to_ground(*b)
        solid(material, x1, z1, x2, z2, y, tall, thick, extend)

    def solid(material, x1, z1, x2, z2, y, tall, thick, extend=0.0):
        run = math.hypot(x2 - x1, z2 - z1) or 1
        c, s, run = (x2 - x1) / run, (z2 - z1) / run, run + extend
        m = [run * c, 0, run * s, 0, 0, tall, 0, 0, -thick * s, 0, thick * c, 0, (x1 + x2) / 2, y, (z1 + z2) / 2, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffffff"})

    def post(material, u, v, y, wide, tall):
        beam(material, (u - wide / 2, v), (u + wide / 2, v), y, tall, wide)

    def grow(mesh, u, v, size, y=0.5):
        x, z = to_ground(u, v)
        plant(mesh, x, y, z, size)

    court = forecourt()
    paving = add_mesh("forecourt", [(x, y, 0.345) for x, y in court], [tuple(range(len(court)))], materials["paving"])
    add_mesh("club lawn", [(*ground(*p), 0.62) for p in LAWN], [tuple(range(len(LAWN)))], materials["lawn"])

    # Black granite kerb along the lawn, a planter at its corner and small shrubs inside it.
    edge = LAWN[2:5]
    for a, b in zip(edge, edge[1:]):
        beam("granite", a, b, 0.62, 0.62, 0.42, 0.4)
        run = math.hypot(b[0] - a[0], b[1] - a[1])
        for i in range(int(run / 0.55)):
            t = (i + 0.6) / int(run / 0.55)
            grow(bushes[i % 3], a[0] + (b[0] - a[0]) * t + 0.55, a[1] + (b[1] - a[1]) * t - 0.25, choose.uniform(0.42, 0.6))
    post("granite", FRONT - 5.7, 3.7, 0.75, 1.7, 0.95)
    grow(trees[0], FRONT - 5.7, 3.7, 0.36, 1.1)
    for i in range(9):
        if abs(i - 4) > 1:
            grow(bushes[i % 3], FRONT - 3.4, -3.3 + i * 0.85, 0.5)
            grow(bushes[i % 3], FRONT - 0.3, -5.6 + i * 1.3, 0.55)
    for i in range(6):  # Stepping stones beside the wall.
        post("stepping", FRONT - 0.7 - i * 0.12, -4.4 - i * 0.55, 0.65, 0.42, 0.06)

    # The curved pergola over a curved seat, at the far corner of the lawn.
    centre, inner, outer = (FRONT - 5.0, -3.4), 2.9, 4.9
    first, last = math.radians(150), math.radians(232)

    def ring(radius, angle):
        return centre[0] + math.cos(angle) * radius, centre[1] + math.sin(angle) * radius

    steps = 12
    for i in range(steps):
        a, b = (first + (last - first) * k / steps for k in (i, i + 1))
        for radius in (inner + 0.25, outer - 0.25):
            beam("steel", ring(radius, a), ring(radius, b), 3.05, 0.16, 0.12, 0.06)
        beam("granite", ring(inner + 1.0, a), ring(inner + 1.0, b), 0.95, 0.12, 0.75, 0.2)
        beam("bench", ring(inner + 1.0, a), ring(inner + 1.0, b), 0.65, 0.5, 0.5, 0.15)
        beam("steel", ring(inner - 0.2, (a + b) / 2), ring(outer + 0.2, (a + b) / 2), 3.24, 0.2, 0.09)
    for angle in (first + 0.06, last - 0.06):
        for radius in (inner + 0.25, outer - 0.25):
            for shift in (-0.03, 0.03):
                post("steel", *ring(radius, angle + shift), 1.65, 0.14, 2.7)

    # The long pergola over the seats on the way to the door.
    for u in (FRONT - 7.4, FRONT - 5.7, FRONT - 4.0, FRONT - 2.3):
        for v in (4.3, 6.7):
            post("steel", u, v, 1.7, 0.14, 2.8)
    for v in (4.3, 6.7):
        beam("steel", (FRONT - 7.8, v), (FRONT - 1.9, v), 3.1, 0.16, 0.12)
    for i in range(16):
        u = FRONT - 7.7 + i * 0.38
        beam("steel", (u, 3.8), (u, 7.2), 3.26, 0.16, 0.08)
    beam("granite", (FRONT - 4.7, 4.6), (FRONT - 1.0, 4.9), 0.72, 0.5, 0.7)
    # The side door: slate piers, two stone steps and a steel canopy on slim posts.
    for u in (-3.4, 0.6):
        post("steel", u, 6.8, 1.75, 0.13, 2.9)
    for v in (5.7, 6.8):
        beam("steel", (-3.7, v), (0.9, v), 3.12, 0.18, 0.1)
    for i in range(11):
        beam("steel", (-3.6 + i * 0.44, 5.6), (-3.6 + i * 0.44, 6.9), 3.26, 0.1, 0.07)
    for u in (-3.1, 0.3):
        beam("granite", (u - 0.45, 5.72), (u + 0.45, 5.72), 1.65, 2.6, 0.3)
    beam("glow", (-2.4, 5.68), (-0.4, 5.68), 1.7, 2.3, 0.12)
    for u in (-2.45, -1.4, -0.35):
        beam("steel", (u - 0.04, 5.76), (u + 0.04, 5.76), 1.7, 2.35, 0.08)
    for step in range(2):
        beam("granite", (-2.9, 6.0 + step * 0.2), (0.1, 6.0 + step * 0.2), 0.55 - step * 0.09, 0.3 - step * 0.1, 0.45)
    for u, v in ((FRONT - 4.8, 5.5), (FRONT - 8.2, -5.2)):
        x, z = to_ground(u, v)
        lamp("POINT", place(x, 2.8, z), 130, (1, 0.8, 0.56), shadow_soft_size=0.15)

    # Panelled boundary wall with a coping, turning along the drive.
    def wall(x1, z1, x2, z2):
        solid("wall", x1, z1, x2, z2, 1.2, 1.9, 0.18)
        solid("coping", x1, z1, x2, z2, 2.2, 0.14, 0.34, 0.2)
        solid("coping", x1, z1, x2, z2, 0.4, 0.3, 0.3)
        run = math.hypot(x2 - x1, z2 - z1)
        for i in range(int(run / 3) + 1):
            t = min(1, i * 3 / run)
            x, z = x1 + (x2 - x1) * t, z1 + (z2 - z1) * t
            solid("coping", x - 0.16, z, x + 0.16, z, 1.2, 2.0, 0.32)

    bend = to_ground(-15, 7.9)
    wall(*to_ground(FRONT - 9.4, -7.8), *to_ground(10, -7.8))
    # The pool lies behind the club house, inside the same wall.
    wall(*to_ground(10, -7.8), *to_ground(END, -7.8))
    wall(*to_ground(END, -7.8), *to_ground(END, 7.9))
    wall(*to_ground(END, 7.9), *bend)
    deck = [ground(*p) for p in ((8, -7.6), (8, 7.6), (END - 0.1, 7.6), (END - 0.1, -7.6))]
    add_mesh("pool deck", [(x, y, 0.42) for x, y in deck], [(0, 1, 2, 3)], materials["deck"])
    near, far, side = POOL
    add_mesh("pool water", [(*ground(*p), 0.45) for p in ((near, -side), (near, side), (far, side), (far, -side))], [(0, 1, 2, 3)], materials["pool"])
    for i, (a, b) in enumerate((((near, -side), (near, side)), ((far, -side), (far, side)), ((near, -side), (far, -side)), ((near, side), (far, side)))):
        beam("poolside", a, b, 0.47 + i // 2 * 0.005, 0.12, 0.45, 0.45)
    for v in (-0.35, 0.35):  # The ladder.
        post("rail", near + 0.1, side * 0.55 + v, 0.85, 0.06, 0.8)
        beam("rail", (near - 0.35, side * 0.55 + v), (near + 0.12, side * 0.55 + v), 1.25, 0.06, 0.06)
    for v in (-4.6, -1.6, 1.6, 4.6):
        beam("bench", (far + 0.75, v - 0.8), (far + 0.75, v + 0.8), 0.68, 0.2, 0.6)
    for v in (-6.4, 6.4):
        x, z = to_ground(END - 0.8, v)
        post("steel", END - 0.8, v, 1.6, 0.1, 2.4)
        lamp("POINT", place(x, 2.9, z), 150, (1, 0.8, 0.56), shadow_soft_size=0.15)
    wall(*bend, CORNER[0] + 0.3, -CORNER[1])
    wall(CORNER[0] + 0.3, -CORNER[1], 32.6, 16.0)
    # A kerb holds back the palms beside the path.
    a, b = (bend[0] - 1.7, bend[1] + 1.6), (CORNER[0] - 1.6, -CORNER[1])
    solid("bench", *a, *b, 0.45, 0.3, 0.22)
    solid("bench", *b, 31.4, 15.4, 0.45, 0.3, 0.22)
    # The planted strip along the side passage.
    beam("bench", (-8.5, 6.95), (9.5, 6.95), 0.5, 0.25, 0.14)
    for i in range(15):
        grow(bushes[i % 3], -8.2 + i * 1.2, 7.35, choose.uniform(0.6, 1.0), 0.4)
        if i % 3 == 0:
            grow(palms[i % 2], -7.6 + i * 1.2, 7.4, choose.uniform(0.5, 0.75), 0.4)

    # Young palms and trees along the walls.
    for i in range(6):
        grow(palms[i % 2] if i % 2 else trees[i % 4], FRONT - 1.6 - i * 1.25, -6.9, choose.uniform(0.42, 0.58))
    for i in range(7):
        t = (i + 0.4) / 7
        x, z = bend[0] + (CORNER[0] - bend[0]) * t - 0.8, bend[1] + (-CORNER[1] - bend[1]) * t
        plant(palms[i % 2], x, 0.3, z, choose.uniform(0.5, 0.75))
        plant(bushes[i % 3], x, 0.3, z + 0.7, choose.uniform(0.9, 1.3))
    for i in range(5):
        plant(palms[i % 2], 35.3 - i * 0.2, 0.3, 9.2 + i * 1.5, choose.uniform(0.7, 0.95))

    # Drain covers and rubber mats in the paving.
    for x, z, w, d in ((32.2, -9.0, 1.1, 0.8), (33.2, -6.6, 1.1, 0.8)):
        for i in range(7):
            solid("steel", x - w / 2, z - d / 2 + i * d / 6, x + w / 2, z - d / 2 + i * d / 6, 0.36, 0.03, 0.05)

    for name, parts in groups.items():
        boxes("garden " + name, parts, materials[name])
    return paving
