"""Gives the temple the colour of its real stone, pale pink sandstone, the same from every side.

Its walls stand between tall blocks, so shade and light thrown back from tan plaster turn them grey
or brown from some sides, and the model has them nearly white. The shapes the website bends its pictures over (public/views/shape-blocks.bin.gz)
tell which spots of a picture are temple, so only those are coloured, without rendering anything again.
"""
import gzip
import json
import math
import os
import struct

import numpy as np

import gate3

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..")
CENTRE = np.array(gate3.ground(*gate3.TEMPLE))
FLOOR, TOP = 0.88, 11.8  # From the plinth up to the tip.
STONE = np.float32([1.38, 0.91, 0.72])  # Measured on a daylight photo of its front, before the film look softens it.
YELLOW = np.float32([1.60, 0.90, 0.20])  # The stone under the temple's own lamps, as the user asked: yellow only.
_shape = None


def shape():
    global _shape
    if _shape is None:
        data = gzip.open(os.path.join(SITE, "public/views/shape-blocks.bin.gz")).read()
        size = struct.unpack("<I", data[:4])[0]
        head = json.loads(data[4:4 + size])
        faces = np.frombuffer(data, "<u4", head["arrays"]["faces"], 4 + size).reshape(-1, 3)
        points = np.frombuffer(data, "<i2", head["arrays"]["points"], 4 + size + faces.size * 4).reshape(-1, 4)
        hidden = np.array([[c == "1" for c in row] for row in head["hidden"]])
        _shape = faces, points[:, :3] * head["unit"], points[:, 3], hidden
    return _shape


def camera(name):
    """Where a block's view is taken from, and its row in the shapes' hidden list; None for other pictures."""
    block, _, number = name.partition("-")
    if block.upper() not in tuple("ABCDE") or (number and not number.isdigit()) or (not number and block not in tuple("ABCDE")):
        return None
    view = json.load(open(os.path.join(SITE, "src/lib/views.json")))["blocks"][block.upper()]
    frame, eye, target = int(number or 0), np.array(view["position"], float), np.array(view["target"], float)
    a = math.tau * frame / view["frames"]
    off = eye - target
    eye = target + [off[0] * math.cos(a) - off[1] * math.sin(a), off[0] * math.sin(a) + off[1] * math.cos(a), off[2]]
    forward = (target - eye) / np.linalg.norm(target - eye)
    right = np.array([forward[1], -forward[0], 0]) / math.hypot(forward[0], forward[1])
    return eye, np.stack([right, np.cross(right, forward), forward]), view["lens"], "ABCDE".index(block.upper()) * view["frames"] + frame


def mask(name, width, height):
    """How much of each spot is temple wall: (rows, columns, share), or None when it is out of sight."""
    found = camera(name)
    if not found:
        return None
    eye, axes, lens, row = found
    fine = 2  # Each spot is looked at in four places, for soft edges.
    w, h, scale = width * fine, height * fine, lens * width * fine
    corners = np.array([[*(CENTRE + [a, b]), up] for a in (-3.9, 3.9) for b in (-3.9, 3.9) for up in (0.8, 12)])
    seen = (corners - eye) @ axes.T
    if seen[:, 2].min() < 1:
        return None
    x, y = w / 2 + seen[:, 0] / seen[:, 2] * scale, h / 2 - seen[:, 1] / seen[:, 2] * scale
    left, right = max(0, int(x.min()) // fine * fine), min(w, (int(x.max()) // fine + 1) * fine)
    top, bottom = max(0, int(y.min()) // fine * fine), min(h, (int(y.max()) // fine + 1) * fine)
    if right - left < 4 or bottom - top < 4:
        return None

    faces, points, groups, hidden = shape()
    at = (points - eye) @ axes.T
    depth = np.maximum(at[:, 2], 1e-3)
    px, py = w / 2 + at[:, 0] / depth * scale - left, h / 2 - at[:, 1] / depth * scale - top
    shown = (at[:, 2] > 0.5) & ~hidden[groups, row]
    wide, tall = right - left, bottom - top
    fx, fy = px[faces], py[faces]
    use = shown[faces].all(1) & (fx.max(1) > 0) & (fx.min(1) < wide) & (fy.max(1) > 0) & (fy.min(1) < tall) & (at[faces, 2].min(1) < seen[:, 2].max())
    nearest = np.zeros((tall, wide))  # One over the distance, so nearer is larger.
    for (x0, x1, x2), (y0, y1, y2), d in zip(fx[use], fy[use], 1 / depth[faces[use]]):
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        l, r = max(0, math.ceil(min(x0, x1, x2) - 0.5)), min(wide, math.floor(max(x0, x1, x2) + 0.5))
        t, b = max(0, math.ceil(min(y0, y1, y2) - 0.5)), min(tall, math.floor(max(y0, y1, y2) + 0.5))
        if abs(area) < 1e-9 or l >= r or t >= b:
            continue
        gx, gy = np.arange(l, r) + 0.5, np.arange(t, b)[:, None] + 0.5
        one = ((gx - x0) * (y2 - y0) - (x2 - x0) * (gy - y0)) / area
        two = ((x1 - x0) * (gy - y0) - (gx - x0) * (y1 - y0)) / area
        inside = (one >= 0) & (two >= 0) & (one + two <= 1)
        near = d[0] + one * (d[1] - d[0]) + two * (d[2] - d[0])
        part = nearest[t:b, l:r]
        np.copyto(part, near, where=inside & (near > part))

    far = 1 / np.maximum(nearest, 1e-6)
    gx, gy = np.arange(wide) + 0.5 + left - w / 2, h / 2 - (np.arange(tall)[:, None] + 0.5 + top)
    spot = eye + far[..., None] * (gx[..., None] / scale * axes[0] + gy[..., None] / scale * axes[1] + axes[2])
    dx, dy = spot[..., 0] - CENTRE[0], spot[..., 1] - CENTRE[1]
    # The temple's own axes: along its front, and back from its door.
    along, back = dx * gate3.COS + dy * gate3.SIN, dx * gate3.SIN - dy * gate3.COS
    # Only the eave reaches out 3 metres; Block E's rooms begin right behind it, above and below.
    up = spot[..., 2]
    reach = np.where((up > 4.45) & (up < 5.15), 3.05, np.where(up < 5.9, 2.5, 2.15))
    temple = (np.abs(along) < reach) & (np.abs(back) < reach) & (up > FLOOR) & (up < TOP)
    temple &= ~((back < -0.82) & (back > -1.2) & (np.abs(along) < 0.86) & (up < 3.25))  # Not the door.
    if not temple.any():
        return None
    share = temple.reshape(tall // fine, fine, wide // fine, fine).mean((1, 3), dtype="f4")
    return slice(top // fine, bottom // fine), slice(left // fine, right // fine), share[..., None]


def colour(picture, found, exposure, lamplight):
    """Gives the temple's walls their stone colour and lifts their shade, and makes the lamps on them yellow.
    `picture` is in light, not yet film; `lamplight` is the part of it that comes from lamps."""
    rows, columns, share = found
    part = picture[rows, columns]
    red, green, blue = part[..., :1], part[..., 1:2], part[..., 2:]
    # Leaves and flags in front of the walls keep their colours.
    leaf = np.clip((green / np.maximum(np.maximum(red, blue), 1e-6) - 1.02) / 0.08, 0, 1)
    flag = np.clip((red / np.maximum(green, 1e-6) - 2.2) / 0.6, 0, 1)
    weights = np.float32([0.2126, 0.7152, 0.0722])[:, None]
    level = part @ weights
    lit = np.clip((lamplight[rows, columns] @ weights) / np.maximum(level, 1e-6), 0, 1)
    share = share * (1 - leaf * (1 - lit)) * (1 - flag * (1 - lit))
    shown = level * 2 ** exposure
    lift = (0.8 + 1.65 / (1 + (shown / 0.14) ** 1.3)) * (1 - lit) + 1.25 * lit
    soft = level / (1 + shown * (0.45 + 0.35 * lit))  # Bright film turns every colour white, so sun and lamps stay below that.
    stone = STONE ** (1 + 0.75 * np.clip(shown / 0.6, 0, 1))  # Pinker in full sun, where film would take the pink away.
    own = 0.2 * (1 - lit)
    clean = (own * part + (1 - own) * soft * (stone * (1 - lit) + YELLOW * lit)) * lift
    picture[rows, columns] = part + (clean - part) * share
    return picture
