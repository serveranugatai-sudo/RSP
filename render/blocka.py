"""Block A, five floors of flats over open parking, and Block B, six, from the user's photos at gate 1 (27 December)
and from the walk round the lake (28 December), which show their lake sides and the ends facing each other whole.
Block C, six floors, from the photos at gate 3 (26 December); and the two sides of Block D no photo shows.

Every side is built from upright strips, measured in metres from its first corner. The side towards the
lake follows the photos from the lake, Block A's end towards Pragati Path the photo from the road. The
sides nobody has photographed, away from the lake, repeat a pattern of bays.
"""
import math
import random

import lights
from gate3 import by_side, ground, places

FLOORS, LOW, STOREY = 5, 3.0, 3.1
NOTCH = 1.7  # How deep the open corner balconies at both ends of Block C are, and by corner how wide.
OPEN = {0: 1.7, 1: 2.95, 2: 1.9, 4: 1.75, 5: 1.6}
# Along the drive first, then the far end, the side away from the drive, and the end towards the road.
# All three follow the full site plan, whose lines for them are right (the user, 28 December); only Block C's sides
# towards the temple and Block E come from the photos.
A = [ground(*p) for p in ((104, 292), (290, 262), (305, 352), (116, 383))]
# Block B bends round the lake, and its back has a notch where the two halves meet. Between its end and Block C two cars
# can pass each other (the user's photo of 29 December), so its far corner stands 1 m further back than on the plan.
B = [ground(*p) for p in ((301, 273), (365, 258), (448, 217), (473.5, 279.5), (413, 312), (408, 307), (391, 315), (394, 329), (318, 345))]
# From the lake side round: the lake, the end by gate 3, the two sides of the inner corner facing gate 3, the
# end towards the temple, and the side towards Block B.
C = [places(-82.0, 20.5)[0], ground(587, 70), *(places(*p)[0] for p in ((-59.2, 43.9), (-65.6, 28.4), (-49.7, 17.8), (-52.8, 9.3)))]
C_SIDES = ("lake C", "arched end", "court right", "court left", "arched end", "drive C")
A_SIDES = ("lake A", "gap end", "long", "road")
B_SIDES = ("lake B far", "lake B", "bay end", "long", "notch", "step", "notch", "long", "bay end mirrored")


def around(outline, distance):
    """The outline moved outwards from its middle, corner by corner."""
    mx, my = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    return [(x + (x - mx) / math.hypot(x - mx, y - my) * distance * 1.4, y + (y - my) / math.hypot(x - mx, y - my) * distance * 1.4) for x, y in outline]


class Side:
    """One wall; u runs along it from its first corner, `out` away from the building."""

    def __init__(self, a, b, away, draw):
        (self.x, self.y), (x2, y2) = a, b
        self.long = math.hypot(x2 - self.x, y2 - self.y)
        self.c, self.s = (x2 - self.x) / self.long, (y2 - self.y) / self.long
        self.away = away  # Which way is out: -1 for an outline that runs anticlockwise, 1 for a clockwise one.
        self.turn, self.draw = math.atan2(self.s, self.c), draw
        self.facing = self.turn + (math.pi if self.away > 0 else 0)

    def at(self, u, out=0.0):
        out *= self.away
        return self.x + self.c * u - self.s * out, self.y + self.s * u + self.c * out

    def box(self, material, a, b, low, high, back, front):
        """From `back` to `front`, both measured outwards from the wall."""
        self.draw(material, *self.at((a + b) / 2, (back + front) / 2), self.turn, b - a, front - back, low, high)


def roof_of(flat, sides, up):
    """Block C's roof: the stair rooms, a mast and water tanks by the inner corner, as in the photo from gate 3."""
    flat("roof", "roof", up + 0.03)
    lake = sides[0]
    for a, b, tall in ((9.0, 14.0, 3.0), (22.5, 27.0, 2.8)):
        lake.box("plaster", a, b, up, up + tall, -8.6, -4.0)
        lake.box("trim", a - 0.3, b + 0.3, up + tall, up + tall + 0.25, -8.9, -3.7)
        lake.box("shade", a + 1, a + 2, up + 0.05, up + 2.2, -4.0, -3.98)
        lake.box("tank", a + 0.6, a + 2.2, up + tall + 0.25, up + tall + 1.7, -7.8, -6.2)
        lake.box("tank", a + 2.8, a + 4.2, up + tall + 0.25, up + tall + 1.7, -7.8, -6.2)
    lake.box("iron", 11.0, 11.08, up + 3.2, up + 9.5, -5.0, -4.92)


def build(name, outline, boxes, add_mesh, plant, palms, bushes, materials, lamp, place, words, parked, shops=False, floors=FLOORS, split=2, faces=None, whole=True):
    """Draws one block; everything it makes is named after it.

    split: how many of the lowest floors share one frame under a dark ledge. faces: how each side looks,
    None for a side built elsewhere. whole: False leaves out the body, the parking level and the roof.
    """
    choose = random.Random(ord(name))
    FLOORS, ROOF = floors, LOW + floors * STOREY
    groups = {}

    def draw(material, x, y, turn, wide, deep, low, high):
        c, s = math.cos(turn), math.sin(turn)
        m = [c * wide, 0, -s * wide, 0, 0, high - low, 0, 0, -s * deep, 0, -c * deep, 0, x, (low + high) / 2, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": choose.choice(("ffcf78", "ffdc9a", "ffc266", "ffe7b8")) if material == "lit" else "ffffff"})

    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
    ring = outline if area > 0 else outline[::-1]

    def flat(part, material, up):
        add_mesh(f"{name} {part}", [(*p, up) for p in ring], [tuple(range(len(ring)))], materials[material])

    # The body of the flats. Block C has open balconies cut into the corners of both its ends.
    corners_open = bool(faces) and "arched end" in faces
    if corners_open:
        def towards(p, q, far):
            run = math.hypot(q[0] - p[0], q[1] - p[1])
            return (q[0] - p[0]) / run * far, (q[1] - p[1]) / run * far

        body = []
        for i, p in enumerate(outline):
            if i not in OPEN:
                body.append(p)
                continue
            before, after = outline[i - 1], outline[(i + 1) % len(outline)]
            back, on = towards(p, before, NOTCH if i in (1, 4) else OPEN[i]), towards(p, after, OPEN[i] if i in (1, 4) else NOTCH)
            body += [(p[0] + back[0], p[1] + back[1]), (p[0] + back[0] + on[0], p[1] + back[1] + on[1]), (p[0] + on[0], p[1] + on[1])]
        whole_ring, ring = ring, body if area > 0 else body[::-1]
    n = len(ring)
    if whole:
        add_mesh(f"{name} body", [(*p, LOW) for p in ring] + [(*p, ROOF) for p in ring],
                 [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2 * n))], materials["plaster"])
    if corners_open:
        ring = whole_ring
    if whole and not corners_open:
        flat("ceiling", "white", LOW - 0.02)
        flat("floor", "bay floor", 0.36)

    def bars(side, a, b, base, out, tall=0.95, lines=5):
        """A dark railing of level bars."""
        for i in range(lines):
            side.box("iron", a, b, base + tall * (i + 1) / lines - 0.035, base + tall * (i + 1) / lines, out, out + 0.035)
        for i in range(max(2, round((b - a) / 0.9)) + 1):
            u = a + (b - a) * i / max(2, round((b - a) / 0.9))
            side.box("iron", u - 0.018, u + 0.018, base, base + tall, out, out + 0.04)

    def window(side, a, b, low, high, out, panes=2):
        """Dark frames round glass, some rooms lit."""
        side.box("lit" if choose.random() < 0.3 else "glass", a, b, low, high, out, out + 0.03)
        for i in range(panes + 1):
            u = a + (b - a) * i / panes
            side.box("dark", u - 0.035, u + 0.035, low, high, out, out + 0.08)
        for up in (low, low + (high - low) * 0.68, high):
            side.box("dark", a - 0.035, b + 0.035, up - 0.035, up + 0.035, out, out + 0.08)

    def surround(side, a, b, low, high, back, front, wide=0.13):
        """The brown frame that stands proud of the wall round an opening."""
        side.box("tan", a - wide, a, low - wide, high + wide, back, front)
        side.box("tan", b, b + wide, low - wide, high + wide, back, front)
        side.box("tan", a, b, low - wide, low, back, front)
        side.box("tan", a, b, high, high + wide, back, front)

    def cooler(side, u, up, out):
        side.box("white", u - 0.42, u + 0.42, up, up + 0.55, out, out + 0.32)
        side.box("shade", u - 0.32, u + 0.1, up + 0.08, up + 0.47, out + 0.32, out + 0.335)

    def cornice(side, a, b, up, out):
        """Three stepped brown mouldings, each further out than the one below."""
        for i, (tall, more) in enumerate(((0.14, 0.1), (0.14, 0.22), (0.16, 0.36))):
            side.box("trim", a - more, b + more, up + i * 0.14, up + i * 0.14 + tall, -0.05, out + more)
        lights.strip(side, a, b, up, out + 0.09)

    def vent(side, u, up, out=0.0):
        """A small louvred bathroom window in a brown frame."""
        a, b, low, high = u - 0.32, u + 0.32, up + 1.05, up + 2.2
        side.box("shade", a, b, low, high, out, out + 0.02)
        for i in range(8):
            side.box("dark", a, b, low + 0.06 + i * 0.14, low + 0.1 + i * 0.14, out + 0.02, out + 0.05)
        surround(side, a, b, low, high, out, out + 0.09)

    def opening(side, a, b, floor, face, arched=False, rail=True):
        """What fills one balcony between two piers: doors at the back, a parapet, bars, and a lintel."""
        base = LOW + floor * STOREY
        side.box("plaster", a, b, base - 0.12, base + 0.42, 0.0, face)
        side.box("plaster", a, b, base + 2.72, base + STOREY - 0.12, 0.0, face)
        side.box("back", a, b, base + 0.42, base + 2.72, 0.0, 0.03)
        window(side, a + 0.25, b - 0.2, base + 0.45, base + 2.4, 0.03, 3 if b - a > 2 else 2)
        if rail:
            bars(side, a, b, base + 0.42, face - 0.12, 0.72)
        if choose.random() < 0.18:  # Some are closed in with grilles.
            for i in range(11):
                side.box("iron", a, b, base + 1.22 + i * 0.13, base + 1.24 + i * 0.13, face - 0.1, face - 0.08)
        if arched:
            half, m, top = (b - a) / 2, (a + b) / 2, base + 2.72
            steps = 10
            for i in range(steps):  # The wall above the arch, in narrow uprights.
                u1, u2 = a + (b - a) * i / steps, a + (b - a) * (i + 1) / steps
                t = ((u1 + u2) / 2 - m) / half
                drop = 0.75 * (1 - math.sqrt(max(0, 1 - t * t)))
                side.box("plaster", u1, u2, top - drop, top + 0.01, face - 0.3, face)
                side.box("tan", u1 - 0.02, u2 + 0.02, top - drop, top - drop + 0.12, face, face + 0.05)

    def bay(side, a, b, face=0.75, crown=True, arched=False):
        """A cream bay standing out from the wall with two balconies on every floor."""
        gap, post = 0.55, 0.34
        m = a + (b - a) * 0.47
        for u1, u2 in ((a, a + gap), (m - post / 2, m + post / 2), (b - gap, b)):
            side.box("plaster", u1, u2, LOW - 0.12, ROOF + 0.35, 0.0, face)
        for floor in range(FLOORS):
            for u1, u2 in ((a + gap, m - post / 2), (m + post / 2, b - gap)):
                opening(side, u1, u2, floor, face, arched and floor == FLOORS - 1)
        side.box("plaster", a, b, ROOF - 0.15, ROOF + 0.4, 0.0, face)
        low, high = LOW + 0.42, LOW + split * STOREY - 0.38
        surround(side, a + gap, b - gap, low, high, face - 0.02, face + 0.12, 0.16)  # One frame round the lowest floors.
        cornice(side, a, b, LOW + split * STOREY - 0.22, face)
        for u in (a + gap, b - gap):  # Thin brown edges beside the upper floors.
            side.box("tan", u - 0.07, u + 0.07, LOW + split * STOREY + 0.3, ROOF - 0.38, face, face + 0.07)
        side.box("plaster", a - 0.06, b + 0.06, LOW - 0.35, LOW - 0.1, 0.0, face + 0.08)
        side.box("tan", a - 0.12, b + 0.12, LOW - 0.12, LOW + 0.02, 0.0, face + 0.16)
        if crown:
            cornice(side, a, b, ROOF + 0.35, face)
        lights.uplight(side, m, LOW + split * STOREY + 0.2, ROOF, face, lamp, place)

    def recess(side, a, b):
        """Between two bays: a dark red ribbed strip, balconies one side and small windows the other."""
        side.box("ribs", a, a + 0.42, LOW, ROOF + 0.5, 0.0, 0.16)
        for i in range(int((ROOF - LOW) / 0.3)):
            side.box("rib edge", a - 0.02, a + 0.44, LOW + i * 0.3, LOW + 0.05 + i * 0.3, 0.0, 0.2)
        split = b - (b - a) * 0.52
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            vent(side, (a + 0.42 + split) / 2, base)
            window(side, split + 0.12, b - 0.12, base + 0.3, base + 2.4, 0.0)
            side.box("plaster", split, b, base - 0.14, base + 0.36, 0.0, 0.62)
            bars(side, split, b, base + 0.36, 0.55, 0.72)
            if floor % 2 == 0:
                cooler(side, split - 0.35, base + 0.2, 0.0)
        side.box("white", split - 0.13, split - 0.04, LOW, ROOF, 0.02, 0.11)  # A drain pipe.
        side.box("rust", a, b, ROOF - 0.1, ROOF + 1.5, -0.1, 0.12)
        cornice(side, a, b, ROOF + 1.5, 0.1)
        lights.flood(side, (a + b) / 2, ROOF + 1.3, lamp, place, face=0.5)

    def plain(side, a, b, corner=None):
        """Flat wall with one framed opening and one small window on every floor."""
        flip = corner == "right"
        place_at = (lambda u: b - (u - a)) if flip else (lambda u: u)
        wide = min(1.75, (b - a) * 0.42)
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            u1, u2 = sorted((place_at(a + 0.55), place_at(a + 0.55 + wide)))
            low, high = base + 0.75, base + 2.4
            side.box("shade", u1, u2, low, high, 0.0, 0.02)
            window(side, u1 + 0.05, u2 - 0.05, low + 0.03, high - (0.03 if floor < split else 0.75), 0.02, 3 if floor < split else 2)
            surround(side, u1, u2, low, high, 0.0, 0.26 if floor >= split else 0.36, 0.15)
            if choose.random() < 0.3:
                cooler(side, (u1 + u2) / 2, low, 0.05)
            if b - a > 3.4:
                vent(side, place_at(b - 0.85), base)
        if corner:  # The lowest floors stand in tan, under a dark ledge.
            u1, u2 = sorted((place_at(a - 0.06), place_at(a + 0.85 + wide)))
            top = LOW + split * STOREY
            u3, u4 = sorted((place_at(a + 0.55), place_at(a + 0.55 + wide)))
            for s, t in ((u1, u3), (u4, u2)):
                side.box("tan wall", s, t, LOW, top, 0.0, 0.2)
            for low, high in ((LOW, LOW + 0.75), *((LOW + k * STOREY + 2.4, LOW + (k + 1) * STOREY + (0.75 if k < split - 1 else 0)) for k in range(split))):
                side.box("tan wall", u3, u4, low, high, 0.0, 0.2)
            side.box("trim", u1 - 0.1, u2 + 0.1, top, top + 0.16, 0.0, 0.4)
        u = place_at(a + 0.55 + wide + 0.45)  # A drain pipe between the two.
        side.box("white", u - 0.04, u + 0.04, LOW, ROOF, 0.0, 0.09)
        side.box("plaster", a, b, ROOF, ROOF + 1.0, -0.2, 0.0)
        side.box("trim", a - 0.05, b + 0.05, ROOF + 1.0, ROOF + 1.1, -0.3, 0.12)

    def long_side(side):
        """Bays and recesses in turn, with a plain strip at each end."""
        edge, bay_wide, gap = 2.2, 5.2, 3.6
        count = max(1, round((side.long - 2 * edge + gap) / (bay_wide + gap)))
        gap = (side.long - 2 * edge - count * bay_wide) / max(1, count - 1)
        for a, b in ((0, edge), (side.long - edge, side.long)):
            side.box("plaster", a, b, ROOF, ROOF + 1.0, -0.2, 0.0)
            side.box("trim", a - 0.05, b + 0.05, ROOF + 1.0, ROOF + 1.1, -0.3, 0.12)
            for floor in range(FLOORS):
                vent(side, (a + b) / 2, LOW + floor * STOREY)
        for u in (edge / 2, side.long - edge / 2):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)
        for i in range(count):
            a = edge + i * (bay_wide + gap)
            bay(side, a, a + bay_wide, arched=i % 2 == 1)
            if i < count - 1:
                recess(side, a + bay_wide, a + bay_wide + gap)
        side.box("plaster", 0, side.long, LOW - 0.3, LOW, -0.1, 0.12)
        side.box("tan", 0, side.long, LOW - 0.05, LOW + 0.07, 0.0, 0.2)

    def crown(side, a, b, out=0.06):
        """The dark wall behind a bay: it shows on both sides and rises over the roof, with two square vents."""
        side.box("rust", a, b, LOW, ROOF + 1.7, -0.2, out)
        cornice(side, a, b, ROOF + 1.7, out)
        for u in (a + (b - a) * 0.2, b - (b - a) * 0.2):
            side.box("plaster", u - 0.34, u + 0.34, ROOF + 0.9, ROOF + 1.55, out, out + 0.1)
            side.box("shade", u - 0.18, u + 0.18, ROOF + 1.05, ROOF + 1.4, out + 0.1, out + 0.12)

    def parapet(side):
        side.box("plaster", 0, side.long, ROOF, ROOF + 1.0, -0.2, 0.0)
        side.box("trim", -0.05, side.long + 0.05, ROOF + 1.0, ROOF + 1.1, -0.3, 0.12)
        lights.strip(side, 0, side.long, ROOF + 1.0, 0.09)
        side.box("plaster", 0, side.long, LOW - 0.35, LOW, -0.1, 0.12)
        side.box("tan", -0.1, side.long + 0.1, LOW - 0.05, LOW + 0.07, 0.0, 0.2)

    def ribbed(side, a, b):
        """The dark red ribbed strip with its pipes."""
        side.box("ribs", a, b, LOW, ROOF + 0.5, 0.0, 0.16)
        for i in range(3):
            u = a + (b - a) * (i + 0.5) / 3
            side.box("rib edge", u - 0.05, u + 0.05, LOW, ROOF + 0.5, 0.16, 0.25)
        for floor in range(FLOORS):
            side.box("white", a, b, LOW + floor * STOREY + 1.2, LOW + floor * STOREY + 1.27, 0.2, 0.27)

    def framed(side, m, wide, low=0.7, high=2.5, blind=0.0):
        """One brown-framed window on every floor; some have a green blind."""
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            window(side, m - wide / 2, m + wide / 2, base + low, base + high, 0.0)
            surround(side, m - wide / 2, m + wide / 2, base + low, base + high, 0.0, 0.2, 0.12)
            if choose.random() < blind:
                side.box("blind", m - wide / 2, m + wide / 2, base + low + 0.7, base + high, 0.09, 0.12)

    def inner_corner(side, a, b):
        """The set-back windows and landings where the two wings meet."""
        third = (b - a) / 3
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            vent(side, a + third * 0.5, base)
            window(side, a + third + 0.1, a + 2 * third, base + 0.4, base + 2.3, 0.0)
            side.box("plaster", a + 2 * third + 0.1, b, base - 0.12, base + 0.8, 0.0, 0.55)  # A landing of the stairs.
            side.box("lit" if floor % 2 == 0 else "shade", a + 2 * third + 0.1, b, base + 0.8, base + 2.85, 0.0, 0.03)
        side.box("white", a + third * 1.02, a + third * 1.02 + 0.09, LOW, ROOF, 0.0, 0.1)

    def court_left(side):
        """Block C facing gate 3: from the inner corner on, windows, the ribbed strip, the arched bay, a plain end."""
        parapet(side)
        inner_corner(side, 0.3, 4.6)
        ribbed(side, 4.9, 5.9)
        crown(side, 5.9, 13.4)
        bay(side, 6.4, 12.4, 0.75, False, True)
        framed(side, (13.4 + side.long) / 2 - 0.4, 1.5)
        corner_balcony(side, side.long - NOTCH, side.long, side.long)
        for u in (4.8, 14.6):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def court_right(side):
        """Block C beside the way in: corner windows, pipes, tall framed windows, the arched bay, the inner corner."""
        parapet(side)
        corner_balcony(side, 0, NOTCH, 0)
        plain(side, NOTCH, 3.6)
        framed(side, 4.6, 0.95, 0.4, 2.6, 0.25)
        crown(side, 5.7, 12.6)
        bay(side, 6.1, 12.2, 0.75, False, True)
        inner_corner(side, 12.9, side.long - 0.2)
        for u in (4.0, 13.4):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def corner_balcony(side, a, b, corner):
        """One side of an open balcony in a corner of the block; `corner` is the end where its pier stands."""
        pier = 0.55
        u1, u2 = (a + pier, b - 0.12) if corner == a else (a + 0.12, b - pier)
        side.box("rust", *sorted((corner, u1 if corner == a else u2)), LOW, ROOF + 1.0, -0.22, 0.04)
        side.box("rust", *((u2, b) if corner == a else (a, u1)), LOW, ROOF + 1.0, -0.22, 0.04)
        for floor in range(FLOORS + 1):
            base = LOW + floor * STOREY
            side.box("rust", u1, u2, max(LOW, base - 0.45), base + (0.5 if floor < FLOORS else 1.0), -0.2, 0.04)
            if floor < FLOORS:
                bars(side, u1, u2, base + 0.5, -0.12, 0.62, 4)

    def arched_end(side):
        """Block C's ends by gate 3 and towards Block E, from the user's photos of 28 December: an open
        balcony in each corner, two brown bands, and in the middle a pair of deep windows in one frame."""
        parapet(side)
        first, last = (OPEN[1], OPEN[2]) if side is sides[1] else (OPEN[4], OPEN[5])
        for a, b, corner in ((0, first, 0), (side.long - last, side.long, side.long)):
            corner_balcony(side, a, b, corner)
            for floor in range(FLOORS + 1):  # Floors, and the door at the back.
                base = LOW + floor * STOREY
                side.box("plaster", a + 0.05, b - 0.05, base - 0.14, base + 0.02, -NOTCH, -0.1)
                if floor < FLOORS:
                    window(side, a + 0.45, b - 0.45, base + 0.05, base + 2.2, 0.03 - NOTCH, 2)
        share = side.long / 13.2
        for a, b in ((4.4, 5.55), (9.6, 10.6)) if side is sides[1] else ((3.75, 4.75), (9.5, 10.4)):
            side.box("rust", a * share, b * share, LOW, ROOF + 0.9, 0.0, 0.07)
        deep_pair(side, 5.95 * share, 9.25 * share)
        for u in (1.7, side.long - 1.7):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def deep_pair(side, a, b, deep=0.42):
        """Two deep windows on every floor, in one brown frame for the lower floors and one for the upper."""
        m = (a + b) / 2
        holes = (a + 0.16, m - 0.3), (m + 0.3, b - 0.16)
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            low, high = base + 0.55, base + 2.45
            for u1, u2 in holes:
                window(side, u1, u2, low, high, 0.02, 2)
                for s, t in ((u1, u1 + 0.03), (u2 - 0.03, u2)):
                    side.box("rust", s, t, low, high, 0.05, deep - 0.01)
                side.box("rust", u1, u2, high - 0.03, high, 0.05, deep - 0.01)
            for u1, u2 in ((a, holes[0][0]), (holes[0][1], holes[1][0]), (holes[1][1], b)):
                side.box("plaster", u1, u2, low, high, 0.0, deep)
            side.box("plaster", a, b, base + 0.05 if floor == 0 else base - STOREY + 2.45, low, 0.0, deep)
        side.box("plaster", a, b, LOW + (FLOORS - 1) * STOREY + 2.45, ROOF + 0.4, 0.0, deep)
        for low, high in ((LOW + 0.2, LOW + split * STOREY - 0.35), (LOW + split * STOREY + 0.1, ROOF + 0.2)):
            surround(side, a, b, low, high, 0.0, deep + 0.12, 0.14)
        lights.uplight(side, m, LOW + 0.1, ROOF, deep, lamp, place)

    # ------------------------------------------------ the sides towards the lake, from the photos of 28 December.
    # Measured from the left as seen from the lake, so from the last corner back to the first.
    def brown_top(side, a, b, out=0.1):
        """The brown parapet over a recess, higher than its neighbours, with two square vents."""
        side.box("rust", a, b, ROOF - 0.1, ROOF + 1.6, -0.2, out)
        cornice(side, a, b, ROOF + 1.6, out)
        for u in (a + (b - a) * 0.2, b - (b - a) * 0.2):
            side.box("plaster", u - 0.34, u + 0.34, ROOF + 0.72, ROOF + 1.37, out, out + 0.1)
            side.box("shade", u - 0.18, u + 0.18, ROOF + 0.87, ROOF + 1.22, out + 0.1, out + 0.12)

    def deep_window(side, a, b, blind=0.0):
        """A plain opening on every floor, its window set back in shade behind a low railing."""
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            side.box("shade", a, b, base + 0.55, base + 2.5, 0.0, 0.02)
            window(side, a + 0.1, b - 0.1, base + 0.6, base + 2.4, 0.02, 3 if b - a > 2 else 2)
            bars(side, a, b, base + 0.55, 0.05, 0.6, 4)
            surround(side, a, b, base + 0.55, base + 2.5, 0.0, 0.1, 0.08)
            if choose.random() < 0.35:
                cooler(side, a + 0.45, base + 0.6, 0.08)
            elif choose.random() < blind:
                side.box("blind", a, b, base + 1.3, base + 2.5, 0.09, 0.11)

    def box_balcony(side, a, b, deep):
        """A balcony standing out like a box: solid sides, an open front with bars."""
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            side.box("plaster", a, b, base - 0.14, base + 0.4, 0.0, deep)
            side.box("plaster", a, b, base + 2.62, base + STOREY - 0.14, 0.0, deep)
            for u1, u2 in ((a, a + 0.14), (b - 0.14, b)):
                side.box("plaster", u1, u2, base + 0.4, base + 2.62, 0.0, deep * 0.45)
            side.box("back", a, b, base + 0.4, base + 2.62, 0.0, 0.02)
            window(side, a + 0.35, b - 0.3, base + 0.42, base + 2.4, 0.02, 2)
            bars(side, a + 0.05, b - 0.05, base + 0.4, deep - 0.12, 0.72)
            for u in (a + 0.06, b - 0.06):
                for k in range(5):
                    side.box("iron", u - 0.018, u + 0.018, base + 0.51 + k * 0.144, base + 0.545 + k * 0.144, deep * 0.45, deep - 0.1)

    def stairs(side, a, b):
        """The brown strip of the stairs, its barred windows half a floor off the others."""
        side.box("rust", a, b, LOW, ROOF, 0.0, 0.04)
        for floor in range(FLOORS):
            low = LOW + floor * STOREY + 1.5
            high = min(low + 1.7, ROOF - 0.25)
            window(side, a + 0.15, b - 0.15, low, high, 0.04, 4)
            side.box("tan", a, b, low - 0.16, low - 0.04, 0.0, 0.14)

    def pipes(side, *spots):
        for u in spots:
            side.box("white", u - 0.045, u + 0.045, LOW, ROOF, 0.0, 0.1)

    def lake_a(side):
        parapet(side)
        s = side.long / 48.0  # Measured on a longer wall first.
        plain(side, 0, 6.0 * s, "left")
        bay(side, 6.4 * s, 12.0 * s, 0.75, True, True)
        ribbed(side, 12.1 * s, 12.7 * s)
        for floor in range(FLOORS):
            vent(side, 13.4 * s, LOW + floor * STOREY)
            vent(side, 19.1 * s, LOW + floor * STOREY)
        deep_window(side, 14.2 * s, 16.0 * s)
        deep_window(side, 16.5 * s, 18.3 * s, 0.3)
        brown_top(side, 12.0 * s, 19.9 * s)
        bay(side, 20.2 * s, 25.6 * s, 0.75, True, True)
        ribbed(side, 25.7 * s, 26.3 * s)
        for floor in range(FLOORS):
            vent(side, 26.95 * s, LOW + floor * STOREY)
            vent(side, 35.0 * s, LOW + floor * STOREY)
        box_balcony(side, 27.6 * s, 30.2 * s, 1.0)
        side.box("back", 30.2 * s, 31.9 * s, LOW, ROOF - 0.1, 0.0, 0.02)  # The shaft between the two balconies.
        for floor in range(FLOORS):
            side.box("shade", 30.5 * s, 31.6 * s, LOW + floor * STOREY + 0.5, LOW + floor * STOREY + 2.5, 0.02, 0.03)
        box_balcony(side, 31.9 * s, 34.3 * s, 0.7)
        ribbed(side, 35.6 * s, 36.2 * s)
        brown_top(side, 25.6 * s, 36.3 * s)
        bay(side, 36.4 * s, 42.4 * s, 0.75, True, True)
        plain(side, 43.0 * s, side.long, "right")
        for u in (3.0, 16.0, 31.0, 45.4):
            lights.flood(side, u * s, ROOF + 0.9, lamp, place, face=0.12)

    def lake_b(side):
        """Block B from its end by Block C to the bend: a framed corner, an arched bay and the stairs."""
        parapet(side)
        plain(side, 0, 4.8, "left")
        framed(side, 6.0, 0.8, 0.95, 2.25)
        pipes(side, 5.1, 6.8)
        crown(side, 7.2, 13.4)
        bay(side, 7.5, 13.0, 0.75, False, True)
        ribbed(side, 13.4, 14.0)
        for floor in range(FLOORS):
            vent(side, 14.7, LOW + floor * STOREY)
        stairs(side, 15.6, 17.7)
        for u in (3.4, 16.6):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def lake_b_far(side):
        """From the bend on, towards Block A: a window column, the second arched bay, a framed corner."""
        parapet(side)
        deep_window(side, 0.6, 2.4, 0.2)
        for floor in range(FLOORS):
            vent(side, 3.1, LOW + floor * STOREY)
        ribbed(side, 3.6, 4.1)
        crown(side, 4.1, 9.5)
        bay(side, 4.3, 9.2, 0.75, False, True)
        plain(side, 9.6, side.long, "right")
        for u in (1.6, side.long - 1.6):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def step(side):
        """The short wall inside the notch in Block B's back."""
        parapet(side)
        framed(side, side.long / 2, 1.2)

    def lake_corner(side, a, b):
        """Floors and doors of the open balcony in Block C's corner by the lake."""
        for floor in range(FLOORS + 1):
            base = LOW + floor * STOREY
            side.box("plaster", a + 0.05, b - 0.05, base - 0.14, base + 0.02, -NOTCH, -0.1)
            if floor < FLOORS:
                window(side, a + 0.4, b - 0.3, base + 0.05, base + 2.2, 0.03 - NOTCH, 2)

    def lake_c(side):
        parapet(side)
        end = side.long
        corner_balcony(side, 0, NOTCH, 0)
        framed(side, 3.0, 1.4)
        ribbed(side, 4.4, 5.0)
        for floor in range(FLOORS):
            vent(side, 5.6, LOW + floor * STOREY)
            vent(side, 13.0, LOW + floor * STOREY)
        crown(side, 6.2, 12.4)
        bay(side, 6.6, 12.0, 0.75, False, True)
        ribbed(side, 13.5, 14.1)
        box_balcony(side, 14.6, 17.6, 1.1)
        stairs(side, 18.1, 20.1)
        crown(side, 20.6, end - 3.6)
        deep_pair(side, 21.6, end - 4.6)
        framed(side, end - 2.7, 0.75, 0.95, 2.25)
        corner_balcony(side, end - NOTCH, end, end)
        lake_corner(side, end - NOTCH, end)
        for u in (3.8, 16.0, end - 2.6):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def drive_c(side):
        parapet(side)
        end = side.long
        corner_balcony(side, 0, NOTCH, 0)
        ribbed(side, 1.9, 2.5)
        for floor in range(FLOORS):
            vent(side, 3.2, LOW + floor * STOREY)
            vent(side, 24.4, LOW + floor * STOREY)
        crown(side, 4.0, 10.4)
        bay(side, 4.4, 10.0, 0.75, False, True)
        deep_window(side, 11.1, 13.1)
        framed(side, 14.6, 1.3)
        ribbed(side, 16.0, 16.6)
        crown(side, 16.8, 23.4)
        bay(side, 17.2, 23.0, 0.75, False, True)
        ribbed(side, 25.1, 25.7)
        framed(side, 27.4, 1.5)
        corner_balcony(side, end - NOTCH, end, end)
        for u in (3.2, 13.6, 26.6):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def gap_end(side):
        """Block A towards Block B: a framed corner, a small window, a brown strip, an arched bay, and more windows."""
        parapet(side)
        plain(side, 0, 4.4, "left")
        crown(side, 4.7, 12.6)
        bay(side, 6.0, 12.0, 0.75, False, True)
        for floor in range(FLOORS):
            vent(side, 13.4, LOW + floor * STOREY)
        framed(side, 15.8, 1.5)
        for u in (2.4, 14.4):
            lights.flood(side, u, ROOF + 0.9, lamp, place, face=0.12)

    def bay_end(side):
        """A framed corner, a brown band and one arched bay."""
        parapet(side)
        plain(side, 0, 2.9, "left")
        crown(side, 2.9, side.long - 0.1)
        bay(side, 3.8, side.long - 0.5, 0.75, False, True)
        lights.flood(side, 1.5, ROOF + 0.9, lamp, place, face=0.12)
        lights.flood(side, side.long - 2.7, ROOF + 1.4, lamp, place, face=0.8)

    def road_end(side):
        """Block A towards Pragati Path: plain corners, brown recesses and an arched bay in the middle."""
        m, half = side.long / 2, 3.1
        flanks = (0, m - half - 1.3), (m + half + 1.3, side.long)
        for (a, b), corner in zip(flanks, ("left", "right")):
            plain(side, a, b, corner)
        side.box("rust", m - half - 1.3, m + half + 1.3, LOW, ROOF + 1.6, -0.2, 0.05)
        cornice(side, m - half - 1.3, m + half + 1.3, ROOF + 1.6, 0.05)
        bay(side, m - half, m + half, 0.9, True, True)
        for u in (m - half - 2.4, m + half + 2.4):
            lights.flood(side, u, ROOF + 0.9, lamp, place, 3000, face=0.12)
            lights.uplight(side, u, LOW + 2 * STOREY + 0.6, ROOF, 0.12, lamp, place, 700)
        side.box("plaster", 0, side.long, LOW - 0.3, LOW, -0.1, 0.2)

    def short_end(side):
        half = side.long / 2
        plain(side, 0, half - 0.6, "left")
        side.box("rust", half - 0.6, half + 0.6, LOW, ROOF + 1.4, -0.1, 0.06)
        side.box("trim", half - 0.7, half + 0.7, ROOF + 1.4, ROOF + 1.6, -0.2, 0.3)
        plain(side, half + 0.6, side.long, "right")
        side.box("plaster", 0, side.long, LOW - 0.3, LOW, -0.1, 0.12)
        for u in (half / 2, side.long - half / 2):
            lights.flood(side, u, ROOF + 0.9, lamp, place, 2600, face=0.12)
        lights.uplight(side, half, LOW + 0.1, ROOF, 0.06, lamp, place)

    sides = [Side(a, b, -1 if area > 0 else 1, draw) for a, b in zip(outline, outline[1:] + outline[:1])]
    drive, end = sides[0], sides[-1]
    if len(outline) > 6:  # Block B bends: what stands under and on it lines up with the straight way from end to end.
        drive = Side(outline[0], outline[2], sides[0].away, draw)
    looks = {"long": long_side, "short": short_end, "road": road_end, "court left": court_left, "court right": court_right,
             "arched end": arched_end, "bay end": bay_end, "gap end": gap_end, "bay end mirrored": bay_end,
             "lake A": lake_a, "lake B": lake_b, "lake B far": lake_b_far, "step": step, "notch": parapet, "lake C": lake_c, "drive C": drive_c}
    for (a, b), side, face in zip(zip(outline, outline[1:] + outline[:1]), sides, faces or ("long", "short", *("long",) * (len(sides) - 3), "road" if shops else "short")):
        if face:  # Some are measured from their other end.
            looks[face](Side(b, a, -side.away, draw) if face in ("lake A", "lake B", "lake B far", "lake C", "drive C", "bay end mirrored") else side)

    def finish():
        for part, items in groups.items():
            boxes(f"{name} {part}", items, materials[part], part == "lit")

    if not whole:
        lights.block_d(sides, ROOF, lamp, place)
        return finish()

    # ------------------------------------------------ the open parking level
    for side in () if corners_open else sides:
        if shops and side is end:
            continue
        bays = max(2, round(side.long / 4.4))
        for i in range(bays + 1):
            u = 0.4 + i * (side.long - 0.8) / bays
            side.box("white", u - 0.22, u + 0.22, 0.3, LOW, -0.95, -0.1)
            side.box("skirt", u - 0.24, u + 0.24, 0.3, 0.65, -0.97, -0.08)
    if corners_open:  # Block C's parking level is in around.py; only its ledge and roof are left.
        for side in sides:
            side.box("plaster", -0.9, side.long + 0.9, LOW - 0.44, LOW - 0.06, -0.2, 0.9)
            side.box("trim", -1.0, side.long + 1.0, LOW - 0.06, LOW + 0.06, -0.2, 1.0)
            side.box("trim", -0.95, side.long + 0.95, LOW - 0.56, LOW - 0.44, -0.2, 0.95)
        roof_of(flat, sides, ROOF)
        x, y = sides[3].at(12.9, 0.92)
        words(f"BLOCK-{name}", 0.42, place(x, LOW - 0.28, -y), sides[3].facing)
        return finish()
    raised_from = 1e9
    if name == "B":  # The end towards Block C stands higher: the paving rises to its pillars (the user's photo of 29 December).
        rise, raised_from, side = 0.62, drive.long - 5.4, sides[2]
        far = side.long - 0.05

        def sheet(part, material, points):
            up = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
            add_mesh(f"{name} {part}", points if up > 0 else points[::-1], [tuple(range(len(points)))], materials[material])

        sheet("raised floor", "bay floor", [(*side.at(u, out), rise) for u, out in ((0.05, -0.05), (far, -0.05), (far, -4.6), (0.05, -4.6))])
        sheet("raised floor", "bay floor", [(*side.at(u, out), up) for u, out, up in ((0.05, -4.6, rise), (far, -4.6, rise), (far, -6.0, 0.37), (0.05, -6.0, 0.37))])
        foot = 0.318
        sheet("slope", "setts", [(*side.at(u, out), up) for u, out, up in ((0.05, -0.05, rise), (far, -0.05, rise), (far, 2.7, foot), (0.05, 3.2, foot))])
        sheet("slope", "setts", [(*side.at(u, out), up) for u, out, up in ((0.05, -0.05, rise), (0.05, 3.2, foot), (-1.0, 1.9, foot), (-0.9, -0.05, foot))])
        sheet("slope", "setts", [(*side.at(u, out), up) for u, out, up in ((far, -0.05, rise), (far + 1.2, -0.05, foot), (far, 2.7, foot))])
        side.box("slate", -0.02, 0.12, 0.3, rise + 0.02, -5.2, -0.05)  # The dark step towards the drive.
        for i in range(4):
            u = 0.4 + i * (side.long - 0.8) / max(2, round(side.long / 4.4))
            if u < side.long:
                side.box("skirt", u - 0.24, u + 0.24, rise, rise + 0.28, -0.97, -0.08)
        round_sign = [(*side.at(0.4 + 0.27 * math.cos(math.tau * i / 24), -0.07), 2.0 + 0.27 * math.sin(math.tau * i / 24)) for i in range(24)]
        for points in (round_sign, round_sign[::-1]):
            add_mesh(f"{name} speed sign", points, [tuple(range(24))], materials["red"])
        for text, size, up in (("SPEED", 0.13, 2.05), ("MAX-10 KM/Hr", 0.068, 1.92)):
            x, y = side.at(0.4, -0.055)
            words(text, size, place(x, up, -y), side.facing)
        # Behind, against the garden wall: the generator on its black plinth, and the red fire pipe.
        (x1, y1), (x2, y2), (x3, y3) = ground(450, 311), by_side(-10.3, 23.0), by_side(-13.4, 13.4)
        for (xa, ya), (xb, yb) in (((x1, y1), (x2, y2)), ((x2, y2), (x3, y3))):
            run, turn = math.hypot(xb - xa, yb - ya), math.atan2(yb - ya, xb - xa)
            mx, my = (xa + xb) / 2 - math.sin(turn) * 0.2, (ya + yb) / 2 + math.cos(turn) * 0.2
            draw("red", mx, my, turn, run, 0.12, 2.0, 2.12)
        turn = math.atan2(y3 - y2, x3 - x2)
        gx, gy = x2 + math.cos(turn) * 1.9 - math.sin(turn) * 1.0, y2 + math.sin(turn) * 1.9 + math.cos(turn) * 1.0
        draw("slate", gx, gy, turn, 3.3, 1.35, 0.3, 0.6)
        draw("generator", gx, gy, turn, 3.0, 1.1, 0.62, 1.95)
        draw("generator blue", gx, gy, turn, 3.06, 1.16, 1.95, 2.05)
        draw("generator green", gx, gy, turn, 3.01, 1.12, 1.28, 1.34)
        draw("shade", gx, gy, turn, 0.5, 0.2, 2.05, 2.25)
        for a, b in ((-1.1, -0.3), (-0.1, 0.8)):
            mx, my = gx + math.cos(turn) * (a + b) / 2, gy + math.sin(turn) * (a + b) / 2
            draw("shade", mx, my, turn, b - a + 0.03, 1.105, 0.75, 1.85)
            draw("generator", mx, my, turn, b - a, 1.115, 0.765, 1.835)
    core = len(outline) == 4 and 5.5 or 4.6  # Stairs, lifts and closed rooms down the middle.
    for a, b in ((7, 15), (22, 29)) + (((36, 43),) if drive.long > 44 else ()):
        drive.box("white", a, b, 0.3, LOW, -core - 5.5, -core)
        drive.box("shade", (a + b) / 2 - 0.6, (a + b) / 2 + 0.6, 0.36, 2.5, -core, -core + 0.02)
    tones = ("dfe6ec", "3a4048", "8d2a2c", "c9ccd0", "1d2025", "f0f1f2", "6f7780")
    spots = max(2, round(drive.long / 4.4))
    step = (drive.long - 0.8) / spots
    for i in range(spots):  # Cars nose in between the pillars; the first one is under a cover.
        u = 0.4 + (i + 0.5) * step
        if i == 0 and shops:
            drive.box("cover cloth", u - 0.85, u + 0.85, 0.42, 1.18, -4.7, -0.5)
            drive.box("cover cloth", u - 0.72, u + 0.72, 1.18, 1.75, -3.9, -1.4)
        elif i % 3 != 1:
            parked(*drive.at(u, -2.7), drive.turn + math.pi / 2 + choose.uniform(-0.03, 0.03), tones[(i * 3) % 7], *((0.57,) if u > raised_from else ()))
        elif i % 2:
            for k in (-0.5, 0.55):  # Areca palms in white pots by the drive.
                x, y = drive.at(u + k, -0.35)
                draw("white", x, y, drive.turn, 0.5, 0.5, 0.3, 0.75)
                plant(palms[i % 2], x, 0.7, -y, 0.3)
        if i % 2 == 0:
            x, y = drive.at(u, -2.6)
            lamp("AREA", place(x, LOW - 0.12, -y), 30, (0.95, 0.97, 1.0), size=1.0)[name] = True

    if shops:  # Shops under the end towards the road: shutters, plain boards and one striped awning.
        end.box("white", 0, end.long, 0.3, LOW - 0.3, -6.0, -5.8)
        units = 5
        for i in range(units):
            a, b = i * end.long / units, (i + 1) * end.long / units
            end.box("plaster", a, a + 0.25, 0.2, LOW, -0.9, 0.0)
            end.box("plaster", b - 0.25, b, 0.2, LOW, -0.9, 0.0)
            end.box("board " + str(i % 3), a + 0.25, b - 0.25, 2.35, LOW - 0.12, -0.3, 0.1)
            if i in (1, 4):  # Shutter down.
                end.box("shutter", a + 0.25, b - 0.25, 0.25, 2.35, -0.6, -0.55)
                for k in range(16):
                    end.box("iron", a + 0.25, b - 0.25, 0.3 + k * 0.13, 0.31 + k * 0.13, -0.55, -0.54)
            else:
                end.box("lit", a + 0.3, b - 0.3, 0.5, 2.3, -2.6, -2.55)
                end.box("back", a + 0.25, b - 0.25, 0.25, 0.4, -2.6, 0.0)
                x, y = end.at((a + b) / 2, -1.2)
                lamp("AREA", place(x, 2.3, -y), 40, (1, 0.9, 0.74), size=1.2)[name] = True
        m = end.long / 2
        for i in range(22):  # The awning slopes down towards the road.
            a, b = m - 4.4 + i * 0.4, m - 4.0 + i * 0.4
            points = [(*end.at(u, out), up) for u, out, up in ((a, 0.1, 2.62), (b, 0.1, 2.62), (b, 2.3, 2.05), (a, 2.3, 2.05))]
            add_mesh(f"{name} awning", points, [(0, 1, 2, 3)], materials["awning " + "ab"[i % 2]])
        x, y = end.at(end.long - 1.45, 0.34)  # On the ledge over the lower corner.
        words(f"BLOCK-{name}", 0.34, place(x, LOW + 2 * STOREY + 0.38, -y), end.facing)
    else:
        x, y = drive.at(1.1, 0.06)
        words(f"BLOCK-{name}", 0.42, place(x, LOW + 0.35, -y), drive.facing)

    # ------------------------------------------------ the roof
    flat("roof", "roof", ROOF + 0.03)
    for a, b in ((8, 14.5), (drive.long - 16, drive.long - 9.5)):  # Stairs and tanks, set back.
        drive.box("plaster", a, b, ROOF, ROOF + 3.0, -10.5, -5.5)
        drive.box("trim", a - 0.3, b + 0.3, ROOF + 3.0, ROOF + 3.25, -10.8, -5.2)
        drive.box("shade", a + 1, a + 2, ROOF + 0.05, ROOF + 2.2, -5.5, -5.48)
        for k in range(2):
            drive.box("tank", a + 1 + k * 2.4, a + 2.6 + k * 2.4, ROOF + 3.25, ROOF + 4.7, -9, -7.4)
    finish()
