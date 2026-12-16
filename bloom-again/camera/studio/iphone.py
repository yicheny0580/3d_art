"""Second camera and an independent compositor for the vertical close-up."""
import math

import bpy
from mathutils import Vector


def graduated_filter(tree):
    """Taper exposure over the sky at the top of the portrait, ahead of bloom."""
    uv = next(n for n in tree.nodes if n.label == 'Optical axis').outputs[1]
    exposure = next(n for n in tree.nodes if n.label == 'Peripheral illumination').inputs[1]
    falloff = exposure.links[0].from_socket

    height = tree.nodes.new('ShaderNodeSeparateXYZ')
    height.location = (-4350, -190)
    height.label = 'Height in frame'
    tree.links.new(uv, height.inputs[0])
    grad = tree.nodes.new('ShaderNodeMapRange')
    grad.location = (-4040, -190)
    grad.width = 210
    grad.label = 'Soft grad   ·   −1.14 EV'
    grad.interpolation_type = 'SMOOTHSTEP'
    tree.links.new(height.outputs[1], grad.inputs[0])
    for i, value in enumerate((.606, .904, 0., -1.14), 1):
        grad.inputs[i].default_value = value

    adjust = tree.nodes.new('ShaderNodeMath')
    adjust.operation = 'ADD'
    adjust.location = (-3110, -190)
    adjust.label = 'Falloff + grad'
    tree.links.new(falloff, adjust.inputs[0])
    tree.links.new(grad.outputs[0], adjust.inputs[1])
    tree.links.new(adjust.outputs[0], exposure)


def add_portrait(main):
    # Share all objects except the camera. Each scene owns its own output settings.
    phone = main.copy()
    phone.name = 'iPhone   •   最后一滴'
    old = main.camera
    group, = old.users_collection
    assert len(group.objects) == 1 and not group.children
    phone.collection.children.unlink(group)
    cameras = bpy.data.collections.new('01   |   iPhone  ·  66.1 mm')
    phone.collection.children.link(cameras)
    camera = old.copy()
    camera.data = old.data.copy()
    cameras.objects.link(camera)
    camera.name = 'Last Drop'
    phone.camera = camera
    lens = camera.data
    lens.name = 'Rain study   ·   f/24'
    render = phone.render
    render.resolution_x, render.resolution_y = 1980, 4302
    render.filepath = '//iPhone - Render.png'

    # Orbit the centre of the receptacle. The hanging drop sits about 3.2 mm
    # in front of this reference point along the final optical axis.
    flower = main.objects['Receptacle']
    centre = flower.matrix_world @ (sum(map(Vector, flower.bound_box), Vector((0., 0., 0.))) / 8)
    axis = old.location - centre
    angle = math.atan2(axis.x, -axis.y) + math.radians(23.01)
    elevation = math.asin(axis.z / axis.length) - math.radians(6.68)
    direction = Vector((math.sin(angle)*math.cos(elevation),
                        -math.cos(angle)*math.cos(elevation), math.sin(elevation)))
    distance = .45
    camera.location = centre + direction * distance
    camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    lens.sensor_fit = 'HORIZONTAL'
    lens.sensor_width = lens.lens * .0529 / distance
    lens.shift_x, lens.shift_y = .5 - .512, (.524 - .5) * 239 / 110
    lens.dof.focus_distance = distance - .00334
    lens.dof.aperture_fstop = 24.0

    effect, = phone.compositor_effects
    effect.node_group = effect.node_group.copy()
    tree = effect.node_group
    tree.name = '06:17 pm    /    Last Drop'
    layers, = (n for n in tree.nodes if n.type == 'R_LAYERS')
    layers.scene = phone
    graduated_filter(tree)
    phone.cycles.samples = 320
    phone.cycles.adaptive_threshold = .009
    phone.cycles.adaptive_min_samples = 32
    assert phone.compositor_effects[0].node_group != main.compositor_effects[0].node_group
    assert main.camera == old and main.render.resolution_x == 3200
    assert bpy.context.window.scene == main
    return phone
