"""Bamboo below the sight line. A small number of crowns bend above the edge of the bank.
Shoot, branch, branchlet and blade are articulated separately in world space.
"""

from math import cos, exp, pi, sin, tau
from random import Random

from forms import Mesh, Z, grid, group, xyz
from grove import az, bead, tapered
from weather import VFW, ground


def lamina(m, dew, p, heading, angle, fall, twist, L, W, shade, r, fine=False):
    # Integrate the tangent. The blade is nearly inextensible: it cannot grow longer as it sags.
    steps = 12 if fine else 6
    tangent = az(heading)
    left = az(heading + pi / 2)
    tilt = r.uniform(-0.721, 0.674)
    swept = r.uniform(-0.318, 0.293)
    asym = r.uniform(-0.13, 0.084)
    curl = r.uniform(0.059, 0.239)
    split = r.choice([7, 8, 9]) if r.random() < 0.058 and fine else -1
    pts = []
    spine = []
    tip = p.copy()
    for j in range(steps + 1):
        u = j / steps
        theta = angle - fall * (1 - (1 - u) ** 1.64)
        flat = tangent * cos(swept * u) + left * sin(swept * u)
        front = cos(theta) * flat + sin(theta) * Z
        across = left * cos(swept * u) - tangent * sin(swept * u)
        up = cos(theta) * Z - sin(theta) * flat
        if j:
            tip += front * (L / steps)
        psi = tilt + twist * (u * u - 0.21)
        d = across * cos(psi) + up * sin(psi)
        b = up * cos(psi) - across * sin(psi)
        w = 0.5 * W * (0.004 + 0.996 * sin(pi * u**0.725) ** 0.803)
        spine.append(tip.copy())
        pts.extend(
            [
                tip - w * (1 + asym) * d - w * b * curl,
                tip + (0.078 * w) * b,
                tip + d * w * ((0.404 if split == j else 1) - asym) - w * b * curl,
            ]
        )
    m.add(pts, grid(pts, steps + 1, 3), shade)
    if fine:
        if r.random() < 0.72:
            tapered(m, spine[:-2], 0.00031, 0.000063, "Midirib", 4)
        if r.random() < 0.13:
            bead(dew, spine[-1], r.uniform(0.00088, 0.00261), r.uniform(1.386, 1.919))
    elif r.random() < 0.017:
        bead(dew, spine[-1], r.uniform(0.00072, 0.00194), 1.295)


def fascicle(m, dew, p, heading, pitch, hue, r, fine=False):
    length = r.uniform(0.065, 0.153)
    count = r.choice([3, 4, 4, 5, 5])
    s = r.choice([-1, 1])
    branch = [p]
    l = r.uniform(0.074, 0.126) if not fine else r.uniform(0.122, 0.204)
    weight = r.uniform(0.579, 1.382)
    bend = r.uniform(0.21, 0.776)
    for j in range(count):
        u = (j + 1) / count
        ang = pitch - bend * u
        q = branch[-1] + (az(heading) * cos(ang) + Z * sin(ang)) * (length / count)
        branch.append(q)
        a = heading + (-1) ** j * s * r.uniform(0.716, 1.24) * (1 - u * 0.673)
        w = r.uniform(0.0077, 0.0147) if not fine else r.uniform(0.010, 0.021)
        colour = hue if r.random() < 0.72 else r.choice([0, 1, 2, 3, 4, 5, 6, 8])
        lamina(
            m,
            dew,
            q,
            a,
            r.uniform(0.13, 0.727) + ang * 0.561,
            weight + r.uniform(-0.13, 0.26),
            r.uniform(-1.12, 1.101),
            l * r.uniform(0.806, 1.103),
            w,
            f"Leaf {colour}",
            r,
            fine,
        )
    tapered(m, branch, 0.00086, 0.00034, "Twig", 4)


def lateral(m, dew, base, heading, L, drop, pitch, hue, r, close):
    # The whole branch yields to rain. The small shoots follow it, giving coherent, feathered silhouettes.
    forward = az(heading)
    offset = az(heading + pi / 2)
    drift = r.uniform(-0.144, 0.195)
    count = r.randint(6, 9)
    ps = [base]
    for j in range(1, count + 1):
        t = j / count
        a = pitch - drop * t**0.86
        p = ps[-1] + L / count * (
            cos(a) * forward + sin(a) * Z + (drift * t + 0.046 * (-1) ** j) * offset
        )
        ps.append(p)
    tapered(m, ps, L * 0.00568 + 0.00107, 0.00067, "Old twig" if r.random() < 0.416 else "Twig", 5)
    d = r.choice([-1, 1])
    for i, p in enumerate(ps[2:]):
        u = (i + 2) / count
        a = heading + (-1) ** i * d * r.uniform(0.436, 1.062) * (1.1 - 0.49 * u)
        h = pitch - drop * u
        side = az(a) * L * (1.168 - u) * r.uniform(0.22, 0.44)
        end = p + side + Z * side.length * (h * 0.71)
        knee = p.lerp(end, 0.489) + Z * side.length * 0.212
        tapered(m, [p, knee, end], 0.00192, 0.00085, "Twig", 4)
        fascicle(m, dew, end, a, h * 0.518, hue, r, close)
        if u < 0.86:
            fascicle(m, dew, knee, a + 0.302 * d, h * 0.77, hue, r, close)
        if i % 2 == 0:
            fascicle(m, dew, p, heading - 0.571 * d, h * 0.605, hue, r, close)
    fascicle(m, dew, ps[-1], heading, pitch - drop, hue, r, close)


def reed(m, dew, root, peak, heading, span, r, close=False, small=False):
    # Drooping apices lean into the channel. Different live stems carry a different weight.
    reach = az(heading) * r.uniform(0.216, 0.834) * span
    # Shorter growth along a shallow run down the slope. Evaluate at the
    # crown, leaving the roots and the overhanging sprays on either bank intact.
    x, y, _ = root + reach * 0.58
    run = 0.026 * y + 0.136 * sin(y * 0.768)
    width = 0.339 + 0.021 * y
    notch = exp(-(((x - run) / width) ** 4))
    peak = max(root.z + 0.57, peak - notch * max(0, 0.093 * y - 0.89))
    lift = peak - root.z
    tipbias = r.uniform(0.14, 0.372)
    tw = r.uniform(-0.11, 0.12) * span
    s0 = r.choice([0, 1, 1, 2, 3, 4, 5, 8])
    if r.random() < 0.053:
        s0 = 6
    points = []
    steps = r.randint(13, 19)
    for j in range(steps + 1):
        t = j / steps
        here = (
            root
            + Z * (lift * (t + 0.147 * sin(pi * t)) - 0.239 * t**7)
            + reach * (0.182 * t + 0.814 * t**3.4)
            + az(heading - 0.97) * (tw * t * t)
        )
        points.append(here)
    tapered(m, points, r.uniform(0.0091, 0.0188), 0.00134, "Culm 3", 6)
    phi = heading + r.uniform(-0.351, 0.303)
    for i in range(steps - r.randint(5, 8), steps + 1):
        if i < 0:
            continue
        u = i / steps
        phi += pi + r.uniform(-0.338, 0.33)
        length = span * (1.27 - u) * r.uniform(0.818, 1.153)
        load = r.uniform(1.054, 1.728) + tipbias
        lateral(m, dew, points[i], phi, length, load, r.uniform(0.432, 0.926), s0, r, close)
        if i % 3 == 0 and not small:
            lateral(
                m,
                dew,
                points[i],
                phi + r.uniform(0.491, 1.17),
                length * 0.781,
                load,
                r.uniform(0.43, 0.711),
                r.choice([0, 1, 3, 4, 5]),
                r,
                close,
            )
    lateral(m, dew, points[-1], heading, span * 0.46, r.uniform(0.606, 1.3), 0.391, s0, r, close)


def arching_culms(g):
    """A few rain-loaded stems bending over the run from both sides."""
    m, dew = Mesh(), Mesh()
    rng = Random(11916)
    for x, y, dx, dy, z, bow in (
        (-0.58, 18.2, 0.74, 0.45, 5.54, 0.23),
        (1.92, 24.3, -1.27, 0.68, 4.92, 0.52),
        (1.64, 22.8, -0.6, 0.34, 5.12, 0.32),
    ):
        a = xyz(x, y, ground(x, y) - 0.025)
        b = xyz(x + 0.13 * dx, y, z - 0.23)
        c = xyz(x + 0.34 * dx, y + dy, z + bow * 1.8)
        d = xyz(x + dx, y + dy, z)
        stem = []
        for i in range(19):
            t = i / 18
            s = 1 - t
            stem.append(a * s**3 + 3 * b * s * s * t + 3 * c * s * t * t + d * t**3)
        tapered(m, stem, 0.014, 0.0016, "Culm 3", 8)
        for i in range(9, 19):
            phi = (0 if dx > 0 else pi) + (-1) ** i * rng.uniform(0.39, 1.48)
            lateral(
                m,
                dew,
                stem[i],
                phi,
                rng.uniform(0.25, 0.55) * (1.68 - i / 18),
                rng.uniform(0.74, 1.30),
                0.591 - (i - 9) * 0.048,
                rng.choice([0, 1, 3, 4, 5]),
                rng,
                True,
            )
    m.build("垂枝  /  Overhanging crowns", g)
    dew.build("积雨  /  Rain on bent stems", g)


def lower_slope(g, stats):
    far = group("05   远坡   /   Bent crowns", g)
    bank = group("06   近岸   /   Edge of frame", g)
    arching_culms(bank)
    # 3–4 m culms rooted low on the reverse slope. Uneven crowns; individual leaves
    # project to just a few pixels even in the large print.
    r = Random(407177)
    for clump in range(17):
        m, dew = Mesh(), Mesh()
        y0 = r.uniform(21.81, 31.21)
        center = -0.017 + clump * 0.067 + r.uniform(-0.018, 0.018)
        spread = r.uniform(0.377, 1.07)
        n = r.randint(4, 7)
        base = r.uniform(4.998, 5.521)
        for j in range(n):
            y = y0 + r.uniform(-1.714, 1.788)
            u = center + r.gauss(0, 0.037)
            x = (u - 0.5) * VFW * y
            peak = base + 0.192 * sin(13 * u) + 0.12 * sin(28 * u) + r.uniform(-0.188, 0.265)
            if j == 0:
                peak = 5.748 + 0.188 * cos(23 * center) + 0.126 * sin(48 * center)
            if center < 0.242 or center > 0.89:
                peak += 0.233
            if clump in (9, 10):
                peak -= 0.123
            if clump in (5, 11):
                peak += 0.066
            if clump == 12:
                peak -= 0.082
            p = xyz(x, y, ground(x, y) - 0.039)
            reed(m, dew, p, peak + 0.05, r.uniform(0, tau), spread + 0.385, r, False, j > 1)
            stats["verge"] += 1
        m.build(f"临海枝组  {clump + 1:02d}", far)
        dew.build(f"雨脚  {clump + 1:02d}", far)
    # A smaller thicket climbs the shoulder at the left edge of the gap.
    side, beads = Mesh(), Mesh()
    local = Random(103303)
    for u, y, top, heading in (
        (0.193, 19.7, 6.162, 0.46),
        (0.223, 18.6, 6.081, 2.62),
        (0.241, 20.9, 6.204, 3.244),
        (0.228, 21.7, 6.056, 0.275),
    ):
        x = (u - 0.5) * VFW * y
        reed(side, beads, xyz(x, y, ground(x, y) - 0.02), top, heading, 1.016, local, False)
        stats["verge"] += 1
    side.build("左坡  /  Bank shoulder", far)
    beads.build("左坡积雨  /  Shoulder dew", far)
    # Keep negative space between successive planes. No continuous hedge next to the lens.
    for k, (u, y, top, width) in enumerate(
        [
            (0.017, 14.1, 6.38, 0.83),
            (0.19, 12.73, 6.28, 1.105),
            (0.302, 16.48, 5.192, 1.16),
            (0.536, 16.2, 4.781, 0.91),
            (0.743, 15.41, 5.336, 0.937),
            (0.948, 13.97, 6.101, 1.12),
            (0.075, 6.1, 5.91, 0.897),
            (0.315, 6.431, 5.31, 0.523),
            (0.652, 8.103, 5.532, 0.72),
            (0.903, 6.49, 5.607, 0.68),
            (0.036, 2.86, 5.89, 0.626),
            (0.191, 3.32, 5.894, 0.699),
            (0.998, 4.02, 5.885, 0.887),
        ]
    ):
        m, dew = Mesh(), Mesh()
        for j in range(3 if k < 6 else 2):
            xp = (u - 0.5) * VFW * y + r.gauss(0, 0.152)
            yp = y + r.uniform(-0.31, 0.312)
            p = xyz(xp, yp, ground(xp, yp) - 0.012)
            reed(m, dew, p, top + r.uniform(-0.224, 0.145), r.uniform(0, tau), width, r, y < 10, j > 0)
            stats["near"] += 1
        m.build(f"林缘  {k + 1:02d}", bank)
        dew.build(f"滴水  {k + 1:02d}", bank)


def folded_boughs(g, stats):
    # A second row downslope, seen at different distances through the gaps in front.
    inner = group("07   深处   /   Undulating thicket", g)
    for band, (y0, y1, n, crest, variability) in enumerate(
        [
            (27.76, 32.756, 71, 5.219, 0.248),
            (18.71, 24.72, 62, 5.242, 0.146),
            (11.4, 17.285, 41, 5.398, 0.126),
            (7.35, 11.12, 14, 5.584, 0.243),
        ]
    ):
        r = Random(13734 + 319 * band)
        for i in range(0, n, 7):
            m, water = Mesh(), Mesh()
            for j in range(i, min(n, i + 7)):
                u = (j + r.uniform(-0.313, 0.423)) / n
                y = r.uniform(y0, y1)
                x = (u - 0.5) * VFW * y
                q = xyz(x, y, ground(x, y) - 0.031)
                height = (
                    crest
                    + 0.116 * sin(15 * u + 0.877 * band)
                    + 0.069 * sin(37 * u - 0.361 * band)
                    + r.uniform(-variability, variability)
                )
                if 0.04 < u < 0.24 or u > 0.876:
                    height += r.uniform(0.208, 0.591)
                if u < 0.086:
                    height += 0.298
                reed(
                    m,
                    water,
                    q,
                    height,
                    r.uniform(0.22, 3.39),
                    r.uniform(1.08, 1.633) if band < 3 else r.uniform(0.63, 0.914),
                    r,
                    False,
                    True,
                )
                stats["lower tier"] += 1
            m.build(f"下坡  {band + 1}  ·  {i + 1}", inner)
            water.build(f"雨  {band + 1}  ·  {i + 1}", inner)
    # Three individual near-lens sprays. Their long leaves remain soft when focused offshore.
    for j, (x, y, peak, phi, w) in enumerate(
        [
            (-0.68, 2.49, 6.211, -0.54, 0.88),
            (-0.51, 3.244, 5.716, 0.047, 0.743),
            (0.85, 4.452, 5.997, -2.956, 0.899),
        ]
    ):
        m, drop = Mesh(), Mesh()
        q = xyz(x, y, ground(x, y) - 0.031)
        reed(m, drop, q, peak, phi, w, Random(653 + j), True)
        m.build(f"临镜 {j + 1}", inner)
        drop.build(f"近滴 {j + 1}", inner)

    # Long wind-bent blades on the close side of the slope break up the lower corners.
    for i, (u, y, z) in enumerate(
        [
            (-0.12, 4.28, 6.469),
            (-0.015, 4.97, 6.125),
            (0.095, 4.264, 6.12),
            (0.106, 4.711, 5.998),
            (1.054, 6.86, 5.865),
            (0.312, 3.444, 5.792),
            (0.878, 5.66, 5.979),
            (0.778, 4.31, 5.903),
        ]
    ):
        mesh, dew = Mesh(), Mesh()
        start = xyz((u - 0.5) * VFW * y, y, 0)
        start.z = ground(start.x, start.y) - 0.018
        end = xyz(start.x + 0.092 * sin(i), start.y + 0.19, z)
        stem = [start.lerp(end, j / 8) + xyz(0.186, 0.087, 0) * sin(j * pi / 8) for j in range(9)]
        tapered(mesh, stem, 0.0084, 0.001, "Culm 3", 7)
        for k, pt in enumerate(stem[-4:]):
            lateral(
                mesh,
                dew,
                pt,
                pi * ((i + k) % 2) + 0.52 + 0.49 * sin(i + k),
                0.541,
                1.34,
                0.448,
                [0, 1, 3, 4][k],
                Random(i * 478 + k),
                True,
            )
        mesh.build(f"下垂叶组 {i}", inner)
        dew.build(f"叶上水 {i}", inner)


def close_reeds(g, stats):
    """Crowns just below the eye break up the back-lit stems on the bank."""
    col = group("08   雨盖   /   At the shoulder", g)
    for k, (u, y, h, phi, width) in enumerate(
        [
            (-0.092, 8.767, 6.776, 1.111, 0.814),
            (0.04, 12.184, 6.659, 0.631, 0.848),
            (0.084, 6.383, 6.574, 2.53, 0.875),
            (-0.064, 4.939, 6.226, 1.92, 0.679),
            (0.112, 6.623, 6.219, 1.186, 0.69),
            (0.224, 7.422, 6.134, 2.614, 0.68),
            (0.352, 4.368, 5.861, 2.368, 0.693),
            (0.364, 7.083, 5.669, 0.822, 0.913),
            (0.442, 8.53, 5.573, 1.438, 0.91),
            (0.528, 7.743, 5.682, 2.042, 0.735),
            (0.623, 9.44, 5.566, 0.374, 0.854),
            (0.791, 6.086, 5.784, -0.36, 0.652),
            (1.064, 10.441, 5.945, 2.136, 0.958),
            (0.984, 9.23, 6.39, 0.434, 0.86),
            (0.914, 6.659, 5.924, 0.884, 0.832),
            (0.98, 4.364, 6.015, 2.877, 0.705),
            (-0.075, 1.622, 6.238, 0.537, 0.594),
            (0.111, 1.333, 6.051, 1.016, 0.463),
            (0.268, 2.112, 5.997, 2.718, 0.463),
            (0.643, 3.954, 5.824, 0.74, 0.476),
        ]
    ):
        m, dew = Mesh(), Mesh()
        r = Random(73042 + k * 137)
        for j in range(3):
            yp = y + r.uniform(-0.228, 0.233)
            xp = (u - 0.5) * yp * VFW + r.uniform(-0.097, 0.094)
            q = xyz(xp, yp, ground(xp, yp) - 0.036)
            reed(
                m,
                dew,
                q,
                h + j * 0.023,
                phi + r.uniform(-0.287, 0.223),
                width * r.uniform(0.78, 1.23),
                r,
                True,
                j == 2,
            )
            stats["margin"] += 1
        m.build(f"坡角  {k + 1:02d}", col)
        dew.build(f"悬滴  {k + 1:02d}", col)
    # In amongst the rooted culms, secondary fans occupy the otherwise bare space under each crown.
    r = Random(1185)
    for i in range(14):
        m, dew = Mesh(), Mesh()
        for j in range(5):
            y = r.uniform(11.96, 19.81)
            x = (r.uniform(i / 14, (i + 1) / 14) - 0.5) * VFW * y
            q = xyz(x, y, ground(x, y) - 0.016)
            reed(
                m,
                dew,
                q,
                r.uniform(4.863, 5.344),
                r.uniform(0, tau),
                r.uniform(0.823, 1.16),
                r,
                False,
                True,
            )
            stats["margin"] += 1
        m.build(f"坡内  {i + 1:02d}", col)
        dew.build(f"雨沫  {i + 1:02d}", col)


def drooping_tip(m, dews, root, direction, reach, fall, r):
    # A sparse terminal spray carrying water. Short alternating branchlets
    # follow the bend instead of repeating vertical cards below the stem.
    ahead = az(direction)
    left = az(direction + pi / 2)
    path = []
    for i in range(11):
        t = i / 10
        p = root + ahead * reach * t + left * (0.052 * sin(4.7 * t))
        p.z += (0.092 * t - (fall + 0.092) * t**2.27) + 0.006 * sin(12 * t)
        path.append(p)
    tapered(m, path, 0.0065, 0.0012, "Twig", 8)
    for i in (3, 5, 6, 8, 10):
        side = 1 if i in (3, 6, 10) else -1
        a = direction + side * r.uniform(0.428, 1.254)
        sc = r.uniform(0.12, 0.235) * (1.36 - i / 13)
        stem = [path[i]]
        for k in range(1, 5):
            t = k / 4
            tip = stem[0] + az(a) * sc * t + Z * sc * (0.24 * t - (i * 0.108 + 0.165) * t * t)
            stem.append(tip)
            phi = a + side * (-1) ** k * r.uniform(0.639, 1.326)
            lamina(
                m,
                dews,
                tip,
                phi,
                0.319 - 0.062 * i - 0.056 * k,
                r.uniform(0.824, 1.268),
                r.uniform(-0.798, 0.741),
                r.uniform(0.128, 0.213),
                r.uniform(0.015, 0.023),
                f"Leaf {r.randint(1, 5)}",
                r,
                True,
            )
        tapered(m, stem, 0.002, 0.00046, "Old twig", 6)


def hanging(m, dews, num, nodes):
    if num in (8, 9):
        _, origin, _, _ = min(nodes, key=lambda q: abs(q[1].z - 7.24))
        if num == 9:
            drooping_tip(m, dews, origin, 3.53, 0.747, 0.442, Random(1664))
        else:
            drooping_tip(m, dews, origin, 2.706, 0.507, 0.312, Random(2650))
    # Whorls emerge from real nodes at different depths above the standing bank.
    for i, (alt, phi, L, pitch, load) in enumerate(
        {
            0: [(7.216, 1.125, 0.253, 0.423, 1.294)],
            1: [
                (8.071, 0.041, 0.423, 0.17, 1.153),
                (7.975, 2.859, 0.792, 0.27, 1.178),
                (7.43, 2.597, 0.755, 0.19, 1.423),
            ],
            2: [
                (7.898, 0.032, 0.47, 0.263, 1.091),
                (7.267, 3.112, 0.496, 0.191, 1.077),
                (6.768, 2.727, 0.383, 0.436, 1.35),
            ],
            3: [(7.381, 2.926, 0.395, 0.33, 1.238)],
            5: [(7.211, -0.438, 1.045, 0.374, 1.682)],
            6: [(7.592, -0.312, 1.223, 0.534, 1.141)],
            8: [(7.527, 0.994, 0.604, 0.19, 1.146)],
            10: [(7.639, 2.813, 0.854, 0.166, 1.221)],
            12: [(7.497, 2.867, 0.513, 0.352, 1.388)],
            13: [(7.261, 0.683, 0.653, 0.382, 1.261)],
        }.get(num, ())
    ):
        _, p, _, _ = min(nodes, key=lambda q: abs(q[1].z - alt))
        rng = Random(28712 + num * 661 + i)
        for k in range(2):
            lateral(
                m,
                dews,
                p,
                phi + 0.411 * k,
                L * (1 - 0.227 * k),
                load,
                pitch - k * 0.167,
                rng.choice((0, 1, 3, 4)),
                rng,
                True,
            )
    if num != 3:
        return
    # The two arms of a low fork. Wet compound sprays droop off a rising lateral.
    _, p, _, _ = min(nodes, key=lambda q: abs(q[1].z - 6.396))
    rng = Random(36478)
    for k, (vec, bend) in enumerate(
        [(xyz(1.286, 0.47, 0.996), 0.068), (xyz(0.698, 0.758, 1.103), 0.139)]
    ):
        branch = []
        for j in range(14):
            t = j / 13
            q = p + vec * t + Z * (bend * sin(t * pi)) + xyz(0.008, 0.008, 0.012) * sin(j * 2.77)
            branch.append(q)
        tapered(m, branch, 0.0165 - 0.006 * k, 0.0024, "Culm 3", 9)
        for j, q in enumerate(branch[2:-1]):
            if j not in ((6, 9) if k == 0 else (3, 8)):
                continue
            phi = 0.63 + (-1) ** j * rng.uniform(0.44, 1.367)
            lateral(
                m,
                dews,
                q,
                phi,
                rng.uniform(0.174, 0.286),
                rng.uniform(1.37, 1.81),
                rng.uniform(0.373, 0.658),
                rng.choice([1, 3, 5]),
                rng,
                True,
            )
