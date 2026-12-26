"""What stands round Block F, from the user's photos and videos: the lit wall inside gate 3, the way
past Block E to the lane between E and D, the temple path, and Block E's open ground floor.

Places are pixels on the site plan (see gate3.ground), turned into metres on the ground.
"""
import math
import random

from gate3 import ground

BASE = 3.0  # Where Block E's flats begin; below it the parking level is open.
FLOOR = 0.46
E_LANE, E_FLANK, E_FRONT = ((580, 320), (705, 295)), ((705, 295), (690, 160)), ((690, 160), (628, 165))
COURT_WALL = ((627, 48), (646, 136))  # From gate 3 to Block E's front.
PASSAGE_WALL = ((646, 136), (707, 124))  # Along the way past Block E's front.
NOOK_WALL = ((707, 124), (724, 203))  # Where that way turns into the lane.
WAYS = [[ground(*p) for p in area] for area in (
    ((612, 52), (634, 139), (707, 124), (724, 203), (745, 270), (752, 300), (705, 300), (690, 160), (628, 165), (590, 160)),
    ((576, 180), (642, 180), (642, 254), (576, 254)))]


def lane_side(u, v):
    """Metres along Block E's side facing Block F, and in under the block, as plan pixels."""
    long = math.hypot(125, 25)
    return 580 + (125 * u - 25 * v) / long / 0.2, 320 + (-25 * u - 125 * v) / long / 0.2


def build(boxes, add_mesh, plant, trees, palms, bushes, materials, lamp, place, words, car, bike):
    """Returns nothing; objects named "E ..." belong to Block E and come and go with it."""
    choose = random.Random(23)
    groups = {}

    def box(material, x, y, turn, wide, deep, low, high, owner="around"):
        c, s = math.cos(turn), math.sin(turn)
        m = [c * wide, 0, -s * wide, 0, 0, high - low, 0, 0, -s * deep, 0, -c * deep, 0, x, (low + high) / 2, -y, 1]
        groups.setdefault((owner, material), []).append({"m": m, "c": "ffe2b0"})

    def flat(name, material, up, corners):
        points = [(*ground(*c), up) for c in corners]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
        add_mesh(name, points if area > 0 else points[::-1], [tuple(range(len(points)))], materials[material])

    class Line:
        """A wall from a to b. Its front faces the plan point `towards`."""

        def __init__(self, a, b, towards, owner="around"):
            (self.x, self.y), (x2, y2), (tx, ty) = ground(*a), ground(*b), ground(*towards)
            self.long = math.hypot(x2 - self.x, y2 - self.y)
            self.c, self.s = (x2 - self.x) / self.long, (y2 - self.y) / self.long
            self.side = 1 if -(tx - self.x) * self.s + (ty - self.y) * self.c > 0 else -1
            self.turn, self.owner = math.atan2(self.s, self.c), owner
            # A name on the wall reads from its front.
            self.facing = self.turn + (math.pi if self.side > 0 else 0)

        def at(self, along, out=0.0):
            out *= self.side
            return self.x + self.c * along - self.s * out, self.y + self.s * along + self.c * out

        def box(self, material, a, b, low, high, out=0.0, deep=0.2):
            box(material, *self.at((a + b) / 2, out), self.turn, b - a, deep, low, high, self.owner)

        def green(self, a, b, out, up, scale, step=0.55, kinds=None):
            count = max(1, round((b - a) / step))
            for i in range(count):
                x, y = self.at(a + (i + 0.5) * (b - a) / count, out + choose.uniform(-0.08, 0.08))
                plant(choose.choice(kinds or bushes), x, up, -y, scale * choose.uniform(0.85, 1.15))

        def downlight(self, along, up, out=0.16, power=42):
            """A small wall lamp throwing a cone of warm light down the plaster."""
            self.box("iron", along - 0.06, along + 0.06, up - 0.06, up + 0.06, out, 0.16)
            self.box("glow", along - 0.045, along + 0.045, up - 0.075, up - 0.06, out + 0.02, 0.09)
            x, y = self.at(along, out + 0.05)
            spot = lamp("SPOT", place(x, up - 0.09, -y), power, (1, 0.74, 0.42), spot_size=math.radians(96), spot_blend=0.8, shadow_soft_size=0.03)
            wx, wy = self.at(along, -0.05)
            spot.rotation_euler = (place(wx, 0.4, -wy) - place(x, up - 0.09, -y)).to_track_quat("-Z", "Y").to_euler()

        def panels(self, a, b, top=2.45, lit=True, edge=True):
            """Rough cream panels between brown posts, a lamp on each."""
            count = max(1, round((b - a) / 2.7))
            step = (b - a) / count
            self.box("panel", a, b, 0.25, top, 0, 0.16)
            self.box("brown", a, b, top - 0.02, top + 0.16, 0, 0.3)
            self.box("dark stone", a, b, 0.25, 0.42, 0.02, 0.2)
            for i in range(count + (1 if edge else 0)):
                self.box("brown", a + i * step - 0.17, a + i * step + 0.17, 0.25, top + 0.05, 0.02, 0.27)
            for i in range(count if lit else 0):
                self.downlight(a + (i + 0.5) * step, top - 0.25)

        def hedge(self, a, b, kerb=0.95):
            """A clipped hedge behind a low kerb."""
            self.box("kerb", a, b, 0.25, 0.42, kerb, 0.14)
            self.box("soil", a, b, 0.25, 0.36, kerb / 2, kerb)
            for i in range(int((b - a) / 0.34)):
                x, y = self.at(a + 0.17 + i * 0.34, 0.5 + choose.uniform(-0.05, 0.05))
                plant(bushes[i % len(bushes)], x, 0.36, -y, choose.uniform(0.52, 0.64))

        def falls(self, a, b, count, top=3.35, reach=1.05):
            """The tall wall with lit ribbed niches between slabs of stone, and a stepped ledge."""
            edge, face = 0.75, 0.42
            self.box("brown", a, b, 0.25, top, 0.0, 0.3)
            for u1, u2 in ((a, a + edge), (b - edge, b)):
                self.box("brown", u1, u2, 0.25, top, 0.1, 0.72)
            self.box("brown", a, b, top - 0.55, top, 0.1, 0.72)
            for k, (up, out) in enumerate(((0.0, 0.06), (0.12, 0.16), (0.24, 0.28))):
                self.box("brown", a - out, b + out, top + up, top + up + 0.125, 0.1, 0.72 + out * 2)
            inner = b - a - 2 * edge
            slab = inner / (count * 1.75 + 1)
            niche = 0.75 * slab
            for i in range(count + 1):
                u = a + edge + i * (slab + niche)
                self.box("slab stone", u, u + slab, 0.25, top - 0.55, 0.26, 0.34)
                self.box("granite", u - 0.1, u + slab + 0.1, 0.25, 0.62, 0.4 + reach * 0.36, reach * 0.74)
                self.box("soil", u, u + slab, 0.6, 0.635, 0.4 + reach * 0.36, reach * 0.55)
                self.green(u + 0.1, u + slab - 0.1, 0.4 + reach * 0.35, 0.62, 0.55, 0.8)
                if i == count:
                    break
                u += slab
                self.box("ribs", u, u + niche, 0.25, top - 0.55, 0.12, 0.1)
                middle = u + niche / 2
                self.downlight(middle, top - 0.62, 0.3, 75)
                # A granite basin with small dark tiles inside.
                self.box("granite", middle - slab * 0.62, middle + slab * 0.62, 0.25, 0.8, 0.45 + reach / 2, reach)
                self.box("mosaic", middle - slab * 0.5, middle + slab * 0.5, 0.79, 0.815, 0.43 + reach / 2, reach - 0.25)
            return niche

        def window(self, along, wide=1.5, low=1.0, high=2.5, lit=True):
            self.box("post", along - wide / 2 - 0.12, along + wide / 2 + 0.12, low - 0.12, high + 0.12, 0.0, 0.22)
            self.box("lit room" if lit else "pane", along - wide / 2, along + wide / 2, low, high, 0.1, 0.04)
            for t in (-0.5, 0, 0.5):
                self.box("frame", along + t * wide - 0.035, along + t * wide + 0.035, low, high, 0.13, 0.06)
            for i in range(9):
                self.box("iron", along - wide / 2, along + wide / 2, low + 0.08 + i * (high - low) / 9, low + 0.105 + i * (high - low) / 9, 0.18, 0.025)

    def potted(x, y, up=0.32, size=1.0):
        """A feathery palm in a clay pot."""
        rings = [(0.24, 0), (0.33, 0.42), (0.36, 0.44), (0.36, 0.5), (0.3, 0.5), (0.3, 0.45)]
        n = 20
        points = [(x + r * size * math.cos(math.tau * i / n), y + r * size * math.sin(math.tau * i / n), up + h * size) for r, h in rings for i in range(n)]
        add_mesh("pot", points, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)] + [tuple(range((len(rings) - 1) * n, len(rings) * n))], materials["pot"], smooth=True)
        points, faces = [], []
        for f in range(19):
            a, lean, long = math.tau * f / 17 * 3 + choose.uniform(-0.2, 0.2), choose.uniform(0.25, 0.95), choose.uniform(0.95, 1.5) * size
            spine = []
            for k in range(25):
                t = k / 24
                out = long * t * (0.35 + 0.65 * lean)
                spine.append((x + math.cos(a) * out, y + math.sin(a) * out, up + 0.45 * size + long * (1.25 - 0.5 * lean) * t - long * 0.75 * lean * t * t))
            for k in range(3, 25):
                (px, py, pz), (qx, qy, qz) = spine[k - 1], spine[k]
                reach = 0.30 * size * math.sin(math.pi * (0.2 + 0.76 * k / 25)) * choose.uniform(0.85, 1.1)
                for side in (-1, 1):
                    sx, sy = -math.sin(a) * side, math.cos(a) * side
                    tip = (qx + sx * reach + math.cos(a) * reach * 0.6, qy + sy * reach + math.sin(a) * reach * 0.6, qz + reach * choose.uniform(-0.35, 0.3))
                    base = len(points)
                    points.extend([(px, py, pz), ((px + tip[0]) / 2 + math.cos(a) * 0.012, (py + tip[1]) / 2 + math.sin(a) * 0.012, (pz + tip[2]) / 2 + 0.03), tip, ((px + tip[0]) / 2 - math.cos(a) * 0.012, (py + tip[1]) / 2 - math.sin(a) * 0.012, (pz + tip[2]) / 2 + 0.018)])
                    faces.append((base, base + 1, base + 2, base + 3))
        add_mesh("pot palm", points, faces, materials["frond"])

    def hump(a, b):
        """Yellow and black speed bump between two plan points."""
        (x1, y1), (x2, y2) = ground(*a), ground(*b)
        run, turn = math.hypot(x2 - x1, y2 - y1), math.atan2(y2 - y1, x2 - x1)
        count = round(run / 0.45)
        for i in range(count):
            t = (i + 0.5) / count
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            for wide, high in ((0.36, 0.36), (0.24, 0.385)):
                box("yellow" if i % 2 else "iron", x, y, turn, run / count - 0.02, wide, 0.3, high)
            box("red", x, y, turn, 0.09, 0.37, 0.33, 0.35)

    def cover(px, py, wide, deep, turn=0.0):
        x, y = ground(px, py)
        box("cover edge", x, y, turn, wide + 0.08, deep + 0.08, 0.3, 0.328)
        box("cover", x, y, turn, wide, deep, 0.3, 0.334)

    def disc(line, along, up, radius, material, out):
        points = []
        for i in range(24):
            a = math.tau * i / 24
            x, y = line.at(along + radius * math.cos(a), out)
            points.append((x, y, up + radius * math.sin(a)))
        add_mesh("disc", points, [tuple(range(24))], materials[material])

    # ------------------------------------------------ gate 3 to Block E's front
    flat("new paving", "paving", 0.312, ((646, 136), (707, 124), (724, 203), (705, 201), (690, 159), (627, 164)))
    flat("new paving", "paving", 0.313, ((608, 44), (627, 40), (646, 137), (628, 164)))
    court = Line(*COURT_WALL, (590, 100))
    court.panels(0, 4.9)
    court.hedge(0.2, 4.7)
    court.falls(5.0, 12.4, 3)
    court.panels(12.5, court.long)
    court.hedge(12.7, court.long - 0.3)
    for along in (3.4, 13.6, 16.6):
        x, y = court.at(along, 0.55)
        plant(palms[int(along) % 2], x, 0.3, -y, 0.62)
    disc(court, 12.05, 2.1, 0.09, "frame", 0.475)
    hump((641, 128), (612, 136))
    # Block C's side of the gate: a panel wall over a long planter.
    gate_side = Line((589, 22), (595, 62), (620, 40))
    gate_side.panels(0, gate_side.long, 2.2, lit=False)
    gate_side.box("granite", 0.2, gate_side.long - 0.2, 0.25, 0.85, 0.6, 0.8)
    gate_side.green(0.3, gate_side.long - 0.3, 0.6, 0.85, 0.5)
    for spot in ((606, 60, 2.0, 1.2), (603, 95, 1.4, 1.0), (618, 150, 1.5, 1.1), (668, 149, 1.7, 0.7), (655, 146, 1.4, 0.8), (703, 215, 1.4, 1.0), (708, 236, 1.6, 0.9)):
        cover(*spot, court.turn)

    # ------------------------------------------------ past Block E's front and round the corner
    passage = Line(*PASSAGE_WALL, (655, 160))
    passage.panels(0, passage.long)
    disc(passage, passage.long - 2.2, 1.95, 0.24, "red", 0.13)
    disc(passage, passage.long - 2.2, 1.95, 0.19, "frame", 0.135)
    disc(passage, passage.long - 2.2, 1.95, 0.15, "red", 0.14)
    hump((674, 131), (678, 157))
    nook = Line(*NOOK_WALL, (690, 170))
    # The corner: lit slots in the wall behind a curved bench of planting, a pot at each end.
    nook.box("post", 0, 4.6, 0.25, 2.45, -0.05, 0.12)
    nook.box("brown", 0, 4.6, 2.43, 2.6, 0, 0.3)
    for i in range(5):
        u = 0.25 + i * 1.02
        nook.box("panel", u - 0.25, u + 0.2, 0.25, 2.45, 0.08, 0.2)
        if i < 4:
            nook.box("ribs", u + 0.2, u + 0.77, 0.9, 2.3, 0.03, 0.08)
            nook.downlight(u + 0.48, 2.36, 0.16, 16)
    centre, sweep = nook.at(-0.9, 0.0), []
    for i in range(13):  # Concave towards the drive: near the wall in the middle, out at the ends.
        t = i / 12
        sweep.append((0.5 + 3.8 * t, 0.75 + 0.75 * (2 * t - 1) ** 2))
    for (u1, o1), (u2, o2) in zip(sweep, sweep[1:]):
        (xa, ya), (xb, yb) = nook.at(u1, o1), nook.at(u2, o2)
        run, turn = math.hypot(xb - xa, yb - ya), math.atan2(yb - ya, xb - xa)
        box("granite", (xa + xb) / 2, (ya + yb) / 2, turn, run + 0.05, 0.14, 0.25, 0.8)
        box("coping", (xa + xb) / 2, (ya + yb) / 2, turn, run + 0.06, 0.3, 0.8, 0.86)
        nook.box("soil", u1, u2, 0.6, 0.74, o1 / 2, o1)
        for out in (0.3, 0.75):
            if out < o1:
                nook.green(u1, u2, out, 0.74, 0.62, 0.32)
    potted(*nook.at(0.35, 2.0), size=1.25)
    potted(*nook.at(4.75, 1.5), size=1.2)
    # The round mirror, for seeing round the corner.
    nook.box("iron", 0.97, 1.03, 0.3, 2.0, 1.1, 0.06)
    disc(nook, 1.0, 2.05, 0.46, "orange", 1.15)
    disc(nook, 1.0, 2.05, 0.40, "mirror", 1.17)
    nook.panels(4.7, 7.2)
    nook.box("sign", 5.55, 6.35, 1.62, 1.86, 0.1, 0.03)
    x, y = nook.at(5.95, 0.125)
    words("DRIVE WAY", 0.13, place(x, 1.74, -y), nook.facing)
    nook.falls(7.3, 11.6, 2, reach=0.6)
    nook.panels(11.7, nook.long)
    nook.box("granite", 11.8, nook.long, 0.25, 0.62, 1.05, 0.16)
    nook.box("soil", 11.8, nook.long, 0.25, 0.56, 0.6, 0.9)
    nook.green(11.9, nook.long - 0.1, 0.6, 0.56, 0.6, 0.4)
    hump((696, 190), (720, 184))
    x, y = ground(724, 236)
    car(x, y, nook.turn, "aeb4ba")

    # ------------------------------------------------ the lane opposite Blocks E and D
    flat("lane verge", "paving", 0.314, ((733, 262), (752, 262), (766, 300), (757, 345), (742, 381), (727, 372), (707, 300)))
    x, y = -12.6, 41.0
    box("iron", x, y, 0, 0.07, 0.07, 0.3, 2.2)
    for radius, material, out in ((0.46, "orange", 0.0), (0.4, "mirror", 0.03)):
        add_mesh("disc", [(x - 0.05 - out, y + radius * math.cos(math.tau * i / 24), 2.25 + radius * math.sin(math.tau * i / 24)) for i in range(24)], [tuple(range(24))], materials[material])

    # ------------------------------------------------ Block E's closed rooms and planters
    E = "E ground"
    front, flank = Line(*E_FRONT, (655, 120), E), Line(*E_FLANK, (740, 230), E)
    inner = Line((628, 165), (640, 250), (600, 210), E)
    first = 9.9  # Rooms begin here on the lane side; before it the driveway comes out.
    front.box("wall stone", 0, front.long, 0.25, BASE + 0.02, -0.12, 0.24)
    flank.box("wall stone", first, flank.long, 0.25, BASE + 0.02, -0.12, 0.24)
    inner.box("E plaster", 0, inner.long, 0.25, BASE + 0.02, -0.12, 0.24)
    for along in (12.2, 15.6, 19.0, 22.6, 25.6):
        flank.window(along, 1.3, lit=along in (15.6, 25.6))
    for along in (3.6, 9.0):
        front.window(along, 2.4)
    for along in (10.8, 17.3, 24.1):
        flank.downlight(along, 2.85, 0.12, 60)
    flank.box("cream ribs", flank.long - 0.5, flank.long + 0.02, 0.9, BASE, 0.03, 0.12)
    front.box("cream ribs", -0.02, 0.6, 0.9, BASE, 0.03, 0.12)
    for line, a, b, deep in ((flank, 10.4, flank.long + 0.5, 0.6), (front, 0.4, front.long, 0.8)):
        line.box("slate", a, b, 0.25, 1.0, deep / 2, deep)
        line.box("soil", a + 0.1, b - 0.1, 0.99, 1.02, deep / 2, deep - 0.2)
        line.green(a + 0.1, b - 0.1, deep / 2, 1.0, 0.42, 0.36)

    # ------------------------------------------------ Block E's open parking level and its driveway
    turn = Line(*E_LANE, (650, 400), E).turn

    def under(material, u1, u2, v1, v2, low, high):
        x, y = ground(*lane_side((u1 + u2) / 2, (v1 + v2) / 2))
        box(material, x, y, turn, u2 - u1, v2 - v1, low, high, E)

    def surface(name, material, up, corners):
        flat("E " + name, material, up, [lane_side(*c) for c in corners])

    under("coping", 0.3, 25.6, 0.0, 11.2, 0.25, FLOOR - 0.012)
    surface("bays", "bay floor", FLOOR, ((0.1, 0.05), (25.5, 0.05), (26.5, 10.4), (14.4, 11.3), (1.2, 11.5)))
    surface("driveway", "octagons", FLOOR + 0.006, ((1.0, 5.6), (25.95, 5.6), (26.3, 9.7), (1.2, 9.7)))
    for a, b, c, d in ((0.75, -1.4, 5.5, 9.8), (26.05, 28.3, 5.5, 9.8)):  # Slopes of dark setts at both ends.
        points = [(*ground(*lane_side(u, v)), up) for u, v, up in ((a, c, FLOOR + 0.008), (b, c, 0.318), (b, d, 0.318), (a, d, FLOOR + 0.008))]
        add_mesh("E slope", points if b < a else points[::-1], [(0, 1, 2, 3)], materials["setts"])
    under("white", 0.3, 25.5, 0.1, 10.5, BASE - 0.12, BASE - 0.02)
    under("white", 1.4, 14.5, 10.5, 11.3, BASE - 0.12, BASE - 0.02)
    posts = (0.55, 5.4, 10.3, 15.2, 20.2, 25.15)
    for u in posts:
        for v in (0.4, 5.1):
            under("white", u - 0.3, u + 0.3, v - 0.3, v + 0.3, FLOOR, BASE)
            under("skirt", u - 0.32, u + 0.32, v - 0.32, v + 0.32, FLOOR, FLOOR + 0.18)
        if u < 14:
            under("white", u + 0.6, u + 1.2, 10.7, 11.3, FLOOR, BASE)
        under("white", u - 0.16, u + 0.16, 0.2, 10.4, BASE - 0.5, BASE - 0.1)
        under("sign", u - 0.18, u + 0.18, 2.6, 3.0, BASE - 0.44, BASE - 0.2)
    for v in (0.4, 5.1, 10.2):
        under("white", 0.4, 25.4, v - 0.16, v + 0.16, BASE - 0.51, BASE - 0.11)
    for u in (2.9, 7.8, 12.7, 17.7, 22.7):
        for v, power in ((2.7, 22), (7.7, 34)):
            under("tube", u - 0.6, u + 0.6, v - 0.05, v + 0.05, BASE - 0.19, BASE - 0.13)
            x, y = ground(*lane_side(u, v))
            lamp("AREA", place(x, BASE - 0.24, -y), power, (0.95, 0.97, 1.0), size=1.2)["E"] = True
    # Low walls behind the bays, with a planter in front, open where cars come out.
    lane = Line(*E_LANE, (650, 400), E)
    for a, b in zip(posts, posts[1:]):
        lane.box("slate", a + 0.4, b - 0.4, 0.25, 0.95, 0.35, 0.7)
        lane.box("soil", a + 0.5, b - 0.5, 0.94, 0.97, 0.35, 0.5)
        lane.green(a + 0.5, b - 0.5, 0.36, 0.95, 0.45, 0.5)
    for u in posts[1:-1]:
        lane.box("cream brick", u - 0.32, u + 0.32, 0.25, BASE, -0.05, 0.2)

    # The lobby on the inner side: ribbed cream stone, a white sliding door in a dark frame.
    v = 10.35
    for a, b in ((14.4, 16.6), (19.6, 21.2), (22.7, 26.2)):
        under("cream ribs", a, b, v, v + 0.2, FLOOR, BASE - 0.1)
        under("black tile", a, b, v - 0.02, v, FLOOR, FLOOR + 0.12)
    under("cream ribs", 21.2, 22.7, v, v + 0.2, FLOOR, FLOOR + 0.9)
    under("cream ribs", 21.2, 22.7, v, v + 0.2, FLOOR + 2.0, BASE - 0.1)
    under("pane", 21.2, 22.7, v + 0.08, v + 0.1, FLOOR + 0.9, FLOOR + 2.0)
    for u in (21.2, 21.92, 22.63):
        under("frame", u, u + 0.07, v - 0.02, v + 0.12, FLOOR + 0.9, FLOOR + 2.0)
    under("black tile", 16.6, 19.6, v - 0.04, v + 0.2, FLOOR + 2.15, BASE - 0.1)
    for u in (16.6, 19.45):
        under("black tile", u, u + 0.15, v - 0.04, v + 0.2, FLOOR, FLOOR + 2.15)
    under("clear", 16.75, 19.45, v + 0.08, v + 0.09, FLOOR + 0.05, FLOOR + 2.12)
    for u in (16.75, 17.42, 18.06, 18.72, 19.37):
        under("frame", u, u + 0.08, v + 0.03, v + 0.13, FLOOR, FLOOR + 2.15)
    for low in (FLOOR, FLOOR + 2.07):
        under("frame", 16.75, 19.45, v + 0.03, v + 0.13, low, low + 0.08)
    surface("lobby", "veined", FLOOR + 0.012, ((15.0, v + 0.1), (22.0, v + 0.1), (22.0, 15.6), (15.0, 15.6)))
    under("white", 14.9, 22.1, 15.6, 15.8, FLOOR, BASE)
    under("white", 22.0, 22.2, v, 15.7, FLOOR, BASE)
    under("white", 14.8, 15.0, v + 0.8, 15.7, FLOOR, BASE)
    under("white", 14.9, 22.1, v + 0.2, 15.7, BASE - 0.12, BASE - 0.03)
    under("black tile", 20.3, 21.4, 15.55, 15.62, FLOOR, FLOOR + 2.1)
    under("steel", 16.0, 17.0, 15.55, 15.62, FLOOR, FLOOR + 2.05)
    x, y = ground(*lane_side(18.4, 13))
    lamp("AREA", place(x, BASE - 0.2, -y), 40, (1, 0.96, 0.9), size=1.6)["E"] = True

    # Block C's open parking, as far as it shows from the way in.
    C = "C ground"
    corners = [(445, 122), (595, 70), (608, 135), (528, 160), (538, 255), (495, 270)]
    middle = (565, 118)
    for a, b, open_side in ((0, 1, False), (1, 2, True), (2, 3, True), (3, 4, False), (4, 5, False), (5, 0, False)):
        line = Line(corners[a], corners[b], middle, C)
        if open_side:
            bays = max(1, round(line.long / 4.4))
            for i in range(bays + 1):
                u = 0.4 + i * (line.long - 0.8) / bays
                line.box("white", u - 0.3, u + 0.3, 0.3, BASE, 0.45, 0.6)
                line.box("skirt", u - 0.32, u + 0.32, 0.3, 0.5, 0.45, 0.64)
            line.box("white", 0, line.long, BASE - 0.5, BASE, 0.45, 0.35)
        else:
            line.box("E plaster", 0, line.long, 0.25, BASE + 0.02, 0.12, 0.24)
    flat("C floor", "bay floor", 0.42, ((594, 72), (606.5, 134), (528, 159), (505, 160), (505, 103)))
    flat("C ceiling", "white", BASE - 0.06, ((594, 72), (606.5, 134), (528, 159), (505, 160), (505, 103)))
    back = Line((505, 100), (505, 172), middle, C)
    back.box("white", 0, back.long, 0.3, BASE, 0.0, 0.2)
    for px, py in ((582, 90), (588, 122), (560, 100), (563, 134), (532, 122)):
        x, y = ground(px, py)
        box("tube", x, y, 0, 1.2, 0.1, BASE - 0.13, BASE - 0.07, C)
        lamp("AREA", place(x, BASE - 0.2, -y), 34, (0.95, 0.97, 1.0), size=1.2)["C"] = True
    way = Line((595, 70), (608, 135), middle).turn
    for px, py, tone in ((585, 82, "7e1f22"), (590, 103, "e9ebee"), (556, 92, "24324a"), (560, 128, "8d9299"), (537, 134, "e6e8ea")):
        x, y = ground(px, py)
        car(x, y, way + math.pi / 2, tone, 0.42)

    # What is parked under Block E.
    def parked(u, v, way, tone):
        x, y = ground(*lane_side(u, v))
        car(x, y, turn + way, tone, FLOOR)

    for u, tone in ((2.9, "1c2f8c"), (6.6, "20252c"), (9.1, "e9ebee"), (13.8, "8d9299"), (16.4, "24324a"), (21.4, "7e1f22"), (24.0, "e6e8ea")):
        parked(u, 2.9, math.pi / 2 + (math.pi if int(u) % 3 == 0 else 0), tone)
    for i, u in enumerate((3.6, 4.4, 5.2, 7.9, 8.7, 9.5, 12.4, 13.2)):
        x, y = ground(*lane_side(u, 10.4))
        bike(x, y, turn + math.pi / 2 + choose.uniform(-0.15, 0.15), FLOOR, ("iron", "bike", "iron", "blue")[i % 4])

    # ------------------------------------------------ the temple and the path up to it
    for k in range(3):
        path = Line((629, 179), (597, 179), (612, 165))
        path.box("black tile", 0.4, 6.0, 0.25, 0.43 + k * 0.13, -k * 0.34, 0.36)
    flat("temple path", "path", 0.69, ((597, 182), (629, 182), (632, 219), (597, 219)))
    deep = Line((597, 180), (597, 219), (580, 200))
    deep.box("dark stone", 0, deep.long, 0.25, 0.685, -0.05, 0.12)
    flat("temple runner", "runner", 0.697, ((608.8, 182.4), (615.4, 182.4), (615.4, 218), (608.8, 218)))
    for py in (197, 209):  # Benches along the wall, looking over the lawn.
        bench = Line((626, py - 4.2), (626.6, py + 4.2), (600, py))
        for i in range(4):
            bench.box("bench wood", 0, 1.68, 1.12, 1.16, 0.08 + i * 0.12, 0.1)
        for i in range(4):
            bench.box("bench wood", 0, 1.68, 1.22 + i * 0.12, 1.31 + i * 0.12, -0.02 - i * 0.025, 0.035)
        for along in (0.12, 1.56):
            bench.box("iron", along - 0.03, along + 0.03, 0.69, 1.12, 0.05, 0.05)
            bench.box("iron", along - 0.03, along + 0.03, 0.69, 1.12, 0.45, 0.05)
            bench.box("iron", along - 0.03, along + 0.03, 1.1, 1.36, 0.42, 0.05)
            bench.box("iron", along - 0.03, along + 0.03, 1.33, 1.38, 0.22, 0.45)
    for px, py, size in ((601, 191, 1.1), (625, 191, 1.2), (625, 203, 1.0), (625, 215, 1.0), (601, 215, 0.95)):
        potted(*ground(px, py), 0.69, size)
    for px, py, size in ((595, 176, 1.2), (630, 174, 1.2)):
        potted(*ground(px, py), 0.32, size)
    # Twin lanterns beside the path.
    for px, py in ((595, 199), (595, 217)):
        x, y = ground(px, py)
        box("iron", x, y, 0, 0.09, 0.09, 0.3, 3.1)
        box("iron", x, y, turn, 0.9, 0.05, 3.0, 3.05)
        for side in (-0.42, 0.42):
            lx, ly = x + math.cos(turn) * side, y + math.sin(turn) * side
            box("iron", lx, ly, turn, 0.24, 0.24, 3.42, 3.47)
            box("lantern", lx, ly, turn, 0.19, 0.19, 3.1, 3.42)
            lamp("POINT", place(lx, 3.27, -ly), 90, (1, 0.86, 0.72), shadow_soft_size=0.12)
    # Hedge round the lawn, and red posts with an angular black railing towards Block E's driveway.
    for a, b in (((579, 184), (581, 250)), ((594, 184), (579, 184))):
        edge = Line(a, b, (560, 260) if a[0] == 579 else (590, 170))
        edge.box("kerb", 0, edge.long, 0.25, 0.55, 0.1, 0.14)
        edge.green(0.1, edge.long - 0.1, -0.25, 0.5, 0.6, 0.38)
    fence = Line((581, 251.5), (601, 250), (590, 270))
    fence.box("kerb", 0, fence.long, 0.25, 0.8, 0, 0.2)
    for i in range(3):
        u = i * fence.long / 2
        fence.box("red post", u - 0.14, u + 0.14, 0.25, 2.0, 0, 0.28)
    for up in (0.95, 1.75):
        fence.box("iron", 0, fence.long, up, up + 0.05, 0, 0.05)
    for i in range(11):
        a, b = (i + 0.2) / 11 * fence.long, (i + choose.choice((0.1, 0.9, 1.2))) / 11 * fence.long
        (x1, y1), (x2, y2) = fence.at(a), fence.at(min(b, fence.long))
        d = ((x2 - x1), (y2 - y1), 0.8)
        points = [(x + ox, y + oy, up) for x, y, up in ((x1, y1, 0.95), (x2, y2, 1.75)) for ox, oy in ((-0.015, -0.015), (0.015, -0.015), (0.015, 0.015), (-0.015, 0.015))]
        add_mesh("fence bar", points, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], materials["iron"])
    x, y = ground(588, 234)
    plant(palms[0], x, 0.45, -y, 0.8)

    # ------------------------------------------------ Block F's own drives: covers, tanks, cars and signs
    for x, y, wide, deep in ((-14.5, 16.0, 1.4, 0.9), (-13.0, 16.0, 1.4, 0.9), (6.5, 14.6, 1.6, 0.8), (18.6, 16.2, 1.3, 0.9), (20.1, 16.2, 1.3, 0.9), (-20.6, 21.0, 1.5, 0.9)):
        box("cover edge", x, y, 0, wide + 0.08, deep + 0.08, 0.3, 0.345)
        box("cover", x, y, 0, wide, deep, 0.3, 0.35)

    for (owner, name), parts in groups.items():
        fine = name in ("iron", "glow", "frame", "clear", "red", "sign", "tube", "lantern", "pane", "lit room", "mosaic", "bench wood", "steel")
        boxes(f"{'fine ' if fine and owner == "around" else ''}{owner} {name}", parts, materials[name], name == "lit room")
