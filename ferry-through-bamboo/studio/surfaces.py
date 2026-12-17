"""Wet surfaces. Dimensions of all noises, pores and streaks are in metres."""

import math
from collections import defaultdict
from pathlib import Path

import bpy
from forms import D, M


def rgb(a):
    return tuple(a) + (1,) if len(a) == 3 else tuple(a)


def times(c, f):
    return tuple(x * f for x in c)


class Graph:
    def __init__(self, name, c=(0.4, 0.4, 0.4)):
        a = D.materials.new(name)
        M[name] = a
        a.diffuse_color = rgb(c)
        a.use_nodes = True
        self.a = a
        self.t = a.node_tree
        self.t.nodes.clear()
        self.out = self.n("OutputMaterial")
        self.p = None

    def n(self, k, **kw):
        n = self.t.nodes.new("ShaderNode" + k)
        for key, v in kw.items():
            setattr(n, key, v)
        return n

    def give(self, n, s, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.t.links.new(value, n.inputs[s])
        else:
            if isinstance(value, (tuple, list)) and len(value) == 3 and n.inputs[s].type == "RGBA":
                value = rgb(value)
            n.inputs[s].default_value = value

    def op(self, k, *input, output=0, **kw):
        n = self.n(k, **kw)
        for i, v in enumerate(input):
            self.give(n, i, v)
        return n.outputs[output]

    def math(self, k, a, b):
        return self.op("Math", a, b, operation=k)

    def vec(self, k, a, b, idx=0):
        return self.op("VectorMath", a, b, operation=k, output=idx)

    def mix(self, x, a, b, k="MIX"):
        return self.op("MixRGB", x, a, b, blend_type=k)

    def remap(self, x, start, end, low=0, high=1):
        return self.op("MapRange", x, start, end, low, high, clamp=True)

    def scale(self, x, v):
        return self.vec("MULTIPLY", x, (v, v, v) if isinstance(v, (int, float)) else v)

    def point(self):
        if self.p is None:
            self.p = self.op("NewGeometry", output="Position")
        return self.p

    def tex(self, key, coords):
        src = Path(__file__).parent / "maps" / (key + ".png")
        im = D.images.load(str(src), check_existing=True)
        n = self.n("TexImage")
        n.image = im
        n.extension = "REPEAT"
        self.give(n, "Vector", coords)
        return n.outputs[0]

    def noise(self, xyz, scale=1, detail=3.5, rough=0.65, warp=0.13):
        n = self.n("TexNoise")
        for s, v in [
            ("Vector", xyz),
            ("Scale", scale),
            ("Detail", detail),
            ("Roughness", rough),
            ("Distortion", warp),
        ]:
            self.give(n, s, v)
        return n.outputs[0]

    def bump(self, h, amount, dist, other=None):
        n = self.n("Bump")
        self.give(n, "Strength", amount)
        self.give(n, "Height", h)
        self.give(n, "Distance", dist)
        if other is not None:
            self.give(n, "Normal", other)
        return n.outputs[0]

    def base(self, col, r, m=0, coat=0, cr=0.09, norm=None):
        b = self.n("BsdfPrincipled")
        for s, v in [
            ("Base Color", col),
            ("Roughness", r),
            ("Metallic", m),
            ("Coat Weight", coat),
            ("Coat Roughness", cr),
        ]:
            self.give(b, s, v)
        if norm is not None:
            self.give(b, "Normal", norm)
        return b

    def emission(self, c, pow=1):
        return self.op("Emission", c, pow)

    def finish(self, o, mist=False):
        if mist:
            # Analytic extinction over the short path from the headland to the passage.
            near = self.op("CameraData", output="View Distance")
            f = self.math(
                "SUBTRACT",
                1,
                self.math("POWER", math.e, self.math("MULTIPLY", near, -0.00268)),
            )
            ray = self.op("LightPath", output="Is Camera Ray")
            o = self.op(
                "MixShader",
                self.math("MULTIPLY", ray, f),
                o,
                self.emission((0.046, 0.071, 0.102)),
            )
        self.give(self.out, 0, o)
        arrange(self.t, self.out)


def arrange(t, root):
    depths = {}

    def pos(n, i):
        if depths.get(n, -1) >= i:
            return
        depths[n] = i
        for s in n.inputs:
            for l in s.links:
                pos(l.from_node, i + 1)

    pos(root, 0)
    top = defaultdict(int)
    for node, i in sorted(depths.items(), key=lambda it: it[1]):
        node.location = (520 - 245 * i, 360 - top[i])
        node.width = 195
        top[i] += 165 + sum(28 for s in node.inputs if s.enabled and not s.hide)


def pure(name, c, strength=1, mist=False):
    g = Graph(name, c)
    g.finish(g.emission(c, strength), mist)


def surface(name, c, r=0.4, metal=0, coat=0, mist=False):
    g = Graph(name, c)
    g.finish(g.base(c, r, metal, coat).outputs[0], mist)


def pane():
    # A thin, slightly dirty optical pane. The irregular reflection remains on top of the interior.
    for name, c, reflect in [
        ("Cabin glass", (0.924, 0.938, 0.966), 0.235),
        ("Wheelhouse glass", (0.632, 0.716, 0.754), 0.397),
    ]:
        g = Graph(name, c)
        p = g.point()
        dirt = g.noise(g.scale(p, (9, 11, 1.816)), 2.84, 6)
        bubbly = g.noise(p, 146, 2)
        norm = g.bump(bubbly, 0.10, 0.0009, g.bump(dirt, 0.28, 0.008))
        trans = g.op("BsdfTransparent", c)
        glass = g.base((0.045, 0.071, 0.107), 0.103, 0.436, 0.66, 0.07, norm)
        f = g.remap(dirt, 0.23, 0.79, reflect * 0.571, reflect * 1.766)
        g.finish(g.op("MixShader", f, trans, glass.outputs[0]))


def marine():
    # Ship enamels. Broad patches, salt washed vertical streaking and small-scale orange peel.
    for name, base, rust in [
        ("Porcelain", (0.782, 0.786, 0.775), (0.246, 0.099, 0.034)),
        ("Steel blue", (0.069, 0.102, 0.135), (0.16, 0.059, 0.02)),
        ("Deck green", (0.079, 0.162, 0.162), (0.061, 0.045, 0.021)),
        ("Tank red", (0.311, 0.044, 0.022), (0.145, 0.033, 0.01)),
    ]:
        g = Graph(name, base)
        p = g.op("TexCoord", output="Object")
        broad = g.noise(p, 0.81, 5)
        narrow = g.noise(g.scale(p, (13, 12, 1.45)), 1, 6)
        c = g.mix(g.remap(broad, 0.25, 0.72), times(base, 0.65), times(base, 1.05))
        c = g.mix(g.remap(narrow, 0.29, 0.558), times(base, 0.673), c)
        c = g.mix(g.remap(g.math("ADD", broad, narrow), 1.265, 1.47, 0, 0.74), c, rust)
        q = g.op("TexCoord", output="Object")
        x = g.op("SeparateXYZ", q, output=0)
        y = g.op("SeparateXYZ", q, output=1)
        z = g.op("SeparateXYZ", q, output=2)
        u = g.math("ADD", x, g.math("MULTIPLY", y, 0.496))
        uv1 = g.op("CombineXYZ", g.math("MULTIPLY", u, 0.146), g.math("MULTIPLY", z, 0.239), 0)
        uv2 = g.op("CombineXYZ", g.math("MULTIPLY", u, -0.237), g.math("MULTIPLY", z, 0.336), 0)
        coating = g.mix(g.remap(broad, 0.303, 0.618), g.tex("enamel", uv1), g.tex("enamel", uv2))
        level = g.op("RGBToBW", coating)
        if name == "Porcelain":
            c = g.mix(0.569, c, coating)
            c = g.mix(g.remap(broad, 0.316, 0.631), g.scale(c, (0.46, 0.535, 0.594)), c)
            stain = g.remap(level, 0.602, 0.331, 0, 0.872)
            c = g.mix(stain, c, rust)
        else:
            c = g.mix(0.44, c, coating, "MULTIPLY")
        norm = g.bump(g.noise(p, 72, 3), 0.26, 0.001, g.bump(narrow, 0.2, 0.003))
        g.finish(
            g.base(
                c,
                g.remap(level, 0.24, 0.78, 0.69, 0.306),
                0.051,
                0.074,
                0.173,
                g.bump(level, 0.62, 0.011, norm),
            ).outputs[0],
            True,
        )
    for name, c, r, metal in [
        ("Gunmetal", (0.027, 0.035, 0.041), 0.28, 0.67),
        ("Rubber", (0.009, 0.013, 0.016), 0.48, 0),
        ("Silver", (0.412, 0.46, 0.48), 0.28, 0.73),
        ("Alloy", (0.31, 0.36, 0.376), 0.37, 0.52),
        ("Cable", (0.046, 0.043, 0.037), 0.62, 0.04),
        ("Bleached line", (0.353, 0.296, 0.217), 0.7, 0),
        ("Vermilion", (0.646, 0.127, 0.035), 0.32, 0.07),
        ("Ink", (0.016, 0.047, 0.075), 0.32, 0.25),
        ("Cloth red", (0.585, 0.014, 0.008), 0.61, 0),
        ("Brass", (0.88, 0.51, 0.051), 0.3, 0.4),
    ]:
        surface(name, c, r, metal, 0.19, True)
    for name, c in [
        ("Mica", (0.71, 0.66, 0.56)),
        ("Ivory vinyl", (0.61, 0.491, 0.363)),
        ("Upholstery", (0.045, 0.119, 0.153)),
        ("Charcoal", (0.015, 0.018, 0.019)),
    ]:
        surface(name, c, 0.66, mist=True)
    g = Graph("Drapery", (0.47, 0.351, 0.254))
    spot = g.noise(
        g.scale(g.op("TexCoord", output="Object"), (7.42, 4.31, 0.814)),
        1,
        4,
        0.676,
        0.161,
    )
    fibre = g.noise(g.point(), 116, 4)
    col = g.mix(g.remap(spot, 0.271, 0.716), (0.324, 0.229, 0.114), (0.782, 0.697, 0.591))
    b = g.base(col, 0.81, 0, 0, 0, g.bump(fibre, 0.17, 0.00065))
    g.give(b, "Sheen Weight", 0.286)
    g.finish(g.op("MixShader", 0.122, b.outputs[0], g.op("BsdfTranslucent", col)), True)
    pure("Reading lights", (1, 0.56, 0.236), 3.35, True)
    pure("Deck lamps", (1, 0.354, 0.081), 48.5, True)
    pure("Clouded glass", (1, 0.332, 0.071), 21.3, True)
    pure("Starboard lamp", (0.024, 1, 0.39), 2.75, True)
    pure("Port lamp", (1, 0.025, 0.008), 8, True)
    pure("Mast lamp", (1, 0.868, 0.672), 7.65, True)
    pure("Instrument", (0.149, 0.53, 0.43), 0.6, True)
    pane()
    rail_paint()
    for name, c in [
        ("Handrail", (0.165, 0.054, 0.024)),
        ("Canopy", (0.064, 0.092, 0.082)),
        ("Rain skin", (0.051, 0.063, 0.067)),
        ("Canvas", (0.11, 0.077, 0.052)),
        ("Red ochre", (0.263, 0.038, 0.016)),
    ]:
        surface(name, c, 0.518, 0.027, 0.066, True)
    for layer in [
        ("Deck fascia", 3.531, 4.122, 2.837, 0.831, 0.453),
        ("Bridge coaming", 4.269, 5.404, 3.313, 0.416, 0.592),
        ("Wheelhouse gutter", 6.369, 6.968, 2.323, 0.872, 0.43),
        ("Cap rail", 4.121, 4.343, 2.543, 0.193, 0.561),
        ("Awning lip", 6.768, 6.984, 2.357, 0.612, 0.472),
        ("Intake screens", 4.323, 6.421, 3.907, 0.389, 0.373),
    ]:
        washplate(*layer)


def plants():
    for i, c in enumerate(
        [
            (0.066, 0.137, 0.027),
            (0.118, 0.178, 0.049),
            (0.09, 0.146, 0.057),
            (0.05, 0.113, 0.04),
            (0.139, 0.155, 0.068),
            (0.077, 0.093, 0.04),
            (0.186, 0.116, 0.044),
        ]
    ):
        g = Graph(f"Culm {i}", c)
        p = g.point()
        stain = g.noise(g.scale(p, (22, 22, 4.82)), 1, 5, 0.627, 0.47)
        fibre = g.noise(g.scale(p, (415, 415, 12)), 1, 3)
        scar = g.noise(p, 39, 5)
        color = g.mix(g.remap(stain, 0.24, 0.731), times(c, 0.184), times(c, 1.597))
        color = g.mix(g.remap(fibre, 0.22, 0.66, 0, 0.43), color, times(c, 1.35))
        color = g.mix(g.remap(scar, 0.594, 0.716, 0, 0.63), color, (0.264, 0.265, 0.197))
        film = g.noise(g.scale(p, (54, 55, 11)), 1, 5, 0.566, 0.261)
        film = g.math("ADD", film, g.math("MULTIPLY", stain, 0.56))
        streak = g.remap(film, 0.763, 0.954)
        color = g.mix(streak, color, times(c, 0.258))
        # Damp wax blooms and larger islands of lichen on old culms.
        peels = g.noise(g.scale(p, (27, 29, 20)), 1, 4, 0.61, 0.38)
        patches = g.remap(
            g.math("ADD", peels, g.math("MULTIPLY", scar, 0.48)),
            0.891,
            1.089,
            0,
            0.57 if i in (1, 4, 5) else 0.28,
        )
        color = g.mix(patches, color, (0.172, 0.164, 0.092))
        uv = g.op("TexCoord", output="UV")
        culm = g.tex("culm", uv)
        tone = g.op("RGBToBW", culm)
        color = g.mix(0.74, color, culm)
        color = g.mix(
            0.84,
            color,
            g.mix(0.69, (0.423, 0.461, 0.287), (0.81, 0.962, 0.74)),
            "MULTIPLY",
        )
        finely = g.noise(p, 410, 2, 0.41, 0.08)
        rough = g.remap(stain, 0.29, 0.675, 0.136, 0.425)
        nm = g.bump(
            finely,
            0.31,
            0.00052,
            g.bump(fibre, 0.31, 0.00095, g.bump(stain, 0.534, 0.011)),
        )
        b = g.base(
            color,
            rough,
            0,
            g.remap(film, 0.67, 0.94, 0.106, 0.84),
            g.remap(film, 0.612, 1, 0.224, 0.051),
            g.bump(tone, 0.534, 0.00181, nm),
        )
        g.give(b, "IOR", 1.326)
        g.give(b, "Specular IOR Level", 0.304)
        g.finish(b.outputs[0])
    for name, c, r in [
        ("Brown scar", (0.103, 0.071, 0.021), 0.41),
        ("Wax", (0.184, 0.208, 0.116), 0.52),
        ("Sheath", (0.176, 0.103, 0.039), 0.51),
        ("Twig", (0.08, 0.136, 0.043), 0.35),
        ("Old twig", (0.078, 0.071, 0.039), 0.52),
        ("Midirib", (0.157, 0.218, 0.066), 0.37),
        ("Riparian", (0.033, 0.053, 0.026), 0.65),
    ]:
        surface(name, times(c, 0.71), r + 0.189, coat=0.037)
    for i, c in enumerate(
        [
            (0.068, 0.179, 0.029),
            (0.033, 0.103, 0.021),
            (0.124, 0.231, 0.047),
            (0.043, 0.159, 0.037),
            (0.055, 0.127, 0.015),
            (0.023, 0.079, 0.017),
            (0.158, 0.145, 0.03),
            (0.222, 0.125, 0.019),
            (0.077, 0.137, 0.053),
        ]
    ):
        g = Graph(f"Leaf {i}", c)
        p = g.point()
        veins = g.noise(g.scale(p, (191, 191, 48)), 1, 3)
        uneven = g.noise(p, 25, 4, 0.63, 0.19)
        washed = g.mix(g.remap(uneven, 0.23, 0.747), times(c, 0.55), times(c, 1.24))
        # Windward wet leaves still glint. In the lee the water film breaks up.
        reach = g.op("SeparateXYZ", p, output=1)
        shelter = g.remap(reach, 8, 22, 0, 1)
        washed = g.scale(washed, g.remap(shelter, 0, 1, 1, 0.79))
        coat = g.math(
            "MULTIPLY", g.remap(uneven, 0.367, 0.637, 0.129, 0.625), g.remap(shelter, 0, 1, 1, 0.39)
        )
        b = g.base(
            washed,
            g.math("ADD", g.remap(veins, 0.21, 0.81, 0.273, 0.534), g.math("MULTIPLY", shelter, 0.068)),
            0,
            coat,
            g.remap(shelter, 0, 1, 0.124, 0.208),
            g.bump(veins, 0.29, 0.00041),
        )
        g.give(b, "IOR", 1.317)
        g.give(b, "Specular IOR Level", 0.195)
        g.finish(g.op("MixShader", 0.213, b.outputs[0], g.op("BsdfTranslucent", washed)))
    g = Graph("Water beads", (0.33, 0.41, 0.47))
    b = g.base((0.93, 0.98, 1), 0.021)
    g.give(b, "IOR", 1.333)
    g.give(b, "Transmission Weight", 0.98)
    g.finish(b.outputs[0])
    g = Graph("Sea", (0.113, 0.075, 0.036))
    p = g.point()
    # Suspended silt changes the water-leaving light. At grazing incidence
    # the reflected sky and the glints of the lamps keep their own chromaticity.
    silt = g.noise(g.scale(p, (0.28, 0.117, 0.39)), 1, 4.6, 0.53, 0.39)
    water = g.mix(g.remap(silt, 0.26, 0.71), (0.089, 0.052, 0.012), (0.279, 0.156, 0.042))
    chop = g.noise(g.scale(p, (1.96, 5.3, 1.1)), 1, 2.1, 0.48, 0.17)
    drops = g.n("TexVoronoi", voronoi_dimensions="2D")
    g.give(drops, "Vector", p)
    g.give(drops, "Scale", 5.1)
    d = drops.outputs["Distance"]
    wave = g.math("SINE", g.math("MULTIPLY", d, 45), 0)
    rings = g.math("MULTIPLY", wave, g.remap(d, 0.1, 0.48, 1, 0))
    normal = g.bump(rings, 1, 0.00016, g.bump(chop, 1, 0.0083))
    roughness = g.remap(chop, 0.28, 0.68, 0.049, 0.094)
    sea = g.base(water, roughness, norm=normal)
    g.give(sea, "IOR", 1.334)
    # Ribbons and flecks of broken foam share the displacement of the wave itself.
    air = g.op("Attribute", attribute_name="Entrained air", output="Fac")
    eddies = g.noise(g.scale(p, (1.44, 3.83, 2.71)), 1, 5.2, 0.61, 0.58)
    bubbles = g.noise(p, 31, 2.5, 0.57, 0.23)
    streaks = g.math("ADD", g.remap(eddies, 0.25, 0.73, -0.43, 0.43), g.math("MULTIPLY", bubbles, 0.28))
    gas = g.math("ADD", air, streaks)
    froth = g.mix(g.remap(gas, 0.53, 0.94), (0.213, 0.154, 0.078), (0.805, 0.746, 0.622))
    foam = g.base(froth, 0.326, norm=g.bump(bubbles, 1, 0.009, g.bump(eddies, 1, 0.066)))
    cover = g.math("MULTIPLY", g.remap(air, 0.065, 0.34), g.remap(gas, 0.396, 0.657))
    g.finish(g.op("MixShader", cover, sea.outputs[0], foam.outputs[0]), True)
    g = Graph("Aerated spray")
    spray = g.base((0.647, 0.585, 0.488), 0.151)
    g.give(spray, "IOR", 1.334)
    g.finish(spray.outputs[0], True)


def washplate(name, zmin, zmax, repeat, offset, power):
    """Tie the direction of draining rust to the actual paint edges of each section.
    V runs from sill to lip. Two different scales of oxide are interrupted by later repairs.
    """
    g = Graph(name, (0.46, 0.397, 0.33))
    p = g.op("TexCoord", output="Object")
    x, y, z = [g.op("SeparateXYZ", p, output=i) for i in range(3)]
    s = g.math("ADD", x, g.math("MULTIPLY", y, 0.569))
    u = g.math("ADD", g.math("MULTIPLY", s, 1 / repeat), offset)
    v = g.remap(z, zmin, zmax, 0.014, 0.988)
    coarse = g.noise(g.scale(p, (1.71, 1.44, 0.683)), 1, 5, 0.581, 0.28)
    streak = g.noise(g.scale(p, (17.3, 14.2, 1.695)), 1, 4, 0.655, 0.51)
    pits = g.noise(p, 96, 4, 0.601, 0.22)
    # Keep the broad runs vertical while breaking up the tiling in the horizontal direction.
    u = g.math(
        "ADD",
        u,
        g.remap(
            g.noise(g.scale(p, (0.67, 0.31, 0.017)), 1, 3, 0.52, 0.138),
            0.276,
            0.755,
            -0.103,
            0.112,
        ),
    )
    oxide = g.tex("oxidation", g.op("CombineXYZ", u, v, 0))
    other = g.tex(
        "oxidation",
        g.op(
            "CombineXYZ",
            g.math("MULTIPLY", u, -1.733),
            g.remap(v, 0, 1, 0.12, 0.981),
            0,
        ),
    )
    oxide = g.mix(g.remap(coarse, 0.432, 0.623), oxide, other)
    grey = g.op("RGBToBW", oxide)
    paint = g.tex(
        "enamel",
        g.op("CombineXYZ", g.math("MULTIPLY", s, 0.258), g.math("MULTIPLY", z, 0.311), 0),
    )
    chalk = g.mix(g.remap(coarse, 0.246, 0.675), (0.396, 0.485, 0.526), (0.938, 0.91, 0.804))
    paint = g.mix(0.694, paint, chalk, "MULTIPLY")
    rust = g.remap(grey, 0.417, 0.086, 0, 1)
    strip = g.math("ADD", g.math("MULTIPLY", coarse, 0.636), g.math("MULTIPLY", streak, 0.364))
    exposed = g.remap(strip, 0.318, 0.609, 0.115 * power, 0.986 * power)
    exposed = g.math("MAXIMUM", exposed, g.math("MULTIPLY", rust, power * 0.932))
    col = g.mix(exposed, paint, oxide)
    col = g.mix(g.remap(streak, 0.343, 0.574), g.scale(col, (0.551, 0.553, 0.567)), col)
    col = g.mix(g.remap(v, 0.626, 0.989, 0, 0.337), col, (0.144, 0.083, 0.037), "MULTIPLY")
    # Salt bloom is matte. Dense, newly exposed patches retain a thin film.
    rough = g.remap(grey, 0.078, 0.651, 0.728, 0.354)
    norm = g.bump(pits, 0.319, 0.0012, g.bump(grey, 0.74, 0.00581, g.bump(streak, 0.442, 0.0029)))
    b = g.base(col, rough, 0.035, g.remap(streak, 0.411, 0.684, 0.019, 0.173), 0.19, norm)
    g.give(b, "Specular IOR Level", 0.284)
    g.finish(b.outputs[0], True)


def rail_paint():
    g = Graph("Off white", (0.451, 0.433, 0.36))
    p = g.op("TexCoord", output="Object")
    scale = g.noise(p, 2.447, 6, 0.617, 0.646)
    rub = g.noise(p, 29, 4, 0.621, 0.32)
    chip = g.math("ADD", scale, g.math("MULTIPLY", rub, 0.621))
    color = g.mix(g.remap(scale, 0.257, 0.674), (0.311, 0.321, 0.297), (0.677, 0.677, 0.606))
    color = g.mix(g.remap(chip, 0.899, 1.047), color, (0.225, 0.082, 0.026))
    color = g.mix(g.remap(chip, 1.04, 1.144), color, (0.036, 0.023, 0.018))
    g.finish(
        g.base(color, 0.507, 0.077, 0.113, 0.159, g.bump(chip, 0.418, 0.0021)).outputs[0],
        True,
    )
