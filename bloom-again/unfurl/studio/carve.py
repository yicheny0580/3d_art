"""Sculpt a lifted stem, two whorls of bracts, and eight ray florets in background Blender.
One working surface at a time, with a clean factory view and no live modifiers.
Save the actual operator records and mesh displacements before making the skins.
"""

import gzip
import json
import math
import random
import runpy
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.view3d_utils import location_3d_to_region_2d as project
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
C, D = bpy.context, bpy.data
assert bpy.app.background and not D.filepath
profiles = runpy.run_path(str(HERE / 'profiles.py'))
# Use the same undo initialisation, asset activation and stroke recording as the old bloom.
archived = (HERE.parents[1] / 'petals/studio/carve.py').read_text()
exec(archived[archived.index('def log(') : archived.index('def mount(')], globals())


class Blade(Sculpt):
    def on(self, t, s):
        h, w = self.shape
        a, b = (h - 1) * t, (w - 1) * s
        i, j = min(int(a), h - 2), min(int(b), w - 2)
        k = i * w + j
        vs = self.o.data.vertices
        return (
            vs[k].co.lerp(vs[k + 1].co, b - j).lerp(vs[k + w].co.lerp(vs[k + w + 1].co, b - j), a - i)
        )


def mount(name, pts):
    h, w, _ = pts.shape
    # Present the average outer face towards the brush, in a view-filling scale.
    y = Vector(pts[-3, w // 2] - pts[0, w // 2]).normalized()
    side = Vector(pts[h // 2, w // 2 + 2] - pts[h // 2, w // 2 - 2])
    z = y.cross(side).normalized()
    if name == 'Crown':
        y = Vector((0, 0, 1))
        z = Vector((0, -1, 0))
    x = y.cross(z).normalized()
    z = x.cross(y)
    rot = np.array(Matrix([x, y, z]))
    scale = {'Crown': 4.8, 'Guard': 5.5, 'Veil': 4.25, 'Blade': 1.67}[name.split()[0]]
    coords = pts.reshape(-1, 3) @ rot.T * scale
    coords -= (np.max(coords, 0) + np.min(coords, 0)) * 0.5
    indices = np.arange(h * w).reshape(h, w)[:-1, :-1].reshape(-1, 1)
    faces = indices + np.array([0, w, w + 1, 1])
    mesh = D.meshes.new(name)
    mesh.from_pydata(coords.tolist(), [], faces.tolist())
    mesh.use_mirror_x = mesh.use_mirror_y = mesh.use_mirror_z = False
    mesh.update()
    obj = D.objects.new(name, mesh)
    C.collection.objects.link(obj)
    obj.select_set(True)
    C.view_layer.objects.active = obj
    C.view_layer.update()
    return obj, rot, scale


def crown(s):
    # Rotate to face each vascular bundle and maintain contact across the narrow throat.
    for j in range(8):
        v = 0.5 + (j - 4 + 0.4) / 8.0
        s.look((v - 0.5) * 360.0)
        for tool, side, radius, depth in [
            ('Draw', 0.0, 0.235, 0.327),
            ('Crease Sharp', 0.03, 0.187, 0.31),
        ]:
            curve = []
            for t in np.linspace(0.0, 1.0, 33):
                a = 0.13 + 0.64 * t
                b = v + side - 0.014 * math.sin(math.pi * t) + 0.009 * t
                curve.append((s.on(a, b), float(0.21 + 0.75 * math.sin(math.pi * t))))
            s.paint(tool, radius, depth, curve)
    for angle, v, dx, dy in [
        (-54, 0.35, -0.093, -0.036),
        (9, 0.525, 0.075, 0.11),
        (91, 0.752, -0.131, -0.014),
    ]:
        s.grab(0.64, v, angle, 0.534, dx, dy)


def bract(s, i, outside):
    rng = random.Random(3921 + (i if outside else i + 21))
    u = rng.uniform
    sign = 1 if i % 2 else -1
    s.grab(0.765, u(0.36, 0.68), sign * u(33, 64), u(0.55, 1.14), u(-0.29, 0.31), u(-0.11, 0.12))
    s.grab(0.922, u(0.25, 0.75), -sign * u(40, 62), 0.468, u(0.103, 0.244) * sign, u(-0.086, 0.109))
    s.grab(0.52, 0.14 if sign == 1 else 0.877, -31, 0.48, u(-0.136, 0.117), u(-0.058, 0.09))
    pleat = u(0.396, 0.596)
    s.line('Draw', 0.123, 0.5, 0.936, pleat, sign * 0.04, 0.163, 0.405, 47)
    s.line('Crease Sharp', 0.217, 0.342, 0.868, pleat - 0.133, sign * 0.044, 0.143, 0.447, 42)
    s.line('Draw', 0.288, 0.733, 0.827, pleat + 0.169, 0.029, 0.111, 0.334, 33)
    s.line('Smooth', 0.287, 0.484, 0.913, pleat, 0.022, 0.171, 0.236, 36)
    if not outside:
        s.line('Crease Sharp', 0.477, 0.862, 0.956, pleat + 0.223, 0.024, 0.119, 0.33, 22)
        s.grab(0.75, 0.89 if sign > 0 else 0.107, -sign * 58, 0.25, sign * 0.076, -0.089)


def petal(s, i):
    # One side stays caught inside the bud while the opposite margin opens.
    pulls = [
        (-0.26, 0.115, 0.114),
        (0.178, -0.149, -0.098),
        (-0.211, 0.316, -0.077),
        (0.174, 0.256, 0.133),
        (-0.322, 0.104, -0.13),
        (0.28, -0.119, 0.107),
        (-0.256, 0.25, 0.091),
        (0.23, -0.324, -0.106),
    ]
    far, lip, back = pulls[i]
    sign = 1 if i % 2 else -1
    rng = random.Random(172 + i)
    u = rng.uniform
    s.grab(0.64, 0.57, sign * 56, 0.967, far, back)
    s.grab(0.858, 0.152, sign * 63, 0.539, lip, u(-0.168, 0.073))
    s.grab(0.84, 0.862, -sign * 54, 0.48, back * 1.6, u(-0.132, 0.101))
    s.grab(0.973, 0.454 + sign * 0.104, 21, 0.271, -sign * 0.056, u(-0.172, 0.064))
    s.grab(0.965, 0.883, 53, 0.255, u(-0.115, 0.108), back * 0.66)
    # Ridges fan from the throat. Varying pressure matters most near the tip.
    for k in range(3):
        from_v = 0.289 + 0.219 * k + u(-0.039, 0.036)
        to_v = 0.161 + 0.338 * k + u(-0.083, 0.078)
        arc = u(-0.042, 0.043)
        s.line('Draw', 0.177, from_v, 0.867, to_v, arc, 0.168, 0.39, 52)
        s.line(
            'Crease Sharp', 0.261, from_v + 0.067, 0.971, to_v + 0.079, arc + 0.012, 0.119, 0.437, 54
        )
        s.line('Smooth', 0.348, from_v + 0.04, 0.919, to_v + 0.049, arc, 0.137, 0.29, 41)


def work():
    for ob in list(D.objects):
        D.objects.remove(ob, do_unlink=True)
    area = next(a for a in C.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    strokes, stats, deltas = {}, {}, {}
    with C.temp_override(area=area, region=region):
        for name, source in profiles['patches']():
            obj, rot, scale = mount(name, source)
            start = pos(obj)
            brush = Blade(obj, area, region)
            brush.shape = source.shape[:2]
            if name == 'Crown':
                crown(brush)
            else:
                kind, index = name.split()
                i = int(index) - 1
                if kind == 'Blade':
                    petal(brush, i)
                else:
                    bract(brush, i, kind == 'Guard')
            bpy.ops.object.mode_set(mode='OBJECT')
            delta = ((pos(obj) - start) @ rot / scale).reshape(source.shape).astype('f')
            magnitude = np.linalg.norm(delta, axis=-1) * 10.0
            assert np.isfinite(magnitude).all() and 0 < magnitude.max() < 6.0
            for record in brush.records:
                record['peak_mm'] = round(record['peak_mm'] / scale, 6)
            st = dict(
                strokes=sum(r['vertices'] > 0 for r in brush.records),
                attempts=len(brush.records),
                vertices=int(np.count_nonzero(magnitude > 0.001)),
                peak_mm=round(float(magnitude.max()), 5),
                frame=rot.tolist(),
                working_scale=scale,
            )
            log('DELTA', name, st['strokes'], st['attempts'], st['peak_mm'])
            strokes[name] = brush.records
            stats[name] = st
            deltas[name] = delta
            D.objects.remove(obj, do_unlink=True)
            C.view_layer.update()
    np.savez_compressed(HERE / 'offsets.npz', **deltas)
    (HERE / 'paths.json.gz').write_bytes(
        gzip.compress(json.dumps(strokes, separators=(',', ':')).encode(), mtime=0)
    )
    (HERE / 'passes.json').write_text(json.dumps(stats, indent=2) + '\n')
    print('Native strokes', sum(x['strokes'] for x in stats.values()))


work()
