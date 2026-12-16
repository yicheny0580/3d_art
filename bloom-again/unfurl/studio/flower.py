"""Replace only collection 05c of the packed 同枝 file. Geometry units here are centimetres."""

import json
import math
import random
import runpy
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / 'petals/studio'
SOURCE = HERE.parents[1] / 'afterlight'
D = bpy.data
S = bpy.context.scene
assert Path(D.filepath).resolve() == SOURCE / 'Bloom Again.blend'
assert S['Edition'] == 'bloom-again/v1.3.0'
group = next(g for g in D.collections if g.name.startswith('05c'))
anchor = D.objects['Move   •   Cosmos']
P = runpy.run_path(str(HERE / 'profiles.py'))
bud = runpy.run_path(str(SOURCE / 'studio/bud.py'))
arrange = bud['library'](ARCHIVE)
lib = arrange.__globals__
lib['col'] = group
mesh = lib['mesh']
Batch = lib['Batch']
axis = V((-0.165, -0.396, 1)).normalized()
x_axis = axis.cross(V((0, -1, 0))).normalized()
y_axis = axis.cross(x_axis)
q = Quaternion(axis.cross(V((0.574, -0.818, 0.023))).normalized(), math.radians(29.0))
spin = Quaternion(axis, math.radians(-10.0))
frame = np.array([q @ (spin @ v) for v in [x_axis, y_axis, axis]])
origin = np.array([0.4753, 2.5844, 25.1209])


def world(p):
    return np.array(p) @ frame + origin


def local(p):
    return (np.array(p) - origin) @ frame.T


def unit(v):
    return v / np.maximum(1e-10, np.linalg.norm(v, axis=-1, keepdims=True))


stroke_book = json.loads((HERE / 'passes.json').read_text())
offsets = np.load(HERE / 'offsets.npz')


def tag(obj, key, weight):
    record = stroke_book[key]
    obj['Native sculpt strokes'] = record['strokes']
    obj['Pass'] = key
    obj['Displacement weight at transfer'] = weight
    obj['Brush pass peak in mm'] = record['peak_mm']
    obj['Sculpted vertices (> 1 micron)'] = record['vertices']


def centre_mesh(ob):
    center = sum(map(V, ob.bound_box), V()) / 8
    ob.data.transform(Matrix.Translation(-center))
    ob.location = center
    ob.parent = anchor
    ob.matrix_parent_inverse = anchor.matrix_world.inverted()


def geometry():
    old = D.objects['Lateral shoot']
    vertices = np.array([old.matrix_world @ v.co for v in old.data.vertices]) * 100
    line = local(vertices.reshape(129, 32, 3).mean(axis=1))
    for ob in list(group.objects):
        D.objects.remove(ob, do_unlink=True)
    blades = {}
    for key, p in P['patches']():
        kind = key.split()[0]
        weight = {'Guard': 0.96, 'Veil': 0.92, 'Blade': 0.93, 'Crown': 0.96}[kind]
        offset = offsets[key].astype('d')
        # Preserve rooted margins and weld the narrow seam behind the neck.
        t = np.linspace(0.0, 1.0, len(p))
        anchor_mask = np.minimum(t / 0.15, 1.0) ** 1.6
        if key == 'Crown':
            offset[:, 0, :] = offset[:, -1, :] = (offset[:, 0, :] + offset[:, -1, :]) * 0.5
        blades[key] = p + offset * weight * anchor_mask[:, None, None]
    return line, blades


def peduncle(line, neck, m):
    # Transport each axis without twists, ending in the frame of the fluted neck.
    n = neck.shape[1] - 1
    line = line[line[:, 2] < -0.393]
    mask = np.clip((-line[:, 2:3] - 0.32) / 2.29, 0.0, 1.0)
    line[:, :2] *= mask * mask * (3.0 - 2.0 * mask)
    line[0] = local([-3.8647, 4.9444, 16.8509])
    an = unit(np.gradient(np.vstack([line, [0, 0, -0.32]]), axis=0))[:-1]
    e = np.array([1, 0, 0])
    across = []
    for normal in an[::-1]:
        e = unit(e - (e @ normal) * normal)
        across.append(e)
    side = np.array(across[::-1])
    front = np.cross(an, side)
    a = pi * 0.5 - np.arange(n) * tau / n
    t = np.linspace(0.0, 1.0, len(line))
    radius = P['curve'](t, [0.114, 0.092, 0.079, 0.073, 0.070, 0.066, 0.067, 0.071, 0.08])
    ribs = radius[:, None] * (
        1.0
        + 0.018 * np.cos(8 * a[None, :] - 0.861 + 1.131 * t[:, None])
        + 0.007 * np.cos(15 * a[None, :] + 0.89)
    )
    midline = line[:, None, :] + ribs[..., None] * (
        np.cos(a)[None, :, None] * side[:, None, :] + np.sin(a)[None, :, None] * front[:, None, :]
    )
    points = np.concatenate([midline, neck[:, :-1, :]], axis=0)
    rings = len(points)
    heights = np.r_[np.linspace(0, 0.631, len(line)), np.linspace(0.643, 1.0, len(neck))]
    i = np.arange((rings - 1) * n).reshape(rings - 1, n)
    j = np.roll(i, -1, axis=1)
    faces = np.stack([i, i + n, j + n, j], axis=-1).reshape(-1, 4).tolist()
    faces.extend([list(range(n)), list(reversed(range((rings - 1) * n, rings * n)))])
    xyz = world(points).reshape(-1, 3)
    obj = mesh('Lateral shoot', xyz, faces, m)
    # Loop UVs permit an actual welded seam down the shaded side of the stem.
    uv = obj.data.uv_layers.new(name='Growth')
    u, v = np.meshgrid(heights, np.arange(n + 1) / n, indexing='ij')
    q = np.stack([u, v], -1)
    loops = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], axis=2).reshape(-1, 2)
    uv.data.foreach_set('uv', np.vstack([loops, q[0, :-1], q[-1, :-1][::-1]]).astype('f').ravel())
    obj['Neck starts at ring'] = len(line)
    tag(obj, 'Crown', 0.96)
    return points


def sheets(blades, materials):
    close = runpy.run_path(str(HERE / 'skins.py'))['close']
    for i in range(1, 9):
        for layer, mat, wt in [
            ('Guard', 'dark', 0.96),
            ('Veil', 'membrane', 0.92),
            ('Blade', 'ray', 0.93),
        ]:
            key = f'{layer} {i}'
            name = f'Uncurling   {i}' if layer == 'Blade' else key
            ob = close(mesh, name, world(blades[key]), materials[mat], layer, i - 1)
            tag(ob, key, wt)


def apex():
    # Small unopened disc florets on a domed plate. Develop five lobes at each mouth.
    R = random.Random(8420)
    U = R.uniform
    tubes = Batch()
    tips = Batch()
    for j in range(34):
        a = 2.39996 * j + U(-0.047, 0.047)
        radius = math.sqrt((j + 0.45) / 34.0)
        radial = V((cos(a), sin(a), 0))
        side = V((-sin(a), cos(a), 0))
        start = radial * (radius * 0.235) + V((0.0, 0.0, 0.325))
        height = 0.586 + U(-0.033, 0.023) - 0.067 * radius**1.45
        rot = U(-0.6, 0.6)
        count = 20
        for k, (z, r) in enumerate(
            [
                (0, 0.018),
                (0.36, 0.031),
                (0.72, 0.047),
                (0.895, 0.051),
                (0.969, 0.034),
                (0.998, 0.021),
                (1.0, 0.003),
            ]
        ):
            middle = start + V((0, 0, z * height)) + radial * radius * 0.048 * z
            ring = []
            for l in range(count):
                b = tau * l / count
                p = middle + (radial * cos(b) + side * sin(b)) * r * (1 + 0.083 * sin(5 * b + rot))
                if k >= 4:
                    p.z += 0.017 * cos(5 * b + rot) * (1.0 if k == 5 else 0.34)
                ring.append(V(world(p)))
            if k:
                layer = tubes if k < 5 else tips
                m = len(layer.v)
                layer.v.extend(prev + ring)
                for l in range(count):
                    f = (l + 1) % count
                    layer.f.append((m + l, m + f, m + f + count, m + l + count))
            prev = ring
    tubes.draw('Disc   •   wrapped florets', D.materials['Disc   •   opening buds'])
    tips.draw('Disc   •   folded tips', D.materials['Disc   •   buttercup tips'])


line, blades = geometry()
exec(compile((HERE / 'tissue.py').read_text(), 'tissue.py', 'exec'), lib)
mats = lib['tissue']()
points = peduncle(line, blades['Crown'], mats['stem'])
sheets(blades, mats)
apex()
if (HERE / 'hairs.py').exists():
    exec(compile((HERE / 'hairs.py').read_text(), 'hairs.py', 'exec'))
bpy.context.view_layer.update()
for ob in group.objects:
    centre_mesh(ob)
bpy.context.view_layer.update()
if '--save' in sys.argv:
    exec(compile((HERE / 'pack.py').read_text(), 'pack.py', 'exec'))
