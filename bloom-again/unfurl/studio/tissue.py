"""Materials for living tissue. The three green surfaces have different anatomy.
Loaded into the archived material helper namespace, with the active mesh's growth UV.
"""


def bract(outer):
    m = material('Folded guard  •  purple keel' if outer else 'Veil  •  straw and chlorophyll')
    tx = uvcoord()
    t, v, _ = sep(tx)
    seed = N('ObjectInfo', index='Random')
    st = N('CombineXYZ', {0: t, 1: v, 2: mul(17.0, seed)})
    var = noise(1.0, 3.2, 0.65, 0.28, stretch(st, (4.3, 3.6, 2.3)))
    islands = noise(1.0, 2.7, 0.62, 0.25, stretch(st, (13.0, 5.6, 0.64)))
    scale = 1.0 if outer else 1.32
    grain = noise(1.0, 2.3, 0.658, 0.23, stretch(st, (135.0, 44.0 * scale, 1.7)))
    speck = noise(1.0, 2.8, 0.66, 0.3, stretch(st, (53.0, 17.0 * scale, 1.1)))
    streak = noise(1.0, 3.1, 0.63, 0.23, stretch(st, (3.81, 24.0 * scale, 0.96)))
    surface = add(v, mul(add(var, -0.5), 0.087))
    mid = mathn('ABSOLUTE', add(surface, -0.5))
    rib = ramp(mid, (0.0, 1.0), (0.033, 0.52), (0.109, 0.0))
    # Two diverging veins and faint finer bundles either side.
    off = mathn('ABSOLUTE', add(mid, mul(-1.0, add(0.19, mul(0.141, t)))))
    twins = ramp(off, (0.0, 0.94), (0.018, 0.35), (0.041, 0.0))
    fibres = noise(
        1.0, 3.6, 0.63, 0.28, N('CombineXYZ', {0: mul(t, 7.8), 1: mul(surface, 67.0 * scale), 2: seed})
    )
    tip = add(add(t, mul(0.164, add(var, -0.5))), mul(0.113, add(streak, -0.5)))
    if outer:
        color = ramp(
            tip,
            (0.0, (0.064, 0.154, 0.023)),
            (0.28, (0.078, 0.169, 0.009)),
            (0.53, (0.047, 0.113, 0.009)),
            (0.79, (0.02, 0.055, 0.006)),
            (0.859, (0.054, 0.024, 0.009)),
            (1.0, (0.146, 0.058, 0.019)),
        )
        purple = (0.091, 0.012, 0.006, 1)
        yellow = (0.176, 0.249, 0.036, 1)
        edge = (0.325, 0.334, 0.122, 1)
    else:
        color = ramp(
            tip,
            (0.0, (0.049, 0.115, 0.01)),
            (0.244, (0.118, 0.216, 0.024)),
            (0.56, (0.308, 0.316, 0.033)),
            (0.79, (0.409, 0.322, 0.057)),
            (1.0, (0.552, 0.366, 0.101)),
        )
        purple = (0.181, 0.039, 0.006, 1)
        yellow = (0.483, 0.453, 0.129, 1)
        edge = (0.721, 0.527, 0.196, 1)
    ink = add(mul(streak, 0.52), add(mul(var, 0.28), mul(fibres, 0.2)))
    color = cmul(color, ramp(ink, (0.24, 0.35), (0.44, 0.77), (0.515, 1.04), (0.76, 1.31)))
    color = mix(mul(add(rib, mul(twins, 0.69)), 0.394), color, yellow)
    aged = ramp(
        add(add(mul(speck, 0.6), mul(islands, 0.4)), mul(t, 0.16)),
        (0.657, 0.0),
        (0.714, 0.46),
        (0.79, 0.93),
    )
    seam = mul(
        ramp(ink, (0.29, 1.0), (0.431, 0.07), (0.493, 0.0)),
        ramp(t, (0.27, 0.0), (0.7, 0.52), (0.92, 0.87)),
    )
    color = mix(add(aged, seam), color, purple)
    rim = mathn('ABSOLUTE', add(v, -0.5))
    lip = ramp(add(rim, mul(add(speck, -0.5), 0.08)), (0.441, 0.0), (0.476, 0.27), (0.508, 0.77))
    dark = mul(
        ramp(rim, (0.201, 0.0), (0.283, 0.75), (0.337, 0.526), (0.42, 0.02)),
        ramp(tip, (0.24, 0.0), (0.57, 0.53), (0.893, 0.836)),
    )
    bruises = ramp(add(mul(grain, 0.39), mul(speck, 0.61)), (0.562, 0.01), (0.682, 0.817), (0.71, 1.0))
    color = mix(mul(dark, add(0.36, mul(bruises, 0.87))), color, purple)
    color = mix(mul(bruises, ramp(tip, (0.0, 0.026), (0.52, 0.376), (0.96, 0.921))), color, purple)
    color = mix(lip, color, edge)
    color = cmul(
        color, ramp(add(mul(grain, 0.48), mul(speck, 0.52)), (0.22, 0.47), (0.44, 0.91), (0.667, 1.127))
    )
    hh = add(add(mul(streak, 0.58), mul(fibres, 0.41)), add(mul(rib, 0.37), mul(twins, 0.19)))
    n = bump(hh, 0.0097 if outer else 0.00894, 0.67)
    n = bump(add(grain, mul(speck, 0.27)), 0.0037, 0.66, n)
    rough = ramp(add(mul(fibres, 0.64), mul(var, 0.36)), (0.21, 0.462), (0.6, 0.649), (0.759, 0.76))
    skin = principled(
        color,
        rough,
        0,
        n,
        **{
            'Subsurface Weight': 0.302 if outer else 0.386,
            'Subsurface Scale': 0.000063 if outer else 0.000082,
            'Subsurface Radius': (0.69, 1.0, 0.29),
            'IOR': 1.386,
            'Specular IOR Level': 0.14,
            'Sheen Weight': 0.027,
        },
    )
    skin.node.subsurface_method = 'RANDOM_WALK'
    done(skin)
    m.diffuse_color = (0.063, 0.171, 0.016, 1.0) if outer else (0.344, 0.329, 0.064, 1.0)
    arrange(m.node_tree)
    return m


def shoot_material():
    m = material('Growing point  •  stem into receptacle')
    u, v, _ = sep(uvcoord())
    angle = mul(tau, v)
    phase = add(mul(angle, 8.0), mul(u, 0.82))
    r = power(add(0.5, mul(0.5, mathn('COSINE', phase))), 2.84)
    line = mathn('SINE', angle)
    z = mathn('COSINE', angle)
    bundle = N('CombineXYZ', {0: line, 1: z, 2: u})
    fiber = noise(1.0, 3, 0.687, 0.15, stretch(bundle, (12.0, 12.0, 5.1)))
    spine = noise(1.0, 3, 0.66, 0.12, stretch(bundle, (33.0, 33.0, 29.0)))
    p = noise(1760.0, 3.2, 0.672, 0.21)
    dust = noise(4870.0, 2.0, 0.594, 0.1)
    variance = noise(613.0, 4, 0.617, 0.32)
    shade = ramp(
        add(add(mul(fiber, 0.419), mul(r, 0.135)), mul(variance, 0.446)),
        (0.22, (0.033, 0.062, 0.002)),
        (0.49, (0.099, 0.165, 0.016)),
        (0.69, (0.184, 0.256, 0.046)),
        (0.92, (0.289, 0.363, 0.064)),
    )
    shade = mix(ramp(u, (0.64, 0.0), (0.86, 0.16), (0.972, 0.326)), shade, (0.089, 0.18, 0.006, 1.0))
    shade = cmul(
        shade, ramp(add(mul(spine, 0.58), mul(p, 0.42)), (0.18, 0.445), (0.468, 0.94), (0.73, 1.23))
    )
    stain = ramp(add(mul(p, 0.8), mul(variance, 0.2)), (0.58, 0.0), (0.668, 0.611), (0.742, 0.912))
    shade = mix(stain, shade, (0.089, 0.027, 0.005, 1))
    normal = bump(add(mul(fiber, 0.461), mul(spine, 0.539)), 0.0112, 0.67)
    normal = bump(p, 0.0042, 0.62, normal)
    normal = bump(dust, 0.0011, 0.56, normal)
    flecks = ramp(
        add(add(mul(variance, 0.31), mul(p, 0.46)), mul(dust, 0.23)),
        (0.547, 0.0),
        (0.662, 0.819),
        (0.731, 0.917),
    )
    shade = mix(flecks, shade, (0.067, 0.02, 0.003, 1))
    shade = cmul(shade, ramp(variance, (0.293, 0.65), (0.542, 1.03), (0.696, 1.223)))
    normal = bump(add(mul(dust, 0.47), mul(p, 0.53)), 0.0043, 0.68, normal)
    done(
        principled(
            shade,
            0.634,
            0,
            normal,
            **{
                'Specular IOR Level': 0.142,
                'Subsurface Weight': 0.123,
                'Subsurface Radius': (0.63, 1.0, 0.53),
                'Subsurface Scale': 0.000071,
            },
        )
    )
    m.diffuse_color = (0.109, 0.174, 0.023, 1.0)
    arrange(m.node_tree)
    return m


def lit_rays():
    global nodes
    m = D.materials['Sunrise  •  young ligules'].copy()
    m.name = 'New rays  •  orange, with papillae'
    nodes = m.node_tree.nodes
    bs = nodes['Principled BSDF']
    color = bs.inputs['Base Color'].links[0].from_socket
    orig = bs.inputs['Normal'].links[0].from_socket
    u, v, _ = sep(uvcoord())
    seed = N('ObjectInfo', index='Random')
    uv = N('CombineXYZ', {0: u, 1: v, 2: seed})
    streak = noise(1.0, 4, 0.619, 0.28, stretch(uv, (4.7, 15.0, 1.36)))
    soft = noise(1.0, 3, 0.651, 0.24, stretch(uv, (14.0, 29.0, 0.83)))
    epidermis = noise(1.0, 2.29, 0.654, 0.11, stretch(uv, (234.0, 126.0, 11.0)))
    f = noise(1.0, 2.84, 0.674, 0.139, stretch(uv, (17.0, 167.0, 2.0)))
    # The abaxial tissue is a little paler. The ochre blush gathers at
    # the top teeth. Neither side has a transparent closure.
    color = cmul(
        color,
        ramp(
            add(u, mul(0.162, add(streak, -0.5))),
            (0.0, (0.61, 1.12, 0.8)),
            (0.37, (0.853, 1.17, 0.83)),
            (0.74, (0.89, 1.01, 0.85)),
            (0.933, (0.857, 0.782, 0.727)),
            (1.0, (0.797, 0.71, 0.46)),
        ),
    )
    shade = add(add(mul(f, 0.39), mul(soft, 0.312)), mul(epidermis, 0.298))
    color = cmul(color, ramp(shade, (0.24, 0.536), (0.47, 0.907), (0.68, 1.164)))
    cap = ramp(
        add(add(mul(soft, 0.47), mul(streak, 0.31)), mul(epidermis, 0.22)),
        (0.64, 0.0),
        (0.716, 0.79),
        (0.81, 0.98),
    )
    color = mix(
        mul(cap, ramp(u, (0.36, 0.08), (0.857, 0.53), (1.0, 0.717))), color, (0.15, 0.017, 0.0006, 1)
    )
    n = bump(f, 0.0032, 0.47, orig)
    n = bump(epidermis, 0.00195, 0.63, n)
    put(bs, 'Base Color', color)
    put(bs, 'Normal', n)
    put(bs, 'Specular IOR Level', 0.109)
    put(bs, 'Roughness', ramp(soft, (0.257, 0.431), (0.671, 0.635)))
    put(bs, 'Subsurface Scale', 0.000095)
    put(bs, 'Subsurface Weight', 0.44)
    arrange(m.node_tree)
    return m


def tissue():
    return dict(stem=shoot_material(), dark=bract(True), membrane=bract(False), ray=lit_rays())
