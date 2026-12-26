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
DRIVE = [p for p in smooth(MAP["drive"], 3) if p[1] > -74.5]  # From gate 1 on.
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
CLEAR = ([(-120, -72), (-106, -92), (-70, -104), (-58, -68), (-80, -58), (-99, -48), (-104, -62)], [(-94, 50), (-86, 72), (-74, 66), (-70, 54), (-80, 44)])


def near(x, y, margin):
    """Whether a spot is on a road or closer than `margin` to its edge."""
    for line, wide in EVERY:
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            dx, dy = x2 - x1, y2 - y1
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1)))
            if math.hypot(x - x1 - t * dx, y - y1 - t * dy) < wide / 2 + margin:
                return True
    return False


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

    def strip(name, points, wide, height, material, shift=0.0):
        """A band along a line; `shift` moves it to the left of the way the line runs."""
        sides = []
        for i, (x, y) in enumerate(points):
            (x1, y1), (x2, y2) = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            length = math.hypot(x2 - x1, y2 - y1)
            nx, ny = -(y2 - y1) / length, (x2 - x1) / length
            sides += [(x + nx * (shift + r), y + ny * (shift + r), height) for r in (-wide / 2, wide / 2)]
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
    strip("verge", MAIN, MAIN_WIDE + 4, 0.09, "dirt")
    for i, line in enumerate(LANES):
        strip("lane verge", line, LANE_WIDE + 1.6, 0.07 + i * 0.0006, "dirt")
        strip("lane", line, LANE_WIDE, 0.11 + i * 0.0006, "street")
    strip("main", MAIN, MAIN_WIDE, 0.16, "asphalt")
    for side in (-1, 1):
        strip("edge line", MAIN, 0.12, 0.17, "line", side * (MAIN_WIDE / 2 - 0.35))
    for x, y, turn in along(MAIN, 7.5):
        if math.hypot(x, y) < 420:
            box("line", x, y, 0.17, 3.0, 0.012, 0.12, turn)
    strip("drive", DRIVE, DRIVE_WIDE, 0.32, "paving")
    strip("cross", CROSS, 3.6, 0.325, "paving")
    beside_lake = [p for p in DRIVE if p[1] < -1]  # Further on it opens into the paved square.
    edge(beside_lake, DRIVE_WIDE, 0.32)
    for side in (-1, 1):
        strip("kerb", beside_lake, 0.18, 0.4, "kerb", side * (DRIVE_WIDE / 2 + 0.05))

    # The lake with its stone bank, the painted wall towards the blocks and the railing by the road.
    for name, outline, height, material in (("bank", BANK, 0.2, "bank"), ("water", LAKE, 0.24, "water")):
        add_mesh("lake " + name, [(x, y, height) for x, y in outline][::-1], [tuple(range(len(outline)))], materials[material])
    ring = BANK + BANK[:1]
    paints = ("paint blue", "paint green", "paint cream", "paint ochre", "paint cream", "paint pink")
    for i, (x, y, turn) in enumerate(along(ring, 3.0)):
        if x > -112 and y < 9:  # The tall wall opposite Blocks A, B and C, from the video of the drive under Block C.
            away = 1 if (x + 130) * -math.sin(turn) + (y + 20) * math.cos(turn) > 0 else -1

            def out(d, along=0.0):
                return x + math.cos(turn) * along - math.sin(turn) * d * away, y + math.sin(turn) * along + math.cos(turn) * d * away

            box("panel", x, y, 1.65, 3.12, 3.0, 0.2, turn)
            box("brown", *out(0.06), 2.35, 3.12, 0.16, 0.3, turn)
            box("brown", *out(0.06), 1.3, 0.36, 2.1, 0.3, turn)
            box("kerb", x, y, 3.17, 3.14, 0.07, 0.3, turn)
            box("brown", *out(0.42), 0.6, 3.12, 0.8, 0.6, turn)
            box("skirting", *out(0.43), 0.28, 3.13, 0.2, 0.62, turn)
            for k in range(7):
                px, py = out(0.45, -1.3 + k * 0.43)
                plant(bushes[(i + k) % 3], px, 0.98, -py, 0.42)
            for up in (3.35, 3.95):
                box("iron", x, y, up, 3.1, 0.05, 0.05, turn)
            for k in range(14):
                box("iron", *out(0, -1.45 + k * 0.22), 3.65, 0.025, 0.85, 0.025, turn)
            if i % 2 == 0:
                slim = plant(trees[i % 4], *(lambda p: (p[0], 0.2, -p[1]))(out(-1.2)), 1.0)
                slim.scale.x, slim.scale.y, slim.scale.z = 0.34, 0.34, 1.15
            continue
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
            box("pole", px, py, 4.6, 0.26, 9.2, 0.26, turn)
            box("iron", px, py, 8.7, 0.1, 0.1, 2.0, turn)
            poles.append((px, py, turn))
    for (x1, y1, turn), (x2, y2, _) in zip(poles, poles[1:]):
        for out in (-0.9, 0, 0.9):
            a, b = (x1 - math.sin(turn) * out, y1 + math.cos(turn) * out), (x2 - math.sin(turn) * out, y2 + math.cos(turn) * out)
            box("iron", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 8.75, math.hypot(b[0] - a[0], b[1] - a[1]), 0.025, 0.025, math.atan2(b[1] - a[1], b[0] - a[0]))

    # Street lamps on the lakeside drive and the lane to gate 3.
    for line, step in ((DRIVE, 26), (LANES[-3], 26)):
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
            parked(x - math.sin(turn) * 2.2 * side, y + math.cos(turn) * 2.2 * side, turn + (0 if side > 0 else math.pi), colors[i % 6], 0.16)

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

    # Gate 1, on Pragati Path beside Block A: guard room, hedge and palms behind black railings.
    gx, gy, way = -108.4, -73.0, math.atan2(28.4, 7.8)
    at, across = frame(gx, gy, way), way - math.pi / 2
    apron = [at(*p) for p in ((-3.6, 0.2), (3.6, 0.2), (7.0, -3.9), (-7.0, -6.2))]
    # It slopes down to the road.
    add_mesh("road apron", [(x, y, h) for (x, y), h in zip(apron, (0.33, 0.33, 0.17, 0.17))][::-1], [(0, 1, 2, 3)], materials["paving"])
    arch(gx, gy, way, 6.4, 6.2)
    number(*at(0, -0.92), 6.65, across, "GATE 1")
    box("stone", *at(5.7, 0.2), 1.6, 3.0, 3.2, 2.6, across)
    box("brown", *at(5.7, 0.2), 3.3, 3.3, 0.2, 2.9, across)
    box("glass", *at(5.7, -1.12), 1.75, 1.2, 1.4, 0.06, across)
    a, b = at(8, -0.6), (-81.5, -72.5)
    run, heading = math.hypot(b[0] - a[0], b[1] - a[1]), math.atan2(b[1] - a[1], b[0] - a[0])
    for i in range(int(run / 0.9)):
        x, y = a[0] + math.cos(heading) * (i + 0.5) * 0.9, a[1] + math.sin(heading) * (i + 0.5) * 0.9
        plant(bushes[i % 3], x - math.sin(heading) * 0.8, 0.5, -(y + math.cos(heading) * 0.8), 0.85)
        for k in range(4):
            box("iron", x + math.cos(heading) * k * 0.22, y + math.sin(heading) * k * 0.22, 1.25, 0.03, 1.3, 0.03, heading)
        if i % 5 == 2:
            plant(palms[i % 2], x - math.sin(heading) * 1.6, 0.4, -(y + math.cos(heading) * 1.6), 1.05)
    middle = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    box("skirting", *middle, 0.45, run, 0.6, 0.3, heading)
    for up in (0.85, 1.85):
        box("iron", *middle, up, run, 0.06, 0.06, heading)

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
