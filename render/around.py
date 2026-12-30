"""What stands round Block F, from the user's photos and videos: the lit wall inside gate 3, the way
past Block E to the lane between E and D, the temple path, and Block E's open ground floor.

Places are pixels on the site plan (see gate3.ground), turned into metres on the ground.
"""
import math
import random

from gate3 import LANE_SIDE, LONGER, by_side, ground, ground_back
from walls import CARS as GARDEN_WALL

BASE = 3.0  # Where Block E's flats begin; below it the parking level is open.
FLOOR = 0.46
E_LANE, E_FLANK, E_FRONT = LANE_SIDE[::-1], ((705, 295), (690, 160)), ((690, 160), (628, 165))
COURT_WALL = ((632, 47), (649, 136))  # From gate 3 to Block E's front.
PASSAGE_WALL = ((649, 136), (720, 121.4))  # Along the way past Block E's front.
# Speed breakers, wall end first: inside gate 3, past Block E's front, and beside Block E before the mirror corner.
BREAKERS = (((643.6, 135.2), (625.1, 140.4)), ((663, 133), (667, 158)), ((726.5, 178), (697.5, 183.5)),
            ((416.6, 206.4), (427, 227.4)), ((441, 170), (462, 164)))  # Then the two by the lake wall: at Block B's corner and before the curve beside Block C.
NOOK_WALL = ((720, 121.4), (737.5, 203))  # Where that way turns into the lane, 8 m from Block E's wall (the user's measure and photo of 29 December).
# The ramp under Block E, "Parking for Block D, E, F": plan x from and to, then y at the top and at the end.
RAMP = (565, 580.5, 185, 250.5)  # The drive between its wall and Block C is about 5 m wide (the user's photo of 29 December).
# The lawn beside it, with the corner towards the temple left out, and the paved court round the temple
# (measured on the user's photo from Block E's roof); each as two four-sided pieces.
LAWN = (((587.9, 197), (608, 197), (608, 227.5), (587.9, 227.5)), ((587.9, 227.5), (596.5, 227.5), (596.5, 249.5), (587.9, 249.5)))
COURT = (((613.5, 182), (629.5, 182), (637.6, 250), (613.5, 254)), ((600, 231), (613.5, 231), (613.5, 254), (600, 256.4)))
WAYS = [[ground(*p) for p in area] for area in (
    ((612, 52), (641, 138), (720, 121.4), (737.5, 203), (756, 201.6), (779, 262), (790, 290), (740, 300), (705, 300), (690, 160), (628, 165), (590, 160)),
    ((550, 166), (642, 180), (642, 254), (552, 262)), )] + [[by_side(-21, 0), by_side(-21, 14), by_side(-13.4, 13.4), GARDEN_WALL[0], GARDEN_WALL[1], (-31, -5), (-28, 8), by_side(0, 0)]]  # The last is the square between Blocks C, E and F.


def basement():
    """The open ramp down to the basement, to be cut out of the paving; anticlockwise."""
    west, east, top, end = RAMP
    return [ground(*p) for p in ((west, end), (east, end), (east, top), (west, top))]


def lane_side(u, v):
    """Metres along Block E's side facing Block F, and in under the block, as plan pixels. The end by Block C is at -LONGER."""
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

    def crossed(line, a, b, low, high, out):
        """Slanting bars between two rails, no two gaps alike."""
        count = round((b - a) / 0.42)
        for i in range(count):
            lean = choose.choice((-0.35, -0.15, 0.2, 0.4))
            u = a + (i + 0.5) * (b - a) / count
            (x1, y1), (x2, y2) = line.at(max(a, u - lean / 2), out), line.at(min(b, u + lean / 2), out)
            points = [(x + ox, y + oy, up) for x, y, up in ((x1, y1, low), (x2, y2, high)) for ox, oy in ((-0.015, -0.015), (0.015, -0.015), (0.015, 0.015), (-0.015, 0.015))]
            add_mesh("fence bar", points, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], materials["iron"])

    def under_block_c():
        """The drive straight through under Block C, from the temple court to the lane by the lake."""
        way = Line((536, 197), (468, 197), (500, 150), C)
        for u in (2.6, 6.4, 10.2):  # Arrow heads on the floor, pointing to the lake.
            for side in (-1, 1):
                points = [way.at(u + d, side * o) for d, o in ((0.75, 0.0), (0.0, 0.75), (-0.16, 0.75), (0.55, 0.0))]
                area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(points, points[1:] + points[:1]))
                add_mesh("C arrow", [(*p, 0.428) for p in (points if area > 0 else points[::-1])], [(0, 1, 2, 3)], materials["frame"])
        for u in (4.4, 8.8):
            across = Line(ground_back(*way.at(u, -6)), ground_back(*way.at(u, 6)), (560, 197), C)
            across.box("white", 0, across.long, BASE - 0.5, BASE - 0.08, 0, 0.35)
        across = Line((534.5, 186), (536, 207), (560, 197), C)
        across.box("red", 0, across.long, BASE - 0.62, BASE - 0.54, -0.5, 0.08)
        across.box("sign", across.long / 2 - 0.45, across.long / 2 + 0.45, BASE - 0.4, BASE - 0.14, -0.1, 0.04)
        x, y = across.at(across.long / 2, -0.07)
        words("DRIVE WAY", 0.14, place(x, BASE - 0.27, -y), across.facing)["C"] = True
        face = Line((528, 160), (538, 255), (570, 200), C)
        for radius, material, out in ((0.27, "frame", -0.12), (0.25, "red", -0.11)):
            disc(face, 4.95, 1.85, radius, material, out)
        x, y = face.at(4.95, -0.1)
        words("SPEED", 0.13, place(x, 1.88, -y), face.facing)
        for px, py, size in ((537, 180.5, 1.15), (537.6, 184.5, 1.0), (539.5, 199, 1.0), (540.5, 207, 1.1), (463, 184, 1.1), (471, 208, 1.1)):
            potted(*ground(px, py), 0.32, size)
        stand = way.turn + math.pi / 2
        for px, py, tone in ((522, 174, "e9ebee"), (507, 173, "20252c"), (491, 174, "8d9299"), (524, 220, "24324a"), (507, 220, "e6e8ea"), (491, 219, "8d9299"), (526, 241, "7e1f22"), (505, 243, "e9ebee")):
            car(*ground(px, py), stand + (math.pi if py > 200 else 0), tone, 0.42)
        for px, py in ((520, 197), (500, 197), (480, 197), (515, 235)):
            x, y = ground(px, py)
            box("tube", x, y, way.turn, 1.2, 0.1, BASE - 0.13, BASE - 0.07, C)
            lamp("AREA", place(x, BASE - 0.2, -y), 34, (0.95, 0.97, 1.0), size=1.2)["C"] = True

    def basement_ramp():
        """Between Block C's drive and the lawn: open to the sky, under beams, down beneath Block E."""
        west, east, top, end = RAMP
        half, deep = west + (east - west) * 0.36, -2.6  # The pink bricks take the wider part, on the lawn's side.
        for name, material, x1, x2 in (("setts", "setts", west, half), ("brick", "pink", half, east)):
            points = [(*ground(px, py), up) for px, py, up in ((x1, top, 0.31), (x2, top, 0.31), (x2, end - 8, deep), (x1, end - 8, deep))]
            low = [(*ground(px, py), deep) for px, py in ((x1, end - 8), (x2, end - 8), (x2, end), (x1, end))]
            add_mesh("ramp " + name, points + low, [(3, 2, 1, 0), (7, 6, 5, 4)], materials[material])
        sides = Line((west, top), (west, end), (half, 220)), Line((east, top), (east, end), (half, 220))
        for side in sides:
            side.box("E plaster", 0, side.long + 0.1, deep, 0.95, -0.1, 0.24)
            side.box("coping", -0.05, side.long + 0.1, 0.95, 1.03, -0.1, 0.3)
            for i in range(5):  # Brick posts on the garden's side, thin black ones on the drive's, with a railing of crossing bars.
                u, half_wide = 0.4 + i * (side.long - 0.8) / 4, 0.17 if side is sides[1] else 0.04
                side.box("red brick" if side is sides[1] else "iron", u - half_wide, u + half_wide, 1.0, 2.4 if side is sides[1] else 1.92, -0.1, half_wide * 2)
                if side is sides[1]:
                    side.box("iron", u - 0.2, u + 0.2, 2.4, 2.47, -0.1, 0.4)
            for up in (1.12, 1.86):
                side.box("iron", 0.4, side.long - 0.4, up, up + 0.05, -0.1, 0.05)
            crossed(side, 0.4, side.long - 0.4, 1.14, 1.88, -0.1)
        for u in (6.2, 9.0):  # Vents of the basement in the garden's wall.
            sides[1].box("shade", u, u + 2.2, -0.75, -0.2, 0.02, 0.03)
            for k in range(6):
                sides[1].box("iron", u, u + 2.2, -0.72 + k * 0.09, -0.68 + k * 0.09, 0.05, 0.05)
        corner = Line((west - 4.5, top - 2), (west - 0.5, top - 2), (half, 170))  # A black planter and a pot at the mouth.
        corner.box("black tile", 0, corner.long, 0.25, 0.9, -0.55, 1.1)
        corner.box("soil", 0.06, corner.long - 0.06, 0.89, 0.92, -0.55, 0.95)
        corner.green(0.1, corner.long, -0.5, 0.9, 0.7, 0.4)
        potted(*ground(west - 3, top - 6), 0.32, 1.25)
        foot = Line((west, end), (east, end), (half, 220))
        foot.box("black tile", 0, foot.long, deep, 0.3, -0.1, 0.2)
        foot.box("E plaster", -0.2, foot.long + 0.2, -0.35, 0.95, -0.02, 0.3)
        for i in range(17):  # The gate at the bottom.
            u = 0.1 + i * (foot.long - 0.2) / 16
            foot.box("iron", u - 0.02, u + 0.02, deep, -0.4, 0.12, 0.04)
        for up in (deep + 0.1, -1.5, -0.45):
            foot.box("iron", 0, foot.long, up, up + 0.05, 0.12, 0.05)
        foot.box("sign", 0.35, foot.long - 0.35, 0.1, 0.5, 0.14, 0.04)
        x, y = foot.at(foot.long / 2, 0.17)
        words("PARKING FOR BLOCK D, E, F", 0.15, place(x, 0.3, -y), foot.facing)
        x, y = ground(half, end - 6)
        lamp("POINT", place(x, -0.6, -y), 60, (1, 0.92, 0.8), shadow_soft_size=0.15)
        mouth = Line((west, top - 1.5), (east, top - 1.5), (half, 170))
        mouth.box("cover edge", 0, mouth.long, 0.3, 0.325, 0, 0.42)
        for i in range(22):
            u = (i + 0.5) * mouth.long / 22
            mouth.box("cover", u - 0.04, u + 0.04, 0.3, 0.332, 0, 0.36)
        # Planting on the drive's side, and three beams across to red posts in the hedge.
        bed = Line((west - 1.2, top + 1), (west - 1.2, 263), (540, 220))  # It runs on, in one line, into Block E's planter.
        bed.box("slate", 0, bed.long, 0.25, 1.0, 0.42, 0.14)
        bed.box("coping", 0, bed.long, 1.0, 1.05, 0.42, 0.2)
        bed.box("soil", 0, bed.long, 0.25, 0.92, 0.1, 0.55)
        bed.box("kerb", 0, bed.long, 0.25, 0.42, 0.6, 0.3)
        bed.green(0.1, bed.long - 0.1, 0.15, 0.92, 0.62, 0.36)
        for i in range(12):  # Red pots in a row at its foot.
            u = 2.2 + i * (bed.long - 3.0) / 11 + choose.uniform(-0.2, 0.2)
            x, y = bed.at(u, 0.72)
            box("red post", x, y, bed.turn, 0.3 if i % 5 else 0.6, 0.28, 0.42, 0.7)
            plant(choose.choice(bushes), x, 0.68, -y, choose.uniform(0.3, 0.5))
        for t in (0.41, 0.69, 0.94):
            py = top + (end - top) * t
            beam = Line((west - 3, py), (east + 0.6, py), (half, 300))
            beam.box("iron", 0, beam.long, 2.5, 2.62, 0, 0.1)
            beam.box("iron", 0.1, 0.2, 0.9, 2.5, 0, 0.1)
            x, y = beam.at(0.3)
            plant(bushes[int(t * 10) % 3], x, 1.9, -y, 1.5)

    def cottage():
        """The house for wet and dry waste past Block C, its two dark doors towards the drive, and the cars beside it."""
        wall = Line(ground_back(*by_side(-13.1, 9.1)), ground_back(*by_side(-7.0, 9.1)), ground_back(*by_side(-10, 2)))
        deep = 3.7
        wall.box("E plaster", 0, wall.long, 0.3, 2.55, -deep / 2, deep)
        wall.box("coping", -0.08, wall.long + 0.08, 0.3, 0.42, -deep / 2, deep + 0.16)
        wall.box("brown", -0.12, wall.long + 0.12, 2.55, 2.67, -deep / 2, deep + 0.24)
        wall.box("shade", 0.1, wall.long - 0.1, 2.67, 2.95, -deep / 2, deep - 0.2)  # Open under the roof.
        for u in (0.15, wall.long / 2, wall.long - 0.15):
            for out in (-0.1, 0.1 - deep):
                wall.box("iron", u - 0.05, u + 0.05, 2.65, 3.0, out, 0.1)
        for a in (0.75, 3.05):
            wall.box("iron", a - 0.06, a + 1.06, 0.42, 2.3, 0.0, 0.1)
            for k in (0, 1):
                wall.box("post", a + 0.02 + k * 0.5, a + 0.48 + k * 0.5, 0.46, 2.26, 0.05, 0.06)
                wall.box("iron", a + 0.02 + k * 0.5, a + 0.48 + k * 0.5, 1.3, 1.36, 0.08, 0.05)
        for low, high, tone, text in ((1.75, 2.12, "waste green", "WET WASTE"), (1.36, 1.73, "waste blue", "DRY WASTE")):
            wall.box(tone, 2.02, 2.8, low, high, 0.0, 0.05)
            x, y = wall.at(2.41, 0.03)
            words(text, 0.1, place(x, (low + high) / 2, -y), wall.facing)
        eaves = [wall.at(u, o) for u, o in ((-0.55, 0.55), (wall.long + 0.55, 0.55), (wall.long + 0.55, -deep - 0.55), (-0.55, -deep - 0.55))]
        ridge = [wall.at(u, -deep / 2) for u in (1.7, wall.long - 1.7)]
        add_mesh("cottage roof", [(*p, 2.95) for p in eaves] + [(*p, 4.15) for p in ridge], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)], materials["clay"])
        for (x1, y1), (x2, y2) in zip(eaves, eaves[1:] + eaves[:1]):
            box("post", (x1 + x2) / 2, (y1 + y2) / 2, math.atan2(y2 - y1, x2 - x1), math.hypot(x2 - x1, y2 - y1) + 0.06, 0.06, 2.86, 2.98)
        car(*by_side(-15.0, 11.3), wall.turn + math.pi / 2, "f0f1f2")
        # The row along the garden wall, noses towards Block E (the user's photo of 29 December).
        (x1, y1), (x2, y2) = GARDEN_WALL
        run, turn = math.hypot(x2 - x1, y2 - y1), math.atan2(y2 - y1, x2 - x1)
        c, s = math.cos(turn), math.sin(turn)
        add_mesh("new paving", [(x, y, 0.3135) for x, y in ((x1 + c * a - s * b, y1 + s * a + c * b) for a, b in ((0, 0.05), (run, 0.05), (run, 5.6), (0, 5.6)))], [(0, 1, 2, 3)], materials["pink"])
        add_mesh("new paving", [(x, y, 0.3105) for x, y in ((x1, y1), (x2, y2), (-32.2, -6.8), (-27.5, -9.5), (-28.5, 9.5), by_side(0, -0.2), by_side(-21, -0.2), ground(498, 271), ground(474, 284), by_side(-10.3, 23), by_side(-13.4, 13.4), by_side(-6.6, 13.4))], [tuple(range(12))], materials["paving"])
        for i in range(6):  # The dense trees behind it.
            along = 1.0 + i * 3.1
            plant(trees[i % 4], x1 + c * along + s * 2.3, 0.2, -(y1 + s * along - c * 2.3), 0.62 + 0.09 * (i * 2 % 3))
        for i, tone in enumerate(("8d9299", "e2dcc4", "1c1d20", "e9ebee", "20252c", "dfe6ec", "2b3138")):
            along, out = run - 1.35 - i * 2.48, 2.45 + choose.uniform(-0.15, 0.15)
            car(x1 + c * along - s * out, y1 + s * along + c * out, turn + math.pi / 2 + choose.uniform(-0.04, 0.04), tone)
        car(*ground(591, 175), wall.turn + math.pi / 2, "1c1d20")  # Across the end of the garden.
        # The speed sign on Block C's corner, and bikes where its wings meet.
        corner = Line((538, 255), (495, 270), (540, 300), "C ground")
        for radius, material, out in ((0.27, "frame", 0.17), (0.25, "red", 0.18)):
            disc(corner, 0.4, 2.0, radius, material, out)
        x, y = corner.at(0.4, 0.19)
        words("SPEED", 0.13, place(x, 2.03, -y), corner.facing)
        for px, py, paint in ((538, 163, "blue"), (542.5, 161.5, "iron"), (547, 160, "bike")):
            bike(*ground(px, py), corner.turn + math.pi / 2, 0.42, paint)

    # ------------------------------------------------ gate 3 to Block E's front
    flat("new paving", "paving", 0.312, ((649, 136), (720, 121.4), (737.5, 203), (705, 201), (690, 159), (627, 164)))
    flat("new paving", "paving", 0.3095, ((735.7, 193), (883, 154.6), (911, 238), (900, 251), (786, 287), (757, 201)))  # Round Block D.
    flat("new paving", "paving", 0.3115, ((704, 200), (737.5, 202), (757, 201), (780, 262), (789, 288), (740, 300), (704, 300)))  # On between Blocks E and D.
    flat("new paving", "paving", 0.313, ((608, 44), (632, 40), (649, 137), (628, 164), (612, 180), (604, 134)))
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
    for breaker in BREAKERS:
        hump(*breaker)
    # Block C's side of the gate: panels and a long planter on the boundary wall beside the lane (the
    # user's video). Nothing stands between the gate and Block C: the drive is open there.
    # It runs on behind Block C to gate 2, with the neighbour's bare concrete wall rising behind it
    # (the user's photos of 28 December).
    # Along Block C it follows the site plan; near gate 3 it opens out to the gate.
    gate_side = Line((557, 63.5), (470, 88), (560, 100))
    bend_side = Line((577.6, 11.3), (557, 63.5), (610, 70))
    flat("new paving", "paving", 0.311, ((578.7, 9.1), (557, 63.5), (470, 88), (464, 79), (427, 84), (433, 130), (445, 124), (587, 70), (596, 50), (588, -4)))
    flat("new paving", "paving", 0.309, ((585, 44), (612, 38), (630, 110), (610, 134), (587, 70)))  # Closes the gap by the corner of Block C.
    for line, first, top in ((gate_side, 0.0, 3.7), (bend_side, 0.2, 3.3)):
        line.panels(first, line.long, 2.2, lit=False)
        line.box("concrete", first - 0.5, line.long + 0.5, 0.0, top, -0.28, 0.3)
        line.box("brown", first + 0.2, line.long - 0.2, 0.42, 0.95, 0.52, 0.72)
        line.box("coping", first + 0.17, line.long - 0.17, 0.95, 1.0, 0.52, 0.78)
        line.box("panel", first + 0.2, line.long - 0.2, 0.25, 0.42, 0.3, 0.3)
        line.green(first + 0.35, line.long - 0.35, 0.5, 0.98, 0.5, 0.42)
        for i in range(round(line.long / 5.4)):
            line.downlight(first + 2.7 + i * 5.4, 1.98, 0.16, 26)
    gate_side.box("concrete", 5.0, 16.0, 3.7, 4.4, -0.28, 0.3)
    for spot in ((606, 60, 2.0, 1.2), (603, 95, 1.4, 1.0), (618, 150, 1.5, 1.1), (668, 149, 1.7, 0.7), (655, 146, 1.4, 0.8), (703, 215, 1.4, 1.0), (708, 236, 1.6, 0.9)):
        cover(*spot, court.turn)

    # ------------------------------------------------ past Block E's front and round the corner
    passage = Line(*PASSAGE_WALL, (655, 160))
    passage.panels(0, passage.long)
    disc(passage, passage.long - 2.2, 1.95, 0.24, "red", 0.13)
    disc(passage, passage.long - 2.2, 1.95, 0.19, "frame", 0.135)
    disc(passage, passage.long - 2.2, 1.95, 0.15, "red", 0.14)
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
    for along in (16.6, 19.4, 22.6, 25.6):
        flank.window(along, 1.3, lit=along in (16.6, 25.6))
    # The white door on the side facing Block D, between pipes dressed as tree trunks (the user's photo of 29 December).
    flank.box("clear", 12.2, 14.2, 0.95, 2.75, 0.1, 0.03)
    flank.box("shade", 12.2, 14.2, 0.95, 2.75, 0.0, 0.26)
    for u in (12.2, 13.2, 14.2):
        flank.box("frame", u - 0.06, u + 0.06, 0.9, 2.8, 0.14, 0.08)
    for low in (0.9, 2.7):
        flank.box("frame", 12.14, 14.26, low, low + 0.1, 0.14, 0.08)
    for u in (11.05, 11.4, 11.75, 14.75, 15.05):
        flank.box("trunk", u - 0.15, u + 0.15, 0.95, BASE - 0.02, 0.22, 0.26)
    for along in (3.6, 9.0):
        front.window(along, 2.4)
    for along in (10.8, 17.3, 24.1):
        flank.downlight(along, 2.85, 0.12, 60)
    flank.box("cream ribs", flank.long - 0.5, flank.long + 0.02, 0.9, BASE, 0.03, 0.12)
    front.box("cream ribs", -0.02, 0.6, 0.9, BASE, 0.03, 0.12)
    for line, a, b, deep in ((flank, 10.4, 17.0, 1.5), (flank, 22.2, flank.long + 0.5, 0.6), (front, 0.4, front.long, 0.8)):
        line.box("slate", a, b, 0.25, 1.0, deep / 2, deep)
        line.box("soil", a + 0.1, b - 0.1, 0.99, 1.02, deep / 2, deep - 0.2)
        for row in (0.45, 1.0) if deep > 1 else (deep / 2,):
            line.green(a + 0.1, b - 0.1, row, 1.0, 0.42, 0.36)
    x, y = flank.at(19.7, 1.25)
    car(x, y, flank.turn, "1c1d20")  # Beside the wall, where the deep planter ends.

    # ------------------------------------------------ Block E's open parking level and its driveway
    turn = Line(*E_LANE, (650, 400), E).turn

    def under(material, u1, u2, v1, v2, low, high):
        x, y = ground(*lane_side((u1 + u2) / 2, (v1 + v2) / 2))
        box(material, x, y, turn, u2 - u1, v2 - v1, low, high, E)

    def surface(name, material, up, corners):
        flat("E " + name, material, up, [lane_side(*c) for c in corners])

    under("coping", 0.3 - LONGER, 25.6, 0.0, 11.2, 0.25, FLOOR - 0.012)
    surface("bays", "bay floor", FLOOR, ((0.1 - LONGER, 0.05), (25.5, 0.05), (26.5, 10.4), (14.4, 11.3), (1.2 - LONGER, 11.5)))
    surface("driveway", "octagons", FLOOR + 0.006, ((1.0 - LONGER, 5.6), (25.95, 5.6), (26.3, 9.7), (1.2 - LONGER, 9.7)))
    for a, b, c, d in ((0.75 - LONGER, -2.8 - LONGER, 5.5, 9.8), (26.05, 28.3, 5.5, 9.8)):  # Slopes of dark setts at both ends.
        points = [(*ground(*lane_side(u, v)), up) for u, v, up in ((a, c, FLOOR + 0.008), (b, c, 0.318), (b, d, 0.318), (a, d, FLOOR + 0.008))]
        add_mesh("E slope", points if b < a else points[::-1], [(0, 1, 2, 3)], materials["paving"])
    # At the end towards Block C: planters of dark granite on both sides of the slope, and trunks for the rain pipes.
    for v1, v2 in ((-0.3, 5.3), (9.95, 11.3)):
        under("slate", -1.35 - LONGER, 0.25 - LONGER, v1, v2, 0.25, 1.0)
        under("coping", -1.4 - LONGER, 0.3 - LONGER, v1 - 0.05, v2 + 0.05, 1.0, 1.05)
        under("soil", -1.2 - LONGER, 0.1 - LONGER, v1 + 0.15, v2 - 0.15, 1.02, 1.07)
        for i in range(round((v2 - v1) / 0.45)):
            for u in (-0.95, -0.25):
                x, y = ground(*lane_side(u - LONGER + choose.uniform(-0.12, 0.12), v1 + 0.35 + i * 0.45))
                plant(choose.choice(bushes), x, 1.02, -y, choose.uniform(0.38, 0.62))
    # Both ways out: a square planter with a tall shrub at each side, and a drain across the threshold (the user's video of 29 December).
    for u, sides in ((-0.75 - LONGER, (5.0, 10.25)), (26.45, (5.1, 10.2))):
        for v in sides:
            if u > 0:
                under("slate", u - 0.4, u + 0.4, v - 0.4, v + 0.4, 0.25, 0.8)
                under("soil", u - 0.33, u + 0.33, v - 0.33, v + 0.33, 0.79, 0.82)
            x, y = ground(*lane_side(u, v))
            plant(bushes[1], x, 0.8 if u > 0 else 1.02, -y, 1.25)
    for u in (0.42 - LONGER, 25.75):
        under("iron", u - 0.13, u + 0.13, 5.6, 9.7, FLOOR, FLOOR + 0.014)
    for v in (0.4, 5.1):
        x, y = ground(*lane_side(0.1 - LONGER, v + 0.1))
        box("trunk", x, y, turn, 0.24, 0.24, 1.0, BASE - 0.05, E)
        x, y = ground(*lane_side(0.12 - LONGER, v + 0.42))
        box("trunk", x, y, turn + 0.3, 0.2, 0.2, 1.0, BASE - 0.05, E)
    under("E plaster", 0.3 - LONGER, 25.5, 0.1, 10.5, BASE - 0.12, BASE - 0.02)
    under("E plaster", 1.4 - LONGER, 14.5, 10.5, 11.3, BASE - 0.12, BASE - 0.02)
    posts = (0.55 - LONGER, 1.7, 5.4, 10.3, 15.2, 20.2, 25.15)
    for u in posts:
        for v in (0.4, 5.1):
            under("E plaster", u - 0.3, u + 0.3, v - 0.3, v + 0.3, FLOOR, BASE)
            under("skirt", u - 0.32, u + 0.32, v - 0.32, v + 0.32, FLOOR, FLOOR + 0.18)
        if u < 14:
            under("white", u + 0.6, u + 1.2, 10.7, 11.3, FLOOR, BASE)
        under("E plaster", u - 0.16, u + 0.16, 0.2, 10.4, BASE - 0.5, BASE - 0.1)
        under("sign", u - 0.18, u + 0.18, 2.6, 3.0, BASE - 0.44, BASE - 0.2)
    for v in (0.4, 5.1, 10.2):
        under("E plaster", 0.4 - LONGER, 25.4, v - 0.16, v + 0.16, BASE - 0.51, BASE - 0.11)
    for u in (-0.4, 3.6, 7.8, 12.7, 17.7, 22.7):
        for v, power in ((2.7, 22), (7.7, 34)):
            under("tube", u - 0.6, u + 0.6, v - 0.05, v + 0.05, BASE - 0.19, BASE - 0.13)
            x, y = ground(*lane_side(u, v))
            lamp("AREA", place(x, BASE - 0.24, -y), power, (0.95, 0.97, 1.0), size=1.2)["E"] = True
    # Low walls behind the bays, with a planter in front, open where cars come out.
    lane = Line((580, 320), (705, 295), (650, 400), E)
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
    corners = [(445, 122), (587, 70), (608, 135), (528, 160), (538, 255), (495, 270)]
    middle = (565, 118)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)):
        line = Line(corners[a], corners[b], middle if a < 3 else (500, 200), C)
        bays = max(1, round(line.long / 4.4))
        for i in range(bays + 1):
            u = 0.4 + i * (line.long - 0.8) / bays
            line.box("E plaster", u - 0.3, u + 0.3, 0.3, BASE, 0.45, 0.6)
            line.box("coping", u - 0.32, u + 0.32, 0.3, 0.55, 0.45, 0.64)
            if a != 1 and 0 < i < bays:  # The rain pipes are dressed as tree trunks, on a step of the pillar.
                line.box("E plaster", u - 0.3, u + 0.3, 0.3, 1.5, 0.1, 0.4)
                line.box("trunk", u - 0.16, u + 0.16, 1.5, BASE - 0.35, 0.02, 0.3)
                line.box("trunk", u - 0.22, u + 0.22, BASE - 0.6, BASE - 0.35, 0.1, 0.5)
        line.box("E plaster", 0, line.long, BASE - 0.5, BASE, 0.45, 0.35)
    lane_wall = Line(corners[0], corners[1], middle, C)
    for i, tone in enumerate(("8d9299", None, "20252c", "e9ebee", None, "7e1f22")):  # Seen from the lane behind Block C.
        u = 2.6 + i * (lane_wall.long - 5.2) / 5
        if tone:
            car(*lane_wall.at(u, 3.3), lane_wall.turn + math.pi / 2, tone, 0.42)
        else:
            for k in (-0.9, 0.0, 0.9):
                bike(*lane_wall.at(u + k, 1.5), lane_wall.turn + math.pi / 2 + choose.uniform(-0.12, 0.12), 0.42, ("iron", "bike", "blue")[int(k) + 1])
    flat("C floor", "bay floor", 0.42, ((586, 72), (606.5, 134), (528, 159), (505, 160), (505, 103)))
    flat("C ceiling", "white", BASE - 0.06, ((586, 72), (606.5, 134), (528, 159), (505, 160), (505, 103)))
    wing = ((447, 123), (505, 103), (505, 160), (527.5, 160.5), (537, 254), (496, 268.5))
    flat("C wing floor", "bay floor", 0.42, wing)
    flat("C wing ceiling", "white", BASE - 0.06, wing)
    under_block_c()
    back = Line((505, 100), (505, 150), middle, C)
    back.box("white", 0, back.long, 0.3, BASE, 0.0, 0.2)
    for px, py in ((576, 92), (586, 122), (560, 100), (563, 134), (532, 122)):
        x, y = ground(px, py)
        box("tube", x, y, 0, 1.2, 0.1, BASE - 0.13, BASE - 0.07, C)
        lamp("AREA", place(x, BASE - 0.2, -y), 34, (0.95, 0.97, 1.0), size=1.2)["C"] = True
    way = Line((587, 70), (608, 135), middle).turn
    for px, py, tone in ((578, 85, "7e1f22"), (584, 105, "e9ebee"), (556, 92, "24324a"), (560, 128, "8d9299"), (537, 134, "e6e8ea")):
        x, y = ground(px, py)
        car(x, y, way + math.pi / 2, tone, 0.42)

    # What is parked under Block E.
    def parked(u, v, way, tone):
        x, y = ground(*lane_side(u, v))
        car(x, y, turn + way, tone, FLOOR)

    for u, tone in ((-0.2, "8d9299"), (3.5, "1c2f8c"), (6.6, "20252c"), (9.1, "e9ebee"), (13.8, "8d9299"), (16.4, "24324a"), (21.4, "7e1f22"), (24.0, "e6e8ea")):
        parked(u, 2.9, math.pi / 2 + (math.pi if int(u) % 3 == 0 else 0), tone)
    for i, u in enumerate((3.6, 4.4, 5.2, 7.9, 8.7, 9.5, 12.4, 13.2)):
        x, y = ground(*lane_side(u, 10.4))
        bike(x, y, turn + math.pi / 2 + choose.uniform(-0.15, 0.15), FLOOR, ("iron", "bike", "iron", "blue")[i % 4])

    # ------------------------------------------------ the temple and the path up to it
    for k in range(3):
        path = Line((630, 179), (612.5, 179), (621, 165))
        path.box("black tile", 0.05, path.long, 0.25, 0.43 + k * 0.13, -k * 0.34, 0.36)
    for piece in COURT:
        flat("temple path", "path", 0.69, piece)
    for a, b, towards in (((613.5, 180), (613.5, 231), (590, 200)), ((613.5, 231), (600, 231), (605, 220)), ((600, 231), (600, 256), (590, 240))):
        rim = Line(a, b, towards)
        rim.box("dark stone", 0, rim.long, 0.25, 0.685, -0.05, 0.12)
    # Two benches with their backs to the lawn, and one along Block E's wall.
    for a, b, towards in (((613.9, 196.3), (613.9, 204.7), (630, 200)), ((613.9, 207.3), (613.9, 215.7), (630, 211)), ((631.6, 197.8), (632.8, 206.2), (610, 203))):
        bench = Line(a, b, towards)
        for i in range(4):
            bench.box("bench wood", 0, 1.68, 1.12, 1.16, 0.08 + i * 0.12, 0.1)
        for i in range(4):
            bench.box("bench wood", 0, 1.68, 1.22 + i * 0.12, 1.31 + i * 0.12, -0.02 - i * 0.025, 0.035)
        for along in (0.12, 1.56):
            bench.box("iron", along - 0.03, along + 0.03, 0.69, 1.12, 0.05, 0.05)
            bench.box("iron", along - 0.03, along + 0.03, 0.69, 1.12, 0.45, 0.05)
            bench.box("iron", along - 0.03, along + 0.03, 1.1, 1.36, 0.42, 0.05)
            bench.box("iron", along - 0.03, along + 0.03, 1.33, 1.38, 0.22, 0.45)
    for px, py, size in ((628.3, 190, 1.2), (632, 211, 1.0), (633, 217, 0.9), (603, 250, 1.0), (603, 235, 0.95)):
        potted(*ground(px, py), 0.69, size)
    for px, py, size in ((611.5, 176, 1.2), (629, 169.5, 1.2)):
        potted(*ground(px, py), 0.32, size)
    side_bed = Line((630.6, 173), (634.6, 173), (632, 160))  # The dark planter between the steps and Block E.
    side_bed.box("black tile", 0, side_bed.long, 0.25, 0.95, 0, 1.3)
    side_bed.green(0.1, side_bed.long, 0.2, 0.92, 0.6, 0.4)
    # Twin lanterns beside the path.
    for px, py in ((611.3, 190), (611.3, 224)):
        x, y = ground(px, py)
        box("iron", x, y, 0, 0.09, 0.09, 0.3, 3.1)
        box("iron", x, y, turn, 0.9, 0.05, 3.0, 3.05)
        for side in (-0.42, 0.42):
            lx, ly = x + math.cos(turn) * side, y + math.sin(turn) * side
            box("iron", lx, ly, turn, 0.24, 0.24, 3.42, 3.47)
            box("lantern", lx, ly, turn, 0.19, 0.19, 3.1, 3.42)
            lamp("POINT", place(lx, 3.27, -ly), 80, (1, 0.66, 0.24), shadow_soft_size=0.12)
    # The lawn: a planted wall along the ramp, clipped hedges on the other sides, palms at the end by the drive.
    for piece in LAWN:
        flat("temple lawn", "lawn", 0.53, piece)
    for px, py1, py2, wide, high in ((584.8, 184.5, 251, 1.1, 0.78), (610.2, 184.5, 227.5, 0.62, 0.62), (598.2, 230, 250, 0.6, 0.62)):
        bed = Line((px, py1), (px, py2), (px + 20, 220))
        bed.box("slate", 0, bed.long, 0.25, high, 0, wide)
        bed.box("soil", 0.05, bed.long - 0.05, high - 0.02, high + 0.01, 0, wide - 0.2)
        for row in ((-0.32, 0.32) if wide > 1 else (0,)):
            bed.green(0.1, bed.long - 0.1, row, high, 0.62 if wide > 1 else 0.5, 0.4)
    for px1, px2, py, wide in ((587.5, 609, 195.6, 0.55), (598, 609, 229.2, 0.5), (583, 598, 250.6, 0.5)):
        bed = Line((px1, py), (px2, py), (590, py - 20))
        bed.box("slate", 0, bed.long, 0.25, 0.6, 0, wide)
        bed.green(0.1, bed.long - 0.1, 0, 0.58, 0.5, 0.38)
    end = Line((587.5, 189.2), (608.6, 189.2), (590, 170))
    end.box("slate", 0, end.long, 0.25, 0.55, 0, 1.85)
    end.box("soil", 0.12, end.long - 0.12, 0.5, 0.57, 0, 1.6)
    end.green(0.3, end.long - 0.3, -0.35, 0.56, 0.42, 0.6)
    for px, py, kind, size in ((590, 188.5, 0, 0.66), (600.5, 188.5, 1, 0.62), (588, 186, 1, 0.34), (608, 186.5, 0, 0.36)):
        x, y = ground(px, py)
        plant(palms[kind], x, 0.5, -y, size)
    for py in (194.8, 206, 217.5):  # Small palms between the benches.
        x, y = ground(613.4, py)
        plant(palms[int(py) % 2], x, 0.69, -y, 0.24)
    fence = Line((583.5, 253.4), (599, 252.6), (590, 270))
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
    basement_ramp()
    cottage()

    # ------------------------------------------------ Block F's own drives: covers, tanks, cars and signs
    for x, y, wide, deep in ((-14.5, 16.0, 1.4, 0.9), (-13.0, 16.0, 1.4, 0.9), (6.5, 14.6, 1.6, 0.8), (18.6, 16.2, 1.3, 0.9), (20.1, 16.2, 1.3, 0.9), (-20.6, 21.0, 1.5, 0.9)):
        box("cover edge", x, y, 0, wide + 0.08, deep + 0.08, 0.3, 0.345)
        box("cover", x, y, 0, wide, deep, 0.3, 0.35)

    for (owner, name), parts in groups.items():
        fine = name in ("iron", "glow", "frame", "clear", "red", "sign", "tube", "lantern", "pane", "lit room", "mosaic", "bench wood", "steel")
        boxes(f"{'fine ' if fine and owner == "around" else ''}{owner} {name}", parts, materials[name], name == "lit room")
