"""Night lights for Blocks A to E, the same kinds Block F has: warm floodlights hung from the roof's edge,
light strips under the ledges and crowns, and narrow uplights standing on the ledges.
"""
import math

WARM = (1, 0.66, 0.34)


def _spot(lamp, place, start, end, energy, wide, blend):
    where, goal = place(start[0], start[2], -start[1]), place(end[0], end[2], -end[1])
    light = lamp("SPOT", where, energy, WARM, spot_size=math.radians(wide), spot_blend=blend, shadow_soft_size=0.1)
    light.rotation_euler = (goal - where).to_track_quat("-Z", "Y").to_euler()
    light["night"] = True


def flood(side, u, top, lamp, place, energy=1700, face=0.0, drop=11):
    """A floodlight on a bent bracket at the roof's edge, shining down the wall."""
    out = face + 1.05
    side.box("bracket", u - 0.04, u + 0.04, top - 0.9, top, face - 0.12, face - 0.04)
    side.box("bracket", u - 0.03, u + 0.03, top - 0.09, top - 0.03, face - 0.1, out - 0.1)
    side.box("bracket", u - 0.16, u + 0.16, top - 0.11, top - 0.01, out - 0.36, out - 0.04)
    side.box("bulb", u - 0.13, u + 0.13, top - 0.16, top - 0.11, out - 0.33, out - 0.07)
    _spot(lamp, place, (*side.at(u, out), top - 0.12), (*side.at(u, face - 0.6), top - drop), energy, 100, 0.9)


def strip(side, a, b, up, out):
    """A thin line of warm light, tucked under something that stands out."""
    side.box("led", a + 0.08, b - 0.08, up - 0.045, up - 0.005, out - 0.075, out)


def uplight(side, u, low, high, face, lamp, place, energy=520):
    side.box("bracket", u - 0.08, u + 0.08, low, low + 0.12, face + 0.2, face + 0.36)
    _spot(lamp, place, (*side.at(u, face + 0.5), low + 0.15), (*side.at(u, face - 0.25), high), energy, 34, 1.0)


def block_d(sides, roof, lamp, place):
    """Block D's front and the side towards Gate 3, which blockd.py builds."""
    front, side = sides[0], sides[3]
    strip(front, 0.8, front.long - 0.8, roof + 1.6, 0.6)
    for u in (0.9, front.long - 0.9):
        flood(front, u, roof + 0.7, lamp, place, 1200, face=1.2)
        uplight(front, u, 9.4, roof, 1.0, lamp, place)
    long = side.long
    strip(side, 4.7, long - 5.2, roof + 1.32, 0.35)
    for a, b in ((6.0, 10.8), (12.7, long - 6.5)):
        strip(side, a, b, 9.2, 0.9)
    for u in (3.4, 11.7, long - 3.7):
        flood(side, u, roof + 0.9, lamp, place, face=0.5)


def tall_block(sides, roof, lamp, place, lit=()):
    """Block E: floodlights every five metres or so on the roof's edge and a wash from the low ledge.
    `lit` holds the lamps it already has, so none stand twice."""
    for side in sides:
        if side.long < 5:
            continue
        count = max(2, round(side.long / 5))
        for i in range(count):
            u = side.long * (i + 0.5) / count
            x, y = side.at(u, 1.3)
            if any(math.hypot(x - a, y - b) < 2.5 for a, b in lit):
                continue
            flood(side, u, roof + 0.9, lamp, place, 2300, face=0.8, drop=17)
            _spot(lamp, place, (*side.at(u, 1.6), 9.5), (*side.at(u, 0.2), 22.0), 550, 70, 1.0)
