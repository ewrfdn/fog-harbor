"""Blender jointed characters, weapons, pickups and effect meshes."""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from studio import *
from survivors import make_cast
from field_kit import make_kit

# Lock the legacy flame stream independently of character and pickup edits.
# The initial library consumed 1,968 PRNG words before shaping the flames.
rng=random.Random(102)
rng.getrandbits(1968*32)
rf=rng.uniform
one=rng.choice
t=Sculpture()
h=t.hull
l=t.tube
p=t.ball
iron='505661'
M='Steel'
B='Blood'
collection='Field devices'

def finish(name,parent=None,pos=(0,0,0)):
    m=t.build(name,pos,parent=parent,coll=collection)
    t.__init__()
    return m

def barrel(x,y,z,r,d,c=iron,n=9):
    l((x,y-d/2,z),(x,y+d/2,z),r,c,M,n)

make_cast()
make_kit()
import particles
particles.build()

# The imported bosses, warnings and breakable props share the same unit scale.
import colossus, breakables
colossus.build()
breakables.build()

h([(0,0,-.15,.016,.016),(0,0,.04,.116,.116),(0,0,.145,.051,.051)],'54ffd3','Crystal',6)
finish('Shard',pos=(2,3,.18))
barrel(0,0,0,.023,.78,'ffda8a',6)
t.cyl(0,0,0,.03,.049,'ffe099','Spark',7)
finish('Tracer',pos=(2.45,3,.12))
p(0,0,0,.059,.149,.052,'9c1222',B,6)
finish('Drop',pos=(2.82,3,.12))
t.quad(0,0,0,1.56,1.56,'090d11','Shade')
finish('Contact',pos=(6,3,.04))
for i in range(26):
    a=tau*i/26
    v=rf(.07,.56)
    x,y=v*cos(a),v*sin(a)
    h([(x,y,-.04,.285,.235),(x-.06,y+.02,.51,.237,.204),(x+rf(-.2,.2),y,rf(.81,2.02),.018,.021)],one(['ff8122','ffcb41','ff4d18']),'Flame',6)
finish('Bonfire',pos=(-4,5,0))
t.quad(0,0,0,1,1,'ffffff','Sprite')
finish('Billow',pos=(0,5,0))
l((0,0,0),(.025,0,-.32),.007,'abc5d1','Rain',4)
finish('Rainfall',pos=(2,5,.4))
t.band(0,0,0,.2,.017,'b6d2d2','Ripple',15)
finish('Ripple',pos=(3,5,0))
# Keep the two alternate weapons and muzzle flare editable but out of
# the default artist view. The GLB still exports every object.
bpy.context.view_layer.update()
for node in ("Shotgun","Gatling","Flash"):
    bpy.data.objects[node].hide_set(True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.shading.color_type='VERTEX'
            v.shading.show_cavity=True
            v.shading.cavity_type='WORLD'
            v.overlay.show_extras=False
            v.region_3d.view_rotation=Vector((.8,-14,5.2)).to_track_quat('Z','Y')
            v.region_3d.view_location=(1.39,-.66,.86)
            v.region_3d.view_distance=11.2
save('Cast')

