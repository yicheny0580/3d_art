"""Render the full exposure or take a separate close-up without saving camera edits."""

import argparse
import sys
from pathlib import Path

import bpy

parser = argparse.ArgumentParser()
parser.add_argument('--proof', action='store_true')
choice = parser.add_mutually_exclusive_group()
choice.add_argument('--close', action='store_true')
choice.add_argument('--base', action='store_true')
parser.add_argument('--output', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else [])

scene = bpy.data.scenes['Bloom, Again   •   第二次开花']
if args.close:
    scene = bpy.data.scenes['First Light   •   初光']
elif args.base:
    scene = bpy.data.scenes['Involucre   •   花背']
assert scene['Edition'] == 'bloom-again/v1.3.1'
camera = scene.camera
render = scene.render
prefs = bpy.context.preferences.addons['cycles'].preferences
if 'METAL' in {item[0] for item in prefs.get_device_types(bpy.context)}:
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'METAL'
    if any(d.use for d in prefs.devices):
        scene.cycles.device = 'GPU'

if args.proof:
    render.resolution_percentage = 42 if args.close or args.base else 32
    render.image_settings.color_depth = '8'
    scene.cycles.samples = 35
    scene.cycles.adaptive_min_samples = 12
    scene.cycles.adaptive_threshold = 0.043

output = args.output or Path(__file__).resolve().parents[1] / (
    'First Light.png' if args.close else 'Involucre.png' if args.base else 'Bloom Again.png'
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
bpy.ops.render.render(scene=scene.name, write_still=True)
