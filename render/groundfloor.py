"""Block F's ground floor, from the user's videos: three driveways, the parking bays and the lobby.

Drawn on the 48 x 22 m rectangle like everything else of Block F: x runs from the Block E end to the
club house end, y runs north. Driveways 1 and 2 go straight through. Driveway 3 is cut by the lobby,
which runs from driveway 2 to the far end: a marble porch on its north side, parking on its south.
Past the porch the front steps back. The fourth opening is on the club house end, under the middle
balconies, with a closed room beside it below the kitchens (photos of 27 December).
"""
import math
import random

FLOOR, TOP = 0.57, 2.98
TALL = TOP - FLOOR
WAYS = ((-19.3, -14.2), (-4.9, 0.25), (9.6, 14.7))  # The three driveways, x from and to.
COLUMNS = (-23.0, -19.7, -13.8, -9.5, -5.3, 0.65, 4.9, 9.2, 15.1)
FOURTH = (-3.5, 3.3)  # The fourth opening, in the club house end: y from and to.
CLOSED = 18.3  # South of the lobby the ground floor is a closed room from here to the club house end.
LOBBY = (1.6, 23.3, 1.15, 4.4)  # x from, to; y from, to: 3.25 m wide, measured against its doors in the photo of 29 December.
PORCH = 4.7  # The line of the lobby's front on the porch.
OUTER = 10.22  # The pillars along the north lane; the two bays between them and the lobby are 5.1 m wide together.
GLASS = (11.2, 15.7)  # The sliding glass wall in it, four panes.
SOFFIT = 2.84
RAMP_FOOT = 12.6  # On the lane the slopes end level with the planters' front, as in the video of 8:09.
STEP, NORTH = 15.5, 6.7  # East of STEP the front steps back, and the ground floor ends at NORTH.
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
    floor("bays", "bay floor", -23.6, STEP + 0.1, -10.65, 10.65, FLOOR + 0.004)
    floor("end bays", "bay floor", STEP + 0.1, CLOSED, -10.65, NORTH, FLOOR + 0.004)
    floor("end rooms", "bay floor", CLOSED, 23.6, -4.0, NORTH, FLOOR + 0.004)
    for i, (x1, x2) in enumerate(WAYS):
        ends = (-10.65, 10.65) if i < 2 else (-10.65, -4.1)
        floor("driveway", "octagons", x1 + 0.35, x2 - 0.35, *ends, FLOOR + 0.01)
        for side in (-1, 1):
            edge, foot = side * 10.68, RAMP_FOOT if side > 0 else -13.5
            corners = [(x1, edge, FLOOR + 0.012), (x2, edge, FLOOR + 0.012), (x2, foot, 0.345), (x1, foot, 0.345)]
            add_mesh("tower slope", corners[:: -side], [(0, 1, 2, 3)], materials["setts"])
            box("slate edge", x1, x2, min(edge, edge + side * 0.3), max(edge, edge + side * 0.3), 0.3, FLOOR + 0.02)

    # ------------------------------------------------ columns, beams and ceiling
    def solid(x, y):
        """Whether a spot is inside the lobby and the closed rooms round it."""
        return (x > 1.2 and -3.9 < y < 6.2) or (x > 14.8 and -3.9 < y < 6.7) or (x > 18.4 and y > 0)

    for x in COLUMNS:
        for y in (-9.7, -3.4, 3.4, OUTER):
            if solid(x, y) or (x == 9.2 and abs(y) < 5) or (x > STEP and y > 6):
                continue
            wide = 0.36 if abs(y) < 9 else 0.38
            box("white", x - wide, x + wide, y - wide, y + wide, FLOOR, TOP)
            box("skirt", x - wide - 0.02, x + wide + 0.02, y - wide - 0.02, y + wide + 0.02, FLOOR, FLOOR + 0.2)
        if not solid(x, 0) and x < 1:
            box("white", x - 0.17, x + 0.17, -10.0, OUTER + 0.2, TOP - 0.36, TOP)
        else:
            box("white", x - 0.17, x + 0.17, -10.0, -4.0, TOP - 0.36, TOP)
            if x < STEP:
                box("white", x - 0.17, x + 0.17, PORCH, OUTER + 0.2, TOP - 0.36, TOP)
    for y in (-9.7, -3.4, 3.4, OUTER):
        box("white", -23.3, 0.6 if abs(y) < 9 else STEP if y > 0 else CLOSED, y - 0.2, y + 0.2, TOP - 0.37, TOP - 0.01)
    # The ceiling, open above the lobby's sunken panels.
    box("white", -23.4, LOBBY[0], -10.5, 10.5, TOP, TOP + 0.04)
    box("white", LOBBY[0], CLOSED, -10.5, LOBBY[2], TOP, TOP + 0.04)
    box("white", CLOSED, 23.4, -4.0, LOBBY[2], TOP, TOP + 0.04)
    box("white", LOBBY[0], STEP, LOBBY[3], 10.5, TOP, TOP + 0.04)
    box("white", STEP, 23.4, LOBBY[3], NORTH, TOP, TOP + 0.04)

    # Bay numbers on the beams, facing both ways.
    for x in (-21.5, -11.8, -7.3, 2.9, 7.0, 17.1):
        for y in (-9.92, OUTER + 0.22) if x < STEP else (-9.92,):
            box("sign", x - 0.28, x + 0.28, y - 0.015, y + 0.015, TOP - 0.3, TOP - 0.06)
    for x in (-19.7, -13.8, -5.3):
        for y in (-6.5, 0, 6.5):
            box("sign", x - 0.19, x + 0.19, y - 0.25, y + 0.25, TOP - 0.31, TOP - 0.07)

    # Tubes over the driveways and between the bays.
    for x in (-21.8, -16.75, -9.5, -2.3):
        for y in (-7.0, 0.2, 7.0):
            box("tube", x - 0.6, x + 0.6, y - 0.05, y + 0.05, TOP - 0.07, TOP - 0.02)
            light(x, y, TOP - 0.12, 34 if x in (-16.75, -2.3) else 20, 1.2)
    for x, y in ((4.9, -7.4), (12.1, -7.2), (16.9, -7.2), (4.9, 8.6), (8.0, 8.0)):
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
    box("white", 0.45, 1.6, 4.6, 6.2, FLOOR, TOP)
    box("white", 1.6, 9.5, 4.6, 4.72, FLOOR, TOP)
    # The two bays beside the porch, on the patterned tiles (the user's photo of 29 December).
    floor("porch bays", "octagons", 5.2, 9.5, 4.8, OUTER - 0.42, FLOOR + 0.008)
    for y in (6.0, 8.6):
        box("sign", 9.37, 9.4, y - 0.27, y + 0.27, TOP - 0.31, TOP - 0.05)
    box("shade", 0.4, 0.46, 4.95, 5.85, FLOOR, FLOOR + 2.05)
    for i in range(12):
        box("iron", 0.36, 0.41, 4.95, 5.85, FLOOR + 0.1 + i * 0.165, FLOOR + 0.15 + i * 0.165)
    for y in (4.93, 5.4, 5.83):
        box("iron", 0.35, 0.42, y, y + 0.05, FLOOR, FLOOR + 2.08)
    # The door's niche: marble underfoot and dark ribbed stone either side.
    floor("side step", "veined", 0.3, 1.6, 0.55, 4.6, FLOOR + 0.02)
    box("dark ribs", 1.35, 1.6, 0.4, 1.85, FLOOR, TOP)
    box("dark ribs", 1.35, 1.6, 3.65, 4.6, FLOOR, TOP)
    box("dark ribs", 1.35, 1.6, 1.85, 3.65, FLOOR + 2.12, TOP)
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

    glazing("y", 1.5, 1.85, 3.65, 3, 2.12)

    # ------------------------------------------------ the lobby
    x1, x2, y1, y2 = LOBBY
    floor("lobby floor", "veined", x1, x2, y1, y2, FLOOR + 0.022)
    floor("lobby hall", "veined", 9.5, 14.7, y2, PORCH + 0.1, FLOOR + 0.022)
    # North wall: plain with a dark doorway behind the guard's desk, open towards the porch, then the
    # grey stone wall with both lifts.
    box("white", x1, 9.5, y2, y2 + 0.2, FLOOR, TOP + 0.2)
    box("black tile", 5.3, 6.3, y2 - 0.03, y2 + 0.1, FLOOR, FLOOR + 2.05)
    box("lift stone", 14.7, 20.8, y2 - 0.35, 5.2, FLOOR, TOP + 0.2)
    face = y2 - 0.35
    for x in (16.2, 18.8):
        box("black tile", x - 0.68, x + 0.68, face - 0.03, face + 0.02, FLOOR, FLOOR + 2.2)
        for side in (-1, 1):
            box("steel", x + (side * 0.265) - 0.26, x + (side * 0.265) + 0.26, face - 0.045, face, FLOOR + 0.02, FLOOR + 2.05)
        box("black tile", x + 0.95, x + 1.07, face - 0.03, face, FLOOR + 1.0, FLOOR + 1.28)
        box("red", x + 0.98, x + 1.04, face - 0.036, face, FLOOR + 1.2, FLOOR + 1.24)
    box("white", 20.8, x2, y2, y2 + 0.2, FLOOR, TOP + 0.2)
    # South wall: plain, then the sliding glass wall of the room opposite.
    box("white", x1, GLASS[0], y1 - 0.2, y1, FLOOR, TOP + 0.2)
    box("black tile", 2.3, 2.75, y1 - 0.02, y1 + 0.06, FLOOR, SOFFIT)
    box("white", GLASS[1], x2, y1 - 0.2, y1, FLOOR, TOP + 0.2)
    glazing("x", y1 - 0.1, *GLASS, 4, 2.12)
    box("black tile", GLASS[0] - 0.15, GLASS[1] + 0.15, y1 - 0.2, y1 + 0.02, FLOOR + 2.12, FLOOR + 2.27)
    box("white", *GLASS, y1 - 0.2, y1, FLOOR + 2.27, TOP + 0.2)
    for x in (GLASS[0] - 0.15, GLASS[1]):
        box("black tile", x, x + 0.15, y1 - 0.02, y1 + 0.02, FLOOR, FLOOR + 2.12)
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
    # The end with the glass door is white inside, with a black frame round the door.
    box("white", x1, x1 + 0.02, y1, 1.85, FLOOR, TOP + 0.2)
    box("white", x1, x1 + 0.02, 3.65, y2, FLOOR, TOP + 0.2)
    box("white", x1, x1 + 0.02, 1.85, 3.65, FLOOR + 2.12, TOP + 0.2)
    for a, b, low, high in ((1.75, 1.85, 0, 2.22), (3.65, 3.75, 0, 2.22), (1.85, 3.65, 2.12, 2.22)):
        box("black tile", x1 + 0.02, x1 + 0.035, a, b, FLOOR + low, FLOOR + high)
    # Dark skirting all round.
    for a, b, y in ((x1, 5.3, y2 - 0.015), (6.3, 9.5, y2 - 0.015), (20.8, x2, y2 - 0.015), (x1, GLASS[0], y1), (GLASS[1], x2, y1)):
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
    box("white", 9.5, 14.7, y2, PORCH + 0.1, SOFFIT, TOP + 0.24)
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
    light(12.1, 4.5, SOFFIT - 0.03, 18, 0.7)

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
    floor("porch", "veined", a, b, PORCH, 10.65, FLOOR + 0.024)
    box("ribbed", a - 0.1, a + 0.95, PORCH - 0.15, PORCH + 0.15, FLOOR, TOP)
    box("ribbed", b - 0.95, b + 0.1, PORCH - 0.15, PORCH + 0.15, FLOOR, TOP)
    box("ribbed", a + 0.95, b - 0.95, PORCH - 0.15, PORCH + 0.15, FLOOR + 2.24, TOP)
    for x in (a + 0.95, b - 1.07):
        box("granite", x, x + 0.12, PORCH - 0.18, PORCH + 0.22, FLOOR, FLOOR + 2.24)
    box("granite", a + 0.95, b - 0.95, PORCH - 0.18, PORCH + 0.22, FLOOR + 2.12, FLOOR + 2.25)
    glazing("x", PORCH, a + 1.07, b - 1.07, 4, 2.12)
    for x in (a + 0.9, (a + b) / 2, b - 0.9):
        for y in (6.6, 9.2):
            box("downlight", x - 0.1, x + 0.1, y - 0.1, y + 0.1, TOP - 0.03, TOP)
    light((a + b) / 2, 7.4, TOP - 0.05, 48, 1.2)
    box("white", 14.7, 15.6, 5.2, NORTH, FLOOR, TOP)
    # The wall towards the club house, a window in it and a plain kerb along its foot.
    def white_window(low, high, at):
        """A white sliding window with a grille behind it."""
        up, top = FLOOR + 0.75, FLOOR + 2.1
        box("shade", low, high, at, at + 0.02, up, top)
        for k in range(9):
            box("steel", low, high, at + 0.02, at + 0.035, up + 0.12 + k * 0.14, up + 0.135 + k * 0.14)
        for x in (low - 0.05, (low + high) / 2 - 0.04, high - 0.03):
            box("frame", x, x + 0.08, at - 0.02, at + 0.07, up - 0.05, top + 0.05)
        for z in (up - 0.05, top - 0.03):
            box("frame", low - 0.05, high + 0.05, at - 0.02, at + 0.07, z, z + 0.08)

    box("cream", STEP, 23.5, 6.55, NORTH, FLOOR, TOP)
    box("slate edge", 18.4, 25.1, NORTH, NORTH + 0.35, 0.3, FLOOR + 0.02)
    white_window(22.6, 24.0, NORTH)
    # The club house end. In place of the yellow sheet over the fourth opening the user asked for a
    # designed yellow cover: ochre slats and lattice in slim brown frames over a low wall, lit from above.
    # A blank wall stands at the north corner.
    a, b = FOURTH
    box("cream", 23.5, 24.95, b, NORTH, 0.3, TOP)
    box("slate edge", 23.5, 25.0, b - 0.03, NORTH + 0.03, 0.3, FLOOR + 0.02)
    box("white", 23.5, 23.95, b - 0.35, b, 0.3, TOP)
    box("cream", 23.5, 23.75, a, b, 0.3, FLOOR + 0.75)
    box("coping", 23.47, 23.8, a, b, FLOOR + 0.75, FLOOR + 0.81)
    low, high, at, parts = FLOOR + 0.81, TOP - 0.12, 23.82, 5
    box("ochre", at - 0.1, at - 0.04, a, b - 0.35, low, high + 0.1)
    box("brown trim", at - 0.12, at + 0.16, a, b - 0.35, high, high + 0.12)
    box("brown trim", at - 0.12, at + 0.07, a, b - 0.35, low, low + 0.08)
    wide = (b - 0.35 - a) / parts
    for i in range(parts + 1):
        y = a + min(max(i * wide, 0.035), parts * wide - 0.035)
        box("brown trim", at - 0.1, at + 0.07, y - 0.035, y + 0.035, low, high)
    for i in range(parts):
        y1, y2 = a + i * wide + 0.035, a + (i + 1) * wide - 0.035
        if i % 2:  # A lattice like the club house's screens, drawn with crossed bars.
            many = 7
            for k in range(1, many):
                y = y1 + (y2 - y1) * k / many
                box("ochre light", at - 0.04, at + 0.02, y - 0.018, y + 0.018, low, high)
            for k in range(1, 9):
                z = low + (high - low) * k / 9
                box("ochre light", at - 0.04, at + 0.02, y1, y2, z - 0.018, z + 0.018)
            for k in range(many):
                for m in range(9):
                    if (k + m) % 2:
                        y, z = y1 + (y2 - y1) * (k + 0.5) / many, low + (high - low) * (m + 0.5) / 9
                        box("ochre light", at - 0.04, at + 0.005, y - 0.045, y + 0.045, z - 0.045, z + 0.045)
        else:
            count = 11
            for k in range(count):
                y = y1 + (y2 - y1) * (k + 0.5) / count
                box("ochre light", at - 0.05, at + 0.045, y - 0.034, y + 0.034, low, high)
    box("glow strip", at + 0.09, at + 0.13, a + 0.1, b - 0.45, high - 0.03, high)
    for y in (a + 1.2, 0.0, b - 1.5):
        light(at + 0.24, y, high - 0.02, 7, 0.5, (1.0, 0.76, 0.46))
    # Below the kitchens, a closed room up to the corner: a slit and a barred window beside the pipes,
    # and a louvred window on the south side.
    box("cream", CLOSED, 20.7, -9.9, -4.0, 0.3, TOP + 0.3)
    box("cream", 20.7, 22.0, -8.0, -3.5, 0.3, TOP + 0.3)
    box("cream", 22.0, 23.6, -3.75, a, 0.3, TOP)
    box("shade", 22.0, 22.02, -5.75, -5.35, FLOOR + 1.35, FLOOR + 2.15)
    for face, low, high, foot in (("south", 18.95, 20.1, 0.95), ("east", -4.75, -3.85, 0.75)):
        out = -9.9 if face == "south" else 22.0
        for material, lo, hi, up, top, thick in (("shade", low, high, foot, foot + 1.2, 0.015), ("mould", low - 0.09, high + 0.09, foot - 0.1, foot, 0.06), ("mould", low - 0.09, high + 0.09, foot + 1.2, foot + 1.3, 0.06),
                                                 ("mould", low - 0.09, low, foot, foot + 1.2, 0.06), ("mould", high, high + 0.09, foot, foot + 1.2, 0.06),
                                                 *(("mould" if face == "south" else "iron", low, high, foot + 0.08 + k * 0.125, foot + (0.15 if face == "south" else 0.105) + k * 0.125, 0.045) for k in range(9))):
            if face == "south":
                box(material, lo, hi, out - thick, out + 0.01, FLOOR + up, FLOOR + top)
            else:
                box(material, out - 0.01, out + thick, lo, hi, FLOOR + up, FLOOR + top)
    # Beside it, a low wide window behind bars in a moulded frame.
    box("shade", 16.2, 17.9, NORTH, NORTH + 0.02, FLOOR + 0.35, FLOOR + 1.5)
    for x1, x2, low, high in ((16.05, 18.05, 1.5, 1.65), (16.05, 18.05, 0.2, 0.35), (16.05, 16.2, 0.35, 1.5), (17.9, 18.05, 0.35, 1.5)):
        box("mould", x1, x2, NORTH, NORTH + 0.1, FLOOR + low, FLOOR + high)
    for k in range(8):
        box("iron", 16.2, 17.9, NORTH + 0.04, NORTH + 0.055, FLOOR + 0.45 + k * 0.135, FLOOR + 0.47 + k * 0.135)

    # ------------------------------------------------ low walls where bays face outwards
    for x1_, x2_ in ((-23.4, -20.1), (-13.4, -9.9), (-9.1, -5.7), (1.0, 4.5), (5.3, 8.8)):
        for y in (-10.45, 10.3):
            box("white", x1_, x2_, y, y + 0.15, FLOOR, FLOOR + 0.75)
            box("coping", x1_, x2_, y - 0.03, y + 0.18, FLOOR + 0.75, FLOOR + 0.8)
    # The end towards Block E, from the user's photo of 29 December: a long planter of grey stone before two bays, brick
    # between red screens in the middle, a closed grey piece, and the way in beyond it.
    planter = -24.75, -23.75, -3.0, 10.2
    box("slate", planter[0], planter[1], planter[2], planter[3], 0.3, 0.98)
    box("coping", planter[0] - 0.04, planter[0] + 0.14, planter[2] - 0.04, planter[3] + 0.04, 0.98, 1.03)
    box("soil", planter[0] + 0.14, planter[1] - 0.02, planter[2] + 0.1, planter[3] - 0.1, 0.96, 1.0)
    box("end brick", -23.6, -23.35, 1.05, 2.4, FLOOR, TOP)
    for y1_, y2_ in ((0.45, 1.05), (2.4, 3.0)):
        for i in range(5):
            y = y1_ + i * (y2_ - y1_) / 4
            box("red screen", -23.55, -23.42, y - 0.025, y + 0.025, FLOOR, TOP)
        for i in range(17):
            up = FLOOR + i * TALL / 16
            box("red screen", -23.55, -23.42, y1_, y2_, up - 0.025, up + 0.025)
    box("end grey", -23.6, -23.4, -6.3, -3.8, FLOOR, TOP)
    # A low planter starts at the porch's corner and curves round the step to the fourth opening.
    inner = [(14.9, 10.75), (15.55, 10.75), (15.55, 6.72)]
    curve = [(18.4, 6.72), (18.2, 7.4), (17.75, 8.0), (17.2, 8.5), (16.85, 9.2), (16.75, 10.2), (16.65, 11.0), (16.3, 11.45), (15.8, 11.55), (14.9, 11.55)]
    ring, up = inner + curve, FLOOR + 0.24
    n = len(ring)
    add_mesh("tower planter", [(x, y, 0.3) for x, y in ring] + [(x, y, up) for x, y in ring], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], materials["slate"])
    add_mesh("tower planter soil", [(x, y, up - 0.05) for x, y in ring], [tuple(range(n))], materials["soil"])
    for (xa, ya), (xb, yb) in zip(curve, curve[1:]):  # A coping along the curve.
        run = math.hypot(xb - xa, yb - ya)
        ox, oy = (yb - ya) / run * 0.12, -(xb - xa) / run * 0.12
        ends = ((xa, ya), (xb, yb), (xb - ox, yb - oy), (xa - ox, ya - oy))
        add_mesh("tower planter", [(x, y, up + 0.01) for x, y in ends], [(0, 1, 2, 3)], materials["slate edge"])

    # ------------------------------------------------ what is parked: x, y, nose east?, colour
    cars = (
        (-21.7, 8.6, 1, "d9dcdf"), (-21.7, 6.1, 1, "e9ebee"), (-21.7, 4.2, 1, "f0f1f2"),
        (-21.7, -1.4, 1, "5a5f66"), (-21.7, -5.2, 1, "8d9299"),
        (-11.8, 8.7, 0, "4a5150"), (-11.8, 3.6, 0, "20252c"), (-11.8, -5.6, 0, "e9ebee"), (-11.8, -8.2, 1, "1c2f8c"),
        (-7.3, -8.4, 1, "aebfcc"), (-7.3, -5.9, 1, "c9ced2"), (-7.3, 8.5, 1, "7e1f22"),
        (2.9, -8.6, 0, "3a3f45"), (2.9, -6.0, 0, "8d9299"), (7.0, -8.6, 1, "e9ebee"),
        (7.05, 5.95, 1, "e9ebee"), (2.85, 6.6, 1, "20252c"), (2.85, 8.75, 1, "1c1d20"),
    )
    for x, y, east, tone in cars:
        car(x, y, (0 if east else math.pi) + choose.uniform(-0.03, 0.03), tone, FLOOR)
    rows = (
        (-12.6, 5.2, 4, 0.62, 180), (-12.6, -3.2, 8, 0.62, 180),  # Beside driveway 1.
        (-6.7, -3.6, 1, 0.9, 200), (-6.7, -0.9, 1, 0.9, 0), (-6.7, 1.6, 6, 0.62, 0),  # Beside driveway 2.
        (14.0, 6.9, 4, 0.66, 0),  # Beside the porch, seen from the club house.
    )
    paints = ("iron", "bike", "iron", "blue", "iron")
    for x, y, count, gap, turn in rows:
        for i in range(count):
            bike(x + choose.uniform(-0.12, 0.12), y + i * gap, math.radians(turn) + choose.uniform(-0.12, 0.12), FLOOR, paints[(i + int(x)) % 5])
    for i, x in enumerate((13.9, 14.6, 15.4, 17.0)):
        bike(x, -5.4, math.radians(100) + choose.uniform(-0.15, 0.15), FLOOR, paints[i])

    fine = ("sign", "tube", "downlight", "cove", "steel", "frame", "iron", "clear", "red", "ochre light", "brown trim", "glow strip")
    for name, parts in groups.items():
        boxes(("fine floor " if name in fine else "floor ") + name, parts, materials[name])
