"""An eastern sky, a low bank of marine stratus and two headlands."""

import math
import random
from math import cos, pi, sin, tau

from forms import D, Mesh, S, V, grid, light, linear_motion, obj, xyz
from surfaces import Graph
from tide import channel

EYE = 6.35
FOCAL = 96.0
# Keep the top and sides of the 36 x 24 mm camera gate fixed. The sky and
# rainfall are laid out over that full gate, including the part below the print.
GATE_SHIFT = -0.033
GATE_ASPECT = 3 / 2
ASPECT = 16 / 9
SHIFT = GATE_SHIFT + 0.5 / GATE_ASPECT - 0.5 / ASPECT
VFW = 36 / FOCAL
SHIP = V((2.52, 122.5, 0))
HEEL = -0.32
HEADING = -11.6
FSTOP = 5.6
FOCUS = 117.9
SHUTTER = 40
SPEED = 4.35
VESSEL_V = xyz(cos(math.radians(HEADING)), sin(math.radians(HEADING)), 0) * SPEED
# A short lateral dolly, panning with the near row of passenger windows.
# Translation supplies parallax. Yaw alone would smear the moon as much as a cane.
TRACK = 0.948
FOLLOW = xyz(5.7, 118.42, 2.9)
PAN = ((VESSEL_V.x - TRACK) * FOLLOW.y - VESSEL_V.y * FOLLOW.x) / (FOLLOW.x**2 + FOLLOW.y**2)


def sight(u, v):
    return xyz((u - 0.5) * VFW, 1, ((0.5 - v) / GATE_ASPECT + GATE_SHIFT) * VFW).normalized()


def camera(g):
    c = D.cameras.new(f"{FOCAL:g} mm  •  f/{FSTOP:g}  •  1/{SHUTTER} s")
    o = obj("月汐   /   Waterline", c, g)
    o.location = (0, 0, EYE)
    o.rotation_euler = (pi / 2, 0, 0)
    c.type = "PERSP"
    c.sensor_width = 36
    c.sensor_fit = "HORIZONTAL"
    c.lens = FOCAL
    c.shift_y = SHIFT
    c.clip_start = 0.035
    c.clip_end = 5400
    c.dof.use_dof = True
    c.dof.focus_distance = FOCUS
    c.dof.aperture_fstop = FSTOP
    c.dof.aperture_blades = 9
    c.dof.aperture_rotation = 0.20
    c.lens_unit = "MILLIMETERS"
    c.passepartout_alpha = 1
    S.camera = o
    r = S.render
    r.fps = 24
    r.use_motion_blur = True
    r.motion_blur_shutter = r.fps / SHUTTER
    S.frame_start, S.frame_end = 1, 3
    for frame in range(1, 4):
        o.location.x = TRACK * (frame - 2) / r.fps
        o.keyframe_insert(data_path="location", frame=frame)
        o.rotation_euler.z = -PAN * (frame - 2) / r.fps
        o.keyframe_insert(data_path="rotation_euler", frame=frame)
    linear_motion(o)
    S.frame_set(2)
    return o


def sky(g):
    h = Graph("Stratus  •  lunar diameter 31 arcmin")
    ray = h.op("VectorMath", h.vec("SUBTRACT", h.point(), (0, 0, EYE)), operation="NORMALIZE")
    dz = h.op("SeparateXYZ", ray, output=2)
    axis = sight(0.166, 0.135)
    dist = h.vec("DISTANCE", ray, tuple(axis), 1)
    # Cloud colour and extinction come from the same density field.
    wind = h.scale(ray, (1.0, 1.0, 2.86))
    mass = h.noise(wind, 7, 7.8, 0.60, 0.48)
    curl = h.noise(h.scale(ray, (1, 1, 3.1)), 48, 6, 0.57, 0.54)
    patch = h.math("ADD", mass, h.math("MULTIPLY", curl, 0.245))
    cloud = h.remap(patch, 0.413, 0.794)
    base = h.mix(h.remap(dz, -0.035, 0.133), (0.248, 0.363, 0.531), (0.056, 0.119, 0.245))
    cover = h.mix(
        h.remap(cloud, 0, 1, 0.249, 0.926),
        base,
        h.mix(cloud, (0.134, 0.207, 0.31), (0.055, 0.097, 0.17)),
    )

    # Vary moon extinction on the same stratus field as the silver lining.
    u = h.remap(h.op("SeparateXYZ", ray, output=0), -0.207, 0.207)
    v = h.remap(dz, -0.15, 0.128)
    vapour = h.tex("vapour", h.op("CombineXYZ", u, v, 0))
    field = h.op("RGBToBW", vapour)
    texture = h.mix(h.remap(field, 0.088, 0.673), (0.025, 0.057, 0.102), (0.232, 0.308, 0.435))
    cover = h.mix(0.649, cover, texture)

    def halo(width, power=2):
        return h.math("POWER", h.remap(dist, 0, width, 1, 0), power)

    mist = h.math(
        "ADD",
        h.math("MULTIPLY", halo(0.072, 3.11), 0.396),
        h.math("MULTIPLY", halo(0.023, 2.64), 0.792),
    )
    thin = h.remap(patch, 0.436, 0.799, 1, 0.126)
    cover = h.mix(h.math("MULTIPLY", mist, thin), cover, (0.443, 0.411, 0.371), "ADD")
    haze = h.remap(patch, 0.505, 0.74, 1, 0.28)
    scud = h.noise(h.scale(ray, (70, 44, 344)), 1, 6, 0.594, 0.62)
    veil = h.remap(h.math("ADD", scud, h.math("MULTIPLY", field, 0.58)), 0.591, 0.891, 0.362, 1.0)
    # A ragged, optically thicker bank crosses the lunar face below its centre.
    cloud_height = h.math("SUBTRACT", dz, axis.z - 0.00063)
    drift = h.noise(h.scale(ray, (278, 117, 436)), 1, 6, 0.596, 0.82)
    offset = h.math("ADD", cloud_height, h.remap(drift, 0.297, 0.705, -0.0024, 0.0024))
    band = h.remap(h.math("ABSOLUTE", offset, 0), 0.00051, 0.0037, 0.119, 1)
    transmission = h.math(
        "MULTIPLY",
        h.remap(haze, 0.28, 1, 0.685, 0.89),
        h.remap(veil, 0.362, 1, 0.624, 1),
    )
    haze = h.math("MULTIPLY", transmission, band)
    lining = h.math("MULTIPLY", veil, halo(0.043, 2.316))
    cover = h.mix(lining, cover, (0.149, 0.114, 0.098), "ADD")
    disk = h.remap(dist, 0.00385, 0.00513, 1, 0)
    lunar = h.mix(
        h.remap(h.noise(ray, 278, 5), 0.298, 0.70),
        (0.531, 0.389, 0.263),
        (1.114, 0.843, 0.612),
    )
    cover = h.mix(h.remap(dz, -0.012, 0.066, 0.802, 0), cover, (0.122, 0.169, 0.244))
    # A short break between the passing rain front and the offshore stratus.
    # Only the thin, frayed cloud around the moon receives direct light.
    delta = h.remap(field, 0.134, 0.544, 0.053, 0.124)
    drift = h.noise(h.scale(ray, (13, 6, 62)), 1.1, 7, 0.57, 0.68)
    rainbank = h.remap(drift, 0.289, 0.689, 0.138, 0.389)
    night = h.math("ADD", delta, rainbank)
    night = h.math("ADD", night, h.math("MULTIPLY", halo(0.169, 2.725), 0.465))
    cover = h.scale(h.scale(cover, (0.91, 1.005, 1.066)), night)
    cover = h.mix(h.math("MULTIPLY", veil, halo(0.076, 3.15)), cover, (0.096, 0.114, 0.124), "ADD")
    threads = h.noise(h.scale(ray, (91, 63, 253)), 1, 5, 0.585, 0.411)
    wisps = h.remap(threads, 0.327, 0.654, 0.933, 0.493)
    cover = h.mix(halo(0.089, 1.9), cover, h.scale(cover, wisps))
    # Forward scattering by a thin layer of cloud falls off smoothly around the limb.
    corona = h.math("MULTIPLY", halo(0.032, 2.72), h.remap(veil, 0.35, 1, 0.51, 0.96))
    cover = h.mix(corona, cover, (0.052, 0.082, 0.126), "ADD")
    sky = h.mix(h.math("MULTIPLY", disk, haze), cover, h.scale(lunar, 0.852), "ADD")
    h.finish(h.emission(sky, 0.951))
    m = Mesh()
    m.panel(
        [
            (-1820, 2850, -360),
            (1820, 2850, -360),
            (1820, 2850, 1320),
            (-1820, 2850, 1320),
        ],
        h.a.name,
    )
    skywall = m.build("月出  /  eastern firmament", g)
    skywall.visible_shadow = skywall.visible_diffuse = skywall.visible_glossy = False
    skywall.visible_transmission = True
    # The off-axis dome illuminates the scene, independent of the visible sky.
    skywall.data.materials[0].cycles.emission_sampling = "NONE"
    w = D.worlds.new("Night rain  •  East China Sea")
    S.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    # An overcast dome. The brighter horizon is offshore, behind the cabin.
    # The sea supplies the lower hemisphere reflection. No shore-side softboxes.
    nodes, links = w.node_tree.nodes, w.node_tree.links
    normal = nodes.new("ShaderNodeTexCoord")
    normal.location = (-1090, 180)
    split = nodes.new("ShaderNodeSeparateXYZ")
    split.location = (-856, 180)
    links.new(normal.outputs["Generated"], split.inputs[0])

    def gradient(axis, x, y, a, b, row):
        t = nodes.new("ShaderNodeMapRange")
        t.location = (-645, row)
        links.new(split.outputs[axis], t.inputs[0])
        for i, q in enumerate((x, y, a, b)):
            t.inputs[i + 1].default_value = q
        return t

    # Sky radiance rises from the wet horizon towards the cloud deck.
    sky = gradient(2, -0.016, 0.691, 0.514, 1.554, 180)
    azimuth = gradient(1, -0.956, 0.951, 0.876, 1.09, -131)
    power = nodes.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.location = (-362, 118)
    links.new(sky.outputs[0], power.inputs[0])
    links.new(azimuth.outputs[0], power.inputs[1])
    bg.inputs[0].default_value = (0.14, 0.215, 0.286, 1)
    links.new(power.outputs[0], bg.inputs[1])
    # Wide angular spread of light from the opening in the low cloud over water.
    light(
        "Break in stratus",
        (-13.1, 101, 38.34),
        0.238,
        (0.692, 0.814, 0.997),
        g,
        "SUN",
        0.491,
        target=(0, 0, 6.35),
    )
    # Wet surfaces catch a narrow pale reflection of the gap above the headland.
    light(
        "Cloud reflection",
        (-25, 122, 31),
        0.179,
        (0.622, 0.811, 0.94),
        g,
        "SUN",
        0.167,
        target=(0, 10, 4.6),
    )
    # Silver glints in the remaining gap in the cloud.
    light(
        "Silver lining",
        V((0, 0, EYE)) + axis * 100,
        0.103,
        (0.726, 0.885, 1.0),
        g,
        "SUN",
        0.045,
        target=(0, 0, EYE),
    )
    mountains(g)


def mountains(g):
    # Overlapping weathered ridgelines. These are low hills across the passage.
    for n, (dist, base, lobes, c0, c1) in enumerate(
        [
            (
                1420,
                5,
                [
                    (-0.04, 38, 0.134),
                    (0.285, 22, 0.115),
                    (0.545, 18, 0.093),
                    (0.865, 39, 0.155),
                    (1.2, 36, 0.19),
                ],
                (0.103, 0.169, 0.262),
                (0.134, 0.196, 0.296),
            ),
            (
                364,
                2,
                [
                    (-0.06, 12, 0.201),
                    (0.136, 9.3, 0.077),
                    (0.484, 13.8, 0.325),
                    (0.732, 6.1, 0.080),
                    (0.99, 12, 0.104),
                ],
                (0.079, 0.136, 0.202),
                (0.124, 0.193, 0.292),
            ),
        ]
    ):
        h = Graph(f"Marine layer {n}")
        z = h.op("SeparateXYZ", h.point(), output=2)
        p = h.point()
        wind = h.noise(h.scale(p, (0.013, 0.016, 0.117)), 1, 6)
        folds = h.noise(h.scale(p, (0.033, 0.076, 0.029)), 1, 5)
        haze = h.remap(h.math("ADD", z, h.math("MULTIPLY", wind, 24)), 6, dist * 0.041, 1, 0.36)
        c = h.mix(haze, c0, c1)
        c = h.mix(h.remap(folds, 0.21, 0.71, 0.012, 0.099), c, (0.025, 0.052, 0.108))
        c = h.mix(h.remap(wind, 0.24, 0.752, 0.018, 0.241), c, (0.147, 0.218, 0.323))
        c = h.mix(0.754, c, (0.097, 0.139, 0.201))
        c = h.scale(h.scale(c, (0.788, 0.926, 1.1)), h.remap(wind, 0.3, 0.73, 0.213, 0.367))
        # Thin coastal fog softens and breaks the ridge rather than tracing its contour.
        transparent = h.remap(wind, 0.238, 0.682, 0.14, 0.61 if n == 0 else 0.724)
        # Below the mist, the low spine of the nearer island hides the horizon.
        if n == 1:
            transparent = h.math("MAXIMUM", transparent, h.remap(z, 4.7, 10.65, 1, 0.0))
        h.finish(h.op("MixShader", transparent, h.op("BsdfTransparent"), h.emission(c)))
        m = Mesh()
        rnd = random.Random(n + 315)
        shifts = [rnd.random() * tau for _ in range(11)]
        vs = []
        W = 1241
        for j in range(34):
            v = j / 33
            for i in range(W):
                u = i / (W - 1) * 1.65 - 0.325
                t = u + 0.134 * v
                z0 = base + sum(a * math.exp(-(((t - b) / r) ** 2)) for b, a, r in lobes)
                z0 *= 1 + sum(
                    (0.066 * 0.653**k) * sin((31 * 2.134**k) * t + q + sin(8.27 * v + q))
                    for k, q in enumerate(shifts)
                )
                z0 = (z0 + 1.633 * sin(35 * t + 5 * v) + rnd.uniform(0, 0.611)) * sin(
                    v * pi
                ) ** 0.819 * 0.749 - 1.85
                y = dist + v * dist * 0.116 + 4 * sin(23 * t + v) + sin(97 * u)
                vs.append(((u - 0.5) * dist * VFW, y, z0))
        m.add(vs, list(grid(vs, 34, W)), f"Marine layer {n}")
        hill = m.build(f"Islets  •  {dist} m", g)
        hill.visible_shadow = hill.visible_diffuse = False
        hill.data.materials[0].cycles.emission_sampling = "NONE"


def ground(x, y):
    return (
        4.91
        - 0.047 * y
        - 0.013 * (max(0, min(y, 18) - 8) ** 1.82)
        - 0.054 * max(0, y - 18)
        + (-0.349) * max(0, y - 33) ** 1.42
        + 0.095 * sin(x * 1.26 + y * 0.62)
        + 0.043 * sin(y * 1.54 - 0.3 * x)
        + 0.035 * cos(5.5 * x + y)
    )


def shore(g, sections):
    m = Mesh()
    verts = []
    for j in range(320):
        for i in range(145):
            x, y = (i - 72) * 0.14, (j - 14) * 0.14
            verts.append((x, y, ground(x, y)))
    m.add(verts, grid(verts, 320, 145), "Riparian")
    m.build("坡岸  /  high bank", g)
    sea = channel(g, SHIP, math.radians(HEADING), SPEED, sections)
    # The three directional lights stand in for breaks in the cloud over
    # the bank. Let the water pick up the dome and vessel without the extra discs.
    receivers = D.collections.new("Cloud breaks  /  shore and vessel")
    receivers.objects.link(sea)
    receivers.collection_objects[0].light_linking.link_state = "EXCLUDE"
    for o in S.objects:
        if o.type == "LIGHT" and o.data.type == "SUN":
            o.light_linking.receiver_collection = receivers
