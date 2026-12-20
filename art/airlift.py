"""Kite 71, Fog Harbour's all-weather air ambulance.

Blender authoring module for the extraction sequence. Coordinates in this file
are (east, south, up) metres as in studio. The nose points south (+Z in Godot).
The moving objects are parented to Lift. Spin LiftRotor about Y, LiftTail about X
and slide LiftSlide along -Z by 2.37 metres for a full opening. The boarding
path runs at z=0, from the two outer steps onto the 0.97 m cabin floor.
"""
from math import sin, cos, tau, pi, sqrt
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from studio import Sculpture, empty, paint

ALLOY, ENAMEL, CANVAS, LENS = 'Steel','Car','Fabric','Glass'
GLOW, DIM, DARK = 'Glow','Weak','141c22'
RED, ORANGE, YELLOW = 'bc3330','f65821','ffc849'
WHITE, GREY, LIGHT, IVORY = 'f3eedf','627782','b2b9b6','d7d4c8'
NAVY, SLATE, RUBBER, BLACK = '152c43','344451','181e21','0c1216'
SIDES = (-1,1)
MAIN_AXIS = (0,.087,4.554)
TAIL_AXIS = (.428,-9.485,3.616)
ROTOR_RADIUS = 7.05
TAIL_RADIUS = 1.395
CREW = 'Kite 71'
RNG = Random()


def finish(s, name, parent, origin=(0.,0.,0.), glass=False):
    ob = s.build(name, origin, parent=parent, coll=CREW)
    # Smooth a continuous shell or tube without rounding off the ends of
    # shafts, the lips of pressed panels, or the tread on the boarding steps.
    mesh=ob.data
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.set_sharp_from_angle(angle=pi*.285)
    mesh.update()
    # The same Tint vertex data drives both the editor preview and Godot.
    if glass:
        # These panes share the project's Glass shader when imported. The
        # shot director overrides only the named transparent window meshes.
        ob.display_type='WIRE'
    return ob


def contact_shading(parts):
    """Bake short-range ambient occlusion into the existing linear Tint.

    The camera pulls out far enough for screen space AO to be unavailable.
    Each independent moving assembly is baked on its own so the slider does
    not leave a shadow in the open cabin and rotors cannot stamp the hull.
    """
    points,faces=[],[]
    for ob in parts:
        m=ob.data
        offset=len(points)
        points.extend(v.co[:] for v in m.vertices)
        faces.extend(tuple(i+offset for i in f.vertices) for f in m.polygons)
    trace=BVHTree.FromPolygons(points,faces).ray_cast
    # A fixed golden-angle spiral gives neighbouring samples the same
    # cosine-weighted pattern. The 24 cm radius keeps the cabin readable.
    count=24
    directions=[]
    for i in range(count):
        a=i*2.39996323
        r=sqrt((i+.5)/count)
        directions.append(Vector((cos(a)*r,sin(a)*r,sqrt(1-r*r))))
    for ob in parts:
        m=ob.data
        c=m.color_attributes['Tint']
        rgb=np.empty((len(m.loops),4),dtype=np.float32)
        c.data.foreach_get('color',rgb.ravel())
        shade={}
        for f in m.polygons:
            if m.materials[f.material_index].name in (GLOW,DIM,LENS):
                continue
            for k in f.loop_indices:
                idx=m.loops[k].vertex_index
                normal=m.corner_normals[k].vector
                key=(idx,*normal)
                if key not in shade:
                    # Pull the test inside its own face slightly to avoid
                    # catching adjacent triangles at the silhouette.
                    start=m.vertices[idx].co.lerp(f.center,.042)+normal*.0035
                    rot=Vector((0.,0.,1.)).rotation_difference(normal)
                    near=0.
                    for v in directions:
                        d=trace(start,rot@v,.24)[3]
                        if d is not None:
                            near+=1.-d/.24
                    shade[key]=1.-.74*near/count
                rgb[k,:3]*=shade[key]
        c.data.foreach_set('color',rgb.ravel())


def pipe(s, points, rad=.014, color=GREY, mat=ALLOY, n=7):
    for p,q in zip(points,points[1:]):
        s.tube(p,q,rad,color,mat,n)


def bent_pipe(s, points, rad, color, mat=ALLOY, n=10):
    """Transport one tube section along the curve without open joints."""
    path=[Vector(v) for v in points]
    steps=[(b-a).normalized() for a,b in zip(path,path[1:])]
    direction=steps[0]
    u=direction.orthogonal().normalized()
    rings=[]
    for i,p in enumerate(path):
        a=steps[max(i-1,0)]
        b=steps[min(i,len(steps)-1)]
        tangent=(a+b).normalized()
        u=direction.rotation_difference(tangent)@u
        direction=tangent
        v=tangent.cross(u)
        rings.append([tuple(p+rad*(u*cos(tau*j/n)+v*sin(tau*j/n))) for j in range(n)])
    s.loft(rings,color,mat)


def rim(s, outline, rad=.014, color=RUBBER, mat=ALLOY, n=7):
    pipe(s, list(outline)+[outline[0]], rad, color, mat, n)


def slab(s,x,z,h,w,d,k,r,c,mat=ALLOY):
    """Press-formed casing with bevelled corners and rolled edges."""
    def loop(a,b,y):
        t = min(a*.77,b*.77,r)
        return [(x+u,z+v,y) for u,v in ((a-t,-b),(a,-b+t),(a,b-t),(a-t,b),
                                         (-a+t,b),(-a,b-t),(-a,-b+t),(-a+t,-b))]
    a,b,l = w*.5,d*.5,k*.5
    t = min(.024,k*.21,w*.11,d*.11)
    s.loft([loop(a-t,b-t,h-l),loop(a,b,h-l+t),loop(a,b,h+l-t),
            loop(a-t,b-t,h+l)],c,mat)


def cylinder(s,zs,ink,coat=ENAMEL,sections=18):
    """Variable elliptical fore/aft body, profiles in increasing south."""
    s.loft([[(x+rx*cos(tau*i/sections),z,h-rh*sin(tau*i/sections))
             for i in range(sections)] for x,z,h,rx,rh in zs],ink,coat)


def wedge(s,profile,near,far,col,mat=ENAMEL):
    """Extrusion of a side profile in south/up coordinates."""
    area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(profile,profile[1:]+profile[:1]))
    pts = profile if (area>0)==(far>near) else list(reversed(profile))
    s.loft([[(x,z,h) for z,h in pts] for x in (near,far)],col,mat)


def pane(s,g,profile,width=.032):
    # The look-down glazing is held in folded rubber weather seals.
    g.poly(profile,'2b5664',LENS)
    rim(s,profile,width,SLATE)
    rim(s,[(x*1.003,z*1.003,h+.006) for x,z,h in profile],
        width*.54,DARK,ALLOY,6)


def rivet(s,x,z,h,side,r=.009,col=LIGHT):
    s.tube((x,z,h),(x+side*r*.721,z,h),r,col,ALLOY,6)


def handhold(s,x,z,h,length=.3,up=False,side=1,col=LIGHT):
    dz,dh = (0.,length*.5) if up else (length*.5,0.)
    nx = x+side*.068
    pipe(s,[(x,z-dz,h-dh),(nx,z-dz,h-dh),(nx,z+dz,h+dh),(x,z+dz,h+dh)],
         .016,col,ALLOY,8)


def frame(side,x,z,h,w,k,r):
    """Rounded rectangle, wound towards the outside of the airframe."""
    points=[]
    for j,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(5):
            a=pi*.5*(j+i/4)
            points.append((x*side,z+u*(w*.5-r)+r*cos(a),h+v*(k*.5-r)+r*sin(a)))
    return points[::side]


def bezel(s,g,side,x,z,h,w,k,r,depth):
    """One-piece, rolled aluminium surround, inset gasket and bowed pane."""
    def ring(inset,t):
        return frame(side,x+t*depth,z,h,w-2*inset,k-2*inset,r-inset)
    # Outboard roll and the return to the inner face of the aperture.
    profile=[(0.,0.),(.007,.51),(.016,.81),(.024,.86),(.029,.69),
             (.039,.75),(.049,.58),(.058,.12),(.06,-.16)]
    for i,col in enumerate((SLATE,GREY,LIGHT,SLATE,DARK,RUBBER,BLACK,NAVY)):
        s.loft([ring(*p) for p in profile[i:i+2]],col,ALLOY,caps=False)
    # Glazing is only gently convex, so the cabin remains visible in flight.
    pane_mesh=g if g is not None else s
    rings=[ring(.056,-.06)]
    for scale,t in ((.8,.26),(.46,.59),(.18,.74)):
        rings.append(frame(side,x+t*depth,z,h,(w-.112)*scale,(k-.112)*scale,(r-.056)*scale))
    color='2b5664' if g is not None else '173242'
    pane_mesh.loft(rings,color,LENS,caps=False)
    pane_mesh.poly(rings[-1],color,LENS)


def knee(s,z,w,base,top):
    """Lower pressure shell ring with a flat, walkable floor."""
    t = top-base
    return [(a*w,z,base+t*b) for a,b in (
        (-1,1),(1,1),(.991,.828),(.931,.532),(.795,.268),(.556,.075),
        (.297,0.),(-.297,0.),(-.556,.075),(-.795,.268),(-.931,.532),(-.991,.828))]


def body(root):
    s, g = Sculpture(), Sculpture()
    b = s.box
    stations = [(-3.777,.675,1.437,1.948),(-3.242,1.163,.935,1.41),
                (-2.623,1.414,.621,.976),(-2.372,1.448,.526,.976),
                (-1.38,1.453,.465,.976),(1.24,1.453,.465,.976),
                (1.994,1.411,.497,.976),(2.53,1.298,.587,.998),
                (2.984,1.114,.753,1.097),(3.342,.833,.953,1.209),
                (3.612,.52,1.141,1.342),(3.746,.24,1.292,1.41)]
    s.loft([knee(s,*p) for p in stations[:9]],NAVY,ENAMEL,caps=False)
    s.loft([knee(s,*p) for p in stations[8:]],ORANGE,ENAMEL,caps=False)
    s.poly(knee(s,*stations[-1]),ORANGE,ENAMEL)
    # Floor and edge seals, upper pressure shell, rear bulkhead.
    slab(s,0,-.082,.903,2.89,4.86,.138,.104,SLATE,ALLOY)
    slab(s,0,2.292,.908,2.558,.576,.14,.099,SLATE,ALLOY)
    for i in range(12):
        b(-1.277+.232*i,.01,.979,.019,4.693,.016,GREY,ALLOY)
    for i in range(7):
        b(0,-2.056+i*.613,.983,2.685,.021,.012,DARK,ALLOY)
    def crown(z,w,base,top):
        t = top-base
        return [(a*w,z,base+t*b) for a,b in (
            (-1,0.),(-.983,.294),(-.911,.613),(-.773,.814),(-.523,.955),
            (-.206,1.),(.206,1.),(.523,.955),(.773,.814),(.911,.613),
            (.983,.294),(1,0.))]
    s.loft([crown(*p) for p in (
        (-3.777,.675,2.193,2.533),(-3.242,1.163,2.407,2.854),
        (-2.623,1.414,2.715,3.049),(-2.372,1.448,2.715,3.137),
        (1.24,1.453,2.715,3.173),(1.994,1.411,2.738,3.147),
        (2.53,1.298,2.703,3.064),(2.793,1.143,2.667,2.934),
        (2.967,.859,2.671,2.787),(3.027,.116,2.667,2.722))],ORANGE,ENAMEL)
    s.loft([[(x,z,h) for x,h in ((-w,t),(w,t),(w,k),(-w,k))]
            for z,w,t,k in [(-3.777,.675,2.193,1.947),(-3.242,1.163,2.407,1.402),
                             (-2.623,1.414,2.715,.973),(-2.372,1.448,2.715,.973)]],
           WHITE,ENAMEL)
    b(0,-2.342,1.846,2.821,.091,1.761,IVORY,ALLOY)
    for side in SIDES:
        # Continuous rescue orange edge mouldings, cream skins, glazed
        # tail observation port, fore and aft boarding door rails.
        x = 1.423*side
        b(x,-1.779,1.819,.067,1.294,1.777,WHITE,ENAMEL)
        b(x,1.286,1.819,.075,.308,1.775,WHITE,ENAMEL)
        b(x,-.012,2.741,.092,4.834,.111,ORANGE,ENAMEL)
        for z in (-1.147,1.144):
            b(1.439*side,z,1.84,.108,.091,1.746,ORANGE,ENAMEL)
            b(1.438*side,z*.967,1.84,.103,.022,1.719,DARK,ALLOY)
            b(1.364*side,z*1.082,1.84,.065,.109,1.739,GREY,ALLOY)
            for j in range(9):
                rivet(s,1.494*side,z,1.096+j*.184,side)
        for y,col in ((1.031,SLATE),(2.696,RUBBER)):
            b(1.476*side,-1.128,y,.059,4.763,.076,col,ALLOY)
            b(1.508*side,-1.128,y+.023,.016,4.763,.015,LIGHT,ALLOY)
        # Flush aft porthole with a recessed, smoky reflector.
        bezel(s,None,side,1.461,-1.779,2.152,.916,.708,.174,.044)
        for z in (-2.341,-1.238):
            b(1.458*side,z,1.806,.008,.008,1.462,'998e81',ALLOY)
            for j in range(8):
                rivet(s,1.46*side,z+.024,1.162+j*.19,side,.008,GREY)
        for n in range(7):
            rivet(s,1.46*side,-2.36+n*.181,2.562,side)
        # The cream stripe continues through the cabin lower edge.
        b(1.459*side,-1.774,1.205,.015,1.183,.232,ORANGE,ENAMEL)
        b(1.461*side,-1.774,1.332,.015,1.183,.027,NAVY,ENAMEL)
        for y in (1.08,1.554,2.604):
            for j in range(3):
                b(1.442*side,1.123+.099*j,y,.106,.052,.044,GREY,ALLOY)
        # Applied tactical number visible above the shoulder of the crew.
        s.text('71',side*1.471,-1.785,1.567,.36,.315,NAVY,ENAMEL,yaw=side*pi/2)
    # Nose chin, cheek panels, wraparound canopy and lower look-down windows.
    for side in SIDES:
        def path(tuples):
            return [(side*x,z,y) for x,z,y in tuples]
        lower = path([(1.452,1.371,.955),(1.41,1.994,.955),(1.294,2.53,.972),
                      (1.111,2.984,1.075),(.831,3.342,1.189),(.52,3.612,1.336),
                      (.24,3.746,1.405),(0.,3.746,1.406)])
        lip = path([(1.45,1.371,1.646),(1.421,1.994,1.649),(1.341,2.53,1.657),
                    (1.182,2.984,1.672),(.911,3.342,1.683),(.61,3.593,1.702),
                    (.301,3.708,1.712),(0.,3.747,1.717)])
        eave = path([(1.45,1.371,2.728),(1.411,1.994,2.728),(1.305,2.475,2.713),
                     (1.166,2.709,2.686),(.923,2.895,2.676),(.651,2.978,2.671),
                     (.301,3.016,2.674),(0.,3.026,2.673)])
        for j in (2,3):
            pane(s,g,[lower[j],lower[j+1],lip[j+1],lip[j]][::side],.031)
        for a,l,col in ((0,2,WHITE),(4,7,ORANGE)):
            vs=lower[a:l+1]+lip[a:l+1]
            n=l-a+1
            s.add(vs,[(i,i+1,i+1+n,i+n)[::side] for i in range(n-1)],col,ENAMEL)
        bent_pipe(s,lower,.031,ORANGE)
        bent_pipe(s,lip,.047,DARK)
        bent_pipe(s,eave,.062,ORANGE)
        # Continuous curvature across the windshield. Stanchions follow
        # the same profile so there are no gaps on the three-quarter shot.
        rows=[]
        for i in range(7):
            t=i/6
            row=[]
            for j,(p,q) in enumerate(zip(lip,eave)):
                x,z,h=Vector(p).lerp(Vector(q),t)
                a=(0.,.08,.22,.54,.82,1.18,1.42,pi*.5)[j]
                bend=(.052 if j<3 else .123)*sin(t*pi)
                row.append((x+side*bend*cos(a),z+bend*sin(a),h))
            rows.append(row)
        faces=[(k,k+1,k+9,k+8)[::side] for i in range(6) for k in range(i*8,i*8+7)]
        g.add([v for row in rows for v in row],faces,'2b5664',LENS)
        for j in (0,2,3,7):
            if j==7 and side<0:continue
            post=[row[j] for row in rows]
            bent_pipe(s,post,.037 if j==7 else .043,DARK,ALLOY,8)
            if j==3:
                bent_pipe(s,[(x+.025*side,z+.022,y) for x,z,y in post],.042,ORANGE,ENAMEL,10)
        # Wiper linkage and a curved blade above the lower glass seal.
        s.tube(*path([(.218,3.705,1.707),(.218,3.803,1.707)]),.043,DARK,ALLOY,10,.032)
        bent_pipe(s,path([(.218,3.795,1.707),(.487,3.712,1.774),(.565,3.549,2.074)]),
                  .019,SLATE)
        bent_pipe(s,path([(.292,3.506,2.171),(.565,3.559,2.073),(.821,3.482,1.963)]),.018,DARK)
        # Recessed pilot door, armoured sill, inspection hatch and handle.
        with s.frame(side*1.42,1.956,1.288,-side*.103):
            def plate(x,w,k,r,c):
                s.loft([frame(side,x+t,0,0,w-d,k-d,r-d) for t,d in
                        ((-.029,.008),(-.012,0.),(0.,.018))],c,ENAMEL)
            plate(.022,1.034,.624,.089,SLATE)
            plate(.035,1.005,.596,.086,IVORY)
            plate(.041,.922,.53,.077,WHITE)
            b(side*.061,-.22,.154,.052,.24,.085,NAVY,ALLOY)
            b(side*.093,-.217,.161,.026,.157,.032,LIGHT,ALLOY)
            b(side*.049,-.288,-.173,.018,.217,.072,RED,ENAMEL)
            for j in range(5):
                b(side*.055,.121+.059*j,-.122,.032,.039,.161,DARK,ALLOY,lean=-.33)
                b(side*.072,.106+.059*j,-.109,.016,.022,.165,GREY,ALLOY,lean=-.33)
            for dz in (-.383,0.,.383):
                rivet(s,side*.043,dz,.23,side,.011,GREY)
                rivet(s,side*.043,dz,-.23,side,.011,GREY)
        handhold(s,1.459*side,1.304,1.759,.408,True,side,ORANGE)
    # Ventral pivoting searchlight, cam ball and blade antennae.
    s.cyl(0,2.661,.653,.287,.168,SLATE,ALLOY,16)
    s.ball(0,2.737,.483,.264,.264,.226,WHITE,ALLOY,16)
    s.tube((0,2.762,.494),(0,2.918,.321),.195,DARK,ALLOY,18,.213)
    s.tube((0,2.908,.33),(0,2.939,.297),.216,LIGHT,ALLOY,18,.202)
    s.tube((0,2.934,.304),(0,2.966,.268),.194,NAVY,ALLOY,18)
    s.tube((0,2.949,.287),(0,2.97,.264),.151,'ffefca',GLOW,18)
    for side in SIDES:
        s.tube((.21*side,2.737,.489),(.269*side,2.737,.489),.107,GREY,ALLOY,14)
        s.tube((.263*side,2.737,.489),(.289*side,2.737,.489),.071,DARK,ALLOY,14)
        rivet(s,.289*side,2.737,.489,side,.036,LIGHT)
    for x in (-.49,.49):
        cylinder(s,[(x,z,1.425,r,r) for z,r in
                    ((3.453,.169),(3.584,.162),(3.674,.119),(3.687,.116))],NAVY,ALLOY,18)
        s.tube((x,3.683,1.425),(x,3.7,1.425),.108,LIGHT,ALLOY,18,.098)
        s.tube((x,3.699,1.425),(x,3.717,1.425),.083,'fff0bb',GLOW,16,.072)
    for x,z in ((.308,.421),(-.239,-1.77)):
        wedge(s,[(z,.528),(z+.137,.53),(z-.142,.199),(z-.245,.181)],
              x-.023,x+.023,WHITE)
    finish(s,'LiftShell',root)
    finish(g,'LiftGlazingFlight',root,glass=True)


def door(root, side):
    """A slim twin-port slider with hand release, rain channels and gaskets."""
    s,g=Sculpture(),Sculpture()
    x=1.548*side
    b=s.box
    # Pressed curved outer skin, tapered returns and a closed inner face.
    # Keep one normal field across the stripe to carry the wet reflections.
    profile=[(1.053,1.571,NAVY),(1.079,1.603,NAVY),(1.096,1.616,ORANGE),
             (1.14,1.634,ORANGE),(1.192,1.646,ORANGE),(1.245,1.653,ORANGE),
             (1.314,1.657,NAVY),(1.342,1.658,WHITE),(1.409,1.661,WHITE),
             (1.528,1.663,WHITE),(1.648,1.66,WHITE),(1.705,1.654,IVORY),
             (1.738,1.645,IVORY),(1.772,1.611,IVORY)]
    cross=[(-1.156,-.062),(-1.141,-.028),(-1.11,-.007),(-1.076,0),
           (-.92,0),(-.6,0),(-.3,0),(0,0),(.3,0),(.6,0),(.92,0),
           (1.076,0),(1.11,-.007),(1.141,-.028),(1.156,-.062)]
    n=len(cross)
    vertices=[(side*(a+t),z,h) for h,a,col in profile for z,t in cross]
    s.add(vertices,[(k,k+1,k+1+n,k+n)[::side] for i in range(len(profile)-1)
                    for k in range(i*n,i*n+n-1)],WHITE,ENAMEL)
    s.inks=[paint(c) for _,_,c in profile[:-1] for _ in range(n-1)]
    b(x,0,1.411,.067,2.301,.716,IVORY,ALLOY)
    slab(s,side*1.565,0,2.589,.103,2.332,.171,.045,ORANGE,ENAMEL)
    for z,d in ((-1.084,.169),(0,.132),(1.084,.169)):
        slab(s,1.553*side,z,2.143,.086,d,.794,.024,IVORY,ENAMEL)
    for z in (-.532,.532):
        bezel(s,g,side,1.588,z,2.143,1.041,.842,.143,.092)
        # Close the four corners of the rounded seal against the rectangular
        # metal opening. Keep the centre clear for the pilot and passenger.
        s.loft([frame(side,1.563,z,2.143,1.05,.83,.021),
                frame(side,1.588,z,2.143,1.036,.838,.141)],IVORY,ENAMEL,caps=False)
        slab(s,1.639*side,z,1.739,.071,.885,.033,.03,GREY,ALLOY)
        b(1.666*side,z,1.755,.018,.79,.009,LIGHT,ALLOY)
    for z in (-1.143,1.143):
        slab(s,1.564*side,z,1.861,.133,.068,1.597,.036,NAVY)
        for k in range(10):
            rivet(s,1.63*side,z,1.146+k*.155,side,.009,LIGHT)
        for y in (1.051,2.678):
            slab(s,1.55*side,z*.907,y,.165,.119,.084,.029,GREY)
            rivet(s,1.632*side,z*.907,y,side,.023,DARK)
            rivet(s,1.646*side,z*.907,y,side,.013,LIGHT)
    for j in range(13):
        z=-1.039+j*.175
        rivet(s,1.616*side,z,2.626,side,.009,IVORY)
        rivet(s,1.641*side,z,1.173,side,.01,'91341c')
    s.text('COAST RESCUE',1.667*side,-.044,1.523,1.612,.215,NAVY,ENAMEL,yaw=side*pi/2)
    slab(s,1.631*side,0,2.614,.05,.872,.089,.017,NAVY)
    s.text('SLIDE TO OPEN',1.659*side,.066,2.614,.56,.053,WHITE,ENAMEL,yaw=side*pi/2)
    for j in range(2):
        z=-.372+j*.075
        wedge(s,[(z-.02,2.614),(z+.024,2.645),(z+.024,2.583)],side*1.652,side*1.66,YELLOW)
    # Cast release handle and high visibility reflector catches.
    s.loft([frame(side,xx,.953,1.523,.193-n,.311-n,.049-n*.52)
            for xx,n in ((1.649,0),(1.684,.018),(1.694,.034))],SLATE,ALLOY)
    s.poly(frame(side,1.695,.953,1.523,.133,.259,.033),BLACK,ALLOY)
    handhold(s,1.69*side,.953,1.523,.196,True,side,YELLOW)
    for delta in (-1,1):
        for i in range(3):
            b(1.654*side,delta*(.849+i*.073),1.229,.012,.049,.076,YELLOW,ENAMEL,lean=.41)
        rivet(s,1.691*side,.953,1.523+.128*delta,side,.009,LIGHT)
    b(1.499*side,0,1.693,.049,2.165,.061,SLATE,ALLOY)
    handhold(s,1.481*side,.866,1.388,.35,True,-side,ORANGE)
    ob=finish(s,'LiftSlide' if side==1 else 'LiftPort',root)
    finish(g,'LiftGlazingSlide' if side==1 else 'LiftGlazingPort',ob,glass=True)


def landing(root):
    s = Sculpture()
    for side in SIDES:
        x=1.544*side
        # Each skid has a bent toe, dark twin wear strips and curved struts.
        bent_pipe(s,[(x,-2.659,.139),(x,-2.43,.081),(x,-1.95,.081),
                     (x,1.856,.081),(x,2.093,.081),(x,2.247,.107),
                     (x,2.391,.163),(x,2.52,.245),(x,2.621,.351),(x,2.687,.473)],
                  .081,SLATE,ALLOY,12)
        s.tube((x,2.634,.375),(x,2.692,.482),.084,DARK,ALLOY,12)
        s.tube((x,2.665,.431),(x,2.684,.468),.086,YELLOW,ENAMEL,12)
        for z in (-1.937,-.97,.0,1.,1.856):
            s.tube((x,z-.231,.058),(x,z+.231,.058),.057,
                   GREY if z!=.0 else DARK,ALLOY,10)
        for z in (-1.794,1.688):
            bent_pipe(s,[(.551*side,z,.651),(1.159*side,z,.556),
                         (1.429*side,z,.368),(x,z,.106)],.084,WHITE,ENAMEL,12)
            s.tube((x,z-.147,.105),(x,z+.147,.105),.103,DARK,ALLOY,10)
            s.tube((1.191*side,z,.534),(1.399*side,z,.383),.092,ORANGE,ENAMEL,12)
            s.tube((1.411*side,z,.32),(x,z,.114),.089,SLATE,ALLOY,12)
        # Two non-slip footplates, with open tread edges for the boarding shot.
        for n,(xx,h,d,w) in enumerate(((1.815,.339,1.66,.28),(1.565,.681,2.04,.31))):
            slab(s,side*xx,0,h-.035,w,d,.07,.074,SLATE,ALLOY)
            s.box((xx+w*.5)*side,0,h-.033,.022,d-.084,.035,YELLOW,ENAMEL)
            for z in (-d*.437,d*.437):
                pipe(s,[(x,z,.105),(x,z,h-.056),(xx*side,z,h-.056)],
                     .028,SLATE,ALLOY,7)
            for k in range(21):
                s.box(xx*side,(k-10)*d*.044,h+.006,w-.057,.018,.012,GREY,ALLOY)
        # Float pod and strip lights forward of the entrance.
        for z in (-2.022,1.978):
            cylinder(s,[(x,z+a,.758,r,h) for a,r,h in [
                (-.51,.049,.041),(-.467,.134,.109),(-.391,.183,.151),
                (-.306,.199,.162),(.28,.201,.164),(.389,.177,.14),
                (.465,.118,.091),(.51,.055,.048)]],ORANGE,ENAMEL,16)
            for dz in (-.254,.238):
                cylinder(s,[(x,z+dz+a,.76,.214,.177) for a in (-.039,.039)],
                         NAVY,ALLOY,16)
                slab(s,side*1.757,z+dz,.76,.034,.061,.103,.012,GREY)
                rivet(s,side*1.773,z+dz,.76,side,.019,LIGHT)
            s.tube((x+side*.138,z,.754),(x+side*.225,z,.754),.124,NAVY,ALLOY,16,.111)
            s.tube((x+side*.219,z,.754),(x+side*.24,z,.754),.103,LIGHT,ALLOY,16,.092)
            s.tube((x+side*.236,z,.754),(x+side*.253,z,.754),.083,DARK,ALLOY,16,.078)
            s.tube((x+side*.251,z,.754),(x+side*.265,z,.754),.063,
                   '51ffd2' if side>0 else 'ff4432',GLOW,16,.049)
        # Rope recovery hooks and small rubber pads at the cabin corners.
        for z in (-1.27,1.237):
            s.tube((1.361*side,z,.631),(x,z,.807),.043,GREY,ALLOY,6)
            s.box(1.51*side,z,.826,.19,.104,.092,NAVY,ALLOY)
    finish(s,'LiftSkids',root)


def hoist(root):
    s=Sculpture()
    b=s.box
    for z in (-1.606,-1.206):
        pipe(s,[(1.19,z,2.994),(1.571,z,3.136),(1.904,z,3.136)],
             .052,IVORY,ALLOY,10)
        pipe(s,[(1.437,z,2.826),(1.913,z,3.117)],.043,GREY,ALLOY,9)
    # Winch motor, cooling fins, drum and an orange, clipped stowage hook.
    s.tube((1.884,-1.724,3.094),(1.884,-1.017,3.094),.155,ORANGE,ENAMEL,14)
    for j in range(11):
        z=-1.607+j*.026
        s.tube((1.884,z,3.094),(1.884,z+.017,3.094),.16,DARK,ALLOY,14)
    for z in (-1.706,-1.279,-1.063):
        s.tube((1.884,z,3.094),(1.884,z+.046,3.094),.176,GREY,ALLOY,12)
        rivet(s,2.057,z+.023,3.094,1,.014,LIGHT)
    b(1.954,-1.49,2.951,.228,.179,.127,SLATE,ALLOY)
    pipe(s,[(1.982,-1.489,2.908),(1.982,-1.489,2.476)],.013,LIGHT,ALLOY,8)
    s.cyl(1.982,-1.489,2.457,.059,.139,YELLOW,ENAMEL,10)
    pts=[(1.982,-1.489+.058*sin(.311*j),2.334+.06*cos(.311*j)) for j in range(17)]
    pipe(s,pts,.018,YELLOW,ENAMEL,6)
    pipe(s,[(1.22,-1.826,2.94),(1.43,-1.849,2.986),(1.721,-1.837,2.945),
            (1.882,-1.785,3.017),(1.882,-1.69,3.095)],.019,RUBBER,ALLOY,6)
    # Safe boarding white light above entrance.
    slab(s,1.528,.007,2.817,.166,.67,.094,.038,SLATE)
    b(1.568,.007,2.762,.147,.574,.029,'ffdfaa',GLOW)
    finish(s,'LiftHoist',root)



def transmissions(root):
    s=Sculpture()
    # Transmission and two streamlined turboshaft nacelles.
    slab(s,0,-.288,3.136,1.834,3.411,.579,.44,ORANGE,ENAMEL)
    s.hull([(0,.087,h,r,r) for h,r in ((3.349,.723),(3.681,.536),(3.736,.319),
                                        (3.918,.265),(3.962,.226))],IVORY,ALLOY,20)
    for h,r,k,col in ((3.926,.255,.07,DARK),(4.138,.134,.488,GREY),
                      (4.039,.398,.056,SLATE),(4.088,.311,.046,LIGHT),
                      (4.235,.168,.119,NAVY),(4.311,.179,.054,IVORY)):
        s.cyl(0,.087,h,r,k,col,ALLOY,18)
    for j in range(8):
        a=tau*j/8
        s.tube((.302*cos(a),.087+.302*sin(a),3.606),
               (.344*cos(a+.151),.087+.344*sin(a+.151),4.065),
               .033,'908176',ALLOY,8)
    for side in SIDES:
        x=.934*side
        cylinder(s,[(x,z,h,r,t) for z,h,r,t in
                    ((-2.947,2.759,.211,.218),(-2.41,2.984,.344,.291),
                     (-1.893,3.187,.414,.389),(-.254,3.319,.392,.368),
                     (.66,3.331,.436,.387),(1.472,3.281,.413,.364),
                     (1.777,3.248,.332,.309))],ORANGE,ENAMEL,20)
        # Recessed turbine intakes with a deep black throat and wire guard.
        for z,r,c in ((1.756,.319,SLATE),(1.809,.293,LIGHT),
                      (1.862,.264,DARK),(1.891,.074,GREY)):
            s.tube((x,z-.064,3.246),(x,z,3.246),r,c,ALLOY,22)
        for j in range(16):
            a=tau*j/16
            s.tube((x+.054*cos(a),1.879,3.246+.054*sin(a)),
                   (x+.251*cos(a+.23),1.884,3.246+.251*sin(a+.23)),
                   .011,'727578',ALLOY,5)
        # Cowl seams and oil cooler louvers.
        for z,r,h in ((-1.621,.424,3.211),(-.473,.414,3.282),
                      (.58,.451,3.31),(1.474,.415,3.283)):
            cylinder(s,[(x,z+a,h,r,r*.937) for a in (0,.032)],NAVY,ALLOY,20)
        for k in range(11):
            z=-1.431+.079*k
            s.box(side*1.355,z,3.284,.041,.047,.256,DARK,ALLOY,lean=-.244)
            s.box(side*1.382,z,3.27,.026,.025,.251,GREY,ALLOY,lean=-.244)
        s.box(side*1.364,.068,3.271,.026,.792,.258,WHITE,ENAMEL)
        s.text('KITE 71',side*1.382,.065,3.271,.644,.162,NAVY,ENAMEL,yaw=side*pi/2)
        # Heat-stained twin exhausts, nested cups with rolled rims.
        for x0,z0,h0,x1,z1,h1,r,c in (
            (.948,-1.819,3.242,1.069,-2.332,3.436,.242,'615b58'),
            (1.056,-2.212,3.404,1.127,-2.458,3.462,.251,'8a715d'),
            (1.092,-2.34,3.429,1.143,-2.497,3.465,.216,BLACK)):
            s.tube((x0*side,z0,h0),(x1*side,z1,h1),r,c,ALLOY,18)
    for x in (-.371,.371):
        s.tube((x,2.139,3.024),(x,2.244,3.425),.015,DARK,ALLOY,7)
    # Twin collision strobes and the roof-mounted rescue beacon.
    s.cyl(0,-1.807,3.427,.124,.089,NAVY,ALLOY,14)
    s.cyl(0,-1.807,3.509,.086,.101,'ff3018',GLOW,14,.061)
    finish(s,'LiftPower',root)


def boom(root):
    s=Sculpture()
    # A tapered, multi-station metal tail with a high lateral tail drive.
    sections=[(-9.934,2.885,.132,.157),(-9.65,2.856,.199,.221),
              (-8.964,2.809,.208,.232),(-8.49,2.769,.236,.255),
              (-7.688,2.717,.266,.274),(-6.27,2.592,.324,.334),
              (-5.159,2.493,.431,.379),(-4.268,2.326,.567,.465),
              (-3.687,2.141,.761,.586),(-3.19,1.967,.943,.685),
              (-2.915,1.921,1.115,.697)]
    for k,(a,b) in enumerate(zip(sections,sections[1:])):
        z,h,rx,ry=a
        col=(NAVY,ORANGE,ORANGE,WHITE,WHITE,WHITE,ORANGE,WHITE,ORANGE,WHITE)[k]
        cylinder(s,[(0,*a),(0,*b)],col,ENAMEL,20)
        if k not in (0,9):
            cylinder(s,[(0,z+t,h,rx+.008,ry+.008) for t in (0,.028)],NAVY,ALLOY,20)
    # Livery printed on a wide dorsal stripe, drive cover, aerial cable and skid.
    for side in SIDES:
        pts=[(x*side,z,y) for x,z,y in ((.246,-8.451,2.762),(.277,-7.688,2.704),
             (.335,-6.27,2.596),(.445,-5.166,2.491))]
        pipe(s,pts,.024,NAVY,ENAMEL,6)
        # A flat hardboard panel bonded to the changing radius of the boom.
        with s.frame(.365*side,-6.675,2.646,.059*side):
            s.box(0,0,0,.026,2.199,.359,IVORY,ENAMEL,lean=-.087)
            with s.frame(.024*side,0,0,side*pi*.5):
                # Compensate for the upward rake of the tail.
                begin=len(s.verts)
                s.text('COAST RESCUE',0,0,0,2.012,.243,NAVY,ENAMEL)
                for i in range(begin,len(s.verts)):
                    x,z,y=s.verts[i]
                    s.verts[i]=(x,z,y+(z-6.675)*.087)
        pipe(s,[(side*.366,-4.907,2.197),(side*.113,-7.26,1.946),
                (side*.137,-9.596,2.734)],.009,GREY,ALLOY,5)
        s.tube((side*.113,-7.26,1.946),(side*.15,-7.257,2.581),
               .023,IVORY,ALLOY,6)
    pipe(s,[(0,z,h+rh*.94) for z,h,rx,rh in sections],.049,LIGHT,ALLOY,10)
    pipe(s,[(0,-8.91,2.572),(0,-9.89,1.723),(0,-10.12,1.705)],.034,GREY,ALLOY,8)
    # Swept rudder, reinforced tail-rotor box and horizontal stabilizers.
    wedge(s,[(-8.82,2.798),(-9.673,4.648),(-10.34,4.688),(-9.956,2.738),
             (-9.595,2.153),(-9.381,2.164),(-9.19,2.777)],-.13,.13,ORANGE)
    wedge(s,[(-9.519,4.316),(-9.673,4.648),(-10.34,4.688),(-10.27,4.333)],
          -.138,.138,WHITE)
    wedge(s,[(-9.59,4.46),(-9.67,4.637),(-10.311,4.672),(-10.283,4.479)],
          -.141,.141,NAVY)
    for side in SIDES:
        s.text('71',side*.142,-9.789,3.931,.441,.414,WHITE,ENAMEL,yaw=side*pi/2)
        s.tube((side*.092,-9.485,3.616),(side*.293,-9.485,3.616),.178,
               SLATE,ALLOY,16,.121)
        if side>0:
            s.tube((.264,-9.485,3.616),(.451,-9.485,3.616),.087,GREY,ALLOY,12)
        s.loft([[(side*x,z+t,y+a) for t,a in ((-.4,.006),(-.13,-.052),
                 (.249,-.03),(.316,.022),(.215,.063),(-.21,.034))]
                for x,z,y in ((.177,-7.936,2.667),(1.883,-8.325,2.653),
                              (2.105,-8.517,2.669))],WHITE,ENAMEL)
        wedge(s,[(-8.909,2.653),(-8.62,3.183),(-8.38,3.173),(-8.172,2.662),
                 (-8.405,2.452),(-8.713,2.453)],side*2.062,side*2.132,ORANGE)
        s.ball(side*2.119,-8.571,3.177,.049,.057,.047,
               '47ffd7' if side==1 else 'ff382d',GLOW,9)
    s.cyl(0,-10.146,4.711,.074,.096,'ff4f32',GLOW,12)
    finish(s,'LiftBoom',root)


def rotors(root):
    s=Sculpture()
    s.cyl(0,0,-.105,.168,.384,SLATE,ALLOY,20)
    s.cyl(0,0,.006,.345,.112,GREY,ALLOY,22)
    s.cyl(0,0,.097,.244,.071,DARK,ALLOY,22)
    s.ball(0,0,.159,.245,.245,.127,ORANGE,ENAMEL,20)
    for k in range(5):
        with s.frame(0,0,0,k*tau/5):
            s.tube((.191,0,.022),(.951,0,.035),.082,GREY,ALLOY,10)
            s.tube((.456,0,.022),(.696,0,.027),.108,DARK,ALLOY,12)
            s.box(.839,0,.035,.483,.201,.126,SLATE,ALLOY,lean=.092)
            for side in SIDES:
                s.cyl(.383,side*.092,.08,.038,.055,LIGHT,ALLOY,8)
                s.tube((.217,side*.093,-.476),(.698,side*.093,-.026),.024,
                       LIGHT,ALLOY,8)
            # Thin swept foil with a bright rescue-yellow tip.
            def foil(x,w,offset,base):
                return [(x,offset+w*u,base+v+u*.016)
                        for u,v in ((-1,0),(-.68,-.022),(.86,-.012),(1,0),(.51,.022),(-.76,.029))]
            points=((.923,.108,.0,.028),(1.187,.182,.0,.042),
                    (2.047,.178,.008,.057),(5.78,.168,.055,.137),
                    (6.471,.162,.128,.146),(6.577,.158,.178,.147),
                    (6.754,.153,.233,.149),(6.989,.133,.36,.162),
                    (ROTOR_RADIUS,.072,.41,.166))
            for i,c in enumerate((SLATE,NAVY,SLATE,DARK,IVORY,DARK,YELLOW,YELLOW)):
                s.loft([foil(*p) for p in points[i:i+2]],c,ALLOY,caps=False)
            s.poly(foil(*points[-1]),YELLOW,ALLOY)
            pipe(s,[(x,offset-w,h) for x,w,offset,h in points[1:]],.008,GREY,ALLOY,4)
    finish(s,'LiftRotor',root,MAIN_AXIS)
    s=Sculpture()
    s.tube((-.094,0,0),(.081,0,0),.128,SLATE,ALLOY,14)
    s.tube((.061,0,0),(.15,0,0),.104,ORANGE,ALLOY,14,.035)
    for k in range(4):
        a=tau*k/4+.24
        def foil(t,r,w):
            return (.0,r*cos(a)-t*w*sin(a),r*sin(a)+t*w*cos(a))
        for lo,hi,c in ((.092,.28,GREY),(.28,1.096,NAVY),
                        (1.096,1.239,IVORY),(1.239,TAIL_RADIUS,RED)):
            outline=[foil(1,lo,.082),foil(-1,lo,.082),
                     foil(-1,hi,.084),foil(1,hi,.084)]
            wedge(s,[(p[1],p[2]) for p in outline],-.021,.021,c,ALLOY)
    finish(s,'LiftTail',root,TAIL_AXIS)
    # Low-opacity rotor wash proxies. The shot's material override provides
    # alpha and disables shadow casting. Actual blades continue to animate.
    for name,origin,r in (('LiftBlur',MAIN_AXIS,ROTOR_RADIUS),
                          ('LiftTailBlur',TAIL_AXIS,TAIL_RADIUS)):
        s=Sculpture()
        for lo,hi,cl in ((.146,.904,SLATE),(.923,.948,GREY),(.965,1.,YELLOW)):
            s.band(0,0,.076,r*hi,r*(hi-lo),cl,ALLOY,96)
        if name=='LiftTailBlur':
            s.verts=[(y,x,z) for z,x,y in s.verts]
        finish(s,name,root,origin,glass=True)



def build():
    """Create one complete rescue aircraft and return its editable Lift root."""
    RNG.seed(31071)
    root=empty('Lift',coll=CREW)
    body(root)
    for side in SIDES:
        door(root,side)
    landing(root)
    hoist(root)
    transmissions(root)
    boom(root)
    rotors(root)
    deck(root)
    cabin(root)
    details(root)
    static=[]
    for ob in root.children:
        if ob.name in ('LiftPort','LiftSlide'):
            contact_shading([ob])
        elif ob.name not in ('LiftTail','LiftRotor') and ob.display_type!='WIRE':
            static.append(ob)
    contact_shading(static)
    return root


def crew(s,side):
    """Seated pilot with a hinged helmet visor, rescue harness and boom mic."""
    b,t,p=s.box,s.tube,s.ball
    with s.frame(side*.603,1.782,0):
        suit=SLATE if side>0 else '566257'
        large=ORANGE if side>0 else 'd46f25'
        # Crash seat with armored backrest, head cushion and tubular base.
        for xx in (-.203,.203):
            b(xx,-.029,1.18,.126,.336,.349,GREY,ALLOY)
            t((xx,-.23,1.138),(xx,-.335,2.209),.036,SLATE,ALLOY,8)
        slab(s,0,.017,1.343,.55,.562,.131,.081,RUBBER,CANVAS)
        b(0,-.291,1.724,.542,.139,.842,SLATE,ALLOY,lean=.08)
        b(0,-.243,1.743,.484,.093,.72,DARK,CANVAS,lean=.08)
        slab(s,0,-.324,2.228,.416,.127,.221,.066,DARK,CANVAS)
        b(0,-.38,1.772,.354,.032,.224,IVORY,ALLOY)
        for j in range(5):
            b(-.149+j*.071,-.403,1.741,.036,.019,.018,RED if j==0 else NAVY,ALLOY)
        # Knees drawn towards the cabin pedals.
        p(0,.036,1.471,.207,.154,.134,suit,CANVAS,12)
        for sign in SIDES:
            t((sign*.105,.01,1.456),(sign*.167,.458,1.47),.112,suit,CANVAS,10,.078)
            p(sign*.167,.459,1.469,.09,.093,.104,suit,CANVAS,10)
            t((sign*.167,.461,1.458),(sign*.151,.593,1.15),.081,suit,CANVAS,10,.063)
            b(sign*.168,.515,1.45,.121,.056,.149,DARK,CANVAS,lean=.231)
            b(sign*.141,.649,1.111,.16,.259,.135,RUBBER,CANVAS,lean=.095)
            slab(s,sign*.141,.679,1.084,.167,.241,.046,.025,DARK)
            t((sign*.14,.574,1.192),(sign*.14,.604,1.132),.081,BLACK,CANVAS,9)
            # Upper wing in rescue orange, glove and fingers around each stick.
            shoulder=(sign*.203,-.034,1.889)
            elbow=(sign*.274,.124,1.663)
            wrist=(sign*.133,.384,1.693 if sign==1 else 1.636)
            p(*shoulder,.1,.114,.114,large,CANVAS,9)
            t(shoulder,elbow,.095,large,CANVAS,10,.068)
            t((sign*.236,.034,1.804),(sign*.248,.068,1.762),.09,IVORY,CANVAS,10,.085)
            p(*elbow,.072,.072,.067,SLATE,CANVAS,8)
            t(elbow,wrist,.075,suit,CANVAS,9,.055)
            t((sign*.165,.345,wrist[2]),wrist,.066,RUBBER,CANVAS,9,.064)
            p(sign*.124,.411,wrist[2],.058,.079,.059,DARK,CANVAS,8)
            for i in range(4):
                t((sign*.09,.415,wrist[2]-.029+i*.017),
                  (sign*.144,.453,wrist[2]-.029+i*.017),.009,DARK,CANVAS,5)
            pipe(s,[(sign*.077,.352,1.082),(sign*.091,.426,1.443),
                    (sign*.124,.411,wrist[2]+.046)],.021,SLATE,ALLOY,8)
            t((sign*.124,.411,wrist[2]-.072),
              (sign*.124,.411,wrist[2]+.069),.031,BLACK,ALLOY,8)
            s.cyl(sign*.127,.411,wrist[2]+.073,.016,.011,RED,ALLOY,7)
        s.hull([(0,z,y,w,d) for z,y,w,d in ((.025,1.422,.193,.123),(.003,1.54,.166,.126),
                (-.021,1.698,.192,.144),(-.044,1.871,.235,.169),
                (-.058,1.954,.206,.114),(-.048,2.01,.101,.096))],suit,CANVAS,14)
        # PFD and quick release straps, harness ring and a handheld radio.
        for sign in SIDES:
            t((sign*.164,.027,1.965),(sign*.118,.112,1.675),.068,large,CANVAS,10)
            pipe(s,[(sign*.122,.091,1.989),(sign*.162,.145,1.821),
                    (sign*.087,.182,1.662),(sign*.058,.128,1.556)],
                 .024,BLACK,CANVAS,6)
            b(sign*.142,.166,1.848,.054,.021,.069,YELLOW,ALLOY,lean=-.196)
            b(sign*.113,.173,1.748,.061,.023,.057,GREY,ALLOY)
            b(sign*.13,.128,1.566,.089,.064,.138,NAVY,CANVAS)
        t((0,.146,1.652),(0,.191,1.652),.044,GREY,ALLOY,10)
        t((0,-.058,1.976),(0,-.033,2.096),.083,DARK,CANVAS,10)
        p(0,-.034,2.154,.119,.125,.159,'ae785d',CANVAS,14)
        # Composite flight helmet, visor, headset, chin guard and cloth shroud.
        s.hull([(0,z,y,w,d) for z,y,w,d in ((-.05,2.097,.138,.142),(-.041,2.166,.153,.157),
                (-.053,2.262,.157,.173),(-.054,2.338,.122,.124),(-.051,2.371,.056,.064))],
               IVORY if side==1 else ORANGE,ALLOY,16)
        p(0,.064,2.182,.144,.11,.089,'15222b',LENS,16)
        p(0,.069,2.104,.109,.079,.081,SLATE,ALLOY,12)
        for sign in SIDES:
            t((sign*.119,-.022,2.166),(sign*.177,-.022,2.166),.087,DARK,ALLOY,12)
            t((sign*.174,-.022,2.166),(sign*.188,-.022,2.166),.064,GREY,ALLOY,12)
            t((sign*.188,-.022,2.166),(sign*.191,-.022,2.166),.031,ORANGE,ALLOY,10)
            t((sign*.078,-.015,2.349),(sign*.064,.061,2.307),.019,ORANGE,ALLOY,6)
        pipe(s,[(.169,.017,2.159),(.142,.093,2.089),(.043,.161,2.082)],.009,BLACK)
        p(.022,.159,2.079,.036,.017,.018,RUBBER,CANVAS,6)
        # Compact air hose and release latch.
        pipe(s,[(-.049,.128,2.083),(-.132,.172,2.022),(-.21,.104,1.909)],.021,DARK)


def deck(root):
    s=Sculpture()
    for side in SIDES:
        crew(s,side)
    slab(s,0,2.648,1.427,2.287,.319,.581,.14,DARK,ALLOY)
    slab(s,0,2.644,1.704,2.34,.356,.078,.11,SLATE,ALLOY)
    slab(s,0,1.965,1.316,.487,1.321,.324,.117,DARK,ALLOY)
    b=s.box
    for x in (-.857,-.456,0.,.456,.857):
        b(x,2.461,1.523,.346,.061,.241,SLATE,ALLOY)
        b(x,2.425,1.523,.298,.019,.192,'10343b',DIM)
        for j in range(6):
            b(x-.092+j*.032,2.41,1.557,.022,.008,.009,'6eaeb2',DIM)
        for j in range(3):
            b(x-.08+j*.091,2.41,1.492,.071,.008,.021,
              ('5ca4bd','77c587','cca059')[j],DIM)
        for sign in SIDES:
            s.tube((x+sign*.113,2.426,1.385),(x+sign*.113,2.397,1.385),
                   .022,GREY,ALLOY,8)
    for j in range(9):
        for i in range(4):
            b((i-1.5)*.092,1.62+.071*j,1.493,.057,.041,.019,
              RNG.choice((GREY,NAVY,RED,'3f8f8a')),DIM)
    # Overhead switch bank, headset cable and magnetic compass.
    slab(s,0,2.076,2.667,.488,1.028,.151,.088,NAVY)
    for j in range(6):
        b(0,1.797+j*.097,2.577,.369,.033,.029,GREY,ALLOY)
        b(.173,1.797+j*.097,2.546,.031,.028,.019,
          '88fff5' if j in (0,2) else 'dda329',DIM)
    finish(s,'LiftFlightCrew',root)



def cabin(root):
    s=Sculpture()
    b,t=s.box,s.tube
    # Rear crash seats and four-point harnesses. The right-hand side remains
    # clear from the steps through to x=0 for the survivor to board.
    for x in (.075,.788):
        slab(s,x,-1.999,1.242,.437,.451,.487,.066,SLATE)
        slab(s,x,-1.885,1.488,.615,.534,.149,.065,NAVY,CANVAS)
        slab(s,x,-2.206,1.883,.633,.154,.91,.056,SLATE,CANVAS)
        slab(s,x,-2.123,1.928,.55,.084,.724,.056,NAVY,CANVAS)
        slab(s,x,-2.18,2.304,.431,.177,.241,.032,DARK,CANVAS)
        for side in SIDES:
            dx=x+.284*side
            t((dx,-2.119,1.23),(dx,-2.121,2.261),.026,LIGHT,ALLOY,6)
            t((dx,-2.126,1.741),(dx,-1.637,1.741),.034,SLATE,ALLOY,6)
            b(dx,-1.849,1.772,.082,.429,.051,DARK,CANVAS)
            pipe(s,[(x+side*.173,-2.058,2.251),(x+side*.178,-2.023,1.95),
                    (x+side*.076,-1.969,1.664),(x+side*.071,-1.802,1.556)],
                 .027,'998063',CANVAS,5)
            b(x+side*.131,-1.999,1.861,.074,.044,.081,LIGHT,ALLOY)
        b(x,-1.809,1.586,.148,.096,.058,ORANGE,ALLOY)
    # Stretcher, anti-roll side rails, belted mattress and oxygen kit.
    x=-.902
    for z in (-1.142,.295):
        for side in SIDES:
            dx=x+.243*side
            t((dx,z,1.),(dx,z,1.264),.026,GREY,ALLOY,8)
            t((dx,z-.281,1.268),(dx,z+.263,1.01),.025,SLATE,ALLOY,7)
            b(dx,z,1.041,.105,.126,.093,NAVY,ALLOY)
    slab(s,x,-.418,1.294,.658,2.025,.081,.099,ORANGE,ALLOY)
    slab(s,x,-.418,1.373,.596,1.958,.144,.137,'4a6b72',CANVAS)
    slab(s,x,-1.143,1.494,.449,.388,.11,.077,IVORY,CANVAS)
    for z in (-.86,-.296,.237):
        b(x,z,1.452,.617,.079,.021,NAVY,CANVAS)
        b(x-.071,z,1.469,.106,.104,.033,LIGHT,ALLOY)
        for sign in SIDES:
            b(x+sign*.305,z,1.372,.022,.079,.157,NAVY,CANVAS)
    for side in SIDES:
        dx=x+.325*side
        pipe(s,[(dx,-1.348,1.296),(dx,-1.348,1.51),(dx,-1.227,1.618),
                (dx,.385,1.618),(dx,.489,1.524),(dx,.489,1.29)],.019,LIGHT,ALLOY,7)
        for j in range(4):
            z=-1.15+j*.441
            t((dx,z,1.316),(dx,z,1.617),.013,GREY,ALLOY,6)
    for i in range(2):
        xx=-1.121+i*.307
        s.box(xx,-2.146,1.05,.264,.329,.062,GREY,ALLOY)
        s.box(xx,-2.249,1.427,.154,.122,.788,SLATE,ALLOY)
        s.hull([(xx,-2.078,h,r,r) for h,r in
                ((1.07,.091),(1.102,.12),(1.817,.12),(1.911,.072),(1.941,.043))],
               '51a791' if i==0 else WHITE,ENAMEL,12)
        s.cyl(xx,-2.078,1.961,.031,.092,GREY,ALLOY,8)
        for h in (1.278,1.711):
            s.cyl(xx,-2.078,h,.125,.055,SLATE,ALLOY,12)
        t((xx,-2.078,2.01),(xx,-1.978,2.012),.029,YELLOW,ALLOY,9)
        pipe(s,[(xx,-2.078,1.948),(xx+.152,-2.05,1.949),
                (xx+.21,-2.017,1.807),(xx+.202,-1.955,1.442)],.011,DARK)
    # Stowage, heart monitor, rubberized field bags, cabin emergency lamps.
    slab(s,-1.05,.938,1.334,.647,.455,.735,.053,IVORY)
    for i in range(3):
        b(-.712,.928,1.173+i*.183,.034,.372,.155,GREY,ALLOY)
        b(-.688,.928,1.194+i*.183,.026,.183,.033,DARK,ALLOY)
    slab(s,-1.071,.938,1.967,.426,.407,.476,.037,SLATE)
    b(-.853,.939,1.994,.031,.342,.218,'103239',DIM)
    pipe(s,[(-.832,.805,1.97),(-.832,.866,1.97),(-.832,.884,1.995),
            (-.832,.902,1.956),(-.832,.931,2.049),(-.832,.943,1.944),
            (-.832,.961,1.974),(-.832,1.068,1.974)],.005,'66fbc3',GLOW,4)
    for j in range(5):
        b(-.827,.821+j*.049,1.818,.028,.027,.043,ORANGE if j==0 else IVORY,ALLOY)
    for j in range(3):
        z=-.934+.54*j
        slab(s,-.933,z,1.135,.47,.481,.251,.066,ORANGE if j==1 else NAVY,CANVAS)
        for k in (-1,1):
            b(-.691,z+k*.137,1.134,.014,.044,.212,GREY,CANVAS)
    for dx in (-1.107,-.441,.441,1.107):
        t((dx,-1.573,2.604),(dx,.923,2.604),.024,LIGHT,ALLOY,9)
        for z in (-1.559,.891):
            s.cyl(dx,z,2.658,.029,.139,SLATE,ALLOY,8)
    for z in (-1.336,.699):
        slab(s,0,z,2.698,.67,.196,.059,.051,SLATE)
        b(0,z,2.663,.577,.133,.019,'ffebb9',DIM)
        for i in range(5):
            b(.148*i-.291,z,2.646,.021,.154,.012,GREY,ALLOY)
    for side in SIDES:
        x=1.229*side
        b(x+side*.127,-1.618,1.376,.153,.192,.696,SLATE,ALLOY)
        b(x,-1.618,1.025,.279,.281,.049,GREY,ALLOY)
        s.cyl(x,-1.618,1.422,.139,.766,RED,ALLOY,12)
        s.cyl(x,-1.618,1.255,.144,.055,SLATE,ALLOY,12)
        s.cyl(x,-1.618,1.572,.146,.214,IVORY,ALLOY,12)
        s.cyl(x,-1.618,1.849,.064,.114,NAVY,ALLOY,9)
        b(x,-1.618,1.922,.187,.044,.064,GREY,ALLOY)
        pipe(s,[(x,-1.606,1.859),(x-.167*side,-1.527,1.824),
                (x-.178*side,-1.49,1.46)],.024,BLACK)
    finish(s,'LiftMedBay',root)


def details(root):
    s=Sculpture()
    # Keep the trailing door rails supported over the taper. These triangular
    # struts sit inboard of the moving skin and are visible while in flight.
    for side in SIDES:
        for z,x,lo,hi in ((-2.674,1.362,1.175,2.527),(-3.094,1.184,1.408,2.269),
                          (-3.426,.897,1.693,2.189)):
            for y,end in ((1.034,lo),(2.676,hi)):
                s.tube((1.466*side,z,y),(x*side,z,end),.028,SLATE,ALLOY,7)
                s.tube((1.459*side,z,y),(x*side,z+.142,end),.023,GREY,ALLOY,6)
                s.box(1.444*side,z,y,.083,.073,.075,LIGHT,ALLOY)
        s.box(1.48*side,-3.511,1.035,.091,.046,.087,ORANGE,ENAMEL)
        s.box(1.48*side,-3.511,2.683,.091,.046,.087,ORANGE,ENAMEL)
        # Curved handrails, service hatches, static wicks and repeated latch pins.
        pipe(s,[(side*.208,3.712,1.687),(side*.201,3.733,1.743),
                (side*.208,3.658,1.755)],.017,DARK)
        for z in (-1.032,.581):
            handhold(s,1.323*side,z,2.917,.4,False,side,DARK)
        for j in range(12):
            a= j*.20944+(pi if side==1 else 0)
            s.cyl(.714*cos(a),.087+.714*sin(a),3.405,.019,.027,LIGHT,ALLOY,6)
        s.tube((side*1.106,2.063,2.927),(side*1.509,2.181,3.042),
               .016,DARK,ALLOY,7,.008)
        s.tube((side*1.507,2.172,3.041),(side*1.631,2.241,3.144),
               .009,LIGHT,ALLOY,5,.004)
    # Dorsal rescue code and an asymmetric hi-vis check panel for top shots.
    slab(s,0,2.124,3.112,.993,.688,.115,.097,WHITE,ENAMEL)
    s.text('71',0,2.135,3.174,.684,.477,NAVY,ENAMEL,ground=True)
    for i in range(4):
        for j in range(2):
            s.quad(-.252+j*.171,.917+i*.125,3.435,.169,.126,
                   WHITE if (i+j)%2==0 else NAVY,ENAMEL)
    finish(s,'LiftService',root)

