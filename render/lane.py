"""The lane between Blocks D, E and F and the drive to the club house, from the user's photos.

The two neighbouring houses in those photos are left out on purpose; trees stand there instead.
"""
import json
import math
import os
import random

import parking
import walls
from gate3 import by_side, ground, places
from groundfloor import RAMP_FOOT

# The planted plot beside the lane: u runs north along it and v runs east, away from it.
CORNER, TURN = (-13.3, -33.8), math.atan2(-0.963, 0.269)
LONG, WIDE = 17.0, 11.0
YARD = 9.5
LANE = [by_side(0, 0), (-30, -3), (-14.6, 13), (-14.6, 24), (-16.1, 26.2), walls.LANE_CORNER, walls.LANE_BEND, ground(705, 295)]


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
    start, end = places(-21.4, 38.6)[1], places(-16.6, 37.4)[1]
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

DEEP = 3.6  # The red strip. In the video of 8:09 its edge passes the back wheels of a parked WagonR.
SWIFT = 3.86  # A Swift; two and a half of them stand in line between the planting and the ramps (the user's measure).
CAR = SWIFT + 0.1
CLEAR = SWIFT * 1.5  # From the foot of the ramps to the parked cars.


FIRST, LAST = -13.0, 15.0  # Where the row of bays begins and ends.
# Block F is drawn as a plain rectangle and then fitted to the plot, so the foot of its ramps is measured after that.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "lib", "turn.json"), encoding="utf-8") as file:
    CORNERS = json.load(file)["tower"]["corners"]
FOOT = [parking.fit(x, RAMP_FOOT, CORNERS) for x in (-13, 14)]


def edge(x):
    """Far edge of the parking bays, then of the drive. Along Block F's long front almost 1.5 cars fit in line between
    the foot of the ramps and the parked cars (the user's measure). Past the last bay the palms step in."""
    if x < LAST:
        (x1, y1), (x2, y2) = FOOT
        return y1 + (y2 - y1) * (x - x1) / (x2 - x1) + CLEAR + CAR
    return max(edge(LAST - 0.001) - (x - LAST) * 2.2, 16.3 - 0.18 * (x - 17.5))


# The long notch in it is where Block F's front steps back. The bays lie on top of it.
PATH = [(-24, 12.4), (16.6, 12.2), (16.4, 7.6), (25.8, 7.6), (26.4, 11), (34, 11), (34, 12.9), (30.4, edge(30.4)), (17.5, edge(17.5)),
        (LAST, edge(LAST)), (-9.3, edge(-9.3)), (-9.7, 24.3), (-15.8, 25.8), (-24, 20)]
BAYS = [(FIRST, edge(FIRST) - DEEP), (LAST, edge(LAST) - DEEP), (LAST, edge(LAST)), (FIRST, edge(FIRST))]
GREEN = [(FIRST, edge(FIRST)), (LAST, edge(LAST)), (17.5, edge(17.5)), (30, edge(30)), (30, 40), (FIRST, 40)]


def drive(boxes, add_mesh, plant, trees, palms, bushes, materials, bike):
    choose = random.Random(9)
    add_mesh("drive", [(x, y, 0.33) for x, y in PATH], [tuple(range(len(PATH)))], materials["grey setts"])
    behind = [(-15.7, 26.8), (-9.6, 25.0), (15.5, 24.9), (18.1, 18.7), (30.5, 15.4), (30.5, 34), (-13.9, 34)]  # Grass where the old plan had paving.
    corner = [(FIRST, edge(FIRST)), (-9.5, edge(-9.5)), (-9.8, 24.5), (-13.4, 25.3)]  # Between the first bays and the slanting wall.
    add_mesh("lane garden", [(x, y, 0.36) for x, y in corner], [(0, 1, 2, 3)], materials["grass"])
    add_mesh("lane garden", [(x, y, 0.34) for x, y in behind], [tuple(range(len(behind)))], materials["grass"])
    add_mesh("bays", [(x, y, 0.335) for x, y in BAYS], [(0, 1, 2, 3)], materials["red setts"])
    for x in range(5):  # Grey bands between the bays.
        m = [0.35, 0, 0, 0, 0, 0.03, 0, 0, 0, 0, DEEP, 0, -8 + x * 4.6, 0.34, DEEP / 2 - edge(-8 + x * 4.6), 1]
        boxes("band", [{"m": m, "c": "ffffff"}], materials["grey setts"])
    for i in range(5):
        bike(-2.6 + i * 0.85, edge(0) - 1.6 + choose.uniform(-0.15, 0.15), math.radians(-62))

    for i in range(9):
        bike(-7.4 + i * 0.72, edge(-5) - 1.6 + choose.uniform(-0.15, 0.15), math.radians(-66), paint=("bike", "iron", "blue")[i % 3])

    # Palms along the edge, then a thick band of trees.
    for i in range(-2, 12):
        x = -2.6 + i * 2.9
        plant(palms[i % 2], x, 0.2, -edge(x) - choose.uniform(0.5, 0.8), choose.uniform(0.85, 1.1))
        for _ in range(3):
            x = -2.6 + i * 2.9 + choose.uniform(-1.2, 1.2)
            plant(choose.choice(bushes), x, 0.1, -edge(x) - choose.uniform(0.6, 0.9), choose.uniform(0.7, 1.1))
    for row in (4.5, 9.5, 14.5):  # Behind the wall.
        for i in range(9):
            x = -1.5 + i * 3.8 + choose.uniform(-0.8, 0.8)
            plant(choose.choice(trees), x, 0.1, -edge(x) - row - choose.uniform(0, 2), choose.uniform(0.85, 1.1))
