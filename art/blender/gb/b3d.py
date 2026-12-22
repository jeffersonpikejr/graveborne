"""3D Builds geometry in the house scene: export Partdown parts as STL, load them, give them the grit materials.

A figure's parts are modelled in Claude 3D Builds (Partdown, art/builds/<family>/*.part.txt, millimetres, Z up, the
figure facing -Y with its feet on z = 0, its left on +X). Here each becomes a Blender mesh in the figure space the
rest of the pipeline works in (metres, the same axes), so the materials' object coordinates, the mud line and the
house camera all hold.

    export('fighter', ['cuirass_m', 'tabard_m'])      # art/builds/<family>/<part>.part.txt -> art/builds/.stl/<family>/<part>.stl
    ob = load('fighter', 'cuirass_m', plate)          # -> a mesh object, ready for K.parent(...)

Export needs the 3D Builds command (the CAD variable, or art/builds/.cad holding its path); it re-exports only a part
whose sources changed. Rendering needs only the STLs. No weapon is ever modelled here: a figure's weapon is a 2D layer
kept from the sprites it had before (art/weapons, tools/weapon_layer.py), laid over the render.
"""
import fcntl
import hashlib
import os
import re
import subprocess

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDS = os.path.normpath(os.path.join(HERE, '..', '..', 'builds'))
STL = os.path.join(BUILDS, '.stl')
MM = 0.001
WELD = 0.02         # mm: vertices closer than this are one


def _cad():
    p = os.environ.get('CAD')
    if not p:
        f = os.path.join(BUILDS, '.cad')
        p = open(f).read().strip() if os.path.exists(f) else None
    if not p:
        raise RuntimeError('set CAD (or art/builds/.cad) to the 3D Builds command')
    return p


def _sources(folder, name, seen=None):
    """A part's file and every file it reads (use x = part("y.part")), for the cache key."""
    seen = {} if seen is None else seen
    if name in seen:
        return seen
    path = os.path.join(folder, name + '.txt')
    text = open(path, encoding='utf-8').read()
    seen[name] = text
    for m in re.findall(r'(?:part|assembly|import)\s*[(:]\s*"([\w.]+\.(?:part|asm))"', text):
        _sources(folder, m, seen)
    return seen


def _pack(stl, npz):
    """An STL's triangles as welded vertices and faces, compressed: a tenth of the size, and quick to load."""
    raw = np.fromfile(stl, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), offset=84)
    V = raw['v'].reshape(-1, 3)
    _, first, inv = np.unique(np.round(V / WELD).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1, 3).astype(np.int32)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    tmp = f'{npz}.{os.getpid()}.npz'
    np.savez_compressed(tmp, v=V[first], f=F)
    os.replace(tmp, npz)
    os.remove(stl)


def export(family, parts, force=False):
    """Build parts (names without .part) of a family in 3D Builds and keep their meshes. Skips what is up to date."""
    folder, out = os.path.join(BUILDS, family), os.path.join(STL, family)
    os.makedirs(out, exist_ok=True)
    done = []
    for name in parts:
        key = hashlib.sha256('\0'.join(f'{k}\0{v}' for k, v in sorted(_sources(folder, name + '.part').items())).encode()).hexdigest()
        npz, stamp = os.path.join(out, name + '.npz'), os.path.join(out, name + '.key')
        if not force and os.path.exists(npz) and os.path.exists(stamp) and open(stamp).read() == key:
            continue
        stl = os.path.join(out, f'{name}.{os.getpid()}.stl')
        with gpu_slot(4, 'build'):          # four 3D Builds runs at once, whoever asks
            r = subprocess.run([_cad(), folder, '--only', name + '.part', '--stl', stl], capture_output=True, text=True)
        text = r.stdout + r.stderr
        bad = [ln for ln in text.splitlines() if re.search(r'\b(ERROR|failed|Fault found|left out)\b', ln)
               and 'small loose pieces' not in ln]      # crumbs of a torn hem: nothing to mend
        if r.returncode or not os.path.exists(stl) or bad:
            raise RuntimeError(f'{family}/{name}: ' + ('\n'.join(bad) or text[-1500:]))
        _pack(stl, npz)
        with open(stamp, 'w') as fh:
            fh.write(key)
        done.append(name)
    return done


def _relief(V, F, scale):
    """How far each vertex stands out of (above 0.5) or lies in (below) the surface around it, over `scale` metres.
    The grit materials wear the edges bright and pack the hollows with grime by it. Cycles' own pointiness looks only
    one mesh edge away, so a finely built part would show none."""
    n = len(V)
    a = np.concatenate([F[:, 0], F[:, 1], F[:, 2]])
    b = np.concatenate([F[:, 1], F[:, 2], F[:, 0]])
    deg = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    step = float(np.median(np.linalg.norm(V[a[::17]] - V[b[::17]], axis=1)))
    S = V.astype(np.float64)
    for _ in range(int(np.clip(1.5 * (scale / max(step, 1e-6)) ** 2, 2, 40))):
        S = np.stack([(np.bincount(a, S[b, k], n) + np.bincount(b, S[a, k], n)) / deg for k in range(3)], 1) * 0.6 + S * 0.4
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.stack([sum(np.bincount(F[:, c], fn[:, k], n) for c in range(3)) for k in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
    return (0.5 + 0.42 * ((V - S) * N).sum(1) / scale).astype(np.float32)


def load(family, part, mat, name=None, smooth=48.0, wear=0.006):
    """A part as a mesh object in figure space (m), shaded smooth up to `smooth` degrees. wear: how wide
    (m) an edge the materials wear bright, and a hollow they fill with grime (smaller on a face, or a coin)."""
    with np.load(os.path.join(STL, family, part + '.npz')) as z:
        V, F = z['v'] * np.float32(MM), z['f']
    me = bpy.data.meshes.new(name or part)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    me.attributes.new('relief', 'FLOAT', 'POINT').data.foreach_set('value', np.clip(_relief(V, F, wear), 0.01, 1.0))
    me.materials.append(mat)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=np.radians(smooth))
    ob = bpy.data.objects.new(name or part, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


class gpu_slot:
    """At most N renders at once on this machine: one GPU and 16 GB, a render takes 3."""

    def __init__(self, n=1, what='render'):
        self.n, self.what = n, what

    def __enter__(self):
        import time
        while True:
            for i in range(self.n):
                fh = open(f'/tmp/graveborne-{self.what}-{i}.lock', 'w')
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.fh = fh
                    return self
                except OSError:
                    fh.close()
            time.sleep(0.5)

    def __exit__(self, *a):
        self.fh.close()


def use_gpu():
    """Cycles on the Mac's GPU (Metal) where there is one: ten times the CPU here. Falls back to the CPU."""
    sc = bpy.context.scene
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'METAL'
        p.kernel_optimization_level = 'OFF'     # no per-scene shader compile: it costs minutes and saves seconds
        p.get_devices()
        got = False
        for d in p.devices:
            d.use = d.type == 'METAL'
            got |= d.use
        sc.cycles.device = 'GPU' if got else 'CPU'
    except Exception:
        sc.cycles.device = 'CPU'
