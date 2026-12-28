"""Block E above its open parking level, side by side from the user's photos; gate3.py builds the side facing Block F.

Seen in photos: the front by Gate 3, the side facing Block D (from its roof), the lawn side and the wall
beside the temple. The end by Block C is not in any photo and continues the brown corner next to it.
"""
import math
import random

from blocka import Side
import lights

LOW, STOREY, FLOORS = 3.0, 3.1, 10
ROOF = LOW + FLOORS * STOREY
SPLIT = LOW + 2 * STOREY  # The dark ledge over the lowest two floors.


def build(corners, boxes, materials, lamp, place):
    """corners: the inner corner by the temple, then anticlockwise: end by Block C, side to Block F, side to Block D, front."""
    choose = random.Random(17)
    groups = {}

    def draw(material, x, y, turn, wide, deep, low, high):
        c, s = math.cos(turn), math.sin(turn)
        m = [c * wide, 0, -s * wide, 0, 0, high - low, 0, 0, -s * deep, 0, -c * deep, 0, x, (low + high) / 2, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": choose.choice(("ffcf78", "ffdc9a", "ffe7b8")) if material == "lit" else "ffffff"})

    sides = [Side(a, b, -1, draw) for a, b in zip(corners, corners[1:] + corners[:1])]
    lawn, end, _, to_d, front, court = sides

    def rail(side, a, b, base, out, tall=0.95):
        """A dark railing of slim uprights."""
        for up in (0.06, tall):
            side.box("rails", a, b, base + up - 0.03, base + up + 0.03, out, out + 0.05)
        count = max(2, round((b - a) / 0.16))
        for i in range(count + 1):
            u = a + (b - a) * i / count
            side.box("rails", u - 0.012, u + 0.012, base, base + tall, out + 0.01, out + 0.035)

    def panes(side, a, b, low, high, out, parts=2, material="dark"):
        side.box("lit" if choose.random() < 0.3 else "glass", a, b, low, high, out, out + 0.03)
        for i in range(parts + 1):
            u = a + (b - a) * i / parts
            side.box(material, u - 0.035, u + 0.035, low, high, out, out + 0.08)
        for up in (low, high):
            side.box(material, a - 0.035, b + 0.035, up - 0.035, up + 0.035, out, out + 0.08)

    def surround(side, a, b, low, high, back, out, wide=0.14, material="trim"):
        side.box(material, a - wide, a, low - wide, high + wide, back, out)
        side.box(material, b, b + wide, low - wide, high + wide, back, out)
        side.box(material, a, b, low - wide, low, back, out)
        side.box(material, a, b, high, high + wide, back, out)

    def cooler(side, u, up, out=0.0):
        side.box("ac", u - 0.4, u + 0.4, up, up + 0.55, out, out + 0.32)
        side.box("dark", u - 0.3, u + 0.08, up + 0.08, up + 0.47, out + 0.32, out + 0.335)

    def windows(side, m, wide, out=0.04, low=0.85, high=2.35, grey=False, coolers=0.12, first=0):
        """One dark-framed window on every floor in a thin raised edge."""
        for floor in range(first, FLOORS):
            base = LOW + floor * STOREY
            panes(side, m - wide / 2, m + wide / 2, base + low, base + high, out)
            surround(side, m - wide / 2, m + wide / 2, base + low, base + high, out, out + 0.1, 0.1, "wall" if grey else "trim")
            if choose.random() < coolers:
                cooler(side, m, base + low - 0.62, out)

    def wall(side, a, b, out, material="wall"):
        """A plain strip from the ledge over the parking level to the roof's edge."""
        side.box(material, a, b, LOW - 0.1, ROOF + 0.85, -0.2, out)
        side.box("cap", a - 0.04, b + 0.04, ROOF + 0.85, ROOF + 0.98, -0.3, out + 0.12)

    def pipes(side, u, out):
        for k in range(3):
            side.box("rails" if k else "wall", u + k * 0.17, u + k * 0.17 + 0.09, LOW, ROOF, out, out + 0.1)

    def bay(side, a, b, holes, out=0.95, left=0.55, right=0.55, crown=True):
        """Balconies one over the other in a cream frame between two grey-brown piers, under a crown with two vents."""
        for u1, u2 in ((a, a + left), (b - right, b)):
            side.box("trim", u1, u2, LOW - 0.1, ROOF + 0.4, 0.0, out - 0.12)
        inner_a, inner_b = a + left, b - right
        edges = [inner_a, *(u for hole in holes for u in hole), inner_b]
        for u1, u2 in zip(edges[::2], edges[1::2]):  # Cream uprights.
            side.box("wall", u1, u2, LOW - 0.1, ROOF + 0.4, 0.0, out)
        for floor in range(FLOORS):
            base = LOW + floor * STOREY
            for u1, u2 in holes:
                side.box("wall", u1, u2, base - 0.12, base + 0.42, 0.0, out - 0.03)
                side.box("wall", u1, u2, base + 2.75, base + STOREY - 0.12, 0.0, out - 0.03)
                closed = choose.random()
                if closed < 0.25:  # Closed in with white sliding windows, as many are.
                    panes(side, u1, u2, base + 0.45, base + 2.74, out - 0.3, max(2, round((u2 - u1) / 0.8)), "white")
                else:
                    side.box("back", u1, u2, base + 0.42, base + 2.75, 0.0, 0.03)
                    m = u1 + (u2 - u1) * 0.55
                    panes(side, m - min(0.95, (u2 - u1) * 0.4), m + min(0.95, (u2 - u1) * 0.4), base + 0.45, base + 2.5, 0.03, 2, "white" if choose.random() < 0.5 else "dark")
                rail(side, u1, u2, base + 0.42, out - 0.12, 0.72)
        first, last = holes[0][0], holes[-1][1]
        side.box("trim", a - 0.12, b + 0.12, SPLIT - 0.16, SPLIT + 0.06, 0.0, out + 0.3)  # The ledge.
        for low, high in ((LOW + 0.3, SPLIT - 0.38), (SPLIT + 0.28, ROOF - 0.1)):  # Thin dark frames tie the balconies together.
            surround(side, first, last, low, high, out - 0.02, out + 0.09, 0.13)
        lights.strip(side, a, b, SPLIT - 0.16, out + 0.26)
        if crown:
            side.box("trim", a - 0.06, b + 0.06, ROOF + 0.4, ROOF + 1.7, -0.3, out + 0.05)
            side.box("cap", a - 0.3, b + 0.3, ROOF + 1.7, ROOF + 1.86, -0.4, out + 0.35)
            for u in (a + (b - a) * 0.2, b - (b - a) * 0.2):
                side.box("wall", u - 0.32, u + 0.32, ROOF + 0.74, ROOF + 1.38, out + 0.05, out + 0.14)
                side.box("dark", u - 0.17, u + 0.17, ROOF + 0.89, ROOF + 1.23, out + 0.14, out + 0.16)
            lights.strip(side, a - 0.2, b + 0.2, ROOF + 1.7, out + 0.3)

    def base_ledge(side):
        side.box("wall", 0, side.long, LOW - 0.35, LOW - 0.05, -0.1, 0.14)
        side.box("trim", 0, side.long, LOW - 0.06, LOW + 0.06, 0.0, 0.22)

    # The front by Gate 3: windows, the framed balconies, windows; the name stands under the right-hand column.
    long = front.long
    wall(front, 0, 3.6, 0.04)
    windows(front, 1.75, 1.15)
    bay(front, 3.6, 8.9, [(5.35, 7.35)], 0.7, 1.1, 1.0)
    wall(front, 8.9, long, 0.04)
    windows(front, 10.75, 1.3)

    # The side facing Block D, from its roof: the lane corner is at 0, the corner by Gate 3 at the end.
    bay(to_d, 0.0, 4.3, [(1.15, 3.25)], 0.95, 0.4, 0.4)
    to_d.box("trim", 4.3, 7.9, LOW, ROOF + 0.9, -0.2, 0.05)
    pipes(to_d, 4.5, 0.05)
    windows(to_d, 5.55, 0.55, 0.05, 1.2, 2.2, True, 0)
    for floor in range(FLOORS):  # Rooms with brown panels under their windows.
        base = LOW + floor * STOREY
        panes(to_d, 6.35, 7.8, base + 0.85, base + 2.5, 0.05)
        to_d.box("trim", 6.25, 7.9, base - 0.35, base + 0.75, 0.0, 0.42)
        if floor % 3 == 1:
            cooler(to_d, 7.1, base + 0.78, 0.1)
    bay(to_d, 7.9, 11.6, [(8.75, 10.75)], 0.95, 0.35, 0.35)
    for floor in range(FLOORS):  # Narrow balconies set back beside it.
        base = LOW + floor * STOREY
        to_d.box("back", 11.6, 13.0, base + 0.3, base + 2.8, 0.0, 0.03)
        panes(to_d, 11.8, 12.8, base + 0.35, base + 2.4, 0.03, 2, "white")
        to_d.box("wall", 11.6, 13.0, base - 0.2, base + 0.3, 0.0, 0.5)
        rail(to_d, 11.62, 12.98, base + 0.3, 0.42, 0.75)
    to_d.box("trim", 13.0, 15.3, LOW, ROOF + 1.1, -0.2, 0.3)
    windows(to_d, 14.1, 0.75, 0.3, 1.0, 2.2, True, 0)
    pipes(to_d, 14.85, 0.3)
    bay(to_d, 15.3, 20.9, [(16.05, 17.8), (18.35, 20.1)], 0.95, 0.3, 0.3)
    bay(to_d, 20.9, 24.6, [(21.7, 23.8)], 0.8, 0.3, 0.3)
    for floor in range(FLOORS):  # Balconies open on two sides at the corner by Gate 3.
        base, a, b, out = LOW + floor * STOREY, 24.7, to_d.long - 0.05, 1.15
        to_d.box("wall", a, b, base - 0.14, base + 0.4, 0.0, out)
        to_d.box("trim", a - 0.04, b + 0.04, base + 0.4, base + 0.46, 0.0, out + 0.05)
        to_d.box("back", a, b, base + 0.42, base + 2.9, 0.0, 0.03)
        panes(to_d, a + 0.4, b - 0.4, base + 0.45, base + 2.5, 0.03, 2, "white" if floor % 3 else "dark")
        rail(to_d, a, b, base + 0.46, out - 0.1, 0.8)
        for u in (a, b - 0.05):
            for k in range(7):
                to_d.box("rails", u, u + 0.03, base + 0.46, base + 1.26, 0.1 + k * 0.15, 0.13 + k * 0.15)
            to_d.box("rails", u, u + 0.05, base + 1.2, base + 1.26, 0.0, out - 0.05)
    wall(to_d, 24.6, to_d.long, 0.04)
    to_d.box("wall", 24.7, to_d.long, ROOF - 0.1, ROOF + 0.5, 0.0, 1.15)

    # Beside the temple: a plain corner, a brown strip, a cream room standing out, small windows by the inner corner.
    wall(court, 0, 5.4, 0.04)
    windows(court, 3.1, 1.2)
    court.box("trim", 5.4, 7.2, LOW, ROOF + 0.6, -0.2, 0.05)
    windows(court, 6.3, 0.6, 0.05, 1.1, 2.2, True, 0)
    wall(court, 7.2, 12.4, 0.9)
    windows(court, 9.8, 1.5, 0.9)
    court.box("trim", 7.1, 12.5, LOW - 0.12, LOW + 0.08, 0.0, 1.1)
    wall(court, 12.4, court.long, 0.04)
    windows(court, 14.4, 0.95)

    # The lawn side: the stairs' lit windows, the wide balconies in their frame, and the brown corner by Block C.
    lawn.box("trim", 0, 2.4, LOW, ROOF + 0.6, -0.2, 0.05)
    for floor in range(FLOORS):
        base = LOW + floor * STOREY
        lawn.box("frosted", 0.5, 1.7, base + 1.3, base + 2.2, 0.05, 0.09)
        surround(lawn, 0.5, 1.7, base + 1.3, base + 2.2, 0.05, 0.13, 0.07, "dark")
        lawn.box("dark", 0.5, 1.7, base + 1.72, base + 1.78, 0.09, 0.12)
    bay(lawn, 2.4, 9.7, [(3.75, 8.05)], 0.95, 0.75, 1.1)
    wall(lawn, 9.7, 11.9, 0.04)
    wall(lawn, 11.9, lawn.long + 0.06, 0.06, "trim")
    windows(lawn, 13.4, 1.25, 0.06)

    # The end by Block C, not photographed: the brown corner turns it, then plain wall with two rows of windows.
    wall(end, -0.06, 3.0, 0.06, "trim")
    wall(end, 3.0, end.long, 0.04)
    windows(end, 4.9, 1.2)
    windows(end, 8.6, 1.2)
    end.box("trim", 6.2, 7.3, LOW, ROOF + 0.6, -0.2, 0.08)
    pipes(end, 6.5, 0.08)

    for a, b, back in ((8.0, 14.0, -8.5), (19.0, 24.0, -8.0)):  # Stair rooms and water tanks on the roof.
        to_d.box("wall", a, b, ROOF, ROOF + 3.0, back, -3.5)
        to_d.box("cap", a - 0.3, b + 0.3, ROOF + 3.0, ROOF + 3.2, back - 0.3, -3.2)
        for u in (a + 1.0, a + 3.2):
            to_d.box("dark", u, u + 1.5, ROOF + 3.2, ROOF + 4.6, back + 1.0, back + 2.5)
    for side in (lawn, end, to_d, front, court):
        base_ledge(side)
    for part, items in groups.items():
        boxes(f"E {part}", items, materials[part], part == "lit")
