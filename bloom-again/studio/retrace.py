"""Run with the edited scene loaded to write a separate copy with updated caustics."""

import bpy, sys, math, os, tempfile
from pathlib import Path
import numpy as np
from mathutils import Vector

base = Path(__file__).resolve().parent
D = bpy.data
C = bpy.context
Z = Vector((0, 0, 1))
src = Path(bpy.data.filepath)
if not bpy.data.filepath:
    raise RuntimeError('Open the edited .blend first')
dst = src.with_stem(src.stem + ' - Light')
i = 1
while dst.exists():
    i += 1
    dst = src.with_stem(src.stem + ' - Light ' + str(i))


def option(key, value):
    return type(value)(os.getenv(key, 54000000 if key == 'RAYS' else value))


exec(compile((base / 'trace_scene.py').read_text(), 'trace_scene.py', 'exec'))
C.view_layer.update()
sun = D.objects['Sunbreak']
tumbler = next(o for o in D.objects if o.name.startswith('Mould-blown glass'))
GX, GY, _ = tumbler.matrix_world.translation * 100
WY = 12.5
direction = sun.matrix_world.to_quaternion() @ -Z
if direction.x <= 0 or direction.y <= 0:
    raise ValueError('Keep the sun behind the casement facing the wall')
old_dir = os.getcwd()
try:
    with tempfile.TemporaryDirectory() as folder:
        p = Path(folder)
        os.chdir(p)
        (p / 'maps').mkdir()
        (p / 'trace').symlink_to(base / 'trace')
        trace()
        for name in ['board.exr', 'return.exr']:
            old = D.images[name]
            im = D.images.load(str(p / 'maps' / name), check_existing=False)
            im.colorspace_settings.name = 'Non-Color'
            im.pack()
            assert im.packed_file
            old.user_remap(im)
            D.images.remove(old)
            im.name = name
            im.filepath_raw = '//studio/maps/' + name
            im.packed_files[0].filepath = im.filepath_raw
finally:
    os.chdir(old_dir)
C.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, copy=True, relative_remap=False)
print('Saved copy', dst)
