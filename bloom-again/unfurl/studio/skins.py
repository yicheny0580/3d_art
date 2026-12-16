"""Closed two-sided sheets. Use a broader extrusion normal near the tight rolls.
All shape samples carry a back vertex, a front vertex and their separation in mm.
"""

import numpy as np


def unit(v):
    return v / np.maximum(1.0e-12, np.linalg.norm(v, axis=2, keepdims=True))


def blur(a, axis, sigma):
    radius = int(3 * sigma + 0.5)
    w = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    w = w / w.sum()
    a = np.moveaxis(a, axis, 0)
    ext = np.pad(a, [(radius, radius), (0, 0), (0, 0)], mode='edge')
    out = sum(value * ext[i : i + len(a)] for i, value in enumerate(w))
    return np.moveaxis(out, 0, axis)


def close(mesh, name, p, mat, kind, index):
    h, w = p.shape[:2]
    t, v = np.meshgrid(np.linspace(0.0, 1.0, h), np.linspace(0.0, 1.0, w), indexing='ij')
    edge = np.minimum(1 - t, np.minimum(v, 1 - v))
    midrib = np.exp(-(((v - 0.5) / 0.123) ** 2))
    if kind == 'Blade':
        thickness = 0.108 + 0.041 * np.exp(-t / 0.28) + 0.012 * midrib
        thickness += 0.009 * np.sin(18 * v + t + index) + 0.0032 * np.cos(38 * v - 2.7 * t)
        thickness *= 0.582 + 0.418 * (1.0 - np.exp(-edge / 0.042))
    elif kind == 'Guard':
        thickness = (0.093 + 0.037 * midrib - 0.033 * t) * (0.53 + 0.47 * (1.0 - np.exp(-edge / 0.09)))
    else:
        thickness = (0.079 + 0.019 * midrib - 0.027 * t) * (0.47 + 0.53 * (1.0 - np.exp(-edge / 0.075)))
    a, b = np.gradient(p, axis=(0, 1))
    n = unit(np.cross(a, b))
    broad = unit(blur(blur(n, 0, 2.42), 1, 5.8))
    thin = unit(blur(blur(n, 0, 1.23), 1, 2.51))
    if kind == 'Blade':
        ratio = np.clip((t - 0.22) / 0.57, 0.0, 1.0) * 0.91
    else:
        ratio = 0.48 * (np.sin(t * np.pi) ** 2)
    n = unit(thin * ratio[..., None] + broad * (1.0 - ratio[..., None]))
    if kind != 'Blade':
        force = np.clip((t - 0.59) / 0.32, 0.0, 1.0) ** 2
        n = unit(n * (1.0 - force[..., None]) + unit(n.mean(axis=1, keepdims=True)) * force[..., None])
    delta = n * (0.05 * thickness)[..., None]
    points = np.vstack([(p + delta).reshape(-1, 3), (p - delta).reshape(-1, 3)])
    ids = np.arange(h * w).reshape(h, w)
    i = ids[:-1, :-1].reshape(-1)
    quads = np.stack([i, i + w, i + w + 1, i + 1], axis=1)
    ring = np.r_[ids[:-1, 0], ids[-1, :-1], ids[:0:-1, -1], ids[0, :0:-1]]
    nxt = np.roll(ring, -1)
    sides = np.stack([ring, ring + h * w, nxt + h * w, nxt], axis=1)
    faces = np.concatenate([quads, h * w + quads[:, ::-1], sides])
    uv = np.stack([t.ravel(), v.ravel()], axis=1)
    obj = mesh(name, points, faces.tolist(), mat, uv=np.vstack([uv, uv]))
    attr = obj.data.attributes.new('Thickness (mm)', 'FLOAT', 'POINT')
    attr.data.foreach_set('value', np.tile(thickness.ravel(), 2).astype('f'))
    obj.data.polygons.foreach_set('use_smooth', np.arange(len(faces)) < len(quads) * 2)
    obj['Skin samples'] = h * w
    for text, f in [('Mean', np.mean), ('Min', np.min), ('Max', np.max)]:
        obj[text + ' thickness (mm)'] = float(f(thickness))
    return obj
