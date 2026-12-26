"""The ramp to the basement beside Block F and the drive along its right side, from the user's photos.

Coordinates are the web model's: x east, y up, z south. The lane is on the north side.
"""
import math
import random

# Block F and its ramp are drawn on a 48 x 22 m rectangle; fit() then gives them their true shape.
# The basement ramp beside Block F's east end: x, then y (north), in metres.
PIT = (24.6, 27.9, -18.0, 8.0)
PIT_SIDE = (16.0, 24.6, -18.0, -12.9)  # Round the corner, along Block F's long side.
# The drive beyond it, with the generator, gym, plant room and playground: x, then y.
# Those stand this much further north than the numbers here say; right_side() is moved as a whole.
NEARER = 6.6
DRIVE = [(-30, -11.4), (24, -11.4), (24, 0), (32, -12), (32, -24.2), (-13, -24.2), (-13, -23.6), (-30, -23.6)]
PLAY = [(-32.2, -23.4), (-16.2, -23.4), (-16.2, -33.8), (-32.2, -33.8)]
YARD = [(-33, -9), (33, -5), (33, -19.5), (-10, -19.5), (-10, -28), (-33, -28)]
PASSAGE = [(-30.6, -12), (-24.2, -12), (-24.2, 13), (-30.6, 13)]  # Beside the west end, kept clear.
OUTLOOK = [(-37, -27.4), (-4, -27.4), (-4, -40), (-37, -40)]  # No tall trees in front of the playground.
DEEP = -2.5


def fit(x, y, corners):
    """Where a point of the 48 x 22 m drawing really stands. corners: anticlockwise from the south-west."""
    u, v = x / 24, y / 11
    shares = ((1 - u) * (1 - v), (1 + u) * (1 - v), (1 + u) * (1 + v), (1 - u) * (1 + v))
    return tuple(sum(s * c[i] for s, c in zip(shares, corners)) / 4 for i in (0, 1))


def parapet(wall, x1, y1, x2, y2, lift):
    """A cream wall with a red lattice panel between every pair of posts.

    lift: a few millimetres, different for each wall, so tops that cross at corners never coincide."""
    length = math.hypot(x2 - x1, y2 - y1)
    c, s = (x2 - x1) / length, (y2 - y1) / length

    def piece(material, at, up, run, tall, thick):
        wall(x1 + c * (at - run / 2), y1 + s * (at - run / 2), x1 + c * (at + run / 2), y1 + s * (at + run / 2), up + lift, tall, thick + lift, material)

    piece("wall", length / 2, 0.5, length + 0.2, 0.5, 0.3)
    piece("wall", length / 2, 1.42, length + 0.3, 0.22, 0.34)
    bays = max(1, round(length / 1.9))
    step = length / bays
    for i in range(bays + 1):
        piece("wall", i * step, 1.03, 0.42, 0.58, 0.29)
    for i in range(bays):
        at = (i + 0.5) * step
        piece("shade", at, 1.03, step - 0.4, 0.58, 0.05)
        for k in range(7):
            piece("lattice", at + (k - 3) * (step - 0.42) / 7, 1.03, 0.07, 0.58, 0.16)
        for k in range(4):
            piece("lattice", at, 0.8 + k * 0.155, step - 0.42, 0.05, 0.14)


def build(boxes, add_mesh, materials, lamp, place):
    """The ramp to the basement; the ground floor itself is in groundfloor.py."""
    groups = {}

    def box(material, x, y, z, w, h, d):
        groups.setdefault(material, []).append({"m": [w, 0, 0, 0, 0, h, 0, 0, 0, 0, d, 0, x, y, z, 1], "c": "ffffff"})

    # The ramp down to the basement: south along the east end, then round the corner and west along
    # the long side, with a cut-off corner. Its walls stand on the edge all the way round.
    west, east, south, north = PIT
    far, _, low, inner = PIT_SIDE
    turn_in = north - 14
    add_mesh("ramp", [(west, north, 0.31), (east, north, 0.31), (east, turn_in, DEEP), (west, turn_in, DEEP), (east, low, DEEP), (west, low, DEEP),
                      (west, inner, DEEP), (far, inner, DEEP), (far, low, DEEP)], [(0, 3, 2, 1), (3, 5, 4, 2), (6, 7, 8, 5)], materials["setts"])

    def wall(x1, y1, x2, y2, up, tall, thick, material="wall", extend=0.0):
        """A wall between two points on the ground."""
        run = math.hypot(x2 - x1, y2 - y1)
        c, s = (x2 - x1) / run, (y2 - y1) / run
        run += extend
        groups.setdefault(material, []).append({"m": [run * c, 0, -run * s, 0, 0, tall, 0, 0, thick * s, 0, thick * c, 0, (x1 + x2) / 2, up, -(y1 + y2) / 2, 1], "c": "ffffff"})

    cut = 3.0
    rim = [(east + 0.12, north), (east + 0.12, low + cut), (east - cut, low - 0.12), (far - 0.12, low - 0.12), (far - 0.12, inner + 0.1)]
    add_mesh("ramp corner", [(east + 0.05, low + cut, 0.35), (east - cut, low - 0.05, 0.35), (east + 0.05, low - 0.05, 0.35)], [(0, 1, 2)], materials["paving"])
    middle, deep = (DEEP + 0.32) / 2, 0.32 - DEEP
    for i, ((x1, y1), (x2, y2)) in enumerate(zip(rim, rim[1:])):
        wall(x1, y1, x2, y2, middle - i * 0.004, deep, 0.24 + i * 0.004)
        parapet(wall, x1, y1, x2, y2, i * 0.004)
    wall(west - 0.12, north, west - 0.12, inner, middle, deep, 0.24)
    wall(west, inner + 0.12, far, inner + 0.12, middle, deep, 0.24)
    # The basement, seen through a red screen and an open way in.
    wall(far + 0.5, inner + 0.02, far + 3.9, inner + 0.02, DEEP + 1.1, 1.5, 0.06, "inside")
    for i in range(13):
        x = far + 0.6 + i * 0.25
        wall(x, inner - 0.05, x + 0.07, inner - 0.05, DEEP + 1.1, 1.5, 0.08, "lattice")
    for i in range(6):
        wall(far + 0.5, inner - 0.05, far + 3.9, inner - 0.05, DEEP + 0.42 + i * 0.27, 0.05, 0.08, "lattice")
    wall(far + 4.7, inner + 0.02, far + 8.2, inner + 0.02, DEEP + 1.15, 2.3, 0.06, "inside")
    for x in (far + 5.5, (west + east) / 2):
        lamp("POINT", place(x, -0.2, -(inner + low) / 2), 90, (0.95, 0.9, 0.8), shadow_soft_size=0.2)
    # A low wall closes this end of the parking level, with planters stepping down beside the ramp.
    wall(16.0, -11.0, 23.6, -11.0, 0.9, 1.15, 0.22)
    wall(23.6, -11.0, 23.6, -4.0, 0.9, 1.15, 0.22)
    for i in range(4):
        wall(24.4, 7.4 - i * 1.9, 24.4, 5.7 - i * 1.9, 0.75 - i * 0.09, 0.7, 0.8, "slate")

    box("wall", east + 0.12, 0.9, -north, 0.62, 1.4, 0.62)
    # Yellow and black hump where the lane meets the forecourt.
    for i in range(16):
        x = 24.4 + i * 0.42
        box("yellow" if i % 2 else "iron", x, 0.38, -10.0 - i * 0.05, 0.4, 0.1, 0.42)

    for name, parts in groups.items():
        fine = name in ("line", "lattice", "sign", "downlight", "tube", "frame", "yellow", "iron", "shade")
        boxes(("fine " if fine else "parking ") + name, parts, materials[name])


def right_side(boxes, add_mesh, plant, trees, palms, bushes, materials, lamp, place, car):
    """The drive along Block F's right side, as seen from its roof and from the ground."""
    choose = random.Random(15)
    groups = {}

    def bar(material, a, b, thick):
        """A straight pipe between two points, each x, height, y."""
        (x1, h1, y1), (x2, h2, y2) = a, b
        long = (x2 - x1, h2 - h1, -(y2 - y1))
        run = math.sqrt(sum(v * v for v in long))
        side = (-long[2], 0, long[0]) if abs(long[1]) < run * 0.99 else (1, 0, 0)
        size = math.sqrt(sum(v * v for v in side))
        side = [v / size for v in side]
        w = [v / run for v in long]
        up = [side[1] * w[2] - side[2] * w[1], side[2] * w[0] - side[0] * w[2], side[0] * w[1] - side[1] * w[0]]
        m = [*long, 0, *(v * thick for v in up), 0, *(v * thick for v in side), 0, (x1 + x2) / 2, (h1 + h2) / 2, -(y1 + y2) / 2, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffffff"})

    def box(material, x, up, y, w, h, d):
        groups.setdefault(material, []).append({"m": [w, 0, 0, 0, 0, h, 0, 0, 0, 0, d, 0, x, up, -y, 1], "c": "ffffff"})

    add_mesh("side drive", [(x, y, 0.32) for x, y in DRIVE], [tuple(range(len(DRIVE)))], materials["paving"])
    add_mesh("play yard", [(x, y, 0.34) for x, y in PLAY], [(3, 2, 1, 0)], materials["concrete"])

    # Boundary wall, kerb and the thick planting along it.
    for x1, x2, y in ((-10, 32, -25.6), (-32.4, -10, -34.0)):
        box("wall", (x1 + x2) / 2, 1.2, y, x2 - x1, 1.9, 0.2)
        box("coping", (x1 + x2) / 2, 2.2, y, x2 - x1 + 0.2, 0.14, 0.36)
        for i in range(int((x2 - x1) / 3) + 1):
            box("coping", x1 + i * 3, 1.2, y, 0.34, 2.0, 0.34)
    box("wall", 32, 1.2, -23.5, 0.2, 1.9, 4.4)
    box("coping", 32, 2.2, -23.5, 0.36, 0.14, 4.6)
    box("coping", 11, 0.42, -24.1, 42, 0.24, 0.24)
    for i in range(14):
        x = -8 + i * 3.0
        if not 7 < x < 13:
            plant((trees[i % 4] if i % 3 else palms[i % 2]), x, 0.2, 25.0 + choose.uniform(-0.2, 0.2), choose.uniform(0.72, 0.95))
        plant(bushes[i % 3], x + 1.4, 0.2, 24.8, choose.uniform(1.2, 1.9))
    for i in range(6):
        plant(palms[i % 2], 25.5 + i * 1.1, 0.2, 24.6 - (i % 2) * 0.7, choose.uniform(0.75, 0.95))

    # The green generator on its plinth, with a lagged exhaust.
    box("concrete", 10, 0.5, -23.2, 5.4, 0.45, 2.3)
    box("teal", 10, 1.75, -23.2, 4.4, 2.1, 1.6)
    box("shade", 10, 0.8, -23.2, 4.5, 0.2, 1.7)
    for x in (8.7, 9.8, 10.9):
        box("shade", x, 1.8, -22.38, 0.04, 1.8, 0.03)
    box("pale", 8.9, 2.1, -22.38, 0.8, 0.25, 0.03)
    bar("pale", (9.0, 3.1, -23.2), (10.0, 3.1, -23.2), 0.42)
    bar("rust", (10.0, 3.1, -23.2), (11.3, 3.6, -23.2), 0.16)

    # Outdoor gym in bright green: a wheel on a post, a rower and a cross trainer.
    middle = (5.2, 1.9, -22.4)
    box("iron", 5.2, 1.1, -22.4, 0.14, 1.7, 0.14)
    for radius in (0.62, 0.38):
        points = [(5.2 + math.cos(a) * radius, 1.95 + math.sin(a) * radius, -22.25) for a in (math.tau * i / 14 for i in range(15))]
        for a, b in zip(points, points[1:]):
            bar("lime", a, b, 0.05)
    for i in range(3):
        a = math.pi * i / 3
        bar("lime", (5.2 - math.cos(a) * 0.62, 1.95 - math.sin(a) * 0.62, -22.25), (5.2 + math.cos(a) * 0.62, 1.95 + math.sin(a) * 0.62, -22.25), 0.05)
    for x in (2.2, -1.2):
        box("iron", x, 0.42, -22.5, 1.5, 0.12, 0.3)
        box("iron", x, 0.95, -22.5, 0.9, 0.08, 0.35)
        for y in (-22.75, -22.25):
            bar("lime", (x - 0.5, 0.45, y), (x - 0.2, 0.95, y), 0.07)
            bar("lime", (x + 0.3, 0.45, y), (x + 0.65, 1.55, y), 0.07)
            bar("lime", (x + 0.65, 1.55, y), (x + 0.4, 1.65, y), 0.06)
    box("iron", -4.4, 1.0, -22.5, 0.16, 1.5, 0.16)
    for y in (-22.8, -22.2):
        bar("lime", (-4.7, 0.6, y), (-4.6, 1.9, y), 0.07)
        bar("lime", (-4.6, 1.9, y), (-4.3, 2.2, y), 0.06)

    # The plant room: two wide barred doorways on the drive, a balustrade round the roof with cables
    # and pumps behind it, and a red mesh railing with a warning board facing the playground.
    west, east, back, front = -16.2, -8.8, -30.2, -24.3
    middle, depth = (west + east) / 2, front - back
    box("render", middle, 1.9, back + 2.2, east - west, 3.2, 4.4)
    box("render", middle, 3.2, front - 0.75, east - west, 0.7, 1.5)
    for x, w in ((west + 0.3, 0.6), (middle, 0.7), (east - 0.3, 0.6)):
        box("render", x, 1.6, front - 0.75, w, 2.6, 1.5)
    for x in (middle - 1.75, middle + 1.75):
        box("room", x, 1.6, front - 1.42, 2.8, 2.5, 0.04)
        for k in (-0.95, -0.3, 0.35):  # Blue water tanks.
            points = [(x + k + math.cos(a) * r, front - 1.05 + math.sin(a) * r, up) for r, up in ((0.3, 0.45), (0.3, 1.75), (0.2, 1.95)) for a in (math.tau * i / 16 for i in range(16))]
            add_mesh("side tank", points, [(q * 16 + i, q * 16 + (i + 1) % 16, q * 16 + 16 + (i + 1) % 16, q * 16 + 16 + i) for q in range(2) for i in range(16)] + [tuple(range(32, 48))], materials["tank"])
        bar("pale", (x + 1.0, 0.5, front - 1.1), (x + 1.0, 2.5, front - 1.1), 0.09)
        for i in range(12):
            box("iron", x, 0.55 + i * 0.2, front - 0.08, 2.75, 0.03, 0.03)
        for i in range(5):
            box("iron", x - 1.32 + i * 0.66, 1.6, front - 0.08, 0.07, 2.5, 0.07)
        lamp("POINT", place(x, 2.4, -(front + 0.5)), 45, (0.85, 0.93, 1.0), shadow_soft_size=0.3)
    box("roof", middle, 3.56, (back + front) / 2, east - west - 0.1, 0.06, depth - 0.1)
    for level, tall in ((3.7, 0.3), (4.4, 0.16)):
        for y in (back, front):
            box("render", middle, level, y, east - west + 0.1, tall, 0.26)
        for x in (west, east):
            box("render", x, level, (back + front) / 2, 0.26, tall, depth)
    for y in (back, front):
        for i in range(31):
            wide = i % 10 == 0
            box("render" if wide else "baluster", west + (east - west) * i / 30, 4.08, y, 0.5 if wide else 0.1, 0.56, 0.24 if wide else 0.1)
    for x in (west, east):
        for i in range(25):
            box("render" if i % 12 == 0 else "baluster", x, 4.08, back + depth * i / 24, 0.24 if i % 12 == 0 else 0.1, 0.56, 0.5 if i % 12 == 0 else 0.1)
    for x, y in ((middle - 0.8, -26.4), (middle + 1.0, -28.2)):
        box("iron", x, 3.95, y, 1.2, 0.7, 0.6)
        box("steel", x + 0.9, 3.85, y, 0.5, 0.45, 0.45)
    for loop in range(3):
        points = [(west + 1.4 + loop * 0.5 + math.cos(a) * 0.7, 4.2 + math.sin(a) * 0.65, front - 1.0 - loop * 0.2) for a in (math.pi * i / 8 for i in range(9))]
        for a, b in zip(points, points[1:]):
            bar("iron", a, b, 0.07)
    for i in range(5):
        y = back + 0.1 + i * (depth - 0.2) / 4
        bar("rail", (west - 0.05, 4.4, y), (west - 0.05, 5.75, y), 0.09)
    for up in (4.6, 5.7):
        bar("rail", (west - 0.05, up, back + 0.1), (west - 0.05, up, front - 0.1), 0.07)
    for i in range(24):
        bar("rail", (west - 0.05, 4.6, back + 0.2 + i * 0.24), (west - 0.05, 5.7, back + 0.2 + i * 0.24), 0.02)
    box("pale", west - 0.12, 5.15, back + depth * 0.62, 0.04, 1.0, 1.35)
    for i, w in enumerate((0.7, 1.0, 0, 1.1, 1.1, 1.0)):
        if w:
            box("red", west - 0.15, 5.5 - i * 0.14, back + depth * 0.62, 0.02, 0.07, w)

    # The black steel frame against its wall, on a stone base, with the cables running up behind.
    box("granite", west - 1.3, 0.5, -27.4, 2.6, 0.4, 4.6)
    for x in (west - 2.3, west - 0.5):
        for y in (-29.3, -25.5):
            for side in (-0.2, 0.2):
                bar("iron", (x, 0.7, y + side), (x, 3.7, y + side), 0.08)
            for i in range(10):
                bar("iron", (x, 0.95 + i * 0.29, y - 0.2), (x, 0.95 + i * 0.29, y + 0.2), 0.04)
    for x, up in ((west - 2.3, 3.7), (west - 2.3, 3.4), (west - 0.3, 4.1)):
        bar("iron", (x, up, -29.6), (x, up, -25.2), 0.08)
    for i in range(16):
        y = -29.5 + i * 0.285
        bar("iron", (west - 2.3, 3.7, y), (west - 0.3, 4.1, y), 0.05)
    for i in range(9):
        bar("iron", (west - 0.06, 0.7, -27.9 + i * 0.12), (west - 0.06, 4.0, -27.9 + i * 0.12), 0.08)

    # The playground's wall: cream panels, red pierced blocks on top and framed panels of dark stone.
    far, side = -32.2, -33.8
    for i in range(7):
        x = far + 1.3 + i * 2.35
        stone = i % 3 == 1
        box("fence", x - 1.17, 1.5, side + 0.02, 0.34, 2.6, 0.34)
        if stone:
            box("fence", x, 2.75, side, 2.3, 0.3, 0.36)
            box("ribbed", x, 1.45, side + 0.08, 1.7, 2.3, 0.2)
        else:
            for k in range(11):
                box("lattice", x - 1.0 + k * 0.2, 2.45, side, 0.07, 0.7, 0.14)
            for k in range(4):
                box("lattice", x, 2.14 + k * 0.21, side, 2.05, 0.06, 0.12)
        plant(bushes[i % 3], x, 0.3, -side - 0.5, choose.uniform(0.35, 0.55))
    # The wall on the far side, lit by small lamps between the trees.
    box("wall", far, 1.2, -23.6, 0.2, 2.0, 20.4)
    box("coping", far, 2.27, -23.6, 0.34, 0.16, 20.6)
    for k in range(50):
        box("lattice", far, 2.65, side + 0.2 + k * 0.2, 0.12, 0.6, 0.07)
    for up in (2.45, 2.7, 2.93):
        box("lattice", far, up, side + 5.1, 0.12, 0.05, 10)
    for i in range(6):
        y = -31.6 + i * 3.4
        box("coping", far + 0.02, 1.25, y - 1.7, 0.32, 2.1, 0.34)
        box("iron", far + 0.16, 1.95, y, 0.12, 0.16, 0.14)
        lamp("SPOT", place(far + 0.3, 1.9, -y), 60, (1, 0.8, 0.52), spot_size=2.2, spot_blend=0.6, shadow_soft_size=0.05)
    box("bench", -30.2, 0.42, -18.2, 0.22, 0.24, 9.4)
    for i in range(6):
        y = 13.8 + i * 1.75
        plant(trees[i % 4] if i % 3 else palms[0], far + 1.0, 0.25, y, choose.uniform(0.95, 1.2) if i % 3 else 1.5)
        plant(bushes[i % 3], far + 1.3, 0.25, y + 0.9, choose.uniform(0.8, 1.2))

    # Sitting area: dark granite planters with stone seats, between the drive and the playground.
    box("granite", -24.0, 0.42, -23.5, 15.4, 0.26, 0.3)
    for x, y, w, d in ((-30.2, -23.6, 2.0, 1.6), (-26.4, -23.6, 1.4, 1.4), (-28.3, -24.3, 5.2, 0.7), (-31.2, -28.6, 0.9, 5.6), (-17.3, -24.0, 1.9, 1.6), (-16.0, -23.7, 2.0, 0.9), (-17.4, -32.8, 2.4, 1.2)):
        box("granite", x, 0.68, y, w, 0.75, d)
        for k in range(max(1, round(max(w, d) / 1.3))):
            along = (k + 0.5) / max(1, round(max(w, d) / 1.3)) - 0.5
            plant(bushes[k % 3], x + (along * w if w > d else 0), 0.95, -(y + (along * d if d >= w else 0)), choose.uniform(0.45, 0.75))
    box("bench", -28.2, 0.78, -23.6, 2.4, 0.12, 0.7)
    box("bench", -30.5, 0.78, -28.6, 0.6, 0.12, 5.0)

    # The slide tower: purple posts, orange roof, yellow rails, a cream arch, stairs and two slides.
    cx, cy = -23.6, -29.2
    for x in (cx - 0.7, cx + 0.7):
        for y in (cy - 0.7, cy + 0.7):
            bar("purple", (x, 0.3, y), (x, 3.5, y), 0.13)
    box("shade", cx, 1.65, cy, 1.5, 0.1, 1.5)
    box("shade", cx - 1.45, 1.65, cy, 1.4, 0.1, 1.4)
    for y in (cy - 0.65, cy + 0.65):
        bar("purple", (cx - 2.1, 0.3, y), (cx - 2.1, 1.7, y), 0.12)
        for up in (2.05, 2.45):
            bar("yellow", (cx - 2.1, up, y), (cx - 0.7, up, y), 0.05)
        for k in range(6):
            bar("yellow", (cx - 2.1 + k * 0.28, 1.7, y), (cx - 2.1 + k * 0.28, 2.45, y), 0.04)
    roof = [(cx + a, cy + b, up) for r, up in ((1.05, 3.4), (0.62, 3.95), (0.12, 4.3)) for a, b in ((-r, -r), (r, -r), (r, r), (-r, r))]
    add_mesh("play roof", roof, [(r * 4 + i, r * 4 + (i + 1) % 4, r * 4 + 4 + (i + 1) % 4, r * 4 + 4 + i) for r in range(2) for i in range(4)] + [(8, 9, 10, 11), (3, 2, 1, 0)], materials["orange"])
    for y in (cy - 0.5, cy + 0.5):
        box("pale", cx + 0.7, 2.2, y, 0.1, 1.0, 0.3)
    box("pale", cx + 0.7, 2.8, cy, 0.1, 0.3, 1.3)
    run = [(cx + 0.75 + k * 0.29, 1.72 - k * 0.135 + 0.07 * math.sin(k * 1.9)) for k in range(10)]
    for (x1, h1), (x2, h2) in zip(run, run[1:]):  # The wavy red slide.
        for k in range(5):
            bar("red", (x1, h1, cy - 0.32 + k * 0.16), (x2, h2, cy - 0.32 + k * 0.16), 0.17)
        for edge in (-0.42, 0.42):
            bar("red", (x1, h1 + 0.14, cy + edge), (x2, h2 + 0.14, cy + edge), 0.12)
    last = None
    for i in range(25):  # The curly green slide, round its own post.
        a = math.pi * 1.7 * i / 24
        inner, outer = [(cx - 1.45 + r * math.sin(a), 1.7 - i * 0.052, cy + 0.75 + 0.85 - r * math.cos(a)) for r in (0.5, 1.15)]
        ring = [tuple(p + (q - p) * k / 4 for p, q in zip(inner, outer)) for k in range(5)]
        if last:
            for k, (a_, b_) in enumerate(zip(last, ring)):
                lift = 0.16 if k in (0, 4) else 0
                bar("lime", (a_[0], a_[1] + lift, a_[2]), (b_[0], b_[1] + lift, b_[2]), 0.19)
        last = ring
    bar("lime", (cx - 1.45, 0.3, cy + 1.6), (cx - 1.45, 1.9, cy + 1.6), 0.16)
    for y in (cy - 0.8, cy - 1.5):  # Black stairs with rails.
        bar("iron", (cx + 0.6, 1.65, y), (cx - 1.4, 0.35, y), 0.1)
        for up in (0.5, 0.85):
            bar("iron", (cx + 0.6, 1.65 + up, y), (cx - 1.4, 0.35 + up, y), 0.05)
    for k in range(7):
        box("iron", cx + 0.5 - k * 0.3, 1.55 - k * 0.195, cy - 1.15, 0.28, 0.05, 0.7)

    # Swings on bowed green legs, a roundabout, a long purple seesaw and a rubber mat.
    for y, lean in ((-31.6, -1), (-27.6, 1)):
        for way in (-1, 1):
            leg = [(-28.2 + way * 1.0 * (1 - t) ** 0.6 if t < 1 else -28.2, 0.3 + 2.4 * t, y) for t in (0, 0.25, 0.5, 0.75, 1)]
            for a, b in zip(leg, leg[1:]):
                bar("lime", a, b, 0.09)
    bar("yellow", (-28.2, 2.7, -31.6), (-28.2, 2.7, -27.6), 0.1)
    for y in (-30.5, -28.7):
        for edge in (-0.22, 0.22):
            bar("iron", (-28.2, 2.7, y + edge), (-28.2, 0.85, y + edge), 0.03)
        box("shade", -28.2, 0.83, y, 0.25, 0.06, 0.5)
    rx, ry = -20.4, -26.2
    disc = [(rx + math.cos(a) * 1.0, ry + math.sin(a) * 1.0, up) for up in (0.42, 0.52) for a in (math.tau * i / 24 for i in range(24))]
    add_mesh("roundabout", disc, [tuple(range(24, 48))] + [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)], materials["shade"])
    bar("yellow", (rx, 0.5, ry), (rx, 1.45, ry), 0.12)
    for i in range(4):
        c, s = math.cos(math.pi * i / 2 + 0.4), math.sin(math.pi * i / 2 + 0.4)
        bar("yellow", (rx, 1.4, ry), (rx + c * 0.9, 1.4, ry + s * 0.9), 0.06)
        bar("yellow", (rx, 1.15, ry), (rx + c * 0.9, 1.15, ry + s * 0.9), 0.05)
        bar("yellow", (rx + c * 0.9, 0.5, ry + s * 0.9), (rx + c * 0.9, 1.4, ry + s * 0.9), 0.06)
        bar("orange", (rx + c * 0.15, 0.9, ry + s * 0.15), (rx + c * 0.88, 0.9, ry + s * 0.88), 0.16)
    bar("purple", (-21.9, 0.95, -32.4), (-18.9, 0.8, -31.9), 0.16)
    box("shade", -20.4, 0.6, -32.15, 0.5, 0.55, 0.3)
    for t in (0.04, 0.2, 0.8, 0.96):
        x, up, y = -21.9 + 3 * t, 0.95 - 0.15 * t, -32.4 + 0.5 * t
        box("orange", x, up + 0.13, y, 0.42, 0.06, 0.32)
        inward = 0.25 if t < 0.5 else -0.25
        for edge in (-0.13, 0.13):
            bar("purple", (x + inward, up, y + edge), (x + inward, up + 0.42, y + edge), 0.05)
        bar("purple", (x + inward, up + 0.42, y - 0.13), (x + inward, up + 0.42, y + 0.13), 0.05)
    box("shade", cx + 3.4, 0.36, cy + 1.2, 1.7, 0.03, 1.2)

    # Hump across the drive, drain grilles, and cars along the far edge.
    for i in range(20):
        box("yellow" if i % 2 else "iron", -21.4, 0.38, -13.2 - i * 0.5, 0.42, 0.1, 0.48)
    for x, y in ((22.4, -20.4), (4.0, -14.6), (-10.0, -18.0), (-24.0, -15.0)):
        for i in range(7):
            box("iron", x, 0.345, y + i * 0.13, 1.1, 0.03, 0.06)
    for x, y, tone in ((20.6, -22.4, "7e1f22"), (14.8, -20.6, "e9ebee"), (-1.6, -20.6, "b9bec4"), (-8.8, -22.2, "d9d6c9"), (-14.6, -21.2, "e9ebee"), (3.0, -20.9, "8d9299"), (-10.4, -15.6 - 5.4 + 5.0, "20252c"), (7.4, -15.9, "1d2025")):
        car(x, y, math.pi * choose.choice((0, 1)) + choose.uniform(-0.05, 0.05), tone)
    for x, y, w, d in ((-9.4, -17.6, 1.5, 1.1), (-7.8, -17.6, 1.5, 1.1), (-9.4, -19.2, 1.9, 1.0), (-18.0, -18.4, 1.2, 0.9), (-26.0, -20.0, 1.2, 0.8)):
        box("shade", x, 0.335, y, w, 0.03, d)
    # The round mirror that shows drivers what is coming up the ramp.
    bar("iron", (33.0, 0.3, 9.6 - NEARER), (33.0, 2.2, 9.6 - NEARER), 0.07)
    for radius, material, out in ((0.46, "red", 0.0), (0.38, "mirror", 0.04)):
        add_mesh("mirror", [tuple(place(33.0 - out, 2.3 + math.sin(a) * radius, -(9.6 - NEARER + math.cos(a) * radius))) for a in (math.tau * i / 20 for i in range(20))],
                 [tuple(range(20))], materials[material])
    for x in (11.5, 0.5):
        lamp("POINT", place(x, 4.6, 24.0), 260, (1, 0.8, 0.55), shadow_soft_size=0.2)

    small = ("purple", "rail", "baluster", "orange", "lattice", "lime", "iron", "pale", "rust", "yellow", "steel", "window", "shade", "blue", "red")
    for name, parts in groups.items():
        boxes(("fine side " if name in small else "side ") + name, parts, materials[name])
