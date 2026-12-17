"""Mesh relief in metres. Work in the local normal of the skin being sculpted."""

from math import cos, exp, pi, sin, tau
from random import Random

import numpy as np
from forms import Mesh, X, Y, Z, grid, xyz
from surfaces import surface


def unwrap_cane(o, root, sx, sy, phase):
    mesh = o.data
    pos = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", pos)
    pts = pos.reshape(-1, 3)
    # Use actual ring centres. Each pair of rings is emitted as two consecutive runs.
    x, y, z = (pts - root[:]).T
    a = np.arctan2(y - z * sy, x - z * sx)
    u = np.mod((a - pi * 0.5) / tau, 1.0)
    v = z / 0.464
    lids = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", lids)
    uv = np.stack([u[lids] + phase, v[lids] + 0.376 * phase], axis=1).astype(np.float32)
    # Keep seams on the side facing away from the lens.
    count = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_total", count)
    start = np.cumsum(count) - count
    for k in (3, 4):
        js = start[count == k]
        ix = js[:, None] + np.arange(k)
        ux = uv[ix, 0]
        ww = np.ptp(ux, axis=1) > 0.55
        if np.any(ww):
            uv[ix[ww], 0] = ux[ww] + (ux[ww] - phase < 0.5)
    mesh.uv_layers.new(name="Epidermis").data.foreach_set("uv", uv.ravel())
    mesh.update()


def sculpt_node(bark, stem, center, radius, node, layer, rand):
    """Raised overlapping crescents of torn, retained sheath, thinning to either end."""
    rad = radius(node)
    for j in range(rand.randint(4, 10)):
        start = rand.uniform(-pi, pi)
        sweep = rand.uniform(0.14, 1.37)
        lift = rand.uniform(0.00093, 0.0042)
        petals = []
        for k in range(15):
            u = k / 14
            a = start + sweep * u
            offset = xyz(cos(a), sin(a), 0)
            f = sin(pi * u) ** 0.698
            z = node - 0.0012 + 0.00121 * sin(a * 2 + layer) + rand.uniform(-0.00043, 0.00043)
            base = center(z)
            t = f * lift
            for off, h in [(1.021, -0.0034), (1.066, -0.00071), (1.087, 0.0007), (1.045, 0.00143)]:
                petals.append(
                    base + offset * (off * rad + t) + Z * (h + f * rand.uniform(-0.0007, 0.0007))
                )
        bark.add(petals, grid(petals, 15, 4), rand.choice(["Brown scar", "Sheath", "Culm 5", "Wax"]))
    # A partial longitudinal scratch with a split-off rim.
    if rand.random() < 0.43:
        a = rand.uniform(-2.86, -0.1)
        dz = rand.uniform(0.038, 0.124)
        points = []
        for i in range(16):
            t = i / 15
            h = node + 0.023 + t * dz
            b = a + 0.018 * sin(5 * t) + 0.071 * t
            w = rand.uniform(0.019, 0.061) * sin(t * pi) ** 0.49
            for sign in (-1, 0, 1):
                q = b + w * sign
                points.append(
                    center(h) + xyz(cos(q), sin(q), 0) * radius(h) * (1.026 if sign == 0 else 1.0)
                )
        bark.add(points, grid(points, 16, 3), rand.choice(["Culm 4", "Sheath", "Culm 5"]))


def ship_skin(shell, a, b, z0, z1, half_beam, sign, seed):
    # Hand-set longitudinal stiffener lines and localised brush dents on both sides.
    rng = Random(seed)
    dents = [
        (
            rng.uniform(a, b),
            rng.uniform(z0, z1),
            rng.uniform(0.052, 0.516),
            rng.uniform(0.021, 0.153),
            rng.uniform(-0.0051, 0.0021),
        )
        for _ in range(int(3.7 * (b - a)))
    ]
    ny = int((z1 - z0) * 64) + 1
    nx = int((b - a) * 49) + 1
    xx, zz = np.meshgrid(np.linspace(a, b, nx), np.linspace(z0, z1, ny))
    d = (
        0.0086
        + 0.00226 * np.sin(xx * 4.36 + zz * 1.31) * np.sin(zz * 7.15)
        + 0.00115 * np.sin(23.45 * xx + 2.33 * np.cos(zz * 4))
    )
    spacing = 1.894
    seam = np.remainder(xx + spacing * 0.505, spacing) - spacing * 0.5
    d += 0.00351 * np.exp(-((seam / 0.016) ** 2)) - 0.00148 * np.exp(-((seam / 0.031) ** 2))
    d += 0.00305 * np.exp(-(((zz - z0 - 0.128) / 0.012) ** 2))
    for x, z, w, h, amp in dents:
        d += amp * np.exp(-(((xx - x) / w) ** 2 + ((zz - z) / h) ** 2))
    d += 0.000446 * np.sin(261 * xx + 4.37 * np.cos(49 * zz)) + 0.000225 * np.cos(58 * zz - 55 * xx)
    pts = np.stack((xx, sign * (half_beam + np.maximum(0.0014, d)), zz), axis=-1).reshape(-1, 3)
    faces = list(grid(pts, ny, nx))
    if sign > 0:
        faces = [tuple(reversed(f)) for f in faces]
    shell.add(
        pts.tolist(),
        faces,
        "Deck fascia" if z0 < 4 else ("Wheelhouse gutter" if z0 > 6 else "Bridge coaming"),
    )
    for j in range(int((b - a) / spacing) + 1):
        x = a + j * spacing
        if x >= b:
            continue
        ps = [
            xyz(x + 0.00196 * sin(k * 1.946), sign * (half_beam + 0.0104), z0 + (z1 - z0) * k / 30)
            for k in range(31)
        ]
        shell.tube(ps, [0.006 + 0.0016 * sin(k * 0.974) for k in range(31)], "Porcelain", 6)


def weep(mesh, p, sign, w, L, rng, flake=True):
    """Salt bloom, chipped paint edge and broken oxide runs from a single attachment."""
    dr = Y * sign
    k = rng.choice([0, 0, 1, 2, 3])
    for j in range(2 if not flake else 4):
        length = L * (1.292 if not j else rng.uniform(0.24, 1.21))
        r = w * (0.764 if not j else rng.uniform(0.048, 0.324))
        v = p + dr * (0.00049 * j) + X * (rng.uniform(-0.421, 0.412) * w if j else 0)
        rows = []
        lean = rng.uniform(-0.051, 0.061)
        for i in range(23):
            t = i / 22
            mid = (
                v
                - Z * (t * length)
                + X * (lean * t * length + 0.042 * r * sin(t * 25) + 0.1 * r * sin(t * 7))
            )
            hw = (
                (0.384 * exp(-9 * t) + 0.19 * exp(-2.7 * t))
                * (1 - t) ** 0.3
                * r
                * rng.uniform(0.452, 1.63)
            )
            rows += [mid - X * (hw * rng.uniform(0.68, 1.27)), mid + X * hw]
        mesh.add(rows, grid(rows, 23, 2), "Salt fringe" if j == 0 else f"Oxide {k}")
    if not flake:
        return
    loop = []
    for i in range(27):
        a = tau * i / 27
        rad = w * (0.58 + 0.116 * cos(5 * a) + rng.uniform(-0.235, 0.18))
        q = p + X * (rad * cos(a)) + Z * (rad * 0.371 * sin(a))
        loop.append(q + dr * rng.uniform(0.0022, 0.0033))
    mesh.panel(loop, "Pitted iron")
    border = [q + dr * rng.uniform(0.0008, 0.0022) for q in loop[2:18]]
    mesh.tube(border, [rng.uniform(0.0013, 0.0039) for q in border], "Porcelain", 5)
    for k in range(rng.randint(3, 9)):
        q = p + X * rng.uniform(-w, w) + Z * rng.uniform(-0.45 * w, 0.226 * w) + 0.003 * dr
        r = rng.uniform(0.00138, 0.0084)
        mesh.ball(q, (r, 0.0016, r * rng.uniform(0.33, 1.214)), "Pitted iron", 5, 3)


def weather_ship(g, parent):
    rng = Random(736207)
    for i, c in enumerate(
        [(0.36, 0.162, 0.062), (0.349, 0.213, 0.097), (0.273, 0.114, 0.041), (0.51, 0.319, 0.138)]
    ):
        surface(f"Oxide {i}", c, 0.719, mist=True)
    surface("Salt fringe", (0.298, 0.212, 0.143), 0.662, mist=True)
    surface("Pitted iron", (0.102, 0.039, 0.009), 0.769, 0.127, mist=True)
    m, scar = Mesh(), Mesh()
    for s in (-1, 1):
        ship_skin(m, -13.254, 13.254, 3.539, 4.11, 3.418, s, 71)
        ship_skin(m, 9.036, 11.623, 4.341, 5.407, 3.29, s, 614)

        for j in range(14):
            x = -13.26 + 1.8943 * (j + 0.5)
            for q in (-1, 1):
                if rng.random() < 0.576:
                    weep(
                        scar,
                        xyz(x + 0.789 * q, 3.435 * s, 4.086),
                        s,
                        rng.uniform(0.045, 0.19),
                        rng.uniform(0.113, 0.381),
                        rng,
                    )
            weep(scar, xyz(x + 0.633, 3.424 * s, 2.305), s, 0.031, rng.uniform(0.048, 0.216), rng)
            if rng.random() < 0.742:
                weep(
                    scar,
                    xyz(x - 0.806, 4.119 * s, 4.306),
                    s,
                    rng.uniform(0.042, 0.114),
                    0.156,
                    rng,
                    False,
                )
        for i in range(12):
            x = rng.uniform(9.11, 11.499)
            weep(
                scar,
                xyz(x, 3.306 * s, 5.394),
                s,
                rng.uniform(0.024, 0.124),
                rng.uniform(0.06, 0.731),
                rng,
                i % 4 == 1,
            )
        for i in range(23):
            x = rng.uniform(-12.88, -1.323)
            weep(
                scar,
                xyz(x, 3.741 * s, 6.881),
                s,
                rng.uniform(0.017, 0.137),
                rng.uniform(0.033, 0.142),
                rng,
                i % 3 == 1,
            )
        for x in (-12.744, -9.814, -6.867, -3.921, -1.256):
            m.tube(
                [xyz(x, 3.495 * s, z) for z in (4.359, 4.433, 4.56, 4.63)],
                [0.072, 0.074, 0.061, 0.051],
                "Oxide 1",
                13,
            )
        # The overhang gutter and its drainpipe leave a separate narrow shadow line.
        m.tube([xyz(-12.745, 3.735 * s, 6.795), xyz(-1.11, 3.735 * s, 6.795)], 0.023, "Alloy", 9)
    m.build("22   钢板   /   Dished plate, welds & gutters", g, parent)
    scar.build("23   蚀迹   /   Broken enamel and oxide", g, parent)
