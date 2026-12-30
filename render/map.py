"""Draws the site map and two dimension sheets from the same numbers the 3D model is built from.

    python render/map.py OUT_FOLDER       writes site-map.html, sizes-site.html, sizes-block-f.html,
                                          and src/lib/grounds.json for the small maps on the website

Needs numpy (Blender's own python has it). Open the pages in a browser, or print them from it.
"""
import json
import math
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import around, blocka, clubhouse, gate3, groundfloor, lane, parking, roads, walls

corners = json.load(open(os.path.join(here, "..", "src", "lib", "turn.json"), encoding="utf8"))["tower"]["corners"]
fonts = "file:///" + os.path.abspath(os.path.join(here, "..", "node_modules", "@fontsource")).replace("\\", "/").replace(" ", "%20")
STEP, BACK = groundfloor.STEP, 6.8  # Block F's front steps back here, on the 48 x 22 m drawing.


def f(x, y):
    return parking.fit(x, y, corners)


def g(px, py):
    return gate3.ground(px, py)


def shift(points, up=parking.NEARER):
    return [(x, y + up) for x, y in points]


F = [f(-24, -11), f(24, -11), f(24, BACK), f(STEP, BACK), f(STEP, 11), f(-24, 11)]
CLUB = clubhouse.footprint()
LAWN = [clubhouse.ground(*p) for p in clubhouse.LAWN]
near, far, side = clubhouse.POOL
POOL = [clubhouse.ground(u, v) for u, v in ((near, -side), (far, -side), (far, side), (near, side))]
DECK = [clubhouse.ground(u, v) for u, v in ((8, -7.6), (18.4, -7.6), (18.4, 7.6), (8, 7.6))]
bend = clubhouse.ground(-15, 7.9)
CLUB_WALL = [clubhouse.ground(-17.4, -7.8), clubhouse.ground(18.5, -7.8), clubhouse.ground(18.5, 7.9), bend, (34.9, -8.5), (32.6, -16)]
west, east, south, north = parking.PIT
low, _, _, inner = parking.PIT_SIDE
RAMP = [f(*p) for p in ((west, north), (east, north), (east, south + 3), (east - 3, south), (low, south), (low, inner), (west, inner))]
PLAY = shift(parking.PLAY)
PLANT = shift([(-16.2, -30.2), (-8.8, -30.2), (-8.8, -24.3), (-16.2, -24.3)])
SOUTH_DRIVE = shift(parking.DRIVE)
SOUTH_WALL = shift([(-32.2, -13.4), (-32.2, -33.8), (-16.2, -33.8), (-16.2, -30.4), (-8.6, -30.4), (-8.6, -25.6), (32, -25.6), (32, -21.3)])
GARDEN = [(38, -10.5), (64, -12.5), (64, -36), (38, -34)]
TEMPLE = [g(gate3.TEMPLE[0] + a * 12, gate3.TEMPLE[1] + b * 12) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
BREAKERS = [[g(*p) for p in pair] for pair in around.BREAKERS] + [
    [f(24.1, 9.5), f(28.3, 9.5)], [gate3.places(-21.4, 38.6)[1], gate3.places(-16.6, 37.4)[1]], shift([(-21.4, -18.7), (-21.4, -23.2)])]
OUT = {n: [g(*p) for p in points] for n, points in {  # Pixels on the old plan, as in model/site.ts.
    "A": ((112, 290), (290, 262), (305, 352), (118, 383)), "B": ((306, 284), (460, 220), (478, 275), (395, 315), (318, 345)),
    "C": ((445, 122), (595, 70), (608, 135), (528, 160), (538, 255), (495, 270)), "D": ((755.5, 201.6), (878.5, 169.6), (893.5, 226.6), (778.5, 261.6)),
    "E": ((628, 165), (690, 160), (705, 295), (567, 322.6), (562, 264.4), (640, 250))}.items()}
SITE = [*roads.DRIVE_WALL, g(464, 79), g(470, 88), g(557, 63.5), g(577.6, 11.3), gate3.true(-79.5, 62.5), gate3.true(-71.6, 64.6), *(g(*p) for p in (*around.COURT_WALL, *around.NOOK_WALL)), *walls.LINES["north"][:9], (-9.3, lane.edge(-9.3)), (lane.LAST - 0.01, lane.edge(lane.LAST - 0.01)), (17.5, lane.edge(17.5)), (30, lane.edge(30)), (30.6, 14.8), (35.3, 12.5), (36, 6), (36.6, -1.5), (34.9, -8.5), (32.4, -17.6),
        (-32.2, -17.6), (-32.2, -6.8), *walls.LINES["south"][-2::-1], roads.moved(-101.0, -73.4, True)]
OUT["A"], OUT["B"], OUT["C"] = blocka.A, blocka.B, blocka.C  # As built from the photos of 27 and 28 December.
BACK_DRIVE = [[g(577.6, 11.3), g(557, 63.5)], [g(557, 63.5), g(470, 88)]]  # The wall from gate 3 to the bend by gate 2.
WASTE = [gate3.by_side(u, out) for u, out in ((-13.1, 9.1), (-7.0, 9.1), (-7.0, 12.8), (-13.1, 12.8))]
E_RAMP = [g(*around.lane_side(u - gate3.LONGER, v)) for u, v in ((-2.8, 5.5), (0.6, 5.5), (0.6, 9.8), (-2.8, 9.8))]
E_PLANTERS = [[g(*around.lane_side(u - gate3.LONGER, v)) for u, v in ((-1.4, a), (0.3, a), (0.3, b), (-1.4, b))] for a, b in ((-0.3, 5.3), (9.95, 11.3))]


def beside(line, towards, near_, far_):
    """A strip along a line, from near_ to far_ metres off it on the side of the point `towards`."""
    (x1, y1), (x2, y2) = line
    run = math.dist(*line)
    nx, ny = -(y2 - y1) / run, (x2 - x1) / run
    if (towards[0] - x1) * nx + (towards[1] - y1) * ny < 0:
        nx, ny = -nx, -ny
    return [(x + nx * d, y + ny * d) for (x, y), d in ((line[0], near_), (line[1], near_), (line[1], far_), (line[0], far_))]


def pillars(outline):
    """Where the pillars of the open parking stand, just inside the walls."""
    spots, (mx, my) = [], (sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline))
    for a, b in zip(outline, outline[1:] + outline[:1]):
        run = math.dist(a, b)
        bays = max(1, round(run / 4.4))
        spots += [(a[0] + (b[0] - a[0]) * i / bays, a[1] + (b[1] - a[1]) * i / bays) for i in range(bays)]
    return [(x + (mx - x) * 0.05, y + (my - y) * 0.05) for x, y in spots]
GATES = {"1": roads.GATE_1, "2": roads.GATE_2, "3": roads.GATE_3}


def nearest(a, b):
    """The shortest line between two outlines (or a point and an outline)."""
    def dense(line, closed=True):
        if len(line) == 1:
            return line
        ends = line[1:] + line[:1] if closed else line[1:]
        return [(x1 + (x2 - x1) * i / 60, y1 + (y2 - y1) * i / 60) for (x1, y1), (x2, y2) in zip(line, ends) for i in range(61)]
    return min(((p, q) for p in dense(a, len(a) > 2) for q in dense(b, len(b) > 2)), key=lambda pair: math.dist(*pair))


def between(a, b, off=0.0):
    """The shortest line between two open lines, less `off` metres at the first one's end (a planter, say)."""
    p, q = min((nearest([p1, p2], [q1, q2]) for p1, p2 in zip(a, a[1:]) for q1, q2 in zip(b, b[1:])), key=lambda pair: math.dist(*pair))
    t = off / math.dist(p, q)
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), q


class Sheet:
    def __init__(self, wide, tall, scale, project, origin):
        self.wide, self.tall, self.scale, self.project, self.origin = wide, tall, scale, project, origin
        self.parts, self.rows = [], []

    def at(self, p):
        x, y = self.project(*p)
        return (x - self.origin[0]) * self.scale, (y - self.origin[1]) * self.scale

    def path(self, points, closed=True):
        return "M" + "L".join("%.1f %.1f" % self.at(p) for p in points) + ("Z" if closed else "")

    def area(self, points, kind):
        self.parts.append(f'<path class="{kind}" d="{self.path(points)}"/>')

    def line(self, points, kind, wide=None):
        width = f' style="stroke-width:{wide * self.scale:.1f}"' if wide else ""
        self.parts.append(f'<path class="line {kind}" d="{self.path(points, False)}"{width}/>')

    def dot(self, p, r, kind):
        x, y = self.at(p)
        self.parts.append(f'<circle class="{kind}" cx="{x:.1f}" cy="{y:.1f}" r="{r * self.scale:.1f}"/>')

    def words(self, p, text, kind="", dx=0, dy=0, turn=0):
        x, y = self.at(p)
        x, y = x + dx, y + dy
        spin = f' transform="rotate({turn} {x:.1f} {y:.1f})"' if turn else ""
        lines = text.split("\n")
        size = {"block": 30, "small": 17, "place": 20, "gate": 19}.get(kind, 20)
        spans = "".join(f'<tspan x="{x:.1f}" dy="{0 if not i else size * 1.15:.0f}">{t}</tspan>' for i, t in enumerate(lines))
        self.parts.append(f'<text class="{kind}" x="{x:.1f}" y="{y:.1f}"{spin}>{spans}</text>')

    def size(self, what, a, b, how, off=0.0, value=None, t=0.5):
        """A numbered measuring line from a to b, moved `off` pixels to its left; how: map, photo or guess."""
        n = len(self.rows) + 1
        metres = value or math.dist(a, b)
        self.rows.append((n, what, metres, how))
        (x1, y1), (x2, y2) = self.at(a), self.at(b)
        run = math.hypot(x2 - x1, y2 - y1)
        nx, ny = (y2 - y1) / run, -(x2 - x1) / run
        out = []
        if off:
            for x, y in ((x1, y1), (x2, y2)):
                out.append(f'<path class="reach" d="M{x:.1f} {y:.1f}L{x + nx * (off + math.copysign(7, off)):.1f} {y + ny * (off + math.copysign(7, off)):.1f}"/>')
        x1, y1, x2, y2 = x1 + nx * off, y1 + ny * off, x2 + nx * off, y2 + ny * off
        out.append(f'<path class="size {how}" d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}"/>')
        for x, y in ((x1, y1), (x2, y2)):
            out.append(f'<path class="size {how}" d="M{x - nx * 7:.1f} {y - ny * 7:.1f}L{x + nx * 7:.1f} {y + ny * 7:.1f}"/>')
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        label = f"{metres:.1f}"
        wide = 40 + 10 * len(label)
        if run < wide + 12:  # Too short for its label: the label stands beside the line.
            x, y = x + nx * (wide / 2 + 6) * (1 if off >= 0 else -1), y + ny * 24 * (1 if off >= 0 else -1)
        self.late = getattr(self, "late", []) + [
            f'<g><rect class="tag {how}" x="{x - wide / 2:.1f}" y="{y - 13:.1f}" width="{wide}" height="26" rx="13"/>'
            f'<text class="tagno" x="{x - wide / 2 + 17:.1f}" y="{y + 6:.1f}">{n}</text><text class="tagm" x="{x + 13:.1f}" y="{y + 6:.1f}">{label}</text></g>']
        self.parts += out

    def north(self, x, y, angle):
        self.parts.append(f'<g transform="translate({x} {y}) rotate({angle})"><path class="arrow" d="M0 -34L13 20L0 11L-13 20Z"/></g>')
        a = math.radians(angle)
        self.parts.append(f'<text class="place" x="{x + math.sin(a) * 52:.0f}" y="{y - math.cos(a) * 52 + 7:.0f}">N</text>')

    def ruler(self, x, y, metres):
        s = self.scale
        for i in range(4):
            self.parts.append(f'<rect class="{"rule" if i % 2 == 0 else "rule pale"}" x="{x + i * metres / 4 * s:.1f}" y="{y}" width="{metres / 4 * s:.1f}" height="8"/>')
        for i in (0, 2, 4):
            self.parts.append(f'<text class="small" x="{x + i * metres / 4 * s:.1f}" y="{y + 28}">{metres * i // 4}{" m" if i == 4 else ""}</text>')

    def svg(self):
        return f'<svg viewBox="0 0 {self.wide} {self.tall}" width="{self.wide}" height="{self.tall}">{"".join(self.parts + getattr(self, "late", []))}</svg>'


def base(s, detail=False):
    """Everything both maps share, bottom layer first."""
    if not detail:
        s.line(roads.MAIN, "road", roads.MAIN_WIDE)
        for line in roads.LANES:
            s.line(line, "street", roads.LANE_WIDE)
        s.line(roads.DRIVE, "paved-line", roads.DRIVE_WIDE)
    s.area(SITE, "paved")
    if not detail:
        s.area(roads.BANK, "bank")
        s.area(roads.LAKE, "water")
        s.line(roads.DRIVE, "paved-line", roads.DRIVE_WIDE)
    s.area(lane.BAYS, "bays")
    (x1, y1), (x2, y2) = around.GARDEN_WALL  # The row of seven cars along the garden wall.
    run = math.hypot(x2 - x1, y2 - y1)
    s.area([(x1, y1), (x2, y2), (x2 - (y2 - y1) / run * 5.6, y2 + (x2 - x1) / run * 5.6), (x1 - (y2 - y1) / run * 5.6, y1 + (x2 - x1) / run * 5.6)], "bays")
    for i in range(1, 11):
        x = lane.FIRST + i * (lane.LAST - lane.FIRST) / 11
        s.line([(x, lane.edge(x) - lane.DEEP), (x, lane.edge(x))], "mark")
    s.area(PLAY, "play")
    s.area(PLANT, "service")
    s.area(GARDEN, "garden")
    s.area(LAWN, "lawn")
    s.area(DECK, "deck")
    s.area(POOL, "pool")
    s.area(CLUB, "club")
    s.area(RAMP, "ramp")
    s.area(F, "tower")
    for i, (a, b) in enumerate(groundfloor.WAYS):
        ends = (-11, 11) if i < 2 else (-11, -4)
        s.area([f(a, ends[0]), f(b, ends[0]), f(b, ends[1]), f(a, ends[1])], "way")
    x1, x2, y1, y2 = groundfloor.LOBBY
    s.area([f(x1, y1), f(x2, y1), f(x2, y2), f(14.7, y2), f(14.7, 11), f(9.6, 11), f(9.6, y2), f(x1, y2)], "lobby")
    a, b = groundfloor.FOURTH
    s.area([f(23.3, a), f(24, a), f(24, b), f(23.3, b)], "way")
    if not detail:
        for n in "ABC":
            s.area(OUT[n], "older")
        for n in "DE":
            s.area(OUT[n], "tower")
        s.area([g(*p) for p in ((466.5, 186), (530.5, 186), (532.8, 207), (473.7, 207))], "way")
        s.area([g(*p) for p in ((578.3, 184.5), (611.8, 184.5), (611.8, 231), (600, 231), (600, 252), (578.3, 252))], "hedge")  # The garden: hedges round a lawn.
        for piece in around.LAWN:
            s.area([g(*p) for p in piece], "lawn")
        for piece in around.COURT:
            s.area([g(*p) for p in piece], "court")
        s.area(around.basement(), "ramp")
        s.area([g(*p) for p in ((556.8, 186), (560.2, 186), (560.2, 262), (556.8, 262))], "hedge")  # In one line with Block E's end.
        for p in pillars(OUT["C"]):  # Block C stands on open parking on every side.
            s.dot(p, 0.42, "pillar")
        s.area(WASTE, "service")
        s.words(middle(WASTE), "Waste house", "small halo", 0, 40)
        s.area(E_RAMP, "ramp")
        for bed in E_PLANTERS:
            s.area(bed, "hedge")
        for line in BACK_DRIVE:
            s.line(line, "wall")
            s.area(beside(line, (-80, 20), 0.2, 1.0), "hedge")
        s.area(TEMPLE, "temple")
        s.line(roads.DRIVE_WALL, "wall")
        for line in walls.LINES.values():
            s.line(line, "wall")
        for line in (around.COURT_WALL, around.PASSAGE_WALL, around.NOOK_WALL):
            s.line([g(*p) for p in line], "wall")
    else:
        s.line(walls.LINES["north"][4:], "wall")
        s.line(OUT["E"] + OUT["E"][:1], "ghost")
    s.line(CLUB_WALL, "wall")
    s.line(SOUTH_WALL, "wall")
    for line in BREAKERS:
        if not detail or max(abs(v) for p in line for v in p) < 35:
            s.line(line, "breaker")
            s.line(line, "breaker gold")
    trees = [(-2.6 + i * 2.9, lane.edge(-2.6 + i * 2.9) + 0.9) for i in range(-2, 12)] + [(-5.5 + i * 3.0, -18.2) for i in range(12)]
    if not detail:
        trees += [(-12.5 + i * 0.8, 28 + i * 3.6) for i in range(6)] + [(-1 + i * 5, 22 + (i % 2) * 4) for i in range(7)] + [(1 + i * 5, 32 + (i % 2) * 3) for i in range(6)] + [(39 + i * 5, 14.5 + (i % 2) * 2) for i in range(5)]
    for p in trees:
        s.dot(p, 1.25, "tree")


STYLE = """
@font-face{font-family:Barlow;font-weight:500;src:url(FONTS/barlow/files/barlow-latin-500-normal.woff2)}
@font-face{font-family:Barlow;font-weight:700;src:url(FONTS/barlow/files/barlow-latin-700-normal.woff2)}
@font-face{font-family:Condensed;font-weight:600;src:url(FONTS/barlow-condensed/files/barlow-condensed-latin-600-normal.woff2)}
*{box-sizing:border-box;margin:0}body{width:WIDEpx;height:TALLpx;background:#f4efe4;color:#22303c;font:500 20px Barlow;position:relative;overflow:hidden}
svg{position:absolute;left:0;top:0}h1{font:600 58px/1 Condensed;letter-spacing:.01em}h2{font:600 34px/1.1 Condensed}p{line-height:1.4}
text{font:500 20px Barlow;fill:#22303c;text-anchor:middle}.small{font-size:17px}.place{font-weight:700;font-size:20px}
.halo{paint-order:stroke;stroke:#f4efe4;stroke-width:6px;stroke-linejoin:round}
.block{font:600 30px Condensed;fill:#fff}.way-name{font-size:17px;fill:#fff}.gate{font-weight:700;font-size:19px;fill:#fff}
.line{fill:none;stroke-linejoin:round;stroke-linecap:round}
.road{stroke:#b9b6ad}.street{stroke:#cdc9bf}.paved-line{stroke:#d9d3c5}.paved{fill:#d9d3c5}.bank{fill:#c9bda6}.water{fill:#8fbfd0}
.bays{fill:#cf9a7d}.mark{stroke:#f4efe4;stroke-width:1.5}.play{fill:#e3b768}.service{fill:#a39c90}.garden{fill:#c5cf9f}.lawn{fill:#9dbb77}.hedge{fill:#6f9455}.pillar{fill:#f4efe4}
.deck{fill:#e9e0cd}.pool{fill:#4aa7c4}.club{fill:#a8532f}.ramp{fill:#8b8f92}.tower{fill:#20384d}.way{fill:#5d7488}.lobby{fill:#e8c27a}.older{fill:#7d7466}
.temple{fill:#d9772b}.court{fill:#b9bdc0}.wall{stroke:#6b5745;stroke-width:3.5}.tree{fill:#6f9455}.breaker{stroke:#22242a;stroke-width:9;stroke-linecap:butt}.breaker.gold{stroke:#f0b71c;stroke-width:6;stroke-dasharray:7 7}.ghost{stroke:#20384d;stroke-width:2;stroke-dasharray:7 6}
.arrow{fill:#a8532f}.rule{fill:#22303c}.rule.pale{fill:#c9c2b2}.pin{fill:#a8532f}
.size{fill:none;stroke-width:2.4}.reach{fill:none;stroke:#7c8790;stroke-width:1}.size.map{stroke:#0b6b4f}.size.photo{stroke:#b3431c}.size.guess{stroke:#7a3fa0}.size.told{stroke:#1f5fa8}
.tag{stroke:#fff;stroke-width:1.5}.tag.map{fill:#0b6b4f}.tag.photo{fill:#b3431c}.tag.guess{fill:#7a3fa0}.tag.told{fill:#1f5fa8}.tagno{fill:#fff;opacity:.75;font-size:15px;font-weight:500}.tagm{fill:#fff;font-weight:700;font-size:18px}
.key{position:absolute;display:grid;gap:9px}.key div{display:flex;gap:12px;align-items:center}.key i{width:30px;height:18px;flex:none}
table{border-collapse:collapse;font-size:18px;line-height:1.25}td{padding:5px 8px;border-bottom:1px solid #d5ccba;vertical-align:top}td:first-child{font-weight:700;color:#fff;text-align:center;width:36px}td:last-child{text-align:right;font-weight:700;white-space:nowrap;font-variant-numeric:tabular-nums}
tr.map td:first-child{background:#0b6b4f}tr.photo td:first-child{background:#b3431c}tr.guess td:first-child{background:#7a3fa0}tr.told td:first-child{background:#1f5fa8}
"""
KEY = '<div class="key" style="{}"><div><i style="background:#1f5fa8"></i>Given by you</div><div><i style="background:#0b6b4f"></i>From your plans or the satellite picture</div><div><i style="background:#b3431c"></i>Estimated from your photos and videos</div><div><i style="background:#7a3fa0"></i>My guess, no picture shows it</div></div>'


def page(name, title, sheet, extra, wide=None, tall=None):
    wide, tall = wide or sheet.wide, tall or sheet.tall
    style = STYLE.replace("FONTS", fonts).replace("WIDE", str(wide)).replace("TALL", str(tall))
    with open(os.path.join(sys.argv[1], name + ".html"), "w", encoding="utf8") as file:
        file.write(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title><style>{style}</style><body>{sheet.svg()}{extra}</body></html>')
    print(name, wide, tall)


def table(sheet, left, top, wide, start=0, end=None):
    rows = "".join(f'<tr class="{how}"><td>{n}</td><td>{what}</td><td>{m:.1f} m</td></tr>' for n, what, m, how in sheet.rows[start:end])
    return f'<table style="position:absolute;left:{left}px;top:{top}px;width:{wide}px">{rows}</table>'


def plan(x, y):
    """The way round the old printed plan has it, so the two can be laid side by side."""
    return x * gate3.COS + y * gate3.SIN, x * gate3.SIN - y * gate3.COS


def middle(points):
    return sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)


def gates(s):
    for n, p in GATES.items():
        s.dot(p, 19 / s.scale, "pin")
        s.words(p, n, "gate", 0, 7)


os.makedirs(sys.argv[1], exist_ok=True)
SPOTS = {"A": (-76, -55), "B": (-68, -18), "C": (-86, 18), "D": g(825, 215), "E": gate3.places(-32, 32)[1]}

# ---------------------------------------------------------------- the site map
s = Sheet(2140, 1900, 10.2, plan, (-131, -118))
base(s)
for n, p in SPOTS.items():
    s.words(p, "Block " + n, "block", 0, 10)
s.words(f(-9, 0), "Block F", "block", 0, 0, 50)
s.words(middle(CLUB), "Club\nhouse", "block", 0, -6)
gates(s)
for p, text, dx, dy in (((-112, -5), "Lake", 0, 0), (middle(POOL), "Pool", 0, 7), (middle(PLAY), "Play and\nsitting area", 0, -4),
                        (middle(PLANT), "Water plant", -40, 50), (middle(LAWN), "Lawn", 0, 4), (middle(TEMPLE), "Temple", 0, 7),
                        (GATES["3"], "Gate 3, main entrance", 0, -32), (GATES["2"], "Gate 2", -62, 7), (GATES["1"], "Gate 1", 66, 7), ((46, -15.5), "Garden plot", 0, 0),
                        ((g(515, 66)), "Drive to Gate 2", 0, 0), (middle(around.basement()), "Down to\nthe basement", -58, -6), (g(593, 214), "Garden", 0, 6),
                        ((-12, 11), "North lane", 0, 0), ((0, -13.5), "South drive", 0, 0)):
    s.words(p, text, "place halo", dx, dy)
for x, text in ((-16.75, "Driveway 1"), (-2.3, "Driveway 2")):
    s.words(f(x, 0), text, "way-name", 6, 5, -44)
s.words((-73, -100), "Pragati Path", "place", 0, 0, 83)
s.north(2010, 1180, 77)
s.ruler(330, 1845, 32)
key = "".join(f'<div><i style="background:{c}"></i>{t}</div>' for c, t in (("#20384d", "Blocks D, E and F"), ("#5d7488", "Driveways under Block F"), ("#e8c27a", "Block F lobby"), ("#a8532f", "Club house"), ("#7d7466", "Blocks A, B and C (dots: C's parking pillars)"),
                                                                       ("#cf9a7d", "Red brick parking"), ("#8b8f92", "Ramps"), ("#6f9455", "Hedges and planters"), ("#6b5745;height:4px", "Boundary wall"), ("repeating-linear-gradient(90deg,#f0b71c 0 6px,#22242a 6px 12px);height:8px", "Speed breaker")))
page("site-map", "Site map", s, f'''<div style="position:absolute;left:330px;top:1330px;width:640px"><h1>Gauri Savitri Heritage</h1><h2 style="margin-top:10px">Site map, revised 29 December 2026</h2>
<p style="margin-top:16px">Changed today: Blocks A to E are turned to where the satellite picture shows them, Block E stands further from Block C, and Block D further from Block E. Block F has the size of its own floor plan, 22 m deep. The gaps then match your photos and sizes.</p>
<p style="margin-top:14px;font-size:16px">Traced from the old plan, satellite picture and photos; not a survey. Roads and lake: map data © OpenStreetMap contributors.</p></div>
<div class="key" style="left:330px;top:1680px;font-size:18px;grid-template-columns:auto auto;column-gap:36px">{key}</div>''')

# ---------------------------------------------------------------- sizes of the whole site
s = Sheet(2140, 1900, 10.2, plan, (-131, -118))
base(s)
for n, p in SPOTS.items():
    s.words(p, n, "block", 0, 10)
s.words(f(-9.5, 0), "F", "block", 0, 10)
s.words(middle(CLUB), "Club", "block", 0, 8)
gates(s)
A, B, C, D, E = (OUT[n] for n in "ABCDE")
s.size("Block A, long side", A[0], A[1], "map", 26)
s.size("Block A, end", A[3], A[0], "map", 24)
s.size("Block B, lake side before the bend", B[0], B[1], "map", -30)
s.size("Block B, lake side after the bend", B[1], B[2], "map", -26)
s.size("Block C, side facing the back lane", C[0], C[1], "map", 26)
s.size("Block C, side facing Block B", C[5], C[0], "map", 24, t=0.7)
s.size("Block D, long side", D[0], D[1], "map", 24)
s.size("Block D, far end", D[1], D[2], "map", 26)
front, lane_side, flank = [g(*p) for p in around.E_FRONT], [g(*p) for p in around.E_LANE], [g(*p) for p in around.E_FLANK]
s.size("Block E, side facing Block F", *lane_side, "map", -24)
s.size("Block E, side facing Block D", *flank, "map", -26, t=0.42)
s.size("Block E, front facing Gate 3", *front, "map", 0, t=0.5)
s.size("Block C, end facing the waste house", C[4], C[5], "map", 24)
s.size("Drive behind Block C, from the hedge to its pillars", *nearest([beside(BACK_DRIVE[0], (-80, 20), 0.2, 1.0)[3], beside(BACK_DRIVE[0], (-80, 20), 0.2, 1.0)[2]], C), "photo", 0)
s.size("Ramp down to the basement, width", around.basement()[3], around.basement()[2], "map", 22)
s.size("Garden with its hedges, length", g(584.8, 184.5), g(584.8, 252), "photo", 0, t=0.6)
s.size("Garden with its hedges, width", g(581.8, 184.5), g(611.8, 184.5), "photo", 52)
s.size("Drive between Block C and the parking wall", *nearest([g(561.3, 186), g(561.3, 262)], C), "told", 0)
s.size("Between the waste house and Block E", *nearest([WASTE[0], WASTE[1]], E), "photo", 0)
s.size("Gate 3, opening", g(596, -4), g(634, -4), "photo", 0, 7.6)
s.size("Way in from Gate 3, from the hedge to Block C", *between([g(*p) for p in around.COURT_WALL], [blocka.C[1], blocka.C[2]], 0.95), "photo", 0)
s.size("Its speed breaker, less than half the way", *(g(*p) for p in around.BREAKERS[0]), "photo", -34)
s.size("Turn by the mirror, narrowest clear width", *nearest([g(*around.NOOK_WALL[0])], flank), "photo", 0, 4.7)
wall = [g(*p) for p in around.NOOK_WALL]
at = tuple(a + (b - a) * 0.7 for a, b in zip(*wall))
s.size("Between Blocks D and E, wall to wall by the speed breaker", *nearest([at], flank), "told", 0)
s.size("From Block D's corner to Block E", *nearest(D, flank), "photo", 0)
s.size("Drive beside Block B, clear between planter and pillars", *between(roads.DRIVE_WALL, B[0:3], 0.66), "told", 0)
s.size("Drive beside Block A at its narrow end, clear", *between(roads.DRIVE_WALL, A[0:2], 0.66), "photo", 0)
wall, house = between(list(walls.CARS), [E[4], E[3], E[2]])
long = math.dist(wall, house)
NOSES = 4.75  # Metres from the garden wall to the noses of the cars before it.
step = lambda d: tuple(a + (b - a) * d / long for a, b in zip(wall, house))
s.size("Garden wall to Block E", wall, house, "photo", -84)
s.size("From the parked row to Block E's planter, about three cars", step(NOSES), step(long - 0.9), "told", -26)
s.size("From Block E to Block F", *nearest(E, F), "map", 0)
s.size("From Block B to Block C", *nearest(B, C), "map", 0)
s.size("Block F, longest side", f(-24, -11), f(24, -11), "map", -60)
s.size("From Block F to the Club house", f(24, 3.4), nearest([f(24, 3.4)], CLUB)[1], "photo", 0, t=0.4)
s.north(2010, 1180, 77)
s.ruler(330, 1845, 32)
page("sizes-site", "Sizes: whole site", s, f'''<div style="position:absolute;left:330px;top:1290px;width:640px"><h1>Sizes: whole site</h1>
<p style="margin-top:14px">Metres, as built in the 3D model. Tell me the number of any line that is wrong and the real size, for example “14 is 4.5 m”.</p></div>{KEY.format("left:330px;top:1460px").split("<div><i style=\"background:#7a3fa0")[0]}</div>
<p style="position:absolute;left:330px;top:1580px;width:600px;font-size:18px"><b>Heights in the model:</b> A 22 m, B 25 m, C 25 m, D 25 m, E 36 m, F 44 m, Club house 16.5 m. Floors above the parking: A 5, B 6, C 6, D 6, E 10. Please check those counts.</p>
<p style="position:absolute;left:330px;top:1720px;width:640px;font-size:16px">Not a survey. Roads and lake: map data © OpenStreetMap contributors.</p>''' + table(s, 2170, 60, 520), 2750)

# ---------------------------------------------------------------- sizes round Block F and the Club house
s = Sheet(2200, 1240, 19.5, lambda x, y: (x, -y), (-39, -32.5))
base(s, True)
s.words(f(-9.5, 0), "Block F", "block", 0, 10)
s.words(middle(CLUB), "Club house", "block", 0, 10)
for p, text in ((middle(PLAY), "Play area"), (middle(PLANT), "Water\nplant"), (f(13.2, 2.8), "Lobby"), ((-33.5, 28), "Block E"), (middle(GARDEN), "Garden plot")):
    s.words(p, text, "place", 0, 6)
for i, (a, b) in enumerate(groundfloor.WAYS):
    s.size(f"Driveway {i + 1}, width", f(a, -8.4), f(b, -8.4), "photo", 0)
s.size("Front, from Block E's end to the step", f(-24, 11), f(STEP, 11), "photo", 24)
s.size("Step in the front, depth", f(STEP, 11), f(STEP, BACK), "photo", 20)
s.size("Front, from the step to the ramp", f(STEP, BACK), f(24, BACK), "photo", 24, t=0.78)
s.size("Block F, end facing Block E", f(-24, -11), f(-24, 11), "map", 30)
s.size("Block F, end facing the Club house", f(24, BACK), f(24, -11), "photo", -34, t=0.62)
s.size("Block F, side facing the south drive", f(-24, -11), f(24, -11), "map", -30, t=0.4)
s.size("Lobby, length", f(x1 := groundfloor.LOBBY[0], 0.6), f(groundfloor.LOBBY[1], 0.6), "photo", -14, t=0.75)
s.size("North lane with parking, from the foot of the ramp to the planting", f(-2, lane.RAMP_FOOT), (f(-2, 11)[0], lane.edge(f(-2, 11)[0])), "told", 0)
s.size("The same, where the front steps back", f(20.5, BACK), (f(20.5, BACK)[0], lane.edge(f(20.5, BACK)[0])), "photo", 0)
s.size("Red brick parking, length", (lane.FIRST, lane.edge(lane.FIRST)), (lane.LAST, lane.edge(lane.LAST)), "photo", 46)
s.size("Red brick parking, depth", (lane.LAST, lane.edge(lane.LAST)), (lane.LAST, lane.edge(lane.LAST) - lane.DEEP), "photo", 24)
s.size("South drive at Block E's end", f(-17, -11), (f(-17, -11)[0], -16.8), "map", 0)
s.size("South drive at the Club house end", (13.5, -6.2), (13.5, -17.5), "map", 0)
s.size("Basement ramp, width", f(24.6, 3), f(27.9, 3), "photo", 0)
s.size("Road between the ramp and the wall", f(27.9, -8), (34.9, f(27.9, -8)[1]), "photo", 0)
s.size("From Block F to the Club house", f(24, 3.4), nearest([f(24, 3.4)], CLUB)[1], "photo", 0, t=0.42)
s.size("Club house, length", CLUB[0], CLUB[1], "map", 34)
s.size("Club house, front", CLUB[0], CLUB[3], "map", 0, t=0.75)
s.size("Lawn, longest depth", LAWN[2], clubhouse.ground(clubhouse.FRONT, -3.6), "photo", 0, t=0.45)
s.size("Pool, length", POOL[1], POOL[2], "guess", 24)
s.size("Pool, width", POOL[3], POOL[2], "guess", -22)
s.size("Play area, length", PLAY[3], PLAY[2], "photo", -26)
s.size("Play area, width", PLAY[0], PLAY[3], "photo", -22)
s.size("Water plant, length", PLANT[0], PLANT[1], "photo", -26)
s.size("Yellow cover, width", f(23.65, groundfloor.FOURTH[0]), f(23.65, groundfloor.FOURTH[1]), "photo", -34)
s.size("North lane, clear between the ramp and the parked cars", f(7, lane.RAMP_FOOT), (f(7, 11)[0], lane.edge(f(7, 11)[0]) - lane.CAR), "told", 0)
s.north(2110, 90, 20)
s.ruler(900, 1180, 20)
half = 14
page("sizes-block-f", "Sizes: Block F and Club house", s, f'''<div style="position:absolute;left:70px;top:1290px;width:700px"><h1>Sizes: Block F and Club house</h1>
<p style="margin-top:14px">Metres, as built in the 3D model. Tell me the number of any line that is wrong and the real size, for example “5 is 4 m”.</p></div>{KEY.format("left:70px;top:1450px")}
<p style="position:absolute;left:70px;top:1605px;width:560px;font-size:16px">Not a survey. Drawn along Block F, so it is turned compared with the site map.</p>''' + table(s, 860, 1290, 610, 0, half) + table(s, 1520, 1290, 610, half), 2200, 1810)

# ---------------------------------------------------------------- the small maps on the website
short = lambda points: [[round(x, 1), round(y, 1)] for x, y in points]
json.dump({"site": short(SITE), "temple": short(TEMPLE), "ramp": short(around.basement()), "pool": short(POOL), "gates": {n: short([GATES[n]])[0] for n in "23"}},
          open(os.path.join(here, "..", "src", "lib", "grounds.json"), "w", encoding="utf8", newline="\n"))
