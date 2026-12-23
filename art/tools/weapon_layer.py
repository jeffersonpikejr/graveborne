"""Lift the weapons off today's sprites as flat 2D layers, so rebuilt figures can go on holding them.

The 3D Builds revamp models every body, garment, armour set, shield, head, creature, prop and terrain piece again. The
weapons are not modelled: each keeps the pixels it already has. This tool finds those pixels by subtraction. It renders
the old figure with its hands empty (every weapon function answers with nothing), compares that with the sprite that
shipped, and keeps what only the shipped sprite has: the weapon, and the shadow it throws on the ground.

    python art/tools/weapon_layer.py bare fighter [--only V ...]   # the empty-handed render of every armed sprite
    python art/tools/weapon_layer.py lift [fighter ...]            # -> art/weapons/<sprite>.png (384 px, straight alpha)

Needs the asset scripts and sprites as they were before the revamp: OLD, a checkout of that commit (git worktree).
art/weapons is the result and is committed; nobody needs to run this again.
"""
import argparse
import glob
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.normpath(os.path.join(HERE, '..'))
OLD = os.environ.get('OLD', '')                     # the checkout of the art as it was
BARE = os.environ.get('BARE', '/tmp/graveborne-bare')
OUT = os.path.join(ART, 'weapons')
COMPANY = ('fighter', 'ranger', 'cleric', 'acolyte')
FOES = ('conclave', 'archer', 'blightmage', 'blightsorc', 'blighttroll', 'brigand', 'cutthroat', 'deserter',
        'graveguard', 'houndrider', 'husk', 'pikeman', 'shieldman')


def disarm():
    """Every weapon function of the old kit answers with nothing."""
    from gb import armor as A, beast as BE, conclave as CC, garb as GB, karsk as KK, kit as K, risen as RS
    from mathutils import Vector

    def none(*a, **k):
        return []

    def stub(*a, **k):
        return K.root('nothing')
    for m, names in ((A, ['broadsword']), (K, ['sword', 'axe', 'mace', 'spear']), (GB, ['quiver', 'arrow', 'boar_spear', 'long_knife']),
                     (RS, ['halberd']), (KK, ['pike']), (BE, ['greataxe'])):
        for n in names:
            setattr(m, n, none)
    K.blade = stub
    GB.longbow = lambda *a, **k: ([], Vector(), Vector())

    def staff(name, grip, up, length, *a, butt_z=0.03, **k):       # the staff's fire still floats where it did
        u = Vector(up).normalized()
        G = Vector(grip)
        return [], G - u * ((G.z - butt_z) / max(u.z, 1e-3)) + u * length + u * 0.13
    CC.bone_staff = staff


def bare(asset, only, res, samples):
    sys.path[:0] = [os.path.join(OLD, 'art/blender'), os.path.join(OLD, 'art/blender/assets')]
    sys.path.append(os.path.join(ART, 'blender'))
    import bpy
    from gb import rig
    import importlib.util as iu
    sp = iu.spec_from_file_location('b3d', os.path.join(ART, 'blender/gb/b3d.py'))
    b3d = iu.module_from_spec(sp)
    sp.loader.exec_module(b3d)
    disarm()
    mod = importlib.import_module(asset)
    names = list(mod.VARIANTS)
    os.makedirs(BARE, exist_ok=True)
    REV = (0.72, 0.45, 1.0)

    def shoot(path):
        sc = bpy.context.scene
        sc.render.filepath = path
        b3d.use_gpu()
        t = time.time()
        with b3d.gpu_slot():
            bpy.ops.render.render(write_still=True)
        print(f'[bare] {os.path.basename(path)} {time.time() - t:.1f}s', flush=True)
    for name in names:
        if only and name not in only:
            continue
        if asset in COMPANY and ('commander' in name or 'veteran' in name):
            continue                    # the same weapon in the same hand as the plain variant's
        if asset == 'props' and 'corpse' not in name:
            continue
        v = mod.VARIANTS[name]
        rev = v.get('revenant', False)
        for kind in (('_body',) if asset in COMPANY else ('',)):       # the company's are compared as body layers
            path = os.path.join(BARE, name + kind + '.png')
            if os.path.exists(path):
                continue
            rig.stage(res=res, samples=samples, rim_color=REV if rev else None, rim_energy=5.0 if rev else None)
            if kind:                    # a body layer: a ball stands in for the head, only for its shadow
                fig = mod.build({**v, 'base': False, 'portrait': False}, head=False)
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.115)
                ball = bpy.context.active_object
                ball.matrix_basis = mod.head_frame(v['sex'])
                ball.parent = fig
                ball.visible_camera = False
            else:
                mod.build({**v, 'base': False, 'portrait': False})
            shoot(path)


def _grow(m):
    """A mask one pixel wider all round."""
    import numpy as np
    q = np.pad(m, 1)
    return np.max([np.roll(q, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)[1:-1, 1:-1]


def _reach(m, seed):
    """The part of m that a seed runs on into along it, over breaks of up to 14 pixels."""
    out = m & seed
    while True:
        g = out
        for _ in range(14):
            g = _grow(g)
        new = (g & m) | out
        if (new == out).all():
            return out
        out = new


def _label(m):
    """Connected pieces of a mask (8 neighbours): 0 outside, else the largest pixel number in the piece."""
    import numpy as np
    lab = np.where(m, np.arange(1, m.size + 1).reshape(m.shape), 0)
    while True:
        q = np.pad(lab, 1)
        new = np.where(m, np.max([np.roll(q, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)[1:-1, 1:-1], 0)
        if (new == lab).all():
            return lab
        lab = new


# Where a shaft or a string crosses cloth of nearly its own colour the subtraction leaves gaps. These lines (pixels of
# the 384 px sprite, half-width) say where it runs there, and its pixels are taken from the shipped sprite along them.
# DROP: boxes of stray shadow or cloth. A revenant's are its living twin's.
TRACE = {
    'ranger_m': [(0.9, (215, 105), (180, 281)), (1.9, (215.4, 107), (220, 126), (222.5, 147), (222.8, 165), (220.7, 189)),
                 (1.9, (216.7, 212), (212.8, 226), (205, 244), (194, 261), (181, 279)), (3.0, (172, 180), (168.8, 215))],
    'ranger_f': [(0.9, (209.4, 117), (176.5, 281)), (1.9, (210, 118), (214, 136), (217.5, 155), (218, 173), (216.7, 191), (214, 206)),
                 (1.9, (212.8, 219), (208.8, 233), (199.6, 251), (189, 266), (177.3, 279.5)), (3.0, (174.7, 184), (170.7, 217))],
    'ranger_spear_m': [(3.0, (172, 180), (168.8, 215))], 'ranger_spear_f': [(3.0, (174.7, 184), (170.7, 217))],
    'foe_brigand_captain_1_m': [(1.9, (172, 217), (277, 176))],
    'foe_brigand_captain_1_f': [(1.9, (180, 219), (269, 176))],
    'foe_blighttroll_1': [(4.6, (136, 226), (134, 256)), (4.8, (153, 119), (149, 150), (143, 184))],
    'foe_blighttroll_2': [(4.4, (150, 229), (147.7, 263)), (4.8, (160.5, 124), (157, 160), (152.5, 194))],
    'prop_corpse_3': [(3.3, (195.5, 178), (204.5, 169.5)), (1.2, (174.5, 199.5), (196, 178)), (3.3, (225, 212.5), (233.5, 206)),
                      (1.2, (207, 231), (225, 214))],                # its bare render kept the arrows, so there is no difference to settle on
    'foe_houndrider_1_m': [(0.9, (256, 103), (212.6, 132)), (0.9, (212.6, 133), (215.5, 183)), (1.7, (256, 104), (256.3, 121), (255, 134), (253.5, 147), (251, 162))],
    'foe_houndrider_1_f': [(0.9, (253.4, 107), (209.4, 133)), (0.9, (209.4, 134), (216, 182)), (1.7, (253.4, 108), (254.3, 125), (253.9, 141), (251.8, 155)),
                           (1.7, (248.5, 164), (241, 171), (231, 177), (220.8, 180.4))],
    'foe_houndrider_2_m': [(0.9, (259, 100), (210.6, 131)), (0.9, (210.6, 132), (214.7, 182)), (1.7, (258, 102), (256.6, 125), (255.5, 141), (253.4, 155))],
    'foe_houndrider_2_f': [(0.9, (252.6, 106), (207.3, 131)), (0.9, (207.3, 132), (215, 181)), (1.7, (253, 107), (253.4, 133), (253.4, 143), (252.6, 155))],
}
DROP = {
    'ranger_m': [(174, 70, 211, 118), (174, 118, 206, 142), (164, 192, 186, 222)], 'ranger_f': [(173, 84, 205, 150), (164, 198, 186, 224)],
    'ranger_spear_m': [(162, 70, 240, 150), (162, 186, 190, 226)], 'ranger_spear_f': [(162, 84, 240, 160), (162, 192, 190, 228)],
    'foe_archer': [(176, 194, 192, 226), (214, 186, 222, 246), (163, 164, 170, 236)], 'foe_cutthroat': [(180, 186, 226, 228)],
    'cleric': [(164, 262, 182, 286)], 'acolyte': [(168, 86, 216, 152)], 'acolyte_spear': [(168, 86, 216, 152)],
    'foe_husk': [(140, 202, 157, 222)], 'foe_husk_bloated': [(140, 202, 157, 222)], 'foe_husk_ironbound': [(140, 202, 157, 222)],
    'foe_pikeman': [(198, 190, 216, 208)], 'foe_deserter': [(212, 226, 226, 250)],
    'foe_brigand_captain_1_m': [(180, 186, 186, 204), (192, 198, 210, 210)],
    'foe_blighttroll_1': [(130, 194, 155, 246)], 'foe_blighttroll_2': [(140, 202, 165, 252)],
}


def _along(d, pts, w):
    """How much of each pixel a line covers (0 to 1): each step of it first settles on the strongest difference within
    3 pixels to either side, so the points need only be roughly right."""
    import numpy as np
    P = np.array(pts, np.float32)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.arange(0, s[-1], 0.5)
    Q = np.stack([np.interp(t, s, P[:, k]) for k in (0, 1)], 1)
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    nrm = np.stack([-T[:, 1], T[:, 0]], 1)
    off = np.arange(-3, 3.01, 0.5)
    X = Q[:, None] + nrm[:, None] * off[None, :, None]
    x0, y0 = np.floor(X[..., 0]).astype(int), np.floor(X[..., 1]).astype(int)
    fx, fy = X[..., 0] - x0, X[..., 1] - y0
    v = d[y0, x0] * (1 - fx) * (1 - fy) + d[y0, x0 + 1] * fx * (1 - fy) + d[y0 + 1, x0] * (1 - fx) * fy + d[y0 + 1, x0 + 1] * fx * fy
    mean = lambda a, k: np.convolve(np.pad(a, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    v = np.stack([mean(r, max(1, round(w))) for r in v])        # the middle of a wide shaft, not its brighter edge
    v = np.stack([mean(c, 12) for c in v.T], 1) - 0.004 * np.abs(off)
    o = off[v.argmax(1)]
    o = np.array([np.median(o[max(0, i - 20):i + 21]) for i in range(len(o))])
    o = np.convolve(np.pad(o, 10, mode='edge'), np.ones(21) / 21, 'valid')
    C = Q + nrm * o[:, None]
    yy, xx = np.mgrid[:d.shape[0], :d.shape[1]]
    near = np.full(d.shape, 99.0, np.float32)
    for x, y in C:
        i0, i1, j0, j1 = int(y) - 8, int(y) + 10, int(x) - 8, int(x) + 10
        near[i0:i1, j0:j1] = np.minimum(near[i0:i1, j0:j1], np.hypot(xx[i0:i1, j0:j1] - x, yy[i0:i1, j0:j1] - y))
    return np.clip(w + 0.5 - near, 0, 1)


def lift(names):
    """Shipped sprite minus empty-handed render = the weapon's own pixels, plus the shadow it throws on the ground."""
    import numpy as np
    from PIL import Image
    os.makedirs(os.path.join(OUT, 'body'), exist_ok=True)
    for p in sorted(glob.glob(os.path.join(BARE, '*.png'))):
        base = os.path.basename(p)[:-4]
        body = base.endswith('_body')
        name = base[:-5] if body else base
        if names and not any(name == n or name.startswith(n + '_') or name.startswith('foe_' + n) for n in names):
            continue
        rel = ('body/' if body else '') + name
        W = np.asarray(Image.open(os.path.join(OLD, 'art/sprites', rel + '.webp')).convert('RGBA'), np.float32) / 255
        N = np.asarray(Image.open(p).convert('RGBA').resize((384, 384), Image.LANCZOS), np.float32) / 255
        aw, an = W[..., 3], N[..., 3]
        Wp, Np = W[..., :3] * aw[..., None], N[..., :3] * an[..., None]
        d = np.maximum(np.abs(Wp - Np).max(-1), np.abs(aw - an))
        lum = W[..., :3].max(-1)
        ground = (lum < 0.07) & (aw < 0.97) & (N[..., :3].max(-1) < 0.09) & (an < 0.97)      # only shadow in both
        hard = (d > 0.16) & ~ground
        soft = (d > 0.06) & ~ground
        lab = _label(soft)
        cnt = np.bincount(lab[hard], minlength=lab.max() + 1)
        keep = cnt >= 12
        keep[0] = False
        m = keep[lab]
        m &= _grow(_grow(hard & m))                             # the soft fringe only right beside sure weapon pixels
        m |= ~_grow(~_grow(m))
        yy, xx = np.mgrid[:384, :384]
        if body:                        # the neck a headless figure shows is not a weapon
            zone = ((np.abs(xx - 192) < 30) & (yy > 112) & (yy < 146)) | ((np.abs(xx - 192) < 17) & (yy > 70) & (yy < 146))
            m &= ~(zone & ((lum < 0.2) | (not name.startswith('ranger'))))
        for k in np.unique(lab[m]) if any(q in name for q in ('spear', 'pikeman', 'graveguard', 'blightmage')) else ():     # a straight shaft crossing cloth of its own colour: follow its line
            q = m & (lab == k)
            if q.sum() < 90:
                continue
            P = np.stack([xx[q], yy[q]], 1).astype(np.float32)
            c = P.mean(0)
            ev, V = np.linalg.eigh(np.cov((P - c).T))
            if ev[0] > 4.5 or ev[1] < 60 * ev[0]:
                continue
            t = (P - c) @ V[:, 1]
            Q = np.stack([xx - c[0], yy - c[1]], -1) @ V
            line = (np.abs(Q[..., 0]) < 2.6) & (Q[..., 1] > t.min() - 120) & (Q[..., 1] < t.max() + 120)
            m |= line & (d > 0.022) & ~ground & _reach(line & (d > 0.022), q)
        twin = name.replace('_revenant', '')
        for x0, y0, x1, y1 in DROP.get(twin) or DROP.get(twin.rstrip('_mf12'), ()):
            m[y0:y1, x0:x1] = False
        if 'blighttroll' in name:       # the axe is near black: crystal and skin it only shades are not it
            m &= (lum < 0.12) | ((W[..., 2] < W[..., 0]) & (lum < 0.3))
        cover = m.astype(np.float32)
        for w, *pts in TRACE.get(twin, ()):
            cover = np.maximum(cover, _along(np.where(ground | name.startswith('prop'), 0, d), pts, w))
        out = np.zeros_like(W)
        out[cover > 0] = W[cover > 0]
        out[..., 3] *= cover
        m = cover > 0
        sh = ~m & ground & (aw > an + 0.02)
        out[sh, :3] = 0
        out[sh, 3] = np.clip(1 - (1 - aw[sh]) / np.maximum(1 - an[sh], 1e-3), 0, 1)
        dst = os.path.join(OUT, rel + '.png')
        Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA').save(dst, optimize=True)
        print(rel, int(m.sum()), 'weapon px', int(sh.sum()), 'shadow px')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['bare', 'lift'])
    ap.add_argument('assets', nargs='*')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--res', type=int, default=768)
    ap.add_argument('--samples', type=int, default=64)
    a = ap.parse_args()
    if a.cmd == 'bare':
        for s in a.assets:
            bare(s, a.only, a.res, a.samples)
    else:
        lift(a.assets)
