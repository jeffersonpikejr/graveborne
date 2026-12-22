"""Write Claude 3D Builds parts (Partdown) from a figure's own numbers, and bring them back as Blender meshes.

An asset script works in figure space (metres, Z up, facing -Y, the figure's left on +X) and knows its body's joints
(gb/body.py). Here it lists the shapes of one part, in metres; the part is written as Partdown in millimetres to
art/builds/<family>/<name>.part.txt, built by 3D Builds, and loaded with a grit material:

    s = Sculpt('fighter', 'cuirass_m', blend=0.006, detail=0.003)
    s.add(limb([(0, 0, 1.05), (0, 0, 1.3), (0, 0, 1.5)], d=[(0.40, 0.27, 0.05), (0.50, 0.33, 0.05), (0.28, 0.2, 0.05)]))
    s.add(raise_(limb([(0, -0.2, 1.1), (0, -0.2, 1.45)], d=0.03), by=0.008, blend=0.02))
    parts.append(s.mesh(plate))

One part holds one material. Lengths are metres (blend, by, rough, on_surface and thickness too); angles are degrees.
The part files are the source of record for the shapes: they are committed. No weapon is ever written here.
"""
import os

from . import b3d


def _n(v):
    s = f'{float(v) * 1000.0:.2f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def _pt(p):
    return '[' + ', '.join(_n(c) for c in p) + ']'


def _is_num(v):
    return not hasattr(v, '__len__')


def _size(d):
    """A size: one number, three (along x, y, z), or a list with a size of either kind for each point of a limb."""
    if _is_num(d):
        return _n(d)
    return '[' + ', '.join(_size(x) for x in d) + ']'


def _opts(kw):
    out = []
    for k, v in kw.items():
        if v is None or v is False:
            continue
        if k == 'at':
            many = not _is_num(v[0])
            out.append('at: ' + ('[' + ', '.join(_pt(p) for p in v) + ']' if many else _pt(v)))
        elif k == 'turn':
            out.append('turn: [' + ', '.join(f'{float(a):.2f} deg' for a in v) + ']')
        elif k == 'pair':
            out.append('pair: true')
        elif k == 'spin':
            out.append(f'spin: {int(v)}')
        elif k == 'toward':
            out.append('toward: [' + ', '.join(f'{float(a):.3f}' for a in v) + ']')
        elif k in ('blend', 'by', 'rough', 'on_surface', 'round'):
            out.append(f'{k}: {_n(v)}')
        else:
            raise TypeError(f'unknown option {k}')
    return (', ' + ', '.join(out)) if out else ''


# ------------------------------------------------------------------------------------------------ the shapes of a list
def ball(at, d, **kw):
    return f'ball({_pt(at)}, d: {_size(d)}{_opts(kw)})'


def limb(points, d, **kw):
    """A ball that glides along a smooth curve through the points; d is one size or one for each point."""
    if not _is_num(d) and len(d) != len(points):
        if len(d) == 3 and all(_is_num(x) for x in d):      # one oval section all the way
            d = [tuple(d)] * len(points)
        else:
            raise ValueError(f'limb: {len(points)} points, {len(d)} sizes')
    return f'limb([{", ".join(_pt(p) for p in points)}], d: {_size(d)}{_opts(kw)})'


def slab(outline, thickness, on='xz', corner=0.0, **kw):
    """A flat plate of any outline (points in that plane, m), half its thickness on each side of the plane."""
    pts = ', '.join(_pt(p) for p in outline)
    c = f', corner: {_n(corner)}' if corner else ''
    return f'slab(polygon([{pts}]{c}), {_n(thickness)}, on: {on}{_opts(kw)})'


def group(shapes, **kw):
    return 'group([\n    ' + ',\n    '.join(shapes) + f'\n  ]{_opts(kw)})'


def cut(shape, **kw):
    return f'cut({shape}{_opts(kw)})'


def keep(shape, **kw):
    return f'keep({shape}{_opts(kw)})'


def raise_(shape, by, **kw):
    """Lift (or, below 0, sink) the surface that lies in the shape; rough= makes random dents of that width."""
    return f'raise({shape}, by: {_n(by)}{_opts(kw)})'


class Sculpt:
    """One part of one material: a list of shapes that melt into one another, then any plain Partdown lines."""

    def __init__(self, family, name, blend=0.005, detail=0.003, color='#8a8f98', title=None):
        self.family, self.name, self.blend, self.detail, self.color = family, name, blend, detail, color
        self.title = title or name.replace('_', ' ')
        self.shapes, self.after = [], []

    def add(self, *shapes):
        self.shapes += shapes
        return self

    def raw(self, *lines):
        """Partdown lines after the sculpt, in millimetres (a cut that opens it, a second sculpt)."""
        self.after += lines
        return self

    def text(self):
        body = ',\n    '.join(self.shapes)
        after = ''.join(f'  {ln}\n' for ln in self.after)
        return (f'partdown 2\npart "{self.title}" {{\n  material "PLA"\n  color "{self.color}"\n  made by print\n'
                f'  body = sculpt([\n    {body}\n  ], blend: {_n(self.blend)}, detail: {_n(self.detail)})\n{after}}}\n')

    def write(self):
        folder = os.path.join(b3d.BUILDS, self.family)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, self.name + '.part.txt')
        text = self.text()
        if not os.path.exists(path) or open(path, encoding='utf-8').read() != text:
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(text)
        return path

    def mesh(self, mat, smooth=60.0, wear=0.006):
        """Write it, build it in 3D Builds (only if it changed) and load it with a material."""
        self.write()
        b3d.export(self.family, [self.name])
        return b3d.load(self.family, self.name, mat, smooth=smooth, wear=wear)
