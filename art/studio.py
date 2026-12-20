"""Blender authoring tools for Fog Harbour. Run within Blender only.
Layout plan uses metres (east, south, up), converted to Blender's (x,-y,z).
Final assets are editable Blender meshes, not a runtime generator.
"""
import bpy, os, sys, math, random, json
import numpy as np
from mathutils import Vector
from math import sin, cos, pi, atan2, sqrt, hypot, tau
from pathlib import Path
from functools import lru_cache
from contextlib import contextmanager
HERE=Path(__file__).resolve().parent
ASSET=HERE.parent/'godot'/'assets'
MODELS=ASSET/'models'
MODELS.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.world=bpy.data.worlds.new("Fog Harbour")
scene.world.color=(.08,.1,.15)
scene.render.engine='CYCLES'
scene.cycles.samples=24
textures={
 'Tarmac':('asphalt_04',6.5),'Paver':('concrete_pavement_02',3.3),
 'Masonry':('factory_brick',2.7),'Brick':('red_bricks_04',3.45),
 'Cast':('dirty_concrete',3.9),'Grime':('concrete_floor_damaged_01',7),
 'Cobbles':('pavement_04',4.65),'Shutter':('rusted_shutter',3.6),
 'Ivory':('painted_worn_brick',3.1),'Soil':('grass_path_2',5.3),'Fracture':('broken_brick_wall',2.9),
 'Debris':('concrete_debris',2.9),'Corrode':('rusty_metal_02',2.2),
 'Stained':('concrete_wall_007',3.7),'Rubble':('rubble',4.6),
 'Worn':('concrete_floor_worn_02',4.1),'AsphaltPatch':('road_damaged_2',5.1),
 'Damaged':('worn_brick_wall',3.6),'Plate':('metal_grate_rusty',1.94)}
@lru_cache(None)
def paint(hexcode):
    if type(hexcode)!=str:return hexcode
    code=hexcode.lstrip('#')
    return tuple(int(code[i:i+2],16)/255 for i in (0,2,4))+(1.,)
@lru_cache(None)
def mat(key):
    m=bpy.data.materials.new(key)
    m.use_nodes=True
    b=m.node_tree
    p=b.nodes.get("Principled BSDF")
    v=b.nodes.new('ShaderNodeVertexColor')
    v.layer_name='Tint'
    v.location=(-900,100)
    out=v.outputs['Color']
    if key in textures:
        k,dim=textures[key]
        for ch,y in [('Diffuse',300),('nor_gl',-60),('Rough',-420)]:
            path=ASSET/'surfaces'/(k+'_'+ch+'.jpg')
            if not path.exists(): continue
            t=b.nodes.new("ShaderNodeTexImage")
            t.image=bpy.data.images.load(str(path),check_existing=True)
            t.location=(-850,y-100)
            if ch=='Diffuse':
                mult=b.nodes.new('ShaderNodeMixRGB')
                mult.location=(-400,200)
                mult.blend_type='MULTIPLY'
                mult.inputs[0].default_value=1.0
                b.links.new(out,mult.inputs[1])
                b.links.new(t.outputs[0],mult.inputs[2])
                out=mult.outputs[0]
            else:
                t.image.colorspace_settings.name='Non-Color'
                if ch=='nor_gl':
                    normal=b.nodes.new('ShaderNodeNormalMap')
                    normal.location=(-430,-130)
                    b.links.new(t.outputs[0],normal.inputs['Color'])
                    b.links.new(normal.outputs[0],p.inputs['Normal'])
                else:b.links.new(t.outputs[0],p.inputs['Roughness'])
    b.links.new(out,p.inputs['Base Color'])
    if key in ['Glow','Signal','Flame','Weak','SirenRed','SirenBlue','Spark','Crystal']:
        p.inputs['Emission Strength'].default_value=1.4 if key=='Weak' else 4.0
        b.links.new(out,p.inputs['Emission Color'])
    if key in ['Steel','Glass','Car','Gold','Chrome']:
        p.inputs['Roughness'].default_value=.19
        p.inputs['Metallic'].default_value=.5
    return m

def group(name):
    g=bpy.data.collections.get(name)
    if g is None:
        g=bpy.data.collections.new(name)
        scene.collection.children.link(g)
    return g
def place(obj,pos,rot=0,parent=None,coll='Props'):
    x,y,z=pos
    obj.location=(x,-y,z)
    obj.rotation_euler[2]=rot
    obj.parent=parent
    group(coll).objects.link(obj)
    return obj
def empty(name,pos=(0,0,0),rot=0,parent=None,coll='Props'):
    o=bpy.data.objects.new(name,None)
    o.empty_display_type='PLAIN_AXES'
    o.empty_display_size=.24
    return place(o,pos,rot,parent,coll)
@lru_cache(None)
def lettering(txt):
    c=bpy.data.curves.new('Sign',type='FONT')
    c.body=txt
    c.resolution_u=3
    c.align_x='CENTER'
    c.align_y='CENTER'
    f=ASSET/'fonts'/'BarlowCondensed-Bold.ttf'
    if f.exists():c.font=bpy.data.fonts.get('Barlow Condensed Bold') or bpy.data.fonts.load(str(f),check_existing=True)
    o=bpy.data.objects.new('Typesetter',c)
    scene.collection.objects.link(o)
    m=o.to_mesh()
    pts=[(v.co.x,v.co.y) for v in m.vertices]
    faces=[tuple(f.vertices) for f in m.polygons]
    o.to_mesh_clear()
    bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.curves.remove(c)
    if not pts: return [],[],1,1,0,0
    x,y=zip(*pts)
    return pts,faces,max(x)-min(x),max(y)-min(y),(max(x)+min(x))*.5,(max(y)+min(y))*.5

class Sculpture:
    def __init__(self):
        self.verts=[]
        self.faces=[]
        self.inks=[]
        self.coats=[]
        self.pose=(0,0,0,1,0)
    def at(self,x,y,z):
        a,b,h,c,s=self.pose
        return (a+c*x+s*y,b+c*y-s*x,h+z)
    @contextmanager
    def frame(self,x,y,z=0,yaw=0):
        p=self.pose
        a,b,h=self.at(x,y,z)
        c,s=cos(yaw),sin(yaw)
        self.pose=(a,b,h,c*p[3]-s*p[4],s*p[3]+c*p[4])
        try: yield self
        finally:self.pose=p
    def add(self,vs,fs,col,coat):
        n=len(self.verts)
        a,b,h,c,s=self.pose
        self.verts.extend((a+c*x+s*y,-b-c*y+s*x,h+z) for x,y,z in vs)
        rgb=paint(col)
        for f in fs:
            self.faces.append(tuple(n+i for i in reversed(f)))
            self.inks.append(rgb)
            self.coats.append(coat)
    def box(self,x,y,z,w,d,h,col,coat='Paint',yaw=0,lean=0,roll=0):
        u,v,t=w*.5,d*.5,h*.5
        pts=[(-u,-v,-t),(u,-v,-t),(u,v,-t),(-u,v,-t),(-u,-v,t),(u,-v,t),(u,v,t),(-u,v,t)]
        if lean:pts=[(i,j*cos(lean)-k*sin(lean),k*cos(lean)+j*sin(lean)) for i,j,k in pts]
        if roll:pts=[(i*cos(roll)+k*sin(roll),j,k*cos(roll)-i*sin(roll)) for i,j,k in pts]
        if yaw:pts=[(i*cos(yaw)+j*sin(yaw),j*cos(yaw)-i*sin(yaw),k) for i,j,k in pts]
        self.add([(i+x,j+y,k+z) for i,j,k in pts],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],col,coat)
    def poly(self,vs,col,coat='Paint',double=False):
        f=tuple(range(len(vs)))
        self.add(vs,[f],col,coat)
        if double: self.add(vs,[f[::-1]],col,coat)
    def quad(self,x,y,z,w,d,col,coat='Paint',yaw=0):
        with self.frame(x,y,z,yaw):
            self.poly([(-w/2,-d/2,0),(w/2,-d/2,0),(w/2,d/2,0),(-w/2,d/2,0)],col,coat)
    def loft(self,rings,col,coat='Paint',caps=True):
        # Each closed contour is wound CCW as seen from local +Z.
        n=len(rings[0])
        vs=[v for ring in rings for v in ring]
        q=len(vs)-n
        fs=[tuple(range(n-1,-1,-1)),tuple(range(q,q+n))] if caps else []
        for j in range(0,q,n):
            for i in range(n):
                a,b=i+j,(i+1)%n+j
                fs.append((a,b,b+n,a+n))
        self.add(vs,fs,col,coat)
    def hull(self,profiles,col,coat='Paint',n=10):
        # (x,y,z,rx,ry)
        self.loft([[(x+rx*cos(tau*i/n),y+ry*sin(tau*i/n),z) for i in range(n)] for x,y,z,rx,ry in profiles],col,coat)
    def ball(self,x,y,z,rx,ry,rz,col,coat='Paint',n=9):
        self.hull([(x,y,z+rz*k,rx*sqrt(1-k*k),ry*sqrt(1-k*k)) for k in [-.966,-.65,0,.65,.966]],col,coat,n)
    def tube(self,a,b,r,col,coat='Paint',n=8,end=None):
        A,B=Vector(a),Vector(b)
        t=(B-A).normalized()
        u=t.orthogonal().normalized()
        v=t.cross(u)
        ring=[u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
        self.loft([[tuple(A+p*r) for p in ring],[tuple(B+p*(end if end!=None else r)) for p in ring]],col,coat)
    def cyl(self,x,y,z,r,h,col,coat='Paint',n=10,end=None):
        self.hull([(x,y,z-h/2,r,r),(x,y,z+h/2,r if end is None else end,r if end is None else end)],col,coat,n)
    def band(self,x,y,z,r,w,col,coat='Paint',n=40,start=0,arc=tau):
        vs=[]
        for i in range(n+1):
            t=start+arc*i/n
            for q in (r-w,r):vs.append((x+q*cos(t),y+q*sin(t),z))
        self.add(vs,[(i,i+1,i+3,i+2) for i in range(0,n*2,2)],col,coat)
    def text(self,txt,x,y,z,w,h,col,coat='Glow',yaw=0,ground=False):
        pts,fs,W,H,px,py=lettering(txt)
        with self.frame(x,y,z,yaw):
            if ground: self.add([((i-px)*w/W,-(j-py)*h/H,0) for i,j in pts],[f[::-1] for f in fs],col,coat)
            else:self.add([((i-px)*w/W,0,(j-py)*h/H) for i,j in pts],[f[::-1] for f in fs],col,coat)

    def build(self,name,pos=(0,0,0),rot=0,parent=None,coll='Props'):
        if not self.faces:return
        m=bpy.data.meshes.new(name)
        m.from_pydata(self.verts,[],self.faces)
        m.update()
        count=len(m.loops)
        ids=np.empty(count,dtype=np.int32)
        m.loops.foreach_get("vertex_index",ids)
        lengths=np.empty(len(self.faces),dtype=np.int32)
        m.polygons.foreach_get("loop_total",lengths)
        inks=np.array(self.inks,dtype=np.float32).repeat(lengths,axis=0)
        c=m.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='CORNER')
        c.data.foreach_set("color_srgb",inks.ravel())
        mats=list(dict.fromkeys(self.coats))
        for k in mats: m.materials.append(mat(k))
        lookup={k:i for i,k in enumerate(mats)}
        indices=np.fromiter((lookup[x] for x in self.coats),dtype=np.int32)
        m.polygons.foreach_set("material_index",indices)
        if any(k in textures for k in mats):
            p=np.array(self.verts,dtype=np.float32)[ids]
            norms=np.empty(len(lengths)*3,dtype=np.float32)
            m.polygons.foreach_get("normal",norms)
            direction=np.abs(norms.reshape(-1,3)).argmax(axis=1).repeat(lengths)
            scale=np.array([textures.get(k,('',1))[1] for k in mats],dtype=np.float32)[indices].repeat(lengths)
            uv=np.column_stack([np.where(direction==0,p[:,1],p[:,0]),np.where(direction==2,p[:,1],p[:,2])])/scale[:,None]
            uv_layer=m.uv_layers.new()
            uv_layer.data.foreach_set("uv",np.ascontiguousarray(uv).ravel())
        o=bpy.data.objects.new(name,m)
        return place(o,pos,rot,parent,coll)
def save(name,extras=False):
    bpy.context.view_layer.update()
    print("Authoring",name,len(bpy.data.objects),'objects',sum(len(m.polygons) for m in bpy.data.meshes),'polygons',flush=True)
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath:
            if not im.packed_file: im.pack()
            im.filepath=bpy.path.relpath(im.filepath,start=str(HERE))
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(name+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(MODELS/(name+'.glb')),export_format='GLB',
        export_image_format='NONE',export_extras=extras,use_renderable=True,export_vertex_color='ACTIVE',
        export_animations=False,export_cameras=False,export_lights=False,export_yup=True,export_texcoords=True)
    print('Done',name,flush=True)

