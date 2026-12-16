"""After the storm. Transparent watercolour for the single After rain camera.

The light is traced on the original scene. Colour follows the forms, then
the Blender compositor builds coarse washes and fine marks on a common sheet.
The studio/render.py --watercolor entry point keeps all changes in memory.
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
    fold = wave(v, 39.3, combine(0, (2.1, u), (2.44, seed)))
    wrinkles = noise(1, 3, 0.59, 0.27, stretch(uvcoord(), (2.3, 24.0, 1.0)))
    tone = combine(-0.122, (0.562, u), (0.192, sun), (0.19, wrinkles), (0.056, fold), (0.134, seed))
    if young:
        tone = add(tone, 0.117)
    pigment = wash(
        tone,
        (0.0, '581920'),
        (0.198, '9d2514'),
        (0.382, 'e45018'),
        (0.642, 'ff912d'),
        (0.81, 'ffab50'),
        (0.98, 'ffe0a1'),
    )
    # The tip of the loaded brush divides along the lobes, then runs dry.
    fibre = noise(1.0, 3, 0.58, 0.15, stretch(uvcoord(), (5.8, 149.0, 1.0)))
    ridge = gate(add(fold, mul(0.56, fibre)), 1.068, 1.31)
    dry = mul(ridge, mul(gate(wrinkles, 0.33, 0.645), gate(u, 0.193, 0.829)))
    pigment = mix(mul(0.61, dry), pigment, rgb('ffdf8f'))
    stain(bsdf, pigment, 0.697)
    border = gate(add(u, mul(0.053, wrinkles)), 0.955, 1.04)
    edge = gate(at(add(v, -0.5)), 0.444, 0.502)
    glow = combine(0.077, (0.13, tone), (0.486, border), (0.104, edge))
    put(bsdf, 'Emission Color', pigment)
    put(bsdf, 'Emission Strength', add(glow, mul(dry, 0.28)))


def wall(bsdf):
    p = coord()
    q = noise(22, 4, 0.62, 0.26, stretch(p, (1.58, 1.0, 0.83)))
    plaster = wash(
        q,
        (0.17, '5c514a'),
        (0.35, 'a28472'),
        (0.485, 'd8c2a1'),
        (0.58, 'c5c3c9'),
        (0.73, '788ea9'),
        (0.88, '586461'),
    )
    stain(bsdf, plaster, 0.267)
    put(bsdf, 'Specular IOR Level', 0.093)
    put(bsdf, 'Emission Strength', 4.08)
    for n in nodes:
        if n.type == 'BUMP' and not n.inputs['Strength'].is_linked:
            n.inputs['Strength'].default_value *= 0.62


def glass(m):
    # A few discontinuous, almost unpainted strokes travel along the facets.
    # Retain the original refraction behind the glints, especially below water.
    center = D.objects['Move   •   Tumbler'].matrix_world.translation
    p = vec('SUBTRACT', coord(), center)
    x, y, z = sep(p)
    v = mul(z, 1 / 0.131)
    across = mathn('DIVIDE', dot(p, (0.8196, 0.573, 0)), add(0.03045, mul(z, 0.046)))
    front = dot(p, (0.573, -0.8196, 0))
    ext = sep(N('Attribute', index='Vector', attribute_name='Cylindrical coordinates'))[2]
    screen = mul(gate(front, -0.001, 0.001), gate(ext, 0.35, 0.75))
    streak = noise(37, 3, 0.57, 0.31, stretch(p, (6.0, 6.0, 0.55)))
    warp = combine(-0.016, (1.0, across), (0.032, streak), (0.007, wave(v, 15)))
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
        shape = add(mul(1 / width, at(add(warp, -pos))), power(at(k), 4))
        paint = mathn('MAXIMUM', paint, mul(level, gate(shape, 1.43, 0.25)))
    glint = mul(screen, mul(paint, gate(streak, 0.246, 0.615)))
    lip = mul(gate(z, 0.13038, 0.131), gate(across, 0.3, -0.83))
    light = combine(0.0, (2.32, glint), (2.08, lip))
    out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    shine = N('Emission', {0: rgb('fff9e7'), 1: light})
    put(out, 0, N('AddShader', {0: source(out, 0), 1: shine}))
    m.cycles.emission_sampling = 'NONE'


def pigments():
    global nodes
    for m in list(D.materials):
        nodes = m.node_tree.nodes
        bs = nodes.get('Principled BSDF')
        n = m.name
        if n.startswith(('New rays', 'Sulphur cosmos')):
            flower(bs, n.startswith('New'))
        elif n.startswith(('Disc', 'Pollen')):
            if bs:
                put(bs, 'Emission Color', rgb('f7ba56'))
                put(
                    bs,
                    'Emission Strength',
                    0.121 if ('tips' in n or n.startswith('Pollen')) else 0.009,
                )
        elif n.startswith('Pinnae'):
            leaf = noise(86, 4, 0.58, 0.22)
            stain(bs, wash(leaf, (0.18, '142e22'), (0.5, '566133'), (0.82, 'b88b40')), 0.24)
            put(
                bs,
                'Emission Color',
                wash(leaf, (0.16, '1d342b'), (0.494, '6c712b'), (0.842, 'd9aa4b')),
            )
            slant = dot(coord('Normal'), (-0.57, -0.42, 0.71))
            lint = gate(leaf, 0.484, 0.677)
            detail = mul(lint, gate(slant, -0.5, 0.79))
            put(bs, 'Emission Strength', add(0.038, mul(0.083, detail)))
        elif n.startswith(('Stem', 'Growing point', 'Folded guard', 'Pinnate', 'Veil')):
            stain(bs, rgb('636337'), 0.24)
        elif n.startswith('Limewash'):
            wall(bs)
        elif n.startswith('Old sill'):
            q = noise(46, 4, 0.63, 0.55, stretch(coord(), (4.0, 0.39, 1.4)))
            stain(
                bs,
                wash(q, (0.19, '241d19'), (0.48, '844725'), (0.66, 'b8804d'), (0.79, 'e2ba82')),
                0.31,
            )
            # Wet oak picks up a few broken reflections towards the pane.
            x, y, z = sep(coord())
            lit = gate(combine(-0.032, (-1.0, x), (-0.52, y)), 0.004, 0.096)
            scratch = noise(188.0, 4, 0.59, 0.13, stretch(coord(), (5.8, 0.266, 1.0)))
            skip = mul(gate(scratch, 0.505, 0.681), gate(q, 0.426, 0.652))
            washband = mul(lit, mul(skip, gate(z, -0.0016, -0.0002)))
            ed = source(bs, 'Emission Color')
            put(bs, 'Emission Color', mix(mul(washband, 0.061), ed, rgb('ffe7cc'), 'ADD'))
            put(bs, 'Emission Strength', 3.69)
        elif n.startswith('Spring water'):
            out = next(k for k in nodes if k.type == 'OUTPUT_MATERIAL')
            z = sep(coord())[2]
            highlight = gate(z, 0.06134, 0.06161)
            stipple = gate(noise(152.0, 3, 0.63, 0.09), 0.324, 0.648)
            light = combine(0.025, (0.284, mul(highlight, stipple)))
            add_light = N('Emission', {0: rgb('c9e2e9'), 1: light})
            put(out, 0, N('AddShader', {0: source(out, 0), 1: add_light}))
            m.cycles.emission_sampling = 'NONE'
        elif n.startswith('Pressed glass'):
            glass(m)
        elif n.startswith(
            ('Rolled enamel', 'Rubbed enamel', 'Oxidised', 'Glaziers', 'Folded steel')
        ):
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
            stain(bs, lifted, 0.226)
            put(bs, 'Emission Color', lifted)
            put(bs, 'Emission Strength', 0.032)
        elif n.startswith('After the rain'):
            em = next(q for q in nodes if q.type == 'EMISSION')
            x, _, z = sep(coord())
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
            put(em, 'Strength', 1.88)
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
            put(em, 'Color', mix(0.089, source(em, 'Color'), rgb('a6b7c8')))
            put(em, 'Strength', 1.06)
        else:
            continue
        arrange(m.node_tree)


def composite(type_, label, inputs, idx=0):
    n = nodes.new('CompositorNode' + type_)
    n.label = label
    for key, val in inputs.items():
        put(n, key, val)
    return n.outputs[idx]


def blur(a, r, label):
    return composite('Blur', label, {0: a, 'Size': (r, r), 'Type': 'Gaussian'})


def wet(a, r, detail, label):
    return composite(
        'Kuwahara',
        label,
        {
            0: a,
            'Size': r,
            'Type': 'Anisotropic',
            'Uniformity': 4,
            'Sharpness': detail,
            'Eccentricity': 1.29,
        },
    )


def pooled(a, r, gain):
    soft = blur(a, r, 'Capillary spread')
    return gate(value(vec('SUBTRACT', soft, a)), 0.003, gain)


def paper(scale):
    global nodes
    tree = S.compositor_effects[0].node_group
    nodes = tree.nodes
    nodes.clear()
    raw = composite('RLayers', 'Cycles · sunlight and transmitted light', {})
    raw.node.scene = S
    uv = composite('ImageCoordinates', 'Sheet', {0: raw}, 1)
    fibre = noise(1785.0, 2, 0.62, 0.23, stretch(uv, (0.93, 1.16, 1)))
    dry = noise(368.0, 3, 0.602, 0.26, stretch(uv, (1.56, 0.75, 1)))
    blooms = noise(27.6, 5, 0.605, 0.46, stretch(uv, (1.22, 0.89, 1)))
    broad = noise(6.7, 4, 0.54, 0.29, uv)
    # Scale pigment dispersion in screen units with the size of the print.
    brush = N(
        'TexNoise', {'Vector': uv, 'Scale': 106.0, 'Detail': 4.0, 'Distortion': 0.33}, index='Color'
    )
    offset = stretch(vec('SUBTRACT', brush, (0.5, 0.5, 0.5)), (4.93 * scale, 4.56 * scale, 0.0))
    glow = composite(
        'Glare',
        'Luminous reserves',
        {
            0: raw,
            'Type': 'Bloom',
            'Quality': 'High',
            'Strength': 0.098,
            'Size': 0.625,
            'Threshold': 1.04,
            'Smoothness': 0.41,
            'Tint': rgb('ffe7bc'),
        },
    )
    # Compress the sunlight into the white of the sheet.
    color = vec('DIVIDE', glow, vec('ADD', glow, (0.425, 0.463, 0.488)))

    def deepen(a):
        return mul(1.33, power(a, 1.29))

    channels = [deepen(i) for i in sep(color)]
    color = N('CombineXYZ', dict(enumerate(channels)))
    color = composite(
        'Displace',
        'Spread into damp paper',
        {0: color, 1: offset, 'Extension X': 'Extend', 'Extension Y': 'Extend'},
    )
    coarse = wet(color, 6.77 * scale, 1.13, 'Broad wet washes')
    fine = wet(color, 1.47 * scale, 1.32, 'Form and fine edges')
    # One shape contains both sharp and lost edges.
    blend = gate(combine(0, (0.67, blooms), (0.33, broad)), 0.328, 0.662)
    combined = mix(add(0.10, mul(0.57, blend)), fine, coarse)
    c = mix(0.762, color, combined)
    veil = blur(coarse, 17 * scale, 'Soft underpainting')
    c = mix(mul(0.112, gate(broad, 0.38, 0.628)), c, veil)
    y = value(c)
    undershade = wash(
        y,
        (0, '101118'),
        (0.045, '423439'),
        (0.15, '686267'),
        (0.285, '988c80'),
        (0.52, 'dab496'),
        (0.774, 'efc88d'),
        (1, 'fffefd'),
    )
    # A shadow wash of blue laid over the initial sienna.
    x, ypos, _ = sep(uv)
    cool = mul(gate(y, 0.56, 0.067), gate(ypos, 0.074, 0.481))
    shade = wash(
        y,
        (0, '151a25'),
        (0.063, '333958'),
        (0.174, '575f86'),
        (0.33, '97a6b4'),
        (0.55, 'ddd3be'),
        (0.76, 'f5dfc2'),
        (1, 'fffdf9'),
    )
    c = mix(0.259, c, mix(cool, undershade, shade))
    # Leave shadows translucent. A soft band of sky light cuts into the wet
    # foreground board, then ends at the drier wood along the back of the sill.
    bounced = gate(add(ypos, mul(x, 0.17)), 0.219, 0.064)
    c = mix(mul(0.35, bounced), c, cmul(c, rgb('8295a9')))
    # A loose second pass of clear water over selected edges.
    tide = combine(0.025, (0.64, blooms), (0.28, broad), (0.07, dry))
    spread = gate(tide, 0.456, 0.348)
    c = mix(mul(spread, 0.18), c, blur(c, 7.4 * scale, 'Bleed under the second wash'))
    edge = add(
        mul(0.336, pooled(c, 6.94 * scale, 0.115)), mul(0.293, pooled(c, 1.71 * scale, 0.073))
    )
    c = mix(edge, c, cmul(c, rgb('783f24')))
    tooth = combine(0.703, (0.209, fibre), (0.172, dry), (0.215, blooms))
    # The broad wash dries in ragged margins. Pigment gathers just inside
    # each contour. The light comes through the centre of the brush mark.
    pool = gate(tide, 0.44, 0.38)
    tide_line = gate(at(add(tide, -0.427)), 0.027, 0.004)
    weight = mul(gate(y, 0.044, 0.28), gate(y, 0.83, 0.342))
    c = mix(mul(mul(tide_line, weight), 0.167), c, cmul(c, rgb('715141')))
    wash_light = mul(mul(weight, pool), 0.057)
    c = mix(wash_light, c, rgb('f7dab1'))
    c = cmul(c, tooth)
    pooling = gate(add(blooms, mul(0.117, dry)), 0.424, 0.326)
    c = mix(mul(pooling, 0.27), c, cmul(c, rgb('805239')))
    lifted = gate(combine(0.0, (0.79, fibre), (0.21, dry)), 0.613, 0.715)
    c = mix(mul(mul(lifted, 0.092), gate(y, 0.035, 0.512)), c, rgb('fffbee'))
    pale = gate(y, 0.553, 0.984)
    c = mix(mul(pale, 0.417), c, rgb('fffdf9'))
    # Fade the margins of each wash into the next while small areas stay sharp.
    salt = gate(add(mul(blooms, 0.77), mul(dry, 0.23)), 0.576, 0.689)
    deposit = gate(broad, 0.33, 0.617)
    lift = mul(deposit, salt)
    c = mix(mul(0.022, lift), c, rgb('fff6e5'))
    # Daylight scattered in the innermost film on the glass.
    near = gate(x, 0.349, 0.038)
    spill = mul(mul(near, gate(ypos, 0.139, 0.768)), 0.034)
    c = mix(spill, c, rgb('fff2d8'))
    reserve = gate(value(color), 0.771, 1.05)
    c = mix(mul(0.47, reserve), c, rgb('fffffe'))
    c = cmul(c, rgb('fffdf8'))
    out = nodes.new('NodeGroupOutput')
    put(out, 0, c)
    arrange(tree)


def apply(proof=False):
    if S.get('Look') == 'Watercolour':
        return
    assert S.camera.name == 'After rain' and len(D.cameras) == 1
    S.camera.data.dof.aperture_fstop = 14.7
    S.view_settings.view_transform = 'Standard'
    S.view_settings.look = 'None'
    S.view_settings.exposure = 0.017
    S.render.use_stamp_filename = False
    S.cycles.samples = 145
    S.cycles.adaptive_threshold = 0.012
    sun = D.objects['Sunbreak'].data
    sun.energy = 15.9
    sun.color = (1.0, 0.578, 0.309)
    sun.angle = 0.0192
    for l in D.lights:
        if l.type == 'AREA':
            l.energy *= 1.06
            if l.name in ('Rain clouds', 'Bounce   ·   room', 'Light scattered by wet stone'):
                l.color = (0.48, 0.71, 1.0)
            if l.name == 'Rain clouds':
                l.energy *= 1.64
    pigments()
    scale = 0.32 if proof else S.render.resolution_percentage / 100.0
    paper(S.render.resolution_x * scale / 1146.88)
    S.render.filepath = '//Bloom Again - Watercolor Render.png'
    S['Look'] = 'Watercolour'


if __name__ == '__main__':
    apply()
