"""Recover directional surface gradients from the exported Blender height fields."""

import os
from pathlib import Path

import numpy as np

cache = Path(
    os.environ.get('BLOOM_MITSUBA_CACHE', Path(__file__).resolve().parents[2] / 'build' / 'mitsuba')
)


def read(name):
    return np.load(cache / (name + '.npy'), mmap_mode='r')


def unit(v):
    return v / np.maximum(1e-14, np.linalg.norm(v, axis=-1, keepdims=True))


def main():
    v, n, tri, h = [read(k) for k in ('vertices', 'normals', 'triangles', 'relief')]
    slope = np.zeros((len(v), 3), 'f')
    weight = np.zeros(len(v), 'f')
    for start in range(0, len(tri), 250000):
        f = tri[start : start + 250000]
        i, j, k = f.T
        dx, dy = h[j] - h[i], h[k] - h[i]
        use = (dx != 0.0) | (dy != 0.0)
        if not np.any(use):
            continue
        i, j, k = f[use].T
        x, y = v[j] - v[i], v[k] - v[i]
        cross = np.cross(x, y)
        area = np.linalg.norm(cross, axis=1)
        grad = np.cross(dx[use, None] * y - dy[use, None] * x, unit(cross))
        for idx in (i, j, k):
            np.add.at(slope, idx, grad)
            np.add.at(weight, idx, area)
    slope /= np.maximum(weight[:, None], 1e-16)
    slope -= n * np.sum(slope * n, axis=1, keepdims=True)
    # Limit steep, stacked bump layers to the shading hemisphere.
    mag = np.linalg.norm(slope, axis=1)
    slope /= np.sqrt(1.0 + (mag / 0.86) ** 2)[:, None]
    np.save(cache / 'shading.npy', unit(n - slope))
    labels = read('material').ravel()
    for m in (0, 6, 14, 17, 25, 29, 78):
        print('Gradient', m, np.percentile(mag[tri[labels == m, 0]], [10, 50, 90, 99]))


if __name__ == '__main__':
    main()
