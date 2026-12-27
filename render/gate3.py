"""Block E's front, the temple beside it and the way in from gate 3, from the user's photo."""
import math
import random

METRES, ORIGIN, ANGLE = 0.2, (628, 503), math.radians(50.3)
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)


def ground(px, py):
    """Site plan pixels to ground metres (x east-ish, y north-ish), as in model/site.ts."""
    dx, dy = (px - ORIGIN[0]) * METRES, (py - ORIGIN[1]) * METRES
    return dx * COS + dy * SIN, dx * SIN - dy * COS



def ground_back(x, y):
    """Ground metres back to site plan pixels."""
    return ORIGIN[0] + (x * COS + y * SIN) / METRES, ORIGIN[1] + (x * SIN - y * COS) / METRES


FRONT = (ground(628, 165), ground(690, 160))
PLAZA = [ground(*p) for p in ((590, 180), (628, 180), (638, 249), (590, 254))]
WAY_IN = [ground(*p) for p in ((584, -8), (630, -22), (632, 40), (634, 140), (690, 141), (690, 160), (612, 180), (590, 160))]
# Kept clear of trees, so Block E's front can be seen from its own view.
OUTLOOK = [ground(*p) for p in ((616, 30), (700, 30), (705, 141), (634, 140))]
TEMPLE = (612, 231)
TOP = 34.0


# Block E's side facing the lane and Block F, and Block D's beside it (plan pixels).
LANE_SIDE = ((705, 295), (580, 320))
D_SIDE = ((860, 235), (745, 270))


def on_lane_side(x, y):
    """Whether a window of Block E lies on the side that lane_side builds in full."""
    (x1, y1), (x2, y2) = (ground(*p) for p in LANE_SIDE)
    run = math.hypot(x2 - x1, y2 - y1)
    return abs((x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)) / run < 0.4 and 0 < ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / run < run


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
        x, y = ground(*along(west, east, t, 0.75))
        fx, fy = ground(*along(west, east, t, -0.1))
        wash = lamp("SPOT", place(x, 9.5, -y), 1300, (1, 0.74, 0.44), spot_size=math.radians(64), spot_blend=1.0, shadow_soft_size=0.1)
        wash.rotation_euler = (place(fx, 19.0, -fy) - place(x, 9.5, -y)).to_track_quat("-Z", "Y").to_euler()
        box("iron", *along(west, east, t, 0.7), 9.4, 0.3, 0.14, 0.2, slope)

    # The stair tower behind the temple, with a lit frosted window on every floor.
    for floor in range(10):
        box("frosted", 619, 252.7, 4.9 + floor * 3.1, 1.5, 0.9, 0.2, 0.19)
        box("iron", 619, 252.2, 5.0 + floor * 3.1, 1.5, 0.06, 0.1, 0.19)

    # Block E's side facing the lane, bay by bay from left to right as in the night photos.
    a, b = LANE_SIDE
    length = math.hypot(b[0] - a[0], b[1] - a[1]) * METRES
    lean = -math.atan2(b[1] - a[1], b[0] - a[0])

    def side(material, at, up, out, wide, tall, deep):
        box(material, *along(a, b, 1 - at / length, out), up, wide, tall, deep, lean)

    roof, low = TOP, 3.0
    high = roof - low
    for at, wide in ((2.0, 4.0), (9.9, 2.6), (23.35, 4.3)):  # Plain plastered walls.
        side("E wall", at, low + high / 2 + 0.4, 0.2, wide, high + 0.8, 0.4)
        side("E trim", at, roof + 0.85, 0.25, wide + 0.1, 0.14, 0.6)
    for at, wide in ((4.6, 1.2), (20.4, 1.6)):  # Brown recesses with small windows and pipes.
        side("E trim", at, low + high / 2, 0.05, wide, high, 0.1)
        for floor in range(10):
            y = low + floor * 3.1 + 1.9
            side("E frame", at + 0.15, y, 0.12, 0.62, 0.92, 0.06)
            side("glass" if choose.random() < 0.8 else "frosted", at + 0.15, y, 0.16, 0.44, 0.74, 0.05)
            if at < 5 and floor % 2:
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
    for (p, q), ups, block in ((LANE_SIDE, (1 - 4.6 / length, 1 - 9.9 / length, 1 - 20.4 / length), 4), (D_SIDE, (0.1, 0.5, 0.9), 3)):
        tall = TOP if block == 4 else 21.6
        for t in ups:
            x, y = ground(*along(p, q, t, 1.7))
            fx, fy = ground(*along(p, q, t, -0.4))
            spot = lamp("SPOT", place(x, tall + 1.1, -y), 2600, (1, 0.70, 0.40), spot_size=math.radians(92), spot_blend=0.9, shadow_soft_size=0.12)
            spot.rotation_euler = (place(fx, tall - 15, -fy) - place(x, tall + 1.1, -y)).to_track_quat("-Z", "Y").to_euler()
            spot["block"] = block
            box("bulb" if block == 4 else "D bulb", *along(p, q, t, 1.0), tall + 1.1, 0.35, 0.2, 0.35, lean)

    # The temple: steps, carved hall, doorway and curved spire.
    px, py = TEMPLE
    for step in range(3):
        box("plaza", px, py - 14 + step * 1.6, 0.42 + step * 0.15, 6.4, 0.16, 9.6 - step * 0.6)
    base = 0.85
    box("marble", px, py, base + 0.25, 5.0, 0.5, 5.0)
    box("marble", px, py, base + 2.0, 4.3, 3.3, 4.3)
    for up, wide, tall in ((0.62, 4.6, 0.12), (3.15, 4.5, 0.12), (3.7, 4.9, 0.18), (4.35, 4.7, 0.12)):
        box("marble", px, py, base + up, wide, tall, wide)
    for i in range(11):  # A small railing round the roof.
        for dx, dy in ((-2.2 + i * 0.44, -2.2), (-2.2 + i * 0.44, 2.2), (-2.2, -2.2 + i * 0.44), (2.2, -2.2 + i * 0.44)):
            box("marble", px + dx / METRES, py + dy / METRES, base + 4.05, 0.17, 0.5, 0.17)
    for side in (-1, 1):
        for inset in (1.05, 1.95):
            box("marble", px + side * inset / METRES, py - 2.25 / METRES, base + 1.9, 0.26, 3.0, 0.4)
    front = py - 2.18 / METRES
    box("door", px, front, base + 1.55, 1.7, 2.3, 0.14)
    for row in range(5):
        for side in (-0.42, 0.42):
            box("gold", px + side / METRES, front - 0.45, base + 0.7 + row * 0.43, 0.56, 0.28, 0.08)
    for i in range(9):  # Scalloped arch over the door.
        a = math.pi * i / 8
        box("marble", px + 0.95 * math.cos(a) / METRES, front - 0.8, base + 2.45 + 0.42 * math.sin(a), 0.3, 0.3, 0.3)

    profile = [(1.75, 0), (1.72, 0.5), (1.62, 1.1), (1.42, 1.9), (1.14, 2.7), (0.8, 3.4), (0.48, 3.9), (0.3, 4.1), (0.52, 4.25), (0.52, 4.4), (0.16, 4.6), (0.2, 4.8), (0.04, 5.3)]
    cx, cy = ground(px, py)
    points = []
    for radius, up in profile:
        for i in range(24):  # A ribbed square, as on a stone shikhara.
            a = math.tau * i / 24
            r = radius * (1.0 if i % 2 else 0.9) / max(abs(math.cos(a)), abs(math.sin(a))) ** 0.7
            points.append(tuple(place(cx + r * math.cos(a + ANGLE), base + 4.2 + up, -(cy + r * math.sin(a + ANGLE)))))
    faces = [(k * 24 + i, k * 24 + (i + 1) % 24, k * 24 + 24 + (i + 1) % 24, k * 24 + 24 + i) for k in range(len(profile) - 1) for i in range(24)]
    add_mesh("spire", points, faces, materials["marble"])
    # A gilded finial over the spire, floodlit from the four corners of the roof, with a line of
    # light round the roof edge. Not there today; added at the user's wish.
    turned = [(0.02, 9.35), (0.17, 9.4), (0.24, 9.58), (0.17, 9.76), (0.07, 9.84), (0.13, 9.95), (0.11, 10.08), (0.03, 10.2), (0.015, 10.75)]
    points = [tuple(place(cx + r * math.cos(math.tau * i / 16), base + up, -(cy + r * math.sin(math.tau * i / 16)))) for r, up in turned for i in range(16)]
    add_mesh("finial", points, [(k * 16 + i, k * 16 + (i + 1) % 16, k * 16 + 16 + (i + 1) % 16, k * 16 + 16 + i) for k in range(len(turned) - 1) for i in range(16)], materials["gold"], smooth=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lx, ly = ground(px + sx * 2.0 / METRES, py + sy * 2.0 / METRES)
            tx, ty = cx + (lx - cx) * 0.12, cy + (ly - cy) * 0.12
            box("temple glow", px + sx * 2.0 / METRES, py + sy * 2.0 / METRES, base + 4.35, 0.12, 0.06, 0.12)
            up_light = lamp("SPOT", place(lx, base + 4.42, -ly), 1100, (1, 0.70, 0.36), spot_size=math.radians(70), spot_blend=0.9, shadow_soft_size=0.08)
            up_light.rotation_euler = (place(tx, base + 7.6, -ty) - place(lx, base + 4.42, -ly)).to_track_quat("-Z", "Y").to_euler()
    for side in (-1, 1):
        box("temple glow", px, py + side * 2.38 / METRES, base + 3.57, 4.7, 0.035, 0.05)
        box("temple glow", px + side * 2.38 / METRES, py, base + 3.57, 0.05, 0.035, 4.7)
    lamp("POINT", place(cx, base + 11.2, -cy), 24, (1, 0.8, 0.5), shadow_soft_size=0.2)

    # A warm wash up the front.
    x, y = ground(px, py - 22)
    wash = lamp("SPOT", place(x, 1.0, -y), 900, (1, 0.76, 0.5), spot_size=math.radians(75), spot_blend=1.0, shadow_soft_size=0.3)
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
