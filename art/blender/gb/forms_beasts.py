"""Beasts in 3D Builds: flesh that can be asked where its own skin is, matted fur laid along it, and the Blight-hound.

  Flesh      a list of balls and limbs that writes itself as 3D Builds shapes and, beside that, answers where its
             surface lies (a distance field in numpy): ribs, veins, tufts and spines are seated on it by that answer
  pelt()     matted fur: hundreds of tapering tufts rooted in the hide, running with the coat, their tips lifting off it
  hound()    the Blight-hound, from gb/beast.py's Quad (its joints, its head's frame): a dog the Blight got up again,
             the anatomy sculpted: shoulder blades, slatted ribs, tucked loin, hip bones, tendons, toes and claws, a
             skull-tight snarling head; the mount of the Hound-Rider is the same animal, unspined and unopened

Figure space, metres. Nothing here is or becomes a weapon.
"""
import math

import numpy as np
from mathutils import Euler, Matrix, Vector

from . import beast as BE
from . import face as F
from . import forms as FM
from . import grit as G
from . import kit as K
from . import mat as M
from . import pd as PD


def _v(*a):
    return np.array(a, np.float32)


def unit(v):
    v = np.asarray(v, np.float32)
    return v / max(float(np.linalg.norm(v)), 1e-9)


def _curve(points, sizes, step=10):
    """A smooth curve through points (Catmull-Rom) with its sizes: samples (N, 3), (N, 3)."""
    P = np.asarray(points, np.float32)
    D = np.asarray([(d, d, d) if not hasattr(d, '__len__') else d for d in sizes], np.float32)
    if len(P) == 1:
        return P, D
    Q = np.vstack((2 * P[0] - P[1], P, 2 * P[-1] - P[-2]))
    out, od = [], []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        for k in range(step):
            t = k / step
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            od.append(D[i] * (1 - t) + D[i + 1] * t)
    return np.array(out + [P[-1]], np.float32), np.array(od + [D[-1]], np.float32)


class Flesh:
    """Balls and limbs melted together: shapes() for a Sculpt, sdf() and snap() for whatever is laid on them."""

    def __init__(self, blend=0.02):
        self.blend, self.items = blend, []

    def ball(self, at, d, turn=None, blend=None):
        d = (d, d, d) if not hasattr(d, '__len__') else tuple(d)
        self.items.append(('ball', tuple(at), d, turn, self.blend if blend is None else blend))
        return self

    def limb(self, points, d, blend=None):
        pts = [tuple(float(c) for c in p) for p in points]
        if not hasattr(d, '__len__'):
            d = [d] * len(pts)
        elif len(d) == 3 and len(pts) != 3 and not hasattr(d[0], '__len__'):
            d = [tuple(d)] * len(pts)
        self.items.append(('limb', pts, list(d), None, self.blend if blend is None else blend))
        return self

    def shapes(self, grow=0.0):
        def g(d):
            return tuple(max(c + 2 * grow, 0.004) for c in d) if hasattr(d, '__len__') else max(d + 2 * grow, 0.004)
        out = []
        for kind, p, d, turn, bl in self.items:
            if kind == 'ball':
                out.append(PD.ball(p, g(d), turn=turn, blend=bl))
            else:
                out.append(PD.limb(p, [g(x) for x in d], blend=bl))
        return out

    def _prims(self):
        if not hasattr(self, '_pr') or self._pr[0] != len(self.items):
            pr = []
            for kind, p, d, turn, bl in self.items:
                if kind == 'ball':
                    R = None if turn is None else np.array(Euler([math.radians(a) for a in turn], 'XYZ').to_matrix(), np.float32)
                    pr.append((np.array([p], np.float32), np.array([d], np.float32) / 2, R, bl))
                else:
                    c, s = _curve(p, d)
                    pr.append((c, s / 2, None, bl))
            self._pr = (len(self.items), pr)
        return self._pr[1]

    def sdf(self, P):
        P = np.asarray(P, np.float32)
        out = None
        for C, R, M_, bl in self._prims():
            q = P[:, None, :] - C[None]
            if M_ is not None:
                q = q @ M_
            u = q / R[None]
            k0 = np.sqrt((u * u).sum(-1))
            k1 = np.sqrt(((u / R[None]) ** 2).sum(-1))
            d = (k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)).min(1)
            if out is None:
                out = d
            else:
                h = np.clip(bl - np.abs(out - d), 0.0, None) / max(bl, 1e-6)
                out = np.minimum(out, d) - h * h * bl * 0.25
        return out

    def grad(self, P, e=0.003):
        g = np.stack([self.sdf(P + np.eye(3, dtype=np.float32)[k] * e) - self.sdf(P - np.eye(3, dtype=np.float32)[k] * e)
                      for k in range(3)], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def snap(self, P, lift=0.0, steps=7):
        """Points moved to the nearest skin, `lift` over it; and the skin's outward normals there."""
        P = np.array(P, np.float32).reshape(-1, 3)
        for _ in range(steps):
            P = P - np.clip(self.sdf(P), -0.05, 0.05)[:, None] * self.grad(P) * 0.9
        N = self.grad(P)
        return P + N * lift, N

    def on(self, p, lift=0.0):
        q, n = self.snap([p], lift)
        return q[0], n[0]

    def cast(self, o, direction, reach=0.6):
        """The outermost skin met along a ray from o (inside) outward."""
        u = unit(direction)
        t = np.arange(reach, 0.0, -0.002, dtype=np.float32)
        hit = np.nonzero(self.sdf(np.asarray(o, np.float32) + t[:, None] * u) < 0.0)[0]
        return np.asarray(o, np.float32) + u * (float(t[hit[0]]) if len(hit) else 0.0)

    def path(self, points, lift=0.0):
        return [tuple(p) for p in self.snap(points, lift)[0]]


# ------------------------------------------------------------------------------------------------ fur
def pelt(flesh, box, region, flow, seed=0, spacing=0.024, length=(0.06, 0.1), width=(0.02, 0.028), lift=(0.008, 0.02),
         n=26000, most=700, sag=0.25, under=True, part=(1.0, 1.9)):
    """Matted fur on a Flesh: tufts at least `spacing` apart over the box where region(P, N) (0..1, a chance) allows.
    flow(P, N): which way the coat runs. Each tuft is a tapering limb: rooted under the skin, swelling, its tip lifted,
    with a finer strand parting from it. Where the chance is low the tufts are short and stand apart, with no undercoat:
    a patch frays out into bare hide. Returns the shapes, in two lists (the coat, and one tuft in four for a paler
    guard hair)."""
    rnd = np.random.default_rng(seed)
    lo, hi = _v(*box[0]), _v(*box[1])
    P = rnd.uniform(0, 1, (n, 3)).astype(np.float32) * (hi - lo) + lo
    P = P[np.abs(flesh.sdf(P)) < 0.02]
    P, N = flesh.snap(P, steps=5)
    W_ = region(P, N)
    ok = W_ > rnd.uniform(0, 1, len(P))
    P, N, W_ = P[ok], N[ok], W_[ok]
    keep, cells = [], {}
    for i, p in enumerate(P):
        c = tuple((p / spacing).astype(int))
        near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for j in cells.get((c[0] + dx, c[1] + dy, c[2] + dz), ())]
        if all(float(((P[j] - p) ** 2).sum()) > spacing ** 2 for j in near):
            keep.append(i)
            cells.setdefault(c, []).append(i)
        if len(keep) >= most:
            break
    if not keep:
        return [], []
    P, N, thick = P[keep], N[keep], np.clip(W_[keep], 0, 1).astype(np.float32)
    m = len(P)
    f = flow(P, N) + rnd.normal(0, 0.22, (m, 3)).astype(np.float32)
    f = f - N * (f * N).sum(1, keepdims=True)
    f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-6)
    L = (rnd.uniform(*length, m) * (0.5 + 0.5 * thick)).astype(np.float32)
    W = (rnd.uniform(*width, m) * (0.7 + 0.3 * thick)).astype(np.float32)
    H = rnd.uniform(*lift, m).astype(np.float32)
    side = np.cross(f, N) * rnd.uniform(-0.25, 0.25, (m, 1)).astype(np.float32)
    rows = [P - N * (W * 0.32)[:, None]]
    q = P
    for k, h in ((1, 0.12), (2, 0.5), (3, 1.0)):
        q = q + (f + side * k * 0.4) * (L / 3)[:, None]
        s, nn = flesh.snap(q, steps=3)
        rows.append(s + nn * (H * h)[:, None] - np.array([0, 0, 1], np.float32) * (H * sag * h)[:, None])
        q = s
    coat, guard = [], []
    for i in range(m if under else 0):      # the felted undercoat, a flat pad under every tuft
        if thick[i] < 0.75:
            continue
        e = Vector(N[i]).to_track_quat('Z', 'Y').to_euler('XYZ')
        coat.append(PD.ball(P[i] - N[i] * 0.002, (spacing * 2.3, spacing * 2.3, 0.013), turn=[math.degrees(a) for a in e], blend=0.006))
    for i in range(m):
        w = float(W[i])
        shape = PD.limb([tuple(r[i]) for r in rows], [w * 0.8, w, w * 0.72, max(w * 0.2, 0.004)])
        to = guard if rnd.random() < 0.24 else coat
        to.append(shape)
        o = np.cross(f[i], N[i]) * rnd.choice((-1.0, 1.0)) * w
        k = rnd.uniform(0.7, 1.1)
        r1, r2, r3 = rows[1][i], rows[2][i], rows[3][i]
        to.append(PD.limb([tuple(r1 + o * 0.2), tuple(r1 + (r2 - r1) * k + o * 0.75 + N[i] * w * 0.25), tuple(r1 + (r3 - r1) * k + o * rnd.uniform(*part) + N[i] * w * 0.4)],
                          [w * 0.62, w * 0.55, max(w * 0.16, 0.0038)]))
    return coat, guard


# ------------------------------------------------------------------------------------------------ paws and hands of beasts
def paw(at, s, size=1.0, yaw=0.0, splay=1.0):
    """A dog's paw planted at `at` (its wrist's foot on the ground), toes toward -Y: (flesh shapes, claw shapes)."""
    k = size
    flesh = [PD.ball((0, -0.014 * k, 0.02 * k), (0.078 * k, 0.074 * k, 0.04 * k)),
             PD.limb([(0, 0.004 * k, 0.05 * k), (0, -0.02 * k, 0.036 * k)], [(0.046 * k, 0.042 * k, 0.03 * k), (0.07 * k, 0.05 * k, 0.034 * k)]),
             PD.ball((0, 0.012 * k, 0.012 * k), (0.05 * k, 0.034 * k, 0.026 * k))]
    claws = []
    for i, x in enumerate((-0.031, -0.0108, 0.0108, 0.031)):
        out = 0.0 if i in (0, 3) else 0.013
        x0, x1, x2 = x * 0.7 * k, x * k * splay, x * 1.05 * k * splay
        flesh.append(PD.limb([(x0, -0.014 * k, 0.036 * k), (x1, (-0.036 - out) * k, 0.043 * k), (x2, (-0.054 - out) * k, 0.02 * k)],
                             [0.027 * k, 0.029 * k, 0.026 * k], blend=0.0035))
        claws.append(PD.limb([(x2, (-0.056 - out) * k, 0.024 * k), (x2 * 1.03, (-0.072 - out) * k, 0.021 * k), (x2 * 1.05, (-0.084 - out) * k, 0.006 * k)],
                             [0.013 * k, 0.0105 * k, 0.004]))
    o = dict(at=tuple(at), turn=(0.0, 0.0, yaw))
    return PD.group(flesh, blend=0.008, **o), PD.group(claws, blend=0.001, **o)


# ------------------------------------------------------------------------------------------------ the hound
def hound_flesh(q):
    """The Quad's masses: what fur, ribs and spines are laid on."""
    J = q.joints
    B = Flesh(0.03)
    B.limb([(0, -0.40, 0.605), (0, -0.31, 0.592), (0, -0.17, 0.585), (0, -0.02, 0.608), (0, 0.07, 0.64)],
           [(0.11, 0.1, 0.2), (0.195, 0.1, 0.33), (0.25, 0.12, 0.365), (0.222, 0.1, 0.3), (0.16, 0.1, 0.215)])
    B.limb([(0, 0.04, 0.665), (0, 0.18, 0.682), (0, 0.33, 0.665)], [(0.155, 0.08, 0.18), (0.112, 0.08, 0.125), (0.15, 0.1, 0.17)], blend=0.035)
    B.ball((0, 0.385, 0.648), (0.18, 0.24, 0.195))
    for s in (1.0, -1.0):
        B.ball((s * 0.062, 0.29, 0.696), (0.07, 0.11, 0.075), blend=0.03)                # the hip bones
    B.ball((0, -0.27, 0.735), (0.115, 0.22, 0.12))
    nb = q.head_pt((0.0, 0.055, -0.012))
    mid = (_v(0, -0.35, 0.67) + nb) / 2 + _v(0, 0.0, 0.012)
    B.limb([(0, -0.31, 0.665), tuple(mid), tuple(nb)], [(0.165, 0.16, 0.225), (0.128, 0.13, 0.168), (0.108, 0.115, 0.125)], blend=0.04)
    for side, s in (('l', 1.0), ('r', -1.0)):
        S, el, cp, fp = (J[k + side] for k in ('fs_', 'fe_', 'fc_', 'fp_'))
        B.limb([(s * 0.058, -0.25, 0.75), (s * 0.1, -0.305, 0.635), tuple(S)], [(0.045, 0.1, 0.05), (0.052, 0.125, 0.1), (0.07, 0.11, 0.1)], blend=0.022)
        B.limb([S, (S + el) / 2 + _v(0, 0.008, 0), el], [0.098, 0.084, 0.064], blend=0.022)
        B.limb([tuple(_v(s * 0.108, -0.255, 0.56)), tuple((S + el) / 2 + _v(0, 0.045, 0.02)), tuple(el + _v(0, 0.012, 0.02))],
               [(0.055, 0.11, 0.1), (0.05, 0.07, 0.09), 0.04], blend=0.02)            # triceps
        fa = cp - el
        B.limb([el, el + fa * 0.28 + _v(0, -0.004, 0), el + fa * 0.68, cp], [0.07, 0.076, 0.05, 0.041], blend=0.016)
        B.limb([cp, cp * 0.45 + fp * 0.55, fp + _v(0, -0.004, 0.035)], [0.043, 0.035, 0.045], blend=0.012)
        H, st, hk, hp = (J[k + side] for k in ('hh_', 'hs_', 'hk_', 'hp_'))
        B.limb([H + _v(0, 0.01, 0.03), (H + st) / 2 + _v(s * 0.012, 0.022, 0.012), st + _v(0, 0.01, 0.01)],
               [(0.09, 0.2, 0.17), (0.086, 0.165, 0.16), (0.066, 0.085, 0.09)], blend=0.026)
        B.limb([(s * 0.06, 0.465, 0.65), tuple((H + st) / 2 + _v(s * 0.004, 0.085, 0.02)), tuple(st * 0.75 + hk * 0.25 + _v(0, 0.022, 0))],
               [0.075, 0.075, 0.042], blend=0.024)                                      # hamstrings
        sh = hk - st
        B.limb([st, st + sh * 0.3 + _v(0, 0.012, -0.004), st + sh * 0.7, hk], [0.064, 0.066, 0.036, 0.032], blend=0.014)
        B.limb([hk, hk * 0.5 + hp * 0.5, hp + _v(0, -0.004, 0.034)], [0.04, 0.032, 0.042], blend=0.012)
    t0, t1, t2 = q.tail
    B.limb([t0 + _v(0, -0.08, 0.0), t0 + _v(0, 0.02, -0.01), t1, t2], [0.075, 0.048, 0.03, 0.014], blend=0.025)
    return B


def _head_turn(q, pitch, yaw):
    return dict(at=tuple(q.O), turn=(pitch, 0.0, yaw))


def hound(family, tag, q, pose, mats, seed=0, spines=1.0, eye='#9a5cf0', glow=1.0, patch=0.5, bare=None, clear=None):
    """The hound's parts (3D Builds, named by `tag`) and its lights. q: beast.Quad; pose: the dict it was made from (its
    head's pitch and yaw). mats: hide, fur, guard, bone, horn, gore. spines: the length of the bone spines (0: none).
    clear(P) (N,): below 0 where nothing may grow (under a saddle)."""
    hide, fur, guard, bone, horn, gore = (mats[k] for k in ('hide', 'fur', 'guard', 'bone', 'horn', 'gore'))
    rnd = np.random.default_rng(seed)
    J = q.joints
    B = hound_flesh(q)
    ht = _head_turn(q, pose['pitch'], pose['yaw'])
    parts = []

    def S(name, blend, detail, color):
        return PD.Sculpt(family, f'{tag}_{name}', blend=blend, detail=detail, color=color)

    body, bones, claws, flesh = S('body', 0.02, 0.0045, '#6f7a5e'), S('bone', 0.003, 0.003, '#b9ae95'), S('claws', 0.001, 0.0026, '#3a342a'), S('gore', 0.008, 0.0035, '#4a1d1c')
    body.add(*B.shapes())

    # ---------------------------------------------------------------- bone and sinew under the hide
    for s in (1.0, -1.0):
        for k in range(9):                  # the ribs: slats from the backbone round to the breastbone
            y0 = -0.335 + 0.047 * k
            short = 0.0 if k < 7 else 0.3 * (k - 6)
            pts = []
            for ph in np.linspace(66, -52 + 90 * short, 6):
                c, z = math.cos(math.radians(ph)), 0.6 + 0.16 * math.sin(math.radians(ph))
                pts.append((s * (0.03 + 0.13 * c), y0 - 0.34 * (z - 0.68), z))
            body.add(PD.limb(B.path(pts, 0.0005), [0.014, 0.0185, 0.02, 0.02, 0.018, 0.012], blend=0.013))
        body.add(PD.limb(B.path([(s * 0.066, -0.245, 0.75), (s * 0.11, -0.295, 0.65), (s * 0.13, -0.335, 0.555)], 0.002), [0.016, 0.02, 0.016], blend=0.014),    # the blade's keel
                 PD.ball((s * 0.05, 0.484, 0.668), (0.04, 0.036, 0.04), blend=0.02))
    for k in range(20):                     # the backbone, knuckle by knuckle
        y = -0.31 + 0.04 * k
        p = B.cast((0, y, 0.66), (0, 0, 1)) if y < 0.46 else None
        if p is not None:
            body.add(PD.ball((0, y, float(p[2]) - 0.004), (0.022, 0.024, 0.026), blend=0.012))
    t0, t1, t2 = (np.asarray(t) for t in q.tail)
    for k in range(9):                      # and on down the tail
        u = k / 8.0
        p = (1 - u) ** 2 * t0 + 2 * u * (1 - u) * (t1 * 1.02) + u * u * t2
        body.add(PD.ball(tuple(p), 0.046 - 0.028 * u, blend=0.006))
    for side, s in (('l', 1.0), ('r', -1.0)):
        S_, el, cp, fp = (J[k + side] for k in ('fs_', 'fe_', 'fc_', 'fp_'))
        H, st, hk, hp = (J[k + side] for k in ('hh_', 'hs_', 'hk_', 'hp_'))
        body.add(PD.ball(S_ + _v(s * 0.008, -0.03, 0.0), (0.05, 0.04, 0.055), blend=0.018),                   # the point of the shoulder
                 PD.ball(el + _v(0, 0.026, 0.022), (0.034, 0.036, 0.044), blend=0.012),                         # the elbow
                 PD.ball(cp + _v(0, -0.004, 0.002), (0.048, 0.046, 0.044), blend=0.01),                         # the wrist's bones
                 PD.ball(cp + _v(0, 0.022, -0.006), (0.022, 0.018, 0.026), blend=0.006),
                 PD.limb([el + _v(s * 0.02, -0.022, -0.02), (el + cp) / 2 + _v(s * 0.012, -0.024, 0), cp + _v(0, -0.02, 0.02)], [0.016, 0.015, 0.01], blend=0.01),
                 PD.limb([cp + _v(0.008, -0.018, -0.02), fp + _v(0.012, -0.02, 0.05)], 0.009, blend=0.005),
                 PD.limb([cp + _v(-0.008, -0.018, -0.02), fp + _v(-0.012, -0.02, 0.05)], 0.009, blend=0.005),
                 PD.ball(st + _v(s * 0.004, -0.02, 0.0), (0.05, 0.036, 0.06), blend=0.012),                     # the stifle
                 PD.limb([hk + _v(0, 0.006, -0.012), hk + _v(0, 0.02, 0.012), hk + _v(0, 0.024, 0.034)], [0.034, 0.032, 0.026], blend=0.016),                           # the hock's point
                 PD.ball(hk + _v(0, -0.004, 0.0), (0.042, 0.04, 0.05), blend=0.016),
                 PD.limb([st * 0.6 + hk * 0.4 + _v(0, 0.036, 0.012), st * 0.3 + hk * 0.7 + _v(0, 0.036, 0.018), hk + _v(0, 0.03, 0.03)], [0.026, 0.014, 0.016], blend=0.008),  # the hamstring's cord
                 PD.limb([hk + _v(0.007, -0.016, -0.02), hp + _v(0.011, -0.016, 0.05)], 0.0085, blend=0.005),
                 PD.limb([hk + _v(-0.007, -0.016, -0.02), hp + _v(-0.011, -0.016, 0.05)], 0.0085, blend=0.005),
                 PD.limb([(s * 0.05, 0.16, 0.655), (s * 0.075, 0.2, 0.59), tuple(st + _v(0, -0.01, 0.05))], [(0.02, 0.05, 0.05), (0.016, 0.06, 0.05), 0.03], blend=0.03))  # the flank's fold
        th, x = st - H, s * 0.055
        fa, sh = cp - el, hk - st
        body.add(PD.raise_(PD.limb([H + _v(x, 0.05, 0.04), H + th * 0.5 + _v(x, 0.052, 0.02), H + th * 0.95 + _v(x * 0.7, 0.045, 0)], [(0.07, 0.012, 0.03), (0.07, 0.013, 0.03), (0.05, 0.01, 0.03)]), by=-0.009, blend=0.014),   # thigh: the seam behind the great muscle
                 PD.raise_(PD.limb([H + _v(x, -0.05, 0.0), H + th * 0.5 + _v(x, -0.02, 0.0), H + th * 0.85 + _v(x, 0.004, 0)], [(0.07, 0.01, 0.03), (0.07, 0.012, 0.03), (0.05, 0.01, 0.03)]), by=-0.006, blend=0.013),
                 PD.raise_(PD.limb([el + fa * 0.04 + _v(s * 0.03, 0.006, 0), el + fa * 0.45 + _v(s * 0.02, 0.003, 0), el + fa * 0.85 + _v(s * 0.018, 0.0, 0)], [(0.04, 0.009, 0.02), (0.04, 0.009, 0.02), (0.03, 0.007, 0.02)]), by=-0.006, blend=0.009),
                 PD.raise_(PD.limb([el + fa * 0.06 + _v(0.0, -0.03, 0), el + fa * 0.5 + _v(-s * 0.004, -0.024, 0), el + fa * 0.8 + _v(-s * 0.004, -0.02, 0)], [(0.008, 0.03, 0.02), (0.008, 0.03, 0.02), (0.006, 0.03, 0.02)]), by=-0.005, blend=0.008),
                 PD.raise_(PD.limb([st + sh * 0.08 + _v(s * 0.03, 0.01, 0), st + sh * 0.45 + _v(s * 0.024, 0.014, 0), st + sh * 0.75 + _v(s * 0.016, 0.014, 0)], [(0.04, 0.01, 0.01), (0.04, 0.01, 0.01), (0.03, 0.008, 0.008)]), by=-0.006, blend=0.009),
                 PD.raise_(PD.limb([S_ + _v(s * 0.05, 0.035, 0.06), S_ * 0.5 + el * 0.5 + _v(s * 0.05, 0.022, 0.0)], [(0.05, 0.011, 0.03), (0.05, 0.011, 0.03)]), by=-0.007, blend=0.012))
        hip = _v(s * 0.075, 0.275, 0.7)
        for k in range(5):                  # sinew fanning from the hip bone and the sit bone down into the knee
            g = k / 4.0
            a_ = hip * (1 - g) + _v(s * 0.06, 0.47, 0.655) * g
            m_ = H * 0.45 + st * 0.55 + _v(s * 0.06, -0.055 + 0.115 * g, 0.03 - 0.02 * g)
            e_ = st + _v(s * 0.034, -0.012 + 0.03 * g, 0.045 - 0.03 * g)
            body.add(PD.limb(B.path([a_, (a_ + m_) / 2 + _v(s * 0.02, 0, 0), m_, (m_ + e_) / 2, e_], -0.0045), [0.012, 0.024, 0.027, 0.021, 0.01], blend=0.012))
        for z_, k in ((0.7, 0), (0.675, 1)):       # the loin, roped along the backbone
            body.add(PD.limb(B.path([(s * (0.04 + 0.018 * k), 0.06, z_ + 0.04), (s * (0.036 + 0.018 * k), 0.17, z_ + 0.03), (s * (0.045 + 0.02 * k), 0.3, z_ + 0.03)], -0.002), [0.012, 0.018, 0.012], blend=0.012))
        body.add(PD.limb(B.path([(s * 0.03, 0.4, 0.74), (s * 0.03, 0.46, 0.71), (s * 0.018, 0.54, 0.64)], -0.002), [0.014, 0.018, 0.01], blend=0.012))
        for p0, p1 in ((H + _v(s * 0.05, -0.02, -0.02), st + _v(s * 0.036, 0.03, 0.03)), (el + _v(s * 0.034, -0.01, -0.01), cp + _v(s * 0.018, -0.014, 0.05)), (st + _v(s * 0.034, 0.0, -0.02), hk + _v(s * 0.016, 0.0, 0.02))):
            mid = (p0 + p1) / 2 + _v(0, rnd.uniform(-0.02, 0.02), 0)
            body.add(PD.limb(B.path([p0, (p0 + mid) / 2 + _v(0, 0.012, 0), mid, (p1 + mid) / 2 - _v(0, 0.01, 0), p1], 0.0005), [0.007, 0.0095, 0.0085, 0.008, 0.005], blend=0.005))   # veins
        for P_, sz in ((fp, 1.12), (hp, 1.02)):
            f, c = paw(P_, s, sz, yaw=s * 5.0)
            body.add(f)
            claws.add(c)
        dw = cp * 0.55 + fp * 0.45 + _v(-s * 0.02, 0.0, 0.0)
        body.add(PD.limb([dw + _v(s * 0.008, 0, 0.012), dw + _v(-s * 0.004, -0.01, -0.006)], [0.018, 0.013], blend=0.005))
        claws.add(PD.limb([dw + _v(-s * 0.004, -0.012, -0.008), dw + _v(-s * 0.007, -0.022, -0.022)], [0.009, 0.004]))
    nb = q.head_pt((0.0, 0.05, -0.02))
    for s in (1.0, -1.0):                   # the neck's cords, the folds at its foot
        body.add(PD.limb(B.path([nb + _v(s * 0.05, 0.0, -0.01), (nb + _v(0, -0.36, 0.6)) / 2 + _v(s * 0.06, 0, -0.04), (s * 0.05, -0.4, 0.55)], 0.0), [0.02, 0.026, 0.018], blend=0.016))
    body.add(PD.limb(B.path([(0, -0.44, 0.6), (0, -0.40, 0.47), (0, -0.28, 0.405), (0, -0.14, 0.4)], 0.0), [0.02, 0.026, 0.024, 0.014], blend=0.02))      # the breastbone
    for s in (1.0, -1.0):                   # hollows: behind the last rib, over the hip, between shoulder and ribs
        body.add(PD.raise_(PD.ball((s * 0.075, 0.135, 0.69), (0.07, 0.12, 0.1)), by=-0.011, blend=0.045),
                 PD.raise_(PD.ball((s * 0.085, 0.345, 0.69), (0.05, 0.07, 0.06)), by=-0.007, blend=0.03),
                 PD.raise_(PD.limb([(s * 0.1, -0.19, 0.74), (s * 0.13, -0.225, 0.6)], [(0.05, 0.022, 0.05), (0.05, 0.02, 0.05)]), by=-0.007, blend=0.02))
    body.add(PD.raise_(PD.ball((0, 0, 0.5), (0.5, 2.4, 1.4)), by=0.0022, rough=0.022, blend=0.05))      # the hide itself: leathery, shrivelled
    sores = []
    for y, z, sd, r in ((0.02, 0.70, 1, 0.034), (0.36, 0.60, 1, 0.03), (-0.33, 0.60, 1, 0.026), (0.2, 0.73, -1, 0.026), (-0.05, 0.6, -1, 0.032), (0.42, 0.70, -1, 0.024)):
        p, n = B.on((sd * 0.12, y + rnd.uniform(-0.02, 0.02), z), 0.0)
        sores.append((p, n, r))
        body.add(PD.raise_(PD.ball(p, r * 1.7), by=0.005, blend=0.012), PD.raise_(PD.ball(p, r), by=-0.013, rough=0.012, blend=0.01))
        flesh.add(PD.ball(p - n * 0.008, r * 0.9))

    # ---------------------------------------------------------------- the open flank
    wc = None
    if q.wound:
        w = q.wound
        wc = _v(w * 0.13, -0.125, 0.625)
        flesh.add(PD.limb([(0, -0.22, 0.6), (0, -0.12, 0.6), (0, -0.02, 0.61)], [(0.17, 0.1, 0.25), (0.196, 0.1, 0.28), (0.165, 0.1, 0.24)]))
        pit = [PD.ball(wc, (0.11, 0.19, 0.15)), PD.ball(wc + _v(0, 0.075, -0.035), (0.09, 0.09, 0.12)), PD.ball(wc + _v(0, -0.07, 0.03), (0.09, 0.09, 0.09)),
               PD.ball(wc + _v(0, 0.02, 0.07), (0.1, 0.06, 0.07))]
        rim = []
        for k in range(17):
            a = 2 * math.pi * k / 16
            r = 1.0 + 0.1 * math.sin(3 * a + 1.0) + rnd.uniform(-0.05, 0.05) * (0 < k < 16)
            rim.append((wc[0], wc[1] + 0.012 + 0.108 * r * math.cos(a), wc[2] - 0.004 + 0.088 * r * math.sin(a)))
        rim[-1] = rim[0]
        body.add(PD.limb(B.path(rim, 0.001), [0.019 + 0.007 * math.sin(k * 2.1) for k in range(16)] + [0.019], blend=0.01))
        body.add(*[PD.cut(p, blend=0.005) for p in pit])
        for k in range(5):                  # the ribs bared across it
            y0 = -0.335 + 0.047 * (k + 2.0)
            pts = []
            for ph in np.linspace(48, -34, 6):
                c, z = math.cos(math.radians(ph)), 0.6 + 0.16 * math.sin(math.radians(ph))
                pts.append((w * (0.03 + 0.13 * c), y0 - 0.34 * (z - 0.68), z))
            path = B.path(pts, -0.007)
            if k == 3:                      # one of them snapped
                bones.add(PD.limb(path[:3], [0.015, 0.017, 0.011], blend=0.002), PD.limb([path[4], path[5]], [0.012, 0.016], blend=0.002))
            else:
                bones.add(PD.limb(path, [0.015, 0.0175, 0.018, 0.018, 0.017, 0.014], blend=0.002))
        for k in range(5):                  # sinew still strung over the hole
            y = wc[1] - 0.06 + 0.032 * k
            a = B.path([(wc[0], y, wc[2] + 0.075), (wc[0], y + 0.014, wc[2] + rnd.uniform(-0.03, 0.03)), (wc[0], y + 0.03, wc[2] - 0.075)], -0.004)
            flesh.add(PD.limb(a, [0.014, 0.006, 0.012]))

    # ---------------------------------------------------------------- bone spines burst through along the back
    if spines > 0:
        ys = np.linspace(-0.44, 0.40, 10)
        for i, y in enumerate(ys):
            y = float(y + rnd.uniform(-0.01, 0.01))
            L = spines * (0.05 + 0.115 * math.exp(-((y + 0.2) / 0.22) ** 2)) * rnd.uniform(0.8, 1.2)
            top = float(B.cast((0, y, 0.62 if y > -0.4 else 0.66), (0, 0, 1))[2])
            x = rnd.uniform(-0.012, 0.012)
            ax = Vector((rnd.uniform(-0.2, 0.2) + x * 4, 0.42 + rnd.uniform(-0.1, 0.15), 1.0)).normalized()
            b = Vector((x, y, top - 0.012))
            bend = Vector((0, 0.16 * L, -0.03 * L))
            r = 0.0145 + 0.115 * L
            bones.add(PD.limb([b, b + ax * L * 0.4, b + ax * L * 0.75 + bend * 0.5, b + ax * L * 1.08 + bend * 1.2], [r, r * 0.82, r * 0.5, 0.0045], blend=0.002),
                      PD.limb([b + Vector((0, -r * 0.42, 0)), b + ax * L * 0.55 + Vector((0, -r * 0.3, 0))], [r * 0.4, r * 0.2], blend=0.004))
            ring = B.path([(x + r * 0.72 * math.cos(a), y + r * 0.9 * math.sin(a), top) for a in np.linspace(0, 2 * math.pi, 9)], 0.0)
            body.add(PD.limb(ring[:-1] + [ring[0]], [0.011, 0.015, 0.01, 0.013, 0.016, 0.01, 0.014, 0.012, 0.011], blend=0.007))     # the hide torn up round its foot
            flesh.add(PD.limb(ring[:-1] + [ring[0]], 0.0145 if i % 2 else 0.0125))

    # ---------------------------------------------------------------- the head
    hd, teeth, meat = S('head', 0.008, 0.003, '#6f7a5e'), [], []
    hs = [PD.ball((0, 0.012, 0.0), (0.126, 0.17, 0.118)),
          PD.limb([(0, -0.05, 0.048), (0, 0.01, 0.054), (0, 0.06, 0.042)], [0.012, 0.018, 0.016], blend=0.024),              # the crest
          PD.limb([(0, -0.06, 0.0), (0, -0.15, -0.013), (0, -0.236, -0.02)], [(0.094, 0.06, 0.074), (0.06, 0.05, 0.054), (0.05, 0.036, 0.044)], blend=0.02),
          PD.limb([(0, -0.075, 0.032), (0, -0.155, 0.015), (0, -0.236, 0.001)], [0.022, 0.018, 0.02], blend=0.014),            # the bridge, bone under skin
          PD.limb([(0.034, -0.114, -0.002), (0.058, -0.066, -0.004), (0.063, -0.01, -0.008), (0.054, 0.045, -0.004)], [0.017, 0.022, 0.022, 0.016], pair=True, blend=0.016),     # the cheekbones
          PD.limb([(0.008, -0.12, 0.024), (0.028, -0.098, 0.046), (0.054, -0.066, 0.043), (0.064, -0.03, 0.03)], [0.014, 0.022, 0.018, 0.012], pair=True, blend=0.011),       # brows drawn down
          PD.ball((0.055, 0.03, -0.034), (0.05, 0.08, 0.06), pair=True, blend=0.02),
          PD.limb([(0.034, -0.085, -0.032), (0.031, -0.15, -0.034), (0.027, -0.205, -0.03), (0.012, -0.243, -0.036)], [0.016, 0.017, 0.02, 0.014], pair=True, blend=0.007),    # the lips, lifted off the fangs
          PD.raise_(PD.ball((0.052, -0.018, 0.034), (0.034, 0.08, 0.04), pair=True), by=-0.006, blend=0.022),                    # sunken temples
          PD.raise_(PD.ball((0.036, -0.14, -0.004), (0.02, 0.08, 0.02), pair=True), by=-0.004, blend=0.014)]
    for s, ys_ in ((1.0, (-0.206, -0.18, -0.142)), (-1.0, (-0.2, -0.165))):       # the snarl: folds dragged up either side of the bridge, no two alike
        for y in ys_:
            y += rnd.uniform(-0.004, 0.004)
            z = 0.006 + 0.2 * (y + 0.21)
            hs.append(PD.limb([(s * 0.012, y + 0.01, z + 0.01), (s * rnd.uniform(0.02, 0.024), y + rnd.uniform(-0.002, 0.004), z), (s * 0.03, y + rnd.uniform(-0.004, 0.012), -0.012)], [0.003, rnd.uniform(0.005, 0.0075), 0.0035], blend=0.008))
        hs.append(PD.limb([(s * 0.024, -0.205, -0.012), (s * 0.034, -0.15, -0.012), (s * 0.044, -0.105, -0.006)], [0.007, 0.01, 0.006], blend=0.01))        # from the nose back under the eye
        hs.append(PD.limb([(s * 0.05, -0.055, -0.03), (s * 0.058, -0.01, -0.046), (s * 0.05, 0.04, -0.05)], [0.012, 0.02, 0.014], blend=0.014))               # the jaw's muscle, clenched
    hs.append(PD.cut(PD.ball((0.037, -0.094, 0.031), (0.028, 0.03, 0.021), pair=True), blend=0.004))
    jaw = dict(at=tuple(q.JAW), turn=(q.jaw + 5.0, 0.0, 0.0))
    hs.append(PD.group([PD.limb([(0.04, 0.0, -0.004), (0.03, -0.09, -0.017), (0.013, -0.2, -0.02)], [0.036, 0.027, 0.022], pair=True),
                        PD.ball((0, -0.205, -0.021), (0.036, 0.03, 0.026)), PD.ball((0, -0.09, -0.024), (0.05, 0.2, 0.014)),
                        PD.limb([(0.03, -0.075, -0.004), (0.022, -0.15, -0.007), (0.012, -0.2, -0.008)], 0.009, pair=True, blend=0.003)], blend=0.008, **jaw))
    ears = []
    for s in (1.0, -1.0):                   # the ears, laid back: furred behind, raw and hollow before, one of them half gone
        torn = s == q.torn
        k = 0.66 if torn else 1.0
        e = [PD.limb([(0, 0, -0.016), (0, 0.002, 0.03 * k), (0, 0.006, 0.07 * k), (s * 0.004, 0.012, 0.112 * k)],
                     [(0.06, 0.044, 0.03), (0.064, 0.028, 0.03), (0.046, 0.017, 0.03), (0.009, 0.008, 0.01)] if not torn else [(0.06, 0.044, 0.03), (0.064, 0.028, 0.03), (0.054, 0.018, 0.02), (0.036, 0.011, 0.012)]),
             PD.cut(PD.limb([(0, -0.024, 0.0), (0, -0.0155, 0.036 * k), (0, -0.009, 0.074 * k)], [(0.042, 0.03, 0.02), (0.044, 0.024, 0.03), (0.018, 0.012, 0.03)]), blend=0.004),
             PD.cut(PD.ball((-s * 0.03, 0, 0.058 * k), (0.016, 0.05, 0.016)))]
        if torn:
            e += [PD.cut(PD.ball((x, 0, z), (0.018, 0.06, 0.03))) for x, z in ((-0.018, 0.086), (0.002, 0.074), (0.02, 0.082))]
        for i in range(9):                  # hair down its back and along its edges
            x, z = rnd.uniform(-0.024, 0.024), rnd.uniform(-0.01, 0.06) * k
            L = rnd.uniform(0.03, 0.05)
            e.append(PD.limb([(x, 0.012, z), (x * 1.15, 0.021, z + L * 0.45), (x * 1.1 + rnd.uniform(-0.006, 0.006), 0.019, z + L)], [0.013, 0.011, 0.004], blend=0.002))
        for i in range(5):
            z = (0.004 + 0.016 * i) * k
            for d_ in (-1.0, 1.0):
                x = d_ * (0.031 - 0.0035 * i)
                e.append(PD.limb([(x * 0.86, 0.0, z), (x * 1.1, 0.001, z + 0.013), (x * 1.16, 0.004, z + 0.03)], [0.012, 0.009, 0.004], blend=0.002))
        eo = dict(at=(s * 0.047, 0.03, 0.04), turn=(-26.0, s * 24.0, s * 22.0))
        ears.append(PD.group(e, blend=0.004, **eo))
        hs.append(PD.group([PD.limb([(0, -0.009, -0.004), (0, -0.006, 0.034 * k), (0, 0.0, 0.074 * k)], [(0.044, 0.014, 0.03), (0.042, 0.011, 0.03), (0.016, 0.007, 0.016)]),
                            PD.limb([(s * 0.006, -0.013, 0.0), (s * 0.004, -0.01, 0.04 * k)], [0.007, 0.004], blend=0.003)], blend=0.003, **eo))      # its raw lining
    for s in (1.0, -1.0):                   # the ruff behind the jaw, and a forelock between the ears
        for i in range(9):
            g = i / 8.0
            r_ = _v(s * (0.058 - 0.012 * abs(g - 0.4)), 0.03 + 0.012 * math.sin(5 * g), 0.026 - 0.082 * g)
            L = rnd.uniform(0.045, 0.07)
            o = _v(s * rnd.uniform(0.3, 0.7), 1.0, -0.25 - 0.3 * g)
            o = o / np.linalg.norm(o)
            ears.append(PD.limb([tuple(r_), tuple(r_ + o * L * 0.5 + _v(s * 0.006, 0, 0)), tuple(r_ + o * L)], [0.016, 0.014, 0.004], blend=0.003))
    for i in range(12):
        x, y = rnd.uniform(-0.034, 0.034), rnd.uniform(0.0, 0.055)
        r_ = _v(x, y, 0.05 - 9.0 * x * x)
        L = rnd.uniform(0.04, 0.06)
        ears.append(PD.limb([tuple(r_), tuple(r_ + _v(x * 0.3, L * 0.5, 0.012)), tuple(r_ + _v(x * 0.5, L, 0.004))], [0.015, 0.012, 0.004], blend=0.003))
    hd.add(PD.group(hs, blend=0.008, **ht))
    # teeth, gums, tongue, nose
    for s in (1.0, -1.0):
        teeth.append(PD.limb([(s * 0.024, -0.214, -0.028), (s * 0.031, -0.226, -0.054), (s * 0.031, -0.222, -0.086)], [0.0165, 0.014, 0.004]))
        for k in range(6):
            y = -0.1 - 0.018 * k
            teeth.append(PD.limb([(s * (0.032 - 0.0008 * k), y, -0.036), (s * (0.034 - 0.0008 * k), y - 0.002, -0.05 - 0.004 * (k % 2))], [0.012, 0.0045]))
        for k in range(3):
            teeth.append(PD.limb([(s * (0.004 + 0.0065 * k), -0.247 + 0.002 * k * k, -0.034), (s * (0.004 + 0.007 * k), -0.249 + 0.002 * k * k, -0.047)], [0.008, 0.005]))
    low = []
    for s in (1.0, -1.0):
        low.append(PD.limb([(s * 0.016, -0.199, -0.012), (s * 0.021, -0.206, 0.01), (s * 0.02, -0.202, 0.032)], [0.013, 0.011, 0.004]))
        low += [PD.limb([(s * (0.028 - 0.002 * k), -0.09 - 0.02 * k, -0.006), (s * (0.029 - 0.002 * k), -0.09 - 0.02 * k, 0.007)], [0.011, 0.0045]) for k in range(5)]
        low += [PD.limb([(s * 0.005, -0.216, -0.012), (s * 0.0055, -0.219, 0.001)], [0.008, 0.005])]
    teeth.append(PD.group(low, blend=0.001, **jaw))
    bones.add(PD.group(teeth, blend=0.001, **ht))
    meat += [PD.limb([(0, -0.06, -0.034), (0, -0.15, -0.034), (0, -0.232, -0.031)], [(0.06, 0.03, 0.02), (0.05, 0.03, 0.018), (0.034, 0.02, 0.016)]),
             PD.group([PD.limb([(0, -0.02, -0.004), (0, -0.12, -0.002), (0.006, -0.19, 0.004), (0.02, -0.226, -0.016), (0.026, -0.236, -0.046)],
                               [(0.05, 0.03, 0.016), (0.044, 0.03, 0.014), (0.036, 0.024, 0.012), (0.03, 0.014, 0.018), (0.02, 0.008, 0.016)])], **jaw)]
    flesh.add(PD.group(meat, blend=0.006, **ht))
    claws.add(PD.group([PD.ball((0, -0.257, -0.006), (0.036, 0.03, 0.028)), PD.ball((0.012, -0.262, -0.004), (0.016, 0.018, 0.018), pair=True, blend=0.004),
                        PD.cut(PD.ball((0.011, -0.273, -0.003), (0.008, 0.012, 0.007), pair=True))], blend=0.006, **ht))

    # ---------------------------------------------------------------- the coat: what the mange has left of it
    nz = F._Noise(seed + 3)
    O, Rh = q.O, q.Rh
    C = Flesh(0.03)
    C.items = list(B.items)
    C.ball(tuple(q.head_pt((0, 0.012, 0))), (0.126, 0.17, 0.118), turn=ht['turn'], blend=0.02)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        mane = np.clip((z - 0.5) / 0.2, 0, 1) * (0.12 + 0.45 * np.clip((-0.17 - y) / 0.15, 0, 1))
        r = nz(P, 6.0) + mane - patch - 0.1
        w = np.clip((r + 0.035) / 0.1, 0, 1) ** 2
        Q = (P - O) @ Rh
        w = np.where((Q[:, 1] < 0.0) & (np.abs(Q[:, 0]) < 0.12) & (np.abs(Q[:, 2]) < 0.12), 0, w)
        w = np.where(np.linalg.norm(Q - _v(0, 0.02, 0.0), axis=1) < 0.13, np.where(Q[:, 1] > 0.02 + 0.3 * np.clip(Q[:, 2], 0, 1), np.maximum(w, 0.95), 0), w)
        w = w * np.clip((z - (0.66 - 0.17 * np.clip((-0.33 - y) / 0.1, 0, 1) - 0.06 * np.clip((-0.17 - y) / 0.1, 0, 1))) / 0.04, 0, 1)
        if wc is not None:
            w = np.where((np.linalg.norm((P - wc) / _v(0.08, 0.14, 0.12), axis=1) < 1.0), 0, w)
        if clear is not None:
            w = np.where(clear(P) < 0, 0, w)
        return w

    def flow(P, N):
        y, z = P[:, 1], P[:, 2]
        side = np.clip(np.abs(P[:, 0]) / 0.1, 0, 1)
        return np.stack((np.sign(P[:, 0]) * 0.25 * side, np.full(len(P), 1.0), -0.15 - 0.75 * side - 0.5 * np.clip((-0.36 - y) / 0.1, 0, 1)), 1).astype(np.float32)
    mane = lambda P, N: region(P, N) * (P[:, 1] < -0.16)
    rest = lambda P, N: region(P, N) * (P[:, 1] >= -0.16)
    c1, g1 = pelt(C, ((-0.22, -0.72, 0.42), (0.22, -0.1, 0.95)), mane, flow, seed=seed + 5, spacing=0.0205, length=(0.07, 0.13), width=(0.0125, 0.0195), lift=(0.014, 0.036))
    c2, g2 = pelt(C, ((-0.2, -0.2, 0.5), (0.2, 0.56, 0.86)), rest, flow, seed=seed + 6, spacing=0.0195, length=(0.045, 0.09), width=(0.0115, 0.017), lift=(0.008, 0.02))
    extra = []
    for k in range(16):                     # the tail's draggled brush
        u = 0.45 + 0.55 * k / 15.0
        p = (1 - u) ** 2 * t0 + 2 * u * (1 - u) * t1 + u * u * t2
        a = rnd.uniform(0, 2 * math.pi)
        o = _v(math.cos(a), 0.3, math.sin(a) * 0.6 - 0.5) * 0.02
        d_ = unit(t2 - t1)
        L = rnd.uniform(0.05, 0.09)
        extra.append(PD.limb([p, p + d_ * L * 0.5 + o, p + d_ * L + o * 1.9 + _v(0, 0, -0.012)], [0.02, 0.016, 0.004]))
    for side, s in (('l', 1.0), ('r', -1.0)):       # feathers behind the elbows and the thighs
        for base, dirn, n_ in ((J['fe_' + side] + _v(0, 0.03, 0.02), _v(0, 0.5, -1.0), 5), (J['hs_' + side] * 0.3 + J['hh_' + side] * 0.7 + _v(s * 0.01, 0.12, -0.02), _v(0, 0.45, -1.0), 6)):
            for k in range(n_):
                b = base + _v(rnd.uniform(-0.016, 0.016), rnd.uniform(-0.014, 0.01), rnd.uniform(-0.05, 0.05))
                L = rnd.uniform(0.04, 0.075)
                extra.append(PD.limb([b, b + unit(dirn) * L * 0.5 + _v(0, 0.012, 0), b + unit(dirn) * L], [0.018, 0.014, 0.004]))
    fr, fr2, er, gd = S('fur', 0.0035, 0.0038, '#4f4a3c'), S('fur_back', 0.0035, 0.0038, '#4f4a3c'), S('ears', 0.003, 0.0028, '#4f4a3c'), S('guard', 0.003, 0.0038, '#6a624e')
    fr.add(*c1)
    fr2.add(*(c2 + extra))
    er.add(PD.group(ears, blend=0.003, **ht))
    gd.add(*(g1 + g2))

    parts += [body.mesh(hide, wear=0.008), hd.mesh(hide, wear=0.006), bones.mesh(bone), claws.mesh(horn), flesh.mesh(gore), fr.mesh(fur, wear=0.01), fr2.mesh(fur, wear=0.01), er.mesh(fur, wear=0.008)]
    if gd.shapes:
        parts.append(gd.mesh(guard, wear=0.01))

    # ---------------------------------------------------------------- the two violet eyes
    em = M.emissive(tag + '_eye', eye, 4.6 * glow)
    ey = S('eyes', 0.001, 0.0016, '#9a5cf0')
    ey.add(PD.group([PD.ball((0.036, -0.092, 0.03), (0.024, 0.024, 0.018), pair=True)], **ht))
    parts.append(ey.mesh(em))
    bloom = M.halo(tag + '_eye_bloom', eye, 2.3 * glow, 0.5, 2.6)
    eyes = []
    for s in (1.0, -1.0):
        e = Vector(q.head_pt(q.EYE * _v(s, 1.0, 1.0)))
        eyes.append(e)
        b = K.sphere('eye_bloom', tuple(e + Vector(q.Rh @ _v(0.0, -0.008, 0.006))), 0.022, bloom, seg=16, rings=10)
        b.visible_shadow = False
        parts.append(b)
    parts.append(K.glow('eye_glow', Vector(q.head_pt((0.0, -0.16, 0.08))), eye, 0.06 * glow, radius=0.012))
    return parts, dict(eyes=eyes, flesh=B)


# ------------------------------------------------------------------------------------------------ cloth on limbs
def sleeve(a, b, r0, r1, seed=0, wrinkles=6, depth=0.011, bulge=0.0, t0=0.0, t1=1.0, back=(0.0, 1.0, 0.0), hem=False, bunch=0.6, **kw):
    """Cloth (or hide) round a limb from a to b: a tube between two radii, slack in the middle by `bulge`, gathered in
    slanting folds that crowd toward b (`bunch`); hem: an open, rolled end at b."""
    rnd = np.random.default_rng(seed)
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    L = float(np.linalg.norm(b - a))
    rad = lambda t: r0 + (r1 - r0) * t + bulge * math.sin(math.pi * min(max(t, 0), 1))
    out = [FM.tube([(L * (t0 + (t1 - t0) * k / 5), rad(t0 + (t1 - t0) * k / 5) * (1 + rnd.uniform(-0.03, 0.03)), rad(t0 + (t1 - t0) * k / 5)) for k in range(6)], 0.02)]
    for k in range(wrinkles):
        t = t0 + (t1 - t0) * (1 - (1 - (k + 0.5) / wrinkles) ** (1.0 + bunch))
        c, half, tilt = rnd.uniform(0, 360), rnd.uniform(60, 125), rnd.uniform(-0.022, 0.022)
        r = rad(t) - 0.002
        out.append(FM.ring(L * t, r, r, depth * 1.35, depth, c - half, c + half, n=9,
                           wave=lambda g, c=c, half=half, tilt=tilt: tilt * (g - c) / half + 0.004 * math.sin(g / 23.0), blend=0.009))
    if hem:
        out.append(FM.ring(L * t1, rad(t1) + 0.002, rad(t1) + 0.002, 0.014, 0.012, wave=lambda g: 0.005 * math.sin(math.radians(g * 3)), blend=0.004))
    return PD.group(out, blend=0.01, **FM.seat(tuple(a), Vector(b - a), back), **kw)


def mantle(flesh, starts, dirs, length, folds=10, depth=0.018, thick=0.012, lift=0.008, steps=11, out=0.4, swing=0.2, seed=0,
           closed=True, tears=3, tear=0.3, rim=0.017, over=1.45, blend=0.01, floor=None, rag=0.0):
    """A cape, or a coat's skirts: strands of cloth let down side by side from `starts` (N, 3), each heading off along its
    `dirs`, creeping down over the Flesh and hanging free where that falls away. Folds stand out of it, deeper toward the
    hem; the hem is rolled, torn in `tears` places and ragged all along by `rag`. length: one, or one a strand. Returns (shapes, rows (steps+1, N, 3))."""
    rnd = np.random.default_rng(seed)
    P, D = np.array(starts, np.float32), np.array(dirs, np.float32)
    n = len(P)
    L = np.full(n, length, np.float32) if not hasattr(length, '__len__') else np.array(length, np.float32)
    k_ = np.arange(n, dtype=np.float32)

    def gap(c):
        d = np.abs(k_ - c)
        return np.minimum(d, n - d) if closed else d
    L = L * (1.0 + 0.05 * np.sin(k_ / n * 2 * math.pi * 3 + rnd.uniform(0, 6)) + 0.03 * np.sin(k_ / n * 2 * math.pi * 7 + rnd.uniform(0, 6)))
    for _ in range(tears):
        c = rnd.uniform(0, n)
        L = L * (1.0 - tear * rnd.uniform(0.6, 1.2) * np.clip(1.0 - gap(c) / rnd.uniform(1.4, 2.6), 0, 1))
    L = L * (1.0 - rag * rnd.uniform(0, 1, n) ** 2)
    F_ = np.zeros((steps + 1, n), np.float32)
    v = np.linspace(0, 1, steps + 1)
    for i in range(folds):
        c = (i + rnd.uniform(0.0, 1.0)) / folds * n
        w = rnd.uniform(1.0, 2.3)
        h, v0, drift = rnd.uniform(0.3, 1.0), rnd.choice((0.0, 0.15, 0.3, 0.5)), rnd.uniform(-2.6, 2.6)
        for j in range(steps + 1):
            F_[j] = np.maximum(F_[j], h * np.exp(-(gap(c + drift * v[j]) / w) ** 2) * np.clip((v[j] - v0) / 0.3 + 0.12, 0, 1) * (0.35 + 0.65 * v[j]))
    rows, norms = [P], [D.copy()]
    free = np.zeros(n, bool)
    H = D.copy()
    st = (L / steps)[:, None]
    for j in range(steps):
        N = flesh.grad(P)
        want = D * out + _v(0, 0, -1)
        t = want - N * (want * N).sum(1, keepdims=True)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
        S, Ns = flesh.snap(P + t * st, lift)
        free |= Ns[:, 2] < -0.05
        fall = H * swing + _v(0, 0, -1)
        fall /= np.linalg.norm(fall, axis=1, keepdims=True)
        Q = P + fall * st
        sd = flesh.sdf(Q)
        Q = Q + flesh.grad(Q) * np.clip(lift - sd, 0, 0.05)[:, None]
        new = np.where(free[:, None], Q, S)
        a, b = np.roll(new, 1, 0), np.roll(new, -1, 0)        # the weave: a strand keeps near its neighbours
        if not closed:
            a[0], b[-1] = new[0], new[-1]
        new = new * 0.6 + (a + b) * 0.2
        if floor is not None:
            new[:, 2] = np.maximum(new[:, 2], floor)
        h = np.where(free[:, None], H, Ns) * _v(1, 1, 0)
        ln = np.linalg.norm(h, axis=1, keepdims=True)
        H = np.where(ln > 0.3, h / np.maximum(ln, 1e-6), H)
        P = new
        rows.append(P)
        norms.append(np.where(free[:, None], H, Ns))
    R, Nn = np.array(rows), np.array(norms)
    low = R - Nn * thick * 0.35              # the hollows' own level
    R = R + Nn * (depth * F_)[:, :, None]
    T = np.gradient(R, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=2, keepdims=True), 1e-6)
    a, b = np.roll(R, 1, 1), np.roll(R, -1, 1)
    if not closed:
        a[:, 0], b[:, -1] = R[:, 0], R[:, -1]
    W = np.linalg.norm(b - a, axis=2) * (0.5 if closed else 0.5) * over
    if not closed:
        W[:, 0] *= 1.6
        W[:, -1] *= 1.6
    side = np.cross(T, Nn)
    out_ = []
    for i in range(n):
        ds = []
        for j in range(steps + 1):
            w = max(min(float(W[j, i]), 0.07), thick)
            q = np.sqrt((w * side[j, i]) ** 2 + (thick * Nn[j, i]) ** 2 + (w * 0.8 * T[j, i]) ** 2)
            ds.append(tuple(max(float(c), thick) * (0.72 if j == steps else 1.0) for c in q))
        out_.append(PD.limb([tuple(p) for p in R[:, i]], ds, blend=blend))
    step = np.linalg.norm(np.diff(R, axis=0), axis=2)
    for j in range(2, steps + 1):           # the weft: a band across the strands at every step, so no gap opens where they part
        B_ = low[j] + (R[j] - low[j]) * (0.12 if j < steps else 0.8)
        ds = []
        for i in range(n):
            e = float(step[j - 1, i]) * (1.5 if j < steps else 0.9)
            q = np.sqrt((e * T[j, i]) ** 2 + (thick * 0.9 * Nn[j, i]) ** 2 + (e * 0.7 * side[j, i]) ** 2)
            ds.append(tuple(max(float(c), thick * 0.9) for c in q))
        pts = [tuple(p) for p in B_]
        if closed:
            pts, ds = pts + [pts[0]], ds + [ds[0]]
        for i in range(0, len(pts) - 1, 16):
            if len(pts[i:i + 17]) > 1:
                out_.append(PD.limb(pts[i:i + 17], ds[i:i + 17], blend=blend))
    if rim:
        hem = [tuple(p) for p in R[-1]]
        if closed:
            hem.append(hem[0])
        for i in range(0, len(hem) - 1, 16):
            out_.append(PD.limb(hem[i:i + 17], rim, blend=0.004))
    return out_, R


def bands(a, b, r0, r1, t0=0.0, t1=1.0, pitch=0.026, seed=0, thick=0.011, tilt=0.012, back=(0.0, 1.0, 0.0), **kw):
    """Strips wound round a limb, each turn lapping the last."""
    rnd = np.random.default_rng(seed)
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    L = float(np.linalg.norm(b - a))
    n = max(2, int(L * (t1 - t0) / pitch))
    out = [FM.tube([(L * (t0 + (t1 - t0) * k / 3), r0 + (r1 - r0) * (t0 + (t1 - t0) * k / 3), r0 + (r1 - r0) * (t0 + (t1 - t0) * k / 3)) for k in range(4)], 0.02)]
    for k in range(n):
        t = t0 + (t1 - t0) * (k + 0.5) / n
        r = r0 + (r1 - r0) * t + rnd.uniform(0.0005, 0.0045)
        ph, tl = rnd.uniform(0, 360), tilt * rnd.uniform(0.6, 1.5) * (1 if k % 5 else -1)
        out.append(FM.ring(L * t, r, r, pitch * rnd.uniform(1.05, 1.35), thick, wave=lambda g, ph=ph, tl=tl: tl * math.cos(math.radians(g - ph)), blend=0.0012))
    return PD.group(out, blend=0.002, **FM.seat(tuple(a), Vector(b - a), back), **kw)


def rope(points, d=0.022, lay=None, closed=False):
    """A laid rope along points: two strands twisted round each other (groups to add)."""
    C, _ = _curve(points, [d] * len(points), step=14)
    seg = np.linalg.norm(np.diff(C, axis=0), axis=1)
    s = np.concatenate(([0.0], np.cumsum(seg)))
    lay = lay or d * 3.2
    n = max(6, int(s[-1] / (lay / 5)))
    out = []
    if closed:                          # a whole number of turns, so the strands meet
        lay = s[-1] / max(1, round(s[-1] / lay))
    u = np.linspace(0, s[-1], n)
    Q = np.stack([np.interp(u, s, C[:, k]) for k in range(3)], 1)
    T = np.gradient(Q, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    ref = _v(0.3, 0.2, 1.0) / 1.063
    A1 = np.cross(T, ref)
    A1 /= np.maximum(np.linalg.norm(A1, axis=1, keepdims=True), 1e-6)
    A2 = np.cross(T, A1)
    for ph in (0.0, math.pi):
        g = 2 * math.pi * u / lay + ph
        W = Q + (A1 * np.cos(g)[:, None] + A2 * np.sin(g)[:, None]) * d * 0.27
        pts = [tuple(p) for p in W]
        if closed:
            pts[-1] = pts[0]
        for i in range(0, len(pts) - 1, 24):          # in runs, so no one limb is too long
            out.append(PD.limb(pts[i:i + 25], d * 0.62, blend=0.0015))
    return out


def fist_at(fr, side, size, d=0.024):
    """A closed hand on nothing where a Frame's gripping hand is: (group options, thumb's end)."""
    J = fr.joints
    fa = J['wr_' + side] - J['el_' + side]
    hd = unit(fa)
    palm = fr._palm(side, hd)
    x = np.cross(-palm, hd)
    g = fr.grip.get(side, _v(0, 0, 1))
    up = g if g[2] >= 0 else -g
    return FM.hand_frame(tuple(J['wr_' + side]), Vector(hd), None, Vector(palm)), (1.0 if float(x @ up) > 0 else -1.0)


def hound_materials(tag, seed, hide, fur, rot=1.0):
    return dict(hide=G.skin(f'{tag}_hide', hide, windburn=0.0, dirt=0.5, rot=rot, seed=seed),
                fur=G.hair(f'{tag}_fur', fur, seed=seed + 1, flow='back'),
                guard=G.hair(f'{tag}_guard', _pale(fur, 1.35), seed=seed + 2, flow='back'),
                bone=G.cloth(f'{tag}_bone', color='#c2b79c', blood=0.25, mud=0.3, grime=0.7, kind='bone', seed=seed + 2),
                horn=G.leather(f'{tag}_horn', color='#352e26', blood=0.0, mud=0.3, seed=seed + 3, crackle=0.1, scuff_c='#5b5142'),
                gore=G.leather(f'{tag}_gore', color='#5a2322', blood=0.6, mud=0.0, seed=seed + 4, scuff_c='#7c3a34', crackle=0.5))


def _pale(h, k):
    h = h.lstrip('#')
    return '#' + ''.join(f'{min(255, int(int(h[i:i + 2], 16) * k)):02x}' for i in (0, 2, 4))
