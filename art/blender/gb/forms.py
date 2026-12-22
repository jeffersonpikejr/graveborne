"""Forms shared by every figure: plates, hands, cloth, straps and shields as 3D Builds shapes (gb/pd.py).

Each function returns a list of shapes in metres, for Sculpt.add(). Most are drawn in a limb's own frame, where local Z
runs along the limb and local -Y is its front, and then seated on the figure with seat():

    steel.add(PD.group(FM.ring(0.0, 0.09, 0.09, 0.05), **FM.seat(elbow, wrist - elbow)))
"""
import math
import random

from mathutils import Vector

from . import armor as A
from . import pd as PD

TAU = 2.0 * math.pi


def seat(origin, direction, back=(0.0, 1.0, 0.0)):
    """The at/turn options that lay a group's local Z along `direction` from `origin`, its -Y toward the front."""
    e = A.frame(direction, back).to_euler('XYZ')
    return dict(at=tuple(origin), turn=tuple(math.degrees(a) for a in e))


def upright(origin, yaw):
    """A group standing upright at `origin`, turned `yaw` degrees about Z (0: its -Y faces the camera)."""
    return dict(at=tuple(origin), turn=(0.0, 0.0, yaw))


# ------------------------------------------------------------------------------------------------ plates and bands
def ring(z, rx, ry, height, thick=0.012, a0=None, a1=None, n=20, wave=None, **kw):
    """A band round the local Z axis: `height` tall, `thick` through. a0..a1: an arc only (degrees, -90 is the front).
    wave(angle): how far that place rides up (m)."""
    if a0 is None:
        ang = [360.0 * k / n for k in range(n)] + [0.0]
    else:
        ang = [a0 + (a1 - a0) * k / (n - 1) for k in range(n)]
    pts = []
    for a in ang:
        r = math.radians(a)
        pts.append((rx * math.cos(r), ry * math.sin(r), z + (wave(a) if wave else 0.0)))
    return PD.limb(pts, (thick, thick, height), **kw)


def tube(sections, cap=0.02, **kw):
    """A body up the local Z through oval sections (z, half-width, half-depth, and maybe its y offset)."""
    return PD.limb([(0.0, s[3] if len(s) > 3 else 0.0, s[0]) for s in sections],
                   [(2 * s[1], 2 * s[2], cap) for s in sections], **kw)


def lames(z0, z1, n, rx0, rx1, ratio=1.0, over=1.35, thick=0.012, a0=None, a1=None, flare=0.004, **kw):
    """n overlapping plates between two heights, each standing a little proud of the next: the lit lip and the dark gap
    that say articulated steel."""
    out = []
    h = abs(z1 - z0) / n
    for k in range(n):
        t = (k + 0.5) / n
        r = rx0 + (rx1 - rx0) * t
        z = z0 + (z1 - z0) * t
        out.append(PD.group([ring(z, r, r * ratio, h * over, thick, a0, a1),
                             ring(z - math.copysign(h * 0.52, z0 - z1) * -1.0, r + flare, (r + flare) * ratio, 0.007, 0.011, a0, a1)],
                            blend=0.002, **kw))
    return out


def rivets(points, d=0.012, **kw):
    """One ball at each point."""
    return f'ball([{", ".join(PD._pt(p) for p in points)}], d: {PD._size(d)}{PD._opts(kw)})'


def arc_points(z, rx, ry, a0, a1, n):
    return [(rx * math.cos(math.radians(a0 + (a1 - a0) * k / max(n - 1, 1))),
             ry * math.sin(math.radians(a0 + (a1 - a0) * k / max(n - 1, 1))), z) for k in range(n)]


def dents(places, by=-0.003, rough=0.02, blend=0.02):
    """Knocks in a plate: (centre, size) pairs."""
    return [PD.raise_(PD.ball(c, d), by=by, rough=rough, blend=blend) for c, d in places]


# ------------------------------------------------------------------------------------------------ hands
def hand_frame(wrist, forearm, grip, palm):
    """The turn that puts local Z along the forearm, local X along what the hand holds, and the palm toward -Y."""
    z = Vector(forearm).normalized()
    p = Vector(palm)
    y = -(p - z * p.dot(z)).normalized()
    from mathutils import Matrix
    M = Matrix((y.cross(z), y, z)).transposed()
    return dict(at=tuple(wrist), turn=tuple(math.degrees(a) for a in M.to_euler('XYZ')))


def fist(size=1.0, thumb=1.0, d=0.024):
    """A closed hand in hand_frame's axes: the wrist at the origin, the palm toward -Y, a gap 30 mm wide through the
    fingers along X for what it holds. thumb: which end of X the thumb is on (+1, -1)."""
    s = size
    out = [PD.ball((0.0, 0.006 * s, 0.045 * s), (0.092 * s, 0.05 * s, 0.1 * s)),
           PD.limb([(0, 0, -0.02 * s), (0, 0.002 * s, 0.03 * s)], (0.062 * s, 0.05 * s, 0.03 * s))]
    for k in range(4):
        x = (-0.0325 + 0.0215 * k) * s * thumb
        L = (1.0, 1.06, 1.02, 0.9)[3 - k]
        out.append(PD.limb([(x, 0.012 * s, 0.078 * s), (x, -0.012 * s, 0.108 * s * L), (x, -0.044 * s, 0.098 * s * L),
                            (x, -0.052 * s, 0.066 * s)], [d * s, d * 0.96 * s, d * 0.9 * s, d * 0.8 * s], blend=0.002))
        out.append(PD.ball((x, 0.014 * s, 0.084 * s), 0.027 * s, blend=0.004))
    out.append(PD.limb([(0.036 * s * thumb, 0.0, 0.022 * s), (0.054 * s * thumb, -0.024 * s, 0.05 * s),
                        (0.03 * s * thumb, -0.056 * s, 0.082 * s)], [0.032 * s, 0.027 * s, 0.021 * s], blend=0.004))
    return out


def gauntlet(size=1.0, thumb=1.0):
    """The same fist in plate: a flared cuff, a back-of-hand plate, a gadlinged knuckle bar, lames on every finger."""
    s = size
    out = fist(size, thumb, d=0.026)
    out += [tube([(-0.115 * s, 0.066 * s, 0.06 * s), (-0.07 * s, 0.054 * s, 0.05 * s), (-0.01 * s, 0.045 * s, 0.038 * s)], 0.016),
            ring(-0.117 * s, 0.067 * s, 0.061 * s, 0.012, 0.012, blend=0.002),
            ring(-0.028 * s, 0.049 * s, 0.043 * s, 0.014, 0.01, blend=0.002),
            PD.ball((0.0, 0.026 * s, 0.045 * s), (0.094 * s, 0.026 * s, 0.078 * s), blend=0.002),
            PD.limb([(-0.044 * s, 0.024 * s, 0.084 * s), (0.0, 0.03 * s, 0.09 * s), (0.044 * s, 0.024 * s, 0.084 * s)], 0.021 * s,
                    blend=0.002)]
    for k in range(4):
        x = (-0.0325 + 0.0215 * k) * s * thumb
        for y, z in ((-0.004, 0.106), (-0.024, 0.113)):
            out.append(PD.ball((x, y * s, z * s), (0.025 * s, 0.017 * s, 0.013 * s), blend=0.0015))
    return out


def open_hand(size=1.0, thumb=1.0):
    """An open hand in hand_frame's axes, the palm toward -Y, the fingers spread and a little curled."""
    s = size
    out = [PD.ball((0.0, 0.004 * s, 0.05 * s), (0.086 * s, 0.032 * s, 0.1 * s)),
           PD.limb([(0, 0, -0.02 * s), (0, 0.0, 0.025 * s)], (0.056 * s, 0.042 * s, 0.03 * s))]
    for k, (x, L, sp) in enumerate(((-0.033, 0.066, -0.2), (-0.011, 0.079, -0.06), (0.011, 0.083, 0.06), (0.032, 0.074, 0.2))):
        x, sp = x * thumb, sp * thumb
        b = Vector((x, 0.004, 0.09))
        out.append(PD.limb([b * s, (b + Vector((sp * L * 0.5, -0.004, L * 0.5))) * s,
                            (b + Vector((sp * L, -0.02, L * 0.94))) * s], [0.022 * s, 0.019 * s, 0.015 * s], blend=0.003))
    out.append(PD.limb([(0.03 * s * thumb, 0, 0.02 * s), (0.058 * s * thumb, -0.012 * s, 0.052 * s),
                        (0.068 * s * thumb, -0.024 * s, 0.088 * s)], [0.032 * s, 0.024 * s, 0.017 * s], blend=0.005))
    return out


# ------------------------------------------------------------------------------------------------ cloth
def cloth(width, length, folds=4, depth=0.016, thick=0.011, tatter=0.25, bulge=0.03, flare=1.12, seed=0, rips=1,
          lean=0.0, arc=0.0, **kw):
    """A hanging panel, in a frame whose -Y is outward and whose top edge is centred on the origin: columns of heavy
    cloth melted side by side, every other one standing out as a fold, each hanging to its own torn length.
    bulge: how far the body under it pushes it out; lean: the hem's drift along X; arc: how far its sides curve back."""
    rnd = random.Random(seed)
    n = folds * 4 + 1               # four columns to a fold: its crest, its hollow and the two slopes between them
    w = width / n
    out = []
    ph = rnd.uniform(0, TAU)
    long_ = [rnd.random() for _ in range(folds + 2)]
    for k in range(n):
        u = (k - (n - 1) / 2.0) / ((n - 1) / 2.0)
        f = math.cos(math.pi * k / 2.0) if k % 2 == 0 else 0.0
        a, b = divmod(k / 4.0, 1.0)
        rag = long_[int(a)] * (1 - b) + long_[int(a) + 1] * b      # the hem's sweep, then each thread's own tear
        L = length * (1.0 - tatter * (0.6 * rag + 0.4 * rnd.random() ** 1.5)) * (1.0 - 0.05 * u * u)
        if rnd.random() < 0.14 and tatter > 0.1:
            L *= 0.84
        pts, ds = [], []
        for j in range(6):
            v = j / 5.0
            x = u * (width / 2 - w / 2) * (1.0 + (flare - 1.0) * v) + lean * v * v + 0.006 * math.sin(ph + v * 3.0 + u * 2.0)
            y = arc * u * u - bulge * math.sin(math.pi * min(v, 0.62) / 1.24) - f * depth * (0.25 + 0.75 * v) \
                - 0.008 * math.sin(ph * 2 + v * 5.0 + u * 2.6)
            pts.append((x, y, -L * v))
            ww = w * 2.1 * (1.0 + (flare - 1.0) * v)
            ds.append((ww * (1.0 if v < 0.95 else 0.7), thick * (1.0 if v < 0.95 else 0.8) + depth * 0.45 * (f == 0.0), thick * 1.4))
        out.append(PD.limb(pts, ds, blend=max(depth * 0.4, 0.004)))
    for r in range(rips):
        x = rnd.uniform(-0.36, 0.36) * width
        h = length * rnd.uniform(0.25, 0.45)
        out.append(PD.cut(PD.limb([(x, 0, -length * 1.05), (x + rnd.uniform(-0.02, 0.02), 0, -length + h)],
                                  [(0.03, 0.3, 0.03), (0.004, 0.3, 0.004)]), blend=0.002))
    return PD.group(out, **kw)


def wrap(center, rx, ry, d, turns=2, rise=0.03, lumpy=0.12, seed=0, n=14, **kw):
    """Wool wound round a neck: loose turns of a lumpy roll climbing round `center`, each with its creases."""
    rnd = random.Random(seed)
    cx, cy, cz = center
    out = []
    for t in range(turns):
        g = 1.0 - 0.13 * t
        ph = rnd.uniform(0, TAU)
        pts, ds = [], []
        for k in range(n):
            a = TAU * k / n + ph
            j = 1.0 + lumpy * 0.5 * math.sin(a * 3 + ph)
            z = cz + rise * t + 0.007 * math.sin(a * 2 + ph) + 0.004 * math.sin(a * 5)
            pts.append((cx + rx * g * j * math.cos(a), cy + ry * g * j * math.sin(a), z))
            q = d * (1.0 + lumpy * math.sin(a * 4 + ph * 2) + lumpy * rnd.uniform(-0.5, 0.5))
            ds.append((q, q, q * 1.15))
        out.append(PD.limb(pts + [pts[0]], ds + [ds[0]], blend=0.003))
        for off in (-0.22, 0.2):       # the creases in the roll
            crease = [(x * 1.0 + (x - cx) * 0.02, y + (y - cy) * 0.02, z + off * d) for x, y, z in pts]
            out.append(PD.raise_(PD.limb([(cx + (x - cx) * (1 + d / rx * 0.42), cy + (y - cy) * (1 + d / ry * 0.42), z)
                                          for x, y, z in crease] + [(cx + (crease[0][0] - cx) * (1 + d / rx * 0.42),
                                                                     cy + (crease[0][1] - cy) * (1 + d / ry * 0.42), crease[0][2])],
                                         0.006), by=-0.0035, blend=0.005))
    return out


# ------------------------------------------------------------------------------------------------ straps
def strap(points, w=0.045, t=0.011, on=None, **kw):
    """A strap through points lying on a surface: flat against the front (`on` 'xz'), or a level belt ('xy')."""
    size = {'xz': (w * 0.72, t, w * 0.72), 'xy': (t, t, w), None: (w * 0.72, t, w * 0.72)}[on]
    return PD.limb(points, size, **kw)


def pouch(at, yaw, w=0.09, h=0.1, d=0.05, **kw):
    """A belt pouch: a swollen leather box, its flap folded over the front and buttoned."""
    a, b = w / 2, h / 2
    return PD.group([PD.slab([(-a * 0.92, -b), (a * 0.92, -b), (a, b), (-a, b)], d, on='xz', corner=0.014, round=d * 0.7),
                     PD.slab([(-a * 1.05, b * 0.1), (0.0, -b * 0.25), (a * 1.05, b * 0.1), (a * 1.05, b * 1.12), (-a * 1.05, b * 1.12)],
                             d * 1.22, on='xz', corner=0.01, round=d * 0.5, blend=0.0015),
                     PD.ball((0.0, -d * 0.64, -b * 0.02), 0.014, blend=0.001)], **upright(at, yaw), **kw)


# ------------------------------------------------------------------------------------------------ shields
def heater(w, h, curve=0.9, planks=9, thick=0.024, seed=0, gaps=0.0022):
    """A great heater shield's boards, in its own frame (face -Y, centred, point down), bent round X: each plank its
    own height at the ragged top, a dark seam between them. Returns shapes for the face."""
    rnd = random.Random(seed)
    out = []
    pw = w / planks
    zs = [h * 0.5 - h * k / 40.0 for k in range(41)]
    for i in range(planks):
        x = -w / 2 + pw * (i + 0.5)
        low = min(z for k, z in enumerate(zs) if A._heater_half(k / 40.0, w) >= abs(x) - pw * 0.15)
        top = h * 0.5 - 0.02 * h * (abs(x) / (w / 2)) ** 2 - rnd.uniform(0, 0.006)
        y = curve * x * x + rnd.uniform(-0.0012, 0.0012)
        yaw = math.degrees(math.atan(2 * curve * x))
        out.append(PD.group([PD.slab([(-pw / 2, low - 0.02), (pw / 2, low - 0.02), (pw / 2, top), (-pw / 2, top)], thick, on='xz',
                                     corner=0.004, round=0.006)], at=(x, y, 0.0), turn=(0.0, 0.0, yaw), blend=gaps * 0.4))
    edge = [(-x, z) for x, _, z in heater_outline(w, h, curve, 0.0)][:-1]       # sawn to the heater's outline
    out.append(PD.keep(PD.slab(edge, 0.6, on='xz'), blend=0.002))
    return out


def heater_outline(w, h, curve=0.9, inset=0.012, n=22):
    """The shield's edge as a closed loop of points on its curved face."""
    left = []
    for k in range(n):
        s = 0.01 + 0.982 * k / (n - 1)
        x = max(0.003, A._heater_half(s, w) - inset)
        left.append((-x, curve * x * x, h * 0.5 - s * h))
    right = [(-x, y, z) for x, y, z in reversed(left)]
    top = [(x0, curve * x0 * x0, h * 0.5 + 0.004) for x0 in [left[0][0] * -1 * (1 - 2 * k / 7.0) for k in range(1, 7)]]
    return left + right[1:] + top + [left[0]]
