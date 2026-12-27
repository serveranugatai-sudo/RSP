"""The roads round the site, the lake and the three gates.

The centre lines come from OpenStreetMap (roads.json). Lanes that touch the site are moved a few
metres to meet the plan the blocks were traced from. Points are x, y on the ground, in metres.
"""
import json
import math
import os
import random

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


MAIN = smooth(MAP["main"], 1)
# Gate 1 stands about 8 m before Block A, and the drive keeps 3.4 m from the block's face (photos of 27 December).
GATE_1, WAY_1 = (-111.8, -67.7), math.atan2(41.3, 24.5)
DRIVE = smooth([GATE_1, (-107.7, -60.8), (-86.4, -24.6), *[tuple(p) for p in MAP["drive"][-2:]]], 3)
RISE = 0.95  # Gate 1 and Pragati Path before it stand this much above the parking: from the gate Block A's ledge is at eye level.
LANES = [smooth(line) for line in MAP["lanes"]]
# From gate 2 between Blocks B and C to the paving in front of Block F.
CROSS = [(-85, 14.4), (-74, 14.4), (-66, 12.2), (-54, 7.8), (-46, 8.6)]
EVERY = [(MAIN, MAIN_WIDE + 3), (smooth(MAP["drive"]), DRIVE_WIDE), *((line, LANE_WIDE) for line in LANES)]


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


LAKE = [tuple(p) for p in MAP["lake"] if not (-126 < p[0] < -111 and p[1] < -54)]  # Without the steps' small notch.
BANK = widen(LAKE, 3.2)

# Kept free of houses and wild trees: the way in at gate 1 and Block A's front, and the way in at gate 3.
CLEAR = ([(-124, -66), (-112, -92), (-70, -104), (-58, -68), (-80, -58), (-99, -48), (-112, -56)], [(-94, 50), (-86, 72), (-74, 66), (-70, 54), (-80, 44)])

# The tall wall beside the drive leaves about 5.5 m between its planter and Block A's pillars, as in the photo from gate 1.
DRIVE_WALL = [(-113.8, -64.7), (-90.1, -24.7), (-86.9, -14.5), (-86.2, -7.0)]
# Paved beside the drive, from the blocks to the planter under the tall wall, and before gate 1. No trees here.
PAVED = [[(-113.8, -64.7), (-100.3, -41.9), (-94.4, -45.0), (-104.6, -62.4), (-102.4, -72.6), (-117.4, -64.0)],
         [(-100.3, -41.9), (-90.1, -24.7), (-86.4, -8.3), (-76, -16), (-80.2, -21), (-94.4, -45.0)],
         [(-119, -64), (-101, -73), (-86, -84), (-82, -92), (-116, -78)],
         [(-113.8, -64.7), (-90.1, -24.7), (-86.9, -14.5), (-89, -8), (-107.7, -49.9), (-118, -60)]]  # Behind the wall: slim trees only.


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


def raised(x, y):
    """How much higher Pragati Path lies near gate 1; it falls away gently along the road, and beyond its edges."""
    most = 0.0
    fall = 1 - math.hypot(x + 107, y + 84) / 78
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
        if lift is downhill or any(math.hypot(x + 107, y + 84) < 100 for x, y in points):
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

    # Roads: dusty edges first, then the surface, then the painted lines.
    here = [p for p in finely(MAIN, 2.5) if math.hypot(p[0] + 107, p[1] + 84) < 82]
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
    for n, sides in enumerate(PAVED[:2]):
        add_mesh(f"road drive side {n}", [(x, y, 0.312 + n * 0.001) for x, y in sides], [tuple(range(len(sides)))], materials["drive setts"])

    # The lake with its stone bank, the painted wall towards the blocks and the railing by the road.
    for name, outline, height, material in (("bank", BANK, 0.2, "bank"), ("water", LAKE, 0.24, "water")):
        add_mesh("lake " + name, [(x, y, height) for x, y in outline][::-1], [tuple(range(len(outline)))], materials[material])
    ring = BANK + BANK[:1]
    paints = ("paint blue", "paint green", "paint cream", "paint ochre", "paint cream", "paint pink")
    # The tall wall opposite Blocks A, B and C, from the video of the drive under Block C and the photo from gate 1.
    tall = [(x, y, turn) for x, y, turn in along(ring, 3.0) if x > -112 and -6.5 < y < 9]
    for (x1, y1), (x2, y2) in zip(DRIVE_WALL, DRIVE_WALL[1:]):
        run, heading = math.hypot(x2 - x1, y2 - y1), math.atan2(y2 - y1, x2 - x1)
        tall += [(x1 + math.cos(heading) * u, y1 + math.sin(heading) * u, heading) for u in (min(1.5 + k * 3, run - 1.4) for k in range(math.ceil(run / 3)))]
    for i, (x, y, turn) in enumerate(tall):
            away = 1 if (x + 130) * -math.sin(turn) + (y + 20) * math.cos(turn) > 0 else -1

            def out(d, along=0.0):
                return x + math.cos(turn) * along - math.sin(turn) * d * away, y + math.sin(turn) * along + math.cos(turn) * d * away

            low = downhill(x, y) if x < -100 else 0.0  # The planter steps down with the drive; the wall's top stays level.
            box("panel", x, y, 1.65, 3.12, 3.0, 0.2, turn)
            box("brown", *out(0.06), 2.35 + low * 0.35, 3.12, 0.16, 0.3, turn)
            box("brown", *out(0.06), 1.3 + low * 0.17, 0.36, 2.1 + low * 0.35, 0.3, turn)
            box("kerb", x, y, 3.17, 3.14, 0.07, 0.3, turn)
            box("granite", *out(0.42), 0.6 + low / 2, 3.12, 0.8 + low, 0.6, turn)
            box("skirting", *out(0.43), 0.28 + low, 3.13, 0.2, 0.62, turn)
            for k in range(7):
                px, py = out(0.45, -1.3 + k * 0.43)
                plant(bushes[(i + k) % 3], px, 0.98 + low, -py, 0.42)
            for up in (3.35, 3.95):
                box("iron", x, y, up, 3.1, 0.05, 0.05, turn)
            for k in range(14):
                box("iron", *out(0, -1.45 + k * 0.22), 3.65, 0.025, 0.85, 0.025, turn)
            if i % 2 == 0:
                slim = plant(trees[i % 4], *(lambda p: (p[0], 0.2, -p[1]))(out(-1.2)), 1.0)
                slim.scale.x, slim.scale.y, slim.scale.z = 0.34, 0.34, 1.15
            box("glow", *out(0.2), 2.2 + low * 0.35, 0.14, 0.05, 0.1, turn)  # A small lamp under each beam.
            if i % 7 == 3:  # Tall lamp posts behind the wall, with an arm to each side.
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
    for i, (x, y, turn) in enumerate(along(ring, 3.0)):
        if x > -117 and y < 9:
            continue  # The tall wall stands here.
        if near(x, y, 0.3):
            continue
        if x > -112 or y > 8:
            box(paints[(i * 5) % 6], x, y, 1.0, 3.0, 1.7, 0.18, turn)
            box("kerb", x, y, 1.9, 3.02, 0.12, 0.3, turn)
            if i % 2 == 0:
                slim = plant(trees[i % 4], x, 0.2, -y, 0.9)
                slim.scale.x, slim.scale.y, slim.scale.z = 0.3, 0.3, 0.95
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
            box("clad", *at(side * wide / 2, 0), tall / 2, 1.0, tall, 1.5, across)
            for k in range(int(tall / 0.55)):
                box("groove", *at(side * wide / 2, 0), 0.4 + k * 0.55, 1.04, 0.05, 1.54, across)
            if sliding:
                continue
            leaf = side * (wide / 2 - 0.55)
            for k in range(16):
                box("iron", *at(leaf, 0.9 + k * wide * 0.027), 1.4, 0.05, 2.3, 0.05, across)
            for up in (0.35, 1.4, 2.5):
                box("iron", *at(leaf, 0.9 + wide * 0.2), up, 0.07, 0.09, wide * 0.42, across)
        box("clad", *at(0, 0), tall + 0.45, wide + 1.6, 0.9, 1.7, across)
        box("brown", *at(0, 0), tall + 1.05, wide + 2.6, 0.3, 2.6, across)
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
            d = -(px + 111.4) * ry + (py + 82.4) * rx  # How far the point lies on this side of the road.
            return px + ry * (d - off), py - rx * (d - off)

        left, right = at(-4.7, 1.0), at(10.6, 0.6)
        low_left, low_right = by_road(*at(-6.4, -5), 4.6), by_road(*at(11.6, -5), 4.6)
        apron = [left, right, low_right, low_left]
        add_mesh("road apron", [(x, y, h) for (x, y), h in zip(apron, (0.33, 0.33, 0.17, 0.17))][::-1], [(0, 1, 2, 3)], materials["drive setts"])
        # The garden between the shops and the road: black kerb wall, mesh railing, hedge and palms.
        g1, g2 = at(10.75, -0.4), at(11.4, -4.6)
        g3 = by_road(*g2, 7.2)
        g4 = g3[0] + rx * 24, g3[1] + ry * 24
        beds = [g1, g2, g3, g4, (-86.6, -80.6)]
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
    gx, gy, way = -87.5, 14.7, math.atan2(-1.6, 13.8)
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
    # Open paving inside the gate, where the lakeside drive and the way between Blocks B and C meet.
    square = [(-87.2, 17.6), (-87.6, 11.8), (-85.4, 2), (-80, -5.8), (-72.4, 9.6), (-65.5, 10.6), (-65.8, 14), (-81.8, 20.2)]
    add_mesh("road square", [(x, y, 0.315) for x, y in square], [tuple(range(len(square)))], materials["paving"])
    ramp = [at(u, v) for u, v in ((-2.2, -3.2), (2.2, -3.2), (2.4, 0.3), (-2.4, 0.3))]
    add_mesh("road ramp", [(x, y, h) for (x, y), h in zip(ramp, (0.14, 0.14, 0.325, 0.325))], [(0, 1, 2, 3)], materials["street"])

    # Gate 3, the main entrance: the wide arch over the way in to Blocks D, E and F.
    gx, gy, way = -78.9, 59.8, math.atan2(-0.639, 0.769)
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
    box("clad", *at(-5.4, 0.3), 1.6, 2.4, 3.2, 2.2, across)
    box("brown", *at(-5.4, 0.3), 3.28, 2.8, 0.2, 2.6, across)
    box("iron", *at(-5.2, 1.41), 1.4, 1.2, 2.3, 0.04, across)
    box("glow dim", *at(-5.2, 1.44), 1.38, 1.0, 2.1, 0.03, across)
    for u in (-5.9, -4.6):
        box("iron", *at(u, 1.9), 0.55, 0.32, 0.45, 0.32, across)
    number(*at(0, -0.92), 5.85, across, "GAURI SAVITRI HERITAGE")
    # From the lane up to the paving.
    ramp = ((-83.7, 58.6), (-80.4, 66.8), (-81.7, 67.3), (-85.0, 59.1))
    add_mesh("road ramp", [(x, y, h) for (x, y), h in zip(ramp, (0.312, 0.312, 0.13, 0.13))], [(0, 1, 2, 3)], materials["street"])
    # Behind Block D the plan's lane meets a public one; only the three gates lead in.
    for i in range(3):
        box("paint cream", -10.6 + i * 1.6, 70.6, 1.2, 1.62, 2.2, 0.2, 0.05)

    for name, parts in groups.items():
        boxes("road " + name, parts, materials[name])
