"""Editable store frontage for the continuous, vertical opening shot.
Geometry uses studio (east, toward the camera, up). Run with Blender 5.x.
"""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from studio import *
import intro_room, intro_facade
R=random.Random(71309)
rf=R.uniform
metal='263037'
def done(s,key,pos=(0,0,0),coll='Sign painters',parent=None):
    return s.build('Prelude_'+key,pos,coll=coll,parent=parent)
def face(s,x,y,z,w,h,c,coat='Paint'):
    s.poly([(x-w*.5,y,z+h*.5),(x+w*.5,y,z+h*.5),(x+w*.5,y,z-h*.5),(x-w*.5,y,z-h*.5)],c,coat)
def signs():
    for j in range(2):
        s=Sculpture()
        x,h,front,w=(.2,14.,.20,6.0) if j==0 else (.2,4.8,.295,5.9)
        s.box(x,front-.114,h,w,.217,2.8,'525259','Corrode')
        s.box(x,front,h,w-.095,.021,2.68,'5d396b' if j==0 else 'ddccb2','Stained')
        for a in (-1,1):
            for edge,tone,dep in [(1.389,'4a4950',.082),(1.349,'929796',.074),(1.314,'252125',.067)]:
                s.box(x,front+.026,h+edge*a,w+.066,dep,.037,tone,'Steel')
            s.box(x+a*w*.5,front+.027,h,.073,.108,2.81,'84888b','Corrode')
            for k in range(18):
                s.tube((x-w*.5+.1+k*(w-.2)/17,front+.077,h+a*1.365),
                    (x-w*.5+.1+k*(w-.2)/17,front+.092,h+a*1.365),.017,'ae896b','Steel',7)
            # Bent up-and-over conduit, enamel shade, bulb and rear hardware.
            lx=x+(1.19 if j else 1.31)*a
            hy=h+1.35
            s.box(lx,front-.046,hy,.22,.27,.08,'212328','Corrode')
            for u in (-.067,.067):s.cyl(lx+u,front-.02,hy+.057,.02,.04,'a0745e','Steel',6)
            p=(lx,front,hy)
            for k in range(17):
                u=pi*k/16
                q=(lx,front+.35-.35*cos(u),hy+.255*sin(u))
                s.tube(p,q,.019,'303136','Steel',8)
                p=q
            s.cyl(lx,front+.70,hy-.009,.052,.172,'21262a','Steel',10)
            s.hull([(lx,front+.7,hy+k,r,r) for k,r in [(-.193,.16),(-.18,.164),(-.074,.119),(-.043,.073),(-.01,.064)]],'24252c','Steel',20)
            s.cyl(lx,front+.70,hy-.193,.164,.012,'55535a','Car',24)
            s.cyl(lx,front+.70,hy-.203,.146,.009,'ffeab2' if j else 'e8ceff','Weak',24)
            s.ball(lx,front+.70,hy-.207,.041,.041,.037,'ffeac4','Glow')
        # Enamel rust bleeding down the painted metal.
        for k in range(172):
            xx=rf(-w*.486,w*.486)+x
            top=h+rf(1.21,1.313) if k%3 else h-rf(.83,1.26)
            size=rf(.008,.034)
            s.poly([(xx,front+.012,top),(xx+size,front+.012,top+rf(.005,.042)),
                (xx+rf(-.018,.018),front+.012,top-rf(.01,.17))], R.choice(['422d45','301d35'] if j==0 else ['67574b','6e5646','8f867b']),'Paint')
        done(s,'StageBill' if not j else 'Salvage')
    # Pixel cut sheet in three enamel layers, faceted amber illuminated edges.
    glyphs=dict(F=[31,16,16,30,16,16,16],O=[14,17,17,17,17,17,14],
      G=[14,17,16,23,17,17,14],P=[30,17,17,30,16,16,16],
      R=[30,17,17,30,20,18,17],T=[31,4,4,4,4,4,4])
    pix=Sculpture()
    for i,k in enumerate('FOGPORT'):
        for j,row in enumerate(glyphs[k]):
            for u in range(5):
                if not (row & (16>>u)):continue
                x=.2+(i*6+u-20)*.119
                h=14.24+(3-j)*.124
                for gap,z,c in [(.096,.233,'170823'),(.071,.239,'a549b8'),(.043,.245,'572085')]:
                    face(pix,x,z,h-.009,.119+gap,.124+gap,c,'Paint')
                tone=['fff3ab','ffe38f','ffd05b','ffae49','fa8434','f56139','d13847'][j]
                face(pix,x,.253,h,.121,.125,tone,'Pixel')
                if R.random()<.56:face(pix,x-.031,.254,h+.032,.052,.052,'fff1a2' if j<5 else 'ff9f52','Pixel')
    pix.text('P   R   E   S   E   N   T   S',.2,.256,13.43,2.87,.188,'ffb975','Pixel')
    done(pix,'Arcade')
    title()

def title():
    # Outlined brush-cut characters. A licensed font from the project is embedded
    # as editable mesh contours, without copying marks from a recording.
    c=bpy.data.curves.new('Title ink','FONT')
    c.body='雾港撤离'
    c.align_x='CENTER'
    c.align_y='CENTER'
    c.resolution_u=5
    c.font=bpy.data.fonts.load(str(ASSET/'fonts'/'HarbourSC.otf'))
    temp=bpy.data.objects.new('Headline master',c)
    scene.collection.objects.link(temp)
    title=Sculpture()
    for border,d,y,cx,color,coat in [(.023,0,.321,0,'0d0911','Paint'),(.006,0,.326,0,'3d101c','Paint'),(.0004,0,.331,0,'eb2024','RedInk')]:
        c.offset=border
        bpy.context.view_layer.update()
        m=temp.to_mesh()
        # Use the reference em for all layers. Preserve internal stroke separation.
        pts=[]
        for v in m.vertices:
            p=v.co
            x=p.x*2.72
            h=(p.y+.013)*3.10
            pts.append((.2+x+h*.35+cx,y,5.014+h+.044*x+d))
        fs=[tuple(reversed(poly.vertices)) for poly in m.polygons]
        title.add(pts,fs,color,coat)
        temp.to_mesh_clear()
    bpy.data.objects.remove(temp,do_unlink=True)
    bpy.data.curves.remove(c)
    # The painted drop, chipped edges, and speed lines run below the main strokes.
    for i in range(55):
        xx=rf(-2.18,2.46)
        z=rf(4.62,5.57)+xx*.065
        w=rf(.05,.31)
        title.poly([(xx,.319,z),(xx,.319,z+.024),(xx-w,.319,z-.028)],'580c14','Paint')
    for i in range(34):
        x=rf(-2.26,2.34); h=rf(4.60,4.76)+x*.045
        length=rf(.079,.32)
        title.tube((x,.329,h),(x-.027,.329,h-length),.014,'a81a20','RedInk',6,.004)
        title.ball(x-.027,.329,h-length,.011,.008,.021,'a81a20','RedInk',6)
    # Hand-spaced green acid title with a torn black edge behind it.
    for j,ch in enumerate('DEAD TIDE'):
        if ch==' ':continue
        tilt=rf(-.11,.11)
        x=.18+.416*(j-4.)
        h=4.095+x*.037+rf(-.04,.033)
        vs,fs,w,a,cx,cy=lettering(ch)
        for n in range(10):
            k=2*pi*n/9
            u=.053*cos(k) if n<9 else 0.
            v=.055*sin(k) if n<9 else 0.
            pts=[]
            for px,py in vs:
                t=(px-cx)*.363/w
                p=(py-cy)*.471/a
                pts.append((x+t+tilt*p+u,.345+n*.001,h+p+v-t*.05))
            title.add(pts,[f[::-1] for f in fs],'131510' if n<9 else '98df37','Paint' if n<9 else 'AcidInk')
    done(title,'DeadTide')

def posters():
    s=Sculpture()
    x=2.06
    for j,y in enumerate((7.91,10.82)):
        s.box(x,.055,y,2.06,.06,2.61,'373036','Steel')
        s.box(x,.093,y,2.01,.033,2.55,'2f3038' if j==0 else '6a479c','Stained')
        for a in (-1,1):
            s.box(x+a*.999,.123,y,.053,.054,2.58,'464746','Corrode')
            for k in range(5):
                s.box(x+a*.978,.157,y-1.12+k*.56,.021,.018,.035,'796552','Steel')
            s.box(x,.141,y+a*1.255,2.04,.072,.041,'322e2a','Steel')
        r='dc4329' if not j else 'ffc952'
        s.text('KEEP CLEAR' if not j else 'MIDNIGHT',x,.121,y+.925,1.46,.253,r,'Paper')
        s.text('QUARANTINE   06' if not j else 'R A D I O',x,.121,y-.906,1.43,.21,r,'Paper')
        if j:
            # Lighthouse, crescent and two sweeping beams
            s.tube((x,.119,y),(x,.121,y),.61,'ffc955','Paint',48)
            s.tube((x+.17,.122,y+.1),(x+.17,.127,y+.1),.555,'382654','Paint',48)
            s.poly([(x-.23,.13,y-.61),(x-.106,.13,y+.23),(x+.107,.13,y+.23),(x+.23,.13,y-.61)],r,'Paint')
            for o in [-1,1]:
                s.poly([(x+o*.11,.132,y+.33),(x+o*.85,.132,y+.59),(x+o*.83,.132,y+.21)],r,'Paint')
            for t in [-1,0,1]:face(s,x+.092*t,.134,y+.28,.013,.181,r)
            for t in [.12,.39]:face(s,x,.134,y+t,.34,.056,r)
            for t in range(3):face(s,x,.141,y-.53-.077*t,1.51-.08*t,.041,r)
        else:
            for k in range(3):
                a=2*pi*k/3
                for n in range(14):
                    t=a+(n-7)*.092
                    s.poly([(x+rad*sin(t+phi),.123,y+.018+rad*cos(t+phi)) for rad,phi in [(.21,0),(.632,0),(.632,.092),(.21,.092)]],r)
            s.tube((x,.12,y+.018),(x,.127,y+.018),.15,r,'Paint',20)
    s.text('NO   SIGNAL',-.786,.061,9.35,2.28,.257,'872427','Paint')
    s.text('EVAC   /   06',-1.08,.061,6.521,1.58,.166,'d9b884','Paint')
    for j in range(3):
        y=[6.52,9.35,12.25][j]
        xx=2.06 if j!=1 else -.87
        s.box(xx,.28,y,.41,.22,.082,'242126','Steel')
        s.box(xx,.28,y+.051,.335,.128,.025,'fff2c2','Weak')
        s.box(xx,.15,y,.039,.289,.072,'342e25','Steel')
    done(s,'Warnings')

def storefront():
    # Interlocking steel slats, separately hinged as they run onto the drum.
    for k in range(30):
        s=Sculpture()
        h=.1
        col=R.choice(['9f9faa','adaeb6','a0a0aa','a1a7ae'])
        for i,(y,z,b,c) in enumerate([(0.,-.051,.017,-.032),(.017,-.032,.022,.025),(.022,.025,.016,.037),(.016,.037,-.004,.05)]):
            s.poly([(-2.36,y,z),(-2.36,b,c),(2.36,b,c),(2.36,y,z)],col,'Shutter',True)
        s.box(0,-.008,-.002,4.72,.013,.097,'282732','Corrode')
        s.box(0,.011,-.046,4.72,.017,.009,'34343b','Steel')
        for sign in (-1,1):
            s.box(sign*2.126,.023,0,.068,.016,.094,'49454a','Corrode')
            s.tube((sign*2.126,.03,0),(sign*2.126,.037,0),.013,'897469','Steel',6)
        if k==0:
            s.box(0,.017,.009,4.7,.066,.103,'24262a','Corrode')
            s.box(0,.047,-.023,4.7,.022,.039,'14171b')
            for x in (-1.93,.0,1.93):
                for a in (-1,1):
                    s.tube((x+a*.118,.025,.076),(x+a*.118,.092,.076),.014,'958879','Steel')
                s.tube((x-.13,.088,.076),(x+.13,.088,.076),.013,'888785','Steel')
        # Continuous projected weathering as the shutter rolls up.
        ob=done(s,'Slat%02d'%k,(.2,-.044,.05+k*h),coll='Roll door')
        if ob.data.uv_layers:
            for pt in ob.data.uv_layers.active.data:pt.uv.y+=k*h/3.6
    s=Sculpture()
    s.box(.2,.041,3.138,4.89,.482,.361,'524b44','Corrode')
    s.box(.2,.309,3.152,4.925,.061,.19,'302f2c','Steel')
    for i in range(55):
        x=-2.17+i*.087
        s.box(x,.348,3.157,.035,.036,.166,'3f3c3b','Steel')
    s.box(1.99,.388,3.151,.415,.023,.126,'ae996c','Car')
    s.text('06 - G',1.99,.403,3.151,.335,.083,'251f1c','Paint')
    done(s,'Hood',coll='Roll door')
    # A level patch for camera-space planar reflections surrounded by broken curb asphalt.
    s=Sculpture()
    s.quad(.2,5.8,-.002,17.,12.1,'e8efff','Paver')
    done(s,'RainMirror',coll='Tenements')
    s=Sculpture()
    for x in (-4.1,-2.06,0,2.,4.04):
        s.box(x,3.981,.005,2.01,.275,.11,'acb3ad','Cast')
        for n in range(3):
            s.box(x+rf(-.83,.83),4.119,.015,.023,.022,.09,'585554','Cast')
    s.box(0,6.71,-.134,16.,4.71,.24,'ffffff','Tarmac')
    done(s,'Apron',coll='Tenements')

def crow():
    s=Sculpture()
    s.ball(.014,0,.138,.145,.057,.083,'181b23','Armour',13)
    s.ball(.132,0,.212,.072,.049,.073,'22252e','Armour',11)
    s.tube((.183,0,.219),(.279,0,.19),.031,'454648','Steel',8,.002)
    for a in (-1,1):
        s.ball(.151,a*.046,.225,.008,.007,.007,'cbb996','Weak',6)
        s.tube((.026,a*.024,.093),(-.013,a*.022,.019),.006,'403531')
        for t in (-1,0,1):s.tube((-.013,a*.022,.019),(.058,.025*a+.021*t,.007),.005,'423b34','Steel',6,.001)
    for k in range(6):
        s.tube((-.07,0,.128),(-.243,.012*(k-2.5),.095),.028,'1c222c','Fabric',6,.008)
    root=done(s,'Kite',(1.85,.212,12.594),coll='Rook')
    for a in [-1,1]:
        s=Sculpture()
        s.tube((0,0,0),(.056,.162*a,.025),.045,'232834','Armour',7,.035)
        for i in range(11):
            s.tube((.064-.019*i,.018*i*a,.018),(.148-.043*i,(.155+.022*i)*a,.06-.004*i),.031,'232631' if i%2 else '161924','Armour',6,.011)
        done(s,'Wing'+('L' if a==-1 else 'R'),(.021,.043*a,.161),coll='Rook',parent=root)

intro_facade.build()
intro_room.build()
signs()
posters()
storefront()
crow()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.shading.color_type='VERTEX'
            v.shading.show_cavity=True
            v.shading.cavity_type='WORLD'
            v.overlay.show_extras=False
            v.region_3d.view_rotation=Vector((.3,-13,1.1)).to_track_quat('Z','Y')
            v.region_3d.view_location=(.18,0,6.48)
            v.region_3d.view_distance=20.
save('Prologue')
