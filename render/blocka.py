"""Blocks A and B: five floors of flats over open parking, from the user's photos at gate 1 (27 December).

Every side is built from upright strips, measured in metres from its first corner. The side towards the
drive follows the photo from gate 1, Block A's end towards Pragati Path the photo from the road. The
sides nobody has photographed repeat the pattern of the drive side.
"""
import math
import random

FLOORS, LOW, STOREY = 5, 3.0, 3.1
ROOF = LOW + FLOORS * STOREY
# Along the drive first, then the far end, the side away from the drive, and the end towards the road.
# Block A reaches 12 m nearer to the road than on the old plan, as the satellite picture shows.
A = [(-104.8, -62.5), (-80.3, -21.2), (-64.5, -30.4), (-89.65, -73.5)]
B = [(-74.8, -21.6), (-65, 10.3), (-54.2, 6), (-58.7, -11.8), (-63.9, -27.5)]


def around(outline, distance):
    """The outline moved outwards from its middle, corner by corner."""
    mx, my = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    return [(x + (x - mx) / math.hypot(x - mx, y - my) * distance * 1.4, y + (y - my) / math.hypot(x - mx, y - my) * distance * 1.4) for x, y in outline]


class Side:
    """One wall; u runs along it from its first corner, `out` away from the building."""

    def __init__(self, a, b, middle, draw):
        (self.x, self.y), (x2, y2) = a, b
        self.long = math.hypot(x2 - self.x, y2 - self.y)
        self.c, self.s = (x2 - self.x) / self.long, (y2 - self.y) / self.long
        self.away = -1 if -(middle[0] - self.x) * self.s + (middle[1] - self.y) * self.c > 0 else 1
        self.turn, self.draw = math.atan2(self.s, self.c), draw
        self.facing = self.turn + (math.pi if self.away > 0 else 0)

    def at(self, u, out=0.0):
        out *= self.away
        return self.x + self.c * u - self.s * out, self.y + self.s * u + self.c * out

    def box(self, material, a, b, low, high, back, front):
        """From `back` to `front`, both measured outwards from the wall."""
        self.draw(material, *self.at((a + b) / 2, (back + front) / 2), self.turn, b - a, front - back, low, high)


def build(name, outline, boxes, add_mesh, plant, palms, bushes, materials, lamp, place, words, parked, shops=False):
    """Draws one block; everything it makes is named after it."""
    choose = random.Random(ord(name))
    groups = {}

    def draw(material, x, y, turn, wide, deep, low, high):
        c, s = math.cos(turn), math.sin(turn)
        m = [c * wide, 0, -s * wide, 0, 0, high - low, 0, 0, -s * deep, 0, -c * deep, 0, x, (low + high) / 2, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffe2b0"})

    middle = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
    ring = outline if area > 0 else outline[::-1]

    def flat(part, material, up):
        add_mesh(f"{name} {part}", [(*p, up) for p in ring], [tuple(range(len(ring)))], materials[material])

    # The body of the flats.
    n = len(ring)
    body = add_mesh(f"{name} body", [(*p, LOW) for p in ring] + [(*p, ROOF) for p in ring],
                    [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2 * n))], materials["plaster"])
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
        side.box("lit" if choose.random() < 0.22 else "glass", a, b, low, high, out, out + 0.03)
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
        low, high = LOW + 0.42, LOW + 2 * STOREY - 0.38
        surround(side, a + gap, b - gap, low, high, face - 0.02, face + 0.12, 0.16)  # One frame round the lowest two floors.
        cornice(side, a, b, LOW + 2 * STOREY - 0.22, face)
        for u in (a + gap, b - gap):  # Thin brown edges beside the upper floors.
            side.box("tan", u - 0.07, u + 0.07, LOW + 2 * STOREY + 0.3, ROOF - 0.38, face, face + 0.07)
        side.box("plaster", a - 0.06, b + 0.06, LOW - 0.35, LOW - 0.1, 0.0, face + 0.08)
        side.box("tan", a - 0.12, b + 0.12, LOW - 0.12, LOW + 0.02, 0.0, face + 0.16)
        if crown:
            cornice(side, a, b, ROOF + 0.35, face)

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
            window(side, u1 + 0.05, u2 - 0.05, low + 0.03, high - (0.03 if floor < 2 else 0.75), 0.02, 3 if floor < 2 else 2)
            surround(side, u1, u2, low, high, 0.0, 0.26 if floor > 1 else 0.36, 0.15)
            if choose.random() < 0.3:
                cooler(side, (u1 + u2) / 2, low, 0.05)
            if b - a > 3.4:
                vent(side, place_at(b - 0.85), base)
        if corner:  # The lowest two floors stand in tan, under a dark ledge.
            u1, u2 = sorted((place_at(a - 0.06), place_at(a + 0.85 + wide)))
            top = LOW + 2 * STOREY
            u3, u4 = sorted((place_at(a + 0.55), place_at(a + 0.55 + wide)))
            for s, t in ((u1, u3), (u4, u2)):
                side.box("tan wall", s, t, LOW, top, 0.0, 0.2)
            for low, high in ((LOW, LOW + 0.75), (LOW + 2.4, LOW + STOREY + 0.75), (LOW + STOREY + 2.4, top)):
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
        for i in range(count):
            a = edge + i * (bay_wide + gap)
            bay(side, a, a + bay_wide, arched=i % 2 == 1)
            if i < count - 1:
                recess(side, a + bay_wide, a + bay_wide + gap)
        side.box("plaster", 0, side.long, LOW - 0.3, LOW, -0.1, 0.12)
        side.box("tan", 0, side.long, LOW - 0.05, LOW + 0.07, 0.0, 0.2)

    def road_end(side):
        """Block A towards Pragati Path: plain corners, brown recesses and an arched bay in the middle."""
        m, half = side.long / 2, 3.1
        flanks = (0, m - half - 1.3), (m + half + 1.3, side.long)
        for (a, b), corner in zip(flanks, ("left", "right")):
            plain(side, a, b, corner)
        side.box("rust", m - half - 1.3, m + half + 1.3, LOW, ROOF + 1.6, -0.2, 0.05)
        cornice(side, m - half - 1.3, m + half + 1.3, ROOF + 1.6, 0.05)
        bay(side, m - half, m + half, 0.9, True, True)
        side.box("plaster", 0, side.long, LOW - 0.3, LOW, -0.1, 0.2)

    def short_end(side):
        half = side.long / 2
        plain(side, 0, half - 0.6, "left")
        side.box("rust", half - 0.6, half + 0.6, LOW, ROOF + 1.4, -0.1, 0.06)
        side.box("trim", half - 0.7, half + 0.7, ROOF + 1.4, ROOF + 1.6, -0.2, 0.3)
        plain(side, half + 0.6, side.long, "right")
        side.box("plaster", 0, side.long, LOW - 0.3, LOW, -0.1, 0.12)

    sides = [Side(a, b, middle, draw) for a, b in zip(outline, outline[1:] + outline[:1])]
    drive, end = sides[0], sides[-1]
    long_side(drive)
    short_end(sides[1])
    for side in sides[2:-1]:
        long_side(side)
    (road_end if shops else short_end)(end)

    # ------------------------------------------------ the open parking level
    for side in sides:
        if shops and side is end:
            continue
        bays = max(2, round(side.long / 4.4))
        for i in range(bays + 1):
            u = 0.4 + i * (side.long - 0.8) / bays
            side.box("white", u - 0.22, u + 0.22, 0.3, LOW, -0.95, -0.1)
            side.box("skirt", u - 0.24, u + 0.24, 0.3, 0.65, -0.97, -0.08)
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
            parked(*drive.at(u, -2.7), drive.turn + math.pi / 2 + choose.uniform(-0.03, 0.03), tones[(i * 3) % 7])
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
    for part, items in groups.items():
        boxes(f"{name} {part}", items, materials[part], part == "lit")
    return body
