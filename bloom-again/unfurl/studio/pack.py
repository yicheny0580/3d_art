"""Record the native passes, keep all assets embedded and save a new edition."""

folder = HERE.parent
new_strokes = sum(item['strokes'] for item in stroke_book.values())
assert new_strokes == 259
S['Edition'] = 'bloom-again/v1.3.1'
S['Young head strokes'] = new_strokes
S['Native strokes'] = 200 + new_strokes
S['Mesh faces'] = sum(len(o.data.polygons) for o in S.objects if o.type == 'MESH')
S.render.filepath = '//Bloom Again - Render.png'
for image in D.images:
    if image.source == 'FILE':
        assert image.packed_file
        rel = '../afterlight' if image.name in ('return.exr', 'board.exr') else '../petals'
        path = '//' + rel + '/studio/maps/' + image.name
        image.filepath_raw = path
        image.packed_files[0].filepath = path
D.texts.new('04   ·   Involucre   /   passes.json').from_string((HERE / 'passes.json').read_text())
D.texts.new('05   ·   Involucre   /   carve.py').from_string((HERE / 'carve.py').read_text())
note = D.texts['READ ME  ·  第二次开花']
note.from_string((HERE / 'note.txt').read_text())
note.cursor_set(0)
S.cycles.samples = 320
S.cycles.adaptive_threshold = 0.010
S.cycles.adaptive_min_samples = 20
bpy.context.view_layer.update()
runpy.run_path(str(HERE / 'lenses.py'))['add_studies'](S)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(
    filepath=str(folder / 'Bloom Again.blend'), compress=True, relative_remap=False, copy=True
)
print(S['Edition'], S['Native strokes'], S['Mesh faces'])
