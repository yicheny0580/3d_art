"""Build 同枝 from the packed v1.2.0 master. All changes stay in this edition."""

import runpy
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix
from mathutils import Vector as V

STUDIO = Path(__file__).resolve().parent
EDITION = STUDIO.parent
light = runpy.run_path(str(STUDIO / 'lighting.py'))
BASE = light['BASE']
D = bpy.data
scene = bpy.context.scene
objects = D.objects
camera = scene.camera


def centre(name):
    obj = objects[name]
    return obj.matrix_world @ (sum(map(V, obj.bound_box), V()) / 8)


def shoot():
    bud = runpy.run_path(str(STUDIO / 'bud.py'))
    arrange = bud['library'](BASE)
    group = bud['make_bud'](BASE, (4.34, -2.36, 8.27), (-0.165, -0.396, 1.0), 1.56, 1.306)
    control = objects['Move   •   Cosmos']
    bpy.context.view_layer.update()
    for ob in group.objects:
        middle = sum(map(V, ob.bound_box), V()) / 8
        ob.data.transform(Matrix.Translation(-middle))
        ob.location = middle
        ob.parent = control
        ob.matrix_parent_inverse = control.matrix_world.inverted()
    # Preserve the spectrum-based parent material for both heads. Bias the
    # reflectance of the one that has already opened a little towards rust.
    old = objects['Ray    00'].active_material.copy()
    old.name = 'Sulphur cosmos   •   after the rain'
    for ob in scene.objects:
        if ob.name.startswith('Ray    '):
            ob.data.materials[0] = old
    tree = old.node_tree
    socket = tree.nodes['Principled BSDF'].inputs['Base Color']
    n = tree.nodes.new('ShaderNodeMixRGB')
    n.label = 'Ochre at dusk'
    n.blend_type = 'MULTIPLY'
    n.inputs[0].default_value = 1.0
    n.inputs[2].default_value = (1.07, 0.84 * 1.07, 0.76 * 1.07, 1.0)
    tree.links.new(socket.links[0].from_socket, n.inputs[1])
    tree.links.new(n.outputs[0], socket)
    arrange(tree)
    bpy.context.view_layer.update()
    return arrange


def penumbra():
    # Draw two shadow flags in coordinates of the return wall (cm), then
    # move the flags outdoors along the light axis (m). The angular diameter
    # of the sun sets the penumbra. Neither flag encodes a flower silhouette.
    sun = objects['Sunbreak']
    direction = sun.matrix_world.to_quaternion() @ V((0, 0, -1))

    def flag(name, points, distance):
        model = D.meshes.new(name)
        corners = [V((x * 0.01, 0.125, z * 0.01)) - direction * distance for x, z in points]
        origin = sum(corners, V()) / len(corners)
        model.from_pydata([p - origin for p in corners], [], [tuple(range(len(points)))])
        model.materials.append(D.materials['Sepals'])
        obj = D.objects.new(name, model)
        obj.location = origin
        sun.users_collection[0].objects.link(obj)
        obj.visible_camera = obj.visible_transmission = False
        obj.visible_glossy = obj.visible_diffuse = False
        obj.visible_shadow = True
        obj.display_type = 'WIRE'

    def edge(x):
        return (
            24.04
            - 0.975 * x
            + 0.175 * sin(1.58 * x + 1.1)
            + 0.114 * sin(3.2 * x)
            + 0.273 * sin(0.54 * x + 1)
        )

    limb = [(x, edge(x)) for x in np.arange(-25.0, 13.32, 0.06)]
    flag(
        'Across the lane   •   lower branch',
        limb + [(13.33, 10.84), (4.0, 12.9), (-24.0, 15.7)],
        1.88,
    )
    flag(
        'Across the lane   •   canopy',
        [(-31, 27), (4, 29), (17, 22.5), (35, 20), (45, 75), (-33, 71)],
        1.88 * 1.3,
    )
    # Keep unused elements editable, but absent in both the viewport and render.
    for obj in scene.objects:
        if obj.name.startswith(
            (
                'Lamp',
                'Top binding',
                'Lower binding',
                'Spun brass',
                'Brass socket',
                'Lit stem',
                'Fallen   13',
                'The elm   •   a gap',
                'Linden   /   across the lane',
            )
        ):
            obj.hide_render = obj.hide_viewport = True
        if obj.type == 'LIGHT' and obj.data.type == 'AREA':
            obj.data.energy *= 0.914


def plaster():
    # Move the flaking layer sideways by 18 mm, without moving the plaster
    # underneath or the world-space caustic. Apply the same shift and reduced
    # relief to the thin finish and the scratch coat behind its chipped edges.
    library = {}
    source = (BASE / 'surfaces.py').read_text()
    exec(source[source.index('def readheight') : source.index('def lip')], library)
    image = D.images['peeling_painted_wall_disp.jpg']
    w, h = image.size
    flat = np.empty(w * h * 4, 'f')
    image.pixels.foreach_get(flat)
    values = flat.reshape(h, w, 4)[:, :, 0].copy()
    amount, offset = 0.447, 0.659

    def depth(x, z, origin):
        d = library['readheight'](values, 1.05 * x + origin, 1.05 * z + 0.456)
        return np.clip(2.13 * (d - 0.526), -0.132, 0.089) * 0.01

    for name in ('Limewash  •  cupped edges', 'Render scratch coat'):
        ob = objects[name]
        points = np.empty(len(ob.data.vertices) * 3, 'f')
        ob.data.vertices.foreach_get('co', points)
        x, _, z = (points.reshape(-1, 3) + np.array(ob.matrix_world.translation)).T
        points[1::3] += depth(x, z, 0.64) - amount * depth(x, z, offset)
        ob.data.vertices.foreach_set('co', points)
        ob.data.update()
    nodes = objects['Limewash  •  cupped edges'].active_material.node_tree.nodes
    nodes['Math.019'].inputs[1].default_value = offset
    nodes['Bump.003'].inputs['Strength'].default_value *= amount + 0.12
    nodes['Math.025'].inputs[1].default_value *= 0.72
    nodes['Mix (Legacy).005'].inputs[0].default_value = 0.68
    bpy.context.view_layer.update()


def chalk(arrange):
    for key in ('Old sill', 'Limewash'):
        m = next(m for m in D.materials if m.name.startswith(key))
        bsdf = m.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Emission Strength'].default_value *= 0.84
    wall = objects['Limewash  •  cupped edges'].active_material.node_tree
    for n in wall.nodes:
        if n.type == 'BUMP':
            n.inputs['Strength'].default_value *= 0.77
    surface = wall.nodes['Principled BSDF'].inputs['Base Color']
    veil = wall.nodes.new('ShaderNodeMixRGB')
    veil.label = 'Powdered lime'
    veil.inputs[0].default_value = 0.102
    veil.inputs[2].default_value = (0.126, 0.156, 0.123, 1.0)
    wall.links.new(surface.links[0].from_socket, veil.inputs[1])
    wall.links.new(veil.outputs[0], surface)
    wall.links.new(veil.outputs[0], wall.nodes['Mix (Legacy).009'].inputs[2])
    arrange(wall)


def photography():
    angle = radians(34.96)
    target = V((1.68, 0.0, 15.86))
    position = V((target.x + 70.65 * sin(angle), -70.65 * cos(angle), 27.09))
    camera.location = position * 0.01
    camera.rotation_euler = (target - position).to_track_quat('-Z', 'Y').to_euler()
    lens = camera.data
    lens.sensor_fit = 'HORIZONTAL'
    lens.sensor_width = 36.0
    lens.lens = 36 * (position - target).length / 34.45
    camera.users_collection[0].name = '01   |   After rain   •   74.76 mm'
    render = scene.render
    render.resolution_x, render.resolution_y = 3584, 4096
    render.resolution_percentage = 100
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '16'
    render.filepath = '//Bloom Again - Render.png'
    bpy.context.view_layer.update()
    lens.dof.use_dof = True
    lens.dof.aperture_fstop = 4.35
    # The plane crosses the old disc and the leading edges of the younger rays.
    lens.dof.focus_distance = 0.7235
    for name in ('Receptacle', 'Young receptacle'):
        pos = world_to_camera_view(scene, camera, centre(name))
        print(name, 'depth (mm)', round(pos.z * 1000, 3), flush=True)
    scene.cycles.samples = 320
    scene.cycles.adaptive_min_samples = 20
    scene.cycles.adaptive_threshold = 0.010
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.168
    nodes = scene.compositor_effects[0].node_group.nodes
    nodes['Math.001'].inputs[0].default_value = -0.256
    nodes['Filter'].inputs[1].default_value = 0.0
    nodes['Filter'].label = 'Acutance   •   off'
    nodes['Hue/Saturation/Value'].inputs['Saturation'].default_value = 1.004
    nodes['Glare'].inputs['Strength'].default_value = 0.216
    fog = nodes['Glare.001']
    fog.inputs['Strength'].default_value = 0.109
    fog.inputs['Threshold'].default_value = 1.56
    fog.inputs['Smoothness'].default_value = 0.62
    nodes['Lens Distortion'].inputs['Dispersion'].default_value = 0.002
    nodes['Math.003'].inputs[0].default_value = 0.134
    nodes['Math.004'].inputs[0].default_value = 0.933


def save():
    scene['Title'] = '第二次开花 · 同枝   /   Bloom, Again'
    scene['Edition'] = 'bloom-again/v1.3.0'
    scene['Print'] = '7 × 8 | 3584 × 4096 | 16-bit sRGB'
    scene['Mesh faces'] = sum(len(o.data.polygons) for o in scene.objects if o.type == 'MESH')
    notes = D.texts['READ ME  ·  第二次开花']
    notes.from_string((STUDIO / 'note.txt').read_text())
    notes.cursor_set(0)
    for image in D.images:
        if image.source == 'FILE':
            assert image.packed_file
            prefix = (
                '//studio/maps/'
                if image.name in ('board.exr', 'return.exr')
                else '//../petals/studio/maps/'
            )
            image.filepath_raw = prefix + image.name
            image.packed_files[0].filepath = prefix + image.name
    for screen in D.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_rotation = camera.matrix_world.to_quaternion()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(EDITION / 'Bloom Again.blend'), compress=True, relative_remap=False, copy=True
    )


if __name__ == '__main__':
    assert Path(D.filepath).resolve() == BASE.parent / 'Bloom Again.blend'
    assert scene['Edition'] == 'bloom-again/v1.2.0'
    light['bend']()
    light['replace_maps'](STUDIO / 'maps')
    layout = shoot()
    penumbra()
    chalk(layout)
    plaster()
    photography()
    if '--proof' not in sys.argv:
        save()
