"""Block E's front, the temple beside it and the way in from gate 3, from the user's photo."""
import math
import random

METRES, ORIGIN, ANGLE = 0.2, (628, 503), math.radians(50.3)
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)


def ground(px, py):
    """Site plan pixels to ground metres (x east-ish, y north-ish), as in model/site.ts."""
    dx, dy = (px - ORIGIN[0]) * METRES, (py - ORIGIN[1]) * METRES
    return dx * COS + dy * SIN, dx * SIN - dy * COS


FRONT = (ground(628, 165), ground(690, 160))
PLAZA = [ground(*p) for p in ((590, 180), (628, 180), (638, 249), (590, 254))]
WAY_IN = [ground(*p) for p in ((584, -8), (630, -22), (632, 40), (634, 140), (690, 141), (690, 160), (612, 180), (590, 160))]
# Kept clear of trees, so Block E's front can be seen from its own view.
OUTLOOK = [ground(*p) for p in ((616, 30), (700, 30), (705, 141), (634, 140))]
TEMPLE = (612, 231)
TOP = 34.0


def build(boxes, add_mesh, plant, palms, bushes, materials, glass, frosted, lamp, bulb, words, car, place):
    choose = random.Random(3)
    groups = {}

    def box(material, px, py, up, across, tall, deep, turn=0.0):
        """A block on the plan's own axes: px and py in plan pixels, sizes in metres."""
        x, y = ground(px, py)
        c, s = math.cos(ANGLE + turn), math.sin(ANGLE + turn)
        m = [across * c, 0, -across * s, 0, 0, tall, 0, 0, deep * s, 0, deep * c, 0, x, up, -y, 1]
        groups.setdefault(material, []).append({"m": m, "c": "eef4ff"})

    def along(a, b, t, out=0.0):
        """A point on the wall from a to b (plan pixels), moved `out` metres away from the building."""
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        return (a[0] + (b[0] - a[0]) * t + (b[1] - a[1]) / length * out / METRES,
                a[1] + (b[1] - a[1]) * t - (b[0] - a[0]) / length * out / METRES)

    # Block E's front: name, ground floor windows, dark skirting and the ledge above.
    west, east = (628, 165), (690, 160)
    slope = math.atan2(5, 62)
    for t, wide in ((0.2, 2.6), (0.66, 2.6)):
        box("frosted", *along(west, east, t, 0.02), 1.75, wide, 1.5, 0.12, slope)
        for u in (-0.021, 0, 0.021):
            box("iron", *along(west, east, t + u * 10 * wide / 2.6 / 2.3, 0.1), 1.75, 0.06, 1.5, 0.06, slope)
    box("skirting", *along(west, east, 0.5, 0.06), 0.55, 12.6, 0.7, 0.25, slope)
    x, y = ground(*along(west, east, 0.17, 0.05))
    facing = math.atan2(FRONT[1][1] - FRONT[0][1], FRONT[1][0] - FRONT[0][0]) + math.pi
    words("BLOCK-E", 0.7, place(x, 3.35, -y), facing)

    # Floodlights on the roof edge, shining down the front.
    for t in (0.17, 0.83):
        x, y = ground(*along(west, east, t, 1.3))
        fx, fy = ground(*along(west, east, t, -0.4))
        spot = lamp("SPOT", place(x, TOP + 0.9, -y), 2600, (1, 0.72, 0.42), spot_size=math.radians(80), spot_blend=0.9, shadow_soft_size=0.12)
        spot.rotation_euler = (place(fx, TOP - 16, -fy) - place(x, TOP + 0.9, -y)).to_track_quat("-Z", "Y").to_euler()
        box("bulb", *along(west, east, t, 0.7), TOP + 0.9, 0.35, 0.2, 0.35, slope)

    # The stair tower behind the temple, with a lit frosted window on every floor.
    for floor in range(10):
        box("frosted", 619, 252.7, 4.9 + floor * 3.1, 1.5, 0.9, 0.2, 0.19)
        box("iron", 619, 252.2, 5.0 + floor * 3.1, 1.5, 0.06, 0.1, 0.19)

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
    box("gold", px, py, base + 9.6, 0.1, 0.7, 0.1)

    # Warm lamps, potted palms and planting in front of it.
    for lx, ly in ((600, 205), (624, 205)):
        x, y = ground(lx, ly)
        box("iron", lx, ly, 1.7, 0.1, 2.8, 0.1)
        box("bulb", lx, ly, 3.2, 0.3, 0.3, 0.3)
        lamp("POINT", place(x, 3.3, -y), 420, (1, 0.72, 0.42), shadow_soft_size=0.15)
    x, y = ground(px, py - 22)
    wash = lamp("SPOT", place(x, 1.0, -y), 900, (1, 0.76, 0.5), spot_size=math.radians(75), spot_blend=1.0, shadow_soft_size=0.3)
    wash.rotation_euler = (place(cx, 6.5, -cy) - place(x, 1.0, -y)).to_track_quat("-Z", "Y").to_euler()
    for bx, by in ((594, 196), (598, 192), (622, 190), (627, 194), (594, 214), (593, 236)):
        x, y = ground(bx, by)
        box("skirting", bx, by, 0.65, 0.7, 0.7, 0.7)
        plant(choose.choice(bushes), x, 0.95, -y, choose.uniform(0.9, 1.2))

    # The stone wall, planters and palms on the way in.
    start, end = (613.5, 52), (633, 139)
    lean = -math.atan2(end[0] - start[0], end[1] - start[1])
    length = math.hypot(end[0] - start[0], end[1] - start[1]) * METRES
    middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    box("stone", *middle, 1.7, 0.3, 2.8, length, -lean)
    box("skirting", *middle, 3.2, 0.7, 0.3, length + 0.3, -lean)
    for i in range(6):
        t = (i + 0.5) / 6
        wx, wy = start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t
        box("skirting", wx - 3.6, wy, 0.6, 0.8, 0.55, 2.0, -lean)
        x, y = ground(wx - 3.6, wy)
        for _ in range(2):
            plant(choose.choice(bushes), x + choose.uniform(-0.3, 0.3), 0.8, -y + choose.uniform(-0.6, 0.6), choose.uniform(0.6, 0.85))
    for wx, wy in ((654, 152), (664, 150), (682, 147)):
        x, y = ground(wx, wy)
        plant(palms[int(wx) % 2], x, 0.3, -y, 0.95)
        for _ in range(5):
            plant(choose.choice(bushes), x + choose.uniform(-0.9, 0.9), 0.3, -y + choose.uniform(-0.9, 0.9), choose.uniform(0.8, 1.1))

    # Block C stands on open parking: pale lit bays between columns, and cars.
    for a, b, bays in (((595, 70), (608, 135), 4), ((608, 135), (528, 160), 5)):
        turn = -math.atan2(b[1] - a[1], b[0] - a[0])
        wide = math.hypot(b[0] - a[0], b[1] - a[1]) * METRES / bays
        for i in range(bays):
            t = (i + 0.5) / bays
            box("bay", *along(a, b, t, 0.03), 1.5, wide - 0.7, 2.4, 0.12, turn)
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

    flat("street", "street", 0.16, [(800, -70), (800, -98), (436, 26), (446, 52)])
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
        x, y = ground(632, wy)
        plant(palms[wy % 2], x, 0.2, -y, 0.9)

    for kx, ky, tone in ((612, 146, "20252c"), (600, 150, "e6e8ea"), (588, 154, "8d9299")):
        x, y = ground(kx, ky)
        car(x, y, ANGLE - math.radians(70), tone)

    for name, parts in groups.items():
        boxes("gate " + name, parts, {"glass": glass, "frosted": frosted, "bulb": bulb}.get(name) or materials[name], name == "frosted")
