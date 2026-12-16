# Make a self-contained native scene with editable collections
C.view_layer.update()
def recolour(mat):
    shades=[('Tangerine',(.83,.175,.021)),('Limewash',(.19,.287,.208)),('Stem',(.095,.17,.03)),('Soft hairs',(.282,.325,.144)),('Disc',(.73,.305,.013)),('Pollen',(.958,.602,.03)),('Pinnae',(.035,.102,.022)),('Pinnate',(.058,.13,.018)),('Sepals',(.043,.154,.029)),('Torn',(.455,.37,.118)),('Ivory',(.47,.38,.25)),('Black',(.014,.013,.011)),('Oxidised',(.038,.067,.049)),('Rubbed',(.124,.133,.12)),('Old drawn',(.116,.225,.272)),('Rain on',(.43,.415,.313)),('Pressed glass',(.21,.327,.35)),('Storm',(.35,.51,.58)),('Courtyard',(.085,.194,.201))]
    shade=next((rgb for k,rgb in shades if mat.name.startswith(k)),(.415,.531,.55))
    mat.diffuse_color=(*shade,1.)
for m in D.materials:recolour(m)
count=0
for o in list(D.objects):
    if o.type=='MESH':
        if not o.visible_camera:o.display_type='WIRE'
        if o.location.length<.00001:
            centre=sum([V(v) for v in o.bound_box],V((0,0,0)))*.125
            o.data.transform(Matrix.Translation(-centre))
            o.location=centre
        count+=len(o.data.polygons)
    elif o.type=='LIGHT':
        if o.data.type in ('SUN','SPOT','POINT'):o.data.shadow_soft_size if False else None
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
ctrl_g=join_control('Move   •   Tumbler',(GX,GY,0),'03',lambda o:inside(o,'03') or o.name.startswith(('Running down','Oxygen on')))
ctrl_f=join_control('Move   •   Cosmos',(-1.4,-1.,13.1),'05',lambda o:inside(o,'05') or (inside(o,'04') and not o.name.startswith('Fallen')) or o.name.startswith(('Still hanging','Drops on the ray florets')))
D.objects['Ray    03'].select_set(True)
C.view_layer.objects.active=D.objects['Ray    03']
S['Title']='第二次开花  ·  Bloom, Again'
S['Mesh faces']=count
S['Print']='4 × 5 | 3200 × 4000 | 16-bit sRGB'
S.render.filepath='//Bloom Again - Render.png'
notes=D.texts.new('READ ME  ·  第二次开花')
notes.write('''第二次开花    /    BLOOM, AGAIN

暴雨过后，花茎折了。最后一缕夕阳在墙上开了花。

按 F12 渲染，数字键盘 0 进入相机视角。文件中的模型、材质、投光贴图和合成节点均可编辑。
画面按固定机位布景。玻璃、杯内水面和水珠使用折射材质。墙上花形和窗台光斑采用程序生成的焦散贴图投光。
灯光组 08 里的 II 控制墙上花影，I 控制窗台光斑，III 控制杯后的散光。
独立调节这三盏灯的功率可以改变光斑强弱。灯光角度按当前玻璃杯和墙的位置设计，移动它们后要重新对光。
静物模型为厘米尺度，1 个 Blender 单位为 1 米。

F12 renders the portrait in Cycles. All external maps are packed.
Collections 03–05 contain the tumbler, corolla, and stem. The empties move the two main subjects.
The flower of light is a directed optical effect. The three spot lamps in collection 08 project
procedural caustic fields. Use their power to adjust the light on stone, plaster and behind the glass.
The distant reflections and the courtyard are staged for this lens. The Compositing workspace
contains the lens falloff, chromatic dispersion, highlight diffusion, and fine grain.
''')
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
