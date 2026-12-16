"""Trace the extra sunlight reaching the wall and the sill via the glass.

The standalone solver reads and writes maps/*.bin relative to its own
working directory. All Blender paths are absolute.
"""

import math
import subprocess

import bpy
import numpy as np
from mathutils import Vector


def export_meshes(path, tumbler):
    data = []
    for o in bpy.data.objects:
        cast = o.users_collection[0].name.startswith('03')
        if not cast and not o.name.startswith(
            (
                'The bend',
                'Foot',
                'Masonry',
                'Casement',
                'Outer lip',
                'Bedding',
                'Stay',
                'Glazing compound',
                'Hinge',
                'Rebate',
                'Rubber',
                'Glazing bed',
                'Putty',
                'Green veins',
                'Leaflet',
                'Ray    ',
                'Calyx',
                'Bract',
            )
        ):
            continue
        # Use the continuous steel directly below the corrosion and the water film.
        if 'paint skin' in o.name or o.name.startswith(
            (
                'Foot  •  concave',
                'Foot  •  washed',
                'Foot  •  grit',
                'Foot  •  black',
                'Foot  •  small',
            )
        ):
            continue
        m = o.data
        if o.type != 'MESH':
            continue
        n = len(m.vertices)
        v = np.empty(n * 3, 'f')
        norm = np.empty_like(v)
        m.vertices.foreach_get('co', v)
        m.vertices.foreach_get('normal', norm)
        trs = np.array(o.matrix_world, dtype='f')
        v = (v.reshape(-1, 3) @ trs[:3, :3].T + trs[:3, 3]) * 100.0
        norm = norm.reshape(-1, 3) @ trs[:3, :3].T
        m.calc_loop_triangles()
        nt = len(m.loop_triangles)
        idx = np.empty(3 * nt, 'i')
        m.loop_triangles.foreach_get('vertices', idx)
        ior = np.zeros(nt, 'f')
        if cast:
            mi = np.empty(nt, 'i')
            m.loop_triangles.foreach_get('material_index', mi)
            ior[:] = np.where(mi == 0, 1.516, 1.516 / 1.333) if o == tumbler else 1.333
        data.append(np.c_[v[idx].reshape(nt, 9), norm[idx].reshape(nt, 9), ior])
    triangles = np.concatenate(data).astype('f')
    with path.open('wb') as f:
        np.array([len(triangles)], dtype='i').tofile(f)
        triangles.tofile(f)


def trace(folder, rays, sigma):
    bpy.context.view_layer.update()
    sun = bpy.data.objects['Sunbreak']
    tumbler = next(o for o in bpy.data.objects if o.name.startswith('Mould-blown glass'))
    x, y, _ = tumbler.matrix_world.translation * 100
    wall_y = 12.5  # cm
    direction = sun.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    if direction.x <= 0 or direction.y <= 0:
        raise ValueError('Keep the sun behind the casement facing the wall')
    maps = folder / 'maps'
    maps.mkdir()
    export_meshes(maps / 'rays.bin', tumbler)
    argv = [
        x,
        y,
        wall_y,
        direction.y / direction.x,
        direction.z / direction.x,
        rays,
        math.degrees(sun.data.angle),
    ]
    print('Path tracing:', argv, flush=True)
    subprocess.run([folder / 'trace', *map(str, argv)], cwd=folder, check=True)
    irradiance = np.fromfile(maps / 'irradiance.bin', dtype='f').reshape(2, 1024, 1024)
    # Preserve the original reconstruction kernel and its order of operations.
    rr = int(3 * sigma) + 1
    h = np.arange(-rr, rr + 1)
    g = np.exp(-h * h / (2 * sigma * sigma)).astype('f')
    g /= g.sum()
    for field, stem in zip(irradiance, ['return', 'board']):
        for k in [0, 1]:
            field = sum(v * np.roll(field, i - rr, k) for i, v in enumerate(g))
        print(stem, np.percentile(field, [50, 70, 95, 98, 99, 99.8, 100]), flush=True)
        img = bpy.data.images.new(stem, 1024, 1024, float_buffer=True, alpha=False)
        img.colorspace_settings.name = 'Non-Color'
        img.pixels.foreach_set(np.dstack((field, field, field, np.ones_like(field))).ravel())
        img.file_format = 'OPEN_EXR'
        img.filepath_raw = str(maps / (stem + '.exr'))
        img.save()
        bpy.data.images.remove(img)
