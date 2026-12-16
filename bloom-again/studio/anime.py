"""雨上がり / The light that stayed. A Cycles cel setup for the original camera.

Apply in RAM only. Pigment comes from the flower's growth UVs, surface
normals and real contact edges. The sun and caustics still hit the set.
"""

from pathlib import Path
from math import pi, cos, sin, tau
import random

import bpy
from mathutils import Vector as V

D = bpy.data
S = bpy.context.scene
studio = Path(__file__).resolve().parent
exec(compile((studio / 'scene/nodes.py').read_text(), 'nodes.py', 'exec'))


def rgb(code, gain=1):
    def linear(b):
        v = int(b, 16) / 255
        return gain * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)

    return tuple(linear(code[i : i + 2]) for i in (0, 2, 4)) + (1.0,)


def wash(a, *stops, hard=False):
    return ramp(a, *((u, rgb(col)) for u, col in stops), method='CONSTANT' if hard else 'LINEAR')


def dot(a, b):
    return N('VectorMath', {0: a, 1: b}, index=1, operation='DOT_PRODUCT')


def combine(bias, *pairs):
    for factor, val in pairs:
        bias = add(bias, mul(factor, val))
    return bias


def gate(t, a, b):
    return N('Math', {0: add(t, -a), 1: 1 / (b - a)}, operation='MULTIPLY', use_clamp=True)


def at(t):
    return mathn('ABSOLUTE', t)


def wave(v, f, phase=0):
    return mathn('SINE', add(mul(v, f), phase))


def select(m):
    global mat, nodes, out
    mat = m
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = node('OutputMaterial')
    mat.cycles.emission_sampling = 'NONE'


def ink(c, strength=1):
    return N('Emission', {'Color': c, 'Strength': strength})


def emit(c, strength=1):
    done(ink(c, strength))


def pigment(diffuse, base):
    done(N('AddShader', {0: N('BsdfDiffuse', {'Color': diffuse}), 1: ink(base)}))


def geometry():
    normal = coord('Normal')
    incidence = dot(normal, coord('Incoming'))
    sun = dot(normal, (-0.61, -0.26, 0.745))
    return normal, sun, incidence


def petals(young, fallen):
    _, sun, incidence = geometry()
    u, v, _ = sep(uvcoord())
    seed = N('ObjectInfo', index='Random')
    streak = noise(1, 2, 0.53, 0.16, stretch(uvcoord(), (3, 15, 1)))
    brush = wave(v, 42, add(mul(1.45, u), mul(2.1, seed)))
    index = combine(-0.044, (0.55, u), (0.292, sun), (0.157, seed), (0.067, streak), (0.055, brush))
    if young:
        index = add(index, -0.012)
        scale = [
            (0, 'aa3945'),
            (0.18, 'e85029'),
            (0.29, 'ff7f20'),
            (0.43, 'ffb72e'),
            (0.63, 'ffe275'),
            (0.84, 'fff5bc'),
        ]
    else:
        scale = [
            (0, '842340'),
            (0.13, 'be343e'),
            (0.24, 'ea4727'),
            (0.37, 'ff7124'),
            (0.56, 'ff9f2f'),
            (0.75, 'ffd663'),
        ]
    tint = wash(index, *scale, hard=True)
    tint = mix(0.27, tint, wash(index, *scale))
    # Taper the lines following the folds. Keep the throat in vermilion ink.
    ribs = mul(gate(brush, -0.91, -0.989), gate(u, 0.83, 0.1))
    tint = mix(mul(ribs, 0.63), tint, rgb('a13035'))
    rim = mathn('MINIMUM', mul(2, mathn('MINIMUM', v, add(1, mul(-1, v)))), add(1, mul(-1, u)))
    cap = gate(add(u, mul(0.055, streak)), 0.986, 0.994)
    tint = mix(mul(cap, gate(sun, -0.31, 0.32)), tint, rgb('ffea9a', 1.35))
    margin = mathn('MAXIMUM', gate(rim, 0.023, 0.009), gate(incidence, 0.14, 0.045))
    tint = mix(margin, tint, mix(gate(sun, 0.22, 0.65), rgb('74213a'), rgb('ffbf46')))
    if fallen:
        tint = cmul(tint, rgb('cfaba3'))
    emit(tint)


def greenery(name):
    _, sun, incidence = geometry()
    band = combine(
        0.445, (0.425, sun), (0.095, noise(63, 2)), (0.055, N('ObjectInfo', index='Random'))
    )
    palette = [
        (0.0, '162440'),
        (0.255, '194453'),
        (0.43, '24665a'),
        (0.63, '659249'),
        (0.85, 'bed353'),
    ]
    if name.startswith('Pinnae'):
        band = add(band, -0.085)
        edge = gate(N('Attribute', index='Fac', attribute_name='Mesophyll'), 0.74, 0.16)
    elif name.startswith(('Pinnate', 'Veil')):
        band = add(band, 0.133)
        edge = 0
    else:
        edge = gate(incidence, 0.32, 0.115)
    tint = mix(0.26, wash(band, *palette, hard=True), wash(band, *palette))
    emit(mix(edge, tint, mix(gate(sun, 0.21, 0.6), rgb('16263d'), rgb('d5ed6e'))))


def pollen(name):
    _, sun, facing = geometry()
    q = combine(0.46, (0.36, sun), (0.19, facing))
    if 'claret' in name or 'ochre' in name:
        s = [(0, '481a39'), (0.45, '9b3630'), (0.77, 'eb7625')]
    elif 'opening' in name:
        s = [(0, '662540'), (0.32, 'ad4521'), (0.66, 'fb9325')]
    else:
        s = [(0, '83313a'), (0.285, 'ea7224'), (0.56, 'ffce37'), (0.82, 'fff39a')]
    emit(wash(q, *s, hard=True))


def plaster(behind):
    p = coord()
    x, y, z = sep(p)
    broad = noise(18, 4, 0.56, 0.45, stretch(p, (1.6, 1.0, 0.72)))
    mark = noise(71, 3, 0.59, 0.27, stretch(p, (2.15, 1.0, 0.78)))
    grit = noise(459, 2, 0.58, 0.21, p)
    paint = combine(0, (0.68, broad), (0.27, mark), (0.05, grit))
    # Shadow pigment varies with height and proximity to the jamb.
    gradient = combine(-0.084, (1.36, z), (1.22, x), (0.32, broad))
    shade = wash(
        gradient, (0, '131a3e'), (0.32, '293e6b'), (0.57, '3f6286'), (0.83, '5a7e9c'), (1, '7ba3ba')
    )
    chips = wash(
        paint,
        (0, '346b85'),
        (0.32, '6695aa'),
        (0.41, '94a8bd'),
        (0.56, 'aaaff3'),
        (0.68, 'dac1ae'),
        hard=True,
    )
    shade = mix(0.073, shade, chips)
    shade = mix(gate(paint, 0.37, 0.34), shade, cmul(shade, rgb('a7c0d9')))
    shade = mix(gate(paint, 0.645, 0.66), shade, cmul(shade, rgb('decce7')))
    lamp = wash(
        paint,
        (0.3, '948696'),
        (0.38, 'c5bfb2'),
        (0.448, 'f3d9b9'),
        (0.635, 'feddb0'),
        (0.69, 'dcad8d'),
        hard=True,
    )
    if behind:
        pigment(rgb('91625d', 0.17), mix(gate(z, -0.035, 0.0), rgb('0c0d25'), rgb('4f536d')))
        return
    # The light texture is measured in wall space, independently of the paint.
    uv = getuv(add(mul(x, 1 / 0.32), 0.14 / 0.32), mul(z, 1 / 0.32))
    source = N('TexImage', {0: uv}, image=D.images['return.exr'], extension='CLIP')
    shine = cmul(cmul(source, gate(z, 0.24, 0.196)), rgb('ffaf37', 1.245))
    pigment(cmul(lamp, (0.54, 0.558, 0.224, 1)), mix(1.0, shade, shine, 'ADD'))


def sky():
    # The backdrop is a 47 m plane in the courtyard. Anchor the cloud forms in
    # its own world coordinates so they ripple behind the actual sheet glass.
    p = coord()
    x, _, z = sep(p)
    height = mul(z, 0.229)
    air = wash(
        height, (0, 'ffdc9f'), (0.21, 'ffe3ba'), (0.38, '80dce7'), (0.7, '279dd7'), (1, '2557ab')
    )
    cloud = noise(1.2, 5, 0.54, 0.15, stretch(p, (1.0, 0.35, 1.55)))
    rake = noise(1.25, 4, 0.59, 0.22, stretch(p, (0.64, 1.0, 6.25)))
    # Contrails of high cirrus lit along one edge.
    trail = combine(-2.47, (-0.21, add(27, x)), (1.0, z), (-1.4, rake))
    high = mul(gate(trail, 0.24, -0.69), gate(trail, -0.48, -0.035))
    air = mix(mul(0.46, high), air, rgb('ffdebb'))
    # Silhouette of an anvil cloud moving out of frame.
    banks = combine(0.0, (-1.0, z), (0.6, rake))
    for cx, cz, rx, rz in [
        (-29.5, 0.38, 2.18, 0.86),
        (-28.23, 0.73, 1.05, 0.83),
        (-27.36, 0.73, 0.57, 0.48),
        (-25.26, 0.24, 2.18, 0.67),
        (-25.96, 0.77, 0.66, 0.48),
        (-25.30, 0.91, 0.77, 0.8),
        (-24.67, 1.44, 0.74, 0.89),
        (-24.08, 1.18, 0.64, 0.77),
        (-23.52, 1.66, 0.93, 1.10),
    ]:
        dx = mul(1 / rx, add(x, -cx))
        dz = mul(1 / rz, add(z, -cz))
        hump = combine(1.0, (-1.0, mul(dx, dx)), (-1.0, mul(dz, dz)))
        banks = mathn('MAXIMUM', banks, hump)
    form = combine(-0.58, (1.0, banks), (0.79, cloud), (0.38, rake))
    mass = combine(0.41, (0.44, form), (-0.133, z), (0.132, rake))
    color = wash(
        mass,
        (0, 'fffce3'),
        (0.19, 'fff5cc'),
        (0.322, 'ffd5ac'),
        (0.47, 'f2ac99'),
        (0.53, 'd79faa'),
        (0.71, '9e91bf'),
        (1, '737fc2'),
    )
    tint = mix(
        0.53,
        color,
        wash(
            mass,
            (0, 'ffffde'),
            (0.32, 'ffebbc'),
            (0.495, 'ffba9b'),
            (0.65, 'aea2ce'),
            (0.81, '968fc4'),
            hard=True,
        ),
    )
    air = mix(gate(form, -0.05, -0.008), air, tint)
    emit(air, 1.01)


def joinery(name):
    p = coord()
    n = coord('Normal')
    _, sun, facing = geometry()
    q = combine(
        0.21,
        (0.13, sun),
        (0.29, noise(62, 3, 0.6, 0.25, stretch(p, (1.7, 1.7, 0.46)))),
        (0.25, dot(n, (-0.49, -0.1, 0.78))),
    )
    if name.startswith(('Bronze', 'Old brass', 'Iron oxide')):
        scale = [
            (0, '261d39'),
            (0.25, '533842'),
            (0.49, '946355'),
            (0.64, 'dc8856'),
            (0.8, 'ffd584'),
        ]
    else:
        scale = [
            (0, '111a36'),
            (0.18, '1b2945'),
            (0.33, '283c5a'),
            (0.5, '3d536e'),
            (0.65, '61748a'),
            (0.76, '929795'),
        ]
    v = mix(0.25, wash(q, *scale), wash(q, *scale, hard=True))
    pigment(rgb('ebbf85', 0.17), v)


def wood():
    p = coord()
    x, y, z = sep(p)
    grain = noise(22, 4, 0.63, 0.19, stretch(p, (8.0, 1.06, 3.0)))
    mark = noise(73, 2, 0.66, 0.26, stretch(p, (13.0, 1.0, 3.0)))
    knots = noise(14, 3, 0.65, 0.63, stretch(p, (0.8, 1.0, 1.0)))
    value = combine(-0.1, (0.49, grain), (0.132, mark), (0.326, knots), (-0.84, y))
    swatches = [
        (0, '151939'),
        (0.24, '302643'),
        (0.385, '543952'),
        (0.49, '75505b'),
        (0.57, '985e58'),
        (0.71, 'c77f67'),
    ]
    shade = mix(0.51, wash(value, *swatches), wash(value, *swatches, hard=True))
    pos = getuv(add(mul(x, 1 / 0.32), 0.14 / 0.32), add(mul(y, 1 / 0.32), 0.18 / 0.32))
    field = N('TexImage', {0: pos}, image=D.images['board.exr'], extension='CLIP')
    shade = mix(1, shade, cmul(field, rgb('ff9f38', 1.85)), 'ADD')
    # A compact contact shadow under the damp petal and the glass foot.
    center = D.objects['Move   •   Tumbler'].matrix_world.translation
    relative = vec('SUBTRACT', p, center)
    d = N('VectorMath', {0: stretch(relative, (1, 1, 0))}, index=1, operation='LENGTH')
    halo = gate(add(d, mul(mark, 0.003)), 0.049, 0.032)
    foot = gate(add(d, mul(grain, 0.0025)), 0.034, 0.0325)
    ao = N('AmbientOcclusion', {'Distance': 0.016}, index='AO', samples=8)
    cover = combine(0.08, (0.86, ao), (-0.29, halo), (-0.38, foot))
    shade = mix(cover, rgb('141632'), shade)
    # Grazing skylight against the damp open pores.
    cold = gate(combine(0.051, (-3.68, x), (-2.0, y), (0.44, knots)), 0.18, 0.8)
    streak = combine(0.2, (0.38, mark), (0.45, grain), (0.16, knots))
    ridge = gate(streak, 0.644, 0.662)
    shade = mix(mul(cold, cover), shade, mix(mul(0.52, ridge), rgb('414473'), rgb('89a0b6')))
    # Thin broken reflections on the table follow individual streaks of water.
    patch = combine(0.0, (0.48, grain), (0.47, mark), (0.12, knots))
    sheen = mul(interval(d, 0.031, 0.034, 0.00054), gate(patch, 0.573, 0.602))
    shine = mul(sheen, mul(gate(streak, 0.63, 0.67), gate(y, 0.047, 0.021)))
    shade = mix(mul(0.212, shine), shade, rgb('d49167'))
    # The cut end in the bottom right is in the shade of the sill.
    shade = mix(gate(z, -0.043, -0.002), rgb('151936'), shade)
    pigment(rgb('ffc07a', 0.067), shade)


def interval(u, lo, hi, feather=0.009):
    return mul(gate(u, lo - feather, lo), gate(u, hi + feather, hi))


def cup(name):
    _, _, facing = geometry()
    center = D.objects['Move   •   Tumbler'].matrix_world.translation
    p = vec('SUBTRACT', coord(), center)
    x, y, z = sep(p)
    side = dot(p, (0.8196, 0.573, 0))
    across = mathn('DIVIDE', side, add(0.03045, mul(z, 0.046)))
    front = dot(p, (0.573, -0.8196, 0))
    v = mul(z, 1 / 0.131)
    if name.startswith('Spring'):
        # Blue-green wash just under the meniscus and a thin lip of sky.
        tint = wash(across, (0, '35567e'), (0.49, '6f9dac'), (0.94, 'f7cda2'))
        contour = gate(z, 0.06128, 0.06145)
        lip = gate(add(across, mul(-64, front)), -0.82, -0.57)
        reflect = gate(add(wave(across, 6, 0.54), wave(front, 65)), -0.3, 0.86)
        rim = mix(reflect, rgb('7399ae'), rgb('fff0c6', 1.66))
        rim = mix(mul(lip, gate(across, 0.43, 0.075)), rim, rgb('547594'))
        rim = mix(gate(across, 0.76, 0.26), rim, rgb('67b3cb'))
        tint = mix(contour, tint, rim)
        surface = N('BsdfGlass', {'IOR': 1.333, 'Roughness': 0.008, 'Color': (0.83, 0.978, 1.0, 1)})
        done(shader(add(0.16, mul(contour, 0.37)), surface, ink(tint)))
        return
    glass = N('BsdfGlass', {'IOR': 1.516, 'Roughness': 0.012, 'Color': (0.945, 0.994, 1.0, 1)})
    below = gate(z, 0.06135, 0.0607)
    foot = gate(z, 0.012, 0.008)
    # Reflections have unequal lengths and feathered brush ends.
    # Draw on the real glass, so the strokes follow the taper in perspective.
    ext = sep(N('Attribute', index='Vector', attribute_name='Cylindrical coordinates'))[2]
    screen = mul(gate(front, -0.001, 0.001), gate(ext, 0.35, 0.75))
    drift = add(across, add(mul(0.013, wave(v, 10)), mul(0.015, wave(v, 22))))
    paint = 0
    for pos, rad, lo, hi, level, tilt in [
        (-0.892, 0.012, 0.594, 0.961, 1.23, -0.033),
        (-0.864, 0.019, 0.624, 0.932, 0.74, -0.023),
        (-0.838, 0.007, 0.515, 0.77, 0.89, -0.01),
        (-0.821, 0.012, 0.336, 0.49, 0.72, 0.052),
        (-0.756, 0.032, 0.477, 0.867, 0.31, 0.038),
        (-0.734, 0.014, 0.849, 0.91, 0.98, 0.025),
        (-0.742, 0.016, 0.147, 0.235, 1.01, 0.054),
        (-0.695, 0.036, 0.172, 0.395, 0.55, 0.078),
        (-0.476, 0.015, 0.771, 0.864, 1.0, 0.06),
        (-0.454, 0.056, 0.547, 0.83, 0.32, 0.032),
        (-0.414, 0.022, 0.515, 0.61, 0.54, 0.006),
        (-0.394, 0.019, 0.483, 0.529, 0.98, 0.021),
        (-0.384, 0.012, 0.223, 0.29, 0.88, -0.064),
        (-0.383, 0.013, 0.115, 0.21, 0.36, -0.06),
        (0.523, 0.017, 0.624, 0.862, 0.44, -0.043),
        (0.719, 0.023, 0.829, 0.958, 0.38, -0.09),
        (0.784, 0.014, 0.386, 0.72, 0.72, -0.018),
        (0.826, 0.018, 0.134, 0.386, 0.77, -0.013),
        (0.887, 0.007, 0.16, 0.364, 0.84, -0.016),
        (0.92, 0.016, 0.473, 0.951, 0.61, 0.021),
    ]:
        a = mul(add(v, -lo), 1 / (hi - lo))
        local = combine(-pos, (tilt, v), (1.0, drift))
        shape = combine(0.0, (1 / rad, at(local)), (0.8, power(at(add(mul(a, 2.0), -1)), 6)))
        stroke = mul(level, gate(shape, 1.25, 0.65))
        paint = mathn('MAXIMUM', paint, stroke)
    paint = mul(screen, paint)
    lower = gate(facing, 0.47, 0.09)
    tint = mix(below, rgb('93b6dc'), wash(v, (0.0, '396884'), (0.29, '397c93'), (0.46, '529db4')))
    tint = mix(gate(across, 0.39, 0.86), tint, rgb('ffbb7b'))
    tint = mix(foot, tint, mix(gate(across, -0.85, 0.9), rgb('4a93b8'), rgb('d69777')))
    rim = add(gate(z, 0.13055, 0.13098), mul(0.36, gate(z, 0.12978, 0.13049)))
    breaks = combine(
        -0.25, (0.73, wave(across, 4.0, 1.0)), (1.0, wave(across, 9.0, 2.65)), (-24.0, front)
    )
    back = mul(gate(front, 0.0, -0.01), mul(gate(across, -0.12, -0.62), 0.66))
    ribbon = mul(rim, add(back, gate(breaks, 0.235, 0.77)))
    stripe = mul(interval(v, 0.029, 0.035, 0.004), gate(front, 0.009, 0.013))
    ribbon = add(mul(0.23, stripe), ribbon)
    light = add(mul(0.762, paint), mul(0.93, ribbon))
    rim = add(mul(0.334, lower), add(0.028, mul(0.11, below)))
    shine = mix(gate(light, 0.02, 0.56), tint, rgb('fffce6', 1.64))
    shine = mix(ribbon, shine, rgb('fffcd8', 1.99))
    mixval = mathn('MINIMUM', add(rim, light), 1.0)
    done(shader(mixval, glass, ink(shine)))


def drops(name):
    normal, _, facing = geometry()
    coarse = name.startswith('Rain')
    index = dot(normal, (-0.519, -0.513, 0.684))
    flash = gate(index, 0.697, 0.749)
    glint = gate(dot(normal, (0.41, -0.14, -0.88)), 0.72, 0.84)
    outline = gate(facing, 0.42, 0.32)
    base = wash(index, (0.0, '3d6790'), (0.27, '75bcde'), (0.57, 'c8f2ff'), hard=True)
    tint = mix(glint, base, rgb('fafff9', 1.48))
    tint = mix(flash, tint, rgb('fffbda', 2.05))
    water = N('BsdfGlass', {'IOR': 1.333, 'Roughness': 0.022, 'Color': (0.938, 0.985, 1.0, 1)})
    strength = combine(0.033, (0.21, outline), (0.64 if coarse else 0.93, flash), (0.62, glint))
    done(shadows(shader(strength, water, ink(tint))))


def distant(name):
    colors = {
        'Grey stucco': '5784a7',
        'Zinc': '344e81',
        'Masonry stack': '54668e',
        'Terracotta pots': '936482',
        'Roof edge': '74b8cd',
        'Wet standing': '5883af',
        'Iron balconies': '283c67',
        'Undersides': '283961',
        'Courtyard dormer': '283962',
        'Unlit apartments': '223761',
        'Painted window': '2d486c',
        'Damp limestone': '7390ac',
        'Someone is home': 'ffb558',
        'Behind a blind': 'dc8a60',
        'Lace at dusk': '698bb6',
        'Pale window': '91b3c5',
        'Dark bark': '203455',
    }
    for tag, tone in colors.items():
        if name.startswith(tag):
            select(D.materials[name])
            variation = combine(
                0.63, (0.32, noise(2.2, 3)), (0.25, N('ObjectInfo', index='Random'))
            )
            emit(rgb(tone), variation)
            return True
    if name.startswith('Linden in the rain'):
        select(D.materials[name])
        tone = ['17405a', '276468', '236071', '40887d', '498b7c', '80b98b', 'a6c882'][int(name[-1])]
        emit(rgb(tone))
        return True
    return False


def strokes():
    """Tapered strokes follow the sculpted rims in three dimensions."""
    lines = D.collections.new('09    |    Ink and light')
    S.collection.children.link(lines)
    camera = S.camera
    view = camera.matrix_world.to_quaternion()
    right, up = view @ V((1, 0, 0)), view @ V((0, 1, 0))
    forward = view @ V((0, 0, -1))

    def drawn(name, shape, color, energy):
        ob = D.objects.new(name, shape)
        lines.objects.link(ob)
        m = material(name)
        m.cycles.emission_sampling = 'NONE'
        emit(rgb(color), energy)
        shape.materials.append(m)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
        arrange(m.node_tree)
        return ob

    def pen(name, col, power, width):
        curve = D.curves.new(name, 'CURVE')
        curve.dimensions = '3D'
        curve.bevel_depth = width
        curve.bevel_resolution = 1
        drawn(name, curve, col, power)

        def trace(points, weight):
            spline = curve.splines.new('POLY')
            spline.points.add(len(points) - 1)
            for j, (q, p) in enumerate(zip(spline.points, points)):
                q.co = (*p, 1)
                u = j / (len(points) - 1)
                q.radius = (
                    weight * (0.17 + 0.83 * sin(pi * u) ** 0.49) * (0.83 + 0.17 * cos(18 * u))
                )

        return trace

    vermilion = pen('Cinnabar   /   scallops', 'a63034', 1.0, 0.000159)
    gold = pen('Light   /   scallops', 'ffdc69', 1.48, 0.000154)
    honey = pen('Pollen yellow   /   folds', 'ffb62b', 1.17, 0.000118)
    rng = random.Random(2262)
    for ob in list(S.objects):
        if not ob.name.startswith(('Ray    ', 'Uncurling   ', 'Fallen   12')):
            continue
        n = ob['Skin samples']
        width = ob.data.polygons[0].vertices[1]
        length = n // width
        v = ob.data.vertices

        def pt(t, d):
            row = min(length - 2, int(t * (length - 1)))
            k = t * (length - 1) - row
            i = row * width + round(d * (width - 1))
            a = ob.matrix_world @ v[i].co.lerp(v[i + width].co, k)
            b = ob.matrix_world @ v[n + i].co.lerp(v[n + i + width].co, k)
            return max((a, b), key=lambda r: -r.dot(forward)) - forward * 0.000064

        young = ob.name.startswith('Uncurling')
        w = 0.64 if young else 1.0
        for edge in (0, 1):
            pts = [pt(j / (length - 1), edge) for j in range(4, length)]
            vermilion(pts, 0.83 * w)
        outline = [pt(1, j / (width - 1)) for j in range(width)]
        gold(outline, (0.58 if ob.name.startswith('Fallen') else 0.88) * w)
        for j in range(5):
            t0 = rng.uniform(0.17, 0.52)
            t1 = t0 + rng.uniform(0.08, 0.411)
            s0 = (0.47 + j) / 5 + rng.uniform(-0.048, 0.049)
            path = [pt(t0 + (t1 - t0) * k / 21, s0) for k in range(22)]
            (vermilion if t0 < 0.34 else honey)(path, rng.uniform(0.32, 0.82) * w)

    # A few steep reflections and suspended grains caught by the last sun.
    vertices, faces = [], []

    def polygon(pts):
        faces.append(list(range(len(vertices), len(vertices) + len(pts))))
        vertices.extend(pts)

    def glint(p, r, angle):
        a = right * cos(angle) + up * sin(angle)
        b = up * cos(angle) - right * sin(angle)
        for length, width in ((a, b), (b, -a)):
            polygon([p + length * r, p + width * r * 0.052, p - length * r, p - width * r * 0.052])
        polygon(
            [p + r * 0.123 * (a * cos(k * tau / 12) + b * sin(k * tau / 12)) for k in range(12)]
        )

    rain = D.objects['Still hanging   •   last rain'].matrix_world.translation
    glint(rain - forward * 0.0014 - up * 0.00038, 0.00314, 0.21)
    glass = D.objects['Move   •   Tumbler'].matrix_world.translation
    glint(glass + V((-0.025, 0.0255, 0.13111)) - forward * 0.001, 0.00284, 0.21)
    shape = D.meshes.new('Specular accents')
    shape.from_pydata(vertices, [], faces)
    drawn('Pin lights', shape, 'ffefb9', 5.4)
    vertices, faces = [], []
    for _ in range(24):
        p = V((rng.uniform(-0.084, 0.079), rng.uniform(-0.06, 0.05), rng.uniform(0.1, 0.296)))
        if p.z + 0.75 * p.x > 0.329:
            continue
        r = rng.uniform(0.000072, 0.00031)
        polygon([p + r * (right * cos(k * tau / 8) + up * sin(k * tau / 8)) for k in range(8)])
    shape = D.meshes.new('Sunlit lint')
    shape.from_pydata(vertices, [], faces)
    drawn('Twilight  /  dust', shape, 'ffdf9e', 1.33)
    bpy.context.view_layer.update()


def apply(proof=False):
    if S.get('Look') == 'Anime':
        return
    assert S.camera.name == 'After rain' and len(D.cameras) == 1
    S.camera.data.dof.aperture_fstop = 30
    S.view_settings.view_transform = 'Standard'
    S.view_settings.look = 'None'
    S.view_settings.exposure = 0.0
    S.cycles.samples = 112
    S.cycles.adaptive_threshold = 0.013
    S.cycles.diffuse_bounces = 0
    S.cycles.sample_clamp_indirect = 6
    sun = D.objects['Sunbreak'].data
    sun.energy = 7.05
    sun.color = (1.0, 0.51, 0.194)
    sun.angle = 0.011
    for l in D.lights:
        if l.type == 'AREA':
            l.energy *= 0.25
    for m in list(D.materials):
        name = m.name
        if name.startswith(('New rays', 'Sulphur cosmos', 'Tangerine')):
            select(m)
            petals(name.startswith('New'), name.startswith('Tangerine'))
        elif name.startswith(('Disc', 'Pollen')):
            select(m)
            pollen(name)
        elif name.startswith(('Pinna', 'Sepals', 'Growing point', 'Stem', 'Folded guard', 'Veil')):
            select(m)
            greenery(name)
        elif name.startswith(('Limewash', 'Old lime')):
            select(m)
            plaster(name.startswith('Old lime'))
        elif name.startswith('After the rain'):
            select(m)
            sky()
        elif name.startswith(('Old sill', 'End grain')):
            select(m)
            wood()
        elif name.startswith(
            (
                'Rolled enamel',
                'Rubbed enamel',
                'Oxidised',
                'Glaziers',
                'Folded steel',
                'Lifting',
                'Old brass',
                'Bronze',
                'Iron oxide',
            )
        ):
            select(m)
            joinery(name)
        elif name.startswith(('Pressed glass', 'Spring water')):
            select(m)
            cup(name)
        elif name.startswith(('Rain    /', 'Stormwater')):
            select(m)
            drops(name)
        elif distant(name):
            pass
        elif name.startswith('Old drawn'):
            select(m)
            # Broad reflected sky on the two real, slightly warped panes.
            glass = N(
                'BsdfGlass', {'Color': (0.963, 0.984, 1, 1), 'IOR': 1.515, 'Roughness': 0.012}
            )
            x, y, z = sep(N('Attribute', index='Vector', attribute_name='Sheet position'))
            q = combine(-0.053, (1.0, z), (-1.25, y))
            strip = add(
                mul(0.041, interval(q, 0.107, 0.182, 0.016)),
                mul(0.022, interval(q, 0.091, 0.1, 0.002)),
            )
            done(shadows(shader(strip, glass, ink(rgb('a9c3ff')))))
        else:
            continue
        arrange(m.node_tree)
    strokes()
    comp = S.compositor_effects[0].node_group.nodes
    # Work in scene linear. The filter follows the edges of the ink.
    global nodes
    nodes = comp
    result = comp['Exposure'].inputs['Image'].links[0].from_socket
    brush = comp.new('CompositorNodeKuwahara')
    brush.label = 'Background paint'
    for key, val in [
        ('Image', result),
        ('Type', 'Anisotropic'),
        ('Size', 1.85 if proof else 5.8),
        ('Sharpness', 1.23),
        ('Eccentricity', 1.13),
    ]:
        put(brush, key, val)
    washed = mix(0.79, result, brush.outputs[0])
    blur = comp.new('CompositorNodeBlur')
    put(blur, 0, washed)
    r = 2.1 if proof else 6.3
    put(blur, 'Size', (r, r))
    edge = mix(1.0, blur.outputs[0], washed, 'SUBTRACT')
    line = gate(dot(edge, (0.255, 0.62, 0.125)), 0.019, 0.166)
    painted = mix(mul(line, 0.72), washed, rgb('291b44'))
    # A narrow atmospheric wash across the incoming light. Use normalized
    # frame coordinates so brush placement is stable at proof and print sizes.
    uv = comp['Image Coordinates'].outputs[1]
    x, y, _ = sep(uv)
    lean = add(y, mul(0.323, x))
    shaft = gate(at(add(lean, -0.921)), 0.196, 0.015)
    streak = interval(lean, 0.923, 0.94, 0.019)
    # Fall off before reaching the wall. A second warm wash bounces off the cup.
    height = combine(0.0, (0.081, shaft), (0.022, streak))
    radiance = mul(height, gate(x, 0.791, 0.17))
    painted = mix(radiance, painted, rgb('ffd28d'), 'ADD')
    distance = dot(vec('SUBTRACT', uv, (0.656, 0.368, 0)), vec('SUBTRACT', uv, (0.656, 0.368, 0)))
    bounce = mul(0.032, power(gate(distance, 0.088, 0.002), 2.5))
    painted = mix(bounce, painted, rgb('ff8f44'), 'ADD')
    put(comp['Exposure'], 'Image', painted)
    arrange(comp.id_data)
    comp['Math.001'].inputs[0].default_value = -0.195
    comp['Lens Distortion'].inputs['Dispersion'].default_value = 0.0
    comp['Glare'].inputs['Threshold'].default_value = 0.82
    comp['Glare'].inputs['Strength'].default_value = 0.247
    comp['Math.003'].inputs[0].default_value = 0.075
    comp['Math.004'].inputs[0].default_value = 0.9625
    S.render.filepath = '//Bloom Again - Anime Render.png'
    S['Look'] = 'Anime'


if __name__ == '__main__':
    apply()
