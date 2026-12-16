"""Make the camera edition from the packed scene for Bloom, Again v1.2.0."""
from pathlib import Path
import runpy
import bpy
from mathutils import Vector

folder = Path(__file__).resolve().parents[1]
target = folder / 'Bloom Again.blend'
scene = bpy.context.scene
camera = scene.camera
assert scene['Edition'] == 'bloom-again/v1.2.0'
assert camera.parent is None and camera.data.dof.focus_object is None
assert abs(camera.data.dof.focus_distance - .646) < 1e-6
assert (camera.location - Vector((.332, -.5335, .2789))).length < 1e-6
assert abs(camera.data.lens - 66.1) < 1e-4

# The approved proof used local +Z, directly away from the subject.
# Keep the same world-space plane of focus.
move = .025
camera.location += camera.matrix_world.to_quaternion() @ Vector((0., 0., move))
camera.data.dof.focus_distance += move
bpy.context.view_layer.update()
scene['Edition'] = 'bloom-again/v1.2.1'
notes = bpy.data.texts['READ ME  ·  第二次开花']
text = notes.as_string().replace('v1.2.0    窗缝里的余雨',
    'v1.2.1    窗缝里的余雨\n\n全幅相机沿镜头轴线后退 2.5 厘米，焦平面保持原位。灯光、材质及布景沿用 v1.2.0。')
text = text.replace('64.6 cm', '67.1 cm').replace('外部 studio 目录', '外部 ../petals/studio 目录')
text = text.replace('详见 studio/README.md', '详见 ../petals/studio/README.md')
portrait = runpy.run_path(str(folder / 'studio/iphone.py'))['add_portrait'](scene)
text = text.replace('相机焦距 66.1 mm', '全幅相机焦距 66.1 mm')
text = text.replace('02 至 02b', """切换到场景 iPhone   •   最后一滴 即可渲染 1980 × 4302 竖幅。
壁纸相机对焦 44.666 cm，光圈 f/24，合成器顶部渐变减光 1.14 档。
两幅共用布景和灯光，各有自己的相机和合成节点。修改花或窗会同时影响两幅作品。

02 至 02b""")
notes.from_string(text)
notes.cursor_set(0)
print('Camera position in cm', tuple(n * 100 for n in camera.location), flush=True)
print('Focus distance in cm', camera.data.dof.focus_distance * 100, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(target), relative_remap=True, compress=True, copy=True)
