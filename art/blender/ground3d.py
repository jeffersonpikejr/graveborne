"""Lay and render the ground: every battlefield sheet and march-map sheet, from small pieces modelled in 3D Builds.

    .bvenv/bin/python art/blender/ground3d.py                    # every sheet -> art/renders/ground/raw/<name>.png
    .bvenv/bin/python art/blender/ground3d.py heath map_hills    # just those
    .bvenv/bin/python art/blender/ground3d.py heath --draft      # a quick look: fewer samples, half size
    .bvenv/bin/python art/blender/ground3d.py --parts            # build the pieces and stop
    .bvenv/bin/python art/blender/ground3d.py --pieces out.png mud_1 tuft_1    # look at pieces by themselves

art/tools/ground.py is the way to make the shipped sheets: it calls this, then grades and writes them.

A sheet is SPAN (8) tiles square. Its pieces (gb/forms_ground.py, art/builds/ground) are laid by the hundred: mud first,
patch over patch, then the sods, then what lies and grows on them, each seated on the height of what is below it. A piece
near an edge is laid again one sheet over, colours that run across pieces are read from noise and pictures that wrap,
and the picture is taken a little past the edge on every side (PAD), so the sheet joins itself on both axes: ground.py
fades each edge into the other's overlap. The camera looks straight down; the light is the house rig's, from the
viewer's lower left, brought lower so that flat ground shows its relief.
"""
import argparse
import math
import os
import random
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools')]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from gb import b3d, forms_ground as F, mat, pd as PD, rig  # noqa: E402
from ground import fbm, norm, smooth  # noqa: E402

SPAN = 8.0
PX = 1024
PAD = 32                    # pixels rendered past each edge
CELL = SPAN / PX
RAW = os.path.normpath(os.path.join(HERE, '..', 'renders', 'ground', 'raw'))
FAMILY = F.FAMILY

# ================================================================ the pieces: name -> (shapes from a Random, detail, blend, wear)
PARTS = {}


def _set(stem, n, fn, detail=0.004, blend=0.01, wear=0.012):
    for k in range(1, n + 1):
        PARTS[f'{stem}_{k}'] = (fn, detail, blend, wear)


_set('mud', 5, lambda r: F.mud(r, prints=r.randint(2, 5), hoofs=r.randint(0, 3), ruts=r.randint(0, 2)), 0.0065, 0.012, 0.016)
_set('pack', 4, lambda r: F.pack(r), 0.0065, 0.008, 0.014)
_set('craze', 3, lambda r: F.craze(r), 0.005, 0.003, 0.012)
_set('clod', 4, lambda r: F.clod(r, 0.1), 0.0032, 0.004, 0.009)
_set('sod', 5, lambda r: F.sod(r, 0.34 * r.uniform(0.9, 1.1)), 0.0045, 0.01, 0.012)
_set('moss', 3, lambda r: F.moss(r), 0.0035, 0.005, 0.01)
_set('pebble', 5, lambda r: F.pebble(r, 0.07), 0.0026, 0.004, 0.008)
_set('shard', 6, lambda r: F.shard(r, 0.12, r.uniform(0.45, 0.75)), 0.003, 0.004, 0.009)
_set('slate', 3, lambda r: F.slate(r), 0.0042, 0.004, 0.011)
_set('tuft', 5, lambda r: F.tuft(r), 0.0028, 0.002, 0.008)
_set('rank', 3, lambda r: F.tuft(r, 74, (0.08, 0.22), 0.0128, 0.09), 0.0034, 0.002, 0.009)
_set('lawn', 4, lambda r: F.lawn(r), 0.0028, 0.002, 0.007)
_set('straw', 3, lambda r: F.straw(r), 0.0028, 0.002, 0.007)
_set('rosette', 3, lambda r: F.rosette(r), 0.0028, 0.002, 0.007)
_set('bracken', 3, lambda r: F.bracken(r), 0.0032, 0.002, 0.007)
_set('duckweed', 3, lambda r: F.duckweed(r), 0.0032, 0.001, 0.006)
_set('leaf', 3, lambda r: F.leaf(r, 0.06, 2), 0.0022, 0.001, 0.005)
_set('oval', 2, lambda r: F.leaf(r, 0.05, 0, 0.46), 0.0022, 0.001, 0.005)
_set('twig', 4, lambda r: F.twig(r), 0.0026, 0.003, 0.006)
_set('needles', 3, lambda r: F.needles(r), 0.0026, 0.0008, 0.006)
_set('root', 4, lambda r: F.root(r, r.uniform(1.0, 1.7), r.uniform(0.08, 0.12)), 0.0055, 0.012, 0.014)
PARTS['bone_1'] = (lambda r: F.bone(r, 'long'), 0.0026, 0.004, 0.007)
PARTS['bone_2'] = (lambda r: F.bone(r, 'rib', 0.15), 0.0026, 0.003, 0.007)
PARTS['bone_3'] = (lambda r: F.bone(r, 'small', 0.12), 0.0024, 0.003, 0.006)
PARTS['nail_1'] = (lambda r: F.nail(r), 0.0018, 0.002, 0.004)
BOARDS = (1.6, 1.9, 2.2, 2.5, 2.8, 3.1)
for _k, _L in enumerate(BOARDS):
    PARTS[f'board_{_k + 1}'] = (lambda r, L=_L: F.board(r, L), 0.0055, 0.004, 0.01)
FLAGS = (0.46, 0.52, 0.58, 0.63, 0.68, 0.72, 0.76, 0.8, 0.84, 0.88, 0.93, 0.98, 1.04, 1.1)
for _k, _w in enumerate(FLAGS):
    PARTS[f'flag_{_k + 1}'] = (lambda r, w=_w, k=_k: F.flag(r, w - 0.028, 0.472, crack=(k % 3 == 1) * 1.0), 0.0045, 0.004, 0.011)
for _x in (0, 1):
    for _y in (0, 1):
        PARTS[f'crust_{_x}{_y}'] = (lambda r, x=_x, y=_y: F.crust(5, x, y), 0.0085, 0.004, 0.02)
_set('ripples', 4, lambda r: F.ripples(r), 0.009, 0.03, 0.02)
_set('hill', 4, lambda r: F.hill(r), 0.0075, 0.05, 0.02)
_set('peak', 4, lambda r: F.peak(r, ridges=r.randint(4, 6)), 0.008, 0.03, 0.022)
_set('fir', 4, lambda r: F.fir(r), 0.0045, 0.004, 0.012)
_set('crown', 3, lambda r: F.crown(r), 0.005, 0.012, 0.014)
_set('field', 3, lambda r: F.field(r, r.uniform(0.7, 1.0), r.uniform(0.45, 0.65)), 0.005, 0.006, 0.012)
_set('hedge', 2, lambda r: F.hedge(r), 0.0045, 0.012, 0.012)
_set('hut', 2, lambda r: F.hut(r), 0.0032, 0.004, 0.009)


def rand(name):
    return random.Random(zlib.crc32(name.encode()))


def build(names, extra=None):
    """Write the named pieces and build in 3D Builds what changed, four at a time. extra: {name: Sculpt} beside PARTS."""
    todo = []
    for n in names:
        s = (extra or {}).get(n)
        if s is None:
            fn, detail, blend, _ = PARTS[n]
            s = PD.Sculpt(FAMILY, n, blend=blend, detail=detail, color='#6b6352', title='ground: ' + n.replace('_', ' '))
            s.add(*fn(rand(n)))
        s.write()
        todo.append(n)
    t = time.time()

    bad = []

    def one(n):
        try:
            return b3d.export(FAMILY, [n])
        except RuntimeError as e:
            bad.append(str(e))
            return []
    with ThreadPoolExecutor(4) as ex:
        done = [d for ds in ex.map(one, todo) for d in ds]
    if bad:
        sys.exit('\n'.join(bad))
    if done:
        print(f'[build] {len(done)} pieces in {time.time() - t:.0f}s: {" ".join(done)}', flush=True)


# ================================================================ the stage
def stage(res=PX + 2 * PAD, samples=64, key=3.4, low=0.66, dome=(0.20, 0.205, 0.22), glow=1.0, exposure=0.2, wide=SPAN * (PX + 2 * PAD) / PX, centre=(4.0, 4.0)):
    """The house light on flat ground, seen from straight above. low: the key's height over its reach (the house's own is
    1.4: overhead; ground needs it lower). glow: how much brighter the sky is on the key's side, which is what water shows."""
    rig.reset()
    rig.render_settings(res=res, samples=samples, view='AgX', look='AgX - High Contrast', exposure=exposure)
    sc = bpy.context.scene
    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = 'RGB'
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    tc, dot, mp = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeVectorMath'), N.new('ShaderNodeMapRange')
    dot.operation = 'DOT_PRODUCT'
    q = np.array((-0.62, -0.62, 0.48))
    dot.inputs[1].default_value = tuple(q / np.linalg.norm(q))
    L.new(tc.outputs['Generated'], dot.inputs[0])
    mp.inputs['From Min'].default_value, mp.inputs['From Max'].default_value = 0.42, 1.0
    L.new(dot.outputs['Value'], mp.inputs['Value'])
    mx = N.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    L.new(mp.outputs['Result'], next(s for s in mx.inputs if s.identifier == 'Factor_Float'))
    next(s for s in mx.inputs if s.identifier == 'A_Color').default_value = (*dome, 1.0)
    next(s for s in mx.inputs if s.identifier == 'B_Color').default_value = (*(c * (1.0 + 2.6 * glow) for c in dome), 1.0)
    L.new(next(s for s in mx.outputs if s.identifier == 'Result_Color'), N['Background'].inputs['Color'])
    rig._sun('key', (-0.50, -0.55, low * 0.743), key, (1.0, 0.96, 0.89), 9)
    rig._sun('fill', (0.90, 0.35, 0.60), 0.3, (0.55, 0.65, 0.92), 40)
    cd = bpy.data.cameras.new('above')
    cd.type, cd.ortho_scale, cd.clip_start, cd.clip_end = 'ORTHO', wide, 0.01, 60.0
    cam = bpy.data.objects.new('above', cd)
    sc.collection.objects.link(cam)
    cam.location = (*centre, 20.0)
    sc.camera = cam
    return sc


def picture(name, a):
    """A numpy field (row 0 = the sheet's north edge, as in an image) as a Blender picture."""
    n = a.shape[0]
    im = bpy.data.images.new(name, n, n, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = np.asarray(a, np.float32)[::-1, :, None]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


# ================================================================ the sheet
def _tree():
    """Geometry nodes that set a piece down on every point, turned and sized by the point's own numbers."""
    ng = bpy.data.node_groups.new('lay', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ob = ng.interface.new_socket('Piece', in_out='INPUT', socket_type='NodeSocketObject')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    oi, ip, er = N.new('GeometryNodeObjectInfo'), N.new('GeometryNodeInstanceOnPoints'), N.new('FunctionNodeEulerToRotation')
    oi.inputs['As Instance'].default_value = True
    rot, scl = N.new('GeometryNodeInputNamedAttribute'), N.new('GeometryNodeInputNamedAttribute')
    for nd, nm in ((rot, 'rot'), (scl, 'scl')):
        nd.data_type = 'FLOAT_VECTOR'
        nd.inputs['Name'].default_value = nm
    L.new(gi.outputs['Geometry'], ip.inputs['Points'])
    L.new(gi.outputs['Piece'], oi.inputs['Object'])
    L.new(oi.outputs['Geometry'], ip.inputs['Instance'])
    L.new(rot.outputs['Attribute'], er.inputs[0])
    L.new(er.outputs[0], ip.inputs['Rotation'])
    L.new(scl.outputs['Attribute'], ip.inputs['Scale'])
    L.new(ip.outputs[0], go.inputs[0])
    return ng, ob.identifier


class Sheet:
    def __init__(self, name, seed, samples=64, res=None, extra=None, **st):
        self.name = name
        self.rng = np.random.default_rng(seed)
        mat._CACHE.clear()                  # a new scene: the last one's materials are gone
        stage(samples=samples, res=res or PX + 2 * PAD, **st)
        self.tree, self.sock = _tree()
        self.H = np.full((PX, PX), -0.12, np.float32)           # the height of what is laid so far
        self.grids, self.extra, self.n = {}, extra or {}, 0

    # ---- fields
    def fbm(self, *a, **k):
        return fbm(self.rng, *a, **k)

    def at(self, a, P):
        """A field's value under each point (x, y in tiles)."""
        i = np.floor(P[:, 0] / CELL).astype(int) % PX
        j = (PX - 1 - np.floor(P[:, 1] / CELL).astype(int)) % PX
        return a[j, i]

    # ---- where things go
    def grid(self, step, jitter=0.35):
        """Points that cover the whole sheet, `step` apart, shaken."""
        n = int(round(SPAN / step))
        s = SPAN / n
        g = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + 0.5
        g = g + (np.floor(g[:, 1:2]) % 2) * np.array([[0.5, 0.0]])
        return np.mod((g + self.rng.uniform(-jitter, jitter, g.shape)) * s, SPAN)

    def scatter(self, n, where=None, gap=0.0, flock=None):
        """n random points, likelier where the field `where` (0..1) is high, none within `gap` of another. flock: (how many
        to a cluster, its radius)."""
        out = np.zeros((0, 2))
        cell = {}
        tries = 0
        while len(out) < n and tries < 60:
            tries += 1
            P = self.rng.uniform(0, SPAN, (n * 2, 2))
            if flock:
                P = np.repeat(P[:max(1, n * 2 // flock[0])], flock[0], 0)
                P = np.mod(P + self.rng.normal(0, flock[1] * 0.6, P.shape), SPAN)
            if where is not None:
                P = P[self.rng.random(len(P)) < self.at(where, P)]
            if gap:
                keep = []
                for p in P:
                    k = (int(p[0] / gap), int(p[1] / gap))
                    m = int(SPAN / gap)
                    near = (q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in cell.get(((k[0] + dx) % m, (k[1] + dy) % m), ()))
                    if all(np.hypot(*(np.mod(p - q + SPAN / 2, SPAN) - SPAN / 2)) > gap for q in near):
                        cell.setdefault((k[0] % m, k[1] % m), []).append(p)
                        keep.append(p)
                P = np.array(keep).reshape(-1, 2)
            out = np.concatenate([out, P])
        return out[:n]

    # ---- laying
    def _grid_of(self, name):
        """A piece's own height map, from its mesh."""
        if name not in self.grids:
            with np.load(os.path.join(b3d.STL, FAMILY, name + '.npz')) as z:
                Vv, Ff = z['v'] * 0.001, z['f']
            c = (Vv[Ff].mean(1), (Vv[Ff[:, 0]] + Vv[Ff[:, 1]]) / 2)
            P = np.concatenate([Vv, *c])
            R = float(np.abs(P[:, :2]).max()) + CELL
            m = int(math.ceil(R / CELL))
            g = np.full((2 * m + 1, 2 * m + 1), -9.0, np.float32)
            ij = np.round(P[:, :2] / CELL).astype(int) + m
            np.maximum.at(g, (np.clip(ij[:, 1], 0, 2 * m), np.clip(ij[:, 0], 0, 2 * m)), P[:, 2].astype(np.float32))
            for _ in range(2):          # a mesh coarser than the grid leaves holes
                nb = np.maximum.reduce([np.roll(g, s, a) for a in (0, 1) for s in (1, -1)])
                g = np.where(g < -8, nb, g)
            self.grids[name] = (g, m, R)
        return self.grids[name]

    def _raise(self, name, P, yaw, scale, z):
        """Add laid pieces to the sheet's height."""
        g, m, R = self._grid_of(name)
        for p, a, s, zz in zip(P, yaw, scale, z):
            k = int(math.ceil(R * float(max(s[0], s[1])) / CELL))
            cx, cy = p[0] / CELL, p[1] / CELL
            xs, ys = np.arange(int(cx) - k, int(cx) + k + 1), np.arange(int(cy) - k, int(cy) + k + 1)
            X, Y = np.meshgrid((xs + 0.5 - cx) * CELL, (ys + 0.5 - cy) * CELL)
            c, sn = math.cos(a), math.sin(a)
            u, v = (X * c + Y * sn) / s[0], (-X * sn + Y * c) / s[1]
            iu, iv = np.round(u / CELL).astype(int) + m, np.round(v / CELL).astype(int) + m
            ok = (iu >= 0) & (iv >= 0) & (iu <= 2 * m) & (iv <= 2 * m)
            h = np.where(ok, g[np.clip(iv, 0, 2 * m), np.clip(iu, 0, 2 * m)] * s[2] + zz, -9.0)
            J, I = np.meshgrid((PX - 1 - ys) % PX, xs % PX, indexing='ij')
            self.H[J, I] = np.maximum(self.H[J, I], h)

    def lay(self, names, mat, P, scale=(0.85, 1.15), yaw=None, tilt=0.0, z=0.0, sink=0.0, seat=True, land=False, flat=None, dry=None, mirror=True,
            hidden=False, slope=False):
        """Set pieces down at points: a random one of `names` each. scale: a range, or one (x, y, z) for each point; yaw: degrees,
        one for each, or (mean, spread); z: added height, one or for each; seat: on what lies there (else on z = 0);
        land: they raise the ground for what comes after; dry: how many of them (a share, or one for each) are dead."""
        names = [names] if isinstance(names, str) else list(names)
        build(names, self.extra)
        n = len(P)
        if not n:
            return
        r = self.rng
        pick = r.integers(0, len(names), n)
        if yaw is None:
            yw = r.uniform(0, 2 * math.pi, n)
        elif isinstance(yaw, tuple):
            yw = np.radians(r.normal(yaw[0], yaw[1], n))
        else:
            yw = np.radians(np.broadcast_to(np.asarray(yaw, float), n))
        if isinstance(scale, tuple) and np.ndim(scale[0]) == 0:
            S = np.repeat(r.uniform(scale[0], scale[1], n)[:, None], 3, 1)
        else:
            S = np.asarray(scale, float).reshape(-1, 3) * np.ones((n, 3))
        if flat is not None:
            S = S * np.array([1, 1, flat])
        base = self.at(self.H, P) if seat else np.zeros(n)
        Z = base + np.broadcast_to(np.asarray(z, float), n) - sink * S[:, 2]
        T = np.radians(r.normal(0, tilt, (n, 2))) if tilt else np.zeros((n, 2))
        if slope:
            gx, gy = (self.at(self.H, np.mod(P + d, SPAN)) - self.at(self.H, np.mod(P - d, SPAN)) for d in (np.array([0.03, 0]), np.array([0, 0.03])))
            wx, wy = np.arctan(gx / 0.06), np.arctan(gy / 0.06)     # leaned with the ground, in the piece's own axes
            T[:, 0] += np.clip(-wx * np.sin(yw) + wy * np.cos(yw), -0.6, 0.6)
            T[:, 1] += np.clip(-(wx * np.cos(yw) + wy * np.sin(yw)), -0.6, 0.6)
        num = r.random((n, 3)).astype(np.float32)
        if dry is not None:
            num[:, 2] = (r.random(n) < dry) if np.ndim(dry) == 0 else dry
        else:
            num[:, 2] = 0.0
        for k, nm in enumerate(names):
            q = pick == k
            if not q.any():
                continue
            if land:
                self._raise(nm, P[q], yw[q], S[q], Z[q])
            if hidden:
                continue
            _, _, R = self._grid_of(nm)
            self._points(nm, mat, np.c_[P[q], Z[q]], np.c_[T[q], yw[q]], S[q], num[q], R * float(S[q].max()) + 0.26)

    def _points(self, nm, mat, P, rot, S, num, reach):
        idx, off = [], []
        for ox in (-SPAN, 0.0, SPAN):
            for oy in (-SPAN, 0.0, SPAN):
                X, Y = P[:, 0] + ox, P[:, 1] + oy
                k = np.nonzero((X > -reach) & (X < SPAN + reach) & (Y > -reach) & (Y < SPAN + reach))[0]
                idx.append(k)
                off.append(np.tile([ox, oy, 0.0], (len(k), 1)))
        idx, off = np.concatenate(idx), np.concatenate(off)
        src = b3d.load(FAMILY, nm, mat, name=f'{nm}.{self.n}', smooth=62.0, wear=PARTS[nm][3] if nm in PARTS else self.extra[nm].wear)
        src.hide_render = True
        me = bpy.data.meshes.new('points')
        me.vertices.add(len(idx))
        me.vertices.foreach_set('co', (P[idx] + off).astype(np.float32).ravel())
        for nme, typ, a in (('rot', 'FLOAT_VECTOR', rot), ('scl', 'FLOAT_VECTOR', S)):
            me.attributes.new(nme, typ, 'POINT').data.foreach_set('vector', a[idx].astype(np.float32).ravel())
        for j, nme in enumerate(('shade', 'pick', 'dry')):
            me.attributes.new(nme, 'FLOAT', 'POINT').data.foreach_set('value', num[idx, j])
        ob = bpy.data.objects.new(f'lay.{nm}.{self.n}', me)
        bpy.context.scene.collection.objects.link(ob)
        md = ob.modifiers.new('lay', 'NODES')
        md.node_group = self.tree
        md[self.sock] = src
        self.n += 1

    def level(self, mat, z):
        """A flat sheet of something (standing water) at a height."""
        s = 9.5
        me = bpy.data.meshes.new('level')
        me.from_pydata([(-0.75, -0.75, z), (s, -0.75, z), (s, s, z), (-0.75, s, z)], [], [(0, 1, 2, 3)])
        me.materials.append(mat)
        ob = bpy.data.objects.new('level', me)
        bpy.context.scene.collection.objects.link(ob)
        self.H = np.maximum(self.H, z)
        return ob

    def surface(self, mat, h, name='surface', wear=0.05):
        """The sheet's own height field `h` (tiles) as one fine mesh, for water and far country: it wraps because h does.
        wear: over what width (tiles) its crests and folds are measured, for the materials to wear and to fill."""
        n = PX // 2
        q = 24
        a = np.pad(h[::-1][::2, ::2], ((q, q + 1), (q, q + 1)), mode='wrap')
        m = a.shape[0]
        x = (np.arange(m) - q + 0.25) * (SPAN / n)
        X, Y = np.meshgrid(x, x)
        me = bpy.data.meshes.new(name)
        me.vertices.add(m * m)
        me.vertices.foreach_set('co', np.stack([X, Y, a], -1).astype(np.float32).ravel())
        i = (np.arange(m - 1)[:, None] * m + np.arange(m - 1)[None, :]).ravel()
        f = np.stack([i, i + 1, i + m + 1, i + m], 1).astype(np.int32)
        me.loops.add(f.size)
        me.loops.foreach_set('vertex_index', f.ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32))
        me.update(calc_edges=True)
        me.shade_smooth()
        e = np.pad((-hollow(h, wear / CELL))[::-1][::2, ::2], ((q, q + 1), (q, q + 1)), mode='wrap')
        me.attributes.new('relief', 'FLOAT', 'POINT').data.foreach_set('value', np.clip(0.5 + 0.12 * e / wear, 0.01, 1.0).astype(np.float32).ravel())
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def shoot(self, suffix=''):
        os.makedirs(RAW, exist_ok=True)
        path = os.path.join(RAW, self.name + suffix + '.png')
        t = time.time()
        rig.render(path)
        print(f'[render] {self.name}{suffix}: {time.time() - t:.0f}s, {self.n} kinds laid -> {os.path.relpath(path)}', flush=True)
        return path


def some(stem, *ks):
    return [f'{stem}_{k}' for k in (ks or [k for k in range(1, 20) if f'{stem}_{k}' in PARTS])]


def blur(H, r):
    """A field smoothed over r pixels; it wraps."""
    q = np.fft.fftfreq(PX) * PX
    k = np.exp(-(q[:, None] ** 2 + q[None, :] ** 2) * (2 * np.pi * r / PX) ** 2 / 2)
    return np.real(np.fft.ifft2(np.fft.fft2(H) * k)).astype(np.float32)


def hollow(H, r=9):
    """How far each place lies below the ground round it, over about r pixels (tiles)."""
    return blur(H, r) - H


def quantile_mask(v, share, soft):
    """1 over the highest `share` of a field, with an edge `soft` wide."""
    t = float(np.quantile(v, 1.0 - share))
    return smooth(t - soft, t + soft, v)


# ================================================================ the open ground
def earth(s, soil, turf=None, turf_amt=0.5, base='mud', base_step=0.8, base_size=(0.95, 1.2), grass=None, grass_n=1100, lawn_n=700, straw=None, straw_n=120, rosette_n=0,
          stone=None, pebble_n=150, shard_n=30, clod_n=160, sod_n=170, wet_amt=0.0, water=None, dry=0.12, wind=18.0, roll=0.05, rank_n=0, craze_n=0,
          craze_mat=None, moss_n=0, moss_mat=None, pools=0.1, weed=None, weed_n=0, fine=1.0):
    """Open ground: churned mud, patch over patch; sods on what the wear has left; grass on the sods, down the wind; stones and
    clods in the bare places. soil/turf/grass/stone: functions of the masks that give the materials."""
    big, mid = s.fbm(2.6, 1, 14), s.fbm(2.0, 6, 70)
    tf = big * 0.72 + mid * 0.28
    gm = quantile_mask(tf, turf_amt, 0.03)              # where turf lies
    core = quantile_mask(tf, turf_amt * 0.86, 0.03)
    bare = 1.0 - quantile_mask(tf, min(0.98, turf_amt * 1.12), 0.03)
    land = (s.fbm(2.4, fine, 9 * fine) - 0.5) * 2 * roll        # fine: how small its hollows run
    green = picture('green', gm)
    P = s.grid(base_step)
    # the base goes down twice over: once hidden, to know the hollows its colours need
    st = s.rng.bit_generator.state
    s.lay(some(base), None, P, base_size, z=s.at(land, P), seat=False, land=True, hidden=True, tilt=1.2)
    wet = None
    if wet_amt:
        low = -blur(s.H, 10)
        wet = picture('wet', quantile_mask(hollow(s.H, 40) + 0.35 * hollow(land.astype(np.float32), 90) if not water else low, wet_amt, 0.01))
    s.rng.bit_generator.state = st
    s.H[:] = -0.12
    dirt = soil(green, wet)
    s.lay(some(base), dirt, P, base_size, z=s.at(land, P), seat=False, land=True, tilt=1.2)
    if craze_n:
        s.lay(some('craze'), craze_mat or dirt, s.scatter(craze_n, bare, gap=0.55), (0.8, 1.15), sink=-0.012, land=True)
    shore = None
    if water:
        z = float(np.quantile(blur(s.H, 3), pools))
        shore = smooth(z + 0.004, z - 0.03, blur(s.H, 6))           # 1 out on the water
        gm, core, bare = gm * (1 - shore), core * (1 - smooth(0.0, 0.5, shore)), bare * (1 - shore)
        s.level(water, z)
        if weed_n:
            s.lay(some('duckweed'), weed, s.scatter(weed_n, smooth(0.05, 0.4, shore) * smooth(0.5, 0.62, mid + 0.25 * (1 - shore)), flock=(6, 0.3)), (0.5, 1.3), sink=-0.002)
    if turf:
        P = s.scatter(sod_n, core, gap=0.24)
        s.lay(some('sod'), turf(green, wet), P, (0.6, 1.15), z=0.0, sink=0.012, land=True, flat=0.85, tilt=2)
    if moss_n:
        s.lay(some('moss'), moss_mat, s.scatter(moss_n, np.clip(gm * 0.8 + 0.12, 0, 1), flock=(3, 0.2)), (0.6, 1.3), sink=0.01, slope=True)
    if clod_n:
        s.lay(some('clod'), dirt, s.scatter(clod_n, bare * 0.95 + 0.03, flock=(4, 0.24)), (0.25, 0.85), tilt=30, sink=0.01)
    if stone:
        s.lay(some('pebble'), stone, s.scatter(pebble_n, bare * 0.85 + 0.1, flock=(3, 0.3)), (0.35, 1.0), tilt=14, sink=0.012)
        if shard_n:
            s.lay(some('shard'), stone, s.scatter(shard_n, bare * 0.85 + 0.1, flock=(3, 0.4)), (0.4, 1.1), tilt=14, sink=0.02)
    if rosette_n:
        s.lay(some('rosette'), grass, s.scatter(rosette_n, np.clip(gm * (1 - core * 0.6) + 0.08, 0, 1), gap=0.12), (0.7, 1.15), sink=-0.004, slope=True, dry=0.15)
    if grass:
        s.lay(some('lawn'), grass, s.scatter(lawn_n, np.clip(gm * 1.1 - 0.05, 0, 1), gap=0.06), (0.8, 1.2), yaw=(wind, 40), sink=0.004, dry=dry, slope=True)
        s.lay(some('tuft'), grass, s.scatter(grass_n, np.clip(gm * 1.1 - 0.05, 0, 1) * (0.35 + 0.65 * smooth(0.35, 0.6, mid)), gap=0.07), (0.55, 1.15), yaw=(wind, 45), sink=0.004, dry=dry)
        if rank_n:
            s.lay(some('rank'), grass, s.scatter(rank_n, core, gap=0.16), (0.7, 1.1), yaw=(wind, 40), sink=0.006, dry=dry)
    if straw:
        s.lay(some('straw'), straw, s.scatter(straw_n, np.clip(gm * 0.8 + 0.06, 0, 1), flock=(3, 0.25)), (0.7, 1.15), yaw=(wind, 26), sink=-0.012, slope=True)
    return gm, bare, core


def ground_soil(stops, green, pale, **k):
    return lambda g, wet: F.soil('soil', stops, pale, green=(g, green), wet=wet, **k)


def ground_turf(stops, pale, bare, **k):
    return lambda g, wet: F.turf('turf', stops, pale, bare=bare, **k)


def heath(s):
    """The common ground of the March: churned mud and coarse grass."""
    earth(s, ground_soil([(0.0, '#2f271b'), (0.5, '#4c4030'), (1.0, '#67583f')], [(0.0, '#2c2d1d'), (0.5, '#43442a'), (1.0, '#575638')], '#8c7b5e'),
          ground_turf([(0.0, '#282a1c'), (0.5, '#3f412a'), (1.0, '#565839')], '#74734f', '#4a3f2e'), 0.5,
          grass=F.grown('grass', '#282b1f', '#4b4e31', '#77764e', dead='#756a48', dry='#76704a'),
          straw=F.litter('straw', ['#6a6345', '#5f573d', '#736c4e']), straw_n=80,
          stone=F.rock('stone', [(0.0, '#48433a'), (1.0, '#6c665a')], '#8f8979', soiled=('#3e3322', 0.02)), rosette_n=60, wet_amt=0.12)


def forest(s):
    """Under trees: needle mould and fallen leaves, roots, moss, bracken where the light gets in."""
    dirt = [(0.0, '#201b13'), (0.5, '#352d20'), (1.0, '#493f2d')]
    moss = F.turf('moss', [(0.0, '#1c2214'), (0.5, '#303a20'), (1.0, '#47522e')], '#5f6a3c')
    fern = F.grown('fern', '#1e231a', '#363f2a', '#525a3c', dead='#544330', dry='#4b4731', h=0.05)
    gm, bare, core = earth(s, ground_soil(dirt, [(0.0, '#1f2417'), (0.5, '#323a22'), (1.0, '#434b2c')], '#6b5a42', grit=0.15),
                           ground_turf([(0.0, '#1c2214'), (0.5, '#2f3920'), (1.0, '#45502d')], '#5c663a', '#3a2e20'), 0.46,
                           grass=fern, grass_n=150, lawn_n=420, clod_n=60, sod_n=150, stone=F.rock('stone', [(0.0, '#3b372f'), (1.0, '#5a564b')], '#7b7667',
                           soiled=('#2d2418', 0.03), moss=('#39431f', 0.6)), pebble_n=60, shard_n=34, moss_n=380, moss_mat=moss, rosette_n=0, dry=0.2)
    s.lay(some('root'), F.timber('root', [(0.0, '#2b2219'), (0.5, '#43372a'), (1.0, '#5a4b3a')], '#7a6a55', axis='X', mud='#2d2418'), s.scatter(17, gap=1.1), (0.7, 1.1), sink=0.012, land=True)
    s.lay(some('needles'), F.litter('needles', ['#473d2a', '#3c3428', '#524731', '#332c22']), s.scatter(700, np.clip(bare + 0.12, 0, 1), gap=0.09), (0.9, 1.5), sink=-0.002, slope=True)
    fallen = F.litter('leaves', ['#4f4430', '#584b35', '#423a2b', '#565138', '#393425', '#4d3f2e'], vary=0.4)
    s.lay(some('leaf') + some('oval'), fallen, s.scatter(1500, np.clip(bare * 0.8 + 0.2, 0, 1), flock=(5, 0.3)), (0.75, 1.35), sink=-0.004, tilt=14, slope=True)
    s.lay(some('twig'), F.timber('twig', [(0.0, '#2f261c'), (1.0, '#5a4c3b')], '#7b6b56', axis='X'), s.scatter(120, flock=(2, 0.3)), (0.5, 1.15), sink=-0.006, tilt=3)
    s.lay(some('bracken'), F.grown('bracken', '#22261d', '#31372a', '#444a37', dead='#473c2c', dry='#403c2c', h=0.05, vary=0.2), s.scatter(34, np.clip(gm, 0, 1), gap=0.3, flock=(3, 0.5)), (0.6, 1.1), sink=-0.01, dry=0.35)


def marsh(s):
    """Sodden ground, the water standing in its hollows, rushes and rank grass."""
    green = [(0.0, '#22251a'), (0.5, '#373a26'), (1.0, '#4a4c31')]
    earth(s, ground_soil([(0.0, '#2b2a20'), (0.5, '#3e3c2d'), (1.0, '#504c38')], green, '#6b664a', grit=0.1),
          ground_turf([(0.0, '#22261b'), (0.5, '#383d27'), (1.0, '#4d5134')], '#666842', '#35301f'), 0.66, base_step=0.62, base_size=(0.72, 0.95),
          grass=F.grown('grass', '#2b2f22', '#42462c', '#5d5e3f', dead='#605939', dry='#59573a', vary=0.25), grass_n=760, lawn_n=900, rank_n=150,
          straw=F.litter('straw', ['#625d43', '#575238', '#6c6749']), straw_n=100, clod_n=70, sod_n=190,
          stone=F.rock('stone', [(0.0, '#3a3830'), (1.0, '#57544a')], '#77745f', soiled=('#2b271b', 0.03)), pebble_n=40, shard_n=8,
          wet_amt=0.2, water=F.pool('pool', '#2b353c', '#38434b'), pools=0.11, roll=0.12, fine=2.5, moss_n=140, moss_mat=F.turf('moss', [(0.0, '#262b18'), (1.0, '#4d5430')], '#666c3f'),
          weed=F.grown('weed', '#2c3120', '#3b4029', '#4b5033', h=0.006, thin=0.0), weed_n=36, dry=0.14)


def stony(s):
    """Scree and thin soil of the high places."""
    stone = F.rock('stone', [(0.0, '#4a453d'), (0.5, '#5f5a50'), (1.0, '#777164')], '#a09a8a', lichen=0.55, soiled=('#3f382b', 0.018), vary=0.34, warm=0.6)
    dirt = ground_soil([(0.0, '#2f2a22'), (0.5, '#4a4438'), (1.0, '#625b4c')], [(0.0, '#2e2f20'), (0.5, '#45462e'), (1.0, '#58583b')], '#8b8370', grit=0.6)
    gm, bare, core = earth(s, dirt, ground_turf([(0.0, '#2b2c1d'), (0.5, '#44452b'), (1.0, '#5b5b3a')], '#77754f', '#4b4233'), 0.24,
                           grass=F.grown('grass', '#2c2e20', '#545534', '#807d50', dead='#7d7350', dry='#7f7850'), grass_n=330, lawn_n=330, sod_n=70,
                           straw=F.litter('straw', ['#6f6849', '#625b42']), straw_n=60, stone=stone, pebble_n=1300, shard_n=700, clod_n=220, craze_n=26, wet_amt=0.0, roll=0.07)
    s.lay(some('slate'), stone, s.scatter(95, np.clip(bare + 0.05, 0, 1), gap=0.33), (0.6, 1.5), sink=0.012, tilt=3)
    s.lay(some('shard'), stone, s.scatter(420, bare, flock=(7, 0.28)), (0.3, 0.8), tilt=20, sink=0.01)


def dirt(s):
    """Trodden yard earth, grass only at its edges."""
    earth(s, ground_soil([(0.0, '#3a2f20'), (0.5, '#584a34'), (1.0, '#726146')], [(0.0, '#30301e'), (0.5, '#4a4a2d'), (1.0, '#5e5d3a')], '#96825f', grit=0.45),
          ground_turf([(0.0, '#2c2e1c'), (0.5, '#46482c'), (1.0, '#5e5f3b')], '#7c7a50', '#56482f'), 0.3, base='pack',
          grass=F.grown('grass', '#2d3020', '#50532f', '#6f6e48', dead='#6f6645', dry='#6f6744', vary=0.28), grass_n=420, lawn_n=520, sod_n=95,
          straw=F.litter('straw', ['#776d4b', '#6a6042', '#81774f']), straw_n=100, rosette_n=46,
          stone=F.rock('stone', [(0.0, '#524b3f'), (1.0, '#777060')], '#9a9380', soiled=('#4b3e29', 0.02)), pebble_n=420, shard_n=70, clod_n=170, craze_n=20, wet_amt=0.05, roll=0.04)


def ashen(s):
    """Blight-touched ground: the earth crazed and grey with a violet cast, the grass dead where it stands."""
    v = picture('stain', quantile_mask(s.fbm(2.6, 1, 10), 0.34, 0.16))
    dirt = ground_soil([(0.0, '#29252b'), (0.5, '#403b41'), (1.0, '#575157')], [(0.0, '#2b292a'), (0.5, '#433f3f'), (1.0, '#575250')], '#7c757c', grit=0.3, tint=(v, '#393241', 0.45))
    earth(s, dirt, ground_turf([(0.0, '#2b282d'), (0.5, '#423e44'), (1.0, '#575256')], '#736c70', '#3b363b'), 0.42, base='craze', base_step=0.62,
          grass=F.grown('grass', '#2b282c', '#4a454a', '#676066', dead='#5b534d', dry='#544a5a', vary=0.25), grass_n=620, lawn_n=520, sod_n=110,
          straw=F.litter('straw', ['#645f56', '#58534d', '#6d675d']), straw_n=100,
          stone=F.rock('stone', [(0.0, '#454149'), (1.0, '#676069')], '#89828b', soiled=('#302b33', 0.02)), pebble_n=280, shard_n=130, clod_n=230, dry=0.3, roll=0.05)
    s.lay(some('twig'), F.timber('burnt', [(0.0, '#131114'), (1.0, '#2e2a2d')], '#5a545a', axis='X'), s.scatter(80, flock=(2, 0.3)), (0.6, 1.3), sink=-0.006, tilt=3)


def grave(s):
    """Rank dark grass over turned earth, and what the earth gives back."""
    gm, bare, core = earth(s, ground_soil([(0.0, '#2c1f18'), (0.5, '#4a3529'), (1.0, '#654a39')], [(0.0, '#23281a'), (0.5, '#383e27'), (1.0, '#4a5033')], '#79684f'),
                           ground_turf([(0.0, '#20261a'), (0.5, '#363e25'), (1.0, '#4b5333')], '#646b42', '#42362a'), 0.62,
                           grass=F.grown('grass', '#22271b', '#434a2c', '#6a6e45', dead='#655c40', dry='#5e5c38'), grass_n=1000, lawn_n=800, rank_n=300, sod_n=190,
                           straw=F.litter('straw', ['#716b4a', '#5f583e', '#7b7454']), straw_n=90, rosette_n=50,
                           stone=F.rock('stone', [(0.0, '#4b483f'), (1.0, '#6c685c')], '#8d897a', soiled=('#352b20', 0.02)), pebble_n=140, shard_n=30, clod_n=620, wet_amt=0.05)
    s.lay(['bone_1', 'bone_2', 'bone_3'], F.rock('bone', [(0.0, '#6b6350'), (1.0, '#8a8068')], '#a59b80', soiled=('#352b20', 0.012), vary=0.2, edge=0.3), s.scatter(20, bare, gap=0.6), (0.75, 1.05), sink=0.002, tilt=5)
    s.lay(some('leaf') + some('oval'), F.litter('leaves', ['#4f3c26', '#5c4a2c', '#3f3323']), s.scatter(190, flock=(5, 0.35)), (0.7, 1.2), sink=-0.004, tilt=14, slope=True)


# ================================================================ laid floors, ways
def flagfloor(s):
    """A paved floor underground: courses of worn flags, some cracked, some sunk, grit and a little moss in the joints."""
    r = s.rng
    s.lay(some('pack'), F.soil('bed', [(0.0, '#1f1b15'), (0.5, '#332d23'), (1.0, '#453d30')], '#6b614e', grit=0.4), s.grid(0.8), (1.0, 1.2), z=-0.058, seat=False, land=True)
    joint = np.full((PX, PX), 0.0, np.float32)
    pick, at, sz, yaw, z = [], [], [], [], []
    rows = 16
    for j in range(rows):
        y = (j + 0.5) * SPAN / rows
        ws = []
        while sum(ws) < SPAN - 0.2:
            k = int(r.integers(0, len(FLAGS)))
            if (ws and abs(FLAGS[k] - ws[-1]) < 0.05) or sum(ws) + FLAGS[k] > SPAN + 0.25:
                if sum(ws) > SPAN - 0.42:
                    break
                continue
            ws.append(FLAGS[k])
            pick.append(k)
        f = SPAN / sum(ws)
        x = r.uniform(0, 1)
        joint[int((SPAN - y - 0.27) / CELL) % PX, :] = 1
        for w in ws:
            at.append(((x + w * f / 2) % SPAN, y))
            joint[int((SPAN - y - 0.25) / CELL):int((SPAN - y + 0.25) / CELL), int(x / CELL) % PX] = 1
            x += w * f
            sz.append((f * r.choice((-1, 1)), r.choice((-1.0, 1.0)), 1.0))
            yaw.append(r.normal(0, 0.35))
            z.append(-0.02 if r.random() < 0.09 else r.normal(0, 0.005))
    pick, at, sz, yaw, z = (np.array(a) for a in (pick, at, sz, yaw, z))
    stone = F.rock('flag', [(0.0, '#47433c'), (0.5, '#59554c'), (1.0, '#6b665b')], '#8b8576', laid=True, vary=0.27, warm=0.6, edge=0.4, cav=0.75, moss=('#3a3f24', 0.35), scale=0.8)
    build(some('flag'))
    for k in range(len(FLAGS)):
        q = pick == k
        if q.any():
            s.lay(f'flag_{k + 1}', stone, at[q], scale=sz[q], yaw=yaw[q], z=z[q], seat=False, land=True, tilt=0.45)
    near = np.clip(blur(joint, 2.2) * 6, 0, 1)
    grit = F.rock('grit', [(0.0, '#3b362d'), (1.0, '#5c564a')], '#7d7666', soiled=('#2b261d', 0.02))
    s.lay(some('pebble') + some('shard'), grit, s.scatter(430, near, flock=(4, 0.12)), (0.16, 0.5), sink=0.012, tilt=20)
    s.lay(some('clod'), grit, s.scatter(260, near, flock=(4, 0.15)), (0.14, 0.4), sink=0.01, tilt=30)
    s.lay(some('moss'), F.turf('moss', [(0.0, '#23281a'), (1.0, '#474d2e')], '#5c6140'), s.scatter(130, near * smooth(0.48, 0.62, s.fbm(2.4, 1, 9)), flock=(5, 0.2)), (0.3, 0.75), sink=0.012, flat=0.7)


def road(s):
    """A road: earth packed pale by feet and wheels, stones trodden in, a puddle or two."""
    green = [(0.0, '#5a4f3a'), (1.0, '#77694e')]
    stone = F.rock('stone', [(0.0, '#5f584b'), (0.5, '#736b5c'), (1.0, '#877e6d')], '#a69c88', soiled=('#65573f', 0.02), vary=0.26, edge=0.35)
    gm, bare, core = earth(s, ground_soil([(0.0, '#554933'), (0.5, '#716245'), (1.0, '#8a7857')], green, '#a7946f', grit=0.4, big=0.2, cav=0.6), None, 0.3, base='pack', stone=stone,
                           pebble_n=620, shard_n=60, clod_n=150, wet_amt=0.07, roll=0.05, straw=F.litter('straw', ['#83775a', '#766b4e']), straw_n=9, craze_n=6)
    s.lay(some('slate'), stone, s.scatter(60, gap=0.4), (0.5, 1.0), sink=0.034, tilt=1.5)
    s.lay(some('pebble'), stone, s.scatter(900, smooth(0.35, 0.6, s.fbm(2.2, 1, 12)), gap=0.05), (0.4, 1.1), sink=0.026)


def planks(s):
    """A bridge's deck: boards laid across the way, nailed, split and muddy. They run up the picture."""
    r = s.rng
    w = SPAN / 40
    at, sz, yaw, z, pick = [], [], [], [], []
    for i in range(40):
        ls = []
        while SPAN - sum(ls) > 0.8:
            left = SPAN - sum(ls)
            k = int(np.argmin([abs(left - L) for L in BOARDS])) if left < 3.3 else int(r.integers(0, len(BOARDS)))
            if 3.3 <= left and left - BOARDS[k] < 1.5:
                continue
            ls.append(BOARDS[k])
            pick.append(k)
        f = SPAN / sum(ls)
        y = r.uniform(0, 2)
        for L in ls:
            at.append(((i + 0.5) * w + r.normal(0, 0.0015), (y + L * f / 2) % SPAN))
            y += L * f
            sz.append((r.choice((-1, 1)) * r.uniform(0.965, 1.0), r.choice((-1, 1)) * (f - 0.008 / L), 1.0))
            yaw.append(r.normal(0, 0.12))
            z.append(r.normal(0, 0.006))
    pick, at, sz, yaw, z = (np.array(a) for a in (pick, at, sz, yaw, z))
    wood = F.timber('deck', [(0.0, '#4c4030'), (0.5, '#60513d'), (1.0, '#73634c')], '#9b8a6d', mud='#3f3423', vary=0.26, edge=0.4)
    s.level(F.grit_flat('void', '#040302'), -0.12)
    build(some('board'))
    for k in range(len(BOARDS)):
        q = pick == k
        if q.any():
            s.lay(f'board_{k + 1}', wood, at[q], scale=sz[q], yaw=yaw[q], z=z[q], seat=False, land=True)
    ends = []
    for (x, y), k, (_, sy, _) in zip(at, pick, sz):
        h = BOARDS[k] * abs(sy) / 2
        for e in (-1, 1):
            for q in (-0.045, 0.045):
                ends.append((np.mod(x + q + r.normal(0, 0.008), SPAN), np.mod(y + e * (h - 0.05) + r.normal(0, 0.008), SPAN)))
    s.lay('nail_1', F.rock('iron', [(0.0, '#1d1a17'), (1.0, '#3b2f24')], '#5c5348', rough=0.6), np.array(ends), (0.85, 1.15), tilt=8, sink=0.001)
    s.lay(some('clod'), F.soil('mud', [(0.0, '#352b1d'), (1.0, '#54462f')], '#75664a'), s.scatter(150, smooth(0.5, 0.7, s.fbm(2.4, 1, 9)), flock=(5, 0.3)), (0.12, 0.42), sink=0.012, flat=0.7)
    s.lay(some('leaf') + some('straw'), F.litter('blown', ['#5d4a2f', '#6d6142', '#4f3f2a']), s.scatter(40, flock=(2, 0.3)), (0.6, 1.0), sink=-0.006, tilt=6)


# ================================================================ water, mire, the drop, the stain
def mire(s):
    """Black standing water between hummocks of rotten turf, a scum of weed on it."""
    earth(s, ground_soil([(0.0, '#1c1c15'), (0.5, '#302f22'), (1.0, '#434030')], [(0.0, '#212418'), (0.5, '#373a24'), (1.0, '#4a4d30')], '#666146', grit=0.0),
          ground_turf([(0.0, '#222619'), (0.5, '#3b3f26'), (1.0, '#545734')], '#6f7044', '#332e1f'), 0.62, base_step=0.95,
          grass=F.grown('grass', '#22261a', '#4b4e2b', '#787648', dead='#6f6640', dry='#706a3c'), grass_n=620, lawn_n=560, rank_n=150, sod_n=170, clod_n=40,
          straw=F.litter('straw', ['#7c7550', '#68603f']), straw_n=90, wet_amt=0.6, water=F.pool('pool', '#10161a', '#1a2226'), pools=0.44, roll=0.2,
          weed=F.grown('weed', '#3a3e22', '#4c5029', '#5c5f34', h=0.006, thin=0.0), weed_n=330, dry=0.2, moss_n=120, moss_mat=F.turf('moss', [(0.0, '#262b18'), (1.0, '#50572f')], '#69703f'))


def water(s):
    """Deep slow water: near black, the sky along its ripples, a little weed adrift."""
    P = s.scatter(250, gap=0.24)
    swell = (s.fbm(2.6, 2, 12) - 0.5) * 0.12
    s.H[:] = -0.02
    s.lay(some('ripples'), None, P, (0.7, 1.35), yaw=(4, 7), z=0.0, seat=False, land=True, hidden=True)
    h = blur(np.maximum(s.H, -0.02), 2.6) + swell
    s.surface(F.pool('deep', '#0a141a', '#13222a', rough=0.2, ripple=1.4), h)
    s.H = h
    drift = smooth(0.58, 0.7, s.fbm(2.2, 1, 14))
    s.lay(some('duckweed'), F.grown('weed', '#171c14', '#222a1b', '#303823', h=0.006, thin=0.0), s.scatter(60, drift, flock=(6, 0.35)), (0.5, 1.2), sink=-0.001)
    s.lay(some('leaf') + some('oval') + some('twig'), F.litter('drift', ['#2e2a1c', '#3a3322', '#26241a']), s.scatter(46, drift, flock=(3, 0.3)), (0.5, 1.0), sink=0.001)


def chasm(s):
    """The drop: nothing, with the rock's last ledges just catching the light."""
    d = s.fbm(2.7, 1, 9)
    z = -0.15 - 3.0 * (1 - norm(d)) ** 0.9
    m = F.abyss('abyss', [(0.0, '#3e3e42'), (0.5, '#4a4a4e'), (1.0, '#58585c')], '#77777a', -4.4)
    P = s.grid(0.34, 0.5)
    s.level(F.grit_flat('void', '#000000'), -4.0)
    s.lay(some('shard'), m, P, (2.6, 6.5), z=s.at(z, P), seat=False, flat=0.6, tilt=10)
    P = s.scatter(260, gap=0.2)
    s.lay(some('shard'), m, P, (1.6, 4.2), z=s.at(z, P) + 0.12, seat=False, tilt=9)


def blight(s):
    """The Blight's stain, laid over any ground: dead black earth broken through into plates, violet light under it."""
    hot = smooth(0.36, 0.72, s.fbm(2.4, 1, 8))
    s.level(F.ember('ember', '#9a62e6', 2.6, picture('hot', 0.12 + 0.88 * hot)), -0.075)
    crust = F.soil('crust', [(0.0, '#1a171d'), (0.5, '#2b2730'), (1.0, '#3d3743')], '#5d5566', dark='#060508', grit=0.0, edge=0.45)
    build([f'crust_{x}{y}' for x in (0, 1) for y in (0, 1)])
    for x in (0, 1):
        for y in (0, 1):
            s.lay(f'crust_{x}{y}', crust, np.zeros((1, 2)), scale=np.ones((1, 3)), yaw=0.0, seat=False, land=True)
    s.lay(some('clod') + some('shard'), crust, s.scatter(260, flock=(5, 0.25)), (0.15, 0.5), sink=0.015, tilt=20)


def blight_glow(s):
    """The light alone, for how far the stain covers what is under it."""
    for o in bpy.context.scene.objects:
        if o.type == 'LIGHT':
            o.hide_render = True
    bpy.context.scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    s.shoot('.glow')


# ================================================================ the march map: country from far above
def country(s, soil, amt, hills=0, hill=(0.7, 1.2), flat=0.4, step=0.62, kind='hill', melt=4.0, keep=0.35):
    """Rolling land: downs set over one another, then melted into one country, green where it is green and bare where it is
    bare. melt: how far (pixels) the seams between them are smoothed; keep: how much of the pieces' own fine relief stays."""
    tf = s.fbm(2.6, 1, 12) * 0.7 + s.fbm(2.0, 6, 60) * 0.3
    gm = quantile_mask(tf, amt, 0.03)
    s.lay(some('pack'), None, s.grid(0.85), (1.0, 1.25), z=-0.06, seat=False, land=True, hidden=True)
    if hills:
        s.lay(some(kind), None, s.scatter(hills, gap=step), hill, z=-0.03, seat=False, land=True, flat=flat, hidden=True)
    h = blur(s.H, melt)
    s.H = h + (s.H - h) * keep
    s.surface(soil(picture('green', gm), None), s.H)
    return gm


def furlongs(s, mats, bush, n, size, hedged):
    """Fields as they were ploughed: strips side by side, a block to one lie, the next block to its own; hedges on some sides."""
    r = s.rng
    lie = s.fbm(2.6, 1, 4) * 420
    P, Y, S, M, HP, HY = [], [], [], [], [], []
    for c in s.scatter(n, gap=SPAN / math.sqrt(n) * 0.74):
        a = float(s.at(lie, c[None])[0])
        d, e = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]), np.array([-math.sin(math.radians(a)), math.cos(math.radians(a))])
        nx, ny = int(r.integers(1, 3)), int(r.integers(size[0], size[1] + 1))
        w = r.uniform(0.52, 0.72, nx)
        h = r.uniform(0.2, 0.34, ny)
        x0 = -w.sum() / 2
        for i in range(nx):
            y0 = -h.sum() / 2 + r.normal(0, 0.02)
            for j in range(ny):
                P.append(c + d * (x0 + w[i] / 2) + e * (y0 + h[j] / 2))
                Y.append(a + r.normal(0, 1.5))
                S.append((w[i] * 0.97 / 0.85, h[j] * 0.95 / 0.55, 0.5))
                M.append(int(r.integers(0, len(mats))))
                y0 += h[j]
                if r.random() < hedged:
                    HP.append(c + d * (x0 + w[i] / 2) + e * y0)
                    HY.append(a)
            x0 += w[i]
    P, Y, S, M = np.mod(np.array(P), SPAN), np.array(Y), np.array(S), np.array(M)
    for k, m in enumerate(mats):
        s.lay(some('field'), m, P[M == k], S[M == k], yaw=Y[M == k], sink=0.012, slope=True)
    if HP:
        s.lay(some('hedge'), bush, np.mod(np.array(HP), SPAN), np.array([[0.72, 0.6, 0.5]] * len(HP)), yaw=np.array(HY), sink=0.012)


def map_plains(s):
    """Low downs, strip fields let go to grass, a hedge, a copse."""
    gm = country(s, ground_soil([(0.0, '#4a3f2e'), (0.5, '#655842'), (1.0, '#7d6f55')], [(0.0, '#44462f'), (0.5, '#5d5f41'), (1.0, '#74744f')], '#978a6d', grit=0.2), 0.52, 70, (0.8, 1.6), flat=0.3, melt=8)
    tilth = F.soil('tilth', [(0.0, '#4a3f2e'), (0.5, '#625540'), (1.0, '#786a50')], '#8f8162', grit=0.0)
    ley = F.soil('ley', [(0.0, '#4a4b31'), (0.5, '#606143'), (1.0, '#757552')], '#8a875f', grit=0.0)
    bush = F.grown('bush', '#33362a', '#474b34', '#5b5e42', h=0.09, cav=0.4)
    furlongs(s, [tilth, ley, ley], bush, 9, (2, 3), 0.4)
    s.lay(some('crown'), bush, s.scatter(80, gm, flock=(5, 0.24)), (0.28, 0.55), sink=0.03)


def map_forest(s):
    """The canopy: firs and broadleaves shoulder to shoulder, a glade here and there."""
    country(s, ground_soil([(0.0, '#29231a'), (1.0, '#4a4030')], [(0.0, '#2b3122'), (1.0, '#454c33')], '#5c553e', grit=0.0), 0.8, 0)
    open_ = s.fbm(2.5, 1, 9)
    w = 1 - quantile_mask(open_, 0.17, 0.03)
    kind = s.fbm(2.4, 1, 10)
    fir = F.grown('fir', '#2f382b', '#353f30', '#404a37', dead='#424232', dry='#3c3f2f', h=0.4, vary=0.16, cav=0.4)
    oak = F.grown('oak', '#30352a', '#3a402f', '#454b36', dead='#464231', dry='#424131', h=0.26, vary=0.16, cav=0.45)
    P = s.scatter(1500, w, gap=0.155)
    q = s.at(kind, P) + s.rng.normal(0, 0.05, len(P)) > 0.52
    s.lay(some('crown'), oak, P[q], (0.62, 1.05), sink=0.02, dry=0.1)
    s.lay(some('fir'), fir, P[~q], (0.85, 1.3), sink=0.03, dry=0.06, flat=0.7)


def map_hills(s):
    """High bare hills, their gullies and their stones."""
    gm = country(s, ground_soil([(0.0, '#524a3c'), (0.5, '#6f6553'), (1.0, '#8a7f6a')], [(0.0, '#4b4a31'), (0.5, '#646341'), (1.0, '#7b7850')], '#a79c84', grit=0.3), 0.27, 95, (0.7, 1.7), flat=0.62, step=0.52, melt=7, keep=0.45)
    stone = F.rock('stone', [(0.0, '#666052'), (1.0, '#8a8371')], '#b3ab98', vary=0.3)
    s.lay(some('shard') + some('pebble'), stone, s.scatter(620, 1 - gm * 0.8, flock=(6, 0.3)), (0.2, 0.62), sink=0.01, tilt=16)
    s.lay(some('crown'), F.grown('bush', '#2f311f', '#4b4d30', '#686a45', h=0.09, cav=0.4), s.scatter(60, gm, flock=(4, 0.2)), (0.2, 0.42), sink=0.02)


def map_marsh(s):
    """Meres and hummocks: one low land with a ragged shore, the water standing in it, turf on what is left."""
    s.lay(some('pack'), None, s.grid(0.85), (1.0, 1.25), z=-0.06, seat=False, land=True, hidden=True)
    s.H = blur(s.H, 6.0) * 0.6 + (s.fbm(2.7, 2, 90) - 0.5) * 0.42
    z = float(np.quantile(s.H, 0.36))
    dry = smooth(z + 0.004, z + 0.03, s.H)
    s.surface(ground_soil([(0.0, '#25271f'), (0.5, '#383a2e'), (1.0, '#4b4d3d')], [(0.0, '#293024'), (0.5, '#404834'), (1.0, '#545c44')], '#6c6d56', grit=0.0)(picture('green', dry), None), s.H)
    s.level(F.pool('mere', '#161c20', '#232d33'), z)
    turf = F.turf('turf', [(0.0, '#283024'), (0.5, '#414b34'), (1.0, '#586346')], '#737d59', bare='#3a382b')
    s.lay(some('moss'), turf, s.scatter(2600, dry, gap=0.045), (0.45, 0.95), sink=0.014, flat=0.8)
    s.lay(some('duckweed'), F.grown('weed', '#333a26', '#404833', '#4d553d', h=0.006, thin=0.0), s.scatter(60, 1 - smooth(z - 0.05, z, s.H), flock=(4, 0.3)), (0.3, 0.7), z=z, seat=False)
    s.lay(some('tuft'), F.grown('reed', '#2a3024', '#4b5238', '#6a7052', dead='#6a634a', dry='#656248'), s.scatter(900, dry, gap=0.09), (0.35, 0.75), sink=0.004, dry=0.2)
    s.lay(some('crown'), F.grown('alder', '#23281a', '#3c4328', '#575c38', h=0.2, cav=0.4), s.scatter(60, dry, flock=(4, 0.3)), (0.25, 0.5), sink=0.02)


def map_mountain(s):
    """Ranges from above: ridge against ridge, scree in the folds."""
    m = F.rock('crag', [(0.0, '#57534b'), (0.5, '#75706a'), (1.0, '#949087')], '#c4c0b6', laid=True, edge=0.45, cav=0.7, scale=0.7)
    s.lay(some('pack'), None, s.grid(0.85), (1.0, 1.2), z=-0.1, seat=False, land=True, hidden=True)
    s.lay(some('peak'), None, s.scatter(44, gap=0.86), (0.9, 1.9), z=-0.05, seat=False, land=True, flat=0.42, hidden=True)
    h = blur(s.H, 6.0)
    s.H = h + (s.H - h) * 0.3
    s.surface(m, s.H)
    s.lay(some('shard'), m, s.scatter(700, flock=(8, 0.3)), (0.2, 0.6), sink=0.012, tilt=16)


def map_blight(s):
    """Country the Blight has: crust, the violet under it, the bones of trees."""
    hot = smooth(0.3, 0.7, s.fbm(2.4, 2, 12))
    s.level(F.ember('ember', '#8f5cd8', 3.2, picture('hot', 0.2 + 0.8 * hot)), -0.05)
    crust = F.soil('crust', [(0.0, '#3a333f'), (0.5, '#554c5b'), (1.0, '#6f6476')], '#8c8193', dark='#141017', grit=0.0, edge=0.5)
    P = np.array([(a, b) for a in (0.0, 4.0) for b in (0.0, 4.0)])
    build([f'crust_{x}{y}' for x in (0, 1) for y in (0, 1)])
    for x in (0, 1):
        for y in (0, 1):
            s.lay(f'crust_{x}{y}', crust, P, scale=np.full((4, 3), 0.5), yaw=0.0, seat=False, land=True)
    s.lay(some('hill'), crust, s.scatter(26, 1 - hot, gap=0.7), (0.5, 0.9), z=-0.08, seat=False, land=True, flat=0.5)
    s.lay(some('twig'), F.timber('dead', [(0.0, '#4b4450'), (1.0, '#776d7b')], '#988e9c', axis='X'), s.scatter(170, flock=(5, 0.3)), (0.35, 0.8), sink=-0.01, tilt=10)
    s.lay(some('shard') + some('clod'), crust, s.scatter(500, flock=(6, 0.3)), (0.15, 0.5), sink=0.01, tilt=16)


def map_setl(s):
    """Kept land: strip fields, hedges, lanes, a few roofs."""
    gm = country(s, ground_soil([(0.0, '#5f5036'), (0.5, '#7d6a49'), (1.0, '#978260')], [(0.0, '#4f4e2f'), (0.5, '#6a683f'), (1.0, '#817d50')], '#ae9a75', grit=0.2), 0.36, 40, flat=0.2)
    mats = [F.soil('tilth', [(0.0, '#5b4a31'), (0.5, '#776343'), (1.0, '#907a56')], '#a58f69', grit=0.0),
            F.soil('stubble', [(0.0, '#73633f'), (0.5, '#8c7a50'), (1.0, '#a39064')], '#b8a578', grit=0.0),
            F.soil('ley', [(0.0, '#55552f'), (0.5, '#6d6c40'), (1.0, '#838052')], '#96915f', grit=0.0)]
    bush = F.grown('bush', '#3a3b28', '#525336', '#696845', h=0.09, cav=0.4)
    furlongs(s, mats, bush, 26, (2, 4), 0.55)
    s.lay(some('crown'), bush, s.scatter(70, flock=(4, 0.24)), (0.25, 0.45), sink=0.03)
    s.lay(some('hut'), F.timber('thatch', [(0.0, '#5d5037'), (0.5, '#7d6e4d'), (1.0, '#958560')], '#ab9a73', axis='Y'), s.scatter(34, flock=(5, 0.4), gap=0.17), (0.9, 1.35), sink=0.004)


# ================================================================ the ragged edge
def edge(s):
    """Four strips of turf and clods, each a tile long and joining itself: what one ground looks like where it runs out
    over its neighbour. Only their outline is kept (ground.py)."""
    m = F.rock('plain', [(0.0, '#888888'), (1.0, '#999999')], '#aaaaaa')
    bpy.context.scene.render.film_transparent = True
    bpy.context.scene.render.image_settings.color_mode = 'RGBA'
    r = s.rng
    for k in range(4):
        top = 2 * k + 1.0
        f, a = r.uniform(0, 2 * math.pi, 4), np.array([0.5, 0.42, 0.34, 0.22])
        for names, n, reach, size in ((some('sod'), 6, 0.0, (0.24, 0.34)), (some('sod'), 9, 0.16, (0.14, 0.34)), (some('clod'), 60, 0.3, (0.25, 0.95)), (some('lawn'), 26, 0.22, (0.3, 0.7)),
                                      (some('tuft'), 16, 0.25, (0.3, 0.7)), (some('clod') + some('pebble'), 60, 0.4, (0.12, 0.5))):
            x = (np.arange(n) + r.uniform(0, 1, n)) / n
            bay = np.clip(0.55 + (a[:, None] * np.sin(2 * math.pi * np.arange(1, 5)[:, None] * x + f[:, None])).sum(0), 0.22, 1.2)      # headlands and bays that meet across the tile
            d = reach * bay * r.random(n) ** 0.8
            for i in range(n):          # the same piece at every tile along the strip
                st = r.bit_generator.state
                P = np.stack([np.arange(8) + x[i], np.full(8, top - d[i])], 1)
                sz, yw, nm = r.uniform(*size), r.uniform(0, 360), names[int(r.integers(0, len(names)))]
                s.lay(nm, m, P, np.full((8, 3), sz), yaw=yw, seat=False)


SHEETS = {
    'heath': (heath, 11, {}), 'forest': (forest, 12, {}), 'marsh': (marsh, 13, {}), 'stony': (stony, 14, {}), 'dirt': (dirt, 15, {}),
    'ashen': (ashen, 16, {}), 'grave': (grave, 17, {}), 'flag': (flagfloor, 18, {}), 'road': (road, 21, {}), 'mire': (mire, 22, {}),
    'water': (water, 23, dict(glow=2.2)), 'planks': (planks, 24, {}), 'chasm': (chasm, 25, dict(exposure=0.6)), 'blight': (blight, 26, {}),
    'map_plains': (map_plains, 41, {}), 'map_forest': (map_forest, 42, dict(low=1.7)), 'map_hills': (map_hills, 43, dict(low=0.9)), 'map_marsh': (map_marsh, 44, {}),
    'map_mountain': (map_mountain, 45, dict(low=0.9)), 'map_blight': (map_blight, 46, {}), 'map_setl': (map_setl, 47, {}),
    'edge': (edge, 31, {}),
}


def pieces(path, names):
    """A look at pieces by themselves, two tiles to a frame."""
    build(names)
    k = math.ceil(math.sqrt(len(names)))
    sc = stage(res=min(1600, 420 * k), samples=24, wide=2.0 * k, centre=(k, k))
    F.SPAN = 1000.0
    for i, n in enumerate(names):
        m = F.rock('plain', [(0.0, '#5d5648'), (1.0, '#77705f')], '#a89f8a')
        ob = b3d.load(FAMILY, n, m, smooth=62.0, wear=PARTS[n][3])
        ob.location = (2 * (i % k) + 1, 2 * (k - 1 - i // k) + 1, 0)
    me = bpy.data.meshes.new('floor')
    me.from_pydata([(-1, -1, -0.03), (99, -1, -0.03), (99, 99, -0.03), (-1, 99, -0.03)], [], [(0, 1, 2, 3)])
    from gb import grit
    me.materials.append(grit.flat('floor', '#3a3632'))
    sc.collection.objects.link(bpy.data.objects.new('floor', me))
    rig.render(path)
    print(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*')
    ap.add_argument('--draft', action='store_true')
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--parts', action='store_true')
    ap.add_argument('--pieces', metavar='PNG')
    a = ap.parse_args()
    if a.pieces:
        return pieces(a.pieces, a.names)
    if a.parts:
        return build(a.names or list(PARTS))
    for n in a.names or list(SHEETS):
        if n not in SHEETS:
            sys.exit(f'no such sheet: {n} (have {", ".join(SHEETS)})')
        fn, seed, st = SHEETS[n]
        s = Sheet(n, seed, samples=16 if a.draft else a.samples, res=int((PX + 2 * PAD) * (1.5 if n == 'edge' else 1) / (2 if a.draft else 1)), **st)     # an edge mask is drawn at 192 px a tile
        fn(s)
        s.shoot()
        if n == 'blight':
            blight_glow(s)


if __name__ == '__main__':
    main()
