"""Fold the same Blender shop into the interactive city, door left open.
All anchors use the front wall origin, in metres. Rebuild prologue.py first.
"""
from studio import *
from collections import defaultdict
from mathutils import Matrix
import re, bmesh

def _without_ceiling(store):
    m=store.data
    b=bmesh.new()
    b.from_mesh(m)
    remove=[face for face in b.faces if all(v.co.z>=3.149 for v in face.verts)
            and max(abs(v.co.x) for v in face.verts)<3.93]
    bmesh.ops.delete(b,geom=remove,context='FACES')
    b.to_mesh(m)
    m.update()
    b.free()

def _join(objects,key):
    for o in bpy.context.selected_objects:o.select_set(False)
    bpy.context.view_layer.objects.active=objects[0]
    for o in objects:o.select_set(True)
    if len(objects)>1:bpy.ops.object.join()
    root=bpy.context.view_layer.objects.active
    root.name=key
    root.data.name=key
    root.select_set(False)
    return root

def install(data):
    ox,oz,base=40.,-8.9,.072
    bucket=group("06  •  Night shelter")
    with bpy.data.libraries.load(str(HERE/'Prologue.blend'),link=False) as (source,dest):
        dest.objects=[n for n in source.objects if n.startswith('Prelude_') and not n.startswith(
                    ('Prelude_Slat','Prelude_Kite','Prelude_Wing','Prelude_Apron','Prelude_RainMirror'))]
    low=[]
    high=[]
    for obj in dest.objects:
        if not obj:continue
        bucket.objects.link(obj)
        if obj.name=='Prelude_RoomWalls':_without_ceiling(obj)
        obj.location+=Vector((ox,-oz,base))
        for slot in obj.material_slots:
            key=re.sub(r'\.\d{3}$','',slot.material.name)
            if key in bpy.data.materials:slot.material=bpy.data.materials[key]
            else:slot.material.name=key
        if (obj.name.startswith('Prelude_Room') or obj.name in [
            'Prelude_Facade_Brazier','Prelude_Facade_Refuse','Prelude_Facade_Windrows','Prelude_Facade_RollerRails']):low.append(obj)
        else:high.append(obj)
    # Complete the sides and back that are off camera in the opening. Separate
    # lower shell stays when the cutaway hides the top and the sign.
    s=Sculpture()
    s.box(.2,-3.5,3.2,7.4,6.60,.10,'b9bbb0')
    s.box(0,-7.24,6.182,16.,.31,12.349,'c5c0be','Brick')
    s.box(0,-6.044,12.245,15.95,2.212,.244,'8a8384','Worn')
    for a in [-1,1]:
        s.box(7.9*a,-6.57,6.2,.2,1.19,12.4,'918578','Brick')
        s.box(5.55*a,-7.46,6.21,.143,.168,12.41,'444e57','Steel')
        for x in (-5.84,-2.6,2.6,5.84):
            h=9.+2.*a
            s.box(x,-7.449,h,1.354,.16,1.39,'202330','Steel')
            s.box(x,-7.545,h,1.25,.05,1.23,'202835','Glass')
            for j in (-1,1):s.box(x+j*.18,-7.59,h,.045,.05,1.238,'4a4741','Steel')
            s.box(x,-7.53,h-.708,1.58,.32,.114,'abb1b5','Cast')
    high.append(s.build("Return block",(ox,oz,base),coll=bucket.name))
    s=Sculpture()
    for a in [-1,1]:
        s.box(5.07*a+.20,-.114,1.46,5.6,.164,2.91,'95877f','Brick')
        s.box(5.93*a,-3.62,1.34,3.98,7.01,2.68,'79746f','Brick')
        s.box(5.93*a,-3.64,2.76,4.,7.14,.16,'645e55','Worn')
    s.box(0,-7.17,1.46,16.,.17,2.92,'aca598','Brick')
    low.append(s.build('Return walls',(ox,oz,base),coll=bucket.name))
    bpy.context.view_layer.update()
    _join(high,'Crown_6')
    _join(low,'Shelter_06')
    for item in list(bpy.data.materials):
        if item.users==0 and re.search(r'\.\d{3}$',item.name):bpy.data.materials.remove(item)
    for tex in list(bpy.data.images):
        if tex.users==0 and tex.source=='FILE':bpy.data.images.remove(tex)
    data['start']=[ox+.218,round(oz+.98,3)]
    data['rooms'].append([6,ox+.2,oz-3.48,4.68,7.])
    # Side service bays, shelf runs, game table, stairs, rear wall and fire basket.
    for x,z,w,d,h in [(-5.065,-3.66,5.89,7.33,12.36),(5.275,-3.66,5.45,7.33,12.36),
        (.2,-5.63,5.,3.45,3.15),(-1.8,-2.01,.97,3.75,2.42),(2.24,-1.92,.926,3.69,2.42),
        (-.09,-3.6,2.18,1.23,1.05),(-3.05,.63,.73,.78,1.1),(2.98,.448,.68,.54,1.22)]:
        data['barriers'].append([round(x+ox,3),round(z+oz,3),w,d,0.,h])
    for x,z,y,c,e,r,k in [
      (.2,-1.02,2.81,'adfdc9',1.09,5.87,'steady'),(-1.96,-3.06,1.12,'98efd1',.24,2.4,'steady'),
      (.05,-6.37,2.07,'ffde9e',.48,2.12,'steady'),(1.91,-6.99,3.1,'ffd8aa',1.46,4.68,'steady'),
      (-3.05,.62,.77,'ff6228',1.92,4.45,'fire'),(-1.72,-.25,7.6,'ff5025',2.6,3.34,'fire'),
      (-.99,.98,5.9,'ffe4cd',1.59,3.48,'steady'),(1.39,.98,5.9,'ffe4cd',1.59,3.48,'steady'),
      (.32,.6,3.34,'83ceb4',.42,4.5,'steady')]:
        data['lights'].append([round(ox+x,3),round(oz+z,3),y,c,e,r,k])
    data['steam'].append([ox-3.05,oz+.58,.436,1])
    data['steam'].append([ox-1.57,oz-.45,7.21,1])
    print("Shelter integrated",data['start'],len(data['rooms']),flush=True)
