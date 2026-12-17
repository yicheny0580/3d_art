"""Running bamboo on a steep bank. All parts, including out-of-focus leaves, are meshes."""

import math
from collections import Counter
from math import atanh, cos, pi, sin, sqrt, tanh, tau
from random import Random

from forms import D, M, Mesh, Z, frame, grid, group, lerp, light, obj, xyz
from patina import sculpt_node, unwrap_cane
from weather import EYE, VFW, ground


def az(t):
    return xyz(cos(t), sin(t), 0)


def in_view(q, pad=0):
    return (
        q.y > 0
        and abs(q.x) < 0.19 * q.y + pad
        and EYE - 0.142 * q.y - pad < q.z < EYE + 0.127 * q.y + pad
    )


# Intersections of the key canes with a level sightline. Radii, root elevations,
# azimuths, and internode profiles are evaluated in world coordinates.
# Horizontal position, distance, DBH cm, lean, first side branch height above sea level.
anchors = [
    (0.006, 4.69, 9.99, -0.091, 9.34),
    (0.055, 15.79, 9.7, -0.087, 9.23),
    (0.116, 11.82, 6.34, 0.047, 9.26),
    (0.198, 6.835, 9.84, 0.131, 9.12),
    (0.258, 4.426, 9.13, 0.108, 10.21),
    (0.279, 13.22, 7.1, 0.152, 7.42),
    (0.328, 17.03, 8.8, 0.118, 7.298),
    (1.017, 10.29, 7.52, 0.093, 7.82),
    (0.457, 15.64, 5.8, 0.142, 7.48),
    (0.647, 17.87, 5.6, 0.092, 7.75),
    (0.934, 13.42, 9.6, -0.123, 7.66),
    (0.894, 8.916, 9.37, 0.124, 8.51),
    (0.941, 9.71, 8.729, 0.136, 8.71),
    (0.959, 16.4, 6.92, -0.058, 7.53),
    (0.991, 4.74, 9.2, -0.061, 9.66),
    (1.019, 14.15, 7.69, -0.19, 7.14),
    (-0.087, 8.3, 9.4, 0.127, 7.12),
    (0.017, 5.935, 8.75, 0.041, 8.97),
]


def stand():
    rng = Random(31025)
    sites = []
    for i, (u, y, dbh, lean, first) in enumerate(anchors):
        x = (u - 0.5) * y * VFW
        sy = rng.uniform(-0.065, 0.085)
        x0, y0 = x, y
        for _ in range(4):
            d = EYE - ground(x0, y0)
            x0 = x - d * lean
            y0 = y - d * sy
        sites.append((x0, y0, dbh, lean, sy, first))

    # Rhizome runners and offsets. Reject collisions at the base and mid-culm.
    def plant(x, y):
        sx, sy = rng.gauss(0.009, 0.073), rng.gauss(0.035, 0.058)
        if not (-6 < x < 6 and 0.25 < y < 19.25):
            return
        if abs(x + 2.6 * sx) < 0.181 * y + 0.28:
            return
        for a, b, _, t, u, _ in sites:
            if (x - a) ** 2 + (y - b) ** 2 < 0.565**2:
                return
            if (x - a + 3.25 * (sx - t)) ** 2 + (y - b + 3.25 * (sy - u)) ** 2 < 0.318**2:
                return
        d = rng.uniform(5.43, 10.54)
        sites.append((x, y, d, sx, sy, ground(x, y) + d * 0.512 + rng.uniform(-0.46, 1.18)))

    for i in range(150):
        xx, yy, angle = rng.uniform(-6, 6), rng.uniform(0, 19), rng.uniform(0, tau)
        for j in range(rng.randint(3, 7)):
            step = rng.uniform(0.816, 1.951)
            angle += rng.gauss(0, 0.361)
            xx += step * cos(angle)
            yy += step * sin(angle)
            plant(xx, yy)
            if len(sites) >= 77:
                return sites
    return sites


# Published length curves for Zhejiang Phyllostachys edulis; use reciprocal length
# as node density, integrate over relative height, invert to find individual nodes.
TABLE = [
    (4, 68.54, 0.52, 23.71),
    (6, 103.39, 0.49, 33.2),
    (8, 96.19, 0.49, 33.42),
    (10, 97.87, 0.47, 34.82),
    (12, 102.09, 0.47, 36.65),
    (14, 107, 0.47, 39.41),
]


def internodes(d, rng):
    i = max(0, min(len(TABLE) - 2, int((d - 4) / 2)))
    t = (d - TABLE[i][0]) / 2
    a, b, c = [lerp(x, y, t) for x, y in zip(TABLE[i][1:], TABLE[i + 1][1:])]
    count = round(58 + 0.93 * (d - 9) + rng.gauss(0, 2.84))
    f = sqrt(a / c)
    p, q = atanh(-b * f), atanh((1 - b) * f)
    h = count * sqrt(c * a) / (q - p) / 100 * rng.uniform(0.965, 1.04)
    nodes = [0]
    for j in range(1, count + 1):
        y = b + tanh(p + (q - p) * (j / count)) / f
        length = (y * h - nodes[-1]) * rng.uniform(0.92, 1.081)
        nodes.append(nodes[-1] + length)
    return nodes


def tapered(model, ps, r0, r1, mat, n):
    model.tube(ps, [lerp(r0, r1, j / (len(ps) - 1)) for j in range(len(ps))], mat, n)


def bead(m, q, r, k=1):
    m.ball(q - Z * r * 0.775, (r * 0.853, r * 0.852, r * k), "Water beads", 8, 5)


def blade(m, beads, p, phi, L, W, sag, rng, kind, fine=True):
    # A bowed midrib, a slight transverse fold, an asymmetrical point and rolling edges.
    v = az(phi)
    across = az(phi + pi / 2)
    roll = rng.uniform(-1.12, 1.09)
    twist = rng.uniform(-1.25, 1.14)
    slope = rng.uniform(-0.414, 0.876)
    drift = rng.gauss(0, 0.082)
    length = L * (1 - 0.146 * abs(sag))
    knots = (
        (0, 0.066, 0.197, 0.351, 0.54, 0.718, 0.851, 0.949, 1) if fine else (0, 0.28, 0.59, 0.846, 1)
    )
    vs = []
    line = []
    for t in knots:
        a = slope - 2 * sag * t
        q = (
            p
            + v * (length * (t - 0.12 * t**3))
            + Z * (L * (slope * t - sag * t * t) * 0.723)
            + drift * L * t * t * across
        )
        u = (Z - v * a).normalized()
        r = roll + twist * t
        d = across * cos(r) + u * sin(r)
        normal = u * cos(r) - across * sin(r)
        w = W * 0.5 * (0.006 + 0.994 * max(0, sin(pi * t**0.794)) ** 0.784)
        flap = normal * w * 0.198
        vs.extend([q - w * 0.923 * d - flap, q + normal * (0.03 * w), q + d * w - flap])
        line.append(q)
    m.add(vs, grid(vs, len(knots), 3), kind)
    if fine and p.y < 10.8 and rng.random() < 0.326:
        tapered(m, line[:6], W * 0.024, 0.00011, "Midirib", 4)
    if fine and rng.random() < 0.119 and line[-1].z < line[1].z:
        bead(beads, line[-1], rng.uniform(0.00061, 0.00204), rng.uniform(1.1, 1.76))
    if fine and rng.random() < 0.162:
        m.ball(line[rng.randint(2, 5)] + Z * 0.00063, (0.00141, 0.00122, 0.000778), "Water beads", 6, 4)


def spray(m, b, p, phi, rng, wide=False, full=True, stretch=1):
    # A fine branchlet carrying a distichous fan of leaves on alternate sides.
    L = rng.uniform(0.085, 0.159) * stretch
    v = az(phi)
    slope = rng.uniform(-0.53, 0.56)
    k = rng.choice([3, 4, 4, 5] if wide else [3, 4, 5, 5, 6])
    pts = []
    bend = rng.uniform(0.09, 0.47)
    tint = rng.choices([0, 1, 2, 3, 4, 5, 6, 7, 8], [17, 17, 9, 23, 16, 9, 2, 1, 6])[0]
    handed = rng.choice([-1, 1])
    for j in range(k + 1):
        t = j / k
        pt = p + v * (L * t) + Z * L * (slope * t - bend * t * t)
        pts.append(pt)
        if j == 0:
            continue
        a = phi + handed * (-1) ** j * rng.uniform(0.49, 1.21) * (1.14 - 0.669 * t)
        length = rng.uniform(0.107, 0.188) if wide else rng.uniform(0.071, 0.126)
        w = rng.uniform(0.013, 0.025) if wide else rng.uniform(0.008, 0.014)
        sag = rng.uniform(0.48, 1.22) + 0.12 * t - slope * 0.42
        mat = f"Leaf {(tint if rng.random() < 0.704 else rng.randrange(6))}"
        blade(m, b, pt, a, length, w, sag, rng, mat, full)
    tapered(m, pts, 0.00142, 0.00051, "Twig", 4)


def feather(m, b, root, ang, size, rng, wide=False, lush=True):
    # Keep the left gap between two runs open. Reorient whole laterals at their nodes.
    if (
        root.y > 0
        and root.x < -0.05 * root.y
        and -0.194 * root.y < root.x
        and root.z < 6.71 + 0.184 * root.y
    ):
        ang = pi + rng.uniform(-0.641, 0.561) if root.x < -0.121 * root.y else rng.uniform(-0.427, 0.51)
        size *= 0.741
    vec = az(ang)
    flank = az(ang + pi / 2)
    theta = rng.uniform(0.479, 1.1)
    down = rng.uniform(0.44, 1.08)
    crook = rng.uniform(-0.28, 0.27)
    pts = []
    count = rng.randint(7, 10) if not wide else rng.randint(5, 7)
    for j in range(count + 1):
        t = j / count
        p = root + size * (
            vec * (0.773 * t)
            + Z * (theta * t - down * t * t)
            + flank * (crook * t * t + 0.008 * (-1) ** j)
        )
        pts.append(p)
    tapered(m, pts, 0.00913 * size + 0.0009, 0.00132, rng.choice(["Twig", "Old twig"]), 6)
    for j, p in enumerate(pts[2:]):
        mirror = 1 if j % 2 else -1
        frac = (j + 2) / count
        side = ang + mirror * rng.uniform(0.545, 1.14)
        span = size * (1.237 - frac) * rng.uniform(0.226, 0.483)
        ds = az(side) * span
        second = [p, p + ds * 0.462 + Z * span * 0.166, p + ds - Z * span * 0.124]
        tapered(m, second, 0.0023, 0.00086, "Twig", 4)
        for k, pt in enumerate(second[1:]):
            if k == 0 and not lush:
                continue
            spray(m, b, pt, side + (k - 1) * mirror * 0.73, rng, wide)
        if j % 2 == 1 or lush:
            spray(m, b, p, side - mirror * 1.22, rng, wide)
    spray(m, b, pts[-1], ang, rng, wide)


def crown_library():
    # Linked geometry lives above the edge of the view. Foreground laterals are unique.
    templates = []
    for i in range(11):
        m = Mesh()
        r = Random(72551 + i)
        length = r.uniform(0.84, 1.5)
        v = xyz(1, 0, r.uniform(0.54, 1.02))
        ps = [
            v * (t * length) - Z * (t * t * length * r.uniform(0.49, 0.533))
            for t in [k / 8 for k in range(9)]
        ]
        tapered(m, ps, 0.01, 0.001, "Twig", 5)
        for j, p in enumerate(ps[2:]):
            a = r.uniform(0.49, 1.12) * (-1) ** j
            vec = az(a)
            end = p + vec * length * (0.329 - 0.031 * j)
            tapered(m, [p, p.lerp(end, 0.5) + Z * 0.056, end], 0.003, 0.001, "Twig", 4)
            for k in range(4):
                pt = p.lerp(end, k / 3)
                if k in (1, 2):
                    pt.z += 0.036
                for d in range(4):
                    t = az(a + (d - 1.5) * 0.41)
                    q = pt + t * r.uniform(0.06, 0.133) - Z * r.uniform(-0.018, 0.097)
                    w = t.cross(Z) * 0.0064
                    m.panel(
                        [pt, pt.lerp(q, 0.436) + w + Z * 0.013, q, pt.lerp(q, 0.434) - w + Z * 0.013],
                        f"Leaf {r.randrange(6)}",
                    )
        mesh = D.meshes.new(f"上层枝组 {i:02d}")
        mesh.from_pydata(m.v, [], m.f)
        for key in m.mats:
            mesh.materials.append(M[key])
        mesh.polygons.foreach_set("material_index", m.mid)
        mesh.update()
        templates.append(mesh)
    return templates


def cane(i, site, cols, library, stats, quick):
    poles, crowns, leaves, drops = cols
    x, y, d, sx, sy, start = site
    root = xyz(x, y, ground(x, y) - 0.031)
    rng = Random(34270 + i * 839)
    age = rng.choices(range(7), [15, 13, 21, 19, 17, 13, 2])[0]
    mat = f"Culm {age}"
    nodelist = internodes(d, rng)
    length = nodelist[-1]
    heading = rng.random() * tau
    sweep = az(heading)
    direction = xyz(sx, sy, 1)
    phase = rng.random() * tau
    rng.uniform(-0.08, 0.12)  # Preserve the azimuth sequence for this stand.
    arch = az(rng.uniform(0, pi)) * 0.137 + sweep * 0.039

    def coord(h):
        t = max(0, h) / length
        return (
            root
            + direction * h
            + sweep
            * (0.016 * sin(h * 2) + 0.013 * sin(h * 2.32 + phase) + 0.018 * sin(h * 0.68 + phase))
            + arch * (length * t**4.14)
            - Z * (length * 0.074 * t**5)
        )

    def radius(h):
        return 0.005 * d * max(0.026, (1 - h / length) / (1 - 1.3 / length)) ** 0.939

    stem, leaf, beads = Mesh(), Mesh(), Mesh()
    vsides = rng.randint(53, 79) if i < len(anchors) else 9
    scars = Mesh()
    prev = None
    node_data = []

    def turn(h, r, n, k=0):
        h = max(0, h)
        t1 = coord(h + 0.015) - coord(max(0, h - 0.015))
        u, v, w = frame(t1)
        q = coord(h)
        points = []
        for j in range(n):
            a = tau * j / n
            rr = r * (
                1
                + 0.022 * cos(2 * a + phase)
                + 0.011 * sin(3 * a + phase + h)
                + 0.007 * sin(6 * a + phase)
                + 0.004 * sin(15 * a + 0.7 * h)
            )
            crease = 0.00153 * sin(a + phase + k * pi) + 0.00052 * sin(2 * a + phase)
            if i < len(anchors):
                # Offset the ridge axially and carve shallow fissures following the grain.
                rr *= (
                    1
                    + 0.0064 * sin(11 * a + h * 4.785 + phase)
                    + 0.0065 * cos(17 * a + 4 * h + sin(4 * a))
                )
                crease += 0.000639 * cos(5 * a + phase) + 0.00038 * sin(9 * a + k)
            points.append(q + rr * (u * cos(a) + v * sin(a)) + w * crease)
        return points

    for j, h in enumerate(nodelist):
        r = radius(h)
        p = coord(h)
        detailed = i < len(anchors) and in_view(p, 0.48)
        vals = (
            [
                (-0.053, 1.013, None),
                (-0.026, 1.021, None),
                (-0.015, 1.040, None),
                (-0.006, 1.047, "Wax" if age in (0, 1, 3) else None),
                (-0.00228, 1.079, None),
                (0.00031, 1.084, "Brown scar"),
                (0.00209, 1.071, "Sheath"),
                (0.0046, 1.041, None),
                (0.012, 1.039, None),
                (0.016, 1.048, None),
                (0.019, 1.031, None),
                (0.044, 1.006, None),
            ]
            if detailed
            else [
                (-0.013, 1.017, None),
                (0, 1.057, None),
                (0.003, 1.047, "Brown scar"),
                (0.012, 1, None),
            ]
        )
        if j == 0:
            vals = [(0, 1, None)]
        if not detailed and i >= len(anchors):
            vals = [(-0.006, 1.028, None), (0.001, 1.04, "Brown scar")]
        if detailed and j > 0 and h - nodelist[j - 1] > 0.2:
            # Slight waisting between nodes.
            vals = [(-0.126, 0.985, None), (-0.087, 0.997, None)] + vals
        for off, sc, mm in vals:
            turn0 = turn(h + off * min(1, r / 0.033), r * sc, vsides, j)
            if prev is not None:
                stem.loft([prev, turn0], mm or mat)
            else:
                stem.panel(list(reversed(turn0)), mat)
            prev = turn0
        if detailed:
            sculpt_node(scars, stem, coord, radius, h, j, Random(5477 * i + j))
            rain = Random(83417 * j + i)
            water = Random(1289 * j + i)
            # Short rivulets collect below the sheath scar and split at interruptions.
            for _ in range(water.randint(2, 5)):
                a = water.uniform(-pi, -0.018)
                drip = []
                h1 = water.uniform(0.064, 0.195)
                for it in range(10):
                    dz = 0.002 + h1 * it / 9
                    h2 = max(0, h - dz)
                    a += water.uniform(-0.034, 0.032)
                    q = coord(h2) + az(a) * (radius(h2) * (0.997 + 0.068 * math.exp(-dz * 77)))
                    drip.append(q)
                width = water.uniform(0.00043, 0.00126)
                tapered(beads, drip, width, width * 0.38, "Water beads", 5)
                bead(beads, drip[-1], width * 1.32, 1.664)
            for k in range(rain.randint(3, 12)):
                ph = rain.uniform(-pi, 0.096)
                dz = rain.choice([-0.006, -0.002, 0.021, rain.uniform(0.046, 0.159)])
                c = coord(h + dz) + az(ph) * (radius(h + dz) * (1.065 if dz < 0 else 1.008))
                size = rain.uniform(0.00062, 0.00237)
                beads.ball(
                    c,
                    (size * 0.894, size * 0.746, size * rain.uniform(1.13, 2.16)),
                    "Water beads",
                    7,
                    5,
                )
            if rain.random() < 0.382:
                a = rain.uniform(pi, 2 * pi)
                dr = az(a)
                q = p + dr * (r * 1.039)
                end = q + dr * rain.uniform(0.002, 0.017) + Z * rain.uniform(0.013, 0.037)
                stem.tube([q, end], [r * 0.155, r * 0.066], "Brown scar", 8, True)
        node_data.append((j, p, r, h))
    stem.panel(prev, mat)
    culm = stem.build(f"毛竹 {i + 1:02d}  |  Ø {d:.1f} cm", poles)
    if i < len(anchors):
        unwrap_cane(culm, root, sx, sy, phase)
    sheath = scars.build(f"箨痕 {i + 1:02d}  /  Sheath relief", poles)
    culm["DBH cm"] = d
    culm["Stature m"] = length
    culm["Internodes"] = len(nodelist) - 1
    culm["Root m"] = list(root)
    stats["culms"] += 1
    side = phase
    for j, p, r, h in node_data:
        if p.z < start or j == len(node_data) - 1:
            continue
        side += pi + rng.uniform(-0.171, 0.17)
        t = max(0, h) / length
        span = lerp(1.46, 0.23, min(1, max(0, (t - 0.476) * 1.934)))
        for k in range(2):
            ang = side + (0.43 if k else -0.27) + rng.uniform(-0.16, 0.16)
            base = p + az(ang) * (r * 0.796)
            scale = span * rng.uniform(0.652, 0.994) * (1 if k == 0 else 0.67)
            # A real break in the canopy. Choose the outward-facing primary on the seaward edge.
            if (
                base.y > 4
                and 6.54 < base.z < 6.7 + 0.185 * base.y
                and -0.196 * base.y < base.x < -0.08 * base.y
            ):
                ang = math.pi - abs(ang % 1.221) if base.x < -0.126 * base.y else ang % 0.874
                scale *= 0.766
            if in_view(base, 1.387):
                feather(leaf, beads, base, ang, scale, Random(i * 11161 + j * 19 + k), False, True)
                stats["sprays"] += 1
            elif not quick or (p.z < 11 and abs(p.x) < 4.95):
                ob = obj(
                    f"梢 {i + 1:02d} • {j:02d}", library[(i + j * 3 + k * 7) % len(library)], crowns
                )
                ob.location = base
                ob.scale = (scale, scale, scale)
                ob.rotation_euler = (0.061 * sin(j), -0.142 + 0.089 * k, ang)
    rain_arm(leaf, beads, i, node_data)
    if i in (7, 10, 11, 13):
        tips(leaf, beads, i, node_data)
    if i in (5, 7, 8, 10, 11, 12, 14):
        from verge import lateral

        alt, phi, span, pitch, load = {
            5: (7.519, 0.32, 1.565, 0.786, 1.449),
            7: (7.513, -0.511, 1.11, 0.581, 1.708),
            8: (7.521, 0.916, 0.861, 0.26, 1.274),
            10: (7.652, 2.848, 1.024, 0.399, 1.487),
            11: (7.473, -2.702, 1.016, 0.277, 1.197),
            12: (7.338, -0.716, 1.169, 0.224, 1.157),
            14: (7.12, -2.861, 0.797, 0.3, 1.46),
        }[i]
        _, origin, _, _ = min(node_data, key=lambda n: abs(n[1].z - alt))
        for k in range(3):
            lateral(
                leaf,
                beads,
                origin,
                phi + 0.531 * k,
                span * (1 - 0.162 * k),
                load,
                pitch + 0.083 * k,
                [1, 3, 4][k],
                Random(473 * i + k),
                True,
            )
    from verge import hanging

    hanging(leaf, beads, i, node_data)
    leaf.build(f"低枝 {i + 1:02d}", leaves)
    beads.build(f"挂雨 {i + 1:02d}", drops)
    return culm, sheath


def canopy_reflections(g, stems):
    """Soft patches of sky reflected in wet bamboo on either side of the moon."""
    # Only the four culms and their raised scars catch these reflections.
    # Keep diffuse light, the foreground leaves and the light on the sea unchanged.
    for name, indices, source, target, power, width, height in (
        ("林隙  /  Inner pair", (3, 4), (-2.784, 5.89, 6.81), (-0.631, 5.36, 6.335), 14.5, 1.31, 1.72),
        (
            "林隙  /  Left margin",
            (0, 17),
            (-0.249, 6.99, 6.96),
            (-0.939, 5.29, 6.43),
            1.48,
            0.917,
            1.73,
        ),
    ):
        receivers = D.collections.new(name)
        for i in indices:
            for part in stems[i]:
                if part is not None:
                    receivers.objects.link(part)
        patch = light(name, source, power, (0.592, 0.77, 1.0), g, "AREA", width, target, sy=height)
        patch.data.shape = "ELLIPSE"
        patch.visible_diffuse = patch.visible_transmission = patch.visible_volume_scatter = False
        patch.light_linking.receiver_collection = receivers


def populate(g, quick=False):
    cols = [
        group(name, g)
        for name in [
            "01   立竹   /   Culms",
            "02   冠层   /   Upper crown",
            "03   下枝   /   Laterals & verge",
            "04   积雨   /   Beads",
        ]
    ]
    stats = Counter()
    sites = stand()
    library = crown_library()
    stems = [cane(i, site, cols, library, stats, quick) for i, site in enumerate(sites)]
    canopy_reflections(group("09   林隙   /   Reflected sky", g), stems)
    from verge import close_reeds, folded_boughs, lower_slope

    lower_slope(g, stats)
    folded_boughs(g, stats)
    close_reeds(g, stats)
    print("STAND", dict(stats), flush=True)


# The weight of wet branchlets bends the long branches below crown level.
# Each record selects a *real* node; no leaf clusters are suspended in camera space.
whorls = {
    1: [(8.794, 3.321, 1.158, 0.24)],
    2: [(8.438, 3.14, 0.74, 0.113)],
    5: [(6.745, 0.074, 1.587, 0.826), (7.302, -0.41, 1.262, 0.006)],
    6: [(7.72, 2.35, 1.616, -0.437)],
    7: [(7.346, -2.324, 0.647, 0.076), (7.59, -0.68, 1.141, -0.32)],
    8: [(7.504, -0.36, 0.93, -0.251)],
    9: [(7.398, 3.662, 1.72, -0.422), (8.17, 0.147, 1.411, -0.94)],
    10: [(7.841, 2.809, 1.384, -0.339), (7.586, -0.055, 1.19, -0.319)],
    11: [(7.503, -2.759, 1.031, -0.225)],
    12: [(7.238, -0.638, 1.059, -0.452)],
    13: [(7.52, -2.956, 1.044, -0.135)],
    14: [(7.293, -2.689, 0.816, -0.131)],
    16: [(7.109, 3.249, 0.702, -0.043)],
}


def rain_arm(leaf, drops, num, node_data):
    for k, (alt, a, size, lift) in enumerate(whorls.get(num, ())):
        _j, p, _rad, _h = min(node_data, key=lambda it: abs(it[1].z - alt))
        rng = Random(31779 + num * 59 + k * 394)
        along = az(a)
        normal = az(a + pi * 0.5)
        pts = []
        for i in range(12):
            t = i / 11
            pt = p + size * (
                t * along
                + (0.619 * t * (1 - t) + lift * t + 0.027 * sin(t * 12)) * Z
                + 0.084 * sin(3 * t) * normal
            )
            pts.append(pt + normal * rng.uniform(-0.021, 0.021))
        tapered(leaf, pts, 0.0106, 0.0023, f"Culm {num % 5}", 9)
        for i, p in enumerate(pts[1:]):
            u = (i + 1) / 11
            for face in (-1, 1):
                if i < 1 or rng.random() < 0.203:
                    continue
                v = az(a + face * rng.uniform(0.561, 1.31))
                v.z = rng.uniform(-0.494, 0.413)
                l = rng.uniform(0.19, 0.523) * (1.163 - 0.54 * u)
                ds = rng.uniform(0.23, 0.989)
                branch = [
                    p + v * l * t + Z * l * (0.356 * t - ds * t * t)
                    for t in [0, 0.233, 0.508, 0.746, 1]
                ]
                tapered(leaf, branch, 0.0044, 0.00113, "Old twig" if i % 3 == 0 else "Twig", 6)
                for no, w in enumerate(branch[1:]):
                    phi = a + face * (0.92 + (-1) ** no * 0.652) + rng.gauss(0, 0.202)
                    spray(leaf, drops, w, phi, rng, False, True, 1.191)
                    if no == 3 or rng.random() < 0.27:
                        spray(leaf, drops, w, phi - face * 0.97, rng, False, True, 1.104)


def tips(m, beads, i, nodes):
    # A few terminal sprays against open sky where the backlighting reveals their folds.
    z, a, reach, fall = {
        2: (7.47, 2.86, 0.391, 0.223),
        3: (7.32, 0.441, 0.519, 0.267),
        7: (7.48, -0.39, 0.526, 0.228),
        10: (7.62, -2.84, 0.711, 0.52),
        11: (7.45, -2.81, 0.486, 0.173),
        13: (7.834, 2.79, 0.731, 0.306),
    }[i]
    rng = Random(2693 + i)
    _, p, _r, _ = min(nodes, key=lambda n: abs(n[1].z - z))
    dr = az(a)
    ps = [
        p
        + (dr * reach + Z * 0.234) * t
        - Z * (fall + 0.234) * t * t
        + 0.032 * sin(8 * t) * az(a - 1.33)
        for t in [k / 8 for k in range(9)]
    ]
    tapered(m, ps, 0.0069, 0.0015, "Twig", 6)
    for j, q in enumerate(ps[2:]):
        s = (-1) ** j
        phi = a + s * rng.uniform(0.35, 1.34)
        v = az(phi) * rng.uniform(0.079, 0.249)
        end = q + v - Z * rng.uniform(0.016, 0.094)
        tw = [q, q + v * 0.373 + Z * 0.013, q.lerp(end, 0.73) + Z * 0.022, end]
        tapered(m, tw, 0.00253, 0.00083, "Old twig", 5)
        for idx, pt in enumerate(tw[1:]):
            for b in (-1, 1):
                length = rng.uniform(0.097, 0.147)
                blade(
                    m,
                    beads,
                    pt,
                    phi + b * rng.uniform(0.333, 1.26),
                    length,
                    rng.uniform(0.012, 0.017),
                    rng.uniform(0.91, 1.65),
                    rng,
                    f"Leaf {rng.choice([1, 2, 3, 4, 5])}",
                )
