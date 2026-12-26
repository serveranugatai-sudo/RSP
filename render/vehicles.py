"""Cars, motorbikes and scooters, smooth enough to stand next to. Metres, nose towards +x, on z = 0.

Every maker returns parts for join_parts: (vertices, faces, material). `m` holds the materials.
"""
import math


def _loft(rings):
    """Joins closed rings of equal length into a skin, with both ends closed."""
    k = len(rings[0])
    faces = [(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for r in range(len(rings) - 1) for i in range(k)]
    return [p for ring in rings for p in ring], faces + [tuple(range(k))[::-1], tuple(range((len(rings) - 1) * k, len(rings) * k))]


def _round(n, power):
    """Points round a unit square with soft corners."""
    out = []
    for i in range(n):
        a = math.tau * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((math.copysign(abs(c) ** (2 / power), c), math.copysign(abs(s) ** (2 / power), s)))
    return out


def ball(centre, radii, tilt=0.0, n=14):
    """A rounded lump, leaning by `tilt` in the plane of travel."""
    rings = []
    c, s = math.cos(tilt), math.sin(tilt)
    for j in range(1, 9):
        b = math.pi * j / 9
        ring = []
        for i in range(n):
            a = math.tau * i / n
            x, y, z = radii[0] * math.cos(b), radii[1] * math.sin(b) * math.cos(a), radii[2] * math.sin(b) * math.sin(a)
            ring.append((centre[0] + x * c - z * s, centre[1] + y, centre[2] + x * s + z * c))
        rings.append(ring)
    return _loft(rings)


def tube(a, b, radius, n=8):
    d = [q - p for p, q in zip(a, b)]
    run = math.sqrt(sum(v * v for v in d))
    d = [v / run for v in d]
    side = (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)
    u = [d[1] * side[2] - d[2] * side[1], d[2] * side[0] - d[0] * side[2], d[0] * side[1] - d[1] * side[0]]
    size = math.sqrt(sum(v * v for v in u))
    u = [v / size for v in u]
    w = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]
    return _loft([[tuple(p[k] + radius * (math.cos(math.tau * i / n) * u[k] + math.sin(math.tau * i / n) * w[k]) for k in range(3)) for i in range(n)] for p in (a, b)])


def wheel(x, y, radius, thick, wide, n=28):
    """A tyre standing in the plane of travel."""
    vertices, faces, k = [], [], 8
    for i in range(n):
        a = math.tau * i / n
        for j in range(k):
            b = math.tau * j / k
            r = radius - thick + thick * math.cos(b)
            vertices.append((x + r * math.cos(a), y + wide * math.sin(b), radius + r * math.sin(a)))
    for i in range(n):
        for j in range(k):
            faces.append((i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j))
    return vertices, faces


def disc(x, y, z, radius, n=24):
    points = [(x + radius * math.cos(math.tau * i / n), y, z + radius * math.sin(math.tau * i / n)) for i in range(n)]
    return points, [tuple(range(n))]


def slab(x, y, z, w, d, h):
    p = [(x + a * w / 2, y + b * d / 2, z + c * h / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    return p, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def car(m, tall=False):
    """A hatchback, or a taller one with a square back."""
    lift, grow = (0.08, 1.12) if tall else (0.0, 1.0)
    parts = []
    outline = _round(28, 4.5)
    stations = [(-2.04, 0.70, 0.46, 0.84), (-1.98, 0.80, 0.36, 0.95), (-1.7, 0.86, 0.29, 1.0), (-0.9, 0.88, 0.26, 1.01), (0.2, 0.88, 0.26, 0.99),
                (0.95, 0.875, 0.26, 0.97), (1.45, 0.85, 0.28, 0.90), (1.85, 0.79, 0.33, 0.80), (2.02, 0.70, 0.40, 0.70), (2.07, 0.60, 0.45, 0.62)]
    body = [[(x, w * p, lift + (lo + hi * grow) / 2 + (hi * grow - lo) / 2 * q) for p, q in outline] for x, w, lo, hi in stations]
    parts.append((*_loft(body), m["paint"]))
    # The cabin: glass all round, painted pillars over it and a painted roof.
    belt = lift + 0.93 * grow
    back = (-1.98, -1.9, -1.8) if tall else (-1.86, -1.66, -1.38)
    rings = ((belt, back[0], 1.12, 0.79), (belt + 0.27, back[1], 0.70, 0.74), (belt + 0.50, back[2], 0.28, 0.655))
    soft = _round(32, 6)
    ring = lambda z, a, b, w: [((a + b) / 2 + (b - a) / 2 * p, w * q, z) for p, q in soft]
    parts.append((*_loft([ring(*r) for r in rings]), m["glass"]))
    z, a, b, w = rings[2]
    parts.append((*_loft([ring(z - 0.02, a - 0.02, b + 0.03, w + 0.015), ring(z + 0.035, a, b - 0.03, w), ring(z + 0.065, a + 0.18, b - 0.2, w - 0.13)]), m["paint"]))
    for side in (-1, 1):
        def post(low, high, thick):
            parts.append((*tube((low, side * 0.775, belt - 0.02), (high, side * 0.65, z), thick, 6), m["paint"]))
        post(1.02, 0.2, 0.032)
        post(back[0] + 0.14, back[2] + 0.12, 0.075)
        parts.append((*tube((-0.42, side * 0.79, belt), (-0.46, side * 0.66, z), 0.028, 6), m["trim"]))
        parts.append((*tube((back[0] + 0.2, side * 0.80, belt), (1.0, side * 0.80, belt), 0.014, 6), m["trim"]))
        parts.append((*ball((0.82, side * 0.95, belt + 0.07), (0.07, 0.10, 0.065), n=8), m["paint"]))
        for x in (0.86, -0.40, -1.22):  # Door gaps.
            parts.append((*slab(x, side * 0.872, lift + 0.66, 0.012, 0.022, 0.52), m["trim"]))
        for x in (0.05, -0.85):
            parts.append((*slab(x, side * 0.885, lift + 0.86, 0.18, 0.02, 0.03), m["trim"]))
        parts.append((*slab(0.0, side * 0.86, lift + 0.33, 2.0, 0.05, 0.1), m["trim"]))
        parts.append((*ball((1.80, side * 0.60, lift + 0.73 * grow), (0.24, 0.15, 0.075), -0.2), m["head"]))
        parts.append((*ball((-1.95, side * 0.68, lift + 0.84 * grow), (0.09, 0.12, 0.10)), m["tail"]))
        for x in (-1.27, 1.30):
            parts.append((*disc(x, side * 0.885, 0.36 + lift * 0.4, 0.40), m["trim"]))
            v, f = wheel(x, side * 0.80, 0.32 + lift * 0.3, 0.055, 0.10)
            parts.append((v, f, m["tyre"]))
            parts.append((*disc(x, side * 0.888, 0.32 + lift * 0.3, 0.215), m["rim"]))
            for k in range(5):
                a = math.tau * k / 5 + 0.3
                parts.append((*tube((x, side * 0.895, 0.32 + lift * 0.3), (x + 0.2 * math.cos(a), side * 0.892, 0.32 + lift * 0.3 + 0.2 * math.sin(a)), 0.022, 5), m["alloy"]))
    parts.append((*slab(2.03, 0, lift + 0.60, 0.07, 0.72, 0.13), m["trim"]))
    parts.append((*slab(2.0, 0, lift + 0.41, 0.09, 1.0, 0.10), m["trim"]))
    parts.append((*slab(-2.0, 0, lift + 0.42, 0.08, 1.2, 0.14), m["trim"]))
    parts.append((*slab(2.075, 0, lift + 0.50, 0.02, 0.42, 0.09), m["plate"]))  # Left blank on purpose.
    parts.append((*slab(-2.05, 0, lift + 0.66, 0.02, 0.42, 0.10), m["plate"]))
    return parts


def motorbike(m):
    parts = []
    for x in (-0.64, 0.66):
        v, f = wheel(x, 0, 0.30, 0.045, 0.05)
        parts.append((v, f, m["tyre"]))
        for k in range(6):
            a = math.tau * k / 6
            parts.append((*tube((x, 0, 0.30), (x + 0.23 * math.cos(a), 0, 0.30 + 0.23 * math.sin(a)), 0.013, 5), m["alloy"]))
        parts.append((*tube((x, -0.06, 0.30), (x, 0.06, 0.30), 0.05), m["alloy"]))
    parts += [
        (*ball((0.16, 0, 0.83), (0.27, 0.125, 0.13), 0.12), m["paint"]),
        (*ball((-0.36, 0, 0.81), (0.38, 0.12, 0.065), 0.05), m["seat"]),
        (*ball((-0.68, 0, 0.82), (0.17, 0.075, 0.075), 0.25), m["paint"]),
        (*ball((0.05, 0, 0.45), (0.21, 0.13, 0.19)), m["trim"]),
        (*ball((-0.22, 0, 0.60), (0.19, 0.11, 0.12)), m["paint"]),
        (*tube((0.02, -0.14, 0.30), (-0.78, -0.17, 0.38), 0.045), m["alloy"]),
        (*ball((0.60, 0, 0.92), (0.10, 0.10, 0.10)), m["head"]),
        (*ball((0.55, 0, 0.97), (0.12, 0.11, 0.10)), m["trim"]),
        (*tube((0.46, -0.36, 1.05), (0.46, 0.36, 1.05), 0.016), m["trim"]),
        (*ball((-0.86, 0, 0.78), (0.03, 0.06, 0.035)), m["tail"]),
        (*tube((-0.05, 0.05, 0.32), (0.02, 0.27, 0.01), 0.013), m["trim"]),
        (*ball((0.66, 0, 0.62), (0.20, 0.06, 0.035)), m["trim"]),
    ]
    for side in (-1, 1):
        parts.append((*tube((0.66, side * 0.08, 0.30), (0.46, side * 0.09, 1.02), 0.024), m["alloy"]))
        parts.append((*tube((-0.64, side * 0.09, 0.30), (-0.46, side * 0.10, 0.74), 0.026), m["trim"]))
        parts.append((*tube((0.46, side * 0.36, 1.05), (0.38, side * 0.42, 1.05), 0.022), m["trim"]))
        parts.append((*tube((0.45, side * 0.28, 1.05), (0.42, side * 0.33, 1.2), 0.008), m["trim"]))
        parts.append((*ball((0.41, side * 0.35, 1.24), (0.02, 0.07, 0.045), n=8), m["trim"]))
    return parts


def scooter(m):
    parts = []
    for x in (-0.55, 0.62):
        v, f = wheel(x, 0, 0.225, 0.055, 0.055)
        parts.append((v, f, m["tyre"]))
        parts.append((*tube((x, -0.05, 0.225), (x, 0.05, 0.225), 0.13, 14), m["alloy"]))
    parts += [
        (*ball((-0.48, 0, 0.58), (0.42, 0.18, 0.19), 0.16), m["paint"]),
        (*ball((-0.36, 0, 0.80), (0.40, 0.155, 0.07), 0.04), m["seat"]),
        (*ball((0.02, 0, 0.32), (0.32, 0.17, 0.055)), m["trim"]),
        (*ball((0.40, 0, 0.62), (0.075, 0.21, 0.36), 0.26), m["paint"]),
        (*ball((0.61, 0, 0.42), (0.21, 0.085, 0.085), -0.1), m["paint"]),
        (*ball((0.33, 0, 0.99), (0.13, 0.15, 0.085)), m["paint"]),
        (*ball((0.42, 0, 1.0), (0.055, 0.10, 0.055)), m["head"]),
        (*tube((0.28, -0.33, 1.04), (0.28, 0.33, 1.04), 0.02), m["trim"]),
        (*ball((-0.88, 0, 0.66), (0.035, 0.10, 0.05)), m["tail"]),
        (*tube((-0.2, -0.17, 0.26), (-0.72, -0.18, 0.32), 0.045), m["trim"]),
        (*tube((-0.1, 0.05, 0.28), (-0.06, 0.24, 0.01), 0.013), m["trim"]),
        (*tube((0.62, 0.06, 0.23), (0.45, 0.06, 0.6), 0.02), m["alloy"]),
        (*tube((-0.92, 0, 0.78), (-0.70, 0, 0.86), 0.02), m["alloy"]),
    ]
    for side in (-1, 1):
        parts.append((*tube((0.28, side * 0.26, 1.04), (0.24, side * 0.31, 1.2), 0.008), m["trim"]))
        parts.append((*ball((0.23, side * 0.34, 1.24), (0.02, 0.065, 0.045), n=8), m["trim"]))
    return parts
