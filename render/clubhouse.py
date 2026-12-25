"""The club house east of Block F, its lawn and pergolas, modelled from the site photo."""
import math

import numpy as np

# Middle of the building on the ground (x east-ish, z south-ish), and how far it is turned.
SPOT, TURN = (52.0, -2.8), math.radians(16.3)
WIDTH, DEPTH, HEIGHT = 12.0, 16.0, 15.6
FRONT = -DEPTH / 2  # The glass front looks back at Block F.


def to_ground(u, v):
    c, s = math.cos(TURN), math.sin(TURN)
    return SPOT[0] + u * c - v * s, SPOT[1] + u * s + v * c


def footprint(margin=0.0):
    a, b = DEPTH / 2 + margin, WIDTH / 2 + margin
    return [(x, -z) for x, z in (to_ground(*p) for p in ((-a, -b), (a, -b), (a, b), (-a, b)))]


def build(boxes, materials, lit, glass, lamp, place):
    """u runs away from Block F, v across the front, y up."""
    groups = {}

    def box(material, u, y, v, du, dy, dv):
        c, s = math.cos(TURN), math.sin(TURN)
        x, z = to_ground(u, v)
        m = [du * c, 0, du * s, 0, 0, dy, 0, 0, -dv * s, 0, dv * c, 0, x, y, z, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffd9a0"})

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
        box("stone", side * (DEPTH / 2 - 0.2), HEIGHT + 0.5, 0, 0.95, 0.14, WIDTH + 1.2)
        for v in (-4.2, -2.6, 2.6, 4.2):
            box("dark", side * (DEPTH / 2 + 0.03), HEIGHT - 0.1, v, 0.06, 0.4, 0.4)
    box("roof", 0, HEIGHT - 0.6, 0, DEPTH - 0.6, 0.1, WIDTH - 0.6)
    box("stone", 0.5, HEIGHT - 0.35, -0.6, 12, 0.5, 0.3)
    # The ledge above the ground floor.
    box("stone", 0, 3.35, 0, DEPTH + 0.5, 0.22, WIDTH + 0.5)

    # The tall glass front in its red frame, under a tiled hood.
    box("glass", FRONT - 0.05, 8.4, 0, 0.2, 9.0, 4.0)
    for v in (-2.3, 2.3):
        box("red", FRONT - 0.25, 7.0, v, 0.8, 12.6, 0.6)
    box("red", FRONT - 0.25, 3.65, 0, 0.8, 0.5, 5.2)
    box("red", FRONT - 0.25, 13.1, 0, 0.8, 0.5, 5.2)
    for v in (-1.0, 0.0, 1.0):
        box("dark", FRONT - 0.18, 8.4, v, 0.08, 9.0, 0.06)
    for y in (6.6, 9.6):
        box("dark", FRONT - 0.18, y, 0, 0.08, 0.08, 4.0)
    for step in range(7):
        box("tile", FRONT - 0.15 - step * 0.2, 14.15 - step * 0.12, 0, 0.24, 0.1, 5.7)

    # Patterned stone screens either side.
    for side in (-1, 1):
        middle = side * 4.25
        box("groove", FRONT - 0.03, 8.4, middle, 0.08, 8.4, 1.7)
        for row in range(21):
            box("stone", FRONT - 0.09, 4.3 + row * 0.41, middle, 0.08, 0.09, 1.7)
        for column in range(6):
            box("stone", FRONT - 0.09, 8.4, middle - 0.8 + column * 0.32, 0.08, 8.4, 0.09)

    # Entrance: lit glass doors under a black pergola, and a stone apron.
    box("lit", FRONT - 0.1, 1.55, 0, 0.16, 2.5, 3.9)
    for v in (-1.95, -0.98, 0, 0.98, 1.95):
        box("dark", FRONT - 0.2, 1.55, v, 0.08, 2.5, 0.08)
    for i in range(9):
        box("dark", FRONT - 1.1, 3.05, -2.4 + i * 0.6, 1.9, 0.1, 0.08)
    for u in (0.5, 1.7):
        box("dark", FRONT - u, 2.95, 0, 0.1, 0.12, 5.2)
    box("apron", FRONT - 1.9, 0.5, 0.4, 3.4, 0.16, 7.5)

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

    # Lawn edge, garden pergolas and the boundary wall.
    lawn = FRONT - 9.2
    box("dark", lawn - 0.2, 0.75, 0.3, 0.6, 0.7, 10.6)
    for v, wide in ((4.7, 2.6), (-4.9, 2.2)):
        for u in (lawn + 0.3, lawn + 4.2):
            for w in (-wide / 2, wide / 2):
                box("dark", u, 1.75, v + w, 0.12, 2.8, 0.12)
        for i in range(12):
            box("dark", lawn + 0.1 + i * 0.4, 3.2, v, 0.09, 0.12, wide + 0.9)
        for w in (-wide / 2, wide / 2):
            box("dark", lawn + 2.25, 3.08, v + w, 4.9, 0.12, 0.1)
    for side in (-1, 1):
        box("wall", -2.5, 1.1, side * 7.6, 25, 1.7, 0.2)
        box("wall", -2.5, 2.0, side * 7.6, 25, 0.1, 0.34)
    box("wall", DEPTH / 2 + 2, 1.1, 0, 0.2, 1.7, 15.2)

    for name, parts in groups.items():
        boxes("club " + name, parts, {"glass": glass, "lit": lit}.get(name) or materials[name], name == "lit")

    # Warm light washing up the front, over the lawn and at the door.
    for v in (-3.0, 3.0):
        foot = place(*[(x, 0.8, z) for x, z in [to_ground(FRONT - 1.6, v)]][0])
        top = place(*[(x, 13, z) for x, z in [to_ground(FRONT + 0.6, v)]][0])
        up = lamp("SPOT", foot, 1700, (1, 0.7, 0.4), spot_size=math.radians(50), spot_blend=1.0, shadow_soft_size=0.1)
        up.rotation_euler = (top - foot).to_track_quat("-Z", "Y").to_euler()
    for u, v, power in ((FRONT - 1.4, 0, 260), (lawn + 2.2, 4.7, 160), (lawn + 2.2, -4.9, 160)):
        x, z = to_ground(u, v)
        lamp("POINT", place(x, 2.7, z), power, (1, 0.76, 0.5), shadow_soft_size=0.15)
