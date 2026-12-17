"""Build the editable master, then export evaluated geometry in metres to Mitsuba.
Blender -b --factory-startup -P build_stage.py
"""

import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector
from pathlib import Path
import sys
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import optics

D = json.loads((ROOT / "construction.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "One Light Missing  •  Optical stage"
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "MILLIMETERS"
scene.render.resolution_x = 3072
scene.render.resolution_y = 4096
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new("Black box")
scene.world.color = (0.015, 0.012, 0.009)
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
bpy.context.preferences.filepaths.save_version = 0


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


housing = collection("01   Porcelain plaster and slate")
glass = collection("02   Crystal    •    44 optical units")
rows = [collection("Row  " + str(i + 1), glass) for i in range(6)]
dark = collection("Quiet centre", glass)
lights = collection("03   Light and flags")
camset = collection("04   Photographic cameras")
M = {}


def material(name, rgb, metal=0.0, gloss=0.2, trans=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 0.4 if trans else 1.0)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1.0)
    shader.inputs["Roughness"].default_value = gloss
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["IOR"].default_value = 1.515
    shader.inputs["Transmission Weight"].default_value = trans
    M[name] = m
    return m


material("Optical crystal", (0.955, 0.981, 1), gloss=0.024, trans=1)
material("Diamond cut", (0.997, 0.991, 0.956), gloss=0.015, trans=0.965)
material("Polished heel", (0.91, 0.95, 0.99), gloss=0.047, trans=1)
material("Satin inscription", (0.86, 0.77, 0.59), gloss=0.44)
material("Anodized edge", (0.139, 0.098, 0.054), metal=0.87, gloss=0.20)
material("Reflector seat", (0.50, 0.47, 0.44), metal=1.0, gloss=0.09)
material("Black flag", (0.0008, 0.0006, 0.0005), gloss=0.88)
material("Lime plaster", (0.55, 0.51, 0.47), gloss=0.84)
material("Graphite stone", (0.046, 0.042, 0.041), gloss=0.16)


def put(o, col):
    col.objects.link(o)
    return o


def link(o, parent, loc):
    if parent:
        o.parent = parent
    o.location = loc
    return o


def mesh(
    name,
    vs,
    fs,
    tag,
    coll,
    parent=None,
    loc=(0, 0, 0),
    bevel=0.0,
    seg=3,
    edge="Diamond cut",
):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vs, [], fs)
    data.materials.append(M[tag])
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(data)
    bm.free()
    data.update()
    ob = link(put(bpy.data.objects.new(name, data), coll), parent, loc)
    if bevel > 0:
        data.materials.append(M[edge])
        mod = ob.modifiers.new("Ground and polished arris", "BEVEL")
        mod.width = bevel
        mod.segments = seg
        mod.limit_method = "ANGLE"
        mod.angle_limit = 0.12
        mod.material = 1
        mod.harden_normals = True
    return ob


def box(name, loc, size, tag, coll, parent=None, bevel=0, edge="Diamond cut"):
    x, y, z = [v / 2 for v in size]
    vs = [(a * x, b * y, c * z) for c in [-1, 1] for b in [-1, 1] for a in [-1, 1]]
    fs = [
        [0, 1, 3, 2],
        [4, 5, 7, 6],
        [0, 1, 5, 4],
        [2, 3, 7, 6],
        [0, 2, 6, 4],
        [1, 3, 7, 5],
    ]
    return mesh(name, vs, fs, tag, coll, parent, loc, bevel=bevel, edge=edge)


def wedge(name, section, ya, yb, col, parent):
    n = len(section)
    vs = [(x, y, z) for y in [ya, yb] for x, z in section]
    fs = [list(range(n)), list(range(n, n * 2))]
    fs += [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
    return mesh(name, vs, fs, "Optical crystal", col, parent, bevel=0.00125, seg=5)


def letter(label, outlines, x, y, z, dim, parent, col):
    c = bpy.data.curves.new(label, "CURVE")
    c.dimensions = "2D"
    c.resolution_u = 1
    c.fill_mode = "BOTH"
    c.extrude = 0.000021
    for line in outlines:
        if line[-1] == line[0]:
            line = line[:-1]
        if len(line) < 3:
            continue
        sp = c.splines.new("POLY")
        sp.points.add(len(line) - 1)
        sp.points.foreach_set(
            "co",
            np.array([(u * dim, v * dim, 0, 1) for u, v in line], dtype="f").ravel(),
        )
        sp.use_cyclic_u = True
    c.materials.append(M["Satin inscription"])
    obj = link(put(bpy.data.objects.new(label, c), col), parent, (x, y, z))
    obj.rotation_euler[0] = math.pi / 2
    return obj


material("Reflective face", (0.78, 0.77, 0.73), metal=1, gloss=0.042)
material("Recess", (0.043, 0.034, 0.022), metal=0.45, gloss=0.6)
panels = np.load(ROOT / "panels.npz")
recess = float(panels["depth"])


def make_panel(i, name, col, parent):
    data = bpy.data.meshes.new(name)
    data.from_pydata(
        panels["verts"][i].tolist(),
        [],
        np.vstack((panels["top"], panels["skirt"])).tolist(),
    )
    data.materials.append(M["Reflective face"])
    data.materials.append(M["Recess"])
    cut = len(panels["top"])
    for poly in data.polygons:
        poly.material_index = int(poly.index >= cut)
        poly.use_smooth = poly.index < cut
    data.update()
    ob = link(put(bpy.data.objects.new(name, data), col), parent, (0, 0, 0))
    ob["role"] = "relief"
    ob["curved faces"] = int(panels["n"]) ** 2


units = []
for i, (x, y, z, angle, w) in enumerate(D["layout"]):
    col = (
        dark
        if i == 43
        else rows[np.searchsorted([6, 13, 20, 28, 35, 43], i, side="right")]
    )
    token = D["names"][i]
    label = f"{i + 1:02d}   {token}"
    parent = put(bpy.data.objects.new(label, None), col)
    parent.location = (x, y, 0)
    parent.empty_display_type = "PLAIN_AXES"
    parent.empty_display_size = 0.007
    parent.rotation_euler[2] = angle
    tall = D["orientation"][i]
    high = (z + 0.014) * 1.145
    dx = w * 0.5
    pr = [(-dx, 0.00003), (dx, 0.00003), (dx, high), (0.90 * dx, high), (-dx, 0.0045)]
    if tall == -1:
        pr = [(-xx, h) for xx, h in pr[::-1]]
    body = wedge("Crown   " + label, pr, -0.067, 0.010, col, parent)
    dim = min(high * 0.469, 0.0275)
    letter(
        "Cut   " + label,
        D["glyphs"][i],
        tall * (dx * 0.535),
        -0.06707,
        high * 0.379,
        dim,
        parent,
        col,
    )
    make_panel(i, "Relief   " + label, col, parent)
    z -= recess
    box(
        "Heel   " + label,
        (0, 0.043, (z - 0.0021) * 0.5 + 0.00001),
        (0.098, 0.063, z - 0.00216),
        "Polished heel",
        col,
        parent,
        0.00085,
    )
    box(
        "Setting   " + label,
        (0, 0.043, z - 0.0018),
        (0.0977, 0.06295, 0.00068),
        "Anodized edge",
        col,
        parent,
        0.00023,
        edge="Anodized edge",
    )
    seat = box(
        "Mirror datum   " + label,
        (0, 0.043, z - 0.001465),
        (0.09481, 0.06242, 0.00003),
        "Reflector seat",
        col,
        parent,
    )
    seat["pitch multiplier"] = "0.0948 / N, 0.06241 / N m"
    seat["renderer"] = "Mitsuba 3 • smooth relief panels"
    units.append((parent, z, w, seat))
box(
    "Receiving plaster",
    (0, D["wall"] + 0.010, 1.749),
    (4.35, 0.02, 3.50),
    "Lime plaster",
    housing,
)
box(
    "Slab",
    (0, -1.255, -0.036),
    (4.5, 4.29, 0.072),
    "Graphite stone",
    housing,
    bevel=0.00048,
    edge="Graphite stone",
)
for i, sign in enumerate([-1, 1]):
    box(
        "Aperture blade " + str(i + 1),
        (0, D["key"][1] + 0.071 + sign * 0.37, 2.449),
        (1.0, 0.60, 0.001),
        "Black flag",
        lights,
    )
shutter = box(
    "Single eclipse • lift for reference",
    D["stop"],
    (0.048, 0.048, 0.00024),
    "Black flag",
    lights,
)
shutter["role"] = "loss"


def attach(name, kind, org, tgt, power, col, width, height=None):
    data = bpy.data.lights.new(name, kind)
    ob = put(bpy.data.objects.new(name, data), lights)
    ob.location = org
    ob.rotation_euler = (Vector(tgt) - Vector(org)).to_track_quat("-Z", "Y").to_euler()
    data.color = col
    data.energy = power
    if kind == "AREA":
        data.shape = "RECTANGLE"
        data.size = width
        data.size_y = height
    elif kind == "SPOT":
        data.spot_size = math.radians(48.46)
        data.spot_blend = 0.065
        data.shadow_soft_size = width * 0.5
    return ob


attach(
    "Primary illuminator",
    "SPOT",
    D["key"],
    (0, 0, 0),
    345,
    (1, 0.47, 0.16),
    2 * optics.SOURCE_RADIUS,
)
for key, p, t, w, h, power, colour in [
    ("North silk", (-1.46, -0.40, 0.75), (0, 0, 0.15), 0.45, 1.0, 11, (0.62, 0.73, 1)),
    ("Copper edge", (1.34, -0.24, 0.51), (0, 0, 0.21), 0.26, 0.78, 12, (1, 0.60, 0.22)),
    (
        "Long softbox",
        (-0.31, -0.82, 1.66),
        (0.0, 0.0, 0.0),
        1.31,
        0.069,
        7,
        (1, 0.85, 0.69),
    ),
    ("Pencil L", (-1.19, 0.48, 0.13), (0, 0, 0.1), 0.27, 0.026, 5, (1, 0.64, 0.32)),
    ("Pencil R", (1.23, 0.3, 0.21), (0, 0, 0.1), 0.41, 0.021, 4, (0.76, 0.89, 1)),
]:
    attach(key, "AREA", p, t, power, colour, w, h)


def camera(name, org, aim, fov):
    data = bpy.data.cameras.new(name)
    ob = put(bpy.data.objects.new(name, data), camset)
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.lens = 18 / math.tan(math.radians(fov) * 0.5)
    data.clip_start = 0.003
    data.clip_end = 150
    data.display_size = 0.14
    ob.location = org
    ob.rotation_euler = (Vector(aim) - Vector(org)).to_track_quat("-Z", "Y").to_euler()
    return ob


wall_cam, letter_cam = (
    camera(label, D["camera"], D["target"], D["fov"])
    for label in ("01   •   Wall", "02   •   梁")
)
for ob, focus in zip((wall_cam, letter_cam), optics.distances(D)):
    ob.data.dof.use_dof = True
    ob.data.dof.focus_distance = focus
    ob.data.dof.aperture_fstop = ob.data.lens * 0.001 / (2.0 * optics.PUPIL)
scene.camera = wall_cam
camera("Detail • glass edge", (0.21, -1.04, 0.195), (0, -0.56, 0.02), 39)
bpy.context.view_layer.update()


def export():
    deps = bpy.context.evaluated_depsgraph_get()
    arrays = defaultdict(list)
    anchors = []
    for obj in scene.objects:
        if obj.type not in ("CURVE", "MESH") or obj.get("role") == "relief":
            continue
        oe = obj.evaluated_get(deps)
        me = oe.to_mesh()
        me.calc_loop_triangles()
        verts = np.empty((len(me.vertices), 3), dtype="f")
        me.vertices.foreach_get("co", verts.ravel())
        m = np.array(obj.matrix_world)
        verts = verts @ m[:3, :3].T + m[:3, 3]
        for tri in me.loop_triangles:
            key = me.materials[tri.material_index].name
            if obj.get("role", "") == "loss":
                key = "Eclipse"
            arrays[key].append(verts[list(tri.vertices)])
        oe.to_mesh_clear()
    for ob, z, w, seat in units:
        m = ob.matrix_world
        a = math.atan2(m[1][0], m[0][0])
        anchors.append(
            [
                *m.translation[:2],
                seat.matrix_world.translation.z + 0.001465 + recess,
                a,
                w,
            ]
        )
    assert np.max(np.abs(np.array(anchors) - D["layout"])) < 1e-6
    out = {key: np.asarray(points, dtype="f") for key, points in arrays.items()}
    out["anchors"] = np.array(anchors)
    np.savez_compressed(ROOT / "stage.npz", **out)
    print("Mesh export:", [(key, len(a)) for key, a in out.items()])


export()
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == "VIEW_3D":
            sp = a.spaces.active
            sp.overlay.show_overlays = False
            sp.shading.color_type = "MATERIAL"
            sp.shading.light = "STUDIO"
            sp.shading.show_cavity = True
            sp.region_3d.view_perspective = "CAMERA"
            sp.region_3d.view_camera_zoom = 10
note = bpy.data.texts.new("READ ME  •  光路")
note.write(
    "少了一束光  /  双焦\n\n每件玻璃后面有一块反光板，名为 Relief。每块板有 36 个弧面。\n板的参数由 panels.py 生成。墙面留白，玻璃、反光板与灯组成装置。\n两台相机在同一机位，分别对焦墙面和字面。用 render.py 在 Mitsuba 中渲染。第 44 组『梁』被 Single eclipse 遮住主光。"
)
bpy.ops.wm.save_as_mainfile(
    filepath=str(ROOT.parent / "弧面光学装置.blend"), compress=True
)
