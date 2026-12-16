"""Layered watercolor for the single After rain camera.

Cycles supplies the drawing and antialiased material masks. All brush marks
are surface colour or changes in pigment density at fixed image coordinates.
Render with studio/render.py --watercolor to keep the .blend unchanged.
"""

from pathlib import Path

import bpy

D = bpy.data
S = bpy.context.scene
studio = Path(__file__).resolve().parent
exec(compile((studio / 'scene/nodes.py').read_text(), 'nodes.py', 'exec'))


def rgb(code, gain=1):
    def linear(b):
        v = int(b, 16) / 255
        return gain * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)

    return tuple(linear(code[i : i + 2]) for i in (0, 2, 4)) + (1.0,)


def wash(a, *stops):
    return ramp(a, *((u, rgb(col)) for u, col in stops), method='LINEAR')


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


def value(c):
    return dot(c, (0.231, 0.679, 0.09))


def source(n, name):
    input = n.inputs[name]
    if input.is_linked:
        return input.links[0].from_socket
    return input.default_value


def stain(bsdf, pigment, amount):
    color = source(bsdf, 'Base Color')
    put(bsdf, 'Base Color', mix(amount, color, pigment))


def flower(bsdf, young):
    u, v, _ = sep(uvcoord())
    normal = coord('Normal')
    sun = dot(normal, (-0.63, -0.42, 0.65))
    seed = N('ObjectInfo', index='Random')
    # The long marks begin as one body of colour at the throat. Carry the
    # reds up the folded valleys, fading to a narrow tip along each ray.
    local = N('CombineXYZ', {0: u, 1: v, 2: mul(13.7, seed)})
    strands = noise(1, 2.7, 0.53, 0.08, stretch(local, (1.65, 19.0, 1.0)))
    tone = combine(-0.143, (0.608, u), (0.233, sun), (0.235, strands), (0.105, seed))
    if young:
        tone = add(tone, 0.094)
    pigment = wash(
        tone,
        (0.0, '592329'),
        (0.19, '932d21'),
        (0.392, 'c84c29'),
        (0.615, 'f48245'),
        (0.836, 'ffbc72'),
        (0.986, 'ffe1a6'),
    )
    sweep = combine(0, (1.0, v), (0.021, wave(u, 3.4, mul(seed, 5.7))))
    trace = noise(
        1.0,
        2.2,
        0.48,
        0.035,
        N('CombineXYZ', {0: mul(u, 1.69), 1: mul(sweep, 52.0), 2: mul(seed, 21.0)}),
    )
    crease = mul(gate(strands, 0.47, 0.282), gate(u, 0.92, 0.32))
    shade = mul(crease, gate(trace, 0.65, 0.316))
    pigment = mix(mul(0.674, shade), pigment, rgb('772223'))
    dry = mul(gate(trace, 0.564, 0.708), mul(gate(u, 0.244, 0.83), gate(strands, 0.417, 0.594)))
    pigment = mix(mul(0.48, dry), pigment, rgb('ffdfac'))

    # In the turns of the petal the brush splits. Use its curved centre
    # and a tapered footprint for both a cool red and a light, dry stroke.
    def stroke(start, end, offset, bend, radius):
        length = mul(add(u, -start), 1 / (end - start))
        t = mul(length, add(0.93, mul(0.347, seed)))
        lean = mul(t, add(1.0, mul(-1.0, t)))
        center = combine(offset, (bend, lean), (0.042, seed), (0.019, wave(t, 4.8, seed)))
        width = mul(radius, gate(lean, 0.0, 0.24))
        inside = add(width, mul(-1.0, at(add(v, mul(-1.0, center)))))
        return mul(gate(lean, 0.0, 0.044), gate(inside, -0.004, 0.0068))

    shadow = add(stroke(0.16, 0.89, 0.237, 0.155, 0.024), stroke(0.196, 0.725, 0.656, -0.13, 0.041))
    amber = add(
        stroke(0.49, 0.985, 0.433, -0.112, 0.015), stroke(0.423, 0.869, 0.757, 0.126, 0.008)
    )
    split = noise(1.0, 2.52, 0.58, 0.13, stretch(local, (8.0, 105.0, 1.0)))
    pigment = mix(mul(shadow, gate(split, 0.315, 0.842)), pigment, rgb('8f251c'))
    facing = gate(sun, -0.39, 0.76)
    skim = mul(amber, mul(add(0.052, mul(0.428, facing)), gate(split, 0.34, 0.75)))
    pigment = mix(skim, pigment, rgb('ffe2a6'))
    # The last load of colour sits just inside the unpainted rim.
    allowance = mathn('MAXIMUM', u, mul(2.0, at(add(v, -0.5))))
    line = mul(gate(allowance, 0.967, 0.993), gate(sun, 0.707, 0.043))
    pigment = mix(mul(line, 0.54), pigment, cmul(pigment, rgb('a14f35')))
    stain(bsdf, pigment, 0.792)
    border = gate(add(u, mul(0.018, strands)), 0.972, 1.007)
    edge = gate(at(add(v, -0.5)), 0.486, 0.501)
    glow = combine(0.039, (0.096, tone), (0.157, border), (0.08, edge), (0.174, dry))
    put(bsdf, 'Emission Color', pigment)
    put(bsdf, 'Emission Strength', glow)


def wall(bsdf):
    p = coord()
    q = noise(14, 4, 0.574, 0.21, stretch(p, (1.35, 1.0, 0.94)))
    plaster = wash(
        q,
        (0.17, '553736'),
        (0.35, '956955'),
        (0.485, 'cba484'),
        (0.58, 'c1baad'),
        (0.73, '768697'),
        (0.88, '586461'),
    )
    stain(bsdf, plaster, 0.32)
    put(bsdf, 'Specular IOR Level', 0.095)
    put(bsdf, 'Emission Strength', 3.58)
    for n in nodes:
        if n.type == 'BUMP' and not n.inputs['Strength'].is_linked:
            n.inputs['Strength'].default_value *= 0.46


def glass(m):
    # A few discontinuous, almost unpainted strokes travel along the facets.
    # Retain the original refraction behind the glints, especially below water.
    center = D.objects['Move   •   Tumbler'].matrix_world.translation
    p = vec('SUBTRACT', coord(), center)
    z = sep(p)[2]
    v = mul(z, 1 / 0.131)
    across = mathn('DIVIDE', dot(p, (0.8196, 0.573, 0)), add(0.03045, mul(z, 0.046)))
    front = dot(p, (0.573, -0.8196, 0))
    ext = sep(N('Attribute', index='Vector', attribute_name='Cylindrical coordinates'))[2]
    screen = mul(gate(front, -0.001, 0.001), gate(ext, 0.35, 0.75))
    streak = noise(24, 2.5, 0.46, 0.12, stretch(p, (7.0, 7.0, 0.86)))
    stripe = combine(-0.005, (1.0, across), (0.01, streak), (0.005, wave(v, 8)))
    paint = 0.0
    for pos, width, lo, hi, level in [
        (-0.893, 0.012, 0.608, 0.96, 1.22),
        (-0.855, 0.024, 0.704, 0.865, 0.39),
        (-0.763, 0.025, 0.38, 0.665, 0.28),
        (-0.756, 0.016, 0.147, 0.235, 0.64),
        (-0.571, 0.059, 0.48, 0.827, 0.23),
        (-0.465, 0.017, 0.779, 0.864, 0.92),
        (-0.413, 0.017, 0.598, 0.768, 0.32),
        (-0.373, 0.011, 0.112, 0.387, 0.67),
        (0.693, 0.024, 0.734, 0.895, 0.31),
        (0.766, 0.018, 0.341, 0.734, 0.32),
        (0.849, 0.009, 0.134, 0.286, 0.49),
    ]:
        k = add(mul(2 / (hi - lo), add(v, -lo)), -1)
        shape = add(mul(1 / width, at(add(stripe, -pos))), power(at(k), 2.34))
        paint = mathn('MAXIMUM', paint, mul(level, gate(shape, 1.43, 0.25)))
    glint = mul(screen, mul(paint, gate(streak, 0.246, 0.615)))
    lip = mul(gate(z, 0.13067, 0.131), gate(across, 0.3, -0.83))
    light = combine(0.0, (2.71, glint), (1.32, lip))
    out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    shine = N('Emission', {0: rgb('fff9e7'), 1: light})
    put(out, 0, N('AddShader', {0: source(out, 0), 1: shine}))
    m.cycles.emission_sampling = 'NONE'


def oak(bs):
    q = noise(46, 4, 0.63, 0.55, stretch(coord(), (4.0, 0.39, 1.4)))
    stain(
        bs,
        wash(q, (0.19, '241d19'), (0.48, '844725'), (0.66, 'b8804d'), (0.79, 'e2ba82')),
        0.31,
    )
    # A damp board reflects a little sky through the open casement.
    # Short gaps in the sheen coincide with the worn ridges in the grain.
    x, y, z = sep(coord())
    across = combine(0.145, (1.0, x), (0.824, y), (0.019, add(q, -0.5)))
    face = mul(gate(x, -0.12, -0.086), gate(z, -0.00154, -0.00032))
    lit = mul(face, gate(at(across), 0.077, 0.012))
    score = noise(152.0, 3, 0.53, 0.07, stretch(coord(), (5.68, 0.21, 1.0)))
    skip = mul(gate(score, 0.46, 0.688), gate(q, 0.428, 0.624))
    glint = gate(at(across), 0.026, 0.006)
    grain = combine(0.05, (0.43, skip), (0.144, q), (1.2, mul(glint, skip)))
    wet = mul(lit, grain)
    ed = source(bs, 'Emission Color')
    put(bs, 'Emission Color', mix(mul(wet, 0.195), ed, rgb('ffede3'), 'ADD'))
    put(bs, 'Emission Strength', 3.89)


def foliage(bs):
    leaf = noise(149, 4, 0.61, 0.17)
    speck = noise(566, 3.2, 0.61, 0.14)
    slant = dot(coord('Normal'), (-0.71, -0.41, 0.57))
    margin = N('Attribute', index='Fac', attribute_name='Mesophyll')
    plane = combine(-0.143, (0.882, leaf), (0.319, slant), (0.235, speck))
    sap = wash(
        plane,
        (0.15, '192528'),
        (0.307, '345150'),
        (0.485, '666a41'),
        (0.678, 'b79a58'),
        (0.84, 'f8dda1'),
    )
    stain(bs, sap, 0.396)
    turn = mul(gate(margin, 0.176, 0.052), gate(slant, -0.205, 0.62))
    put(bs, 'Emission Color', mix(mul(0.43, turn), sap, rgb('eadcac')))
    put(bs, 'Emission Strength', combine(0.066, (0.152, leaf), (0.177, turn)))


def enamel(bs):
    p = stretch(coord(), (1.91, 1.75, 0.147))
    sweep = noise(94, 4, 0.61, 0.27, p)
    lifted = wash(
        sweep,
        (0.19, '302f30'),
        (0.36, '514837'),
        (0.45, '57473a'),
        (0.61, '92785a'),
        (0.655, '7a5036'),
        (0.78, 'c8b292'),
    )
    stain(bs, lifted, 0.366)
    put(bs, 'Emission Color', lifted)
    put(bs, 'Emission Strength', 0.051)


RESERVES = 'Watercolor masks'


def pigments():
    global nodes
    # Each RGB channel stores the subpixel coverage of one type of surface.
    plant = (1.0, 0.0, 0.0, 1.0)
    clear = (0.0, 1.0, 0.0, 1.0)
    porous = (0.0, 0.0, 1.0, 1.0)
    layer = S.view_layers[0]
    aov = layer.aovs.add()
    aov.name = RESERVES
    aov.type = 'COLOR'

    for m in list(D.materials):
        nodes = m.node_tree.nodes
        bs = nodes.get('Principled BSDF')
        n = m.name
        protect = None
        if n.startswith(('New rays', 'Sulphur cosmos')):
            protect = plant
            flower(bs, n.startswith('New'))
        elif n.startswith(('Disc', 'Pollen')):
            protect = plant
            if bs:
                put(bs, 'Emission Color', rgb('f7ba56'))
                put(
                    bs,
                    'Emission Strength',
                    0.207 if ('tips' in n or n.startswith('Pollen')) else 0.004,
                )
        elif n.startswith('Pinnae'):
            protect = plant
            foliage(bs)
        elif n.startswith('Pinnate'):
            protect = plant
            # A pale thread on the sculpted ridges, disappearing in the fold.
            fade = gate(noise(124.0, 3, 0.49, 0.12), 0.319, 0.66)
            stain(bs, mix(fade, rgb('474d35'), rgb('c0b17b')), 0.59)
            put(bs, 'Emission Color', mix(fade, rgb('767349'), rgb('eac885')))
            put(bs, 'Emission Strength', add(0.027, mul(0.088, fade)))
        elif n.startswith(('Stem', 'Growing point', 'Folded guard', 'Veil')):
            protect = plant
            stain(bs, rgb('797545'), 0.34)
        elif n.startswith('Limewash'):
            protect = porous
            wall(bs)
        elif n.startswith('Old sill'):
            protect = porous
            oak(bs)
        elif n.startswith('Spring water'):
            protect = clear
            out = next(k for k in nodes if k.type == 'OUTPUT_MATERIAL')
            z = sep(coord())[2]
            highlight = gate(z, 0.06134, 0.06161)
            stipple = gate(noise(152.0, 3, 0.63, 0.09), 0.324, 0.648)
            light = combine(0.025, (0.189, mul(highlight, stipple)))
            add_light = N('Emission', {0: rgb('c9e2e9'), 1: light})
            put(out, 0, N('AddShader', {0: source(out, 0), 1: add_light}))
            m.cycles.emission_sampling = 'NONE'
        elif n.startswith('Pressed glass'):
            protect = clear
            glass(m)
        elif n.startswith(
            ('Rolled enamel', 'Rubbed enamel', 'Oxidised', 'Glaziers', 'Folded steel')
        ):
            enamel(bs)
        elif n.startswith('After the rain'):
            em = next(q for q in nodes if q.type == 'EMISSION')
            z = sep(coord())[2]
            veil = noise(0.72, 5, 0.626, 0.15, stretch(coord(), (0.84, 0.3, 1.65)))
            high = combine(-0.356, (0.216, z), (0.68, veil))
            sky = wash(
                high,
                (0, 'ffebc6'),
                (0.23, 'f5e9d4'),
                (0.49, 'bfd2d9'),
                (0.768, '87a3b8'),
                (1, '658598'),
            )
            put(em, 'Color', mix(0.87, source(em, 'Color'), sky))
            put(em, 'Strength', 1.97)
        elif n.startswith(
            (
                'Zinc',
                'Linden in',
                'Grey stucco',
                'Damp limestone',
                'Painted window',
                'Lace at dusk',
                'Undersides',
                'Terracotta',
                'Masonry stack',
                'Courtyard dormer',
                'Behind a blind',
                'Unlit apartments',
                'Iron balconies',
            )
        ):
            em = next(q for q in nodes if q.type == 'EMISSION')
            put(em, 'Color', mix(0.146, source(em, 'Color'), rgb('a3a9b0')))
            put(em, 'Strength', 1.39)
        else:
            continue
        if protect:
            matte = node('OutputAOV', aov_name=RESERVES)
            put(matte, 'Color', protect)
        arrange(m.node_tree)


def composite(type_, label, inputs, idx=0):
    n = nodes.new('CompositorNode' + type_)
    n.label = label
    for key, val in inputs.items():
        put(n, key, val)
    return n.outputs[idx]


def blur(a, r, label):
    return composite('Blur', label, {0: a, 'Size': (r, r), 'Type': 'Gaussian'})


def paper(scale):
    global nodes
    tree = S.compositor_effects[0].node_group
    nodes = tree.nodes
    nodes.clear()
    raw = composite('RLayers', 'Cycles · sunlight and transmitted light', {})
    raw.node.scene = S
    plant, glass_mask, porous = sep(raw.node.outputs[RESERVES])
    uv = composite('ImageCoordinates', 'Sheet', {0: raw}, 1)
    x, height, _ = sep(uv)
    fibre = noise(1820.0, 2, 0.57, 0.07, stretch(uv, (0.89, 1.18, 1)))
    dry = noise(442.0, 3, 0.574, 0.18, stretch(uv, (1.41, 0.75, 1)))
    sediment = noise(36.0, 5, 0.58, 0.21, stretch(uv, (1.19, 0.84, 1)))
    base = noise(6.4, 4, 0.53, 0.15, stretch(uv, (1.22, 0.81, 1)))
    glow = composite(
        'Glare',
        'Window light',
        {
            0: raw,
            'Type': 'Bloom',
            'Quality': 'High',
            'Strength': 0.071,
            'Size': 0.655,
            'Threshold': 1.19,
            'Smoothness': 0.43,
            'Tint': rgb('fff0d6'),
        },
    )
    light = vec('DIVIDE', glow, vec('ADD', glow, (0.412, 0.441, 0.449)))
    light = N('CombineXYZ', {i: mul(1.348, power(v, 1.425)) for i, v in enumerate(sep(light))})

    # Keep the drawing registered. Soften close tones within a plane.
    # Preserve highlights, chromatic boundaries, and the curved rim.
    body = blur(light, 2.16 * scale, 'Body colour')
    gap = N('VectorMath', {0: body, 1: light}, index=1, operation='DISTANCE')
    glaze = mul(
        gate(gap, 0.161, 0.028), combine(0.34, (-0.15, plant), (-0.219, glass_mask), (0.12, porous))
    )
    c = mix(glaze, light, body)
    y = value(c)
    # Terre verte, sienna and violet-grey form the half tones. Retain the
    # transmitted light in the rays, and the blue of the rain at the left.
    umber = wash(
        y,
        (0, '191217'),
        (0.034, '392429'),
        (0.108, '714c39'),
        (0.237, 'a87953'),
        (0.427, 'd29a72'),
        (0.681, 'f1c8a5'),
        (0.873, 'fff1df'),
        (1, 'fffef6'),
    )
    slate = wash(
        y,
        (0, '17131e'),
        (0.032, '2b262e'),
        (0.105, '544f60'),
        (0.196, '787684'),
        (0.37, 'aba5a4'),
        (0.58, 'e3d4c9'),
        (0.81, 'f7e4e1'),
        (1, 'fffdf4'),
    )
    window = mul(gate(x, 0.32, 0.196), gate(height, 0.123, 0.4))
    cool = gate(
        combine(-0.016, (0.584, window), (0.916, gate(y, 0.55, 0.158)), (0.487, base)), 0.27, 1.368
    )
    layers = mix(cool, umber, slate)
    c = mix(combine(0.386, (-0.186, plant), (-0.062, glass_mask), (0.153, porous)), c, layers)
    # Leave some warm underpainting showing through the reflection.
    oak = mul(porous, gate(height, 0.253, 0.204))
    c = mix(mul(oak, 0.352), c, umber)
    c = mix(mul(0.301, window), c, cmul(c, rgb('b6e2ff')))
    # A second passage of cooler paint where the wood faces the sky.
    reflected = gate(add(height, mul(x, 0.18)), 0.231, 0.06)
    c = mix(mul(0.417, reflected), c, cmul(c, rgb('667990')))

    soft = blur(c, 8.4 * scale, 'Soften the wet passage')
    # Feather only low-contrast transitions in plaster and wash.
    softedge = gate(at(value(vec('SUBTRACT', soft, c))), 0.108, 0.011)
    pick_up = mul(mul(porous, softedge), gate(sediment, 0.39, 0.624))
    c = mix(mul(0.44, pick_up), c, soft)
    # The paper remains fixed. Pigment accumulates where the wash dries on
    # the dark side of a form, and in the low spots of the sheet.
    local = blur(c, 2.85 * scale, 'Dark side of the brush')
    pool = gate(value(vec('SUBTRACT', local, c)), 0.005, 0.096)
    deposit = mul(pool, combine(0.196, (0.176, plant), (-0.076, glass_mask)))
    c = mix(deposit, c, cmul(c, rgb('562b1a')))
    # Let pigment collect inside a dark contour without moving its edge.
    line = add(plant, glass_mask)
    inside = mul(line, gate(blur(line, 1.96 * scale, 'Inset wet edge'), 0.971, 0.52))
    damp = mul(mul(inside, gate(y, 0.487, 0.11)), gate(sediment, 0.336, 0.592))
    c = mix(mul(0.426, damp), c, cmul(c, rgb('361727')))
    mid = mul(gate(y, 0.018, 0.198), gate(y, 0.914, 0.452))
    mottling = combine(-0.5, (0.31, base), (0.51, sediment), (0.18, dry))
    edge = gate(mottling, -0.048, -0.143)
    c = mix(mul(mul(mid, edge), 0.169), c, cmul(c, rgb('794826')))
    c = mix(mul(mul(mid, gate(mottling, 0.042, 0.166)), 0.061), c, rgb('ecd0a0'))
    # Scumble over dry pigment, keeping the concentrated lights clear.
    grain = combine(-0.5, (0.52, fibre), (0.27, dry), (0.21, sediment))
    density = add(1.0, mul(mul(gate(y, 0.94, 0.47), grain), 0.521))
    c = cmul(c, density)
    lift = gate(grain, 0.087, 0.214)
    c = mix(mul(mul(lift, gate(y, 0.03, 0.296)), 0.042), c, rgb('fff5db'))
    # Pick up a second, very thin layer with the tip of a damp brush.
    small = blur(c, 0.96 * scale, 'Dry accents')
    fine = gate(value(vec('SUBTRACT', c, small)), 0.009, 0.072)
    broken = mul(fine, gate(dry, 0.381, 0.612))
    c = mix(mul(broken, combine(0.087, (0.073, plant), (0.078, glass_mask))), c, rgb('fff9e9'))
    paper_white = gate(value(light), 0.586, 1.043)
    c = mix(mul(0.522, paper_white), c, rgb('fffefa'))
    c = cmul(c, rgb('fffdf9'))
    out = nodes.new('NodeGroupOutput')
    put(out, 0, c)
    arrange(tree)


def apply(proof=False):
    if S.get('Look') == 'Watercolor':
        return
    assert S.camera.name == 'After rain' and len(D.cameras) == 1
    S.camera.data.dof.aperture_fstop = 25.0
    S.view_settings.view_transform = 'Standard'
    S.view_settings.look = 'None'
    S.view_settings.exposure = 0.017
    S.render.use_stamp_filename = False
    S.cycles.samples = 145
    S.cycles.adaptive_threshold = 0.012
    sun = D.objects['Sunbreak'].data
    sun.energy = 16.5
    sun.color = (1.0, 0.644, 0.413)
    sun.angle = 0.0185
    for lamp in D.lights:
        if lamp.type == 'AREA':
            lamp.energy *= 1.06
            if lamp.name.startswith('Window glint'):
                lamp.shape = 'ELLIPSE'
                lamp.energy *= 0.64
            if lamp.name in ('Rain clouds', 'Bounce   ·   room', 'Light scattered by wet stone'):
                lamp.color = (0.57, 0.72, 1.0)
            if lamp.name == 'Rain clouds':
                lamp.energy *= 1.64
    pigments()
    scale = 0.32 if proof else S.render.resolution_percentage / 100.0
    paper(S.render.resolution_x * scale / 1146.88)
    S.render.filepath = '//Bloom Again - Watercolor Render.png'
    S['Look'] = 'Watercolor'


if __name__ == '__main__':
    apply()
