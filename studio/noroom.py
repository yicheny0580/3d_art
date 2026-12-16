"""Reference image rendered from the saved project. Keep the courtyard and window, remove the indoor set."""
import bpy
from pathlib import Path
S=bpy.context.scene;D=bpy.data
room=next(c for c in D.collections if c.name.startswith('07b'))
room.hide_render=True
S.render.resolution_percentage=43
S.render.image_settings.color_depth='8'
S.render.filepath=str(Path(__file__).resolve().parent/'tests'/'court-only.png')
S.cycles.device='CPU';S.cycles.samples=36;S.cycles.adaptive_threshold=.057;S.cycles.adaptive_min_samples=10
print('Excluded',room.name,len(room.objects),flush=True)
bpy.ops.render.render(write_still=True)
