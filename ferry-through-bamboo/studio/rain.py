"""Rain over one open shutter. Each trace is located in metres, in front of or behind real objects.

Only the specular contribution of resolved drops is sampled here. Extinction and light
from the much smaller unresolved droplets are accounted for by the marine haze.
"""

from array import array
from math import exp, hypot, sin, sqrt
from random import Random

from forms import Mesh, S, xyz
from surfaces import Graph, arrange
from weather import EYE, GATE_ASPECT, GATE_SHIFT, PAN, SHUTTER, TRACK, VESSEL_V, VFW

COLD = (0.66, 0.856, 1)
WARM = (1, 0.572, 0.289)
ATTRIBUTE = "Scattered radiance"
STREAK = "Water  •  single-scattered light"
FACES = ((0, 1, 2), (0, 2, 3), (1, 4, 5, 2), (2, 5, 6, 3), (4, 7, 5), (5, 7, 6))
BLACK = (0.0, 0.0, 0.0, 1.0)


class Shower:
    def __init__(self, rng):
        self.mesh = Mesh()
        self.colours = array("f")
        self.rng = rng

    def drop(self, p, vx, vz, d, strength, tint=COLD, vy=0, fraction=1):
        x, y, z = p
        z -= EYE
        # Project the relative velocity at mid-exposure. Positive pan is to starboard.
        dx = (vx - TRACK - x * vy / y - PAN * (y + x * x / y)) / (2 * SHUTTER)
        dz = (vz - z * (vy + PAN * x) / y) / (2 * SHUTTER)
        dx *= fraction
        dz *= fraction
        length = hypot(dx, dz)
        if length < 1e-5:
            return
        # Conserve integrated energy when a subpixel drop falls inside one footprint.
        # Cycles still integrates the actual finite aperture for each trace.
        half = sqrt((d * 1.02) ** 2 + (y * 0.000083) ** 2)
        sx, sz = -half * dz / length, half * dx / length
        j = self.rng.uniform(0.51, 0.867)
        k = self.rng.uniform(0.51, 0.867)
        a = self.rng.uniform(0.526, 1.474)
        radiance = strength * d / half

        def sample(t):
            r, g, b = tint
            return (r * t, g * t, b * t, 1.0)

        self.colours.extend(
            BLACK
            + BLACK
            + sample(radiance * a)
            + BLACK
            + BLACK
            + sample(radiance * (2 - a))
            + BLACK
            + BLACK
        )
        # Mid-frame camera coordinates. Its rotation over the shutter is already
        # included in dx,dz. Parenting avoids integrating that same blur twice.
        self.mesh.add(
            [
                (x + t * dx + q * sx, z + t * dz + q * sz, -y)
                for t, q in (
                    (-1, 0),
                    (-j, -1),
                    (-j, 0),
                    (-j, 1),
                    (k, -1),
                    (k, 0),
                    (k, 1),
                    (1, 0),
                )
            ],
            FACES,
            STREAK,
            False,
        )

    def finish(self, g, name):
        ob = self.mesh.build("Drizzle   /   " + name, g, S.camera)
        mesh = ob.data
        a = mesh.color_attributes.new(name=ATTRIBUTE, type="FLOAT_COLOR", domain="POINT")
        a.data.foreach_set("color", self.colours)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        ob.visible_transmission = ob.visible_volume_scatter = False
        ob.display_type = "WIRE"
        ob["Rain traces"] = len(mesh.vertices) // 8


def field(g, rng):
    # Gaps in the downpour persist in depth along wind-blown sheets.
    for y0, y1, count, power in [
        (3.2, 17, 1130, 0.151),
        (17, 49, 6894, 0.342),
        (49, 89, 13262, 0.253),
        (89, 147, 17494, 0.163),
    ]:
        drops = Shower(rng)
        for _ in range(count):
            u, v = rng.uniform(-0.01, 1.01), rng.uniform(-0.05, 1.05)
            y = rng.uniform(y0, y1)
            x = (u - 0.5) * y * VFW
            z = EYE + ((0.5 - v) / GATE_ASPECT + GATE_SHIFT) * y * VFW
            shear = x - 0.26 * z
            gust = sin(0.87 * shear + 0.093 * y) + 0.48 * sin(0.241 * y + shear * 2.23)
            d = 0.00072 + 0.00267 * rng.random() ** 2.35
            speed = 9.53 - 10.19 * exp(-d * 597) + rng.gauss(0, 0.332)
            wind = -0.96 - 0.422 * gust + rng.gauss(0, 0.292)
            near = y < 17
            if near:
                wind *= 0.65
            shine = 0.073 + 1.057 * rng.random() ** 4.32
            shine *= (0.714 + 0.352 * gust) * (0.43 + d * 309)
            # The opening in the cloud is brightest by the moon, fading out to sea.
            silver = exp(-((u - 0.166) ** 2 + ((v - 0.135) / GATE_ASPECT) ** 2) * 18)
            # Most drops are unresolved against a dark bank. Only caught
            # facets and the open patch of sky give the long cool glints.
            shine *= 0.252 + 0.442 * silver**2 + 0.144 * max(0, gust)
            if z > 0.05:
                drops.drop((x, y, z), wind, -speed, d, power * shine, vy=rng.uniform(-0.9, 0.6))
        drops.finish(g, f"风雨  {y0:g}–{y1:g} m")


def close_glints(g):
    # Only the brief specular peak as a drop tumbles free of the canopy.
    # The aperture and distance determine the shape and size of the defocus.
    near = Shower(Random(48171))
    for u, v, y, width, power, duration in [
        (0.194, 0.66, 2.46, 0.00168, 0.094, 0.105),
        (0.851, 0.396, 2.83, 0.00132, 0.157, 0.058),
        (0.369, 0.82, 1.91, 0.00216, 0.062, 0.118),
        (0.087, 0.324, 1.64, 0.0017, 0.127, 0.087),
    ]:
        p = ((u - 0.5) * y * VFW, y, EYE + ((0.5 - v) / GATE_ASPECT + GATE_SHIFT) * y * VFW)
        near.drop(p, -0.45, -3.17, width, power, fraction=duration)
    near.finish(g, "近雨  /  Transient glints")


def lamplight(g, ship, rng):
    # A real lamp inboard of the valance illuminates a small volume just outside it.
    transform = ship.matrix_world.copy()
    lit = Shower(rng)
    deck = [o for o in ship.children if o.name.startswith("Wind deck") and o.location.y < 0]
    lamps = [o.location.copy() for o in deck]
    for lamp, fixture in zip(lamps, deck):
        for _ in range(862):
            p = lamp + xyz(rng.gauss(0, 0.969), -rng.uniform(0.516, 2.31), rng.uniform(-2.12, 0.28))
            delta = p - lamp
            if p.y > -4.115 and p.z < 4.335:
                continue
            energy = (fixture.data.energy / 113) * 0.917 / (0.154 + delta.length_squared) ** 1.26
            d = rng.uniform(0.00067, 0.00295)
            lit.drop(
                transform @ p,
                rng.gauss(-1.02, 0.39),
                -rng.uniform(5.34, 8.95),
                d,
                energy * rng.uniform(0.095, 1.494) ** 2,
                WARM,
            )
    lit.finish(g, "雨篷灯下  /  Warm backscatter")

    # Drops passing the white lantern are lit from behind. The brightest
    # specular facets subtend only a tiny fraction of the fall.
    mast = xyz(*ship["Mast light position"])
    spray = Shower(Random(73467))
    r = spray.rng
    for _ in range(1173):
        dp = xyz(r.gauss(0, 0.795), -r.uniform(0.129, 1.899), r.gauss(0, 0.816))
        energy = 0.465 * (0.043 + r.random() ** 5.53) / (0.26 + dp.length_squared)
        spray.drop(
            transform @ (mast + dp),
            r.gauss(-1.47, 0.49),
            -r.uniform(5.72, 8.67),
            r.uniform(0.00069, 0.00287),
            energy,
            (0.938, 0.952, 1),
        )
    spray.finish(g, "桅灯下  /  Masthead")

    # The overhang shelters the passage. Only light escaping the openings
    # reaches the outboard curtain of rain, falling beyond the side rail.
    spill = Shower(Random(9175))
    r = spill.rng
    for i in range(14):
        xw = (i - 6.5) * (26.52 / 14)
        for _ in range(220):
            dx = r.gauss(0, 0.553)
            dy = r.uniform(0.838, 2.44)
            dz = r.uniform(-0.846, 0.947)
            p = xyz(xw + dx, -3.37 - dy, 2.978 + dz)
            strength = 0.433 * (0.046 + r.random() ** 3.91) / (0.53 + dy**2 + dz**2 + dx**2)
            spill.drop(
                transform @ p,
                r.gauss(-1.05, 0.3),
                -r.uniform(5.33, 8.17),
                r.uniform(0.00062, 0.00303),
                strength,
                WARM,
            )
    spill.finish(g, "窗外  /  Window spill")

    # Water clings to the low points of the lashed canvas before breaking into
    # descending chains. Newly released drops still move with the ferry.
    lip = Shower(rng)
    for a, b in [
        (-12.738, -9.825),
        (-9.796, -6.871),
        (-6.846, -3.935),
        (-3.906, -1.294),
    ]:
        for frac in (0.234, 0.766, rng.random()):
            x0 = a + frac * (b - a) + rng.gauss(0, 0.042)
            amount = rng.uniform(0.45, 1.11)
            for _ in range(rng.randint(25, 63)):
                t = rng.uniform(0.014, 0.648)
                p = xyz(
                    x0 - 1.29 * t * t + rng.gauss(0, 0.003 + 0.066 * t),
                    -3.757 - t * 0.581 + rng.gauss(0, 0.002 + 0.043 * t),
                    6.58 - 4.9 * t * t,
                )
                source = min((p - q).length_squared for q in lamps)
                warm = 0.591 / (source + 0.231)
                col = tuple(0.143 * c + warm * w for c, w in zip(COLD, WARM))
                lip.drop(
                    transform @ p,
                    VESSEL_V.x - 2.58 * t,
                    -9.8 * t,
                    rng.uniform(0.0014, 0.0044),
                    (rng.random() ** 2 + 0.113) * amount,
                    col,
                    VESSEL_V.y - 0.581,
                )
    lip.finish(g, "滴檐  /  Canvas drip line")


def spindrift(g, ship):
    """Resolve local light transport near the lamps. Taper density on all six sides."""
    h = Graph("舷侧雨雾   /   Spindrift")
    p = h.op("TexCoord", output="Object")
    density = h.noise(h.scale(p, (0.37, 0.29, 1.08)), 1, 3, 0.56, 0.23)
    density = h.remap(density, 0.228, 0.737, 0.0037, 0.0196)
    x, y, z = [h.op("SeparateXYZ", p, output=i) for i in range(3)]
    for q, a, b, c, d in (
        (x, -18, -11.5, 12.5, 16),
        (y, -8.2, -5, -3.4, -2.7),
        (z, 1.0, 2.9, 6.36, 7.5),
    ):
        density = h.math("MULTIPLY", density, h.remap(q, a, b))
        density = h.math("MULTIPLY", density, h.remap(q, c, d, 1, 0))
    n = h.n("VolumeScatter")
    h.give(n, "Color", (0.79, 0.86, 0.96))
    h.give(n, "Density", density)
    h.give(n, "Anisotropy", 0.29)
    h.give(h.out, "Volume", n.outputs[0])
    arrange(h.t, h.out)
    m = Mesh()
    m.block((-1, -5.45, 4.25), (34, 5.5, 6.5), h.a.name)
    ob = m.build("舷侧雨雾   /   Sea mist", g, ship)
    ob.display_type = "WIRE"


def bank_mist(g):
    # A thin, broken layer in the lee of the ridge. Its height varies in metres,
    # independent of the framing and of the silhouette of the boat.
    h = Graph("坡上雾   /   Rain in the lee")
    p = h.point()
    x, y, z = [h.op("SeparateXYZ", p, output=i) for i in range(3)]
    wind = h.noise(h.scale(p, (0.74, 0.37, 1.31)), 1, 3, 0.55, 0.23)
    wet = h.noise(h.scale(p, (0.229, 0.14, 0.713)), 1, 3, 0.57, 0.21)
    relief = h.math("ADD", z, h.remap(wind, 0.28, 0.68, -0.33, 0.33))
    density = h.remap(wet, 0.247, 0.769, 0.00067, 0.0071)
    for q, lo, start, end, hi in (
        (x, -8.5, -5.6, 5.6, 8.5),
        (y, 12.5, 17, 25.8, 32),
        (relief, 4.28, 5.04, 5.33, 6.16),
    ):
        density = h.math("MULTIPLY", density, h.remap(q, lo, start))
        density = h.math("MULTIPLY", density, h.remap(q, end, hi, 1, 0))
    mist = h.n("VolumeScatter")
    h.give(mist, "Density", density)
    h.give(mist, "Color", (0.653, 0.792, 0.954))
    h.give(mist, "Anisotropy", 0.41)
    h.give(h.out, "Volume", mist.outputs[0])
    arrange(h.t, h.out)
    block = Mesh()
    block.block((0, 22.25, 5.18), (17, 19.5, 2.73), h.a.name)
    block.build("坡上雾   /   Hillside mist", g).display_type = "WIRE"


def squall(g, ship):
    h = Graph(STREAK)
    color = h.op("Attribute", attribute_name=ATTRIBUTE, output="Color")
    h.finish(h.op("AddShader", h.op("BsdfTransparent"), h.emission(color)))
    h.a.cycles.emission_sampling = "NONE"
    rng = Random(81416)
    field(g, rng)
    close_glints(g)
    if ship:
        bank_mist(g)
        spindrift(g, ship)
        lamplight(g, ship, rng)
