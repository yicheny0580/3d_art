def film():
    global nodes
    tree = D.node_groups.new("06:17 pm    /    colour & lens", 'CompositorNodeTree')
    S.compositor_effects.new('Scene Effect').node_group = tree
    nodes = tree.nodes
    tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')

    def cn(typ, inputs, label, xy, idx=0):
        a = nodes.new('CompositorNode' + typ)
        a.location = xy
        a.label = label
        a.width = 190
        for k, v in inputs.items():
            put(a, k, v)
        return a.outputs[idx]

    main = cn('RLayers', {}, 'Negative', (-1660, 180))
    grain = cn('ImageCoordinates', {0: main}, 'Optical axis', (-1310, -365), 1)
    # Angular falloff near the corners, slightly biased to the lower frame
    r2 = stretch(vec('SUBTRACT', grain, (0.50, 0.562, 0.0)), (1.75, 2.0, 0.0))
    d2 = N('VectorMath', {0: r2, 1: r2}, index=1, operation='DOT_PRODUCT')
    vig = mul(-0.256, power(d2, 1.49))
    base = cn('Exposure', {0: main, 1: add(vig, 0.19)}, 'Peripheral illumination', (10, 230))
    micro = cn(
        'Filter', {0: base, 1: 0.0, 'Type': 'Diamond Sharpen'}, 'Acutance   •   off', (265, 230)
    )
    halation = cn(
        'Glare',
        {
            0: micro,
            'Type': 'Bloom',
            'Quality': 'High',
            'Threshold': 0.89,
            'Smoothness': 0.48,
            'Strength': 0.216,
            'Size': 0.67,
            'Saturation': 1.04,
            'Tint': (1.0, 0.74, 0.59, 1.0),
        },
        'Warm scatter',
        (500, 230),
    )
    glow = cn(
        'Glare',
        {
            0: halation,
            'Type': 'Fog Glow',
            'Quality': 'High',
            'Threshold': 1.56,
            'Smoothness': 0.62,
            'Strength': 0.109,
            'Size': 0.29,
            'Saturation': 1.0,
        },
        'Diffusion',
        (740, 230),
    )
    lens = cn(
        'Lensdist',
        {0: glow, 'Distortion': 0.001, 'Dispersion': 0.002, 'Fit': True},
        'Lens',
        (1020, 230),
    )
    sat = cn('HueSat', {0: lens, 'Saturation': 1.004}, 'Chroma', (1270, 230))
    uv = cn('ImageCoordinates', {0: lens}, 'Emulsion', (1330, -165), 2)
    grit = N('TexNoise', {'Vector': uv, 'Scale': 0.77, 'Roughness': 0.5, 'Detail': 1.45})
    # Keep the print's gain and pedestal separate. The first socket is
    # driven by the texture. Its value is a fallback only if disconnected.
    grain_gain = mul(grit, 0.176)
    put(grain_gain.node, 0, 0.134)
    adjusted = mix(1.0, sat, add(0.933, grain_gain), 'MULTIPLY')
    end = nodes.new('NodeGroupOutput')
    link(adjusted, end.inputs[0])
    arrange(tree)
    for n in nodes:
        if n in [halation.node, glow.node]:
            n.width = 218


film()
