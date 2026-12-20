"""Editable rescue helicopter. Blade pivots and door are independent meshes."""
import sys, os
sys.path.insert(0,os.path.dirname(__file__))
from studio import *
import airlift
lift=airlift.build()
for name in ("LiftBlur","LiftTailBlur"):
    if bpy.data.objects.get(name):bpy.data.objects[name].hide_set(True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.shading.color_type='VERTEX'
            v.shading.show_cavity=True
            v.shading.cavity_type='WORLD'
            v.overlay.show_extras=False
            v.region_3d.view_rotation=Vector((14,-12,5.6)).to_track_quat('Z','Y')
            v.region_3d.view_location=(.18,2,1.64)
            v.region_3d.view_distance=16.
# Full-size volume and sea meshes form a separate, editable long-lens set.
atmos='Bay  •  atmospheric effects'
m=Sculpture()
from sea_grid import offshore
offshore(m)
m.build('OpenWater',coll=atmos)
m=Sculpture()
m.box(0,0,140.,630.,506.,284.,'eaa660')
m.build('Envelope',coll=atmos)
m=Sculpture()
# One continuous heaving sheet, never separate billboards or flat concentric bands.
m.loft([[(r*cos(tau*j/320),r*sin(tau*j/320),h) for j in range(320)]
        for r,h in ((1.,.34),(.983,1.12),(.966,2.91),(.948,4.68),(.91,6.62),
                    (.875,7.),(.837,5.88),(.783,3.81),(.72,.91),(.66,.28))],
       'ffc78e','Paint',caps=False)
m.build('Pressure',coll=atmos)
# Glowing emergency navigation and the far high-rises of the industrial basin.
m=Sculpture()
rng=random.Random(126)
for i in range(91):
    x=rng.uniform(-289.,292.)
    y=rng.uniform(-238.,-164.)
    w=rng.uniform(8.,23.)
    d=rng.uniform(7.,19.)
    h=rng.uniform(12.,48.)*(.55+.5*math.exp(-abs(x)*.008))
    m.box(x,y,h*.5,w,d,h,'29323b','Cast')
    m.box(x,y,h+.4,w+.46,d+.52,.86,'3f4447','Steel')
    m.box(x+.22*w,y-.14*d,h+1.52,.48*w,.58*d,2.52,'424750','Masonry')
    if i%4==0:
        m.cyl(x,y,h+4.11,.18,8.22,'57595b','Steel',5)
        m.cyl(x,y,h+8.31,.31,.37,'f93127','SirenRed',6)
    for j in range(1,int(h/3.41)):
        for k in range(int(w/2.61)):
            if rng.random()<.76:continue
            m.box(x-w*.42+k*2.4,y+d*.5+.046,3.12*j,1.52,.044,.89,
             rng.choice(['f3c482','6a8398','e7c38a','91b6c7','fbdeb4','c89a64']),'Weak')
# The playable bounds disappear into smoke, industrial shoreline and distant hills.
for a in (-1.,1.):
    for i in range(88):
        x=a*(221.+rng.uniform(4.,253.)); y=rng.uniform(-204.,136.)
        w=rng.uniform(11.,29.); d=rng.uniform(12.,29.)
        h=rng.uniform(4.1,19.3)*(1.-.00103*abs(x))
        m.box(x,y,h*.5-.3,w,d,h+.66,'485361','Masonry')
        if i%4==0:
            m.cyl(x,y,h+4.2,.53,9.1,'353540','Steel',8)
            m.cyl(x,y,h+8.92,.31,.42,'db782f','Weak',6)
    m.box(a*374.,-42.,-.98,309.,391.,1.92,'332c33','Cast')
    for i in range(36):
        x=a*(228.+i*8.58); y=139.+rng.uniform(.0,24.)
        m.hull([(x,y,-1.5,23.,19.),(x,y,.58,19.,16.),(x,y,3.64,12.,8.),(x,y,4.66,8.,5.)],'363c39','Cast',9)
for band in range(3):
    pts=[]
    count=184
    for i in range(count):
        theta=i*pi/(count-1)
        h=17.+band*18.+9.*sin(theta*14.5+band*1.78)+12.*sin(theta*20.+band)+rng.uniform(0.,7.2)
        r=424.+band*72.
        x=r*cos(theta);y=-r*sin(theta)+96.
        pts.extend([(x,y,-3.),(x,y,h)])
    m.add(pts,[(i,i+1,i+3,i+2) for i in range(0,len(pts)-2,2)],'29303b','Paint')
m.build('IndustrialHeights',coll=atmos)
# Masonry dislodged at the foot of the expanding dust. Meshes are small
# enough to instance across the city without moving permanent collision bodies.
m=Sculpture()
m.hull([(.04,0,-.39,.57,.45),(-.05,.03,.06,.93,.64),(.33,-.09,.35,.47,.58)],'9f7260','Debris',6)
m.tube((-.23,.12,.04),(.68,.06,.73),.021,'49251b','Corrode',5)
m.build('BlastMasonry',coll=atmos)
m=Sculpture()
m.box(.0,.0,.0,1.8,.39,.18,'723f28','Corrode',roll=.11)
m.box(.06,.0,-.04,1.82,.09,.44,'424344','Steel',roll=.11)
m.build('BlastGirder',coll=atmos)
# Long-exposure trail and the distant point of impact share a single world curve.
m=Sculpture()
p=[(i/192.,0.,v) for i in range(193) for v in [-.5,.5]]
m.add(p,[(i,i+1,i+3,i+2) for i in range(0,384,2)],'fff2b8','Glow')
m.build('Incoming',coll=atmos)
m=Sculpture()
m.ball(0.,0.,0.,1.44,1.44,1.44,'ffd981','Spark',11)
m.tube((0.,0.,0.),(-6.,-2.,9.),1.2,'ff782d','Glow',10,.13)
m.build('FlarePoint',coll=atmos)
save('Rescue')
