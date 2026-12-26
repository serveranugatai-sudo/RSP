"""Block F's ground floor, from the user's videos: three driveways, the parking bays and the lobby.

Drawn on the 48 x 22 m rectangle like everything else of Block F: x runs from the Block E end to the
club house end, y runs north. Driveways 1 and 2 go straight through. Driveway 3 is cut by the lobby,
which runs from driveway 2 to the far end: a marble porch on its north side, parking on its south.
"""
import math
import random

FLOOR, TOP = 0.57, 2.98
TALL = TOP - FLOOR
WAYS = ((-19.3, -14.2), (-4.9, 0.25), (9.6, 14.7))  # The three driveways, x from and to.
COLUMNS = (-23.0, -19.7, -13.8, -9.5, -5.3, 0.65, 4.9, 9.2, 15.1, 19.2, 23.0)
LOBBY = (1.6, 23.3, 0.6, 4.4)  # x from, to; y from, to.
SOFFIT = 2.84
TRAYS = ((2.2, 7.4, "purple"), (8.0, 10.3, "stripes"), (10.9, 13.2, "stripes"), (13.9, 17.3, "plain"), (18.0, 21.8, "plain"))


def build(boxes, add_mesh, materials, lamp, place, car, bike):
    choose = random.Random(12)
    groups = {}

    def box(material, x1, x2, y1, y2, low, high):
        groups.setdefault(material, []).append({"m": [x2 - x1, 0, 0, 0, 0, high - low, 0, 0, 0, 0, y2 - y1, 0, (x1 + x2) / 2, (low + high) / 2, -(y1 + y2) / 2, 1], "c": "ffffff"})

    def light(x, y, up, power, size, color=(0.93, 0.96, 1.0)):
        lamp("AREA", place(x, up, -y), power, color, size=size)

    def floor(name, material, x1, x2, y1, y2, up):
        add_mesh("tower " + name, [(x1, y1, up), (x2, y1, up), (x2, y2, up), (x1, y2, up)], [(0, 1, 2, 3)], materials[material])

    # ------------------------------------------------ floors, slopes and planters
    floor("bays", "bay floor", -23.6, 23.6, -10.65, 10.65, FLOOR + 0.004)
    for i, (x1, x2) in enumerate(WAYS):
        ends = (-10.65, 10.65) if i < 2 else (-10.65, -4.1)
        floor("driveway", "octagons", x1 + 0.35, x2 - 0.35, *ends, FLOOR + 0.01)
        for side in (-1, 1):
            edge, foot = side * 10.68, side * 13.5
            corners = [(x1, edge, FLOOR + 0.012), (x2, edge, FLOOR + 0.012), (x2, foot, 0.345), (x1, foot, 0.345)]
            add_mesh("tower slope", corners[:: -side], [(0, 1, 2, 3)], materials["setts"])
            box("slate edge", x1, x2, min(edge, edge + side * 0.3), max(edge, edge + side * 0.3), 0.3, FLOOR + 0.02)

    # ------------------------------------------------ columns, beams and ceiling
    def solid(x, y):
        """Whether a spot is inside the lobby and the closed rooms round it."""
        return (x > 1.2 and -3.9 < y < 6.2) or (x > 14.8 and -3.9 < y < 6.7) or (x > 18.4 and y > 0)

    for x in COLUMNS:
        for y in (-9.7, -3.4, 3.4, 9.7):
            if solid(x, y) or (x == 9.2 and abs(y) < 5):
                continue
            wide = 0.36 if abs(y) < 9 else 0.38
            box("white", x - wide, x + wide, y - wide, y + wide, FLOOR, TOP)
            box("skirt", x - wide - 0.02, x + wide + 0.02, y - wide - 0.02, y + wide + 0.02, FLOOR, FLOOR + 0.2)
        if not solid(x, 0) and x < 1:
            box("white", x - 0.17, x + 0.17, -10.0, 10.0, TOP - 0.36, TOP)
        else:
            box("white", x - 0.17, x + 0.17, -10.0, -4.0, TOP - 0.36, TOP)
            if x < 18:
                box("white", x - 0.17, x + 0.17, 6.7, 10.0, TOP - 0.36, TOP)
    for y in (-9.7, -3.4, 3.4, 9.7):
        box("white", -23.3, 0.6 if abs(y) < 9 else 23.3, y - 0.2, y + 0.2, TOP - 0.37, TOP - 0.01)
    # The ceiling, open above the lobby's sunken panels.
    box("white", -23.4, LOBBY[0], -10.5, 10.5, TOP, TOP + 0.04)
    box("white", LOBBY[0], 23.4, -10.5, LOBBY[2], TOP, TOP + 0.04)
    box("white", LOBBY[0], 23.4, LOBBY[3], 10.5, TOP, TOP + 0.04)

    # Bay numbers on the beams, facing both ways.
    for x in (-21.5, -11.8, -7.3, 2.9, 7.0, 17.1):
        for y in (-9.92, 9.92):
            box("sign", x - 0.28, x + 0.28, y - 0.015, y + 0.015, TOP - 0.3, TOP - 0.06)
    for x in (-19.7, -13.8, -5.3):
        for y in (-6.5, 0, 6.5):
            box("sign", x - 0.19, x + 0.19, y - 0.25, y + 0.25, TOP - 0.31, TOP - 0.07)

    # Tubes over the driveways and between the bays.
    for x in (-21.8, -16.75, -9.5, -2.3):
        for y in (-7.0, 0.2, 7.0):
            box("tube", x - 0.6, x + 0.6, y - 0.05, y + 0.05, TOP - 0.07, TOP - 0.02)
            light(x, y, TOP - 0.12, 34 if x in (-16.75, -2.3) else 20, 1.2)
    for x, y in ((4.9, -7.4), (12.1, -7.2), (17.6, -7.2), (21, -7.2), (4.9, 8.6), (17.0, 8.6)):
        box("tube", x - 0.6, x + 0.6, y - 0.05, y + 0.05, TOP - 0.07, TOP - 0.02)
        light(x, y, TOP - 0.12, 30, 1.2)

    # ------------------------------------------------ driveway 1: the staircase among the bays
    for y1, y2 in ((0.2, 0.4), (2.9, 3.1)):
        box("white", -23.4, -19.9, y1, y2, FLOOR, TOP)
    box("white", -23.5, -23.3, 0.2, 3.1, FLOOR, TOP)
    for i in range(9):
        box("black tile", -20.2 - i * 0.29, -19.9 - i * 0.29, 0.4, 2.9, FLOOR, FLOOR + 0.17 * (i + 1))
    for i in range(3):
        box("steel", -20.05 - i * 0.87, -20.0 - i * 0.87, 1.6, 1.65, FLOOR + 0.17 + i * 0.5, FLOOR + 1.1 + i * 0.5)
    for i in range(8):
        box("steel", -20.35 - i * 0.29, -20.0 - i * 0.29, 1.6, 1.65, FLOOR + 1.02 + i * 0.17, FLOOR + 1.09 + i * 0.17)

    # ------------------------------------------------ the core between driveways 2 and 3
    # Beside driveway 2, from the south: a wall with a square opening, the lobby door set back, a
    # plain wall and the meter room's grille.
    box("white", 0.45, 0.65, -3.9, 0.55, FLOOR, FLOOR + 0.85)
    box("white", 0.45, 0.65, -3.9, 0.55, FLOOR + 1.95, TOP)
    box("white", 0.45, 0.65, -3.9, -2.9, FLOOR + 0.85, FLOOR + 1.95)
    box("white", 0.45, 0.65, -0.7, 0.55, FLOOR + 0.85, FLOOR + 1.95)
    box("slate", 0.4, 0.75, -2.95, -0.65, FLOOR + 0.82, FLOOR + 0.87)
    box("white", 0.65, 9.5, -4.0, -3.8, FLOOR, TOP)
    box("white", 1.6, 9.5, -3.8, 0.4, FLOOR, TOP)
    box("white", 0.45, 9.5, 4.6, 6.2, FLOOR, TOP)
    box("shade", 0.4, 0.46, 4.95, 5.85, FLOOR, FLOOR + 2.05)
    for i in range(12):
        box("iron", 0.36, 0.41, 4.95, 5.85, FLOOR + 0.1 + i * 0.165, FLOOR + 0.15 + i * 0.165)
    for y in (4.93, 5.4, 5.83):
        box("iron", 0.35, 0.42, y, y + 0.05, FLOOR, FLOOR + 2.08)
    # The door's niche: marble underfoot and dark ribbed stone either side.
    floor("side step", "veined", 0.3, 1.6, 0.55, 4.6, FLOOR + 0.02)
    box("dark ribs", 1.35, 1.6, 0.4, 1.15, FLOOR, TOP)
    box("dark ribs", 1.35, 1.6, 3.85, 4.6, FLOOR, TOP)
    box("dark ribs", 1.35, 1.6, 1.15, 3.85, FLOOR + 2.12, TOP)
    box("white", 0.45, 1.6, 0.4, 0.55, FLOOR, TOP)
    light(0.95, 2.5, TOP - 0.1, 10, 0.5)

    def glazing(axis, at, a, b, panes, high):
        """White-framed glass across a wall: axis says which way it runs, a to b."""
        def put(material, u1, u2, low, up, deep):
            if axis == "x":
                box(material, u1, u2, at - deep, at + deep, low, up)
            else:
                box(material, at - deep, at + deep, u1, u2, low, up)
        put("clear", a, b, FLOOR + 0.05, FLOOR + high, 0.006)
        for i in range(panes + 1):
            u = a + (b - a) * i / panes
            put("frame", u - 0.045, u + 0.045, FLOOR, FLOOR + high, 0.035)
        for low in (FLOOR, FLOOR + high - 0.08):
            put("frame", a, b, low, low + 0.08, 0.04)
        middle = a + (b - a) * (panes // 2) / panes
        put("steel", middle + 0.09, middle + 0.13, FLOOR + 0.85, FLOOR + 1.2, 0.07)

    glazing("y", 1.5, 1.15, 3.85, 3, 2.12)

    # ------------------------------------------------ the lobby
    x1, x2, y1, y2 = LOBBY
    floor("lobby floor", "veined", x1, x2, y1, y2, FLOOR + 0.022)
    floor("lobby hall", "veined", 9.5, 14.7, y2, 5.3, FLOOR + 0.022)
    # North wall: plain with a dark doorway behind the guard's desk, open towards the porch, then the
    # grey stone wall with both lifts.
    box("white", x1, 9.5, y2, y2 + 0.2, FLOOR, TOP + 0.2)
    box("black tile", 5.3, 6.3, y2 - 0.03, y2 + 0.1, FLOOR, FLOOR + 2.05)
    box("lift stone", 14.7, 20.8, y2 - 0.35, 6.6, FLOOR, TOP + 0.2)
    face = y2 - 0.35
    for x in (16.2, 18.8):
        box("black tile", x - 0.68, x + 0.68, face - 0.03, face + 0.02, FLOOR, FLOOR + 2.2)
        for side in (-1, 1):
            box("steel", x + (side * 0.265) - 0.26, x + (side * 0.265) + 0.26, face - 0.045, face, FLOOR + 0.02, FLOOR + 2.05)
        box("black tile", x + 0.95, x + 1.07, face - 0.03, face, FLOOR + 1.0, FLOOR + 1.28)
        box("red", x + 0.98, x + 1.04, face - 0.036, face, FLOOR + 1.2, FLOOR + 1.24)
    box("white", 20.8, x2, y2, y2 + 0.2, FLOOR, TOP + 0.2)
    # South wall: plain, then the sliding glass wall of the room opposite.
    box("white", x1, 9.7, y1 - 0.2, y1, FLOOR, TOP + 0.2)
    box("black tile", 2.3, 2.75, y1 - 0.02, y1 + 0.06, FLOOR, SOFFIT)
    box("white", 15.9, x2, y1 - 0.2, y1, FLOOR, TOP + 0.2)
    glazing("x", y1 - 0.1, 9.7, 15.9, 5, 2.12)
    box("black tile", 9.7, 15.9, y1 - 0.2, y1 + 0.01, FLOOR + 2.12, SOFFIT)
    # The far end, with its window.
    box("white", x2, x2 + 0.2, -3.9, 6.6, FLOOR, FLOOR + 0.8)
    box("white", x2, x2 + 0.2, -3.9, 6.6, FLOOR + 1.95, TOP + 0.2)
    box("white", x2, x2 + 0.2, -3.9, 1.7, FLOOR + 0.8, FLOOR + 1.95)
    box("white", x2, x2 + 0.2, 3.3, 6.6, FLOOR + 0.8, FLOOR + 1.95)
    box("pane", x2 + 0.08, x2 + 0.1, 1.7, 3.3, FLOOR + 0.8, FLOOR + 1.95)
    for y in (1.7, 2.47, 3.22):
        box("frame", x2 - 0.03, x2 + 0.12, y, y + 0.08, FLOOR + 0.8, FLOOR + 1.95)
    for up in (0.8, 1.88):
        box("frame", x2 - 0.03, x2 + 0.12, 1.7, 3.3, FLOOR + up, FLOOR + up + 0.08)
    # Dark skirting all round.
    for a, b, y in ((x1, 5.3, y2 - 0.015), (6.3, 9.5, y2 - 0.015), (20.8, x2, y2 - 0.015), (x1, 9.7, y1), (15.9, x2, y1)):
        box("black tile", a, b, y, y + 0.015, FLOOR, FLOOR + 0.13)
    box("black tile", 14.7, 20.8, face - 0.012, face, FLOOR, FLOOR + 0.1)
    box("black tile", x2 - 0.012, x2, y1, y2, FLOOR, FLOOR + 0.13)

    # Ceiling: a lowered edge with a sunken, lit panel over every stretch.
    low, high = y1 + 0.55, y2 - 0.55
    box("white", x1, x2, y1, low, SOFFIT, TOP + 0.24)
    box("white", x1, x2, high, y2, SOFFIT, TOP + 0.24)
    ends = [x1, *(e for tray in TRAYS for e in tray[:2]), x2]
    for a, b in zip(ends[::2], ends[1::2]):
        box("white", a, b, low, high, SOFFIT, TOP + 0.24)
    box("white", 9.5, 14.7, y2, 5.3, SOFFIT, TOP + 0.24)
    for a, b, kind in TRAYS:
        if kind == "purple":
            box("purple", a, b, low, high, TOP + 0.2, TOP + 0.24)
            for k in range(9):
                box("black tile", a + (b - a) * k / 8 - 0.01, a + (b - a) * k / 8 + 0.01, low, high, TOP + 0.192, TOP + 0.21)
            for k in range(5):
                box("black tile", a, b, low + (high - low) * k / 4 - 0.01, low + (high - low) * k / 4 + 0.01, TOP + 0.193, TOP + 0.21)
        else:
            box("white", a, b, low, high, TOP + 0.2, TOP + 0.24)
            if kind == "stripes":
                for k in range(5):
                    y = low + (high - low) * (k + 0.5) / 5
                    box("brown", a, b, y - 0.15, y + 0.15, TOP + 0.14, TOP + 0.2)
            else:
                for y in (y1 + 0.22, y2 - 0.4):
                    box("brown", a, b, y, y + 0.18, SOFFIT - 0.012, SOFFIT + 0.02)
        for y in (low, high - 0.03):
            box("cove", a, b, y, y + 0.03, TOP + 0.08, TOP + 0.13)
        for x in (a, b - 0.03):
            box("cove", x, x + 0.03, low, high, TOP + 0.08, TOP + 0.13)
        for x in (a + (b - a) * 0.22, a + (b - a) * 0.78):
            for y in (low + 0.45, high - 0.45):
                box("downlight", x - 0.09, x + 0.09, y - 0.09, y + 0.09, TOP + 0.12, TOP + 0.14)
        light((a + b) / 2, (low + high) / 2, TOP + 0.1, 8 + 4.5 * (b - a), 1.5)
    light(12.1, 4.8, SOFFIT - 0.03, 18, 0.7)

    # The guard's desk, a register and two chairs, and a notice on the wall opposite.
    box("wood", 4.0, 5.0, y2 - 0.65, y2 - 0.1, FLOOR + 0.72, FLOOR + 0.77)
    for x in (4.05, 4.9):
        for y in (y2 - 0.6, y2 - 0.2):
            box("wood", x, x + 0.05, y, y + 0.05, FLOOR, FLOOR + 0.72)
    box("white", 4.3, 4.6, y2 - 0.5, y2 - 0.25, FLOOR + 0.77, FLOOR + 0.79)

    def chair(x, y, material, back):
        box(material, x, x + 0.44, y, y + 0.44, FLOOR + 0.42, FLOOR + 0.46)
        for u in (0.0, 0.4):
            for v in (0.0, 0.4):
                box(material, x + u, x + u + 0.04, y + v, y + v + 0.04, FLOOR, FLOOR + 0.42)
        box(material, *((x, x + 0.04, y, y + 0.44) if back < 0 else (x + 0.4, x + 0.44, y, y + 0.44)), FLOOR + 0.46, FLOOR + 0.88)

    chair(3.35, y2 - 0.65, "wood", -1)
    chair(2.75, y2 - 0.62, "wood", -1)
    box("black tile", 4.2, 4.75, y1, y1 + 0.015, FLOOR + 1.5, FLOOR + 1.82)
    box("white", 4.26, 4.69, y1 + 0.015, y1 + 0.018, FLOOR + 1.53, FLOOR + 1.62)
    box("red", 4.26, 4.45, y1 + 0.015, y1 + 0.018, FLOOR + 1.64, FLOOR + 1.71)

    # The glass-walled room: a counter, some seats, and windows on the south bay.
    floor("glass room", "veined", 9.7, 15.9, -3.8, 0.45, FLOOR + 0.021)
    box("white", 9.5, 9.7, -4.0, y1, FLOOR, TOP + 0.2)
    box("white", 15.9, 16.1, -4.0, y1, FLOOR, TOP + 0.2)
    box("white", 9.5, 16.1, -3.8, y1 - 0.2, TOP - 0.02, TOP + 0.01)
    box("teal", 10.6, 13.6, -3.0, -2.4, FLOOR, FLOOR + 1.0)
    box("marble", 10.5, 13.7, -3.05, -2.3, FLOOR + 1.0, FLOOR + 1.05)
    for x in (13.9, 14.6):
        chair(x, -1.4, "steel", 1)
    light(12.8, -1.6, TOP - 0.1, 26, 1.4)
    windows = ((10.35, 11.35), (12.7, 13.7))
    walls = [9.5, *(e for w in windows for e in w), 18.4]
    for a, b in zip(walls[::2], walls[1::2]):
        box("white", a, b, -4.0, -3.8, FLOOR + 0.85, FLOOR + 1.95)
    box("white", 9.5, 23.5, -4.0, -3.8, FLOOR, FLOOR + 0.85)
    box("white", 9.5, 23.5, -4.0, -3.8, FLOOR + 1.95, TOP)
    box("white", 18.4, 23.5, -4.0, -3.8, FLOOR + 0.85, FLOOR + 1.95)
    for a, b in windows:
        box("lit pane", a, b, -3.92, -3.9, FLOOR + 0.85, FLOOR + 1.95)
        for x in (a, (a + b) / 2 - 0.04, b - 0.08):
            box("frame", x, x + 0.08, -4.05, -3.85, FLOOR + 0.85, FLOOR + 1.95)
        for up in (0.85, 1.87):
            box("frame", a, b, -4.05, -3.85, FLOOR + up, FLOOR + up + 0.08)
        for k in range(9):
            box("iron", a, b, -4.07, -4.055, FLOOR + 0.98 + k * 0.105, FLOOR + 0.992 + k * 0.105)
    box("white", 16.1, 23.3, -3.8, y1 - 0.2, FLOOR, TOP)

    # ------------------------------------------------ driveway 3, north: the marble porch
    a, b = WAYS[2]
    floor("porch", "veined", a, b, 5.2, 10.66, FLOOR + 0.024)
    box("ribbed", a - 0.1, a + 0.95, 5.05, 5.35, FLOOR, TOP)
    box("ribbed", b - 0.95, b + 0.1, 5.05, 5.35, FLOOR, TOP)
    box("ribbed", a + 0.95, b - 0.95, 5.05, 5.35, FLOOR + 2.24, TOP)
    for x in (a + 0.95, b - 1.07):
        box("granite", x, x + 0.12, 5.02, 5.42, FLOOR, FLOOR + 2.24)
    box("granite", a + 0.95, b - 0.95, 5.02, 5.42, FLOOR + 2.12, FLOOR + 2.25)
    glazing("x", 5.2, a + 1.07, b - 1.07, 4, 2.12)
    for x in (a + 0.9, (a + b) / 2, b - 0.9):
        for y in (6.6, 9.0):
            box("downlight", x - 0.1, x + 0.1, y - 0.1, y + 0.1, TOP - 0.03, TOP)
    for y in (6.8, 9.2):
        light((a + b) / 2, y, TOP - 0.05, 30, 1.2)
    # Closed rooms at the club house end, with a window to the lane, and the wall behind the bikes.
    box("white", 14.8, 18.6, 6.6, 6.75, FLOOR, TOP)
    box("white", 18.6, 23.4, 6.6, 10.4, FLOOR, TOP)
    box("lit pane", 21.6, 22.6, 10.4, 10.42, FLOOR + 0.75, FLOOR + 2.0)
    for x in (21.55, 22.06, 22.57):
        box("frame", x, x + 0.07, 10.38, 10.46, FLOOR + 0.7, FLOOR + 2.05)
    for up in (0.7, 1.98):
        box("frame", 21.55, 22.64, 10.38, 10.46, FLOOR + up, FLOOR + up + 0.07)

    # ------------------------------------------------ low walls where bays face outwards
    for x1_, x2_ in ((-23.4, -20.1), (-13.4, -9.9), (-9.1, -5.7), (1.0, 4.5), (5.3, 8.8)):
        for y in (-10.45, 10.3):
            box("white", x1_, x2_, y, y + 0.15, FLOOR, FLOOR + 0.75)
            box("coping", x1_, x2_, y - 0.03, y + 0.18, FLOOR + 0.75, FLOOR + 0.8)
    for y1_, y2_ in ((-9.3, -3.8), (-3.0, 0.1), (3.8, 9.3)):
        box("white", -23.5, -23.35, y1_, y2_, FLOOR, FLOOR + 0.75)
        box("coping", -23.53, -23.32, y1_, y2_, FLOOR + 0.75, FLOOR + 0.8)
    box("white", 15.5, 18.6, 10.3, 10.45, FLOOR, FLOOR + 0.75)
    box("coping", 15.5, 18.6, 10.27, 10.48, FLOOR + 0.75, FLOOR + 0.8)

    # ------------------------------------------------ what is parked: x, y, nose east?, colour
    cars = (
        (-21.7, 8.6, 1, "d9dcdf"), (-21.7, 6.1, 1, "e9ebee"), (-21.7, 4.2, 1, "f0f1f2"),
        (-21.7, -1.4, 1, "5a5f66"), (-21.7, -5.2, 1, "8d9299"),
        (-11.8, 8.7, 0, "4a5150"), (-11.8, 3.6, 0, "20252c"), (-11.8, -5.6, 0, "e9ebee"), (-11.8, -8.2, 1, "1c2f8c"),
        (-7.3, -8.4, 1, "aebfcc"), (-7.3, -5.9, 1, "c9ced2"), (-7.3, 8.5, 1, "7e1f22"),
        (2.9, -8.6, 0, "3a3f45"), (2.9, -6.0, 0, "8d9299"), (7.0, -8.6, 1, "e9ebee"),
        (2.9, 9.0, 0, "1b2a48"), (7.0, 8.4, 1, "eef0f1"),
        (20.9, -7.4, 1, "24324a"),
    )
    for x, y, east, tone in cars:
        car(x, y, (0 if east else math.pi) + choose.uniform(-0.03, 0.03), tone, FLOOR)
    rows = (
        (-12.6, 5.2, 4, 0.62, 180), (-12.6, -3.2, 8, 0.62, 180),  # Beside driveway 1.
        (-6.7, -3.6, 1, 0.9, 200), (-6.7, -0.9, 1, 0.9, 0), (-6.7, 1.6, 6, 0.62, 0),  # Beside driveway 2.
        (15.9, 7.6, 4, 0.62, 180),  # Beside the porch.
    )
    paints = ("iron", "bike", "iron", "blue", "iron")
    for x, y, count, gap, turn in rows:
        for i in range(count):
            bike(x + choose.uniform(-0.12, 0.12), y + i * gap, math.radians(turn) + choose.uniform(-0.12, 0.12), FLOOR, paints[(i + int(x)) % 5])
    for i, x in enumerate((13.9, 14.6, 15.4, 17.0)):
        bike(x, -5.4, math.radians(100) + choose.uniform(-0.15, 0.15), FLOOR, paints[i])
    bike(3.2, 7.0, math.radians(180), FLOOR, "iron")

    fine = ("sign", "tube", "downlight", "cove", "steel", "frame", "iron", "clear", "red")
    for name, parts in groups.items():
        boxes(("fine floor " if name in fine else "floor ") + name, parts, materials[name])
