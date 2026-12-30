"""Block E's front, the temple beside it and the way in from gate 3, from the user's photo."""
import math
import random

METRES, ORIGIN = 0.2, (628, 503)
PRINTED = math.radians(50.3)  # How the printed site plan lies on the ground at Block F.
# The satellite picture (29 December) shows Blocks A to E turned 18 degrees further than the plan has them beside
# Block F, and Blocks D and E 7 m further from Block C. Where Block C's corner stands, before and after:
TURNED, PIVOT, STANDS = math.radians(18), (-82.0, 20.5), (-95.3, 4.6)
APART = (4, 34)  # The extra way of Blocks D and E, in plan pixels.
ANGLE = PRINTED + TURNED
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)
_WEST = (((104, 292), (290, 262), (305, 352), (116, 383)), ((301, 273), (365, 258), (448, 217), (473.5, 279.5), (413, 312), (391, 315), (318, 345)),
         ((440, 122), (587, 66), (607, 134), (528, 160), (538, 255), (497, 271)), ((432, 60), (442, 80), (433, 179), (386, 210), (143, 234), (381, 0)))
_EAST = (((556, 176), (628, 158), (640, 128), (720, 112), (740, 170), (900, 125), (935, 240), (785, 305), (705, 300), (560, 328)),)
_TOWER = (((-31, -36), (-31, 14), (-14, 23), (32, 23), (40, 26), (78, 26), (78, -40)),)


def printed(px, py):
    """Plan pixels to ground metres, as the plan has them; true beside Block F."""
    dx, dy = (px - ORIGIN[0]) * METRES, (py - ORIGIN[1]) * METRES
    c, s = math.cos(PRINTED), math.sin(PRINTED)
    return dx * c + dy * s, dx * s - dy * c


def _turn(x, y):
    c, s = math.cos(TURNED), math.sin(TURNED)
    x, y = x - PIVOT[0], y - PIVOT[1]
    return STANDS[0] + x * c - y * s, STANDS[1] + x * s + y * c


def _away(p, ring):
    """Metres from a spot to an area; 0 inside it."""
    best, odd = 1e9, False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - x1 - t * dx, p[1] - y1 - t * dy))
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < x1 + (p[1] - y1) * dx / dy:
            odd = not odd
    return 0.0 if odd else best


_AREAS = [[tuple(printed(*p) for p in ring) for ring in rings] for rings in (_WEST, _EAST)] + [list(_TOWER)]


def places(x, y):
    """A printed spot moved with Blocks A to C, moved with Blocks D and E, and left beside Block F."""
    c, s = COS * METRES, SIN * METRES
    west = _turn(x, y)
    return west, (west[0] + APART[0] * c + APART[1] * s, west[1] + APART[0] * s - APART[1] * c), (x, y)


def true(x, y):
    """Where a spot on the printed plan (ground metres) really lies: it goes along with the buildings nearest to it."""
    near = [max(0.0, min(_away((x, y), ring) for ring in rings) - 0.8) for rings in _AREAS]
    spots = places(x, y)
    if 0.0 in near:
        return spots[near.index(0.0)]
    pull = [1 / d ** 3 for d in near]
    return tuple(sum(w * spot[i] for w, spot in zip(pull, spots)) / sum(pull) for i in (0, 1))


def ground(px, py):
    """Site plan pixels to ground metres (x east-ish, y north-ish)."""
    return true(*printed(px, py))


def by_e(px, py):
    """Plan pixels to ground metres, for what was measured from Blocks D and E."""
    return places(*printed(px, py))[1]


def by_side(u, out):
    """Metres along Block E's side facing the garden, from its corner nearest Block F (towards it is positive), and out from the wall."""
    (x1, y1), (x2, y2) = places(-45.15, 20.33)[1], places(-35.55, 13.66)[1]
    run = math.hypot(x2 - x1, y2 - y1)
    c, s = (x2 - x1) / run, (y2 - y1) / run
    return x2 + c * u + s * out, y2 + s * u - c * out


def ground_back(x, y):
    """Ground metres back to site plan pixels."""
    px, py = 500.0, 200.0
    for _ in range(60):
        gx, gy = ground(px, py)
        ex, ey = x - gx, y - gy
        px, py = px + (ex * COS + ey * SIN) / METRES * 0.8, py + (ex * SIN - ey * COS) / METRES * 0.8
    return px, py


FRONT = (ground(628, 165), ground(690, 160))
PLAZA = [ground(*p) for p in ((580, 172), (631, 172), (639, 250), (580, 256))]
WAY_IN = [ground(*p) for p in ((584, -8), (630, -22), (632, 40), (634, 140), (690, 141), (690, 160), (612, 180), (590, 160))]
# Kept clear of trees, so Block E's front can be seen from its own view.
OUTLOOK = [ground(*p) for p in ((616, 30), (700, 30), (705, 141), (634, 140))]
TEMPLE = (619.5, 234.5)  # In the corner of Block E, from the user's photo from its roof.
TOP = 34.0


# Block E's side facing the lane and Block F, and Block D's beside it (plan pixels).
LANE_SIDE = ((705, 295), (567, 322.6))
LONGER = 1.75  # Metres the end by Block C stands out past the old plan, so that it lines up with the wall of the basement ramp.
D_SIDE = ((893.5, 226.6), (778.5, 261.6))


def build(boxes, add_mesh, plant, palms, bushes, materials, glass, frosted, lamp, bulb, words, car, place):
    choose = random.Random(3)
    groups = {}

    def box(material, px, py, up, across, tall, deep, turn=0.0):
        """A block on the plan's own axes: px and py in plan pixels, sizes in metres."""
        x, y = ground(px, py)
        c, s = math.cos(ANGLE + turn), math.sin(ANGLE + turn)
        m = [across * c, 0, -across * s, 0, 0, tall, 0, 0, deep * s, 0, deep * c, 0, x, up, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffdc9a" if material == "E lit" else "eef4ff"})

    def along(a, b, t, out=0.0):
        """A point on the wall from a to b (plan pixels), moved `out` metres away from the building."""
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        return (a[0] + (b[0] - a[0]) * t + (b[1] - a[1]) / length * out / METRES,
                a[1] + (b[1] - a[1]) * t - (b[0] - a[0]) / length * out / METRES)

    # Block E's front: name, ground floor windows, dark skirting and the ledge above.
    west, east = (628, 165), (690, 160)
    slope = math.atan2(5, 62)
    x, y = ground(*along(west, east, 0.17, 0.05))
    facing = math.atan2(FRONT[1][1] - FRONT[0][1], FRONT[1][0] - FRONT[0][0]) + math.pi
    words("BLOCK-E", 0.64, place(x, 3.51, -y), facing)  # Between the ledge and the window.

    # Floodlights on the roof edge, shining down the front.
    for t in (0.17, 0.83):
        x, y = ground(*along(west, east, t, 1.3))
        fx, fy = ground(*along(west, east, t, -0.4))
        spot = lamp("SPOT", place(x, TOP + 0.9, -y), 2600, (1, 0.72, 0.42), spot_size=math.radians(80), spot_blend=0.9, shadow_soft_size=0.12)
        spot.rotation_euler = (place(fx, TOP - 16, -fy) - place(x, TOP + 0.9, -y)).to_track_quat("-Z", "Y").to_euler()
        box("bulb", *along(west, east, t, 0.7), TOP + 0.9, 0.35, 0.2, 0.35, slope)

    # And a second set on the ledge over the ground floor, washing the lower floors upwards.
    for t in (0.17, 0.83):
        x, y = ground(*along(west, east, t, 0.5))
        fx, fy = ground(*along(west, east, t, -0.1))
        wash = lamp("SPOT", place(x, 9.5, -y), 1300, (1, 0.74, 0.44), spot_size=math.radians(64), spot_blend=1.0, shadow_soft_size=0.1)
        wash.rotation_euler = (place(fx, 19.0, -fy) - place(x, 9.5, -y)).to_track_quat("-Z", "Y").to_euler()
        box("iron", *along(west, east, t, 0.3), 9.4, 0.3, 0.14, 0.5, slope)

    # Block E's side facing the lane, bay by bay from left to right as in the night photos.
    a, b = LANE_SIDE
    length = math.hypot(b[0] - a[0], b[1] - a[1]) * METRES
    lean = -math.atan2(b[1] - a[1], b[0] - a[0])

    def side(material, at, up, out, wide, tall, deep):
        box(material, *along(a, b, 1 - (at + LONGER) / length, out), up, wide, tall, deep, lean)

    roof, low = TOP, 3.0
    high = roof - low
    for at, wide in ((-1.98, 1.35), (2.05, 3.9), (9.9, 2.6), (23.35, 4.3)):  # Plain plastered walls.
        side("E wall", at, low + high / 2 + 0.4, 0.2, wide, high + 0.8, 0.4)
        side("E trim", at, roof + 0.85, 0.25, wide + 0.1, 0.14, 0.6)
    for at, wide in ((-0.6, 1.4), (4.6, 1.2), (20.4, 1.6)):  # Brown recesses with small windows and pipes.
        side("E trim", at, low + high / 2, 0.05, wide, high, 0.1)
        for floor in range(10):
            y = low + floor * 3.1 + 1.9
            side("E frame", at + 0.15, y, 0.12, 0.62, 0.92, 0.06)
            side("glass" if choose.random() < 0.8 else "frosted", at + 0.15, y, 0.16, 0.44, 0.74, 0.05)
            if 0 < at < 5 and floor % 2:
                side("E ac", at - 0.2, y - 0.95, 0.3, 0.75, 0.5, 0.36)
    for shift in (-0.45, -0.28):
        side("iron", 20.4 + shift, low + high / 2, 0.16, 0.08, high, 0.08)
    for middle, wide, openings in ((6.9, 3.4, ((0, 2.1),)), (15.4, 8.4, ((-2.85, 1.2), (-1.45, 1.2), (1.95, 2.9)))):
        side("E trim", middle, low + high / 2, 0.12, wide, high, 0.24)
        edges = sorted([middle - wide / 2 + 0.25] + [middle + o + s * w / 2 for o, w in openings for s in (-1, 1)] + [middle + wide / 2 - 0.25])
        for left, right in zip(edges[::2], edges[1::2]):  # Cream piers between the balconies.
            side("E wall", (left + right) / 2, low + high / 2, 0.55, right - left, high, 1.1)
        for floor in range(10):
            base = low + floor * 3.1
            side("E wall", middle, base + 0.4, 0.55, wide - 0.5, 0.95, 1.06)
            for offset, w in openings:
                at = middle + offset
                lit = choose.random() < 0.3
                side("E lit" if lit else "glass", at, base + 1.85, 0.3, w, 1.95, 0.06)
                side("E frame", at, base + 1.85, 0.35, 0.07, 1.95, 0.06)
                side("E rails", at, base + 1.72, 1.0, w, 0.06, 0.06)
                for k in range(int(w / 0.22)):
                    side("E rails", at - w / 2 + 0.11 + k * 0.22, base + 1.3, 1.0, 0.035, 0.85, 0.035)
        ledge = low + 6.1
        side("E trim", middle, ledge, 0.75, wide + 0.4, 0.2, 1.5)
        for offset, w in openings:  # Dark frames that tie the balconies together.
            for s in (-1, 1):
                side("E trim", middle + offset + s * (w / 2 + 0.08), ledge + (roof - ledge) / 2 - 0.4, 1.12, 0.16, roof - ledge - 1.0, 0.1)
        side("E trim", middle, roof + 0.7, 0.5, wide + 0.2, 1.8, 1.5)
        side("E trim", middle, roof + 1.68, 0.55, wide + 0.8, 0.16, 2.1)
        for s in (-1, 1):
            side("E wall", middle + s * wide * 0.38, roof + 0.8, 1.28, 0.6, 0.6, 0.08)
            side("iron", middle + s * wide * 0.38, roof + 0.8, 1.33, 0.3, 0.3, 0.06)
    # Warm floodlights on the roof edge of Blocks E and D, as the photos show at night.
    for (p, q), ups, block in ((LANE_SIDE, tuple(1 - (at + LONGER) / length for at in (4.6, 9.9, 20.4)), 4), (D_SIDE, (0.1, 0.5, 0.9), 3)):
        tall = TOP if block == 4 else 21.6
        for t in ups:
            x, y = ground(*along(p, q, t, 1.7))
            fx, fy = ground(*along(p, q, t, -0.4))
            spot = lamp("SPOT", place(x, tall + 1.1, -y), 2600, (1, 0.70, 0.40), spot_size=math.radians(92), spot_blend=0.9, shadow_soft_size=0.12)
            spot.rotation_euler = (place(fx, tall - 15, -fy) - place(x, tall + 1.1, -y)).to_track_quat("-Z", "Y").to_euler()
            spot["block"] = block
            box("bulb" if block == 4 else "D bulb", *along(p, q, t, 1.0), tall + 1.1, 0.35, 0.2, 0.35, lean)

    # The temple, from the user's daylight photos: pale pink carved stone, a porch behind a scalloped
    # arch, a wide eave on brackets, a railing of linked ovals and a ribbed spire with a ringed tip.
    px, py = TEMPLE
    cx, cy = ground(px, py)
    base = 0.85

    def spot(u, v, up):
        """u to the right and v back from the temple's middle, in metres."""
        x, y = ground(px + u / METRES, py + v / METRES)
        return tuple(place(x, up, -y))

    def stone(u, v, low, high, across, deep, material="marble"):
        box(material, px + u / METRES, py + v / METRES, (low + high) / 2, across, high - low, deep)

    def sheet(outline, plane, deep, name="spire"):
        """A flat shape with its thickness; `plane` turns its two measures into a spot."""
        n = len(outline)
        points = [plane(a, b, d) for d in (-deep / 2, deep / 2) for a, b in outline]
        sides = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        add_mesh(name, points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1)), *sides], materials["marble"])

    for step in range(2):
        stone(0, -0.75 + step * 0.2, 0.3, 0.55 + step * 0.28, 6.3 - step * 0.5, 6.6 - step * 0.5, "granite")
    stone(0, 0, base - 0.02, base + 0.12, 4.9, 4.9)
    stone(0, 0.65, base, base + 3.3, 4.2, 2.9)  # The hall; the porch is the open part before it.
    for u in (-2.0, 2.0):
        for v in (-2.0, -0.75):
            stone(u, v, base, base + 3.0, 0.42, 0.42)
            stone(u, v, base, base + 0.35, 0.52, 0.52)
            stone(u, v, base + 2.05, base + 2.17, 0.5, 0.5)

    def arch(half, lobes):
        """The lower edge of an arch, scalloped, and the straight band over it."""
        edge = []
        for k in range(lobes * 6 + 1):
            t = k / (lobes * 6) * 2 - 1
            rise = 0.62 * (1 - abs(t) ** 2.2)
            edge.append((t * half, base + 2.12 + rise + 0.13 * abs(math.sin(math.pi * lobes * (t + 1) / 2))))
        return edge

    def valance(edge, plane):
        """The carved band over an arch, piece by piece."""
        for (a1, b1), (a2, b2) in zip(edge, edge[1:]):
            sheet([(a1, b1), (a2, b2), (a2, base + 3.02), (a1, base + 3.02)], plane, 0.16)

    valance(arch(1.8, 9), lambda a, b, d: spot(a, -2.05 + d, b))
    for side in (-1, 1):
        valance(arch(0.45, 3), lambda a, b, d: spot(side * 2.05 + d, -1.38 + a, b))
    # Small stone drops where the scallops meet, and the bell on its chain.
    for k in range(1, 9):
        t = k / 9 * 2 - 1
        low = base + 2.12 + 0.62 * (1 - abs(t) ** 2.2)
        stone(t * 1.8, -2.05, low - 0.07, low + 0.03, 0.07, 0.1)
        stone(t * 1.8, -2.05, low - 0.12, low - 0.07, 0.035, 0.05)
    stone(0, -1.45, base + 2.02, base + 3.0, 0.02, 0.02, "gold")
    for low, high, wide in ((1.98, 2.03, 0.07), (1.9, 1.98, 0.13), (1.83, 1.9, 0.18), (1.8, 1.83, 0.23)):
        stone(0, -1.45, base + low, base + high, wide, wide, "gold")
    # The door: two leaves of carved wood, five panels in each with a flower in every one.
    front = -0.8
    stone(0, front, base + 0.12, base + 2.42, 1.74, 0.14, "door")
    for side in (-1, 1):
        stone(side * 0.375, front - 0.06, base + 0.14, base + 2.3, 0.74, 0.08, "panel wood")
        stone(side * 0.05, front - 0.13, base + 1.05, base + 1.3, 0.025, 0.05, "gold")
        for row in range(5):
            low = base + 0.22 + row * 0.415
            stone(side * 0.385, front - 0.105, low, low + 0.33, 0.46, 0.02, "door")
            stone(side * 0.385, front - 0.115, low + 0.03, low + 0.3, 0.4, 0.02, "panel wood")
            stone(side * 0.385, front - 0.13, low + 0.09, low + 0.24, 0.07, 0.03, "door")
            stone(side * 0.385, front - 0.13, low + 0.13, low + 0.2, 0.15, 0.03, "door")
        stone(side * 1.35, front - 0.04, base + 0.3, base + 2.3, 0.5, 0.05)  # Carved panels beside it.
        for row in range(3):
            stone(side * 1.35, front - 0.08, base + 0.45 + row * 0.62, base + 0.95 + row * 0.62, 0.36, 0.04)
    # Bands, the carved frieze, the eave on its brackets, and the roof.
    for low, high, wide in ((3.0, 3.12, 4.72), (3.12, 3.42, 4.5), (3.42, 3.5, 4.66), (3.5, 3.95, 4.44), (4.12, 4.24, 4.7)):
        stone(0, 0, base + low, base + high, wide, wide)
    for k in range(15):
        for sign in (-1, 1):
            u = -2.1 + k * 0.3
            stone(u, sign * 2.27, base + 3.18, base + 3.36, 0.2, 0.06)
            stone(sign * 2.27, u, base + 3.18, base + 3.36, 0.06, 0.2)
    ring = [(2.2, 4.12), (2.95, 3.93), (2.95, 3.86), (2.2, 3.98)]
    points = [spot(sx * r, sy * r, base + up) for r, up in ring for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add_mesh("spire", points, [(r * 4 + k, r * 4 + (k + 1) % 4, (r + 1) % 4 * 4 + (k + 1) % 4, (r + 1) % 4 * 4 + k) for r in range(4) for k in range(4)], materials["marble"])
    for k in range(5):
        for sign in (-1, 1):
            u = -2.0 + k
            stone(u, sign * 2.42, base + 3.66, base + 3.9, 0.12, 0.42)
            stone(sign * 2.42, u, base + 3.66, base + 3.9, 0.42, 0.12)
    # The railing: linked ovals between rails, a knob on every post.
    for sign in (-1, 1):
        for low, high in ((4.24, 4.32), (4.72, 4.82)):
            stone(0, sign * 2.2, base + low, base + high, 4.5, 0.14)
            stone(sign * 2.2, 0, base + low, base + high, 0.14, 4.5)
        for u in (-2.2, 0, 2.2):
            for a, b in ((u, sign * 2.2), (sign * 2.2, u)):
                stone(a, b, base + 4.2, base + 4.95, 0.2, 0.2)
                stone(a, b, base + 4.95, base + 5.07, 0.1, 0.1)
        for lengthwise in (True, False):
            points, faces = [], []
            for k in range(14):
                middle, first = -1.95 + k * 0.3, len(points)
                for out, thick in ((1.0, -0.035), (0.72, -0.035), (0.72, 0.035), (1.0, 0.035)):
                    for q in range(16):
                        a, up = middle + 0.27 * out * math.cos(math.tau * q / 16), base + 4.52 + 0.2 * (out + (1 - out) * 0.2) * math.sin(math.tau * q / 16)
                        points.append(spot(a, sign * 2.2 + thick, up) if lengthwise else spot(sign * 2.2 + thick, a, up))
                faces += [(first + r * 16 + q, first + r * 16 + (q + 1) % 16, first + (r + 1) % 4 * 16 + (q + 1) % 16, first + (r + 1) % 4 * 16 + q) for r in range(4) for q in range(16)]
            add_mesh("spire", points, faces, materials["marble"])

    profile = [(1.75, 0), (1.72, 0.5), (1.62, 1.1), (1.42, 1.9), (1.14, 2.7), (0.8, 3.4), (0.48, 3.9), (0.34, 4.05)]
    points = []
    for radius, up in profile:
        for i in range(24):  # A ribbed square, as on a stone shikhara.
            a = math.tau * i / 24
            r = radius * (1.0 if i % 2 else 0.95) / max(abs(math.cos(a)), abs(math.sin(a))) ** 0.7
            points.append(tuple(place(cx + r * math.cos(a + ANGLE), base + 4.2 + up, -(cy + r * math.sin(a + ANGLE)))))
    faces = [(k * 24 + i, k * 24 + (i + 1) % 24, k * 24 + 24 + (i + 1) % 24, k * 24 + 24 + i) for k in range(len(profile) - 1) for i in range(24)]
    add_mesh("spire", points, faces, materials["marble"])

    def wide_at(up):
        for (r1, u1), (r2, u2) in zip(profile, profile[1:]):
            if u1 <= up <= u2:
                return r1 + (r2 - r1) * (up - u1) / (u2 - u1)
        return 0.34

    for k in range(24):  # Beaded ribs up every face, and small ledges over the niches between them.
        up = 0.15 + k * 0.158
        r = wide_at(up)
        for share in (-0.82, -0.36, 0.36, 0.82):
            for sign in (-1, 1):
                stone(share * r, sign * r * 0.985, base + 4.2 + up, base + 4.3 + up, 0.1, 0.12)
                stone(sign * r * 0.985, share * r, base + 4.2 + up, base + 4.3 + up, 0.12, 0.1)
    for up, wide in ((0.75, 0.62), (0.9, 0.42), (2.55, 0.5), (2.7, 0.3)):
        r = wide_at(up)
        for sign in (-1, 1):
            stone(0, sign * r, base + 4.2 + up, base + 4.3 + up, wide, 0.24)
            stone(sign * r, 0, base + 4.2 + up, base + 4.3 + up, 0.24, wide)
    # The ringed stone tip. The lights round it are not there today; the user asked for them.
    turned = [(0.36, 8.2), (0.6, 8.33), (0.66, 8.45), (0.6, 8.57), (0.36, 8.66), (0.4, 8.74), (0.24, 8.84), (0.26, 8.96)]
    for k in range(8):
        r = 0.24 - k * 0.024
        turned += [(r * 0.72, 9.02 + k * 0.17), (r, 9.09 + k * 0.17), (r * 0.72, 9.16 + k * 0.17)]
    turned += [(0.03, 10.4), (0.006, 10.85)]
    points = [tuple(place(cx + r * math.cos(math.tau * i / 16), base + up, -(cy + r * math.sin(math.tau * i / 16)))) for r, up in turned for i in range(16)]
    add_mesh("finial", points, [(k * 16 + i, k * 16 + (i + 1) % 16, k * 16 + 16 + (i + 1) % 16, k * 16 + 16 + i) for k in range(len(turned) - 1) for i in range(16)], materials["marble"], smooth=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lx, ly = ground(px + sx * 2.0 / METRES, py + sy * 2.0 / METRES)
            tx, ty = cx + (lx - cx) * 0.12, cy + (ly - cy) * 0.12
            box("temple glow", px + sx * 2.0 / METRES, py + sy * 2.0 / METRES, base + 4.35, 0.12, 0.06, 0.12)
            up_light = lamp("SPOT", place(lx, base + 4.42, -ly), 1100, (1, 0.60, 0.16), spot_size=math.radians(70), spot_blend=0.9, shadow_soft_size=0.08)
            up_light.rotation_euler = (place(tx, base + 7.6, -ty) - place(lx, base + 4.42, -ly)).to_track_quat("-Z", "Y").to_euler()
    for side in (-1, 1):
        box("temple glow", px, py + side * 2.36 / METRES, base + 3.52, 4.6, 0.035, 0.05)
        box("temple glow", px + side * 2.36 / METRES, py, base + 3.52, 0.05, 0.035, 4.6)
    lamp("POINT", place(cx, base + 11.2, -cy), 24, (1, 0.62, 0.18), shadow_soft_size=0.2)

    x, y = ground(px, py - 1.4 / METRES)
    lamp("POINT", place(x, base + 2.85, -y), 20, (1, 0.62, 0.18), shadow_soft_size=0.12)  # Under the porch roof, on the door.

    # A yellow wash up the front: the user wants only yellow light on the temple.
    x, y = ground(px, py - 22)
    wash = lamp("SPOT", place(x, 1.0, -y), 900, (1, 0.62, 0.18), spot_size=math.radians(75), spot_blend=1.0, shadow_soft_size=0.3)
    wash.rotation_euler = (place(cx, 6.5, -cy) - place(x, 1.0, -y)).to_track_quat("-Z", "Y").to_euler()

    # Block C stands on open parking (see around.py), under a dark ledge.
    for a, b, bays in (((595, 70), (608, 135), 4), ((608, 135), (528, 160), 5)):
        turn = -math.atan2(b[1] - a[1], b[0] - a[0])
        wide = math.hypot(b[0] - a[0], b[1] - a[1]) * METRES / bays
        box("ledge", *along(a, b, 0.5, 0.15), 3.05, wide * bays + 0.4, 0.4, 0.5, turn)
    # Its red grooved panels facing the lane, from the street photo.
    a, b = (445, 122), (595, 70)
    turn = -math.atan2(b[1] - a[1], b[0] - a[0])
    for t in (3 / 8, 6 / 8):
        for row in range(15):
            box("red", *along(a, b, t, 0.06), 4.2 + row * 1.0, 0.95, 0.94, 0.16, turn)

    # The lane outside, the entrance paving and the wall with the project's name.
    def flat(name, material, height, corners):
        add_mesh(name, [(*ground(*c), height) for c in corners], [tuple(range(len(corners)))], materials[material])

    flat("entrance", "paving", 0.31, [(596, 52), (615, 52), (628, -20), (586, -6)])
    box("stone", 629, 10, 1.6, 0.35, 2.6, 7.6)
    box("skirting", 629, 10, 3.0, 0.6, 0.22, 7.8)
    box("skirting", 625, 10, 0.55, 1.1, 0.5, 7.2)
    x, y = ground(627.9, 10)
    words("GAURI SAVITRI\nHERITAGE", 0.62, place(x, 1.65, -y), ANGLE - math.pi / 2)
    words("Apna Awas'", 0.62, place(x, 2.5, -y), ANGLE - math.pi / 2, font="C:/Windows/Fonts/comicbd.ttf")
    for i in range(8):
        x, y = ground(625, -5 + i * 4.3)
        plant(choose.choice(bushes), x, 0.7, -y, 0.62)
    for wy in (-6, 26):
        x, y = ground(631, wy)
        plant(palms[wy % 2], x, 0.2, -y, 0.9)

    for name, parts in groups.items():
        boxes("gate " + name, parts, {"glass": glass, "frosted": frosted, "bulb": bulb, "D bulb": bulb}.get(name) or materials[name], name in ("frosted", "E lit"))
