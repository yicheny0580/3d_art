"""Render the print or iPhone photograph from the saved, packed camera edition."""
import sys
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if args not in ([], ['print'], ['iphone']):
    raise ValueError('Choose print or iphone')
phone = args == ['iphone']
scene = bpy.data.scenes['iPhone   •   最后一滴' if phone else 'Bloom, Again   •   第二次开花']
render = scene.render
assert scene['Edition'] == 'bloom-again/v1.2.1'
assert abs(scene.camera.data.dof.focus_distance - (.44666 if phone else .671)) < 1e-6
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (
    (1980, 4302, 100) if phone else (3200, 4000, 100))
assert render.image_settings.color_depth == '16' and render.image_settings.file_format == 'PNG'
assert not render.use_border and render.engine == 'CYCLES'
images = [i for i in bpy.data.images if i.source == 'FILE']
assert len(images) == 13 and all(i.packed_file for i in images)

prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'
prefs.refresh_devices()
for device in prefs.devices:
    device.use = device.type == 'METAL'
scene.cycles.device = 'GPU' if any(d.use for d in prefs.devices) else 'CPU'
filename = 'iPhone.png' if phone else 'Bloom Again.png'
render.filepath = str(Path(__file__).resolve().parents[1] / filename)
print('Rendering', scene.name, bpy.data.filepath, scene.cycles.device, scene.cycles.samples, flush=True)
bpy.ops.render.render(scene=scene.name, write_still=True)
