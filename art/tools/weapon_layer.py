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
        out = np.zeros_like(W)
        out[m] = W[m]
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
