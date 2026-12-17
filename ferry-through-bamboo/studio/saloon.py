"""Passenger saloon. All fittings use ship-local metres, +X forward, -Y to starboard."""

from itertools import pairwise
from math import cos, pi, sin, tau
from random import Random

from forms import Mesh, X, Y, Z, grid, group, light, xyz
from surfaces import Graph, surface, times

FLOOR = 1.635
ROWS = tuple(-11.94 + i * 0.865 for i in range(11)) + tuple(0.559 + 0.896 * i for i in range(13))
BANK = (2.814, 2.302, 1.79)
MIDDLE = (-0.512, 0, 0.512)
PITCH = 26.52 / 14
LANDING, END, COAMING = 6.85, 9.67, 0.638


def place(row, seat):
    """Share seat stations with the passengers. Their datum is the top of the seat cushion."""
    return ROWS[row], -BANK[seat]


def materials():
    for key, colour in [
        ("Indigo moquette", (0.041, 0.088, 0.151)),
        ("Worn moquette", (0.074, 0.136, 0.193)),
        ("Cotton", (0.477, 0.489, 0.433)),
        ("Unbleached", (0.348, 0.329, 0.266)),
        ("Ocean drape", (0.239, 0.287, 0.312)),
        ("Flax drape", (0.608, 0.522, 0.392)),
        ("Bag canvas", (0.105, 0.119, 0.067)),
        ("Oxblood", (0.207, 0.044, 0.035)),
    ]:
        h = Graph(key, colour)
        p = h.op("TexCoord", output="Object")
        wear = h.noise(h.scale(p, (8, 12, 9)), 1, 4, 0.62, 0.47)
        shade = h.mix(h.remap(wear, 0.27, 0.67), times(colour, 0.733), times(colour, 1.082))
        yarn = h.noise(p, 272, 3)
        b = h.base(shade, 0.772, norm=h.bump(yarn, 0.184, 0.00068))
        h.give(b, "Sheen Weight", 0.198)
        surf = b.outputs[0]
        if "drape" in key:
            surf = h.op("MixShader", 0.156, surf, h.op("BsdfTranslucent", shade))
        h.finish(surf, True)
    for n, c, rough, metal in [
        ("Birch trim", (0.23, 0.091, 0.026), 0.277, 0.04),
        ("Elm rail", (0.141, 0.031, 0.01), 0.244, 0.019),
        ("Pale Formica", (0.702, 0.741, 0.688), 0.508, 0.024),
        ("Pipe trim", (0.311, 0.353, 0.387), 0.398, 0.572),
        ("Post enamel", (0.337, 0.324, 0.276), 0.492, 0.093),
        ("Grey welt", (0.127, 0.136, 0.126), 0.68, 0.0),
        ("Faded brass", (0.422, 0.251, 0.077), 0.292, 0.638),
        ("Blue stencil", (0.044, 0.081, 0.158), 0.712, 0.0),
        ("Dark vinyl", (0.012, 0.017, 0.023), 0.52, 0.031),
        ("Jade enamel", (0.031, 0.211, 0.174), 0.31, 0.05),
    ]:
        surface(n, c, rough, metal, 0.11, True)


def section(x, y, z, depth, width, power=0.467):
    def q(t):
        return (-1 if t < 0 else 1) * abs(t) ** power

    return [
        xyz(x + depth * q(cos(i * tau / 20)), y + width * q(sin(i * tau / 20)), z) for i in range(20)
    ]


def backrest(m, fittings, x, y, rng, deep_cover=False):
    """Padded upholstery narrows above the shoulder, following the rake of the chair."""
    mat = "Indigo moquette" if rng.random() < 0.821 else "Worn moquette"
    dx = rng.uniform(-0.017, 0.016)
    dz = rng.uniform(-0.011, 0.011)

    def spine(z):
        return x - 0.168 - (z - 1.99) * 0.228 + dx * (z - 1.99)

    rings = []
    for z, d, w in [
        (1.967, 0.046, 0.171),
        (1.977, 0.064, 0.218),
        (2.073, 0.084, 0.224),
        (2.211, 0.110, 0.231),
        (2.327, 0.094, 0.232),
        (2.442, 0.071, 0.228),
        (2.573, 0.078, 0.222),
        (2.671, 0.081, 0.212),
        (2.762, 0.09, 0.198),
        (2.794, 0.079, 0.18),
        (2.812, 0.057, 0.153),
        (2.818, 0.019, 0.09),
    ]:
        rings.append(section(spine(z), y, z + dz, d, w))
    m.loft(rings, mat, True, True)
    # A lasting piping seam is visible on the exposed aisle and window ends.
    for k in (-1, 1):
        points = [r[5 * k] + X * 0.008 for r in rings[1:-1]]
        m.tube(points, 0.0036, "Grey welt", 5)
    m.loft(
        [
            section(x + 0.043, y, z, d, w)
            for z, d, w in [
                (1.944, 0.19, 0.189),
                (1.951, 0.236, 0.215),
                (1.996, 0.247, 0.228),
                (2.061, 0.229, 0.216),
                (2.078, 0.197, 0.191),
            ]
        ],
        mat,
        True,
        True,
    )
    # Removable washable headrest sock. Break the lower hem around the form.
    if rng.random() < 0.109:
        return
    sock = "Cotton" if rng.random() < 0.756 else "Unbleached"
    edge = rng.uniform(2.616, 2.664)
    if deep_cover:
        sock = "Cotton"
        edge -= 0.143
    wobble = rng.uniform(-0.04, 0.04)
    phase = rng.random() * tau
    cloth = []
    for z, d, w in [
        (edge, 0.093, 0.231),
        (edge + 0.009, 0.094, 0.23),
        (2.688, 0.091, 0.221),
        (2.766, 0.095, 0.21),
        (2.801, 0.083, 0.194),
        (2.82, 0.063, 0.164),
        (2.829, 0.031, 0.11),
        (2.831, 0.011, 0.046),
    ]:
        rc = section(spine(z), y, z + dz, d, w)
        for i, p in enumerate(rc):
            p.z += (wobble * (p.y - y) + 0.004 * sin(phase + i * 0.926)) * max(0, (2.813 - z) * 4)
            p.x += 0.0027 * sin(i * 2.72 + z * 7 + phase)
        cloth.append(rc)
    m.loft(cloth, sock, True, True)
    m.tube(cloth[0] + [cloth[0][0]], 0.0028, sock, 5)
    # An inset folded edge on the rear of the cover.
    fittings.beam(
        (spine(2.723) - 0.094, y - 0.124, 2.723 + dz),
        (spine(2.723) - 0.094, y + 0.124, 2.723 + dz),
        0.008,
        0.012,
        "Blue stencil",
    )


def banks(g, ship):
    rng = Random(47512)
    frame, fabric = Mesh(), Mesh()
    for i, station in enumerate(ROWS):
        for side in (-1, 0, 1):
            # Stagger the port banks slightly aft of the deck frames.
            x = station - (0.096 if side > 0 and i >= 11 else 0.0)
            # A small luggage pen by the aft entry, a counter, and room for feet in the cross-aisles.
            if (
                (side == 0 and (i in (0, 1, 9, 10, 11) or x + 0.29 > LANDING - 1.0))
                or (side == 1 and i in (3, 4))
                or (side < 0 and i in (2, 3, 19))
            ):
                continue
            bank = [side * q for q in BANK] if side else MIDDLE
            centre = bank[1]
            frame.block((x, centre, 1.894), (0.083, 1.464, 0.081), "Gunmetal")
            for v in (centre - 0.473, centre + 0.473):
                frame.block((x, v, 1.663), (0.345, 0.099, 0.055), "Gunmetal")
                frame.block((x, v, 1.782), (0.105, 0.071, 0.237), "Alloy")
                frame.block((x, v, 1.919), (0.381, 0.053, 0.049), "Gunmetal")
            for v in bank:
                # A few ranks still have the deeper washable covers.
                backrest(fabric, frame, x, v, rng, side >= 0 and i in (5, 13, 14, 20))
            for k in range(4):
                v = centre + (k - 1.5) * 0.512
                frame.beam((x - 0.151, v, 1.906), (x - 0.096, v, 2.242), 0.03, 0.047, "Gunmetal")
                frame.block((x + 0.016, v, 2.235), (0.338, 0.044, 0.053), "Elm rail")
                frame.ball((x + 0.179, v, 2.232), (0.026, 0.022, 0.03), "Elm rail", 8, 4)
                frame.cyl(
                    (x - 0.132, v - 0.028, 2.17), (x - 0.132, v + 0.028, 2.17), 0.013, "Pipe trim", 8
                )
    frame.build("连排客座  /  Bolted frames and armrests", g, ship, 0.006)
    fabric.build("客座  /  Moquette, piping and cotton covers", g, ship)


def drapes(g, ship):
    rng = Random(12787)
    m, lining = Mesh(), Mesh()
    for s in [-1, 1]:
        for j in range(14):
            x = -13.26 + PITCH * (j + 0.5)
            half = 0.763 if j not in (0, 13) else 0.56
            # The far-side curtain is sometimes drawn, leaving the reflected night beyond it.
            left, right = (rng.uniform(0.11, 0.275), rng.uniform(0.115, 0.264))
            if s > 0:
                left = [
                    0.58,
                    0.32,
                    0.74,
                    0.615,
                    0.25,
                    0.605,
                    0.63,
                    0.24,
                    0.52,
                    0.572,
                    0.747,
                    0.398,
                    0.693,
                    0.49,
                ][j] * (2 * half)
                draw = {1: 0.56, 2: 0.34, 3: 0.518, 6: 0.494, 7: 0.722, 10: 0.296}
                right = min(half * 2 - left - 0.049, draw.get(j, rng.uniform(0.147, 0.433)))
            elif j == 10:
                right = 0.734
            elif j in (0, 4, 12):
                right = 0.413
            elif j == 9:
                left = 0.318
            elif j in (3, 7, 8, 11, 13):
                left, right = 0.086, 0.157
            for sign, width in [(-1, left), (1, right)]:
                u0 = x + sign * (half + 0.073)
                mat = "Ocean drape" if s < 0 else "Flax drape"
                tied = width < 0.325
                phase = rng.random() * tau
                vs = []
                for k in range(21):
                    t = k / 20
                    pinch = 0.399 * (sin(pi * t**0.726) ** 3) if tied else 0.05 * sin(pi * t)
                    for i in range(42):
                        q = i / 41
                        phi = q * 11 * pi + 0.754 * sin(4 * t + phase) + 0.33 * cos(8 * q + t) + phase
                        vs.append(
                            (
                                u0 - sign * width * q * (1 - pinch) + 0.018 * sin(t * 5.21 + phase),
                                s
                                * (
                                    3.196
                                    + (0.042 + 0.013 * sin(q * 7)) * (1 - pinch) * sin(phi)
                                    + 0.007 * sin(phi * 2 + 0.431 * t)
                                    + 0.02 * q * t
                                ),
                                2.229 + 1.386 * t + 0.019 * cos(0.54 * phi + t) * (1 - t),
                            )
                        )
                m.add(vs, grid(vs, 21, 42), mat)
                m.tube([vs[k * 42 + 41] for k in range(21)], 0.004, mat, 5)
                m.tube(vs[:42], 0.005, mat, 5)
                if tied:
                    a = xyz(u0, s * 3.295, 2.751)
                    b = xyz(u0 - sign * width * 0.716, s * 3.171, 2.736)
                    m.tube([a, b, (a.x, s * 3.108, 2.755)], 0.018, mat, 7)
            lining.block((x, s * 3.246, 2.278), (half * 2 + 0.066, 0.161, 0.038), "Birch trim")
            if j < 13:
                rib = x + PITCH / 2
                lining.block((rib, s * 3.265, 2.825), (0.251, 0.104, 2.38), "Pale Formica")
                lining.block((rib - 0.088, s * 3.208, 2.888), (0.01, 0.015, 1.58), "Pipe trim")
        lining.cyl((-13.11, s * 3.194, 3.611), (13.11, s * 3.194, 3.611), 0.018, "Alloy", 10)
        # Perimeter lockers, curved down over the heads of the window seats.
        for i in range(14):
            x = -13.26 + PITCH * (i + 0.5)
            lining.block((x, s * 2.866, 3.819), (PITCH - 0.016, 0.83, 0.46), "Pale Formica")
            lining.block((x, s * 2.891, 3.574), (PITCH - 0.015, 0.824, 0.049), "Ivory vinyl")
            lining.beam(
                (x, s * 2.635, 3.431), (x, s * 2.432, 3.715), PITCH - 0.018, 0.028, "Pale Formica"
            )
            lining.block((x, s * 2.912, 3.446), (PITCH - 0.015, 0.58, 0.049), "Pale Formica")
            lining.block((x, s * 2.604, 3.452), (PITCH - 0.011, 0.048, 0.042), "Alloy")
            if i % 2 == 0:
                lining.block((x, s * 2.437, 3.793), (0.135, 0.025, 0.165), "Jade enamel")
    m.build("打褶帘  /  Gathered ends", g, ship)
    lining.build("窗间板与顶柜  /  Linings and overhead lockers", g, ship, 0.006)


def fluorescents(g, ship):
    bulbs, trim = Mesh(), Mesh()
    # Long diffusers and individual ballasts sit in the deckhead. Both banks light the aisle.
    for i in range(23):
        trim.block((0, -3.22 + 0.292 * i, 4.051), (26.42, 0.007, 0.024), "Alloy")
    rng = Random(1053)
    for s in [-1, 1]:
        for k in range(9):
            x = -11.592 + 2.884 * k
            trim.block((x, s * 1.19, 4.015), (1.496, 0.298, 0.098), "Mica")
            bulbs.block((x, s * 1.19, 3.955), (1.394, 0.218, 0.044), "Reading lights")
            for d in [-1, 1]:
                trim.block((x + d * 0.594, s * 1.19, 3.95), (0.018, 0.238, 0.042), "Gunmetal")
            colour = (1, 0.439, 0.134) if k not in (1, 4, 7) else (1, 0.532, 0.23)
            watts = rng.uniform(96, 145) * (0.377 if (s, k) in [(-1, 2), (-1, 6)] else 1)
            if k == 4:
                watts *= 0.644
            elif k == 6:
                watts *= 0.39
                colour = (1, 0.65, 0.341)
            elif k == 5:
                watts *= 1.29 if s > 0 else 0.88
            light(
                "客舱长灯  /  Diffuser",
                (x, s * 1.191, 3.916),
                watts * (1.48 if s > 0 else 1.045),
                colour,
                g,
                "AREA",
                1.384,
                (x, 2.752, 2.446) if s > 0 else (x, -2.236, 1.96),
                0.235,
                ship,
            )
    trim.build("压条和灯壳  /  Headliner and light fittings", g, ship, 0.004)
    bulbs.build("舱灯  /  Diffusers", g, ship)


def interior(g, ship):
    sub = group("07   客舱  /  Saloon", g)
    materials()
    banks(sub, ship)
    drapes(sub, ship)
    ticket_office(sub, ship)
    baggage(sub, ship)
    furnishings(sub, ship)
    stairwell(sub, ship)
    forward(sub, ship)
    fluorescents(sub, ship)


def bottle(m, p, h, d, body, label, cap):
    p = xyz(*p)
    m.loft(
        [
            section(p.x, p.y, p.z + t * h, d * k, d * k, 0.985)
            for t, k in (
                (0, 0.82),
                (0.044, 1),
                (0.271, 0.962),
                (0.693, 0.98),
                (0.786, 1),
                (0.87, 0.531),
                (0.93, 0.45),
            )
        ],
        body,
        True,
        True,
    )
    m.cyl(p + Z * 0.27 * h, p + Z * 0.614 * h, d * 1.009, label, 12)
    m.cyl(p + Z * 0.911 * h, p + Z * h, d * 0.512, cap, 12)


def flask(m, p, body="Vermilion"):
    x, y, z = p
    rings = [
        section(x, y, z + t, r, r, 0.976)
        for t, r in [
            (0, 0.064),
            (0.012, 0.072),
            (0.032, 0.073),
            (0.275, 0.072),
            (0.302, 0.063),
            (0.31, 0.054),
            (0.32, 0.041),
        ]
    ]
    m.loft(rings, body, True, True)
    for z1, z2, d, c in [
        (0, 0.019, 0.075, "Rubber"),
        (0.023, 0.032, 0.074, "Pipe trim"),
        (0.261, 0.267, 0.073, "Faded brass"),
        (0.309, 0.327, 0.054, "Alloy"),
        (0.32, 0.366, 0.046, "Ivory vinyl"),
    ]:
        m.cyl((x, y, z + z1), (x, y, z + z2), d, c, 16)
    m.tube(
        [
            xyz(x + a, y, z + b)
            for a, b in ((0.061, 0.263), (0.103, 0.244), (0.11, 0.222), (0.104, 0.125), (0.068, 0.094))
        ],
        0.012,
        "Charcoal",
        8,
    )


def ticket_office(g, ship):
    # A small, staffed through-ticket counter in the transverse passage. Open at the port end.
    box, metal, stores = Mesh(), Mesh(), Mesh()
    x = -1.978
    box.block((x, 0.727, 2.846), (2.175, 0.088, 2.418), "Pale Formica")
    box.block((x, 0.667, 2.844), (1.086, 0.043, 2.414), "Birch trim")
    box.block((x, -0.456, 2.106), (2.106, 0.4, 0.94), "Pale Formica")
    box.sheet((x, -0.429, 2.604), X, Y, 2.212, 0.534, 0.092, "Ivory vinyl", 7, 0.064)
    metal.tube([(x - 1.018, -0.703, 2.591), (x + 1.021, -0.703, 2.591)], 0.009, "Pipe trim", 8)
    # Exposed laminate edges, display cases for small travel purchases either side.
    for sign in (-1, 1):
        xs = x + sign * 0.793
        for z in (2.276, 2.623, 2.951, 3.278, 3.6):
            box.block((xs, 0.518, z), (0.497, 0.318, 0.027), "Ivory vinyl")
        for s in (-1, 1):
            box.block((xs + s * 0.242, 0.518, 2.838), (0.036, 0.316, 1.559), "Mica")
            metal.tube(
                [(xs + s * 0.23, 0.362, 2.196), (xs + s * 0.23, 0.362, 3.59)], 0.009, "Pipe trim", 7
            )
        for z in (2.671, 3.008, 3.333):
            metal.tube([(xs - 0.229, 0.361, z), (xs + 0.23, 0.361, z)], 0.008, "Pipe trim", 7)
        for j in range(5):
            bottle(
                stores,
                (xs + (j - 2) * 0.081, 0.441, 2.638),
                0.216 if j < 3 else 0.243,
                0.036,
                "Jade enamel" if j < 3 else "Oxblood",
                "Cotton",
                "Tank red",
            )
        for j in range(4):
            box.block(
                (xs + (j - 1.5) * 0.103, 0.468, 3.029),
                (0.096, 0.135, 0.124),
                ("Oxblood", "Cloth red", "Canvas", "Faded brass")[j],
            )
        for j in (0, 1):
            box.block(
                (xs + (j - 0.5) * 0.176, 0.485, 3.377), (0.155, 0.142, 0.168), "Ink" if j else "Oxblood"
            )
            box.block((xs + (j - 0.5) * 0.176, 0.41, 3.396), (0.094, 0.004, 0.054), "Mica")
    # The inset paper timetable sits inside its aluminium frame.
    box.block((x, 0.628, 3.128), (0.809, 0.035, 0.553), "Pipe trim")
    box.block((x, 0.607, 3.128), (0.771, 0.009, 0.511), "Unbleached")
    box.block((x, 0.6, 3.326), (0.725, 0.004, 0.042), "Red ochre")
    for i in range(8):
        box.block((x, 0.599, 2.918 + 0.048 * i), (0.654, 0.004, 0.004), "Blue stencil")
    for i in range(4):
        box.block((x - 0.224 + 0.149 * i, 0.599, 3.086), (0.004, 0.004, 0.341), "Blue stencil")
    # Flask and a metal hot-water urn. A stack of tickets is held under a clip.
    flask(stores, (-2.148, -0.518, 2.637), "Tank red")
    for z1, z2, rad, mat in [
        (0, 0.054, 0.119, "Rubber"),
        (0.052, 0.266, 0.131, "Ivory vinyl"),
        (0.267, 0.29, 0.133, "Pipe trim"),
        (0.291, 0.326, 0.103, "Alloy"),
        (0.32, 0.353, 0.031, "Charcoal"),
    ]:
        stores.cyl((-2.807, -0.433, 2.637 + z1), (-2.807, -0.433, 2.637 + z2), rad, mat, 22)
    box.block((-2.804, -0.576, 2.778), (0.084, 0.076, 0.072), "Dark vinyl")
    box.block((-1.714, -0.454, 2.661), (0.212, 0.173, 0.043), "Unbleached")
    box.block((-1.667, -0.455, 2.686), (0.038, 0.192, 0.007), "Alloy")
    box.block((x, 0.126, 3.683), (2.205, 1.218, 0.156), "Birch trim")
    metal.block((x, 0.143, 3.585), (1.241, 0.149, 0.036), "Reading lights")
    light(
        "补票台  /  Service lamp",
        (x, 0.14, 3.548),
        33,
        (1, 0.612, 0.284),
        g,
        "AREA",
        1.19,
        (x, 0.547, 2.643),
        0.178,
        ship,
    )
    box.build("中舱补票台  /  Laminate kiosk and ticket board", g, ship, 0.006)
    metal.build("柜台镶条  /  Cabinet hardware", g, ship)
    stores.build("搪瓷壶与货架  /  Flask, urn and provisions", g, ship)


def holdall(m, base, length, width, height, cloth, strap, phase):
    """End gussets, webbing under tension, a pair of handles and the zipper."""
    x, y, z = base

    def loop(t, k):
        a = section(x, y, z + height * t, length * k / 2, width * k / 2, 0.391)
        for j, p in enumerate(a):
            p.x += 0.011 * sin(j * 3.1 + t * 6 + phase)
            p.z += 0.009 * sin(j * 1.64 + t * 4.2 + phase)
        return a

    levels = [
        (0.019, 0.84),
        (0.061, 0.968),
        (0.198, 1),
        (0.491, 0.957),
        (0.71, 0.929),
        (0.916, 0.802),
        (0.983, 0.571),
    ]
    m.loft([loop(t, k) for t, k in levels], cloth, True, True)
    for s in (-1, 1):
        for sign in [-1, 1]:
            centre = x + sign * length * 0.212
            points = [
                xyz(
                    centre + 0.012 * sin(phase + sign * t),
                    y + s * (width * k * 0.505 + 0.003),
                    z + height * t,
                )
                for t, k in levels
            ]
            m.tube(points, 0.015, strap, 7)
        h = z + height
        cy = y + s * width * 0.284
        m.tube(
            [
                (x + length * t, cy + 0.032 * sin(pi * (t + 0.5) + phase), h + a)
                for t, a in [
                    (-0.21, -0.02),
                    (-0.16, 0.063),
                    (-0.1, 0.093),
                    (0.073, 0.101),
                    (0.144, 0.075),
                    (0.21, -0.016),
                ]
            ],
            0.013,
            strap,
            7,
        )
    m.tube(
        [
            xyz(x + t * length, y, z + height * k)
            for t, k in [
                (-0.43, 0.741),
                (-0.367, 0.926),
                (-0.23, 0.983),
                (0.04, 0.95),
                (0.26, 0.99),
                (0.395, 0.869),
            ]
        ],
        0.008,
        "Dark vinyl",
        6,
    )


def baggage(g, ship):
    rack, cases, soft = Mesh(), Mesh(), Mesh()
    # Dedicated racks at the ends of two seating banks on opposite sides.
    for i, (cx, cy) in enumerate([(-9.84, -2.688), (-8.967, 2.521)]):
        for a in (-0.829, 0.829):
            for b in (-0.399, 0.399):
                p = xyz(cx + a, cy + b, FLOOR)
                rack.cyl(p, p + Z * 2.42, 0.019, "Pipe trim", 9)
                rack.cyl(p, p + Z * 0.048, 0.042, "Gunmetal", 9)
        for h in (1.711, 2.294, 2.829, 3.412):
            rack.block((cx, cy, h), (1.663, 0.824, 0.038), "Alloy")
            for v in [-0.402, 0.402]:
                rack.cyl(
                    (cx - 0.83, cy + v, h + 0.084),
                    (cx + 0.83, cy + v, h + 0.084),
                    0.011,
                    "Pipe trim",
                    8,
                )
                rack.block((cx, cy + v, h), (1.669, 0.019, 0.035), "Elm rail")
        for j in range(4):
            cases.block(
                (cx - 0.56 + j * 0.372, cy, 1.984), (0.336, 0.61, 0.493), "Ink" if j % 2 else "Canvas"
            )
        holdall(
            soft, (cx + 0.326, cy - 0.117, 2.316), 0.706, 0.475, 0.348, "Bag canvas", "Charcoal", i * 5
        )
        if i:
            holdall(
                soft, (cx - 0.346, cy - 0.15, 2.861), 0.703, 0.43, 0.312, "Oxblood", "Dark vinyl", 4.1
            )
            holdall(soft, (cx + 0.344, cy - 0.108, 2.856), 0.581, 0.403, 0.204, "Ink", "Grey welt", 1.8)
        else:
            holdall(
                soft,
                (cx + 0.426, cy - 0.114, 2.858),
                0.642,
                0.443,
                0.312,
                "Oxblood",
                "Unbleached",
                3.47,
            )
        # Reused foam box with overhanging lid, secured with two narrow ties.
        cx -= 0.429
        for z, h, L, W in [(2.47, 0.304, 0.631, 0.483), (2.639, 0.034, 0.65, 0.497)]:
            cases.block((cx, cy, z), (L, W, h), "Mica")
        for d in [-0.177, 0.177]:
            x = cx + d
            rack.tube(
                [
                    (x, cy - 0.246, 2.31),
                    (x, cy - 0.252, 2.638),
                    (x, cy - 0.247, 2.66),
                    (x, cy + 0.247, 2.66),
                    (x, cy + 0.241, 2.311),
                ],
                0.008,
                "Red ochre",
                6,
            )
    # Hand baggage is left on the vacant seats beside a traveller.
    holdall(
        soft, (ROWS[5] + 0.033, -BANK[0], 2.081), 0.416, 0.397, 0.359, "Bag canvas", "Charcoal", 0.986
    )
    holdall(soft, (ROWS[15] + 0.026, -BANK[0], 2.087), 0.459, 0.389, 0.349, "Oxblood", "Canvas", 1.488)
    rack.build("寄物架  /  Luggage racks", g, ship)
    cases.build("捆扎箱  /  Tied parcels", g, ship, 0.008)
    soft.build("旅行袋  /  Soft luggage", g, ship)


def furnishings(g, ship):
    m = Mesh()
    for x in [-10.633, -7.812, -4.19, -0.057, 3.897, 7.284, 10.934]:
        for y in (-1.47, 1.47):
            p = xyz(x, y, FLOOR)
            m.cyl(p, p + Z * 2.427, 0.042, "Post enamel", 16)
            m.cyl(p, p + Z * 0.146, 0.063, "Alloy", 12)
            m.cyl(p + Z * 2.336, p + Z * 2.431, 0.074, "Alloy", 12)
            m.cyl(p + Z * 1.268, p + Z * 1.301, 0.046, "Gunmetal", 12)
    m.build("承重柱  /  Deckhead pillars", g, ship)


def companion_opening(m, contour):
    """Leave the hatch open through the hull plating between two of the flat deck stations."""
    edge = contour[: len(contour) // 2]
    i = next(i for i, p in enumerate(edge) if p.x > LANDING)
    assert edge[i].x > END
    a, b = edge[i - 1 : i + 1]

    def ring(x):
        starboard = a.lerp(b, (x - a.x) / (b.x - a.x))
        return [starboard, xyz(x, -COAMING, a.z), xyz(x, COAMING, a.z), xyz(x, -starboard.y, a.z)]

    left, right = ring(LANDING), ring(END)
    m.panel(edge[:i] + left + contour[-i:], "Deck green")
    m.panel(contour[i:-i] + right[::-1], "Deck green")
    for n in [0, 2]:
        m.panel([left[n], right[n], right[n + 1], left[n + 1]], "Deck green")


def saloon_deck(m, z):
    for a, b in ((-13.26, LANDING), (END, 13.26)):
        m.block(((a + b) / 2, 0, z + 0.047), (b - a, 6.874, 0.117), "Deck green")
    for s in (-1, 1):
        side = 3.437 - COAMING
        m.block(
            ((LANDING + END) / 2, s * (COAMING + side / 2), z + 0.047),
            (END - LANDING, side, 0.117),
            "Deck green",
        )


def stairwell(g, ship):
    """Flight down to the half-landing. Handrails take the line of the stair stringer."""
    work, rail = Mesh(), Mesh()
    fall = 0.184
    run = 0.257
    centre = (LANDING + END) / 2
    for k in range(8):
        z = FLOOR - (k + 1) * fall
        x = LANDING + run * (k + 0.5)
        work.block((x, 0, z - 0.026), (run, 1.243, 0.052), "Deck green")
        work.block((x - run / 2, 0, z + fall / 2), (0.029, 1.245, fall), "Mica")
        work.block((x - run / 2 + 0.025, 0, z + 0.006), (0.05, 1.218, 0.012), "Brass")
    work.block(
        ((END + LANDING + 8 * run) / 2, 0, FLOOR - 8 * fall - 0.026),
        (END - LANDING - 8 * run, 1.271, 0.052),
        "Deck green",
    )
    for s in [-1, 1]:
        y = s * (COAMING + 0.036)
        work.block((centre, y, 0.857), (END - LANDING, 0.064, 1.555), "Mica")
        post = [xyz(LANDING + i * (END - LANDING) / 7, y, FLOOR) for i in range(8)]
        for p in post:
            rail.cyl(p, p + 1.013 * Z, 0.017, "Faded brass", 10)
            for t in (0.07, 0.747, 0.879):
                rail.cyl(p + t * Z, p + (t + 0.032) * Z, 0.025, "Faded brass")
        for a, b in pairwise(post):
            rail.hoop((a + b) * 0.5 + Z * 0.58, X, Z, 0.132, 0.008, "Faded brass", 18)
            for sign in (-1, 1):
                rail.beam(
                    (a + b) * 0.5 + Z * 0.58 + X * 0.13 * sign,
                    (a if sign < 0 else b) + Z * 0.756,
                    0.013,
                    0.015,
                    "Faded brass",
                )
        for dz in [0.161, 0.782]:
            rail.cyl(post[0] + dz * Z, post[-1] + dz * Z, 0.012, "Faded brass", 10)
        rail.tube(
            [xyz(x, y, z) for x, z in [(LANDING, FLOOR + 1.011), (LANDING + 0.152, 2.66), (END, 2.66)]],
            0.039,
            "Elm rail",
            14,
            True,
        )
        rail.tube(
            [
                xyz(x, y * 0.863, z)
                for x, z in [
                    (LANDING, FLOOR + 1.0),
                    (LANDING + 7 * run, FLOOR + 1 - 7 * fall),
                    (LANDING + 8 * run, FLOOR + 1 - 8 * fall),
                ]
            ],
            0.027,
            "Pipe trim",
            9,
            True,
        )
    rail.cyl((END, -COAMING - 0.036, 2.66), (END, COAMING + 0.036, 2.66), 0.04, "Elm rail", 14)
    for j in range(1, 6):
        y = (COAMING + 0.036) * (j / 3 - 1)
        rail.cyl((END, y, FLOOR), (END, y, 2.653), 0.017, "Faded brass")
    # Enclosed post by the landing, holding a box monitor. The screen faces aft into the seats.
    post = xyz(LANDING, -COAMING - 0.036, FLOOR)
    rail.cyl(post, post + Z * 2.42, 0.044, "Elm rail", 14)
    p = post + Z * 1.666
    work.block(p + X * 0.19, (0.324, 0.48, 0.365), "Charcoal")
    work.sheet(p + 0.012 * X, Y, Z, 0.452, 0.349, 0.043, "Dark vinyl", 6, 0.062)
    work.sheet(p - 0.024 * X, Y, Z, 0.395, 0.28, 0.05, "Wheelhouse glass", 6)
    for k in range(7):
        work.block(p + xyz(0.099 + 0.028 * k, -0.242, 0.052), (0.011, 0.009, 0.064), "Rubber")
    rail.tube(
        [p + 0.332 * X, p + xyz(0.376, 0, -0.178), p + xyz(0.205, 0, -0.229), p - 0.19 * Z],
        0.009,
        "Cable",
        6,
    )
    rail.build("楼梯扶栏  /  Handrail and balusters", g, ship)
    work.build("中舱楼梯口  /  Companionway and monitor", g, ship, 0.006)


def forward(g, ship):
    # A narrow equipment locker at the end of the saloon leaves both side aisles open to the bow.
    panel, pipes, bag = Mesh(), Mesh(), Mesh()
    panel.block((11.082, 0.072, 2.847), (2.459, 1.318, 2.419), "Pale Formica")
    for x in (9.926, 10.538, 11.711, 12.244):
        panel.block((x, -0.599, 2.842), (0.018, 0.039, 2.411), "Alloy")
    panel.sheet((10.931, -0.621, 2.756), X, Z, 0.748, 2.181, 0.093, "Grey welt", 8, 0.048)
    panel.sheet((10.931, -0.648, 2.756), X, Z, 0.691, 2.11, 0.086, "Mica", 8, 0.035)
    panel.sheet((10.931, -0.676, 3.057), X, Z, 0.476, 0.622, 0.056, "Alloy", 7, 0.034)
    panel.sheet((10.931, -0.702, 3.057), X, Z, 0.407, 0.561, 0.04, "Ocean drape", 6, 0.028)
    for z in (2.014, 2.564, 3.498):
        pipes.cyl((10.54, -0.676, z), (10.54, -0.676, z + 0.146), 0.014, "Pipe trim")
    pipes.cyl((11.181, -0.724, 2.533), (11.069, -0.724, 2.533), 0.015, "Pipe trim")
    # A small framed passenger notice with a deck plan, visible beyond the man waiting to disembark.
    panel.block((11.626, -0.618, 3.129), (0.469, 0.05, 0.362), "Birch trim")
    panel.block((11.626, -0.649, 3.129), (0.442, 0.013, 0.337), "Unbleached")
    panel.sheet((11.573, -0.656, 3.245), X, Z, 0.272, 0.01, 0.003, "Red ochre")
    for z, length in [(3.109, 0.36), (3.183, 0.288)]:
        panel.sheet((11.626, -0.656, z), X, Z, length, 0.056, 0.02, "Grey welt", 6)
        panel.sheet((11.626, -0.6565, z), X, Z, length - 0.007, 0.049, 0.016, "Unbleached", 6)
        panel.sheet((11.608, -0.657, z), X, Z, 0.169, 0.008, 0.003, "Jade enamel")
    for k in range(3):
        panel.block((11.607, -0.658, 3.006 + 0.019 * k), (0.327, 0.005, 0.004), "Grey welt")
    # A narrow shelf for parcels with a rail in front and an aged bag on its middle tier.
    for i in (-1, 1):
        for x in (9.982, 10.454):
            p = xyz(x, -0.773 + i * 0.161, FLOOR)
            pipes.cyl(p, p + 1.76 * Z, 0.012, "Alloy", 8)
    for z in (1.768, 2.164, 2.508, 3.002):
        panel.block((10.216, -0.768, z), (0.48, 0.351, 0.02), "Birch trim")
        pipes.cyl((9.98, -0.934, z + 0.064), (10.454, -0.934, z + 0.064), 0.008, "Pipe trim", 8)
    holdall(bag, (10.216, -0.772, 2.524), 0.422, 0.289, 0.302, "Bag canvas", "Canvas", 3.211)
    panel.block((11.585, -0.956, 3.964), (0.662, 0.166, 0.192), "Mica")
    panel.block((11.585, -0.956, 3.855), (0.595, 0.142, 0.03), "Reading lights")
    light(
        "前舱门灯  /  Forward lobby",
        (11.585, -0.956, 3.824),
        9.7,
        (1, 0.571, 0.274),
        g,
        "AREA",
        0.591,
        (11.79, -0.609, 2.763),
        0.127,
        ship,
    )
    panel.build("前围壁  /  Service hatch & notice", g, ship, 0.004)
    pipes.build("置物栏  /  Luggage stops", g, ship)
    bag.build("帆布包  /  Canvas carry-on", g, ship)
