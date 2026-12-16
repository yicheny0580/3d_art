"""Aperture, focus and sensor crop for two additional views of the same model."""

import math

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

NECK = Vector((0.004753, 0.025844, 0.251209))


def closeup(main, title, name, size, vignette, samples):
    scene = main.copy()
    scene.name = title
    old = main.camera
    (old_group,) = old.users_collection
    assert len(old_group.objects) == 1 and not old_group.children
    scene.collection.children.unlink(old_group)
    cameras = bpy.data.collections.new('01   |   ' + title)
    scene.collection.children.link(cameras)
    camera = old.copy()
    camera.data = old.data.copy()
    cameras.objects.link(camera)
    camera.name = name
    camera.data.name = '74.76 mm   /   ' + name
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = '//' + name + ' - Render.png'
    scene['Print'] = f'{size[0]} × {size[1]} | 16-bit sRGB'
    scene['Title'] = title
    scene.cycles.samples = samples
    (effect,) = scene.compositor_effects
    effect.node_group = effect.node_group.copy()
    tree = effect.node_group
    tree.name = '06:17 pm    /    ' + name
    (layers,) = (n for n in tree.nodes if n.type == 'R_LAYERS')
    layers.scene = scene
    tree.nodes['Math.001'].inputs[0].default_value = vignette
    return scene


def add_studies(main):
    # First Light is an off-axis window on the original film plane.
    px, py, depth = world_to_camera_view(main, main.camera, NECK)
    close = closeup(main, 'First Light   •   初光', 'First Light', (2048, 2048), -0.11, 264)
    lens = close.camera.data
    lens.dof.focus_distance = depth - 0.007
    lens.dof.aperture_fstop = 12.6
    zoom = 7.34
    lens.sensor_width /= zoom
    lens.shift_x = (px - 0.5) * zoom - 0.09
    lens.shift_y = (py - 0.5) * zoom * main.render.resolution_y / main.render.resolution_x + 0.212
    # For the underside, orbit the stem to avoid the shadow of the low flower.
    base = closeup(main, 'Involucre   •   花背', 'Involucre', (1920, 1600), -0.085, 236)
    camera = base.camera
    center = NECK + Vector((-0.0008, -0.0008, 0.00247))
    side = math.radians(-19.0)
    h = math.radians(-33.0)
    eye = Vector((math.sin(side) * math.cos(h), -math.cos(side) * math.cos(h), math.sin(h)))
    camera.location = center + eye * 0.343
    camera.rotation_euler = (-eye).to_track_quat('-Z', 'Y').to_euler()
    lens = camera.data
    lens.dof.aperture_fstop = 17.2
    lens.dof.focus_distance = 0.3391
    lens.sensor_width = 0.0246 * lens.lens / 0.343
    lens.shift_x = 0.033
    lens.shift_y = 0.008
    assert bpy.context.window.scene == main
