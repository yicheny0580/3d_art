"""Grow sparse tapered down directly from the sculpted surfaces in centimetres."""


def trichomes():
    rnd = random.Random(5701)
    U = rnd.uniform
    down = Batch()

    def hair(base, out, along, length, radius):
        root = V(base) - V(out) * radius * 0.61
        tangent = V(along)
        side = V(out).cross(tangent)
        curve = V(out) * length + tangent * length * U(-0.81, 0.47)
        bend = side * length * U(-0.29, 0.29)
        down.reed(
            [
                root,
                root + curve * 0.36,
                root + curve * 0.77 + bend * 0.41,
                root + curve + bend + tangent * length * 0.31,
            ],
            [radius, 0.71 * radius, 0.38 * radius, radius * 0.102],
            4,
        )

    # Irregular density at the neck. Some hairs lie along the surface.
    pts = world(points)
    a, b = pts.shape[:2]
    for j in range(917):
        k = rnd.randrange(3, a - 22)
        l = rnd.randrange(b)
        w = V(pts[k + 1, l] - pts[k - 1, l]).normalized()
        d = V(pts[k, (l + 1) % b] - pts[k, (l - 1) % b]).normalized()
        n = w.cross(d).normalized()
        pos = pts[k, l]
        hair(pos, n, w, U(0.012, 0.041), U(0.00084, 0.00176))
    for ob in list(group.objects):
        if not ob.name.startswith(('Guard ', 'Veil ', 'Uncurling')):
            continue
        ray = ob.name.startswith('Uncurling')
        count = 13 if ray else 39
        key = ob['Pass']
        h, w = blades[key].shape[:2]
        p = np.array([v.co for v in ob.data.vertices[: h * w]]).reshape(h, w, 3) * 100.0
        for j in range(count):
            k = int(U(0.19, 0.95) * (h - 1))
            l = int(rnd.choice([0.017, 0.98, rnd.random()]) * (w - 1))
            d = V(p[k + 1, l] - p[k - 1, l]).normalized()
            u = V(p[k, min(w - 1, l + 1)] - p[k, max(0, l - 1)]).normalized()
            n = d.cross(u).normalized()
            hair(p[k, l], n, d, U(0.005, 0.023) if not ray else U(0.003, 0.008), U(0.00043, 0.00122))
    down.draw('Down   •   scattered hairs', D.materials['Soft hairs in the low light'])


trichomes()
