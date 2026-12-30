"""The roads round the site, the lake and the three gates.

The centre lines come from OpenStreetMap (roads.json). Near the site they are moved a few metres to meet
the site plan the blocks are traced from; the lake wall, its curve by Blocks B and C and gate 2 follow the plan. Points are x, y on the ground, in metres.
"""
import json
import math
import os
import random

from gate3 import ANGLE, TURNED, by_side, ground, places, true

MAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "roads.json"), encoding="utf8"))
MAIN_WIDE, LANE_WIDE, DRIVE_WIDE = 9.0, 4.4, 5.0


def smooth(points, times=2):
    """Rounds the corners off a line and keeps its two ends."""
    for _ in range(times):
        cut = [points[0]]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            cut += [(x1 * 0.75 + x2 * 0.25, y1 * 0.75 + y2 * 0.25), (x1 * 0.25 + x2 * 0.75, y1 * 0.25 + y2 * 0.75)]
        points = cut + [points[-1]]
    return [tuple(p) for p in points]


# How far the roads by gate 1 are moved, with Block A's end on the plan; the shift fades out along the way.
MOVED = (3.1, -5.6)  # From the satellite picture.


def moved(x, y, whole=False):
    """Where a spot of the map belongs beside the plan. whole: moved all the way, as everything at gate 1 is."""
    if whole:  # Gate 1 goes along with Block A.
        return places(x + 5.39, y + 8.82)[0]
    t = 1 - max(0.0, min(1.0, (math.hypot(x + 111.8, y + 67.7) - 95) / 150))
    t = t * t * (3 - 2 * t)
    return x + MOVED[0] * t, y + MOVED[1] * t


def rounded(ring):
    """A closed outline with its corners cut."""
    out = []
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        out += [(x1 * 0.75 + x2 * 0.25, y1 * 0.75 + y2 * 0.25), (x1 * 0.25 + x2 * 0.75, y1 * 0.25 + y2 * 0.75)]
    return out


MAIN = smooth([moved(*p) for p in MAP["main"]], 1)
# Gate 1 stands about 8 m before Block A, and the drive keeps 3.4 m from the block's face (photos of 27 December).
GATE_1, WAY_1 = moved(-111.8, -67.7, True), math.atan2(41.3, 24.5) + TURNED
# The tall wall between the drive and the lake, as plan pixels from Block A's far end to gate 2: the user's own line on the
# plan, checked against the photos beside Block B, and the user's word that the way is at least 5 m wide from the planter to the block.
WALL_LINE = ((286, 237), (318, 240), (352, 231.5), (395, 211), (421, 196.5), (432, 179), (433.5, 160), (430, 130), (427, 84))


def beside_wall(far):
    """The wall's line moved `far` metres towards the blocks."""
    line = [ground(*p) for p in WALL_LINE]
    out = []
    for i, (x, y) in enumerate(line):
        (x1, y1), (x2, y2) = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        long = math.hypot(x2 - x1, y2 - y1)
        out.append((x + (y2 - y1) / long * far, y - (x2 - x1) / long * far))
    return out


# The drive's edge stays under the planter; on the other side it runs in under the blocks, below their floor.
DRIVE = smooth([GATE_1, moved(-107.7, -60.8, True), *beside_wall(DRIVE_WIDE / 2 + 0.25)], 2)
RISE = 0.95  # Gate 1 and Pragati Path before it stand this much above the parking: from the gate Block A's ledge is at eye level.
_turn = (-113.1, 3.7)  # Where the lane to gate 2 leaves the one to gate 3, north of the lake.
_lanes = [[moved(*p) for p in line] for line in MAP["lanes"]]
_lanes[0] = [_turn, *_lanes[0][1:]]
_lanes[30] = [_turn, ground(439, 68)]
_lanes[31] = [_turn, (-112.5, 17.7), (-108.2, 49.9), (-103.5, 82.0), (-98, 100), tuple(MAP["lanes"][31][-1])]  # Straight, as the satellite picture shows it.
LANES = [smooth(line) for line in _lanes]
# Gate 2 stands between the end of the lake wall and the corner of the lane wall, as on the plan.
GATE_2 = ground(442, 80)
WAY_2 = math.atan2(*(b - a for a, b in list(zip(ground(438, 40), GATE_2))[::-1]))
GATE_3 = true(-78.9, 59.8)
# From gate 2 between Blocks B and C to the paving in front of Block F.
CROSS = [ground(447, 176), ground(464, 218), by_side(-17.5, 14.0), by_side(-14.0, 6.0)]
EVERY = [(MAIN, MAIN_WIDE + 3), (DRIVE, DRIVE_WIDE), *((line, LANE_WIDE) for line in LANES)]


def widen(points, distance):
    """A closed outline, moved outwards."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    side = 1 if area > 0 else -1
    out = []
    for before, at, after in zip(points[-1:] + points[:-1], points, points[1:] + points[:1]):
        dx, dy = after[0] - before[0], after[1] - before[1]
        length = math.hypot(dx, dy)
        out.append((at[0] + dy / length * distance * side, at[1] - dx / length * distance * side))
    return out


# The lake: beside the blocks from the plan, the far side from the map. Clockwise, without an inward corner.
LAKE = rounded([(-150.1, 0.3), *(ground(*p) for p in ((381, 0), (412, 185), (386, 210), (333, 222), (247, 230), (143, 234))),
                ground(100, 212), (-134.3, -61.5), (-143.6, -55.8), (-150.0, -51.5), (-154.6, -47.0), (-158.0, -41.9), (-159.1, -30.2), (-160.0, -6.0), (-155.2, -2.4)])
BANK = widen(LAKE, 3.0)
LAKE_MIDDLE = sum(p[0] for p in LAKE) / len(LAKE), sum(p[1] for p in LAKE) / len(LAKE)

DRIVE_WALL = smooth([moved(-113.8, -64.7, True), *(ground(*p) for p in WALL_LINE)], 2)
_blocks = [ground(*p) for p in ((445, 122), (495, 270), (473.5, 279.5), (448, 217), (365, 258), (301, 273), (290, 262), (104, 292))]
# Kept free of houses and wild trees: the way in at gate 1 and Block A's front, and the way in at gate 3.
CLEAR = ([moved(*p, True) for p in ((-124, -66), (-112, -92), (-70, -104), (-58, -68), (-80, -58), (-99, -48), (-112, -56))], [true(*p) for p in ((-94, 50), (-86, 72), (-74, 66), (-70, 54), (-80, 44))],
         [(-90, -55), (-92, -92), (-112, -86), (-122, -62), (-104, -60)])  # The last: between the lake and gate 1.
# Paved from the blocks to the planter under the tall wall, and before gate 1. No trees here.
PAVED = [[*DRIVE_WALL, ground(466, 80), *_blocks, moved(-102.4, -72.6, True), moved(-117.4, -64.0, True)],
         [moved(*p, True) for p in ((-119, -64), (-101, -73), (-86, -84), (-82, -92), (-116, -78))],
         [*DRIVE_WALL, *(ground(*p) for p in ((412, 90), (416, 180), (388, 214), (335, 226), (247, 234), (143, 238))), (-97.5, -61.5), (-102.6, -67.3), (-101.5, -74.6)]]  # Behind the wall: slim trees only.


def near(x, y, margin):
    """Whether a spot is on a road or closer than `margin` to its edge."""
    for line, wide in EVERY:
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            dx, dy = x2 - x1, y2 - y1
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1)))
            if math.hypot(x - x1 - t * dx, y - y1 - t * dy) < wide / 2 + margin:
                return True
    return False


def by_gate(x, y):
    """How far a spot lies to the right of gate 1's middle, and how far inside it."""
    dx, dy, c, s = x - GATE_1[0], y - GATE_1[1], math.cos(WAY_1), math.sin(WAY_1)
    return dx * s - dy * c, dx * c + dy * s


def downhill(x, y):
    """How much higher than the site the ground is on the way in from gate 1: it runs down past Block A's first bay."""
    right, inside = by_gate(x, y)
    end = 10.0 - 2.0 * max(0.0, min(1.0, (right - 1) / 2.4)) - 0.09 * max(0.0, right - 3.4)
    return RISE * (1 - max(0.0, min(1.0, (inside - 1.2) / (end - 1.2))))


ON_ROAD = moved(-111.4, -82.4)  # A point on Pragati Path's middle line, before gate 1.
ROAD_TOP = min(MAIN, key=lambda p: math.hypot(p[0] - GATE_1[0] + 13 * math.cos(WAY_1), p[1] - GATE_1[1] + 13 * math.sin(WAY_1)))


def raised(x, y):
    """How much higher Pragati Path lies near gate 1; it falls away gently along the road, and beyond its edges."""
    most = 0.0
    fall = 1 - math.hypot(x - ROAD_TOP[0], y - ROAD_TOP[1]) / 78
    if fall > 0:
        off = 1e9
        for (x1, y1), (x2, y2) in zip(MAIN, MAIN[1:]):
            dx, dy = x2 - x1, y2 - y1
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1)))
            off = min(off, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
        most = RISE * min(1, fall * 1.25) ** 2 * (3 - 2 * min(1, fall * 1.25)) * max(0, min(1, (14 - off) / 6.5))
    return most


def finely(points, step=2.0):
    """The same line with a point every couple of metres."""
    out = [points[0]]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        n = max(1, math.ceil(math.hypot(x2 - x1, y2 - y1) / step))
        out += [(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(1, n + 1)]
    return out


def frontages():
    """Places for houses in a row on both sides of the roads: x, y and heading."""
    for line, out in ((MAIN, 15), *((lane, 10.5) for lane in LANES)):
        for x, y, turn in along(line, 14.5, 8):
            for side in (-1, 1):
                yield x - math.sin(turn) * out * side, y + math.cos(turn) * out * side, turn


def along(points, step, start=0.0):
    """Evenly spaced x, y and heading on a line."""
    left = start
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        length = math.hypot(x2 - x1, y2 - y1)
        while left < length:
            t = left / length
            yield x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, math.atan2(y2 - y1, x2 - x1)
            left += step
        left -= length


def build(boxes, add_mesh, plant, trees, palms, bushes, materials, lamp, parked, words, place):
    choose = random.Random(17)
    groups = {}

    def strip(name, points, wide, height, material, shift=0.0, lift=raised):
        """A band along a line; `shift` moves it to the left of the way the line runs."""
        sides = []
        if lift is downhill or any(math.hypot(x - ROAD_TOP[0], y - ROAD_TOP[1]) < 100 for x, y in points):
            points = finely(points, 1.0 if lift is downhill else 2.5)
        for i, (x, y) in enumerate(points):
            (x1, y1), (x2, y2) = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            length = math.hypot(x2 - x1, y2 - y1)
            nx, ny = -(y2 - y1) / length, (x2 - x1) / length
            sides += [(px, py, height + lift(px, py)) for px, py in ((x + nx * (shift + r), y + ny * (shift + r)) for r in (-wide / 2, wide / 2))]
        add_mesh("road " + name, sides, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1] for i in range(len(points) - 1)], materials[material])

    def edge(points, wide, height):
        """Paving stands above the ground, so it needs sides too."""
        for side in (-1, 1):
            strip("paving edge", points, 0.1, height - 0.005, "kerb", side * wide / 2)
            line = list(zip(points, points[1:]))
            for (x1, y1), (x2, y2) in line:
                turn, length = math.atan2(y2 - y1, x2 - x1), math.hypot(x2 - x1, y2 - y1)
                box("kerb", (x1 + x2) / 2 - math.sin(turn) * side * wide / 2, (y1 + y2) / 2 + math.cos(turn) * side * wide / 2, height / 2 - 0.01, length + 0.1, height - 0.01, 0.12, turn)

    def box(material, x, y, up, long, tall, deep, turn=0.0, tint="ffffff"):
        """A block centred on x, y; `turn` is the heading of its long side."""
        c, s = math.cos(turn), math.sin(turn)
        m = [c * long, 0, -s * long, 0, 0, tall, 0, 0, -s * deep, 0, -c * deep, 0, x, up, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": tint})

    def cage(x, y, turn):
        """The black guard round a young tree."""
        for a in (-0.42, 0.42):
            for b in (-0.42, 0.42):
                box("iron", x + math.cos(turn) * a - math.sin(turn) * b, y + math.sin(turn) * a + math.cos(turn) * b, 0.95, 0.05, 1.5, 0.05, turn)
            for up in (0.35, 0.95, 1.65):
                box("iron", x - math.sin(turn) * a, y + math.cos(turn) * a, up, 0.88, 0.04, 0.03, turn)
                box("iron", x + math.cos(turn) * a, y + math.sin(turn) * a, up, 0.03, 0.04, 0.88, turn)
            for k in range(7):
                d = -0.36 + k * 0.12
                box("iron", x + math.cos(turn) * d - math.sin(turn) * a, y + math.sin(turn) * d + math.cos(turn) * a, 1.0, 0.012, 1.3, 0.012, turn)
                box("iron", x + math.cos(turn) * a - math.sin(turn) * d, y + math.sin(turn) * a + math.cos(turn) * d, 1.0, 0.012, 1.3, 0.012, turn)

    # Roads: dusty edges first, then the surface, then the painted lines.
    here = [p for p in finely(MAIN, 2.5) if math.hypot(p[0] - ROAD_TOP[0], p[1] - ROAD_TOP[1]) < 82]
    for side in (-1, 1):  # Grass banks beside the raised part of the road.
        strip("bank", here, 8.0, 0.02, "grass", side * 10.2)
    strip("verge", MAIN, MAIN_WIDE + 4, 0.09, "dirt")
    for i, line in enumerate(LANES):
        strip("lane verge", line, LANE_WIDE + 1.6, 0.07 + i * 0.0006, "dirt")
        strip("lane", line, LANE_WIDE, 0.11 + i * 0.0006, "street")
    strip("main", MAIN, MAIN_WIDE, 0.16, "asphalt")
    for side in (-1, 1):
        strip("edge line", MAIN, 0.12, 0.17, "line", side * (MAIN_WIDE / 2 - 0.35))
    for x, y, turn in along(MAIN, 7.5):
        if math.hypot(x, y) < 420:
            box("line", x, y, 0.172 + raised(x, y), 3.0, 0.012, 0.12, turn)
    strip("drive", DRIVE, DRIVE_WIDE, 0.32, "drive setts", lift=downhill)
    # The slope from gate 1, from the wall across to the shops under Block A.
    rows, across = [1.2 + k * 0.44 for k in range(21)], [-3.4, -2.6, -1.3, 0, 1.2, 2.2, 3.1, *[3.4 + k * 1.5 for k in range(17)]]
    c, s = math.cos(WAY_1), math.sin(WAY_1)
    spots = [(GATE_1[0] + s * u + c * v, GATE_1[1] - c * u + s * v) for v in rows for u in across]
    many = len(across)
    add_mesh("road slope", [(x, y, 0.318 + downhill(x, y) - (0.05 if by_gate(x, y)[0] > 3.4 else 0)) for x, y in spots],
             [(k * many + i, k * many + i + 1, (k + 1) * many + i + 1, (k + 1) * many + i) for k in range(len(rows) - 1) for i in range(many - 1)], materials["drive setts"])
    strip("cross", CROSS, 3.6, 0.325, "paving")
    # Paved from the blocks right up to the planter under the tall wall.
    def sheet(name, outline, height, material):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
        add_mesh(name, [(x, y, height) for x, y in (outline if area > 0 else outline[::-1])], [tuple(range(len(outline)))], materials[material])

    sheet("road drive side", PAVED[0], 0.312, "drive setts")
    sheet("road promenade", PAVED[2], 0.19, "promenade")

    # The lake, from the user's photos of 28 December: a brown paved walk, red steps with cream edges down to a muddy
    # shore, and still, dark green water.
    def band(name, outer, inner, high, low, material):
        ring = [(*p, high) for p in outer] + [(*p, low) for p in inner]
        n = len(outer)
        add_mesh("lake " + name, ring, [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)], materials[material])

    band("walk", BANK, LAKE, 0.2, 0.2, "promenade")
    for k in range(4):
        outer, lip, inner = widen(LAKE, -0.9 * k) if k else LAKE, widen(LAKE, -0.9 * k - 0.14), widen(LAKE, -0.9 * (k + 1))
        band("edge", outer, lip, 0.2 - 0.3 * k, 0.2 - 0.3 * k, "riser")
        band("tread", lip, inner, 0.2 - 0.3 * k, 0.2 - 0.3 * k, "tread")
        band("riser", inner, widen(LAKE, -0.9 * (k + 1) - 0.01), 0.2 - 0.3 * k, -0.1 - 0.3 * k, "riser")
    band("shore", widen(LAKE, -3.6), widen(LAKE, -7.0), -1.0, -1.45, "mud")
    sheet("lake water", widen(LAKE, -4.6), -1.2, "water")
    ring = BANK + BANK[:1]
    # The painted side of the walls towards the lake: pictures of birds, trees, boats, the sun and elephants, one after another.
    painted = 0

    def mural(x, y, turn, long, low, high, third=None):
        nonlocal painted
        (cx, cy), n, half = LAKE_MIDDLE, painted, long / 2
        painted += third in (None, 2)
        dx, dy = math.cos(turn), math.sin(turn)
        if (cx - x) * -dy + (cy - y) * dx > 0:  # Seen from the lake, the picture must not be mirrored.
            dx, dy = -dx, -dy
        ox, oy = dy * 0.115, -dx * 0.115
        wall = add_mesh("lake mural", [(x - dx * half + ox, y - dy * half + oy, low), (x + dx * half + ox, y + dy * half + oy, low), (x + dx * half + ox, y + dy * half + oy, high), (x - dx * half + ox, y - dy * half + oy, high)], [(0, 1, 2, 3)], materials["mural"])
        u, v, spots = (n * 5 % 12) % 4 / 4, (n * 5 % 12) // 4 / 3, wall.data.uv_layers.new(name="UVMap").data
        left, right = 0.002, 0.248
        if third is not None:  # One of three pieces; which end comes first depends on the side it is seen from.
            k = third if dx * math.cos(turn) + dy * math.sin(turn) > 0 else 2 - third
            left, right = 0.002 + 0.082 * k, 0.002 + 0.082 * (k + 1)
        for corner, (a, b) in enumerate(((left, 0.002), (right, 0.002), (right, 0.331), (left, 0.331))):
            spots[corner].uv = (u + a, v + b)

    # The tall wall opposite Blocks A, B and C, from the video of the drive under Block C and the photo from gate 1.
    # Built in pieces of a metre, so that it bends smoothly round the curve; a painting covers three of them.
    tall = [(x, y, turn) for x, y, turn in along(DRIVE_WALL, 1.0, 0.5)]
    smoothed = []
    for i, (x, y, _) in enumerate(tall):  # Each piece points from its neighbour before to the one after.
        (x1, y1, _), (x2, y2, _) = tall[max(i - 1, 0)], tall[min(i + 1, len(tall) - 1)]
        smoothed.append((x, y, math.atan2(y2 - y1, x2 - x1)))
    tall = smoothed
    for i, (x, y, turn) in enumerate(tall):
        away = 1 if (x - LAKE_MIDDLE[0]) * -math.sin(turn) + (y - LAKE_MIDDLE[1]) * math.cos(turn) > 0 else -1

        def out(d, along=0.0):
            return x + math.cos(turn) * along - math.sin(turn) * d * away, y + math.sin(turn) * along + math.cos(turn) * d * away

        low, third = downhill(x, y), i % 3  # The planter steps down with the drive; the wall's top stays level.
        box("panel", x, y, 1.65, 1.1, 3.0, 0.2, turn)
        mural(x, y, turn, 1.0, 0.25, 3.1, third)
        box("brown", *out(0.06), 2.35 + low * 0.35, 1.12, 0.16, 0.3, turn)
        if third == 1:
            box("brown", *out(0.06), 1.3 + low * 0.17, 0.36, 2.1 + low * 0.35, 0.3, turn)
        box("kerb", x, y, 3.17, 1.12, 0.07, 0.3, turn)
        if i > len(tall) - 62:  # Beside Blocks B and C the planter is brown and hangs out over a plain foot with a black skirting.
            box("brown", *out(0.44), 0.76 + low / 2, 1.16, 0.5, 0.64, turn)
            box("kerb", *out(0.44), 1.02 + low / 2, 1.18, 0.05, 0.7, turn)
            box("panel", *out(0.3), 0.45 + low / 2, 1.12, 0.4 + low, 0.34, turn)
            box("slate", *out(0.32), 0.36 + low, 1.12, 0.16, 0.34, turn)
        else:
            box("granite", *out(0.42), 0.6 + low / 2, 1.14, 0.8 + low, 0.6, turn)
            box("skirting", *out(0.43), 0.28 + low, 1.15, 0.2, 0.62, turn)
        for k in range(2 + (third == 1)):
            px, py = out(0.47, -0.32 + k * 0.4)
            plant(bushes[(i + k) % 3], px, 1.0 + low, -py, 0.42)
        for up in (3.35, 3.95):
            box("iron", x, y, up, 1.06, 0.05, 0.05, turn)
        for k in range(5):
            box("iron", *out(0, -0.4 + k * 0.2), 3.7, 0.025, 0.95, 0.025, turn)
        if i % 6 == 1:  # Slim ashoka trees along the walk, each in a black cage.
            slim = plant(trees[i // 3 % 4], *(lambda p: (p[0], 0.2, -p[1]))(out(-1.2)), 1.0)
            slim.scale.x, slim.scale.y, slim.scale.z = 0.34, 0.34, 1.15
            cage(*out(-1.2), turn)
        if third == 2:
            box("glow", *out(0.2, 0.5), 2.2 + low * 0.35, 0.14, 0.05, 0.1, turn)  # A small lamp under each beam.
        if i % 9 == 7:
            box("iron", *out(1.0), 0.332, 0.9, 0.012, 0.5, turn)  # Drain covers along its foot.
        if i % 21 == 10:  # Tall lamp posts behind the wall, with an arm to each side.
            px, py = out(-0.7)
            box("pole", px, py, 3.9, 0.14, 7.8, 0.14, turn)
            for side, reach, up in ((1, 2.0, 7.5), (-1, 0.9, 6.9)):
                ax, ay = out(-0.7 + side * reach / 2)
                box("pole", ax, ay, up, 0.07, 0.07, reach, turn)
                hx, hy = out(-0.7 + side * reach)
                box("pole", hx, hy, up + 0.04, 0.24, 0.1, 0.7, turn)
                box("lamp", hx, hy, up - 0.03, 0.18, 0.04, 0.5, turn)
            hx, hy = out(1.3)
            lamp("POINT", place(hx, 7.2, -hy), 1100, (1, 0.8, 0.55), shadow_soft_size=0.2)
    for x, y, turn in along(ring, 3.0):
        if min(math.hypot(x - a, y - b) for a, b in DRIVE_WALL) < 9 or near(x, y, 0.3):
            continue  # The tall wall stands here, or a lane.
        if y > 20 or (y > -5 and x > -110):  # Towards the houses: the same painted wall, lower, under a fence of spikes.
            box("panel", x, y, 1.1, 3.04, 1.9, 0.18, turn)
            box("kerb", x, y, 2.08, 3.04, 0.08, 0.26, turn)
            mural(x, y, turn, 3.0, 0.25, 2.04)
            for up in (2.25, 2.85):
                box("iron", x, y, up, 3.0, 0.05, 0.05, turn)
            for k in range(14):
                d = -1.45 + k * 0.22
                box("iron", x + math.cos(turn) * d, y + math.sin(turn) * d, 2.55, 0.025, 0.95, 0.025, turn)
            toward = math.atan2(LAKE_MIDDLE[1] - y, LAKE_MIDDLE[0] - x)
            if painted % 2 == 0:
                sx, sy = x + math.cos(toward) * 1.2, y + math.sin(toward) * 1.2
                slim = plant(trees[painted % 4], sx, 0.2, -sy, 0.9)
                slim.scale.x, slim.scale.y, slim.scale.z = 0.3, 0.3, 0.95
                cage(sx, sy, turn)
        else:
            box("post", x, y, 0.95, 0.4, 1.7, 0.4, turn)
            mx, my = x + math.cos(turn) * 1.5, y + math.sin(turn) * 1.5
            for up in (0.45, 1.05, 1.6):
                box("iron", mx, my, up, 2.7, 0.05, 0.05, turn)
            for k in range(12):
                d = 0.3 + k * 0.22
                box("iron", x + math.cos(turn) * d, y + math.sin(turn) * d, 1.0, 0.025, 1.25, 0.025, turn)

    # Electricity poles and their wires along the main road.
    poles = []
    for x, y, turn in along(MAIN, 32, 6):
        if math.hypot(x, y) < 420:
            px, py = x - math.sin(turn) * 5.6, y + math.cos(turn) * 5.6
            box("pole", px, py, 4.6 + raised(px, py), 0.26, 9.2, 0.26, turn)
            box("iron", px, py, 8.7 + raised(px, py), 0.1, 0.1, 2.0, turn)
            poles.append((px, py, turn))
    for (x1, y1, turn), (x2, y2, _) in zip(poles, poles[1:]):
        for out in (-0.9, 0, 0.9):
            a, b = (x1 - math.sin(turn) * out, y1 + math.cos(turn) * out), (x2 - math.sin(turn) * out, y2 + math.cos(turn) * out)
            box("iron", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 8.75 + (raised(x1, y1) + raised(x2, y2)) / 2, math.hypot(b[0] - a[0], b[1] - a[1]), 0.025, 0.025, math.atan2(b[1] - a[1], b[0] - a[0]))

    # Street lamps on the lakeside drive and the lane to gate 3.
    for line, step in ((LANES[-3], 26),):  # The drive has its own, behind the tall wall.
        for x, y, turn in along(line, step, 16):
            px, py = x + math.sin(turn) * 2.9, y - math.cos(turn) * 2.9
            if math.hypot(px - GATE_3[0], py - GATE_3[1]) < 12:  # Not before the gate, but beside it.
                px, py = px + math.cos(turn) * 9, py + math.sin(turn) * 9
            box("iron", px, py, 2.7, 0.12, 5.4, 0.12, turn)
            box("lamp", px, py, 5.4, 0.3, 0.12, 0.6, turn)
            lamp("POINT", place(px, 5.1, -py), 700, (1, 0.78, 0.5), shadow_soft_size=0.2)

    # A little traffic, keeping left.
    colors = ("e9ebee", "7e1f22", "24324a", "8d9299", "d9dcdf", "1d2025")
    for i, (x, y, turn) in enumerate(along(MAIN, 37, 14)):
        if math.hypot(x, y) < 330 and choose.random() < 0.6:
            side = 1 if i % 2 else -1
            parked(x - math.sin(turn) * 2.2 * side, y + math.cos(turn) * 2.2 * side, turn + (0 if side > 0 else math.pi), colors[i % 6], 0.16 + raised(x, y))

    def frame(x, y, turn):
        """Local measures at a gate: `right` across the way in, `ahead` along it. turn is the way in."""
        c, s = math.cos(turn), math.sin(turn)
        return lambda right, ahead: (x + s * right + c * ahead, y - c * right + s * ahead)

    def arch(x, y, turn, wide, tall, sliding=False):
        """The tall striped gate with a projecting top, and its two barred gates standing open, or one that slides."""
        at, across = frame(x, y, turn), turn - math.pi / 2
        for side in (-1, 1):
            box("pier", *at(side * wide / 2, 0), tall / 2, 1.3, tall, 1.5, across)
            for k in range(int(tall / 0.42)):
                box("groove", *at(side * wide / 2, 0), 0.5 + k * 0.42, 1.32, 0.025, 1.52, across)
            box("iron", *at(side * wide / 2, 0), 0.32, 1.36, 0.3, 1.56, across)
            if sliding:
                continue
            leaf = side * (wide / 2 - 0.55)
            for k in range(16):
                box("iron", *at(leaf, 0.9 + k * wide * 0.027), 1.4, 0.05, 2.3, 0.05, across)
            for up in (0.35, 1.4, 2.5):
                box("iron", *at(leaf, 0.9 + wide * 0.2), up, 0.07, 0.09, wide * 0.42, across)
        box("brown", *at(0, 0), tall + 0.45, wide + 1.8, 0.9, 1.8, across)
        for k in range(3):
            box("brown", *at(0, 0), tall + 0.94 + k * 0.09, wide + 2.1 + k * 0.25, 0.09, 2.1 + k * 0.25, across)
        for side in (-1, 0, 1):
            box("glow", *at(side * wide * 0.3, 0), tall - 0.02, 0.5, 0.04, 0.3, across)
        lamp("AREA", place(x, tall - 0.2, -y), 160, (1, 0.86, 0.68), size=2.0)

    def number(x, y, up, turn, text):
        words(text, 0.5, place(x, up, -y), turn)

    def gate_one(box, add_mesh, plant, lamp, words):
        # Gate 1, on Pragati Path beside Block A, from the user's photos of 27 December.
        (gx, gy), way = GATE_1, WAY_1
        at, across = frame(gx, gy, way), way - math.pi / 2

        def part(material, a, b, near_, far_, low, high):
            """A block between two places across the way in and two along it."""
            box(material, *at((a + b) / 2, (near_ + far_) / 2), (low + high) / 2, b - a, high - low, far_ - near_, across)

        head, deep = 5.1, 1.25  # Under the beam, and half its depth.
        for side in (-1, 1):
            inner, outer = side * 2.75, side * 4.45
            for front in (-1, 1):  # Four planked posts; white cut-metal panels fill the space between each pair.
                for u in (inner, outer):
                    part("clad", *sorted((u, u + (0.42 if u in (min(inner, outer),) else -0.42))), *sorted((front * deep, front * (deep - 0.45))), 0.2, head)
            a, b = sorted((inner, outer))
            part("clad", a + 0.4, b - 0.4, -deep + 0.2, deep - 0.2, 0.2, 2.45)
            part("clad", a + 0.4, b - 0.4, -deep + 0.12, deep - 0.12, 4.75, head)
            part("granite", a - 0.03, b + 0.03, -deep - 0.03, deep + 0.03, 0.0, 1.35)
            for front in (-1, 1):
                face = front * (deep - 0.25)
                for k in range(9):  # Leaning stems, like the leaf pattern in the photo.
                    u = a + 0.47 + k * (b - a - 0.94) / 8
                    for j in range(23):
                        sway = 0.075 * math.sin(j * 0.3 + k * 1.7)
                        half = 0.022 + 0.02 * math.sin(j * 0.45 + k)
                        part("cut metal", u + sway - half, u + sway + half, face - 0.02, face + 0.02, 2.45 + j * 0.1, 2.56 + j * 0.1)
                part("cut metal", a + 0.4, b - 0.4, face - 0.03, face + 0.03, 2.45, 2.52)
                part("cut metal", a + 0.4, b - 0.4, face - 0.03, face + 0.03, 4.68, 4.75)
                part("groove", a + 0.45, b - 0.45, front * (deep - 0.2) - 0.03, front * (deep - 0.2) + 0.03, 1.45, 2.3)
                part("slate", a + 0.52, b - 0.52, front * (deep - 0.17) - 0.03, front * (deep - 0.17) + 0.03, 1.52, 2.23)
            lamp("AREA", place(*(lambda p: (p[0], 2.6, -p[1]))(at((a + b) / 2, 0))), 26, (1, 0.8, 0.55), size=0.5)
        for front in (-1, 1):
            part("clad", -4.45, 4.45, *sorted((front * deep, front * (deep - 0.4))), head, head + 0.95)
        for u in (-4.25, 4.25):
            part("clad", u - 0.2, u + 0.2, -deep, deep, head, head + 0.95)
        part("groove", -4.3, 4.3, -deep + 0.3, deep - 0.3, head + 0.55, head + 0.9)
        for k in range(6):  # Pale beams under the roof.
            u = -2.3 + k * 0.92
            part("cut metal", u - 0.09, u + 0.09, -deep + 0.35, deep - 0.35, head + 0.12, head + 0.56)
        for low, high, more in ((0.95, 1.07, 0.14), (1.07, 1.2, 0.3), (1.2, 1.34, 0.44)):
            part("brown", -4.45 - more, 4.45 + more, -deep - more, deep + more, head + low, head + high)
        for u in (-1.84, 0, 1.84):
            part("glow", u - 0.2, u + 0.2, -0.14, 0.14, head + 0.5, head + 0.545)
        lamp("AREA", place(gx, head + 0.4, -gy), 170, (1, 0.86, 0.68), size=2.0)
        # Dark gates: the right half closed, as in the photo, the left half folded back.
        top = lambda u: 3.0 + 0.16 * math.cos((u - 1.35) * 2.2)
        for a, b in ((0.05, 1.34), (1.38, 2.7)):
            for u in (a, b):
                part("iron", u - 0.04, u + 0.04, -0.05, 0.05, 0.38, top(u))
            for k in range(20):
                part("iron", a, b, -0.02, 0.02, 0.42 + k * 0.105, 0.48 + k * 0.105)
            for k in range(14):
                u = a + (b - a) * (k + 0.5) / 14
                part("iron", u - 0.012, u + 0.012, -0.02, 0.02, 2.5, top(u))
                part("iron", u - 0.06, u + 0.06, -0.035, 0.035, top(u) - 0.05, top(u))
        for a in (-2.7, -2.6):
            for k in range(20):
                part("iron", a - 0.02, a + 0.02, 0.1, 1.36, 0.42 + k * 0.105, 0.48 + k * 0.105)
            for v in (0.1, 1.36):
                part("iron", a - 0.03, a + 0.03, v - 0.03, v + 0.03, 0.38, 3.05)
        # The guard's room of split stone with black edges, its window and the gate's number.
        a, b, front, back = 2.85, 6.1, -1.55, 1.0
        part("ledger", a, b, front, back, 0.3, 3.2)
        part("granite", a - 0.05, b + 0.05, front - 0.05, back + 0.05, 0.1, 0.42)
        part("granite", a - 0.05, b + 0.05, front - 0.05, back + 0.05, 3.2, 3.3)
        for u, v in ((b, front), (b, back), (a, front)):
            part("granite", u - 0.06, u + 0.06, v - 0.06, v + 0.06, 0.3, 3.25)
        part("iron", 3.68, 5.2, front - 0.06, front + 0.02, 1.05, 2.72)
        part("glass", 3.78, 5.1, front - 0.075, front, 1.15, 2.62)
        part("iron", 4.41, 4.47, front - 0.09, front, 1.15, 2.62)
        part("iron", b - 0.02, b + 0.05, -0.5, 0.4, 0.42, 2.5)  # Its door.
        part("post grey", 3.1, 3.5, front - 0.04, front, 1.62, 1.98)
        words("GATE NO", 0.075, place(*(lambda p: (p[0], 1.91, -p[1]))(at(3.3, front - 0.045))), across, "granite")
        words("1", 0.24, place(*(lambda p: (p[0], 1.75, -p[1]))(at(3.3, front - 0.045))), across, "granite")
        # The low sliding gate to the shops, between the guard's room and the garden.
        for k in range(8):
            part("iron", 6.2, 10.3, -0.55, -0.5, 0.42 + k * 0.17, 0.52 + k * 0.17)
        for u in (6.2, 7.6, 9.0, 10.3):
            part("iron", u - 0.04, u + 0.04, -0.57, -0.48, 0.35, 1.82)
        part("iron", 6.15, 10.4, -0.6, -0.46, 1.76, 1.86)
        # Paving from the gate down to the road, and in front of the shops.
        road = math.atan2(44.9, -97.6) + math.pi  # The way Pragati Path runs here, away from the gate.
        rx, ry = math.cos(road), math.sin(road)

        def by_road(px, py, off):
            """The spot `off` metres before the road's middle line, straight out from a point."""
            d = -(px - ON_ROAD[0]) * ry + (py - ON_ROAD[1]) * rx  # How far the point lies on this side of the road.
            return px + ry * (d - off), py - rx * (d - off)

        left, right = at(-4.7, 1.0), at(10.6, 0.6)
        low_left, low_right = by_road(*at(-6.4, -5), 4.6), by_road(*at(11.6, -5), 4.6)
        apron = [left, right, low_right, low_left]
        add_mesh("road apron", [(x, y, h) for (x, y), h in zip(apron, (0.33, 0.33, 0.17, 0.17))][::-1], [(0, 1, 2, 3)], materials["drive setts"])
        # The garden between the shops and the road: black kerb wall, mesh railing, hedge and palms.
        g1, g2 = at(10.75, -0.4), at(11.4, -4.6)
        g3 = by_road(*g2, 7.2)
        g4 = g3[0] + rx * 24, g3[1] + ry * 24
        beds = [g1, g2, g3, g4, moved(-86.6, -80.6, True)]
        add_mesh("road garden", [(x, y, 0.62) for x, y in beds], [tuple(range(len(beds)))], materials["paint green"])
        for (x1, y1), (x2, y2) in zip(beds, beds[1:]):
            run, turn = math.hypot(x2 - x1, y2 - y1), math.atan2(y2 - y1, x2 - x1)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            box("granite", mx, my, 0.45, run + 0.3, 0.85, 0.34, turn)
            for up in (0.98, 1.98):
                box("iron", mx, my, up, run, 0.05, 0.05, turn)
            for k in range(int(run / 0.11)):
                t = (k + 0.5) * 0.11
                box("iron", x1 + math.cos(turn) * t, y1 + math.sin(turn) * t, 1.48, 0.012, 1.0, 0.012, turn)
            for k in range(9):
                box("iron", mx, my, 1.06 + k * 0.1, run, 0.01, 0.01, turn)
            for k in range(int(run / 2.4) + 1):
                box("iron", x1 + math.cos(turn) * k * 2.4, y1 + math.sin(turn) * k * 2.4, 1.45, 0.1, 1.3, 0.1, turn)
        cx, cy = sum(p[0] for p in beds) / 5, sum(p[1] for p in beds) / 5
        for (x1, y1), (x2, y2) in zip(beds, beds[1:]):
            run = math.hypot(x2 - x1, y2 - y1)
            for k in range(int(run / 0.62)):
                t = (k + 0.5) * 0.62 / run
                x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                pull = 0.75 / math.hypot(cx - x, cy - y)
                plant(bushes[k % 3], x + (cx - x) * pull, 0.95, -(y + (cy - y) * pull), 0.95)
        for k in range(5):  # Palms behind the hedge, and one round clipped bush at the corner.
            x, y = g3[0] + rx * (2.5 + k * 4.6), g3[1] + ry * (2.5 + k * 4.6)
            plant(palms[k % 2], x - ry * 1.5, 0.6, -(y + rx * 1.5), 1.0 + 0.12 * (k % 3))
        x, y = at(12.6, -1.6)
        plant(bushes[0], x, 1.3, -y, 2.3)
        # The neighbour's wall and railing left of the gate, and a palm in a black planter.
        p1, p2 = at(-4.6, 0.3), by_road(*at(-6.6, -5), 7.0)
        run, turn = math.hypot(p2[0] - p1[0], p2[1] - p1[1]), math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        box("panel", mx, my, 1.05, run, 2.0, 0.22, turn)
        box("kerb", mx, my, 2.08, run, 0.08, 0.3, turn)
        for up in (2.25, 2.8):
            box("iron", mx, my, up, run, 0.05, 0.05, turn)
        for k in range(int(run / 0.16)):
            t = (k + 0.5) * 0.16
            box("iron", p1[0] + math.cos(turn) * t, p1[1] + math.sin(turn) * t, 2.55, 0.022, 0.8, 0.022, turn)
        x, y = mx + math.cos(way - math.pi / 2) * 1.0, my + math.sin(way - math.pi / 2) * 1.0
        box("granite", x, y, 0.4, 1.5, 0.5, 1.5, turn)
        plant(palms[1], x, 0.6, -y, 1.0)
        # What holds the raised ground up: under the garden towards the shops, and under the neighbour's wall.
        for (x1, y1), (x2, y2), wide in ((beds[-1], beds[0], 0.3), (p1, p2, 0.3), (g3, g4, 0.3)):
            box("granite", (x1 + x2) / 2, (y1 + y2) / 2, -0.2, math.hypot(x2 - x1, y2 - y1) + 0.2, 1.6, wide, math.atan2(y2 - y1, x2 - x1))

    def up(make):
        """The same thing, made as much higher as gate 1 stands."""
        def made(*given, **more):
            thing = make(*given, **more)
            thing.location.z += RISE
            return thing
        return made

    first = {name: len(parts) for name, parts in groups.items()}
    gate_one(box, up(add_mesh), up(plant), up(lamp), up(words))
    for name, parts in groups.items():
        for item in parts[first.get(name, 0):]:
            item["m"][13] += RISE

    # Gate 2, beside Block C: low green gates, a small hut with a red roof, dark planters.
    (gx, gy), way = GATE_2, WAY_2
    at, across = frame(gx, gy, way), way - math.pi / 2
    for side, open_by in ((-1, 0.35), (1, 1.25)):
        lx, ly = at(side * 2.4, 0)
        swing = across + (0 if side < 0 else math.pi) + (open_by if side < 0 else -open_by)
        cx, cy = lx + math.cos(swing) * 1.15, ly + math.sin(swing) * 1.15
        box("gate green", cx, cy, 1.3, 2.3, 2.1, 0.07, swing)
        for up in (0.35, 1.3, 2.3):
            box("iron", cx, cy, up, 2.35, 0.08, 0.12, swing)
        box("stone", *at(side * 2.6, 0), 1.45, 0.45, 2.7, 0.45, across)
        box("slate", *at(side * 4.1, -2.0), 0.6, 1.9, 0.9, 3.0, across)
        for k in range(8):
            x, y = at(side * 4.1 + choose.uniform(-0.6, 0.6), -2 + choose.uniform(-1.1, 1.1))
            plant(bushes[k % 3], x, 1.0, -y, 0.7)
    hx, hy = at(-3.7, 1.0)
    box("stone", hx, hy, 1.4, 1.7, 2.6, 1.7, across)
    box("glass", *at(-3.7, 0.12), 1.75, 0.8, 0.9, 0.05, across)
    corners = [at(-3.7 + u, 1.0 + v) for u, v in ((-1.3, -1.3), (1.3, -1.3), (1.3, 1.3), (-1.3, 1.3))]
    add_mesh("road hut roof", [(x, y, 2.7) for x, y in corners] + [(hx, hy, 3.8)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], materials["clay"])
    number(*at(-2.6, -0.26), 2.45, across, "2")
    ramp = [at(u, v) for u, v in ((-2.2, -3.2), (2.2, -3.2), (2.4, 0.3), (-2.4, 0.3))]
    add_mesh("road ramp", [(x, y, h) for (x, y), h in zip(ramp, (0.14, 0.14, 0.325, 0.325))], [(0, 1, 2, 3)], materials["street"])

    # Gate 3, the main entrance: the wide arch over the way in to Blocks D, E and F.
    (gx, gy), way = GATE_3, math.atan2(-0.639, 0.769) + TURNED
    at, across = frame(gx, gy, way), way - math.pi / 2
    arch(gx, gy, way, 7.6, 5.4, sliding=True)
    for side in (-1, 0, 1):
        x, y = at(side * 2.3, 0.2)
        lamp("AREA", place(x, 5.1, -y), 150, (0.92, 0.96, 1.0), size=0.6)
    # The sliding gate, half open: bars over a solid foot.
    for u, wide, low, high in ((-1.6, 3.6, 0.35, 0.95), (-1.6, 3.6, 0.95, 1.03), (-1.6, 3.6, 2.3, 2.38)):
        box("iron", *at(u, 0.95), (low + high) / 2, wide, high - low, 0.07, across)
    for k in range(37):
        box("iron", *at(-3.4 + k * 0.1, 0.95), 1.65, 0.025, 1.35, 0.03, across)
    # The guard's room in the pillar on that side, its door lit and open towards the drive.
    # The other leaf, swung in from its pillar.
    lean = math.radians(68)
    (x1, y1), (x2, y2) = at(3.1, 0.75), at(3.1 - 3 * math.cos(lean), 0.75 + 3 * math.sin(lean))
    swing = math.atan2(y2 - y1, x2 - x1)
    for low, high in ((0.35, 0.95), (0.95, 1.03), (2.3, 2.38)):
        box("iron", (x1 + x2) / 2, (y1 + y2) / 2, (low + high) / 2, 3.0, high - low, 0.07, swing)
    for k in range(31):
        box("iron", x1 + (x2 - x1) * k / 30, y1 + (y2 - y1) * k / 30, 1.65, 0.025, 1.35, 0.03, swing)
    box("pier", *at(-5.4, 0.3), 1.6, 2.4, 3.2, 2.2, across)
    box("brown", *at(-5.4, 0.3), 3.28, 2.8, 0.2, 2.6, across)
    box("iron", *at(-5.2, 1.41), 1.4, 1.2, 2.3, 0.04, across)
    box("glow dim", *at(-5.2, 1.44), 1.38, 1.0, 2.1, 0.03, across)
    for u in (-5.9, -4.6):
        box("iron", *at(u, 1.9), 0.55, 0.32, 0.45, 0.32, across)
    number(*at(0, -0.92), 5.85, across, "GAURI SAVITRI HERITAGE")
    # From the lane up to the paving.
    ramp = [true(*p) for p in ((-83.7, 58.6), (-80.4, 66.8), (-81.7, 67.3), (-85.0, 59.1))]
    add_mesh("road ramp", [(x, y, h) for (x, y), h in zip(ramp, (0.312, 0.312, 0.13, 0.13))], [(0, 1, 2, 3)], materials["street"])

    for name, parts in groups.items():
        boxes("road " + name, parts, materials[name])
