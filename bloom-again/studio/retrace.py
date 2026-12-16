"""Refresh caustics in a separate copy of an edited Blender file."""

import os
import runpy
import subprocess
import tempfile
from pathlib import Path

import bpy

base = Path(__file__).resolve().parent
if not bpy.data.filepath:
    raise RuntimeError('Open the edited .blend first')
src = Path(bpy.data.filepath)
dst = src.with_stem(src.stem + ' - Light')
i = 1
while dst.exists() or dst.is_symlink():
    i += 1
    dst = src.with_stem(src.stem + ' - Light ' + str(i))

rays = int(os.getenv('RAYS', '54000000'))
sigma = float(os.getenv('SMOOTH', '1.12'))
if not (0 < rays < 2**31 - 9 and sigma > 0):
    raise ValueError('Expected a positive ray count and smoothing radius.')
trace = runpy.run_path(str(base / 'trace_scene.py'))['trace']
with tempfile.TemporaryDirectory() as folder:
    work = Path(folder).resolve()
    subprocess.run(
        [
            os.getenv('CXX', 'clang++'),
            '-std=c++17',
            '-O3',
            '-ffast-math',
            base / 'photons.cpp',
            '-o',
            work / 'trace',
        ],
        check=True,
    )
    trace(work, rays, sigma)
    for name in ['board.exr', 'return.exr']:
        old = bpy.data.images[name]
        im = bpy.data.images.load(str(work / 'maps' / name), check_existing=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pack()
        assert im.packed_file
        old.user_remap(im)
        bpy.data.images.remove(old)
        im.name = name
        im.filepath_raw = '//studio/maps/' + name
        im.packed_files[0].filepath = im.filepath_raw

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, copy=True, relative_remap=False)
print('Saved copy', dst)
