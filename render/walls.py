"""The boundary walls round the site, along the property line of the site plan.

Points are x, y on the ground, in metres. The walls by the play area, the south drive, the club
house and the lake stand in parking.py, clubhouse.py and roads.py.
"""
import math

from gate3 import by_side, ground, true
from roads import moved

# The garden wall behind the seven parked cars opposite Block E, measured on the user's photo from Block E's roof (29 December).
CARS = (by_side(-5.6, 11.3), by_side(12.0, 11.3))

LANE_BEND, LANE_CORNER = (-34.0, 46.5), (-32.0, 29.0)  # The lane beside Block E, along the neighbour's house.

LINES = {
    # From gate 2 to the bend; around.py has the wall from there past Block C to gate 3.
    "back lane": [ground(470, 88), ground(464, 79)],
    # From the name wall at gate 3; around.py carries on past Block E's front to the lane, then round Block D.
    "gate 3": [true(-71.4, 64.4), ground(632, 47)],
    "north": [ground(735.7, 193), ground(883, 154.6), ground(911, 238), ground(901, 251), ground(786, 287), LANE_BEND, LANE_CORNER, (-16.1, 26.2), (-9.8, 24.7), (15.5, 24.6), (17.9, 18.4), (30.6, 15.2), (35.3, 12.5)],
    # From the hedge at gate 1 behind Blocks A and B, along the garden to the play area.
    "south": [moved(-86.6, -80.6, True), moved(-81.5, -72.5, True), *(ground(*p) for p in ((309, 369), (400, 343), (424, 327), (450, 311))), by_side(-10.3, 23.0), by_side(-13.4, 13.4), by_side(-6.6, 13.4), CARS[0], CARS[1], (-32.2, -6.8)],
}

ROUND_D = LINES["north"][:5]  # The yard round Block D, inside that wall.


def near(x, y, margin):
    for line in LINES.values():
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            dx, dy = x2 - x1, y2 - y1
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
            if math.hypot(x - x1 - t * dx, y - y1 - t * dy) < margin:
                return True
    return False


def build(boxes, materials):
    groups = {}

    def box(material, x, y, low, high, long, deep, turn):
        c, s = math.cos(turn), math.sin(turn)
        m = [c * long, 0, -s * long, 0, 0, high - low, 0, 0, -s * deep, 0, -c * deep, 0, x, (low + high) / 2, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffffff"})

    for n, line in enumerate(LINES.values()):
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            run, turn = math.hypot(x2 - x1, y2 - y1), math.atan2(y2 - y1, x2 - x1)
            middle = (x1 + x2) / 2, (y1 + y2) / 2
            lift = n * 0.003
            box("base", *middle, 0, 0.55, run + 0.2, 0.26, turn)
            box("wall", *middle, 0.5, 2.05 + lift, run + 0.18, 0.18, turn)
            box("coping", *middle, 2.04 + lift, 2.16 + lift, run + 0.3, 0.32, turn)
            posts = max(1, round(run / 3.2))
            for i in range(posts + 1):
                t = i / posts
                box("wall", x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, 0, 2.28, 0.36, 0.36, turn)
                box("coping", x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, 2.28, 2.37, 0.46, 0.46, turn)
    for name, parts in groups.items():
        boxes("boundary " + name, parts, materials[name])
