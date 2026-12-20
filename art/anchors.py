"""Blender-only guides. The export script reads the world transforms of these empties."""
import bpy,json,math
from mathutils import Vector
from pathlib import Path
LABELS={"props":"89  INTERACTION  •  fuel and caches","barriers":"90  COLLISION  •  volumes","gears":"91  MISSIONS  •  gears","supplies":"92  SUPPLIES  •  caches","rooms":"93  CUTAWAYS  •  roof zones","lights":"94  LIGHTS  •  anchors","steam":"95  FX  •  steam and fires","exits":"96  FERRY  •  gate","defence":"97  DEFENCE  •  arena origin","start":"98  SPAWN  •  player"}
def make_guides(data):
    from studio import empty,group,scene
    for key,cname in LABELS.items():
        layer=group(cname)
        layer.hide_render=True
        for i,row in enumerate([data[key]] if key in ('start','defence') else data[key]):
            x,y=row[:2]
            rot,z=0,.07
            shape,scale='SPHERE',(.61,.61,.61)
            if key in ('gears','supplies','rooms','props'):
                x,y=row[1:3]
            if key=='props':
                shape='CUBE' if row[0] else 'CIRCLE'
                z=.65
                rot=row[3]
                scale=(.57,.45,.632) if row[0] else (.43,.43,.651)
            if key=='barriers':
                z=row[5]/2
                rot=row[4]
                shape,scale='CUBE',(row[2]*.5,row[3]*.5,z)
            if key=='rooms':
                shape,scale='CUBE',(row[3]*.5,row[4]*.5,2.3)
                z=2.3
            if key=='exits':shape,scale='CIRCLE',(4.52,4.52,4.52)
            if key in ('gears','supplies'):
                shape='SPHERE' if key=='gears' else 'CUBE'
                scale=(.76,.76,.76) if key=='gears' else (.52,.36,.34)
                z=1 if key=='gears' else .43
            if key in ('lights','steam'):
                z=row[2]
                shape='PLAIN_AXES' if key=='lights' else 'CONE'
            name=key.upper()+' %03d'%i
            if key=='gears':name+='  |  District %02d'%(row[0]+1)
            if key=='supplies':name+='  |  '+['Aid','Shells','Rotary'][row[0]]
            obj=empty(name,(x,y,z),rot,coll=cname)
            obj['anchor_type']=key
            obj['ordinal']=i
            obj.empty_display_type=shape
            obj.empty_display_size=1.
            obj.scale=scale
            obj.hide_render=True
            obj.show_in_front=True
            if key in ('rooms','gears','supplies','props'):obj['slot']=row[0]
            if key=='steam':obj['effect']=row[3]
            if key=='lights':
                for attr,value in zip(('tint','power','radius','kind'),row[3:]):obj[attr]=value
        bpy.context.view_layer.layer_collection.children[cname].hide_viewport=True
    cameras=group('89  CAMERA  •  local previews')
    for key,pos in [('00  Crossroads',(0.,0.)),('01  Mercy',(-160,-26)),('02  Clock',(-32,-25)),('03  Terminal',(160,-93)),('04  Market',(-160,115)),('05  Orpheum',(-32,45)),('06  Ferry',(128,211)),('City Plan',(0,41))]:
        c=bpy.data.cameras.new(key)
        o=bpy.data.objects.new(key,c)
        cameras.objects.link(o)
        o.hide_render=True
        c.lens=26.4
        c.clip_end=900
        t=Vector((pos[0],-pos[1],.65))
        o.location=t+Vector((6.25,-15.4,16.85))
        if key=='City Plan':
            c.type='ORTHO'
            c.ortho_scale=726
            o.location=t+Vector((0,0,520))
        o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler()
        if key.startswith('00'):scene.camera=o
    sun=bpy.data.lights.new('Dusk','SUN')
    sun.energy=2.7
    sun.angle=.14
    sun.color=(.67,.78,1.)
    source=bpy.data.objects.new('Dusk',sun)
    cameras.objects.link(source)
    source.location=(0,0,38)
    source.rotation_euler=(.56,.35,-.71)
    note=bpy.data.texts.new('START HERE')
    note.write('雾港撤离  /  Fog Harbor\n\n01–06 是地块和大厅，Avenues 为道路，89 为预览相机。\n90–98 是可切换的定位点。打开集合的眼睛图标后，选中空物体移动，可同步碰撞、道具和灯光的位置。\n在 Godot 工程中按 F5 观察实时雨水、灯光和遮挡。重新导出请参考同目录说明和 publish.py。\n')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                v=area.spaces.active
                v.shading.color_type='VERTEX'
                v.shading.show_cavity=True
                v.shading.cavity_type='WORLD'
                v.overlay.show_extras=True
                v.overlay.show_floor=False
                v.overlay.show_axis_x=False
                v.overlay.show_axis_y=False
                v.clip_end=1800
                v.region_3d.view_rotation=Vector((18,-44,72)).to_track_quat('Z','Y')
                v.region_3d.view_location=(-1,0,2)
                v.region_3d.view_distance=89.
    bpy.context.view_layer.layer_collection.children[cameras.name].hide_viewport=True
    bpy.context.view_layer.update()

def read_guides():
    rows={k:[] for k in LABELS}
    sequence=sorted((o for o in bpy.data.objects if 'anchor_type' in o),key=lambda o:o['ordinal'])
    for ob in sequence:
        k=ob['anchor_type']
        m=ob.matrix_world
        x,y,z=(round(n,4) for n in m.translation)
        y=-y
        w,d,h=(round(2*n,3) for n in m.to_scale())
        if k=='barriers':v=[x,y,w,d,round(m.to_euler().z,4),h]
        elif k=='props':v=[int(ob['slot']),x,y,round(m.to_euler().z,4)]
        elif k=='rooms':v=[int(ob['slot']),x,y,w,d]
        elif k in ('gears','supplies'):v=[int(ob['slot']),x,y]
        elif k=='steam':v=[x,y,z,ob['effect']]
        elif k=='lights':v=[x,y,z,ob['tint'],round(ob['power'],4),round(ob['radius'],3),ob['kind']]
        else:v=[x,y]
        rows[k].append(v)
    for k in ('start','defence'):
        if len(rows[k])!=1:raise ValueError('Expected one '+k)
        rows[k]=rows[k][0]
    if set(v[0] for v in rows['gears'])!=set(range(6)):raise ValueError('Each district from 0 to 5 needs a gear candidate')
    if len(rows['exits'])!=1 or len(rows['rooms'])!=7:raise ValueError('Expected the shelter, 6 concourses and one exit')
    return rows

