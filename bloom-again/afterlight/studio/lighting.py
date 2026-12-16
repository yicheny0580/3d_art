"""Stage the older flower and solve the finite solar disc at the glass.
The v1.2.0 tracer operates within 26 cm of the glass, in centimetres.
Use an isolated folder so that its intermediate buffers never touch the archive.
"""

import math
import os
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

BASE = Path(__file__).resolve().parents[2] / 'petals' / 'studio'
D, C = bpy.data, bpy.context
Z = Vector((0, 0, 1))


def bend():
    # A rigid displacement preserves the sculpt, the closed rims and the dew.
    # Fade it into the upper stem well above the two leaves.
    shift = Vector((-0.0056, -0.009, -0.0072))
    for ob in C.scene.objects:
        if ob.users_collection[0].name.startswith('04') or ob.name.startswith(
            ('Pollen left by', 'Drops on the ray', 'Still hanging')
        ):
            ob.location += shift
        elif ob.name.startswith(('The bend', 'Pubescence')):
            data = np.empty(len(ob.data.vertices) * 3, 'f')
            ob.data.vertices.foreach_get('co', data)
            xyz = data.reshape(-1, 3)
            y = xyz[:, 1] + ob.matrix_world.translation.y
            weight = np.clip((0.025 - y) / 0.051, 0.0, 1.0)
            weight *= weight * (3.0 - 2.0 * weight)
            xyz += weight[:, None] * np.array(shift)
            ob.data.vertices.foreach_set('co', data)
            ob.data.update()
    D.objects['Sunbreak'].data.angle = math.radians(1.5)
    C.view_layer.update()


def bake(destination, rays=54000000):
    # Leaves and the original flower are included in the archived exporter.
    # The new shoot lies entirely above the solar paths entering the glass.
    glass = next(o for o in D.objects if o.name.startswith('Mould-blown glass'))
    gx, gy, _ = glass.matrix_world.translation * 100.0
    env = dict(
        C=C,
        D=D,
        Z=Z,
        GX=gx,
        GY=gy,
        WY=12.5,
        np=np,
        os=os,
        math=math,
        sun=D.objects['Sunbreak'],
        tumbler=glass,
        option=lambda name, default: rays if name == 'RAYS' else default,
    )
    path = BASE / 'trace_scene.py'
    exec(compile(path.read_text(), str(path), 'exec'), env)
    destination.mkdir(parents=True, exist_ok=True)
    previous = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            Path('maps').mkdir()
            Path('trace').symlink_to(BASE / 'trace')
            env['trace']()
            for name in ('board.exr', 'return.exr'):
                (destination / name).write_bytes((Path('maps') / name).read_bytes())
        finally:
            os.chdir(previous)


def replace_maps(folder):
    for name in ('board.exr', 'return.exr'):
        old = D.images[name]
        new = D.images.load(str(folder / name), check_existing=False)
        new.colorspace_settings.name = 'Non-Color'
        new.pack()
        assert new.packed_file and new.size[:] == (1024, 1024)
        old.user_remap(new)
        D.images.remove(old)
        new.name = name
        new.filepath = str(folder / name)


if __name__ == '__main__':
    assert Path(D.filepath).resolve() == BASE.parent / 'Bloom Again.blend'
    bend()
    bake(Path(__file__).resolve().parent / 'maps')
