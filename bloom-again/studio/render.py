"""Render the main camera without saving changes to the scene."""

import argparse
import sys
import runpy
from pathlib import Path

import bpy

parser = argparse.ArgumentParser()
parser.add_argument(
    '--watercolor',
    '--anime',
    action='store_true',
    help='Apply the watercolor materials and compositor in memory',
)
parser.add_argument('--proof', action='store_true')
parser.add_argument('--output', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else [])

scene = bpy.data.scenes['Bloom, Again   •   第二次开花']
assert len(bpy.data.scenes) == len(bpy.data.cameras) == 1
assert scene['Edition'] == 'bloom-again/v1.3.2'
camera = scene.camera
render = scene.render
render.use_stamp_filename = False
prefs = bpy.context.preferences.addons['cycles'].preferences
if 'METAL' in {item[0] for item in prefs.get_device_types(bpy.context)}:
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'METAL'
    if any(d.use for d in prefs.devices):
        scene.cycles.device = 'GPU'

if args.watercolor:
    runpy.run_path(str(Path(__file__).with_name('anime.py')))['apply'](proof=args.proof)

if args.proof:
    render.resolution_percentage = 32
    render.image_settings.color_depth = '8'
    scene.cycles.samples = 20 if args.watercolor else 35
    scene.cycles.adaptive_min_samples = 12
    scene.cycles.adaptive_threshold = 0.043

suffix = 'Watercolor Render' if args.watercolor else 'Render'
output = args.output or Path(bpy.data.filepath).with_name(f'Bloom Again - {suffix}.png')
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
