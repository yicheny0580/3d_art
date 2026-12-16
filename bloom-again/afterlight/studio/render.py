"""Render the full exposure or take a separate close-up without saving camera edits."""

import argparse
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
camera = scene.camera
render = scene.render
parser = argparse.ArgumentParser()
parser.add_argument('--proof', action='store_true')
parser.add_argument('--close', action='store_true')
parser.add_argument('--output', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else [])

prefs = bpy.context.preferences.addons['cycles'].preferences
if 'METAL' in {item[0] for item in prefs.get_device_types(bpy.context)}:
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'METAL'
    if any(d.use for d in prefs.devices):
        scene.cycles.device = 'GPU'

if args.close:
    young = bpy.data.objects['Young receptacle']
    centre = young.matrix_world @ (sum(map(Vector, young.bound_box), Vector()) / 8)
    px, py, depth = world_to_camera_view(scene, camera, centre)
    lens = camera.data
    lens.dof.focus_distance = depth - 0.0042
    lens.dof.aperture_fstop = 9.5
    zoom = 7.45
    lens.sensor_width /= zoom
    lens.shift_x = (px - 0.5) * zoom - 0.098
    lens.shift_y = (py - 0.5) * zoom * render.resolution_y / render.resolution_x + 0.185
    render.resolution_x = render.resolution_y = 2048
    scene.compositor_effects[0].node_group.nodes['Math.001'].inputs[0].default_value = -0.11
if args.proof:
    render.resolution_percentage = 50 if args.close else 32
    render.image_settings.color_depth = '8'
    scene.cycles.samples = 72
    scene.cycles.adaptive_min_samples = 12
    scene.cycles.adaptive_threshold = 0.024

output = args.output or Path(__file__).resolve().parents[1] / (
    'First Light.png' if args.close else 'Bloom Again.png'
)
if args.proof and not args.output:
    parser.error('Choose a separate path for the proof with --output.')
render.filepath = str(output.resolve())
print(
    'Cycles',
    scene.cycles.device,
    scene.cycles.samples,
    camera.data.lens,
    camera.data.dof.focus_distance,
    flush=True,
)
bpy.ops.render.render(write_still=True)
