"""A fictional 40.35 m steel passenger ferry. Bow +X, starboard -Y.
The passenger deck, bridge, windows, seating and guardrails share metric stations.
"""

import itertools
import math
import random
from math import cos, pi, sin

from forms import Mesh, S, V, X, Y, Z, grid, light, linear_motion, obj, xyz
from mathutils import Matrix
from saloon import companion_opening, interior, saloon_deck
from surfaces import surface
from weather import HEADING, HEEL, SHIP, VESSEL_V

P, Z0 = xyz, 1.53
AFT = -13.26
FRONT = 13.26
ROOF = 4.31
SIDE = 3.37


def rod(m, a, b, r=0.02, mat="Silver", n=8):
    m.cyl(a, b, r, mat, n)


def rails(m, stations, height=1.005, step=1.14, paint="Off white"):
    pts = [V(s) for s in stations]
    for a, b in itertools.pairwise(pts):
        n = max(1, math.ceil((b - a).length / step))
        for j in range(n):
            p = a.lerp(b, j / n)
            rod(m, p, p + height * Z, 0.0175, paint)
            rod(m, p, p + 0.018 * Z, 0.082, "Gunmetal", 12)
            rod(m, p + 0.018 * Z, p + 0.086 * Z, 0.037, "Off white", 12)
    rod(m, pts[-1], pts[-1] + height * Z, 0.0175, paint)
    for f in (0.29, 0.61, 1):
        m.tube(
            [p + height * f * Z for p in pts],
            0.024 if f == 1 else 0.0115,
            "Handrail" if f == 1 else paint,
            8,
        )


def lifering(m, p, s=-1):
    p = V(p)
    m.hoop(p, X, Z, 0.341, 0.064, "Vermilion", 36)
    for k in range(4):
        m.hoop(p, X, Z, 0.341, 0.067, "Off white", 5, k * pi * 0.5 + 0.659, 0.25)
    m.hoop(p, X, Z, 0.43, 0.011, "Bleached line", 28)
    for k in range(4):
        q = X * cos(k * pi * 0.5 + 0.784) + Z * sin(k * pi * 0.5 + 0.784)
        rod(m, p + 0.369 * q, p + 0.438 * q, 0.011, "Bleached line")
    for d in (-0.24, 0.24):
        m.block(p + P(d, -s * 0.08, -0.18), (0.036, 0.09, 0.235), "Alloy")


# Stations on the upper strake, with flare towards the bow.
STATIONS = [
    (-20.1, 2.67),
    (-19.69, 3.376),
    (-18.53, 3.91),
    (-16.7, 4.14),
    (-12.1, 4.19),
    (-4.52, 4.2),
    (3.5, 4.2),
    (9.86, 4.19),
    (12.7, 4.115),
    (14.33, 3.94),
    (15.65, 3.65),
    (16.83, 3.183),
    (17.91, 2.53),
    (18.91, 1.69),
    (19.71, 0.798),
    (20.25, 0.034),
]


def camber(x):
    return 0.64 * max(0, (x - 9.8) / 10.45) ** 2 + 0.12 * max(0, (-x - 13) / 7.1) ** 2


def hull(g, parent):
    m, deck = Mesh(), Mesh()

    def waterline(h, w, stem):
        side = []
        for x, b in STATIONS:
            fore = max(0, (x - 7) / 13.25)
            aft = max(0, (-x - 12) / 8.1)
            xx = x - fore**3 * stem + aft**3 * max(0, stem - 0.4) * 1.42
            z = h + camber(x) * max(0, (h + 0.7) / 2.23)
            side.append(P(xx, -b * w * (1 - 0.082 * fore * (1 - w)), z))
        return side + [P(q.x, -q.y, q.z) for q in reversed(side)]

    levels = [
        (-1.86, 0.12, 3.64),
        (-1.8, 0.44, 2.7),
        (-1.58, 0.72, 2.13),
        (-1.31, 0.868, 1.82),
        (-0.98, 0.942, 1.49),
        (-0.43, 0.979, 1.22),
        (0, 0.989, 1.08),
        (0.14, 0.991, 0.935),
        (0.315, 0.994, 0.84),
        (1.19, 1, 0.22),
        (1.43, 1, 0),
        (Z0, 1, 0),
    ]
    rings = [waterline(*a) for a in levels]
    for j, (p, q) in enumerate(itertools.pairwise(rings)):
        m.loft([p, q], "Tank red" if j < 6 else "Steel blue")
    companion_opening(m, rings[-1])
    m.panel(list(reversed(rings[0])), "Tank red")
    for z, r, mat in [
        (0.91, 0.092, "Rubber"),
        (0.795, 0.021, "Off white"),
        (1.49, 0.064, "Steel blue"),
    ]:
        ring = waterline(z, 1.001, 0.25 * (1.5 - z))
        m.tube(ring + [ring[0]], r, mat, 10)
    for side in (-1, 1):

        def sidewall(i, side=side):
            return [P(x, b * side, Z0 + camber(x)) for x, b in STATIONS[i:]]

        top = sidewall(8)
        m.loft(
            [
                top + list(reversed([q - side * Y * 0.028 for q in top])),
                [q + Z * 0.87 for q in top]
                + list(reversed([q - side * Y * 0.028 + Z * 0.87 for q in top])),
            ],
            "Porcelain",
            False,
            True,
        )
        m.tube([q + 0.88 * Z for q in top], 0.048, "Steel blue", 10)
        for q in top[:-1]:
            rod(m, q - 0.19 * side * Y, q - 0.05 * side * Y + 0.84 * Z, 0.041, "Off white")
        rail = [p + P(0, -side * 0.075, 0) for p in sidewall(0)[:5]]
        rails(m, rail)
        rails(m, [P(-10.5, side * 4.11, Z0), P(12.72, side * 4.06, Z0 + 0.05)])
        for x in (-16.9, -12.7, -7.8, -3.1, 2.85, 9.1, 13.35):
            y = side * (4.175 if x < 13 else 4.02)
            deck.block((x, y, 1), (0.35, 0.146, 1.35), "Rubber")
            for z in (0.55, 1.16, 1.46):
                rod(m, (x, y, z), (x, y + 0.101 * side, z), 0.039, "Alloy")
        for x in (-18.6, -15.5, 14.44, 16.25):
            y = (3.05 if x < 15 else 2.29) * side
            h = Z0 + camber(x)
            deck.block((x, y, h + 0.061), (0.852, 0.442, 0.126), "Gunmetal")
            for d in (-0.245, 0.245):
                rod(m, (x + d, y, h + 0.15), (x + d, y, h + 0.55), 0.111, "Gunmetal", 12)
                rod(m, (x + d, y, h + 0.51), (x + d, y, h + 0.58), 0.147, "Gunmetal", 12)
        for x in (-17.23, -14.6, 13.62):
            y = side * (4.25 if x < 0 else 4.19)
            m.hoop((x, y, 0.91), X, Z, 0.407, 0.135, "Rubber")
            for a in (-1, 1):
                rod(
                    m,
                    (x + a * 0.24, y, 1.26),
                    (x + a * 0.33, y - side * 0.268, 1.86),
                    0.028,
                    "Bleached line",
                )
    rails(m, [(-20, -2.64, 1.65), (-20, 2.64, 1.65)])
    # Foredeck windlass, two drums, riding pawls, centre fairlead.
    for y in (-0.544, 0.544):
        deck.block((16.06, y, 1.91), (0.88, 0.61, 0.39), "Alloy")
        rod(m, (16.06, y - 0.32, 2.17), (16.06, y + 0.32, 2.17), 0.218, "Gunmetal", 18)
        for t in (-0.24, 0.24):
            rod(m, (16.06, y + t, 2.17), (16.06, y + t + 0.04, 2.17), 0.30, "Alloy", 20)
        m.tube([(16.04, y, 2.4), (17.7, y, 2.26), (18.78, y, 2.15)], 0.037, "Cable")
    for y in (-1.45, 1.45):
        rod(m, (-15.45, y, -1.135), (-18.879, y, -1.284), 0.094, "Gunmetal")
        for i in range(4):
            rot = Matrix.Rotation(i * pi / 2, 3, "X") @ Matrix.Rotation(0.479, 3, "Z")
            m.ball(
                P(-18.88, y, -1.284) + rot @ P(0, 0, 0.339), (0.071, 0.151, 0.364), "Brass", 11, 6, rot
            )
        deck.block((-19.661, y, -0.87), (0.857, 0.082, 1.736), "Tank red")
    m.build("01   船体   /   Plating, sheer, fenders & deck gear", g, parent)
    deck.build("02   导缆   /   Fairleads & bollards", g, parent, 0.015)


def bezel(c, dx, dy, width, height, radius):
    path = []
    for i, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(9):
            angle = pi * 0.5 * (i + k / 8)
            path.append(
                c
                + dx * (a * (width / 2 - radius) + radius * cos(angle))
                + dy * (b * (height / 2 - radius) + radius * sin(angle))
            )
    return path


def opening(skin, trim, glass, c, dx, dy, w, h, r, kind="Cabin glass", bar=True):
    # Each corner has a solid steel return and a stepped clamping ring seated outside it.
    normal = dx.cross(dy).normalized()
    hole = bezel(c, dx, dy, w, h, r)
    for i, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = c + dx * (w * a * 0.5) + dy * (h * b * 0.5)
        pts = hole[9 * i : 9 * i + 9]
        for p1, p2 in itertools.pairwise(pts):
            skin.panel([q, p2, p1], "Porcelain")
        for j in (1, 4, 7):
            screw = pts[j] + (pts[j] - (q - dx * r * a - dy * r * b)).normalized() * 0.033
            trim.cyl(screw + normal * 0.008, screw + normal * 0.024, 0.009, "Gunmetal", 8)
    prior = None
    for lip, outside, m in [
        (-0.051, 0.004, "Porcelain"),
        (-0.048, 0.019, "Alloy"),
        (-0.031, 0.029, "Alloy"),
        (-0.009, 0.026, "Alloy"),
        (0.002, 0.018, "Rubber"),
        (0.023, 0.019, "Rubber"),
        (0.037, 0.004, "Rubber"),
        (0.037, -0.046, "Rubber"),
        (0.034, -0.096, "Alloy"),
    ]:
        rim = bezel(c + normal * outside, dx, dy, w - 2 * lip, h - 2 * lip, r - lip)
        if prior is not None:
            trim.loft([prior, rim], m)
        prior = rim
    glass.sheet(c - normal * 0.036, dx, dy, w - 0.059, h - 0.059, r - 0.03, kind, 8)
    if bar:
        for off, mat in ((-0.036, "Alloy"), (-0.008, "Rubber")):
            q = c + normal * off
            trim.cyl(q - dy * (h * 0.5 - 0.013), q + dy * (h * 0.5 - 0.013), 0.018, mat, 9)
        if abs(dx.x) > 0.95:
            trim.block(c + normal * 0.015 - dy * 0.142, (0.054, 0.036, 0.094), "Alloy")


def passenger_deck(g, parent):
    shell, trim, pipe, glass = Mesh(), Mesh(), Mesh(), Mesh()
    low, high = 2.306, 3.531
    pitch = (FRONT - AFT) / 14
    saloon_deck(shell, Z0)
    shell.sheet((-0.1, 0, ROOF - 0.093), X, Y, 27.54, 8.22, 0.412, "Cap rail", 9, 0.203)
    shell.block((0, 0, ROOF - 0.212), (26.485, 6.711, 0.066), "Mica")
    for sign in (-1, 1):
        y = sign * SIDE
        shell.block((0, y, (low + Z0) * 0.5), (26.52, 0.096, low - Z0), "Porcelain")
        shell.block((0, y, (high + 4.158) * 0.5), (26.52, 0.096, 4.158 - high), "Porcelain")
        # A narrow exterior passage makes the reveal under the boat deck about 68 cm deep.
        for j in range(14):
            cx = AFT + pitch * (j + 0.5)
            width = 1.536 if j not in (0, 13) else 1.137
            d = (pitch - width) * 0.5
            for a in (-1, 1):
                shell.block(
                    (cx + a * (width + d) / 2, y, (low + high) / 2), (d, 0.096, high - low), "Porcelain"
                )
            opening(
                shell,
                trim,
                glass,
                P(cx, y + 0.048 * sign, (low + high) * 0.5),
                -sign * X,
                Z,
                width,
                high - low,
                0.141,
                bar=j not in (0, 3, 5, 6, 8, 11, 13),
            )
            pillar = cx + pitch / 2
            # Painted tablet brackets below each deck beam and a cable run on insulators.
            pipe.beam(P(pillar, y, 4.068), P(pillar, sign * 4.08, 4.068), 0.059, 0.079, "Off white")
            pipe.beam(P(pillar, y, 3.743), P(pillar, sign * 3.836, 4.087), 0.036, 0.056, "Off white")
            if j % 3 == 0:
                q = P(cx, sign * 3.61, 4.11)
                pipe.cyl(q, q - Z * 0.074, 0.084, "Off white", 10)
                pipe.ball(q - Z * 0.099, (0.063, 0.064, 0.082), "Alloy", 10, 6)
            if j in (0, 5, 10, 13):
                xx = pillar - 0.065
                points = [
                    P(xx, sign * 3.589, 4.141),
                    P(xx, sign * 3.582, 4.057),
                    P(xx, sign * 3.491, 3.922),
                    P(xx, sign * 3.491, 1.622),
                ]
                pipe.tube(points, 0.034, "Off white", 11)
                for z in (1.88, 3.067, 3.804):
                    pipe.cyl((xx, sign * 3.491, z), (xx, sign * 3.491, z + 0.04), 0.043, "Alloy", 12)
            shell.block((pillar - 0.078, sign * 4.064, 4.232), (0.031, 0.093, 0.181), "Cap rail")
        for level in (3.88, 3.921):
            path = [
                P(AFT + i * 0.473, sign * 3.441, level - 0.036 * abs(sin(i * 0.787))) for i in range(57)
            ]
            pipe.tube(path, 0.0107, "Cable", 6)
        # The handrail is supported by thin stanchions above a low bulwark.
        skirt = P(0, sign * 4.079, 1.884)
        shell.block(skirt, (26.56, 0.037, 0.672), "Porcelain")
        for i in range(36):
            q = P(AFT + i * 26.52 / 35, sign * 4.079, 2.216)
            pipe.cyl(q, q + Z * 0.331, 0.016, "Off white", 7)
        pipe.tube([(AFT, sign * 4.079, 2.551), (FRONT, sign * 4.079, 2.551)], 0.028, "Handrail", 10)
        shell.block((0, sign * 4.111, 4.168), (26.946, 0.03, 0.041), "Handrail")
        for x in (AFT, FRONT):
            shell.block(
                (x, sign * (SIDE + 0.61) * 0.5, 2.883), (0.095, SIDE - 0.61, 2.696), "Porcelain"
            )
            if sign < 0:
                shell.block((x, 0, 3.937), (0.09, 1.22, 0.56), "Porcelain")
            shell.block((x, sign * 0.31, 2.618), (0.05, 0.61, 2.08), "Steel blue")
            glass.sheet(
                (x + (0.032 if x > 0 else -0.032), sign * 0.31, 2.996),
                Y,
                Z,
                0.43,
                0.84,
                0.06,
                "Cabin glass",
                6,
            )
    shell.build("03   客舱   /   Sheltered saloon", g, parent, 0.005)
    trim.build("04   窗框   /   Pressed gaskets and catches", g, parent)
    pipe.build("05   通道   /   Pillars & scuppers", g, parent)
    glass.build("06   舷窗   /   Recessed panes", g, parent)


def bridge(g, parent):
    shell, lines, glass, control = Mesh(), Mesh(), Mesh(), Mesh()
    # Chamfered pilothouse and a short mess abaft the door. Six front lights under a visor.
    x0, w = 4.972, 3.29
    z0, z1, z2, z3 = ROOF, 5.417, 6.316, 6.764
    corners = [
        P(x0, -w, 0),
        P(11.636, -w, 0),
        P(12.452, -2.276, 0),
        P(12.452, 2.276, 0),
        P(11.636, w, 0),
        P(x0, w, 0),
    ]

    def ring(z):
        rake = max(0, min(1, (z - z1) / (z2 - z1)))
        return [p + P(0.154 * max(0, (p.x - 10.7) / 1.752) * rake, 0, z) for p in corners]

    for a, b in ((z0, z1), (z2, z3)):
        shell.loft([ring(a), ring(b)], "Porcelain", False, True)
    for s in (-1, 1):
        y = s * w
        # Sections between the narrow side lights. All panes are recessed.
        edge = x0
        for ix, (cx, span) in enumerate(
            (
                (5.711, 0.511),
                (6.963, 0.538),
                (8.48, 0.617),
                (9.524, 0.789),
                (10.602, 0.904),
                (11.376, 0.393),
            )
        ):
            low = cx - span / 2
            shell.block(
                ((edge + low) / 2, y - s * 0.032, (z1 + z2) / 2),
                (low - edge, 0.064, z2 - z1),
                "Porcelain",
            )
            edge = cx + span / 2
            if ix == 2:
                shell.sheet((cx, y, 5.462), X, Z, 0.963, 2.092, 0.089, "Alloy", 7, 0.049)
                shell.sheet(
                    (cx, y + s * 0.037, 5.462), X, Z, 0.883, 2.012, 0.078, "Off white", 7, 0.061
                )
                shell.sheet((cx, y + s * 0.079, 5.872), X, Z, 0.656, 0.801, 0.094, "Rubber", 7, 0.029)
                shell.sheet((cx, y + s * 0.097, 5.872), X, Z, 0.596, 0.751, 0.081, "Ink", 7, 0.015)
                rod(
                    lines,
                    (cx + 0.104, y + s * 0.133, 5.241),
                    (cx + 0.335, y + s * 0.133, 5.241),
                    0.023,
                    "Silver",
                )
                for z in (4.67, 5.931):
                    shell.block((cx - 0.47, y + s * 0.077, z), (0.183, 0.053, 0.086), "Silver")
                    rod(
                        lines,
                        (cx - 0.468, y + s * 0.118, z - 0.103),
                        (cx - 0.468, y + s * 0.118, z + 0.086),
                        0.026,
                        "Alloy",
                    )
            else:
                cut = 0.094 if ix < 2 else 0.032
                for z in (z1 + cut / 2, z2 - cut / 2):
                    shell.block((cx, y - 0.032 * s, z), (span, 0.064, cut), "Porcelain")
                opening(
                    shell,
                    lines,
                    glass,
                    P(cx, y, (z1 + z2) * 0.5),
                    -s * X,
                    Z,
                    span,
                    z2 - z1 - 2 * cut,
                    0.091 if ix < 2 else 0.067,
                    "Wheelhouse glass",
                    False,
                )
                rod(
                    lines,
                    (low - 0.066, y + s * 0.035, z2 - 0.016),
                    (edge + 0.061, y + s * 0.035, z2 - 0.016),
                    0.025,
                    "Alloy",
                    8,
                )
        shell.block(
            ((edge + 11.737) / 2, y - s * 0.032, (z1 + z2) / 2),
            (11.737 - edge, 0.064, z2 - z1),
            "Porcelain",
        )
        # Rear annex reaches the foredeck with a covered sidelight and rimmed freeing ports.
        for xx in [5.104, 7.912]:
            rod(lines, (xx, 3.41 * s, 4.34), (xx, 3.41 * s, 6.798), 0.032, "Off white")
            for z in (4.69, 5.715, 6.425):
                rod(lines, (xx, 3.308 * s, z), (xx, 3.45 * s, z), 0.015, "Gunmetal", 6)
    for idx, n in ((1, 1), (2, 6), (3, 1), (5, 4)):
        a, b = ring(z1)[idx], ring(z1)[(idx + 1) % 6]
        upa, upb = ring(z2)[idx], ring(z2)[(idx + 1) % 6]
        h = ((upb + upa) - (a + b)) * 0.5
        unit = (b - a).normalized()
        height = h.normalized()
        normal = unit.cross(height).normalized()
        for j in range(n):
            c = (a.lerp(b, (j + 0.5) / n) + upa.lerp(upb, (j + 0.5) / n)) * 0.5
            span = (b - a).length / n
            gap = 0.072
            for k in (-1, 1):
                p = c + unit * k * (span - gap) / 2
                shell.panel(
                    [
                        p + unit * dx * gap * 0.5 + h * dy * 0.5
                        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ],
                    "Porcelain",
                )
            opening(
                shell,
                lines,
                glass,
                c,
                unit,
                height,
                span - 2 * gap,
                h.length,
                0.047,
                "Wheelhouse glass",
                False,
            )
            if idx != 5:
                pivot = c + h * 0.473 + normal * 0.071
                base = c - h * 0.219 - unit * 0.196 + normal * 0.089
                rod(lines, pivot, base, 0.012, "Gunmetal")
                rod(lines, base - h * 0.221, base + h * 0.516, 0.011, "Rubber")
                rod(lines, pivot, pivot + normal * 0.042, 0.046, "Alloy")
    # A narrow, tapered extension at the top throws a real shadow over the windscreen.
    cap = [
        (4.816, -3.519),
        (8.45, -3.519),
        (9.317, -3.876),
        (11.795, -3.876),
        (13.037, -2.48),
        (13.037, 2.48),
        (11.795, 3.876),
        (9.317, 3.876),
        (8.45, 3.519),
        (4.816, 3.519),
    ]

    def capring(z, f):
        return [P(9 + (x - 9) * f, y * f, z) for x, y in cap]

    shell.loft(
        [capring(6.368, 1.032), capring(6.425, 1.03), capring(6.957, 0.966)],
        "Wheelhouse gutter",
        False,
        True,
    )
    shell.loft([capring(6.946, 0.97), capring(6.99, 0.978)], "Off white", False, True)
    shell.loft([capring(6.984, 0.96), capring(7.005, 0.96)], "Deck green", False, True)
    shell.loft([capring(6.375, 1.032), capring(6.409, 1.033)], "Handrail", False)
    for s in (-1, 1):
        # Side plating ends in a sloping coaming.
        band = [
            P(a, s * 3.983, z) for a, z in [(4.827, 4.22), (10.2, 4.22), (9.643, 5.202), (4.827, 5.202)]
        ]
        shell.loft([band, [p + Y * (s * 0.027) for p in band]], "Bridge coaming", False, True)
        lines.tube([band[3], band[2], band[1]], 0.037, "Off white", 9)
        for xx in (5.046, 6.867, 8.936):
            rod(lines, (xx, 4.019 * s, 4.239), (xx, 4.019 * s, 5.179), 0.006, "Alloy", 7)
        # Narrow navigation light screen sits on the edge of the roof.
        shell.block((9.565, s * 3.434, 7.196), (0.697, 0.026, 0.405), "Ink")
        shell.block((9.217, s * 3.602, 7.196), (0.034, 0.363, 0.398), "Ink")
        q = P(9.36, s * 3.578, 7.047)
        rod(lines, q, q + Z * 0.241, 0.078, "Gunmetal", 18)
        lens = "Starboard lamp" if s < 0 else "Port lamp"
        for j in range(6):
            z = 0.061 + j * 0.019
            lines.tube(
                [q + Z * (z + a) for a in (0, 0.006, 0.009, 0.017)],
                [0.079, 0.085, 0.085, 0.079],
                lens,
                20,
            )
        for j in range(4):
            post = q + P(0.089 * cos(j * pi / 2 + 0.47), 0.089 * sin(j * pi / 2 + 0.47), 0)
            rod(lines, post + 0.047 * Z, post + 0.182 * Z, 0.005, "Gunmetal", 6)
        for z in (0.054, 0.185):
            rod(lines, q + z * Z, q + (z + 0.014) * Z, 0.094, "Gunmetal", 20)
        light(
            "航灯",
            q + Z * 0.116 + Y * s * 0.122,
            0.191,
            (0.155, 1, 0.534) if s < 0 else (1, 0.043, 0.021),
            g,
            "POINT",
            0.067,
            parent=parent,
        )
        # Two rails on the flying bridge. No rail across the lamp sectors.
        path = [
            P(x, y * s, 7.004)
            for x, y in [
                (4.97, 3.239),
                (7.334, 3.239),
                (8.51, 3.239),
                (10.961, 3.573),
                (11.647, 3.581),
                (12.715, 2.38),
                (12.715, 0),
            ]
        ]
        for a, b in itertools.pairwise(path):
            n = max(1, math.ceil((b - a).length / 1.224))
            for j in range(n):
                p = a.lerp(b, j / n)
                rod(lines, p, p + 0.756 * Z, 0.013, "Off white", 8)
        for dz in (0.365, 0.756):
            lines.tube([q + Z * dz for q in path], 0.016 if dz > 0.5 else 0.01, "Off white", 7)
    # Wheelhouse equipment and the chartroom are physically separated.
    control.block((8.944, 1.18, 5.352), (0.061, 4.18, 2.083), "Mica")
    control.block((11.826, 0, 4.822), (0.799, 4.568, 0.96), "Gunmetal")
    for j in (-1, 0, 1):
        control.block((11.642, j * 1.246, 5.347), (0.239, 0.777, 0.409), "Rubber")
        control.block((11.511, j * 1.246, 5.364), (0.017, 0.691, 0.311), "Instrument")
    light(
        "Console",
        (11.499, -1.82, 5.491),
        2.36,
        (0.226, 0.576, 0.628),
        g,
        "AREA",
        0.512,
        (10.02, -2.179, 5.716),
        0.18,
        parent,
    )
    light(
        "Chart table",
        (7.338, -0.387, 6.23),
        24.3,
        (1, 0.475, 0.176),
        g,
        "AREA",
        0.682,
        (7.284, 1.953, 5.195),
        0.313,
        parent,
    )
    light(
        "Dimmer",
        (9.449, 1.719, 6.229),
        12.18,
        (1, 0.497, 0.224),
        g,
        "AREA",
        0.32,
        (9.476, 2.306, 5.415),
        0.115,
        parent,
    )
    control.block((9.469, 2.514, 5.23), (0.97, 0.665, 0.886), "Mica")
    control.block((9.467, 2.638, 6.117), (0.337, 0.09, 0.035), "Reading lights")
    shell.build("11   驾驶台   /   Visor, house & wings", g, parent, 0.004)
    lines.build("12   挡雨   /   Gaskets, wipers and sidelights", g, parent)
    glass.build("13   风挡   /   Raked screens", g, parent)
    control.build("14   操纵台   /   Console", g, parent, 0.016)


def signal(g, parent):
    m, box = Mesh(), Mesh()
    # Plated mast footing, tubular mast, stays, antennae and open scanner.
    A = P(9.304, 0, 7.005)
    box.block(A + Z * 0.092, (1.05, 0.856, 0.186), "Alloy")

    def u(t):
        return A + P(-0.16 * t, 0, t * 0.821)

    m.tube([u(0), u(0.64), u(3.4), u(5.27)], [0.178, 0.143, 0.086, 0.056], "Off white", 18, True)
    for s in (-1, 1):
        rod(m, A + P(-0.91, s * 0.933, 0), u(2.19), 0.048, "Off white")
        rod(m, A + P(0.817, s * 0.55, 0), u(1.27), 0.055, "Off white")
        rod(m, u(3.36) + Y * s * 1.435, u(2.79), 0.028, "Off white")
        rod(m, u(4.02), A + P(-1.34, 2.72 * s, 0), 0.007, "Cable", 5)
        rod(m, u(4.46), A + P(2.38, 2.65 * s, 0), 0.006, "Cable", 5)
        for j in range(1):
            c = P(5.334 + j * 0.773, s * (2.764 - j * 0.641), 7.001)
            rod(m, c, c + Z * 0.605, 0.054, "Silver")
            rod(m, c, c + P(-0.137, 0, 2.72 + j * 0.775), 0.019, "Off white")
            rod(m, c + P(-0.043, 0, 0.798), c + P(-0.21, 0, 3.41 + j * 0.607), 0.012, "Cable")
        # Removable aerial base plates and cable glands.
        for offset in (0.91, -0.91):
            p = A + Y * 0.765 * s + X * offset
            box.block(p, (0.287, 0.259, 0.038), "Alloy")
            for side in (-1, 1):
                rod(m, p + X * side * 0.104, p + X * side * 0.104 + Z * 0.044, 0.023, "Gunmetal", 6)
    # One covered searchlight near the roof edge, with folds drawn in under the rim.
    p = P(11.703, -0.967, 7.006)
    rod(m, p, p + Z * 0.395, 0.103, "Alloy")
    tube = []
    for z, r in (
        (0.256, 0.17),
        (0.319, 0.313),
        (0.373, 0.281),
        (0.475, 0.301),
        (0.752, 0.268),
        (0.817, 0.199),
        (0.854, 0.069),
    ):
        loop = []
        for k in range(32):
            a = k * pi / 16
            b = r * (1 + 0.067 * sin(13 * a + z) + 0.081 * sin(7 * a - 0.9 * z))
            loop.append(p + P(0.058 * z + b * 1.179 * cos(a), b * sin(a), z + 0.016 * sin(3 * a + z)))
        tube.append(loop)
    m.loft(tube, "Rain skin", True, True)
    m.hoop(p + 0.376 * Z + 0.02 * X, X, Y, 0.304, 0.011, "Bleached line")
    # Insulators, terminal antenna wires and a short shrouded radar feeder.
    for s in (-1, 1):
        for height in (3.072, 4.366):
            q = u(height) + Y * s * 0.773
            end = P(-11.782, s * 2.727, 6.975)
            ps = [q.lerp(end, j / 35) - Z * (0.61 * sin(j * pi / 35)) for j in range(36)]
            m.tube(ps, 0.0042, "Cable", 5)
            rod(m, u(height), q, 0.025, "Off white")
            rod(m, ps[1], ps[1].lerp(ps[2], 0.32), 0.023, "Off white")
    for j in range(9):
        p = u(0.55 + j * 0.326)
        rod(m, p - P(0.168, 0.225, 0), p + P(-0.168, 0.225, 0), 0.015, "Silver")
    for s in (-1, 1):
        rod(m, u(0.36) + P(-0.166, s * 0.207, 0), u(3.29) + P(-0.166, s * 0.207, 0), 0.018, "Silver")
    for t, a in [(3.386, 1.614), (4.62, 1.169)]:
        p = u(t)
        rod(m, p - a * Y, p + a * Y, 0.045, "Off white")
        for s in (-1, 1):
            rod(m, p + a * s * Y, p + a * s * Y + 0.193 * Z, 0.05, "Gunmetal")
            rod(m, p + a * s * Y + 0.193 * Z, p + a * s * Y + 0.297 * Z, 0.044, "Off white")
    for k, t in enumerate((1.885, 3.501, 5.121)):
        p = u(t)
        add = 0.96 if k == 0 else 0.314
        if k == 2:
            parent["Mast light position"] = list(p + X * add + 0.116 * Z)
        box.block(p + X * (add * 0.5), (add + 0.174, 0.527, 0.079), "Porcelain")
        rod(m, p - 0.503 * Z, p + X * add, 0.032, "Off white")
        if k == 0:
            box.sheet(p + X * add + 0.213 * Z, X, Y, 0.617, 0.53, 0.115, "Off white", 4, 0.346)
            rod(m, p + X * add + 0.346 * Z, p + X * add + 0.562 * Z, 0.164, "Silver", 12)
            box.block(
                p + X * add + 0.571 * Z,
                (1.828, 0.136, 0.128),
                "Off white",
                Matrix.Rotation(0.357, 3, "Z"),
            )
        else:
            rod(m, p + X * add, p + X * add + 0.228 * Z, 0.067, "Gunmetal", 16)
            rod(
                m,
                p + X * add + 0.072 * Z,
                p + X * add + 0.159 * Z,
                0.071,
                "Mast lamp" if k == 2 else "Silver",
                14,
            )
            for z in (0.087, 0.114, 0.142):
                m.hoop(p + X * add + Z * z, X, Y, 0.071, 0.0041, "Alloy", 16)
    rod(m, u(5.234), u(6.483), 0.011, "Silver")
    for s in (-1, 1):
        m.tube(
            [P(10.64, s * 0.413, 7.234), P(10.93, s * 0.413, 7.233), P(11.123, s * 0.413, 7.219)],
            [0.054, 0.068, 0.146],
            "Off white",
            14,
        )
        rod(m, (11.101, s * 0.413, 7.222), (11.112, s * 0.413, 7.222), 0.131, "Gunmetal", 16)
        rod(m, (10.717, s * 0.413, 6.97), (10.717, s * 0.413, 7.222), 0.044, "Alloy")
    m.build("16   桅杆   /   Stays, aerials & mast lights", g, parent)
    box.build("17   天线架   /   Radar pedestal", g, parent, 0.021)


def promenade(g, parent):
    m, b = Mesh(), Mesh()
    for s in (-1, 1):
        # The stair opens into the end of the promenade.
        y = 3.966 * s
        rails(
            m,
            [
                (-13.427, y, ROOF),
                (-6.5, y, ROOF),
                (4.816, y, ROOF),
            ],
        )
        rails(
            m,
            [
                (9.706, y, ROOF),
                (13.18, y, ROOF),
                (13.424, 3.654 * s, ROOF),
            ],
        )
        rails(m, [(-13.427, y, ROOF), (-13.427, 1.411 * s, ROOF)])
        rails(m, [(13.424, 3.654 * s, ROOF), (13.424, 0, ROOF)])
        for x in [-12.744, -9.814, -6.867, -3.921, -1.256]:
            rod(m, (x, s * 3.495, ROOF), (x, s * 3.495, 6.83), 0.038, "Off white")
            rod(m, (x, s * 3.495, 6.26), (x, s * 2.992, 6.723), 0.032, "Off white")
            b.block((x, s * 3.495, 4.463), (0.178, 0.159, 0.321), "Porcelain")
        for x in (-11.31, -1.856) if s < 0 else (-11.36, 3.514):
            lifering(m, (x, y + s * 0.113, 4.944), s)
        # Slatted promenade benches bolted to the deck. Rain drains through the seat.
        for x in (-10.456, -7.054, -3.627):
            for dx in (-0.934, 0.934):
                for dy in (-0.208, 0.208):
                    q = P(x + dx, s * 2.12 + dy, ROOF)
                    b.block(q + Z * 0.021, (0.166, 0.124, 0.045), "Silver")
                    rod(m, q, q + Z * 0.451, 0.031, "Gunmetal")
                rod(m, (x + dx, s * 1.858, 4.715), (x + dx, s * 2.378, 4.715), 0.033, "Alloy")
                rod(m, (x + dx, s * 1.884, 4.691), (x + dx, s * 1.788, 5.192), 0.029, "Alloy")
            for piece in range(4):
                b.block((x, s * (1.965 + 0.115 * piece), 4.765), (2.317, 0.101, 0.046), "Deck green")
            for piece in range(3):
                b.block(
                    (x, s * (1.897 - 0.024 * piece), 4.891 + 0.121 * piece),
                    (2.317, 0.04, 0.098),
                    "Deck green",
                )
        for ix, x in enumerate((-11.345, -8.557, -5.779, -2.357)):
            c = P(x, s * 3.313, 6.601)
            rod(m, c, c + Z * 0.136, 0.142, "Alloy", 16)
            rod(m, c + 0.023 * Z, c - 0.014 * Z, 0.168, "Porcelain", 16)
            if s < 0:
                m.ball(
                    c - Z * 0.021,
                    (0.125, 0.125, 0.083),
                    "Clouded glass" if ix in (0, 2) else "Deck lamps",
                    14,
                    7,
                )
                for direction in (X, Y):
                    m.hoop(c - Z * 0.023, direction, Z, 0.139, 0.008, "Alloy", 11, pi, pi)
            light(
                "Wind deck",
                c - Z * 0.146,
                (78.3, 139.7, 72.6, 136.1)[ix] if s < 0 else 17.3,
                (1, 0.397, 0.108),
                g,
                "POINT",
                0.146,
                parent=parent,
            )
        # Two cylindrical inflatable liferaft canisters in strapped cradles.
        for x in [0.801, 3.026]:
            q = P(x, s * 2.973, 4.966)
            for a in (-1, 1):
                b.block(q + P(a * 0.578, 0, -0.546), (0.096, 1.02, 0.385), "Alloy")
                m.ball(q + a * 0.77 * X, (0.169, 0.409, 0.409), "Off white", 14, 8)
                rod(m, q + a * 0.455 * X, q + X * (a * 0.455 + 0.071), 0.428, "Ink", 22)
                rod(
                    m,
                    q + P(0, a * 0.409, -0.021) - X * 0.784,
                    q + P(0, a * 0.409, -0.021) + X * 0.784,
                    0.019,
                    "Silver",
                )
            rod(m, q - X * 0.774, q + X * 0.774, 0.411, "Porcelain", 24)
        # Aft stairs and handrails. Steps meet the exposed 4.31 m deck.
        for d in (0, 1):
            yy = s * (0.118 + d * 1.155)
            a = P(-16.491, yy, 1.573)
            c = P(-13.573, yy, 4.302)
            m.beam(a, c, 0.106, 0.134, "Off white")
            for k in range(4):
                x = a.lerp(c, k / 3)
                rod(m, x, x + Z * 0.976, 0.023, "Off white")
            for z in [0.48, 0.98]:
                rod(m, a + Z * z, c + Z * z, 0.021, "Silver")
        for i in range(14):
            v = i / 13
            b.block(
                (-16.486 + 2.937 * v, 0.702 * s, 1.616 + v * 2.687), (0.247, 1.168, 0.068), "Deck green"
            )
    b.sheet((-6.972, 0, 6.827), X, Y, 12.371, 7.47, 0.322, "Awning lip", 7, 0.144)
    b.sheet((-6.972, 0, 6.911), X, Y, 12.264, 7.393, 0.322, "Deck green", 7, 0.042)
    for t in range(8):
        b.block((-12.744 + t * 1.627, 0, 6.686), (0.076, 7.148, 0.133), "Off white")
    # Louver frames have split blades, corner hinges and a projecting weathertop.
    b.sheet((2.107, 0, 5.494), X, Y, 5.611, 3.798, 0.192, "Intake screens", 7, 2.377)
    b.sheet((2.107, 0, 6.672), X, Y, 5.701, 3.917, 0.194, "Off white", 7, 0.051)
    for s in (-1, 1):
        for x, wid in [(0.14, 1.034), (1.422, 1.176), (2.917, 1.212), (4.232, 0.697)]:
            b.block((x, 1.92 * s, 5.814), (wid, 0.062, 1.23), "Gunmetal")
            for sign in (-1, 1):
                b.block(
                    (x + sign * (wid / 2 + 0.024), s * 1.972, 5.814), (0.047, 0.094, 1.338), "Off white"
                )
                b.block((x, 1.985 * s, 5.814 + sign * 0.62), (wid + 0.073, 0.158, 0.04), "Off white")
            b.block((x, 2.036 * s, 5.815), (0.019, 0.025, 1.224), "Gunmetal")
            for i in range(17):
                b.block(
                    (x, s * 1.967, 5.233 + 0.0716 * i),
                    (wid, 0.135, 0.0175),
                    "Off white",
                    Matrix.Rotation(s * 0.599, 3, "X"),
                )
        # Low exhaust trunk abaft the deckhouse, thin scorched rim, twin offset outlets.
        c = P(2.79, s * 0.525, 6.656)
        m.tube(
            [c, c + P(-0.076, 0, 0.433), c + P(-0.128, 0, 0.529), c + P(-0.238, 0, 0.654)],
            [0.147, 0.147, 0.138, 0.138],
            "Gunmetal",
            16,
        )
        m.tube([c + P(-0.224, 0, 0.64), c + P(-0.246, 0, 0.662)], [0.145, 0.145], "Rubber", 16)
        for i in range(5):
            q = P(4.841, s * 1.723, 4.49 + i * 0.439)
            m.tube(
                [q, q + X * 0.221, q + X * 0.221 - Y * 0.36 * s, q - Y * 0.36 * s], 0.016, "Alloy", 8
            )
        # Narrow rolled rain covers on the rear awning. The lashings compress the rolled fabric.
        for j, (a, bb) in enumerate(
            ((-12.738, -9.825), (-9.796, -6.871), (-6.846, -3.935), (-3.906, -1.294))
        ):
            points = []
            radii = []
            for i in range(69):
                t = i / 68
                angle = t * 4 * pi + j * 0.26
                points.append(
                    P(
                        a + (bb - a) * t,
                        s * (3.729 + 0.012 * sin(angle)),
                        6.735 - 0.047 * abs(sin(t * pi * 2)) + 0.009 * sin(angle * 3),
                    )
                )
                radii.append(0.068 + 0.009 * sin(2 * angle) + 0.006 * cos(11 * angle))
            m.tube(points, radii, "Canopy", 11, True)
            for i in (3, 34, 65):
                m.hoop(points[i], Y, Z, radii[i] + 0.001, 0.009, "Bleached line", 12)
                rod(m, points[i], points[i] + 0.124 * Z, 0.01, "Cable")
    b.sheet((2.725, 0, 6.832), X, Y, 1.377, 1.859, 0.229, "Intake screens", 7, 0.346)
    b.sheet((2.725, 0, 6.998), X, Y, 1.404, 1.889, 0.228, "Gunmetal", 7, 0.064)
    for s in (-1, 1):
        # Old truck tyre with a flattened sidewall. Each hanging point is a chain on a welded eye.
        hub = P(9.04, s * 4.219, 4.189)
        sections = []
        for i in range(73):
            a = 2 * pi * i / 72
            ray = X * cos(a) + Z * sin(a)
            sections.append(
                [
                    hub + Y * offset + ray * r
                    for offset, r in [
                        (-0.096, 0.226),
                        (-0.126, 0.283),
                        (-0.119, 0.392),
                        (-0.092, 0.458),
                        (0.092, 0.458),
                        (0.119, 0.392),
                        (0.126, 0.283),
                        (0.096, 0.226),
                    ]
                ]
            )
        m.loft(sections, "Rubber", True)
        for d in (-1, 1):
            m.hoop(hub + Y * d * 0.128, X, Z, 0.338, 0.006, "Rubber", 48)
            q = hub + d * 0.256 * X + 0.353 * Z
            p = P(hub.x + d * 0.376, s * 4.035, 5.067)
            m.hoop(p, X, Z, 0.062, 0.016, "Gunmetal", 14)
            for j in range(15):
                u = j / 14
                point = q.lerp(p, u) - 0.022 * sin(pi * u) * Z
                axis = (p - q).normalized()
                perp = axis.cross(X if j % 2 else Y).normalized()
                m.hoop(point, perp * 0.633, axis, 0.0335, 0.0067, "Gunmetal", 8)
            m.tube(
                [q + Y * 0.127, q - Z * 0.055 + Y * 0.104, q - 0.087 * Z, q + Y * (-0.125), q],
                0.014,
                "Cable",
                7,
            )
        for i in range(49):
            a = 2 * pi * i / 49
            p = hub + (0.457 * cos(a)) * X + (0.457 * sin(a)) * Z
            v = -sin(a) * X + cos(a) * Z
            m.tube([p - 0.099 * Y, p + 0.017 * v, p + 0.099 * Y], 0.0057, "Rubber", 6)
    # Low working deck details at stern.
    for s in (-1, 1):
        rod(m, (-19.341, s * 2.6, 1.65), (-19.341, s * 2.6, 2.225), 0.174, "Silver")
    rod(m, (-19.767, 0, 1.648), (-20.375, 0, 6.34), 0.033, "Off white")
    m.build("18   游步甲板   /   Rails, stanchions & lifesaving gear", g, parent)
    b.build("19   通风   /   Awning, louvres & funnel", g, parent, 0.009)


def wake(g, parent):
    # A narrow breaking crest close to the bow and two trailing turbulent bands.
    rng = random.Random(901)
    m = Mesh()
    for side in (-1, 1):
        for a in [0, 1]:
            rows = []
            for i in range(581):
                d = 62 * i / 580
                x = (19.228 if a == 0 else -19.8) - d
                y = (
                    1.73 + 2.186 * (1 - math.exp(-d / 1.653)) + 0.154 * d
                    if a == 0
                    else 0.41 + d * 0.073
                )
                y += 0.066 * sin(d * 1.298) + 0.038 * sin(d * 4.254)
                c = (0.54 if not a else 0.266) * math.exp(-d / 20)
                w = (0.343 + 0.029 * d) * (
                    1 + 0.22 * sin(1.262 * d) + 0.163 * sin(5.425 * d + 0.111 * side)
                )
                for j in range(19):
                    t = (j - 9) / 9
                    z = (c + 0.098) * (1 - t * t) ** 2 * (
                        0.741 + 0.239 * sin(4.512 * t + 1.72 * d)
                    ) - 0.021
                    z += rng.uniform(-0.064, 0.075) * (1 - t * t)
                    rows.append((x, side * (y + t * w), z))
            m.add(rows, grid(rows, 581, 19), "Foam")
    m.build("20   尾波   /   Displaced water", g, parent)


def vessel(g):
    root = obj("岛际客渡   ·   40.35 m", None, g)
    root.location = SHIP
    root.rotation_euler = (math.radians(HEEL), math.radians(0.18), math.radians(HEADING))
    root.empty_display_size = 0.4
    # The pan and the vessel share the same short, linear shutter interval.
    for frame in (1, 2, 3):
        root.location = SHIP + VESSEL_V * ((frame - 2) / S.render.fps)
        root.keyframe_insert(data_path="location", frame=frame)
    linear_motion(root)
    S.frame_set(2)
    root["Design"] = "Original island ferry"
    root["LOA / beam / draught"] = "40.35 / 8.40 / 1.86 m"
    for part in (hull, passenger_deck, interior, bridge, signal, promenade, wake, seams):
        part(g, root)
    from patina import weather_ship

    weather_ship(g, root)
    from passengers import travellers

    travellers(g, root)
    return root


def seams(g, parent):
    # Fine enamel wear at exposed fittings and weld seams. Long narrow gravity stains.
    r = random.Random(446)
    m = Mesh()
    for i, c in enumerate(
        [
            (0.377, 0.295, 0.216),
            (0.409, 0.35, 0.257),
            (0.378, 0.215, 0.112),
            (0.238, 0.137, 0.071),
            (0.593, 0.51, 0.412),
        ]
    ):
        surface(f"Runoff{i}", c, 0.47, 0.035, mist=True)
    for sign in [-1, 1]:
        for j in range(14):
            x = AFT + (FRONT - AFT) / 14 * (j + 0.5)
            a = 0.755 if j not in (0, 13) else 0.475
            y = (SIDE + 0.0491) * sign
            for side in (-1, 1):
                for x0, z, maxz in [
                    (x + side * (a - 0.045), 2.305, 0.141),
                    (x + side * (a + 0.081), 4.092, 0.391),
                ]:
                    if r.random() < 0.18:
                        continue
                    for n in range(r.randint(3, 7)):
                        zlen = r.uniform(0.023, maxz)
                        w = r.uniform(0.002, 0.021)
                        x1 = x0 + r.gauss(0, 0.01)
                        m.panel(
                            [
                                (x1 - w, y, z),
                                (x1 + w, y, z),
                                (x1 + r.uniform(-0.018, 0.018), y, z - zlen),
                            ],
                            f"Runoff{r.randint(0, 4)}",
                        )
            if j % 2 == 1:
                at = x + 0.947
                m.block((at, y, 3.889), (0.011, 0.008, 0.536), "Alloy")
                m.block((at, y, 2.246), (0.011, 0.008, 0.14), "Alloy")
            for t in range(4):
                p = P(x - 0.708 + 0.472 * t, sign * 4.117, 4.198)
                rod(m, p, p + sign * Y * 0.011, 0.0149, "Silver")
        for x in (-11.198, -8.261, -2.325, 2.784, 6.13, 11.889):
            rod(m, (x, sign * 4.103, 4.224), (x, sign * 4.264, 4.206), 0.048, "Porcelain")
            rod(m, (x, sign * 4.26, 4.206), (x, sign * 4.27, 4.206), 0.038, "Rubber")
        for x in (-12.73, -6.865, -1.284):
            rod(m, (x, sign * 3.593, 5.556), (x, sign * 3.593, 6.747), 0.018, "Silver")
        m.tube(
            [P(-13.1, sign * 3.632, 6.76), P(-5.72, sign * 3.632, 6.76), P(-0.98, sign * 3.632, 6.76)],
            0.024,
            "Cable",
        )
    m.build("21   漆面   /   Drains, welds & runoff", g, parent)
