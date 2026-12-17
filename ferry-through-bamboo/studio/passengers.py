"""Visible upper bodies are photographic reliefs, modelled for the starboard view.
Build a draped front surface and closed return volume from each separate silhouette.
"""

from math import atan

import numpy as np
from forms import Mesh, group, xyz
from saloon import place
from surfaces import Graph


def cloth(key):
    g = Graph("客衣  /  " + key, (0.12, 0.062, 0.029))
    albedo = g.tex(key, g.op("TexCoord", output="UV"))
    albedo.node.extension = "EXTEND"
    im = albedo.node.image
    lit = g.base(g.scale(albedo, (1.36, 1.25, 1.13)), 0.77)
    g.give(lit, "Specular IOR Level", 0.112)
    g.give(lit, "Sheen Weight", 0.045)
    g.give(lit, "Emission Color", g.scale(albedo, (1, 0.703, 0.411)))
    g.give(lit, "Emission Strength", 0.203)
    alpha = g.remap(albedo.node.outputs["Alpha"], 0.16, 0.84)
    # Keep the alpha cutouts transparent. The intervening glass carries the reflected sky.
    g.finish(g.op("MixShader", alpha, g.op("BsdfTransparent"), lit.outputs[0]))
    g.a.cycles.emission_sampling = "NONE"
    w, h = im.size
    data = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(data)
    return g.a.name, data.reshape(h, w, 4)[:, :, 3].copy()


def relief(source, index, p, stature, scene, parent, title):
    mat, alpha = source
    seated = "passage" in mat
    # Strip boundaries in normalized sheet coordinates. Two edges follow the cuffs.
    limits = [0.12, 275, 516, 833, 1099.9] if seated else [66, 350, 722, 1051]
    x0, x1 = limits[index : index + 2]
    nx, ny = 79, 116
    h, w = alpha.shape
    u, v = np.meshgrid(np.linspace(x0 / 1100, x1 / 1100, nx), np.linspace(0.0005, 0.9995, ny))
    xs = (u * w).astype(int)
    ys = (v * h).astype(int)
    a = alpha[ys, xs] > 0.45
    if seated:
        split = np.where(v < 0.256, 523 - 51 * v, 515)
        fork = np.where(v > 0.294, 831 + 32 * (v - 0.294), 822 + 36 * v)
        if index == 1:
            a &= u * 1100 < split
        if index == 2:
            a &= (u * 1100 > split) & (u * 1100 < fork)
        if index == 3:
            a &= u * 1100 > fork
    # Distance to sleeve and hair contours controls the cross-section of the relief.
    edge = a.copy()
    depth = np.zeros_like(u)
    for _ in range(32):
        depth += edge
        pad = np.pad(edge, 1)
        edge = pad[1:-1, 1:-1] & pad[2:, 1:-1] & pad[:-2, 1:-1] & pad[1:-1, 2:] & pad[1:-1, :-2]
    throat = np.exp(-(((v - 0.753) / 0.058) ** 2))
    z = stature * v
    shoulder = np.clip((0.876 - v) * 5.9, 0, 1)
    crown = 0.084 + 0.096 * shoulder - 0.02 * throat
    d = 0.002 + crown * np.sqrt(np.clip(1 - (1 - np.minimum(depth / 24, 1)) ** 2, 0, 1))
    for _ in range(7):
        pad = np.pad(d, 1, mode="edge")
        d = 0.32 * d + 0.17 * (pad[2:, 1:-1] + pad[:-2, 1:-1] + pad[1:-1, 2:] + pad[1:-1, :-2])
    x = (u - ((x1 + x0) / 2200)) * w / h * stature
    # No rectangular bounding polygons. Pair each contour edge with the reverse face.
    active = a[:-1, :-1] | a[1:, :-1] | a[:-1, 1:] | a[1:, 1:]
    j, i = np.nonzero(active)
    start = j * nx + i
    quad = np.stack([start, start + 1, start + 1 + nx, start + nx], axis=1)
    keep, remap = np.unique(quad.ravel(), return_inverse=True)
    f = remap.reshape(-1, 4)
    L = len(keep)
    uv = np.stack([u.ravel()[keep], v.ravel()[keep]], axis=-1)
    vertices = [
        np.stack([x.ravel()[keep], side * d.ravel()[keep], z.ravel()[keep]], axis=-1)
        for side in (-1, 0.7)
    ]
    m = Mesh()
    m.add(vertices[0].tolist(), f.tolist(), mat)
    m.add(vertices[1].tolist(), f[:, ::-1].tolist(), mat)
    border = set()
    for ll in f.tolist():
        for l, r in zip(ll, ll[1:] + ll[:1]):
            if (r, l) in border:
                border.remove((r, l))
            else:
                border.add((l, r))
    m.f.extend((r, l, l + L, r + L) for l, r in sorted(border))
    m.mid.extend([0] * len(border))
    m.smooth.extend([True] * len(border))
    ob = m.build(title, scene, parent)
    ob.location = p
    ob.rotation_euler.z = -atan(0.204 + (p[0] + 2.5) / 120)
    ob["Geometry"] = "Photographic bas-relief for starboard view"
    mesh = ob.data
    lids = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", lids)
    mesh.uv_layers.new(name="Portrait").data.foreach_set("uv", uv[lids % L].astype(np.float32).ravel())
    mesh.update()


def travellers(g, root):
    bodies = group("24   舱中   /   Passengers", g)
    seated, standing = cloth("passage"), cloth("return")
    below = Mesh()
    for idx, row, seat, height, advance in [
        (0, 11, 0, 0.896, 0.091),
        (1, 6, 1, 0.855, 0.068),
        (2, 20, 1, 0.85, 0.108),
        (3, 13, 0, 0.957, 0.192),
    ]:
        x, y = place(row, seat)
        if idx == 3:
            # Upright, leaning a little toward the pane. Keep her on the cushion.
            y -= 0.04
        relief(
            seated,
            idx,
            (x + advance, y, 2.07),
            height,
            bodies,
            root,
            f"客座   {row + 1:02d}  ·  {seat + 1}",
        )
        for dy in [-0.103, 0.103]:
            below.tube(
                [xyz(x, y + dy, 2.119), xyz(x + 0.329, y + dy, 2.081), xyz(x + 0.386, y + dy, 1.738)],
                [0.088, 0.083, 0.05],
                "Charcoal",
                10,
                True,
            )
    # One woman in the aisle, a man looking down at his hand, and a watchkeeper.
    for idx, x, y, deck, head, high, name in [
        (0, -1.316, -1.167, 1.634, 3.286, 0.974, "过道   /   Woman with bag"),
        (1, 12.037, -1.045, 1.634, 3.361, 1.057, "前舱   /   Waiting"),
        (2, 10.223, -2.343, 4.31, 6.086, 1.082, "驾驶室   /   Watch"),
    ]:
        relief(standing, idx, (x, y, head - high), high, bodies, root, name)
        for k in (-1, 1):
            below.tube(
                [
                    xyz(x + 0.078 * k, y + 0.117 * k, deck + 0.048),
                    xyz(x + 0.069 * k, y + 0.097 * k, deck + 0.373),
                    xyz(x, y + 0.094 * k, head - high + 0.123),
                ],
                [0.064, 0.083, 0.112],
                "Charcoal",
                12,
                True,
            )
    below.build("窗下   /   Below sill", bodies, root)
