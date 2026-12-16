"""A sulphur cosmos flower head as its first ligules start to uncurl.
The helper library works in cm. The scene itself uses metres."""

import random
from math import cos, exp, pi, sin, sqrt, tau

import bpy
import numpy as np
from mathutils import Vector as V

S = bpy.context.scene
D = bpy.data
O = D.objects


def library(base):
    # Import only the archived helper functions. Executing build.py as a
    # script would reset Blender and start a second copy of the whole scene.
    source = (base / 'build.py').read_text()
    helpers = source[source.index('def collection') : source.index("collection('01   |")]
    exec(compile(helpers, 'petals/studio/build.py', 'exec'), globals())
    exec(compile((base / 'forms.py').read_text(), 'petals/studio/forms.py', 'exec'), globals())
    return arrange


def veins(name, outer):
    # Separate the narrow folds across each bract from the longer colour drift.
    m = material(name)
    u, v, _ = sep(uvcoord())
    lateral = mathn('ABSOLUTE', add(v, -0.5))
    tiny = noise(1.0, 3, 0.63, 0.24, stretch(uvcoord(), (7.0, 86.0, 1.0)))
    fibres = noise(1.0, 3, 0.59, 0.19, stretch(uvcoord(), (2.25, 21.0, 1.0)))
    grain = noise(1860.0, 3, 0.58)
    rib = ramp(lateral, (0.0, 1.0), (0.032, 0.5), (0.079, 0.0))
    ridge = add(add(mul(tiny, 0.31), mul(fibres, 0.49)), mul(rib, 0.2))
    tip = add(add(mul(u, 0.91), mul(grain, 0.158)), mul(lateral, 0.062))
    if outer:
        c = ramp(
            tip,
            (0.06, (0.024, 0.036, 0.003)),
            (0.44, (0.063, 0.101, 0.006)),
            (0.83, (0.132, 0.17, 0.015)),
            (0.97, (0.093, 0.054, 0.008)),
            (1.0, (0.103, 0.034, 0.011)),
        )
    else:
        c = ramp(
            tip,
            (0.01, (0.062, 0.056, 0.003)),
            (0.61, (0.228, 0.272, 0.017)),
            (0.86, (0.284, 0.277, 0.037)),
            (0.975, (0.243, 0.149, 0.012)),
            (1.0, (0.184, 0.063, 0.009)),
        )
    col = cmul(c, ramp(ridge, (0.15, 0.41), (0.45, 1.0), (0.74, 1.39)))
    col = mix(ramp(lateral, (0.437, 0.0), (0.5, 0.32)), col, (0.476, 0.367, 0.057, 1.0))
    normal = bump(ridge, 0.0038, 0.49, bump(grain, 0.0018, 0.39))
    done(
        shader(
            0.17,
            principled(col, 0.471, 0.0, normal, **{'Coat Weight': 0.12}),
            N('BsdfTranslucent', {0: col, 'Normal': normal}),
        )
    )
    m.diffuse_color = (0.105, 0.174, 0.016, 1.0)
    arrange(m.node_tree)
    return m


def fuzz(path, widths):
    uniform = random.Random(591).uniform
    hairs = Batch()
    for i in range(291):
        t = uniform(1.0, len(path) - 2.0)
        j = int(t)
        axis = (path[j + 1] - path[j]).normalized()
        side = axis.orthogonal().normalized()
        a = uniform(-pi, pi)
        normal = side * cos(a) + axis.cross(side) * sin(a)
        base = path[j].lerp(path[j + 1], t - j)
        radius = widths[j] + (widths[j + 1] - widths[j]) * (t - j)
        root = base + normal * (radius - 0.009)
        off = normal * uniform(0.018, 0.049) - axis * uniform(0.013, 0.049)
        hairs.reed([root, root + off * 0.6, root + off + axis * 0.007], [0.002, 0.0014, 0.00031], 4)
    hairs.draw('Down on the new stem', D.materials['Soft hairs in the low light'])


def make_bud(base, offset=(4.0, 1.0, 8.2), tilt=(-0.21, -0.14, 1), spread=0.85, scale=1.0):
    global col, orange
    col = collection('05c   |   The other shoot')
    R = random.Random(1227)
    U = R.uniform
    # Centre of ring 49 on the bent stem, at the insertion of the leaves.
    A = V((-3.8647, 4.9444, 16.8509))
    B = A + V(offset)
    axis = V(tilt).normalized()
    across = axis.cross(V((0, -1, 0))).normalized()
    front = axis.cross(across)

    def radial(a):
        return across * cos(a) + front * sin(a)

    lateral = V((offset[0], offset[1], 0))
    p0 = A + V((0.58, 0.16, 0.81))
    p1 = B - axis * 3.0 + V((-0.1, -0.08, -0.2))
    points = [A]
    for j in range(1, 17):
        u = j / 16.0
        points.append(
            A * (1 - u) ** 3
            + (p0 + lateral * 0.205 + Z * 1.23) * 3 * u * (1 - u) ** 2
            + p1 * 3 * u * u * (1 - u)
            + B * u**3
        )
    path = spline(points, 8)
    widths = spline([0.114, 0.094, 0.079, 0.073, 0.071, 0.067, 0.07, 0.093, 0.165], 16)
    stem = Batch()
    stem.reed(path, widths, 32, 0.047)
    b = stem.draw('Lateral shoot', O['The bend   •   cut stem'].active_material)
    strand = [
        (sin(j * tau / 32), cos(j * tau / 32), 0.56 * i / len(path))
        for i in range(len(path))
        for j in range(32)
    ]
    field = b.data.attributes.new('Strand', 'FLOAT_VECTOR', 'POINT')
    field.data.foreach_set('vector', np.array(strand, 'f').ravel())
    fuzz(path, widths)
    calyx = Batch()
    calyx.oval(
        B + axis * 0.163 * scale,
        (0.316 * scale, 0.316 * scale, 0.29 * scale),
        38,
        24,
        across,
        front,
        axis,
    )
    calyx.draw('Young receptacle', D.materials['Sepals'])
    orange = O['Ray    00'].active_material.copy()
    orange.name = 'Sunrise  •  young ligules'
    bs = orange.node_tree.nodes.get('Principled BSDF')
    if bs:
        wire = bs.inputs['Base Color']
        n = orange.node_tree.nodes.new('ShaderNodeMixRGB')
        n.blend_type = 'MULTIPLY'
        n.inputs[0].default_value = 1.0
        n.inputs[2].default_value = (1.95, 3.68, 1.1, 1)
        orange.node_tree.links.new(wire.links[0].from_socket, n.inputs[1])
        orange.node_tree.links.new(n.outputs[0], wire)
    orange.diffuse_color = (0.973, 0.31, 0.011, 1.0)
    arrange(orange.node_tree)
    protective = veins('Ribbed outer guards', True)
    pale = veins('Green gold  •  bracts', False)
    # Protective bracts, two whorls.
    for layer in (0, 1):
        for i in range(8):
            a0 = (i + 0.45 * layer + 0.09) * tau / 8
            length = U(0.76, 1.01)
            profile = []
            for s in np.linspace(0, 1, 25):
                row = []
                for u in np.linspace(-1, 1, 17):
                    a = (
                        a0
                        + u
                        * (0.21 if not layer else 0.47)
                        * (0.55 + sin(s * pi) * 0.6)
                        * (1.001 - s**4) ** 0.58
                    )
                    r = (
                        0.13
                        + 0.38 * sin(s * 1.59)
                        + 0.035 * (1 - u * u)
                        + 0.006 * cos(u * 9.0 + 0.81 * s) * sin(s * pi)
                    )
                    z = -0.06 + s * length * 0.73
                    if not layer:
                        r += 0.217 * s**2
                        z -= 0.36 * s**3
                    else:
                        r -= 0.066 * s**4
                        z += 0.087 * s
                    row.append(B + (radial(a) * r + axis * z) * scale)
                profile.append(row)
            patch(
                ('Outer guard ' if not layer else 'Inner sheath ') + str(i + 1),
                profile,
                protective if not layer else pale,
                0.009,
            )
    buds = Batch()
    # Florets sit on a shallow dome, distributed along a golden-angle spiral.
    for i in range(42):
        t = sqrt(i / 42)
        g = radial(i * 2.3999)
        buds.oval(
            B + scale * (0.274 * t * g + axis * (0.64 - 0.08 * t)),
            (0.049 * scale, 0.053 * scale, 0.213 * scale),
            12,
            8,
            g,
            axis.cross(g),
            axis,
        )
    buds.draw('Sleeping disc florets', D.materials['Disc   •   opening buds'])
    # Reuse the two closed epidermal sheets and rolled rims of the older head.
    # No native brush strokes are attributed to this younger bloom.
    env = dict(
        globals(),
        option=lambda key, default: 0.816 if key == 'CALIPER' else default,
        label_sculpt=lambda ob: None,
    )
    exec((base / 'lamina.py').read_text(), env)
    for i in range(8):
        a = (i + 0.024) * tau / 8 + U(-0.015, 0.015)
        height = [1.486, 1.42, 1.55, 1.42, 1.512, 1.5, 1.41, 1.35][i]
        openness = [0.491, 0.269, 0.365, 0.616, 0.406, 0.716, 0.265, 0.411][i] * spread
        twist = U(-0.046, 0.05)
        phase = U(0, tau)
        rows = []
        for s in np.linspace(0, 1, 58):
            row = []
            for u in np.linspace(-1, 1, 35):
                # Teeth shorten the surface itself so both skins follow the edge.
                dent = (
                    0.082 * u**4
                    + 0.075 * exp(-(((u - 0.29) * 5.8) ** 2))
                    + 0.082 * exp(-(((u + 0.36) * 8) ** 2))
                )
                t = s - s**3 * (dent + 0.008 * sin(15 * u + phase) + 0.006 * cos(24 * u))
                roll = (0.248 + 0.088 * sin(2.51 * t)) * (0.47 + 0.594 * sin(t * 2.34) ** 0.63)
                rr = 0.247 + 0.148 * sin(3.43 * t) + 0.067 * t + openness * t**2.83
                z = (
                    0.254
                    + height * t
                    - 0.45 * openness**1.85 * t**3
                    + 0.122 * sin(5 * t + phase) * u * t
                    + 0.051 * cos(5.2 * u + 0.35) * t**3
                )
                rib = (
                    0.011 * cos(13 * u + phase + t)
                    + 0.0043 * sin(31 * u + t)
                    + 0.027 * sin(3.53 * u + phase + t)
                )
                rr += (
                    rib * t
                    + 0.028 * sin(7 * t + phase)
                    - 0.107 * u * u * t
                    + 0.077 * sin(phase) * u * t
                    + 0.071 * (i % 2)
                    + 0.061 * u * sin(8.2 * t + phase) * t
                )
                arm = radial(a + twist * t + roll * u)
                row.append(B + scale * (arm * rr + axis * z))
            rows.append(row)
        env['closed_ligule']('Uncurling   ' + str(i + 1), rows, i, False)
    return col
