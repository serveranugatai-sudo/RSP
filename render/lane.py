"""The lane between Blocks D, E and F and the drive to the club house, from the user's photos.

The two neighbouring houses in those photos are left out on purpose; trees stand there instead.
"""
import math
import random

# The planted plot beside the lane: u runs north along it and v runs east, away from it.
CORNER, TURN = (-13.3, -33.8), math.atan2(-0.963, 0.269)
LONG, WIDE = 17.0, 11.0
YARD = 9.5
LANE = [(-31, 13), (-14.6, 13), (-14.6, 24), (-17.2, 35), (-8, 69), (-12, 69), (-21, 47), (-22, 38), (-29, 28)]


def to_ground(u, v):
    """Ground position as x and z, with z pointing south."""
    c, s = math.cos(TURN), math.sin(TURN)
    return CORNER[0] + u * c - v * s, CORNER[1] + u * s + v * c


def plot():
    corners = ((-YARD - 0.4, -0.6), (LONG + 0.8, -0.6), (LONG + 0.8, WIDE + 0.8), (-YARD - 0.4, WIDE + 0.8))
    return [(x, -z) for x, z in (to_ground(*c) for c in corners)]


def build(boxes, plant, trees, bushes, materials):
    choose = random.Random(5)
    groups = {}

    # A small grove. Low enough to leave Block F's floors in view from the north.
    for i in range(6):
        for v in (2.2, 6.0, 9.8):
            x, z = to_ground(-7.5 + i * 4.6 + choose.uniform(-0.9, 0.9), v + choose.uniform(-0.8, 0.8))
            plant(choose.choice(trees), x, 0.1, z, choose.uniform(0.75, 1.0))
    for _ in range(60):
        x, z = to_ground(choose.uniform(-YARD, LONG), choose.uniform(0.3, WIDE))
        plant(choose.choice(bushes), x, 0.1, z, choose.uniform(0.9, 1.8))

    # Leafy trees along the lane.
    for i in range(6):
        x, z = to_ground(1.6 + i * 3.1, 1.5 + choose.uniform(-0.25, 0.25))
        plant(choose.choice(trees), x, 0.3, z, choose.uniform(0.95, 1.12))

    # The speed bump at Block E's corner.
    start, end = (-21.4, 38.6), (-16.6, 37.4)
    turn = math.atan2(end[1] - start[1], end[0] - start[0])
    c, s = math.cos(turn), -math.sin(turn)
    for i in range(12):
        t = (i + 0.5) / 12
        x, y = (start[k] + (end[k] - start[k]) * t for k in (0, 1))
        m = [0.41 * c, 0, 0.41 * s, 0, 0, 0.09, 0, 0, -0.4 * s, 0, 0.4 * c, 0, x, 0.35, -y, 1]
        groups.setdefault("yellow" if i % 2 else "iron", []).append({"m": m, "c": "ffffff"})

    for name, parts in groups.items():
        boxes("lane " + name, parts, materials[name])


# ---------------------------------------------------------------- the drive past Block F to the club house

PATH = [(-24, 11.9), (41, 10.5), (41, 17), (30, 19), (-24, 19)]
BAYS = [(-3.5, 19), (30, 19), (30, 24.6), (-3.5, 24.6)]
GREEN = [(-3.5, 24.6), (30, 24.6), (30, 40), (-3.5, 40)]


def drive(boxes, add_mesh, plant, trees, palms, bushes, materials, bike):
    choose = random.Random(9)
    add_mesh("drive", [(x, y, 0.33) for x, y in PATH], [tuple(range(len(PATH)))], materials["paving"])
    add_mesh("bays", [(x, y, 0.335) for x, y in BAYS], [(0, 1, 2, 3)], materials["terracotta"])
    for x in range(7):  # Grey bands between the bays.
        m = [0.35, 0, 0, 0, 0, 0.03, 0, 0, 0, 0, 5.6, 0, 1.2 + x * 4.6, 0.34, -21.8, 1]
        boxes("band", [{"m": m, "c": "ffffff"}], materials["ledge"])
    for i in range(5):
        bike(-2.6 + i * 0.85, 22.6 + choose.uniform(-0.15, 0.15), math.radians(-62))

    for i in range(9):
        bike(12.6 + i * 0.72, 22.7 + choose.uniform(-0.15, 0.15), math.radians(-66), paint=("bike", "iron", "blue")[i % 3])

    # Palms along the edge, then a thick band of trees.
    for i in range(12):
        plant(palms[i % 2], -2.6 + i * 2.9, 0.2, -25.7 - choose.uniform(0, 0.7), choose.uniform(0.85, 1.1))
        for _ in range(3):
            plant(choose.choice(bushes), -2.6 + i * 2.9 + choose.uniform(-1.4, 1.4), 0.1, -25.6 - choose.uniform(0, 1.4), choose.uniform(1.2, 2.0))
    for i in range(9):
        x = -1.5 + i * 3.8
        plant(choose.choice(trees), x, 0.1, -29.5 - choose.uniform(0, 2), choose.uniform(0.85, 1.1))
