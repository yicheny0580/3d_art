"""Small optical effects in scene linear. All inputs come from a single camera."""

import bpy
from forms import D, S
from surfaces import arrange


def finish():
    t = D.node_groups.new("潮声  /  Rain at night", "CompositorNodeTree")
    t.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    S.compositing_node_group = t

    def put(n, idx, v):
        if isinstance(v, bpy.types.NodeSocket):
            t.links.new(v, n.inputs[idx])
        else:
            n.inputs[idx].default_value = v

    def node(k, label, *args, **kw):
        n = t.nodes.new(k)
        n.label = label
        for a, b in kw.items():
            setattr(n, a, b)
        for i, v in enumerate(args):
            put(n, i, v)
        return n

    def scalar(label, k, *args):
        return node("ShaderNodeMath", label, *args, operation=k).outputs[0]

    def mix(label, kind, factor, a, b):
        n = node("ShaderNodeMix", label, data_type="RGBA", blend_type=kind)
        n.clamp_factor = False
        put(n, 0, factor)
        put(n, 6, a)
        put(n, 7, b)
        return n.outputs[2]

    def halo(tex, width, power, thresh, label):
        n = node("CompositorNodeGlare", label, tex)
        for arg, value in [
            ("Type", "Fog Glow"),
            ("Quality", "High"),
            ("Threshold", thresh),
            ("Smoothness", 0.23),
            ("Strength", power),
            ("Size", width),
            ("Saturation", 0.91),
        ]:
            put(n, arg, value)
        return n.outputs[0]

    def vec(label, operation, a, b):
        return node("ShaderNodeVectorMath", label, a, b, operation=operation).outputs[0]

    raw = node("CompositorNodeRLayers", "Lens", scene=S).outputs[0]
    coords = node("CompositorNodeImageCoordinates", "Focal plane", raw)
    uv = coords.outputs["Normalized"]
    aspect = S.render.resolution_x / S.render.resolution_y
    centre = (0.5, 0.5 - S.camera.data.shift_y * aspect, 0)
    field = vec("Image height", "SUBTRACT", uv, centre)
    metric = vec("36 mm width", "MULTIPLY", field, (1, 1 / aspect, 0))
    radius = node(
        "ShaderNodeVectorMath",
        "Squared radius",
        metric,
        metric,
        operation="DOT_PRODUCT",
    ).outputs[1]

    # Residual lateral chromatic aberration. Use green as the reference plane.
    # Small changes in magnification grow towards the rim. No constant RGB offset.
    def spectral(channel, k):
        if k:
            scale = scalar("Field curvature", "MULTIPLY_ADD", radius, 2.1 * k, 0.22 * k)
            bend = vec("Lateral colour", "MULTIPLY", field, scale)
            # Map UV reads the third coordinate as coverage.
            warped = vec("Spectral image height", "ADD", uv, bend)
            warped = vec("Lens coverage", "ADD", warped, (0, 0, 1))
            image = node(
                "CompositorNodeMapUV",
                channel + "  /  lens",
                raw,
                warped,
                "Bilinear",
                "Extend",
                "Extend",
            ).outputs[0]
        else:
            image = raw
        return node("CompositorNodeSeparateColor", channel, image).outputs[channel]

    raw = node(
        "CompositorNodeCombineColor",
        "Glass",
        spectral("Red", -0.000134),
        spectral("Green", 0),
        spectral("Blue", 0.000183),
    ).outputs[0]
    falloff = scalar("Corner transmission", "MULTIPLY_ADD", radius, -0.914, 1.0)
    print0 = halo(raw, 0.49, 1.08, 0.207, "Damp air")
    print0 = halo(print0, 0.264, 0.834, 0.615, "Lens scatter")
    # Diffraction and wet air spread a small fraction of point-source radiance.
    hot = scalar("Threshold", "SUBTRACT", raw, 0.167)
    weight = scalar("Optical shoulder", "MULTIPLY", hot, 3.8)
    weight = scalar("Low cut", "MAXIMUM", weight, 0)
    weight = scalar("High cut", "MINIMUM", weight, 1)
    emitter = mix("Bright sources", "MULTIPLY", 1.0, raw, weight)
    for radius, gain in [(0.008, 0.193), (0.0258, 0.241), (0.055, 0.171)]:
        size = radius * S.render.resolution_x
        glow = node("CompositorNodeBlur", "Air scatter", emitter, (size, size)).outputs[0]
        print0 = mix("Veiling luminance", "ADD", gain, print0, glow)
    # A weak, short red-biased return around warm emitters. Work before the
    # display transform, selecting on actual channel excess rather than a mask.
    rgb = node("CompositorNodeSeparateColor", "Lamp spectrum", raw).outputs
    heat = scalar("Amber excess", "SUBTRACT", rgb["Red"], rgb["Blue"])
    heat = scalar("Warm lights", "MAXIMUM", scalar("Toe", "SUBTRACT", heat, 0.077), 0)
    heat = scalar("Lamp roll-off", "MINIMUM", heat, 2.87)
    amber = vec("Emulsion", "MULTIPLY", heat, (1, 0.323, 0.102))
    for width, amount in ((0.0037, 0.085), (0.013, 0.069)):
        size = S.render.resolution_x * width
        leak = node("CompositorNodeBlur", "Warm scatter", amber, (size, size)).outputs[0]
        print0 = mix("Warm halation", "ADD", amount, print0, leak)
    print0 = mix("Falloff", "MULTIPLY", 1, print0, falloff)
    print0 = node("CompositorNodeHueSat", "Night colour", print0, 0.5, 0.987, 1.0).outputs[0]
    # Shot-noise variance grows with linear signal. A separate read floor keeps
    # detail in the blacks. Spatial correlation approximates sensor demosaicing.
    light = node("CompositorNodeRGBToBW", "Sensor signal", print0).outputs[0]
    variance = scalar("Shot + read variance", "MULTIPLY_ADD", light, 0.00183, 0.0000113)
    sigma = scalar("Standard deviation", "SQRT", variance)
    white = node("ShaderNodeTexWhiteNoise", "Fixed seed", coords.outputs["Pixel"]).outputs
    mono = scalar("Fine grain", "SUBTRACT", white[0], 0.5)
    colour = vec("Colour variation", "SUBTRACT", white[1], (0.5, 0.5, 0.5))
    chroma = node("CompositorNodeBlur", "Chroma sampling", colour, (1.55, 1.55)).outputs[0]
    fine = mix("Sensor grain", "ADD", 0.429, mono, chroma)
    softer = node("CompositorNodeBlur", "Pixel neighbourhood", fine, (1.33, 1.33)).outputs[0]
    field = mix("Local correlation", "MIX", 0.325, fine, softer)
    # Scale the effect in smaller contact prints.
    intensity = min(1, (S.render.resolution_x / 5408) ** 0.52)
    strength = scalar("Print size", "MULTIPLY", sigma, intensity)
    neg = mix("Exposed sensor", "ADD", strength, print0, field)
    neg = mix("Black point", "ADD", 1.0, neg, (0.00063, 0.00069, 0.00086, 1))
    out = node("NodeGroupOutput", "Print", neg)
    arrange(t, out)
