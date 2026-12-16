"""Node graph helpers shared by the set, the flowers and the watercolor rendering."""


def link(s, t):
    nodes.id_data.links.new(s, t)


def node(kind, **kw):
    t = nodes.new('ShaderNode' + kind)
    for k, v in kw.items():
        setattr(t, k, v)
    return t


def put(t, key, val):
    if isinstance(val, bpy.types.NodeSocket):
        link(val, t.inputs[key])
    else:
        t.inputs[key].default_value = val


def N(typ, inputs={}, index=0, **kw):
    a = node(typ, **kw)
    for k, v in inputs.items():
        put(a, k, v)
    return a.outputs[index]


def mathn(op, a, b=0.0):
    return N('Math', {0: a, 1: b}, operation=op)


def mul(a, b):
    return mathn('MULTIPLY', a, b)


def add(a, b):
    return mathn('ADD', a, b)


def power(a, b):
    return mathn('POWER', a, b)


def vec(op, a, b):
    return N('VectorMath', {0: a, 1: b}, operation=op)


def stretch(a, b):
    return vec('MULTIPLY', a, b)


def mix(f, a, b, mode='MIX'):
    return N('MixRGB', {0: f, 1: a, 2: b}, blend_type=mode)


def cmul(a, b):
    return mix(1.0, a, b, 'MULTIPLY')


def ramp(t, *pts, method='LINEAR'):
    a = node('ValToRGB')
    r = a.color_ramp
    r.interpolation = method
    for i, (pos, c) in enumerate(pts):
        e = r.elements[i] if i < 2 else r.elements.new(pos)
        e.position = pos
        e.color = (c, c, c, 1) if type(c) in (float, int) else (*c, 1) if len(c) == 3 else c
    put(a, 0, t)
    return a.outputs[0]


def attr(s):
    return N('Attribute', attribute_name=s)


def coord(mode='Position'):
    return N('NewGeometry', index=mode)


def sep(a):
    return [N('SeparateXYZ', {0: a}, index=j) for j in range(3)]


def uvcoord():
    return N('TexCoord', index='UV')


def getuv(x, y):
    return N('CombineXYZ', {0: x, 1: y})


def noise(scale, detail=4.0, rough=0.62, dist=0.0, xyz=None):
    return N(
        'TexNoise',
        {
            'Vector': coord() if xyz is None else xyz,
            'Scale': scale,
            'Detail': detail,
            'Roughness': rough,
            'Distortion': dist,
        },
    )


def bump(field, dist, strength=0.65, normal=None):
    args = {'Height': field, 'Distance': dist * 0.01, 'Strength': strength}
    if normal is not None:
        args['Normal'] = normal
    return N('Bump', args)


def material(name):
    global nodes, out, mat
    mat = D.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = node('OutputMaterial')
    return mat


def principled(c, rough=0.5, metal=0.0, norm=None, **opts):
    pr = node('BsdfPrincipled')
    for k, v in [
        ('Base Color', c),
        ('Roughness', rough),
        ('Metallic', metal),
        ('Normal', norm),
    ] + list(opts.items()):
        if v is not None:
            put(pr, k, v)
    return pr.outputs[0]


def shader(f, a, b):
    return N('MixShader', {0: f, 1: a, 2: b})


def transparent(c=(1, 1, 1, 1)):
    return N('BsdfTransparent', {0: c})


def shadows(main, c=(1, 1, 1, 1)):
    return shader(N('LightPath', index='Is Shadow Ray'), main, transparent(c))


def done(s):
    link(s, out.inputs[0])
    return mat


def plain(name, c, rough=0.5, metal=0.0, **kw):
    m = material(name)
    return done(principled((*c, 1), rough, metal, **kw))


def arrange(tree):
    depth = {}

    def place(t, d):
        if t in depth and d <= depth[t]:
            return
        depth[t] = d
        for inp in t.inputs:
            for l in inp.links:
                place(l.from_node, d + 1)

    for t in tree.nodes:
        if t.type.startswith('OUTPUT') or t.type == 'GROUP_OUTPUT':
            place(t, 0)
    rows = {}
    for t, d in depth.items():
        t.location = (300 - 310 * d, 250 - rows.get(d, 0))
        rows[d] = rows.get(d, 0) + {
            'BSDF_PRINCIPLED': 700,
            'TEX_NOISE': 470,
            'TEX_IMAGE': 350,
            'VALTORGB': 300,
            'NEW_GEOMETRY': 380,
            'LIGHT_PATH': 430,
        }.get(t.type, 255)
