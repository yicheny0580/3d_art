# Make a self-contained native scene with editable collections
C.view_layer.update()
def recolour(mat):
    shades=[('Tangerine',(.83,.175,.021)),('Limewash',(.19,.287,.208)),('Stem',(.095,.17,.03)),('Soft hairs',(.282,.325,.144)),('Disc   •   claret',(.142,.031,.004)),('Disc',(.73,.305,.013)),('Pollen',(.958,.602,.03)),('Pinnae',(.035,.102,.022)),('Pinnate',(.058,.13,.018)),('Sepals',(.043,.154,.029)),('Torn',(.455,.37,.118)),('Glaziers',(.191,.163,.139)),('Rolled enamel',(.066,.105,.082)),('Old brass',(.314,.17,.067)),('Bronze',(.381,.238,.113)),('Folded steel',(.068,.097,.089)),('Black',(.014,.013,.011)),('Oxidised',(.038,.067,.049)),('Rubbed',(.124,.133,.12)),('Old drawn',(.116,.225,.272)),('Old sill',(.23,.138,.066)),('Pressed glass',(.21,.327,.35)),('Storm',(.35,.51,.58)),('Courtyard',(.085,.194,.201))]
    shade=next((rgb for k,rgb in shades if mat.name.startswith(k)),(.415,.531,.55))
    mat.diffuse_color=(*shade,1.)
for m in D.materials:recolour(m)
count=0
for o in list(D.objects):
    if o.type=='MESH':
        if not o.visible_camera:o.display_type='WIRE'
        if o.parent is None and o.location.length<.00001:
            centre=sum([V(v) for v in o.bound_box],V((0,0,0)))*.125
            o.data.transform(Matrix.Translation(-centre))
            o.location=centre
        count+=len(o.data.polygons)
    elif o.type=='LIGHT':
        if o.data.type=='SPOT':o.data.show_cone=False
C.view_layer.update()
# master controls at glass foot and at stem insertion
def join_control(name,loc,groupid,condition):
    parts=[o for o in list(D.objects) if o.type=='MESH' and condition(o)]
    c=next(c for c in D.collections if c.name.startswith(groupid))
    ctrl=D.objects.new(name,None);c.objects.link(ctrl);ctrl.location=V(loc)*.01
    ctrl.empty_display_type='CIRCLE';ctrl.empty_display_size=.043
    C.view_layer.update()
    for o in parts:
        o.parent=ctrl
        o.matrix_parent_inverse=ctrl.matrix_world.inverted()
    return ctrl
def inside(o,n):return o.users_collection[0].name.startswith(n)
ctrl_g=join_control('Move   •   Tumbler',(GX,GY,0),'03',lambda o:inside(o,'03') or o.name.startswith(('Running down',)))
ctrl_f=join_control('Move   •   Cosmos',(GX,GY,13.1),'05',lambda o:inside(o,'05 ') or (inside(o,'04') and not o.name.startswith('Fallen')) or o.name.startswith(('Still hanging','Drops on the ray florets','Oxygen on')))
for o in D.objects:
    if o.name.startswith(('Branches beyond','Leaves outside')):o.display_type='WIRE'
D.objects['Ray    03'].select_set(True)
C.view_layer.objects.active=D.objects['Ray    03']
S['Window opening (as lit)']='22.5 degrees outward'
S['Petal gauge']='Model estimate, see READ ME and text 03'
D.texts.new('03   ·   Cosmos   /   spectrum.json').write(open('spectrum.json',encoding='utf-8').read())
S['Title']='第二次开花  ·  Bloom, Again'
S['Mesh faces']=count
S['Edition']='bloom-again/v1.2.0'
S['Native strokes']=sum(s['strokes'] for s in stroke_log.values())
D.texts.new('01   ·   Sculpt   /   brush log.json').write(open('brushes.json',encoding='utf-8').read())
D.texts.new('02   ·   Sculpt   /   paths and brushes.txt').write(open('carve.py',encoding='utf-8').read())
S['Print']='4 × 5 | 3200 × 4000 | 16-bit sRGB'
S.render.filepath='//Bloom Again - Render.png'
notes=D.texts.new('READ ME  ·  第二次开花')
notes.write(open('note.txt',encoding='utf-8').read())
for screen in D.screens:
    for ar in screen.areas:
        if ar.type=='TEXT_EDITOR' and screen.name=='Scripting':ar.spaces.active.text=notes
        if ar.type=='VIEW_3D':
            v3=ar.spaces.active
            v3.clip_start=.002
            v3.region_3d.view_distance=.58
            v3.region_3d.view_location=(0.,0.,.147)
            v3.region_3d.view_rotation=camera.matrix_world.to_quaternion()
            v3.shading.type='SOLID';v3.shading.color_type='MATERIAL'
            v3.shading.show_cavity=True;v3.shading.cavity_type='WORLD'
            v3.shading.cavity_ridge_factor=1.1;v3.shading.cavity_valley_factor=1.1
            v3.shading.show_specular_highlight=True
            v3.overlay.show_overlays=False
            if screen.name=='Layout':
                v3.region_3d.view_perspective='CAMERA'
                v3.region_3d.view_camera_zoom=-3.
                v3.camera=camera
S.render.use_persistent_data=False
print('Faces',count,'objects',len(D.objects),'materials',len(D.materials),flush=True)
