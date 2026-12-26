"""Block D's front towards Block E, its long side towards Gate 3, its open ground floor and its roof, from the
user's photos off Block E's roof and from the lane by the lit wall.

Places are pixels on the site plan (see gate3.ground). Along the front, v runs from the viewer's left to
right; `out` is towards Block E, so everything on the roof has a negative `out`.
"""
import math
import random

from gate3 import ground

LEFT, RIGHT, FAR_RIGHT, FAR_LEFT = (722, 210), (745, 270), (860, 235), (845, 178)
FLOORS, LOW, STOREY = 6, 3.0, 3.1
ROOF = LOW + FLOORS * STOREY


def on_front(x, y):
    """Whether a window of Block D lies on a side that is built here."""
    for a, b, most in ((LEFT, RIGHT, 99), (LEFT, FAR_LEFT, 99), (RIGHT, FAR_RIGHT, 2.4)):
        (x1, y1), (x2, y2) = ground(*a), ground(*b)
        run = math.hypot(x2 - x1, y2 - y1)
        if abs((x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)) / run < 0.4 and 0 < ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / run < min(run, most):
            return True
    return False


class Edge:
    """A line between two plan points; `out` is measured away from Block D."""

    def __init__(self, a, b, box):
        (self.x, self.y), (x2, y2) = ground(*a), ground(*b)
        mx, my = ground(793, 223)
        self.long = math.hypot(x2 - self.x, y2 - self.y)
        self.c, self.s = (x2 - self.x) / self.long, (y2 - self.y) / self.long
        self.side = -1 if -(mx - self.x) * self.s + (my - self.y) * self.c > 0 else 1
        self.turn, self.draw = math.atan2(self.s, self.c), box
        self.facing = self.turn + (math.pi if self.side > 0 else 0)

    def at(self, along, out=0.0):
        out *= self.side
        return self.x + self.c * along - self.s * out, self.y + self.s * along + self.c * out

    def box(self, material, a, b, low, high, out=0.0, deep=0.2):
        self.draw(material, *self.at((a + b) / 2, out), self.turn, b - a, deep, low, high)


def build(boxes, add_mesh, plant, palms, bushes, materials, place, words, car, lamp):
    choose = random.Random(61)
    groups = {}

    def box(material, x, y, turn, wide, deep, low, high):
        c, s = math.cos(turn), math.sin(turn)
        m = [c * wide, 0, -s * wide, 0, 0, high - low, 0, 0, -s * deep, 0, -c * deep, 0, x, (low + high) / 2, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffe2b0"})

    def flat(name, material, up, corners):
        points = [(*p, up) for p in corners]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
        add_mesh("D " + name, points if area > 0 else points[::-1], [tuple(range(len(points)))], materials[material])

    front = Edge(LEFT, RIGHT, box)
    wide, middle = front.long, front.long / 2

    def slant(edge, material, u1, up1, u2, up2, out, thick=0.028):
        """A flat bar from one point of a side to another, at any slope."""
        du, dz = u2 - u1, up2 - up1
        long = math.hypot(du, dz)
        n, x, y = thick / long, *edge.at((u1 + u2) / 2, out)
        m = [edge.c * du, dz, -edge.s * du, 0, -edge.c * dz * n, du * n, edge.s * dz * n, 0,
             -edge.s * thick, 0, -edge.c * thick, 0, x, (up1 + up2) / 2, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": "ffffff"})

    def rail(edge, a, b, base, out, closed=0.0):
        """A dark railing of crossed bars; `closed` is how high the security grille over it goes."""
        for up in (0.06, 0.2, 0.86):
            edge.box("iron", a, b, base + up, base + up + (0.06 if up > 0.5 else 0.035), out, 0.05)
        panels = max(1, round((b - a) / 1.15))
        wide = (b - a) / panels
        for i in range(panels + 1):
            u = a + i * wide
            edge.box("iron", u - 0.02, u + 0.02, base, base + (closed or 0.92), out, 0.045)
        for i in range(panels):
            u = a + i * wide
            for shift in (0, 0.13):
                slant(edge, "iron", u + shift, base + 0.2, u + wide - 0.13 + shift, base + 0.86, out)
                slant(edge, "iron", u + shift, base + 0.86, u + wide - 0.13 + shift, base + 0.2, out)
        if closed:
            for i in range(int((closed - 0.98) / 0.13) + 1):
                edge.box("iron", a, b, base + 0.98 + i * 0.13, base + 1.0 + i * 0.13, out, 0.02)

    def doors(edge, a, b, base, out, lit):
        """What stands behind a balcony: a cream wall, louvred doors in the middle and a window on each side."""
        edge.box("cream", a, b, base, base + 2.8, out - 0.05, 0.1)
        third = (b - a) / 3
        for i in range(3):
            u1, u2, low = a + i * third + 0.12, a + (i + 1) * third - 0.12, base + (0.1 if i == 1 else 0.95)
            edge.box("frame" if i != 1 else "trim", u1 - 0.06, u2 + 0.06, low - 0.06, base + 2.36, out + 0.01, 0.05)
            edge.box("lit" if lit and i != 1 else "glass", u1, u2, low, base + 2.3, out + 0.025, 0.05)
            if i == 1:
                for k in range(17):
                    edge.box("trim", u1, u2, low + 0.06 + k * 0.125, low + 0.13 + k * 0.125, out + 0.06, 0.03)
            edge.box("trim" if i == 1 else "frame", (u1 + u2) / 2 - 0.03, (u1 + u2) / 2 + 0.03, low, base + 2.3, out + 0.07, 0.04)

    def pots(edge, a, b, up, out, size=0.2):
        """Flowers and small shrubs in a row along a railing."""
        for i in range(int((b - a) / 0.55)):
            x, y = edge.at(a + 0.3 + i * 0.55 + choose.uniform(-0.12, 0.12), out)
            box("pot", x, y, edge.turn, 0.2, 0.2, up, up + 0.2)
            plant(bushes[i % 3], x, up + 0.24, -y, size * choose.uniform(0.7, 1.1))

    # ------------------------------------------------ the front
    left_side, right_side = Edge(LEFT, FAR_LEFT, box), Edge(RIGHT, FAR_RIGHT, box)
    front.box("brown", 1.7, wide - 1.7, LOW, ROOF, 0.08, 0.36)
    corners_at = ((-0.25, 2.1, left_side), (wide - 2.1, wide + 0.25, right_side))
    for floor in range(FLOORS):
        base = LOW + floor * STOREY
        for a, b, side in corners_at:  # Corner balconies, open on two sides.
            closed = 2.0 if floor > 2 else 0.0
            front.box("cream", a, b, base - 0.32, base + 0.62, 0.55, 1.3)
            doors(front, a + 0.3, b - 0.05, base + 0.4, 0.12, floor in (0, 5))
            rail(front, a + 0.05, b - 0.05, base + 0.62, 1.12, closed)
            side.box("cream", -1.19, 2.1, base - 0.32, base + 0.62, 0.1, 0.32)
            side.box("glass", 0.1, 2.05, base + 0.62, base + 2.78, 0.0, 0.08)
            rail(side, -1.1, 2.05, base + 0.62, 0.18, closed)
        a, b = middle - 2.65, middle + 2.65  # The wide middle balcony, sunk into its cream frame.
        front.box("cream", a, b, base - 0.32, base + 0.56, 0.8, 1.2)
        doors(front, a, b, base + 0.3, 0.34, floor in (1, 4))
        rail(front, a, b, base + 0.56, 1.2, 2.2 if floor > 3 else 0.0)
        if floor == 3:  # Closed in with sliding glass.
            front.box("glass", a, b, base + 0.9, base + 2.78, 1.1, 0.03)
            for i in range(6):
                u = a + i * (b - a) / 5
                front.box("frame", u - 0.03, u + 0.03, base + 0.56, base + 2.78, 1.13, 0.06)
            front.box("frame", a, b, base + 1.98, base + 2.03, 1.13, 0.06)
        if floor in (0, 2, 4, 5):
            pots(front, a, b, base + 0.56, 1.0)
        for u in (a + 0.04, b - 0.04):  # A dark line round every opening.
            front.box("trim", u - 0.05, u + 0.05, base + 0.56, base + 2.78, 1.42, 0.1)
        front.box("trim", a, b, base + 2.7, base + 2.8, 1.36, 0.1)
    ledge = LOW + 2 * STOREY - 0.12
    for a, b in ((middle - 3.4, middle - 2.65), (middle + 2.65, middle + 3.4)):
        front.box("cream", a, b, LOW, ROOF - 0.2, 0.8, 1.4)
        front.box("cream", a - 0.12, b + 0.12, LOW - 0.1, ledge, 0.88, 1.5)
    front.box("cream", middle - 3.55, middle + 3.55, LOW - 0.32, LOW + 0.5, 0.9, 1.52)
    front.box("trim", middle - 3.75, middle + 3.75, ledge, ledge + 0.14, 0.95, 1.7)
    front.box("cap", middle - 3.85, middle + 3.85, ledge + 0.14, ledge + 0.24, 1.0, 1.9)
    front.box("cream", middle - 3.4, middle + 3.4, ROOF - 0.42, ROOF - 0.1, 0.8, 1.4)
    # The weathered slab over it slopes down and away.
    profile = ((0.2, ROOF + 0.5), (2.1, ROOF + 0.02), (2.1, ROOF - 0.14), (0.2, ROOF + 0.3))
    points = [(*front.at(u, out), up) for u in (middle - 3.95, middle + 3.95) for out, up in profile]
    add_mesh("D slope", points, [(0, 1, 2, 3), (7, 6, 5, 4), *((i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4))], materials["cap"])
    x, y = front.at(middle, 1.66)
    words("BLOCK-D", 0.4, place(x, LOW + 0.1, -y), front.facing)
    # The brown crown with its two square vents.
    front.box("brown", 1.15, wide - 1.15, ROOF, ROOF + 1.6, 0.05, 0.6)
    front.box("cap", 0.8, wide - 0.8, ROOF + 1.6, ROOF + 1.78, 0.0, 1.2)
    front.box("cap", wide - 1.5, wide - 0.8, ROOF + 1.78, ROOF + 2.0, -0.3, 0.5)
    for u in (3.6, wide - 3.6):
        front.box("cream", u - 0.38, u + 0.38, ROOF + 0.68, ROOF + 1.4, 0.4, 0.14)
        front.box("shade", u - 0.2, u + 0.2, ROOF + 0.85, ROOF + 1.23, 0.46, 0.08)
    # The cream corners beside it: a small terrace each, a toothed cornice and a flood light.
    for a, b, side in corners_at:
        front.box("terrace", a, b, ROOF - 0.32, ROOF + 0.1, 0.5, 1.2)
        for edge, u1, u2, out in ((front, a, b, 1.1), (side, -0.98, 2.1, 0.16)):
            edge.box("cream", u1, u2, ROOF - 0.35, ROOF + 1.15, out, 0.2)
            edge.box("cap", u1 - 0.08, u2 + 0.08, ROOF + 1.15, ROOF + (1.27 if edge is front else 1.25), out, 0.42)
            for i in range(int((u2 - u1) / 0.24)):
                edge.box("cap", u1 + 0.04 + i * 0.24, u1 + 0.13 + i * 0.24, ROOF + 1.04, ROOF + 1.15, out + 0.13, 0.12)
        u = (a + b) / 2
        front.box("frame", u - 0.13, u + 0.13, ROOF + 0.82, ROOF + 1.0, 1.32, 0.2)
        front.box("glow", u - 0.1, u + 0.1, ROOF + 0.79, ROOF + 0.82, 1.33, 0.14)
        x, y = front.at(u, 1.7)
        lamp("POINT", place(x, ROOF + 0.7, -y), 90, (1, 0.78, 0.5), shadow_soft_size=0.1)["D"] = "night"

    # ------------------------------------------------ the long side towards Gate 3
    side, back = left_side, left_side.long
    for a, b in ((2.1, 4.7), (back - 5.2, back - 2.3)):
        side.box("cream", a, b, LOW - 0.1, ROOF + 0.9, 0.1, 0.4)
        side.box("cap", a - 0.1, b + 0.1, ROOF + 0.9, ROOF + 1.02, 0.1, 0.65)
    side.box("brown", 4.7, back - 5.2, LOW, ROOF, 0.0, 0.2)
    for a, b in ((6.0, 10.8), (12.7, back - 6.5)):
        side.box("cream", a + 0.5, b - 0.5, LOW, ROOF - 0.3, 0.06, 0.12)
        for u in (a + 0.25, b - 0.25):
            side.box("cream", u - 0.3, u + 0.3, LOW - 0.1, ROOF - 0.2, 0.35, 0.7)
        for floor in (0, 2, 4, 6):
            up = LOW + floor * STOREY
            side.box("cream", a + 0.5, b - 0.5, up - 0.45, up + (0.0 if floor == 6 else 0.15), 0.32, 0.64)
        for up, out in ((ledge, 0.0), (ROOF - 0.12, 0.1)):
            side.box("trim", a - 0.2, b + 0.2, up, up + 0.16, 0.45 + out, 0.95 + out)
        for i in range(3):  # Drain pipes.
            u = b - 1.0 - i * 0.16
            side.box("white", u - 0.045, u + 0.045, LOW, ROOF - 0.4, 0.2, 0.09)
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            for u, w, low, high in ((b - 1.75, 0.5, 1.55, 2.2), (a + 1.15, 0.95, 0.85, 2.3)) + (((a + b) / 2, 1.3, 0.85, 2.3),) * (b - a > 5.5):
                side.box("frame", u - w / 2 - 0.06, u + w / 2 + 0.06, base + low - 0.06, base + high + 0.06, 0.13, 0.06)
                side.box("lit" if choose.random() < 0.25 else "glass", u - w / 2, u + w / 2, base + low, base + high, 0.15, 0.06)
            if floor in (0, 2, 4):
                u = a + 2.4
                side.box("frame", u - 0.42, u + 0.42, base + 0.35, base + 0.9, 0.32, 0.34)
                side.box("shade", u - 0.3, u + 0.08, base + 0.42, base + 0.82, 0.5, 0.03)
    for floor in range(FLOORS):  # The stairs, lit all night.
        up = LOW + floor * STOREY + 1.5
        side.box("frame", 11.4, 12.1, up - 0.05, up + 1.05, 0.11, 0.05)
        side.box("lit", 11.45, 12.05, up, up + 1.0, 0.13, 0.05)
        side.box("frame", 11.45, 12.05, up + 0.48, up + 0.53, 0.16, 0.04)
        base = LOW + floor * STOREY  # The far corner's balcony.
        side.box("cream", back - 2.3, back + 0.2, base - 0.32, base + 0.62, 0.15, 0.5)
        side.box("glass", back - 2.2, back - 0.1, base + 0.62, base + 2.78, 0.0, 0.08)
        rail(side, back - 2.25, back + 0.1, base + 0.62, 0.32)
    for up in (0.12, 0.72):
        side.box("trim", 4.7, back - 5.2, ROOF + up, ROOF + up + 0.6, 0.05, 0.4)
    side.box("cap", 4.6, back - 5.1, ROOF + 1.32, ROOF + 1.46, 0.0, 0.7)
    for i in range(9):  # Palms and shrubs between it and the wall.
        x, y = side.at(1.0 + i * 1.5, 1.15)
        plant(palms[i % 2] if i % 3 == 0 else bushes[i % 3], x, 0.3, -y, 0.5 if i % 3 == 0 else 0.9)

    # ------------------------------------------------ the open ground floor
    corners = [ground(*p) for p in (LEFT, RIGHT, FAR_RIGHT, FAR_LEFT)]
    flat("floor", "bay floor", 0.42, corners)
    flat("ceiling", "white", LOW - 0.03, corners)
    ring = (LEFT, RIGHT, FAR_RIGHT, FAR_LEFT)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        edge = Edge(a, b, box)
        bays = max(2, round(edge.long / 4.6))
        for i in range(bays + 1):
            u = 0.5 + i * (edge.long - 1) / bays
            edge.box("white", u - 0.3, u + 0.3, 0.3, LOW, -0.45, 0.6)
            edge.box("skirt", u - 0.32, u + 0.32, 0.3, 0.6, -0.45, 0.64)
        edge.box("trim", -0.1, edge.long + 0.1, LOW - 0.35, LOW + 0.1, -0.05, 0.5)
    front.box("white", 3.4, wide - 3.0, 0.4, LOW, -10.0, 7.0)  # Stairs, lift and closed rooms in the middle.
    for u, out in ((3.0, -3.2), (wide - 3.0, -3.2), (1.7, -11), (wide - 1.4, -11), (6.5, -18)):
        x, y = front.at(u, out)
        lamp("AREA", place(x, LOW - 0.15, -y), 34, (0.95, 0.97, 1.0), size=1.2)["D"] = True

    # Four cars nose in before it, in the pairs of the photo.
    for u, out, tone in ((1.4, 2.7, "dfe6ec"), (3.7, 2.6, "f0f1f2"), (8.0, 2.8, "17181b"), (10.4, 2.8, "1c1d20")):
        car(*front.at(u, out), front.turn + math.pi / 2 + choose.uniform(-0.04, 0.04), tone)

    # ------------------------------------------------ the roof
    flat("terrace", "terrace", ROOF + 0.06, corners)
    right, far, left = Edge(RIGHT, FAR_RIGHT, box), Edge(FAR_RIGHT, FAR_LEFT, box), Edge(FAR_LEFT, LEFT, box)
    for edge, parts in ((right, ((0.2, 4.6, 1.25, 0.7), (4.6, 12.6, 1.6, 1.3), (12.6, 13.4, 1.0, 0.5), (13.4, 20.4, 1.6, 1.3), (20.4, right.long, 1.2, 0.7))),
                        (far, ((0, far.long * 0.45, 1.2, 0.7), (far.long * 0.45, far.long, 1.9, 0.9))),
                        (left, ((0, 7.5, 1.2, 0.7), (7.5, 17.5, 1.0, 0.5), (17.5, left.long - 0.6, 1.6, 1.3)))):
        for a, b, tall, coping in parts:
            edge.box("trim", a, b, ROOF, ROOF + tall, -0.15, 0.3)
            edge.box("cap", a - 0.05, b + 0.05, ROOF + tall, ROOF + tall + 0.16, -0.15, coping)
            if coping > 1:  # Piers carry the wide copings.
                for i in range(5):
                    u = a + 0.3 + i * (b - a - 0.6) / 4
                    edge.box("trim", u - 0.14, u + 0.14, ROOF, ROOF + tall, -0.45, 0.45)

    def room(a, b, near, back, tall, over=0.35):
        front.box("cream", a, b, ROOF, ROOF + tall, -(near + back) / 2, back - near)
        front.box("cap", a - over, b + over, ROOF + tall, ROOF + tall + 0.35, -(near + back) / 2, back - near + over * 2)
        front.box("slab", a + 0.15, b - 0.15, ROOF + tall + 0.3, ROOF + tall + 0.37, -(near + back) / 2, back - near - 0.3)

    room(1.7, 5.4, 5.2, 14.5, 5.6)  # Stairs and lift, with the water tank over them.
    room(5.4, 6.9, 5.2, 13.0, 3.3, 0.2)
    room(7.1, 9.3, 11.2, 13.6, 2.4, 0.15)
    front.box("shade", 5.55, 6.7, ROOF, ROOF + 2.3, -5.17, 0.1)
    front.box("frame", 7.7, 8.8, ROOF + 0.8, ROOF + 1.9, -11.17, 0.1)
    front.box("glass", 7.78, 8.72, ROOF + 0.88, ROOF + 1.82, -11.13, 0.08)
    # The red fire pump and its pipes against the stair room.
    for a, b, low, high, out in ((2.3, 3.6, 1.0, 1.12, -4.95), (2.3, 2.42, 0.1, 2.3, -4.95), (3.5, 3.62, 0.1, 1.5, -4.95), (2.3, 3.0, 2.2, 2.32, -4.95), (2.7, 3.3, 0.5, 0.95, -4.8)):
        front.box("red", a, b, ROOF + low, ROOF + high, out, 0.14)
    for i in range(6):  # Flower pots by the door.
        x, y = front.at(5.2 + i * 0.36, -4.7 + choose.uniform(-0.15, 0.15))
        box("pot", x, y, 0, 0.26, 0.26, ROOF + 0.06, ROOF + 0.34)
        plant(bushes[i % 3], x, ROOF + 0.42, -y, 0.26)
    for u, out, up in ((6.4, -13.3, 3.9), (6.9, -13.7, 3.2), (7.6, -13.4, 3.0), (8.6, -13.4, 3.0)):  # Satellite dishes.
        x, y = front.at(u, out)
        box("frame", x, y, 0, 0.06, 0.06, ROOF, ROOF + up)
        ring = [(x + 0.42 * math.cos(math.tau * i / 16) * front.c, y + 0.42 * math.cos(math.tau * i / 16) * front.s, ROOF + up + 0.42 * math.sin(math.tau * i / 16)) for i in range(16)]
        add_mesh("D dish", ring, [tuple(range(16))], materials["frame"])

    # A paved path runs along the right side.
    flat("path", "paving", 0.33, [right.at(-0.5, 0), right.at(-0.5, 2.7), right.at(17, 2.7), right.at(17, 0)])

    # Areca palms and shrubs along the wall on the lane side, as in the photo.
    x1, y1 = ground(757, 292)
    x2, y2 = ground(842, 264)
    for i in range(9):
        t = i / 8
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        plant(palms[i % 2] if i % 3 == 0 else bushes[i % 3], x, 0.3, -y, 0.6 if i % 3 == 0 else 1.3)

    for name, parts in groups.items():
        boxes("D " + name, parts, materials[name], name == "lit")
