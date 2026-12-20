"""Original Fog Harbour field crew. Sculpted in metres in studio's east/south/up axes.

Each mobile part keeps its own mesh origin and carries its material variation in
the Tint corner attribute. The runtime can instance the same asset repeatedly.
"""
from dataclasses import dataclass
from math import cos, sin, pi, tau, sqrt
from random import Random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from studio import Sculpture, empty, paint

FABRIC="Fabric"
GLOW="Glow"
METAL="Steel"
PLATE="Armour"
GLASS="Glass"
TAR="161b1f"
INK="252b32"
BRASS="bd8549"
SILVER="8e9491"
AMBER="eb8a26"
CLARET="67111e"
LIVER="360f18"
TENDON="ac4a43"
BONE="d4ba94"
MINT="90fbec"

@dataclass(frozen=True)
class Role:
    name: str
    coat: str
    denim: str
    skin: str
    hair: str
    blood: str
    girth: float
    height: float

ROLES=[
    Role("Ranger","ec8c22","2c393e","b18b64","523824","6a3822",1.00,1.00),
    Role("Drifter","80745b","414852","8c957d","44372b","641c21",1.018,1.025),
    Role("Patient","56978f","576971","acaa97","55493d","7e2220",.888,.97),
    Role("Runner","b72f26","392831","b07769","37242a","641d21",.925,.979),
    Role("Brute","4d3b42","342f36","9c6d68","463331","74192b",1.24,1.035),
    Role("Deputy","3b5062","2f3541","898774","403431","6b151e",1.00,1.012),
    Role("Clerk","b5aba2","494037","a29a86","382d28","751321",.945,.989),
    Role("Rigger","a09439","44555b","90786f","3b3631","692124",1.04,.989),
]

def blend(a,b,weight):
    w=min(1.,max(0.,weight))
    a,b=paint(a),paint(b)
    return tuple(a[i]*(1-w)+b[i]*w for i in range(3))+(1.,)

def tint(a,k):
    p=paint(a)
    return tuple(max(0.,min(1.,v*k)) for v in p[:3])+(1.,)

def roundbox(v,sharpness):
    return (1 if v>=0 else -1)*abs(v)**sharpness

def ring(n=10,phase=0):
    return [tau*j/n+phase for j in range(n)]


def bake_seams(geo,ids,inks):
    """Short-range, pose-independent ambient occlusion in the shared Tint layer.

    Cast only against this rigid piece. The arms, pack and interchangeable
    weapons should never leave a stationary shadow on the moving body.
    """
    limit=.095
    tree=BVHTree.FromPolygons([v.co for v in geo.vertices],[p.vertices[:] for p in geo.polygons])
    # Equal projected area samples on a disk, lifted onto a hemisphere.
    rays=[]
    for j in range(24):
        a=j*2.39996323
        r=sqrt((j+.5)/24)
        rays.append((r*cos(a),r*sin(a),sqrt(1.-r*r)))
    gains=np.ones(len(geo.vertices),dtype=np.float32)
    for i,v in enumerate(geo.vertices):
        n=v.normal
        if n.length_squared<.99:continue
        u=n.orthogonal().normalized()
        w=n.cross(u)
        origin=v.co+n*.0015
        obscured=0.
        for x,y,z in rays:
            d=tree.ray_cast(origin,u*x+w*y+n*z,limit)[3]
            if d is not None:obscured+=1.-d/limit
        gains[i]=1.064+.091*n.z-.51*obscured/len(rays)
    # Preserve the colour and energy of every lamp, visor and reflector.
    solid=np.array([m.name in (FABRIC,PLATE,METAL) for m in geo.materials])
    use=np.repeat([solid[p.material_index] for p in geo.polygons],
                  [p.loop_total for p in geo.polygons])
    inks[use,:3]*=gains[ids[use],None]


class Carving(Sculpture):
    """Soft sliced forms, sharp seams and vertex-baked stains."""
    def __init__(self,role,seed):
        super().__init__()
        self.role=role
        self.name=role.name
        self.rand=Random(205+71*seed)
        self.colors={}
        self.rounded=[]

    def join(self,name,parent,pos):
        # Small belt or boot buckles keep their tint without adding a
        # separate draw call for each leg on every crowd character.
        trim={"Paint","Steel","Armour"} if "Thigh" in name or "Shin" in name else {"Paint"}
        self.coats[:]=[FABRIC if coat in trim else coat for coat in self.coats]
        m=self.build(name,pos,parent=parent,coll=self.name)
        geo=m.data
        for a,b in self.rounded:
            for i in range(a,b):
                geo.polygons[i].use_smooth=True
        # A corner colour is shared on continuous folds but allowed to
        # break on hems, body armour, scars and stitched-on patches.
        ids=np.empty(len(geo.loops),dtype=np.int32)
        geo.loops.foreach_get("vertex_index",ids)
        c=geo.color_attributes["Tint"].data
        inks=np.empty(len(ids)*4,dtype=np.float32)
        c.foreach_get('color_srgb',inks)
        inks=inks.reshape((-1,4))
        for j,vi in enumerate(ids):
            if vi in self.colors: inks[j]=self.colors[vi]
        if self.role in ROLES and name.startswith(self.name):
            bake_seams(geo,ids,inks)
        c.foreach_set("color_srgb",inks.ravel())
        geo.update()
        self.rounded.clear()
        self.colors.clear()
        Sculpture.__init__(self)
        return m

    def sculpt(self,sections,col,finish=FABRIC,*,smooth=True,closed=True,caps=True,shade=None):
        # A row can be a full ring or an open fabric strip.
        sides=len(sections[0])
        assert sides>=2 and len(sections)>1 and all(len(s)==sides for s in sections)
        verts=[v for r in sections for v in r]
        k=len(self.verts)
        if shade is not None:
            for i,(x,y,z) in enumerate(verts):
                self.colors[k+i]=paint(shade(i//sides,i%sides,x,y,z))
        fs=[]
        for i in range(len(sections)-1):
            for j in range(sides if closed else sides-1):
                f=i*sides+j
                g=i*sides+(j+1)%sides
                fs.append((f,g,g+sides,f+sides))
        if smooth:
            self.rounded.append((len(self.faces),len(self.faces)+len(fs)))
        if caps and closed:
            fs+= [tuple(reversed(range(sides))),tuple(range((len(sections)-1)*sides,len(verts)))]
        self.add(verts,fs,col,finish)

    def form(self,sections,col,finish=FABRIC,n=10,box=.95,*,phase=0,distort=None,**kw):
        result=[]
        for k,(x,y,z,u,v) in enumerate(sections):
            row=[]
            for j,a in enumerate(ring(n,phase)):
                pos=(x+u*roundbox(cos(a),box),y+v*roundbox(sin(a),box),z)
                row.append(distort(k,j,a,*pos) if distort else pos)
            result.append(row)
        self.sculpt(result,col,finish,**kw)

    def apple(self,x,y,z,w,d,h,c,finish=FABRIC,n=8,*,distort=None,**kw):
        self.form([(x,y,z+k*h,w*sqrt(1-k*k),d*sqrt(1-k*k)) for k in (-.955,-.52,.2,.83,.98)],
                  c,finish,n,distort=distort,**kw)

    def taper(self,sections,col,finish=FABRIC,n=8,*,axis=None,phase=0,distort=None,**kw):
        # Parallel transport keeps textile seams aligned through bent wrists.
        ps=[Vector(s[0]) for s in sections]
        rows=[]
        prev=Vector(axis) if axis else None
        for k,(point,r) in enumerate(sections):
            tangent=(ps[min(k+1,len(ps)-1)]-ps[max(0,k-1)]).normalized()
            if prev is None or abs(tangent.dot(prev))>.996:
                prev=tangent.orthogonal().normalized()
            v=tangent.cross(prev).normalized()
            u=v.cross(tangent)
            rx,ry=r if type(r)==tuple else (r,r)
            prev=u
            row=[]
            for j,a in enumerate(ring(n,phase)):
                pt=tuple(ps[k]+u*rx*cos(a)+v*ry*sin(a))
                row.append(distort(k,j,a,*pt) if distort else pt)
            rows.append(row)
        self.sculpt(rows,col,finish,**kw)

    def rod(self,p,q,w,c,finish=FABRIC,n=6,end=None):
        self.taper([(p,w),(q,w if end is None else end)],c,finish,n)

    def patch(self,vs,c,finish=FABRIC):
        # A smooth, slightly cambered panel may be concave. Triangulation
        # happens in the exporter along its shortest diagonals.
        self.poly(vs,c,finish)

    def ribbon(self,points,c,width,finish=FABRIC):
        """Width is a 3-vector, not a scalar."""
        rows=[[tuple(Vector(pt)-Vector(width)*.5),tuple(Vector(pt)+Vector(width)*.5)] for pt in points]
        self.sculpt(rows,c,finish,closed=False,smooth=False)

    def seam(self,points,c,r=.006,finish=FABRIC,n=4):
        self.taper([(p,r) for p in points],c,finish,n)

    def cloth(self,col,weight=.083,*,zones=(),bands=(),hems=()):
        """Per-ring and per-vertex colour variation rather than extra materials."""
        def tone(k,j,x,y,z):
            c=paint(col)
            if k in bands:c=paint(bands[k])
            if k in hems:c=tint(c,.65)
            for cx,cy,cz,rad,shade in zones:
                rx,ry,rz=rad if isinstance(rad,tuple) else (rad,rad,rad)
                d=((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2
                if d<1.24:c=blend(c,shade,(1.18-d)*self.rand.uniform(.63,1.28))
            return tint(c,1.+self.rand.uniform(-weight,weight))
        return tone

    def fray(self,x,y,z,w,h,c,side=1,count=4,delta=.01):
        # Torn triangular ends, following the cut instead of floating
        # detached panels of fabric beside the character.
        for i in range(count):
            u=x-w*.5+i*w/count
            a=self.rand.uniform(.35,1.2)
            self.patch([(u,y,z),(u+w/count*a,y,z+.002),(u+w/count*.67,y+side*delta,z-h*a)],tint(c,self.rand.uniform(.7,1.1)))

def footwear(t,side):
    hero=t.name=="Ranger"
    brute=t.name=="Brute"
    runner=t.name=="Runner"
    barefoot=t.name=="Patient" and side<0
    sole="382d28" if t.name=="Clerk" else "202327"
    boot={"Ranger":"383932","Rigger":"79543b","Clerk":"4a352d","Deputy":"282b29",
          "Runner":"9b3a31","Patient":"91a39f","Drifter":"453834","Brute":"382e35"}[t.name]
    w=1.23 if brute else (.93 if t.name=="Patient" else 1.)
    # Sole is level at z = -0.50 from the knee attachment.
    if barefoot:
        t.form([(0,.065,-.489,.071,.148),(0,.049,-.461,.079,.147),
                (0,.018,-.414,.065,.098),(0,-.006,-.383,.053,.066),
                (0,-.013,-.293,.06,.064)],t.role.skin,n=8,box=.82,
               shade=t.cloth(t.role.skin,.14,hems=[0,1]))
        for f in range(5):
            t.rod((side*(f-2)*.026,.157,-.461),(side*(f-2)*.027,.226-f*.006,-.468),.016,
                  blend(t.role.skin,LIVER,.45),n=5,end=.012)
        return
    top=-.21 if hero or brute or t.name in ("Deputy","Rigger") else -.301
    sole_col=sole if not runner else "82755c"
    t.form([(0,.064,-.497,.084*w,.154),(0,.061,-.482,.095*w,.17),(0,.062,-.44,.093*w,.173)],
           sole_col,n=10,box=.65,shade=t.cloth(sole_col,.07,hems=[0]))
    upper=[(0,.062,-.444,.093*w,.167),(0,.066,-.411,.092*w,.166),
           (0,.046,-.384,.088*w,.142),(0,.004,-.337,.085*w,.092),
           (0,-.012,top-.024,.076*w,.081),(0,-.01,top,.079*w,.081)]
    t.form(upper,boot,n=10,box=.75,shade=t.cloth(boot,.12,hems=[0,5]))
    # Leather pleat and lacing over the tongue
    t.ribbon([(0,.189,-.385),(0,.153,-.364),(0,.104,-.336),(0,.086,-.316)],
             tint(boot,.78),(.101*w,0,0))
    for j in range(3 if not hero else 5):
        t.ribbon([(-.041*w,.184-.023*j,-.381+.014*j),(.041*w,.174-.023*j,-.374+.014*j)],
                 "aea184" if runner else tint(boot,1.65),(0,.011,.009))
    if hero or brute or t.name=="Rigger":
        for i in range(5):
            t.box(0,-.055+i*.055,-.491,.154*w,.032,.015,TAR)
        t.form([(0,-.01,top-.03,.098*w,.106),(0,-.01,top,.098*w,.106)],TAR,n=8)
    if hero:
        # Wrap the rubber heel counter around the back and up to the pull tab.
        heel=[]
        for z,w,d in [(-.464,.092,.114),(-.435,.098,.115),(-.376,.087,.1),(-.351,.082,.099)]:
            heel.append([(w*cos(a),d*sin(a),z+.046*sin(a) if z>-.39 else z)
                         for a in [pi*.93+i*pi*.114 for i in range(11)]])
        t.sculpt(heel,"202628",closed=False,
                 shade=lambda k,*_:("171c20","3d4647","343937","555547")[k])
        t.form([(0,-.011,z,r,r+.009) for z,r in
                [(-.336,.085),(-.321,.089),(-.301,.081),(-.286,.088),(-.255,.087),(-.236,.093)]],
               boot,n=10,caps=False,shade=lambda k,*_:("22292a","484e43","21272a","585642","393a33","594a33")[k])
        t.taper([((0,-.095,-.39),(.027,.012)),((0,-.105,-.283),(.028,.009)),
                 ((0,-.123,-.194),(.027,.007)),((0,-.087,-.189),(.027,.007)),
                 ((0,-.067,-.229),(.023,.007))],"282d2d",n=6,axis=(1,0,0))
        t.box(0,-.117,-.277,.047,.009,.046,"c78037",lean=.19)
        t.box(0,-.12,-.273,.049,.01,.015,"f1cd81",lean=.19)
        for s in [-1,1]:
            t.box(s*.062,-.088,-.417,.061,.014,.021,"9a7545",yaw=-s*.8)
            for i in range(3):
                t.box(.093*s,.039+i*.056,-.475,.014,.036,.029,"151b1f")
    if runner:
        for dy in [.03,.06]:
            t.ribbon([(.09*side,dy,-.372),(.088*side,dy+.046,-.432)],"c6b8a1",(0,.018,0))

def field_trousers(t,side,knee):
    # The split seat travels with the hips. Each fold winds around the leg
    # from the outside pocket towards the inside seam at the knee.
    cut=[(-.475,.061,.064,.022,"172128"),(-.417,.091,.092,.019,"374552"),
         (-.381,.105,.104,.004,"495b60"),(-.359,.089,.093,.007,"1d2b31"),
         (-.332,.103,.103,.012,"303d40"),(-.295,.109,.111,.009,"39484a"),
         (-.272,.116,.128,-.001,"52625e"),(-.252,.108,.109,.002,"24313a"),
         (-.216,.117,.126,.008,"3b524f"),(-.175,.114,.123,.008,"303e42"),
         (-.114,.129,.144,-.003,"425154"),(-.068,.135,.158,-.019,"364348"),
         (.002,.129,.151,-.014,"26343c"),(.038,.113,.121,.001,"252d30")]
    sections=[]
    for z,w,d,y,c in cut:
        f=min(1,max(0,(z+.37)/.34))
        sections.append((knee*(1.-f)-.015*side*f,y,z,w,d))
    def fold(k,j,a,x,y,z):
        offset=.016*sin(a*2+.42*k)+.009*side*cos(a)
        if k in (2,3,6,7,8,9):z+=offset
        if k in (8,9,10,11):y+=.008*sin(4*a+.44*k)
        return x,y,z
    t.form(sections,t.role.denim,n=12,box=.89,distort=fold,
           shade=lambda k,j,*_:tint(cut[k][4],1+.082*sin(2.7*j+.5*side)))
    # Rear reinforcement is shaped over the seat, with a folded pocket flap.
    for upper in (False,True):
        widths=[(.092,-.12,-.136),(.107,-.071,-.181),(.102,-.028,-.177)]
        if upper:widths=[(.099,-.062,-.191),(.107,-.043,-.19),(.1,-.021,-.177)]
        rows=[[(x*w-.017*side,y+.044*x*x,z+.012*abs(x)) for x in (-1,-.6,0,.6,1)]
              for w,z,y in widths]
        t.sculpt(rows,"47534d" if upper else "253339",closed=False)
    t.box(-.01*side,-.192,-.063,.034,.013,.045,"746740")
    t.box(-.01*side,-.201,-.063,.023,.007,.02,"bab28b")


def lower_body(t,root,side,label):
    hero,brute=t.name=="Ranger",t.name=="Brute"
    r=t.role
    w=r.girth
    c=r.denim
    knee=side*.024
    torn=(t.name not in ("Ranger","Deputy","Clerk") and side<0)
    loose=t.name in ("Patient","Drifter","Rigger")
    seamy="272728" if not hero else "59645e"
    if hero:
        field_trousers(t,side,knee)
    else:
        t.form([(knee,.024,-.475,.059*w,.066), (knee,.021,-.425,.084*w,.089),
                (knee,.014,-.357,.087*w,.093), (knee*.95,.009,-.328,.097*w,.103),
                (knee*.44,.011,-.233,.101*w,.114),(0,0,-.118,.119*w,.122),
                (-side*.012,-.006,-.072,.127*w,.121),(-.02*side,0,.031,.113*w,.114)],
               c,n=9,phase=pi/2,
               distort=lambda k,j,a,x,y,z:(x,y,z+(.017*sin(a*2+.3*k) if k in [2,3,6] else 0)),
               shade=t.cloth(c,.099,hems=[0,2,7],
                            zones=[(.087*side,.081,-.21,(.124,.135,.186),r.blood)]))
    # Outside seam and off-centre cargo pockets
    t.seam([(.106*w*side,0,-.107),(.125*w*side,.015,-.268),(.109*w*side,.02,-.363)],seamy,.004)
    if t.name in ("Ranger","Deputy","Rigger","Brute"):
        if hero:
            relief_box(t,(.111*side,-.008,-.198),(.065,.174,.173),"3e4b45")
            relief_box(t,(.127*side,-.009,-.144),(.041,.181,.064),"626b58")
            for n in [-1,1]:
                t.box(.147*side,.05*n,-.213,.019,.021,.129,"1c272a")
                t.box(.156*side,.05*n,-.214,.013,.031,.036,"81826a",PLATE)
            t.rod((.143*side,0,-.143),(.156*side,0,-.143),.01,"aa926c",METAL,n=6)
        else:
            t.box(.108*w*side,-.009,-.198,.051,.172,.166,tint(c,1.28))
            t.box(.124*w*side,-.012,-.145,.036,.18,.063,tint(c,1.64))
        if not hero:t.box(.144*w*side,.026,-.152,.01,.033,.034,TAR)
        if hero:
            t.form([(knee,.011,z,.114,.12) for z in (-.354,-.307)],TAR,n=12,caps=False)
            t.box(.126*side,.017,-.33,.019,.093,.046,"69716a")
    elif not hero:
        t.fray(knee,.107,-.374,.079,.041,tint(c,1.14))
    thigh=t.join(t.name+"Thigh"+label,root,(side*(.167 if brute else .146),0,.94))
    calf_color=r.skin if torn else c
    t.form([(0,-.02,-.371,.056*w,.063),(0,-.022,-.293,.073*w,.071),
            (0,-.018,-.252,.08*w,.084),(0,-.031,-.165,.084*w,.101),
            (0,-.007,-.081,.077*w,.088),(0,.018,-.038,.081*w,.084),
            (0,.014,.027,.076*w,.084),(0,.015,.067,.052*w,.061)],
           calf_color,n=9,phase=pi/2,distort=lambda k,j,a,x,y,z:(x,y,z+(.013*sin(a*2) if k==2 else 0)),
           shade=t.cloth(calf_color,.10,hems=[0,1,7],zones=() if hero else
                        [(.017,.074,-.111,(.147,.138,.123),r.blood)]))
    if hero or brute or t.name=="Deputy":
        t.form([(0,.093,z,u*w,v) for z,u,v in [(-.134,.051,.019),(-.093,.089,.044),
                (.009,.105,.047),(.065,.073,.018)]],tint(c,.75),n=8,box=.68)
        t.form([(0,.126,z,u*w,v) for z,u,v in [(-.106,.052,.015),(-.068,.078,.028),
                (.016,.09,.032),(.048,.055,.015)]],tint(c,1.43),n=8,box=.68,smooth=False)
        t.box(0,.159,-.024,.111*w,.008,.018,AMBER if hero else INK)
        if hero:
            for k in [-1,1]:
                t.box(0,.158,-.024+.035*k,.105,.008,.009,"272e2e")
                t.rod((.067*k,.143,-.024),(.067*k,.153,-.024),.008,"9f967e",PLATE,n=6)
            # Bellows of ripstop fabric above the boot, trimmed in orange.
            t.form([(0,-.019,z,w,d) for z,w,d in [(-.228,.091,.091),(-.204,.108,.114),
                    (-.178,.088,.099),(-.17,.096,.116),(-.162,.096,.118),(-.13,.096,.121),
                    (-.127,.097,.121),(-.109,.098,.118),(-.105,.095,.114),(-.085,.089,.106),(-.058,.081,.095)]],
                   c,n=12,caps=False,distort=lambda k,j,a,x,y,z:(x,y,z+.009*sin(a*2+side)),
                   shade=lambda k,*_:("1e262e","526361","272f36","713818","e97a25","fe972b",
                                      "ffdfa4","f0ddbe","222d30","425158","20292d")[k])
        t.form([(0,.013,z,.09*w,.097) for z in (-.07,-.034)],TAR,n=9,caps=False)
    elif torn:
        t.form([(0,.009,z,.101*w,.098) for z in (-.122,-.082,.031)],c,n=10,
               distort=lambda k,j,a,x,y,z:(x,y,z-.044*sin(a*3.) if k==0 else z),
               shade=t.cloth(c,.09,hems=[0]))
        t.fray(.012,.107,-.087,.069,.091,r.blood)
    if loose and not torn and t.name!='Rigger':
        t.form([(0,-.016,z,.098*w,.091) for z in (-.32,-.255,-.239)],c,n=9,
               distort=lambda k,j,a,x,y,z:(x,y,z+.019*sin(a*2.28)),shade=t.cloth(c,.1,hems=[0]))
    footwear(t,side)
    t.join(t.name+"Shin"+label,thigh,(knee,.024,-.438))


def shell_profile(t):
    # z, half width, fore/aft depth, forward offset
    torso=[(-.089,.202,.129,-.012),(-.044,.222,.144,-.021),(.047,.219,.154,-.01),
           (.087,.211,.142,-.006),(.112,.202,.132,-.012),(.141,.217,.145,-.014),
           (.234,.219,.163,-.011),(.293,.232,.154,-.004),(.369,.247,.176,.007),
           (.432,.273,.176,.006),(.478,.275,.152,.012),(.518,.213,.147,.016),
           (.57,.143,.121,.026),(.611,.084,.077,.039)]
    if t.name=="Ranger":
        # Let the split hip and trouser pleats show below the waist belt.
        torso[:3]=[(-.046,.192,.119,.001),(-.02,.22,.14,.003),(.047,.226,.151,.001)]
    thick=t.role.girth
    return [(z,w*thick,d*thick,y) for z,w,d,y in torso]

def chest_depth(t,x,z,side=1,add=.004):
    rings=t.rings
    for a,b in zip(rings,rings[1:]):
        if z<b[0]: break
    f=max(0,min(1,(z-a[0])/(b[0]-a[0])))
    _,w,d,y=[a[i]+f*(b[i]-a[i]) for i in range(4)]
    return y+side*(d*max(.06,1-abs(x/w)**2.34)**.43+add)

def emblazon(t,points,col,side=1,offset=.006,finish=FABRIC):
    """Conform emblems to the rib cage, including both sides of a deep fold."""
    if len(points)==4:
        a,b,c,d=map(Vector,points)
        n=max(1,round(max((a-b).length,(d-c).length)/.053))
        m=max(1,round(max((a-d).length,(b-c).length)/.053))
        rows=[]
        for i in range(m+1):
            left,right=a.lerp(d,i/m),b.lerp(c,i/m)
            row=[]
            for j in range(n+1):
                x,z=left.lerp(right,j/n)
                row.append((x,chest_depth(t,x,z,side,offset+.004),z))
            rows.append(row)
        t.sculpt(rows,col,finish,closed=False)
        return
    t.patch([(x,chest_depth(t,x,z,side,offset+.007),z) for x,z in points],col,finish)

def gash(t,x,z,w,h,side=1,tilt=.21,raw=False):
    # Each torn flap follows the underlying coat surface. Inner rings
    # carry dull blood, a dark void and a few splits exposing fascia.
    r=t.rand
    cs=[t.role.blood,LIVER,"441820"]
    rings=[]
    for i in range(3):
        row=[]
        for k,a in enumerate(ring(14)):
            f=(1.-i*.269)*r.uniform(.76,1.26)
            v=sin(a)*h*f
            u=x+cos(a)*w*f+tilt*v
            vz=z+v
            row.append((u,chest_depth(t,u,vz,side,.012+i*.005),vz))
        rings.append(row)
    t.sculpt(rings,cs[1],shade=lambda i,j,x,y,z:tint(cs[i],r.uniform(.76,1.25)))
    for j in range(3):
        v=(j-1)*.266*h
        p=x-.47*w+tilt*v
        emblazon(t,[(p,z+v),(p+.23*w,z+v+.121*h),(p+.69*w,z+v-.028*h),(p+.34*w,z+v-.031*h)],
                 BONE if raw else TENDON,side,.028)
    for k in range(5):
        u=x+r.uniform(-w*.7,w*.7)
        v=z-r.uniform(.3,.83)*h
        e=r.uniform(.027,.126)
        emblazon(t,[(u-.008,v),(u+.012,v+.014),(u+.005,v-.034),(u+r.uniform(-.02,.02),v-e)],
                 t.role.blood,side,.018)

def tab(t,x,z,width,height,shade,side=1,**kw):
    emblazon(t,[(x-width*.5,z-height*.5),(x+width*.5,z-height*.5),
                 (x+width*.5,z+height*.5),(x-width*.5,z+height*.5)],shade,side,**kw)

def belt(t,w):
    base="3a2b26" if t.name=="Clerk" else "27272c"
    t.form([(0,-.005,z,w*.229,.162*w) for z in (.047,.112)],base,box=.77,n=12,caps=False,
           shade=t.cloth(base,.08,hems=[0]))
    t.box(0,.157*w,.08,.099*w,.034,.059,SILVER)
    t.box(0,.174*w,.08,.069*w,.016,.039,INK)
    for a in [-1,1]: t.box(a*.146*w,.124*w,.081,.038,.042,.081,tint(t.role.denim,1.17))
    if t.name in ("Ranger","Deputy","Rigger"):
        for a in [-1,1]:
            t.box(a*.215*w,.003,.025,.097,.112,.161,TAR)
            t.box(a*.232*w,.007,.068,.086,.12,.066,"3e413f")
            t.box(a*.276*w,.023,.067,.01,.03,.026,"a6854e")

def raincoat(t):
    # Front rescue plate and a shoulder-mounted microphone. Clear tape
    # bands remain visible at a distance even when looking straight down.
    w=t.role.girth
    t.form([(0,.004,.105,.218,.179),(0,.014,.195,.254,.194),
            (0,.018,.401,.256,.207),(0,.018,.494,.221,.193),
            (0,.014,.542,.173,.156)],"384143",PLATE,n=12,box=.65,
           shade=t.cloth("384143",.108,hems=[0,2]))
    for a in [-1,1]:
        t.taper([((a*.16,.154,.347),(.045,.041)),((a*.155,.146,.491),(.049,.041)),
                 ((a*.138,.084,.574),(.047,.042)),((a*.14,-.067,.546),(.046,.036)),
                 ((a*.144,-.17,.358),(.043,.042))],"333b3b",n=8,axis=(1,0,0))
        t.box(a*.179,.157,.487,.069,.058,.057,"817d61",PLATE)
        t.box(a*.234,.012,.262,.047,.263,.109,"172227")
        t.box(a*.244,.048,.287,.035,.086,.059,"474d48")
    t.form([(0,.025,.497,.194,.175),(0,.025,.563,.209,.18),
            (0,.022,.608,.177,.161),(0,.033,.6085,.117,.111)],
           t.role.coat,n=16,box=.94,shade=t.cloth(t.role.coat,.1,hems=[0,3]))
    for j in [-1,0,1]:
        relief_box(t,(.116*j,.206-.018*abs(j),.228),(.101,.111,.178),"41493e")
        relief_box(t,(.116*j,.213-.018*abs(j),.291),(.108,.119,.052),"6a6b57")
        t.box(.116*j,.269-.018*abs(j),.254,.037,.02,.08,"373834")
        t.box(.116*j,.28-.018*abs(j),.252,.031,.007,.012,BRASS)
    t.box(0,.226,.365,.244,.024,.054,"282c26")
    t.box(0,.244,.365,.152,.016,.026,"9fa775")
    t.box(-.17,.18,.438,.103,.081,.126,TAR)
    for j in range(5):
        t.box(-.17,.224,.399+.013*j,.054,.009,.006,"72766f")
    t.box(-.17,.225,.478,.033,.008,.013,MINT,GLOW)
    # Padded lumbar support and webbing tie the belt to the back of the pack.
    t.form([(0,-.013,z,w,d) for z,w,d in [(.009,.227,.157),(.027,.242,.174),
            (.053,.24,.17),(.114,.238,.166),(.123,.227,.151)]],
           "273036",n=16,box=.75,caps=False,
           shade=lambda k,*_:("152022","444e47","272c30","3d4749","151719")[k])
    for s in (-1,1):
        t.box(.136*s,-.164,.063,.052,.035,.104,"725d3f",yaw=s*.39)
        t.box(.143*s,-.184,.042,.033,.019,.029,"d3ae65",PLATE,yaw=s*.39)
    relief_box(t,(0,-.185,.061),(.158,.058,.084),"1a2429",PLATE)
    t.box(0,-.217,.064,.123,.011,.046,"5a655a",PLATE)
    # The raised, folded collar behind the jaw catches the deck lights.
    t.form([(0,.006,z,w,d) for z,w,d in [(.523,.207,.17),(.561,.216,.186),
            (.597,.193,.181),(.619,.176,.173),(.624,.155,.149)]],
           AMBER,n=20,box=.88,distort=lambda k,j,a,x,y,z:(x,y,z-.03*sin(a)+.009*sin(a*4)),
           shade=lambda k,*_:("8e421c","d57825","fca03a","ffd584","53281b")[k])
    # Shoulder yokes follow the chest, so the arms can swing underneath.
    # Their upper edges support the backpack straps.
    for side in (-1,1):
        rows=[]
        for y,w,h in [(-.137,.055,.049),(-.11,.105,.09),(-.067,.132,.126),
                      (-.022,.143,.137),(.037,.143,.14),(.087,.13,.121),
                      (.121,.109,.098),(.146,.072,.062)]:
            arc=[.114+.259*j for j in range(10)]
            if side>0:arc.reverse()
            rows.append([(side*(.264+w*cos(a)),y,.462+h*sin(a)) for a in arc])
        t.sculpt(rows,AMBER,closed=False,
                 shade=lambda k,*_:("69311f","e78c24","c56b17","ef9634","f79b34",
                                    "d8701e","b05b21","723823")[k])
        rim=[row[-1 if side>0 else 0] for row in rows]
        fold=[(x-.015*side,y*.88,z-.024) for x,y,z in rim]
        lining=[(x*.788,y*.62,z-.068) for x,y,z in rim]
        t.sculpt([rim,fold,lining] if side<0 else [lining,fold,rim],"643f2b",closed=False)
        for edge in [rows[0],rows[-1][::-1]]:
            t.sculpt([[(x*.79,y*.43,z-.058) for x,y,z in edge],edge],
                     "874924",closed=False)
        t.seam(rim,"6b3b26",.01,FABRIC,6)
        t.seam(rows[1],"573623",.009,FABRIC,6)
    radio_pack(t)

def torso(t,root):
    r=t.role
    t.rings=shell_profile(t)
    hero=t.name=="Ranger"
    neck=r.skin
    w=r.girth
    # Creases follow oblique forces between the shoulders and waist.
    def distort(k,j,a,x,y,z):
        if k in (2,4,5,7,11):z+=.017*sin(2.06*a+k*.47)
        if t.name in ("Patient","Drifter","Runner") and k<3:
            x*=1.051
            if k==0:z+=.048*sin(4.5*a)
        return (x,y,z)
    hem=t.name in ("Ranger","Clerk","Deputy","Rigger")
    pants_color=t.role.denim
    zones=[] if hero else [(.16,.113,.378,.158,r.blood),(-.123,-.12,.47,.153,r.blood),
                           (-.081,.11,.171,.104,"47252a"),(.162,-.099,.19,.143,"36271f")]
    t.form([(0,y,z,w,d) for z,w,d,y in t.rings],r.coat,n=14,box=.84,
           phase=pi/2,distort=distort,shade=t.cloth(r.coat,.079 if hero else .132,zones=zones,
           bands={0:pants_color,1:pants_color,2:pants_color} if hem else {},hems=(0,4,7,13)))
    for k in [-1,1]:
        # A padded shoulder cap covers the arm seam during the reach animation.
        t.form([(k*.218,.014,.366,.077*w,.102),(k*.221,.012,.433,.108*w,.124),
                (k*.212,.014,.492,.105*w,.11),(k*.172,.021,.532,.092*w,.085),
                (k*.137,.026,.56,.052*w,.043)],
               r.coat,n=8,distort=lambda i,j,a,x,y,z:(x,y,z-.27*(abs(x)-.188)),
               shade=t.cloth(r.coat,.122))
    t.form([(0,.025,.513,.123*w,.114),(0,.034,.614,.092*w,.087),
            (0,.059,.676,.081*w,.084),(0,.075,.749,.09*w,.089)],
           neck,n=10,shade=t.cloth(neck,.14,hems=[0,2,3]))
    if t.name not in ("Runner","Brute"):
        collar="243338" if hero else tint(r.coat,.79)
        t.form([(0,.017,.523,.141*w,.153),(0,.025,.578,.132*w,.134),
                (0,.028,.632,.116*w,.134),(0,.031,.634,.093*w,.105)],
               collar,n=12,distort=lambda k,j,a,x,y,z:(x,y,z-.049*sin(a)),
               shade=t.cloth(collar,.094,hems=[0,3]))
    if hem:belt(t,w)
    if hero:
        raincoat(t)
    elif t.name=="Brute":
        mutant(t)
    elif t.name=="Runner":
        courier(t)
    else:
        streetwear(t)
    return t.join(t.name+"Spine",root,(0,0,.933))


def streetwear(t):
    c=t.role.coat
    seam=tint(c,.61)
    skin=t.role.skin
    w=t.role.girth
    if t.name=="Patient":
        emblazon(t,[(-.092,.57),(0,.414),(.091,.569),(.042,.594),(-.041,.591)],skin)
        for x in [-1,1]:
            emblazon(t,[(.124*x,.552),(.01*x,.394),(-.008*x,.432),(.083*x,.57)],"bdd9b5",offset=.011)
        tab(t,-.117,.348,.121,.102,"65998e")
        tab(t,-.117,.408,.121,.021,"b6d0b1",offset=.01)
        tab(t,-.134,.367,.046,.064,"eeecdd",offset=.015)
        # Loose hospital gown, open seam and ties on the back.
        t.form([(0,-.013,z,u*w,d*w) for z,u,d in [(-.166,.249,.188),(-.067,.236,.168),(.144,.221,.163)]],
               c,n=14,distort=lambda k,j,a,x,y,z:(x,y,z+(.047*sin(6.3*a) if k==0 else .018*sin(2*a))),
               shade=t.cloth(c,.1,hems=[0]))
        for a in [-1,1]:
            t.ribbon([(.028*a,-.146,.135),(.014*a,-.173,.312),(.007*a,-.151,.466),(.035*a,-.116,.537)],
                     seam,(.03,0,0))
        for z in [.183,.371,.46]:
            y=chest_depth(t,0,z,-1,.013)
            t.ribbon([(-.063,y,z+.021),(.057,y-.008,z-.009),(.049,y-.015,z-.062)],"bec7af",(.005,0,.017))
        gash(t,.108,.285,.074,.108,tilt=.34)
        gash(t,-.099,.371,.066,.121,-1,-.21)
        t.fray(.071,.149,-.128,.151,.087,seam)
    if t.name in ("Deputy","Clerk","Drifter","Rigger"):
        # Placket and two curled collar points with a glimpse of skin.
        emblazon(t,[(-.11,.546),(0,.379),(.113,.556),(.065,.583),(-.072,.586)],skin)
        for a in [-1,1]:
            emblem=[(.102*a,.568),(.144*a,.49),(.114*a,.399),(.013*a,.467)]
            emblazon(t,emblem,tint(c,1.27),offset=.019)
            t.seam([(x,chest_depth(t,x,z,1,.022),z) for x,z in [emblem[-2],emblem[-1]]],seam,.005)
        for j in range(5):
            z=.147+j*.057
            tab(t,0,z,.02,.016,"baac90")
        if t.name=="Drifter":
            for k in [-1,1]:
                emblazon(t,[(0,.453),(.023*k,.494),(.113*k,.34),(.145*k,.124),(.092*k,-.052),(0,-.025)],"393a39",offset=.011)
                for j in range(4):
                    z=.116+j*.063
                    emblazon(t,[(0,z),(.089*k,z-.014),(.088*k,z-.026),(0,z-.012)],"774c36",offset=.019)
                t.ribbon([(.12*k,.132,.413),(.12*k,.148,.287),(.119*k,.116,.008),(.16*k,.12,-.133)],
                         "675841",(.046,0,0))
                tab(t,.143*k,.339,.106,.071,tint(c,.83))
                t.fray(.14*k,.114,-.08,.118,.104,"635341")
            gash(t,-.107,.307,.062,.129,1,-.388)
            gash(t,.064,.271,.104,.121,-1,.51,True)
        if t.name=="Clerk":
            # Broken tie hanging away from the shirt
            t.ribbon([(.002,.171,.53),(.007,.183,.465),(-.027,.221,.325),(-.061,.213,.192),(-.101,.204,.137)],
                     "56212b",(.052,0,0))
            t.patch([(-.128,.204,.141),(-.076,.204,.138),(-.124,.223,.087)],"54212c")
            t.box(.012,.178,.491,.062,.048,.055,"691d32",roll=.162)
            tab(t,.113,.373,.116,.11,"a09891")
            tab(t,.113,.394,.078,.042,"e4d8b3",offset=.018)
            for a in [-1,1]:
                emblazon(t,[(.167*a,.499),(.214*a,.462),(.115*a,.446)],
                         "8c8374",-1)
            gash(t,.058,.266,.076,.108,1,-.13,True)
            gash(t,-.079,.412,.07,.102,-1,.56)
        if t.name=="Deputy":
            for a in [-1,1]:
                t.box(.215*a,.026,.54,.133,.105,.021,"1c2732",roll=.31*a)
                t.box(.227*a,.046,.56,.037,.043,.012,BRASS)
                tab(t,.132*a,.32,.146,.12,"34434f")
                tab(t,.131*a,.358,.149,.041,"24313c",offset=.012)
                tab(t,.131*a,.358,.015,.015,BRASS,offset=.019)
            t.rod((-.13,.168,.39),(-.13,.193,.39),.037,"cca66a",n=7,end=.022)
            t.box(.145,.14,.439,.098,.094,.123,TAR)
            t.rod((.169,.114,.5),(.196,.085,.721),.008,TAR,end=.004)
            for j in range(3):t.box(.138,.195,.45-.017*j,.072,.008,.008,"848786")
            tab(t,0,.412,.294,.101,"19242e",-1)
            for j in range(6):
                tab(t,-.106+.042*j,.409,.024,.046,"b4ae94",-1,offset=.018)
            t.ribbon([(-.173,-.083,.499),(-.16,-.118,.427),(.101,-.143,.214),(.189,-.1,.145)],
                     "252b2b",(.034,0,.018))
            gash(t,-.138,.27,.058,.089,1,-.366)
            gash(t,.104,.194,.062,.129,-1,-.09)
        if t.name=="Rigger":
            for a in [-1,1]:
                tab(t,a*.128,.334,.069,.371,"c4ba4e")
                tab(t,a*.128,.34,.044,.342,"c4c6ae",offset=.015)
                tab(t,a*.128,.342,.076,.357,"cac040",-1)
                tab(t,a*.128,.34,.046,.337,"bcbba2",-1,offset=.016)
            t.form([(0,-.004,z,.229*w,.161*w) for z in (.189,.231)],"c9c6a7",n=12,box=.79,caps=False)
            tab(t,-.133,.406,.091,.059,"61372d",offset=.021)
            gash(t,-.062,.28,.064,.109)
            gash(t,.096,.345,.077,.107,-1,.4)

def courier(t):
    c=t.role.coat
    t.form([(0,-.017,.474,.193,.144),(0,-.042,.543,.202,.184),
            (0,-.048,.614,.178,.156),(0,-.014,.653,.151,.126)],
           tint(c,.86),n=12,shade=t.cloth(c,.13,hems=[0,3]))
    for a in [-1,1]:
        t.ribbon([(a*.085,.154,.515),(a*.067,.197,.411),(a*.079,.203,.319)],
                 "ae9986",(.013,0,0))
        emblazon(t,[(a*.137,.526),(a*.21,.465),(a*.122,.105),(a*.081,.131)],
                 "6c2225",-1)
        emblazon(t,[(a*.136,.509),(a*.182,.458),(a*.055,.3),(a*.052,.351)],
                 "ecab69",-1,.016,"Weak")
        emblazon(t,[(a*.161,.27),(a*.17,.228),(a*.045,.15),(a*.038,.177)],"321d22")
    t.ribbon([(0,.13,.116),(0,.16,.258),(0,.189,.423),(0,.151,.535)],"ded1a5",(.014,0,0))
    t.box(-.054,-.163,.19,.173,.083,.108,"342e2d")
    t.box(-.055,-.206,.206,.168,.012,.032,"d56227")
    gash(t,.118,.286,.089,.135,1,.134,True)
    gash(t,-.13,.397,.048,.106,-1,.23)

def mutant(t):
    # Tattered work vest opens around an asymmetrical growth. Amber
    # pockets mark the same infected region on the front and back.
    c=t.role.coat
    belt(t,t.role.girth)
    for a in [-1,1]:
        t.ribbon([(.101*a,.183,.085),(.197*a,.168,.357),(.251*a,.117,.551),
                  (.203*a,-.122,.571),(.157*a,-.188,.342),(.119*a,-.168,.09)],"605149",(.073,0,0))
        t.box(a*.188,.193,.34,.088,.043,.062,"92846a")
    t.form([(0,-.017,.226,.238,.203),(-.049,-.026,.338,.301,.231),
            (-.06,-.034,.511,.372,.269),(-.123,-.081,.613,.259,.211),(-.18,-.075,.704,.128,.122)],
           "80525b",n=12,distort=lambda k,j,a,x,y,z:(x,y,z+.032*cos(3*a+k)),
           shade=t.cloth("82505d",.16,zones=[(-.141,.24,.405,.24,CLARET)]))
    for a in [-1,1]:
        for j in range(5):
            x,y,z=-.33+.122*j,a*(.171+.056*cos(.5*j)),.571+sin(j*.93)*.044
            r=t.rand.uniform(.062,.097)
            t.apple(x,y,z,r,r*.78,r*.98,"8d5054",n=6,shade=t.cloth("965556",.219,hems=[0]))
            if j in (0,2,3):
                t.apple(x,y+a*.051,z+.014,r*.57,.042,r*.42,"ff681f",GLOW,6)
    for j in range(6):
        t.rod((-.281+j*.066,-.114,.596),(-.382+j*.083,-.207,.81+.061*sin(j*.83)),.047,
              "ad917d",n=6,end=.004)
    for j in range(4):
        z=.221+j*.057
        t.taper([((.173,.176,z),.026),((.091,.23,z-.012),.019),((.049,.234,z+.013),.01)],BONE,n=6)
    t.patch([(-.169,.225,.418),(-.131,.234,.173),(.09,.237,.2),(.173,.213,.426),(-.032,.241,.53)],LIVER)


def face(t):
    # The lower jaw projects past the chin. The line of the eye sockets
    # is recessed between the cheekbones and the oversized brow ridge.
    skin=t.role.skin
    brute=t.name=="Brute"
    runner=t.name=="Runner"
    b=1.11 if brute else (.959 if t.name=="Patient" else 1.)
    profile=[(0,.077,-.096,.043,.051),(0,.068,-.071,.078,.069),
             (0,.039,-.031,.097,.089),(0,.026,-.004,.099,.101),
             (0,.026,.027,.116,.107),(0,.022,.057,.119,.104),
             (0,.023,.092,.119,.112),(0,.014,.131,.108,.122),
             (0,.006,.152,.094,.092),(0,.002,.162,.04,.055)]
    wounds=[(.114,-.001,.114,(.081,.085,.121),t.role.blood),
            (-.044,.135,-.029,(.079,.043,.101),LIVER),(.016,.124,.064,(.117,.085,.044),"523034")]
    t.form([(x,y,z,w*b,d) for x,y,z,w,d in profile],skin,n=12,box=.95,phase=pi/2,
           shade=t.cloth(skin,.098,zones=wounds,hems=[0]))
    eyes="ff662e" if brute else ("ff3928" if runner else "f4cc7d")
    for a in [-1,1]:
        # Socket and mobile eyelids flattened against eye plane.
        eye=.053*a*b
        t.apple(eye,.122,.05,.045,.018,.031,"3d2526",n=6)
        t.rod((eye,.129,.048),(eye,.147,.047),.013,eyes,GLOW,n=7,end=.0105)
        t.taper([((a*.009,.142,.071),.011),((a*.052,.135,.085),.017),
                 ((a*.098,.103,.088),.013)],tint(skin,.69),n=6)
        t.taper([((a*.021,.13,.016),.012),((a*.068,.117,.016),.019),
                 ((a*.097,.095,.018),.015)],tint(skin,.8),n=6)
        t.apple(.115*a*b,.007,.019,.022,.035,.043,tint(skin,.7),n=6)
        t.rod((.122*a*b,.024,.042),(.123*a*b,.031,.009),.01,LIVER,n=5)
        # Remnants of torn skin below the corner of the mouth.
        t.patch([(.047*a,.133,-.043),(.075*a,.111,-.021),(.081*a,.109,-.059),
                 (.083*a,.096,-.089),(.054*a,.127,-.066)],t.role.blood)
    # Nose, two collapsed nostrils and a torn lower lip.
    t.form([(0,.142,-.004,.021,.014),(0,.148,.006,.028,.021),
            (0,.143,.024,.018,.019),(0,.133,.073,.011,.01)],
           tint(skin,.91),n=7,shade=t.cloth(skin,.08,hems=[0]))
    t.rod((-.014,.164,-.001),(.014,.164,-.001),.005,LIVER,n=5)
    gap=.026 if runner else (.032 if brute or t.name=="Patient" else .013)
    t.form([(.004,.117,-.047-gap,.031,.013),(0,.122,-.036-gap,.054,.018),
            (0,.121,-.019,.063,.019),(0,.12,-.009,.039,.017)],"1f1015",n=9)
    for j in range(-3,4):
        x=j*.012
        t.rod((x,.146-abs(j)*.003,-.018),(x,.147-abs(j)*.003,-.032+t.rand.uniform(-.003,.005)),
              .0063,tint(BONE,t.rand.uniform(.61,.93)),n=4,end=.004)
    for j in range(-2,3):
        x=j*.012+.003
        t.rod((x,.141-abs(j)*.003,-.043-gap),(x,.142-abs(j)*.003,-.036-gap),
              .0057,tint(BONE,.84),n=4,end=.003)
    t.taper([((-.051,.123,-.049),.01),((-.026,.132,-.047-gap),.012),
             ((.027,.128,-.046-gap),.012),((.051,.114,-.046),.009)],tint(skin,.65),n=5)
    t.seam([(-.042,.128,-.05),(-.043,.134,-.073),(-.058,.1,-.097)],CLARET,.006)
    # A short bite-shaped scar across one temple.
    t.seam([(.032,.136,.114),(.058,.134,.119),(.083,.114,.108),(.104,.077,.094),(.119,.057,.072)],
           t.role.blood,.006)
    if not brute:hair(t,b)
    else:
        for j in range(5):
            t.apple(-.07+.031*j,.044,.162+t.rand.uniform(-.014,.021),.025,.044,.034,"893f37",n=6)
    if t.name=="Runner":
        # Lobed hood attached to the neck with the rim open around the face.
        rows=[]
        for i,(z,w,d,y,open_angle) in enumerate([
                (-.091,.134,.144,-.017,.88),(.036,.147,.161,-.009,.94),
                (.125,.146,.176,.0,.67),(.181,.124,.153,.015,.21),(.217,.071,.079,0,.005)]):
            rows.append([(w*cos(a),y+d*sin(a),z+.014*cos(3*a)) for a in [
                pi*.5+open_angle+(tau-2*open_angle)*j/15 for j in range(16)]])
        t.sculpt(rows,t.role.coat,closed=False,shade=t.cloth(t.role.coat,.1,hems=[0]))
        for j in [0,-1]:
            t.seam([row[j] for row in rows],tint(t.role.coat,.49),.012)
        t.apple(0,0,.197,.09,.106,.042,t.role.coat,n=8)
        t.seam([(-.024,.104,.197),(-.02,.03,.24),(.004,-.08,.219),(.006,-.154,.128)],
               "c7985e",.009)
    elif t.name=="Deputy":
        t.form([(0,.01,.113,.142,.148),(0,.0,.14,.142,.158),(-.014,-.011,.196,.167,.161),
                (-.026,-.011,.206,.157,.154)],"303e48",n=12,shade=t.cloth("33475a",.1,hems=[0,1]))
        t.apple(0,.16,.104,.116,.092,.016,"292f35",n=9)
        t.rod((0,.156,.159),(0,.172,.157),.033,BRASS,n=6,end=.023)
    elif t.name=="Rigger":
        # A faded, dented forest-green harbour helmet distinguishes work
        # crews from both the orange player and the red runners.
        t.form([(0,.016,.106,.162,.186),(0,.014,.121,.161,.18),(0,0,.126,.139,.153),
                (0,-.004,.196,.119,.137),(0,0,.231,.076,.082)],"50665a",n=12,
               distort=lambda i,j,a,x,y,z:(x,y,z+.016*cos(a)+.009*sin(a*2)),
               shade=t.cloth("708277",.14,hems=[0]))
        t.ribbon([(0,.17,.126),(0,.139,.207),(0,.072,.237),(0,0,.239),(0,-.105,.235),(0,-.151,.199),(0,-.162,.131)],
                 "b3bf92",(.031,0,0))
    elif t.name=="Patient":
        # A clotted dressing over one side of the scalp.
        t.form([(0,0,z,.137,.163) for z in (.111,.138,.158)],"c8b79c",n=12,
               distort=lambda k,j,a,x,y,z:(x,y,z+.021*cos(a)+.005*cos(3*a)),
               shade=t.cloth("d9ceb8",.098,hems=[0],zones=[(-.053,.14,.134,.137,t.role.blood)]),caps=False)
        t.ribbon([(-.066,.137,.14),(-.054,.122,.188),(-.044,.063,.223),
                  (-.034,.002,.227),(-.041,-.104,.197),(-.089,-.134,.149)],"d9c8a1",(.045,0,.004))
        t.ribbon([(-.045,.14,.151),(-.038,.118,.201),(-.036,.073,.224)],
                 t.role.blood,(.023,0,.004))

def hair(t,w):
    color=t.role.hair
    cropped=t.name in ["Deputy","Runner","Rigger"]
    # Ragged hair line narrows at the nape.
    top=.166 if cropped else .218
    t.form([(0,-.003,.037,.129*w,.145),(0,.002,.116,.132*w,.155),
            (0,.001,top-.038,.119*w,.14),(0,.017,top-.012,.073*w,.095),
            (0,.009,top,.033*w,.033)],color,n=15,
           distort=lambda k,j,a,x,y,z:(x,y,z+(.09*sin(a)+.009*cos(4*a) if k==0 else .004*cos(3*a))),
           shade=t.cloth(color,.141,hems=[0]))
    if cropped:return
    if t.name=="Drifter":
        # Cable-knit watch cap and the ragged shadow of a beard.
        t.form([(0,0,.104,.137,.15),(0,.007,.139,.143,.166),
                (0,0,.187,.133,.157),(-.017,-.017,.238,.116,.128),
                (-.038,-.041,.271,.052,.065)],"414e4d",n=14,shade=t.cloth("4a504d",.156,hems=(0,)))
        t.form([(0,.005,z,.141,.162) for z in (.092,.11,.142)],"474d44",n=16,
               distort=lambda k,j,a,x,y,z:(x,y,z+.021*sin(a)),shade=t.cloth("464d4d",.139,hems=[0]))
        for j in range(14):
            a=tau*j/14
            t.rod((.142*cos(a),.004+.164*sin(a),.094+.021*sin(a)),
                  (.142*cos(a),.004+.164*sin(a),.14+.021*sin(a)),.003,"313a3a",n=4)
        t.form([(0,.091,-.114,.021,.018),(0,.069,-.083,.067,.071),
                (0,.05,-.052,.083,.078)],color,n=9,
               distort=lambda k,j,a,x,y,z:(x,y,z+.023*sin(a*.71) if k==0 else z),shade=t.cloth("473736",.31))
    if t.name=="Clerk":
        t.taper([((-.091,.05,.148),.031),((-.037,.096,.186),.037),
                 ((.024,.132,.161),.036),((.104,.107,.089),.006)],tint(color,1.16),n=6)
    for j in range(7):
        a=.81*pi+j*.234
        x,y=.121*w*cos(a),.127*sin(a)
        length=t.rand.uniform(.076,.16) if t.name=="Patient" else t.rand.uniform(.042,.085)
        t.taper([((x*.92,y*.91,.133),.031),((x,y,.051),.019),
                 ((x*.92,y+.019,.05-length),.004)],tint(color,t.rand.uniform(.8,1.26)),n=5)

def ranger_head(t):
    # Low-profile rescue helmet, integrated smoke visor and dual-filter mask.
    t.form([(0,.059,-.109,.072,.084),(0,.025,-.056,.105,.121),
            (0,.016,.036,.125,.139),(0,.012,.146,.118,.134)],"242a2f",n=14)
    dome=[(0,0,.062,.161,.183),(0,.001,.106,.163,.18),
          (0,-.002,.148,.157,.172),(0,-.006,.184,.137,.156),
          (0,-.006,.209,.109,.127),(0,-.005,.222,.08,.093),
          (0,-.005,.228,.061,.055)]
    t.form(dome,AMBER,PLATE,n=28,box=.92,
           shade=t.cloth("e49022",.072,hems=[0],zones=[(.113,.111,.176,.086,"af6527")]))
    t.form([(0,.016,.046,.18,.203),(0,.016,.055,.18,.207),(0,.016,.077,.17,.195)],
           AMBER,PLATE,n=18,smooth=False,distort=lambda i,j,a,x,y,z:(x,y,z+.023*sin(a)+.008*cos(a*2)),
           shade=t.cloth("ef9e28",.05,hems=[0]))
    for a in [-1,1]:
        crown_tape=[]
        for side in [1,-1]:
            for x,y,z,w,d in (dome[1:] if side==1 else dome[::-1]):
                strip=[]
                for u in (.022,.049):
                    strip.append((a*u,y+side*(d*(1.-(u/w)**(2/.92))**(.92/2)+.003),z+.003))
                crown_tape.append(strip)
        t.sculpt(crown_tape if a<0 else crown_tape[::-1],"f4d397","Weak",closed=False)
        t.rod((.124*a,-.017,.027),(.17*a,-.017,.027),.074,"282f36",PLATE,n=10)
        t.rod((.164*a,-.017,.025),(.182*a,-.017,.025),.056,"4a5358",PLATE,n=10)
        t.rod((.181*a,-.017,.025),(.187*a,-.017,.025),.033,TAR,METAL,n=10)
        t.box(.153*a,.017,.136,.031,.091,.04,TAR,PLATE)
        t.box(.172*a,-.004,.139,.012,.042,.025,"f0a730",PLATE)
    t.box(0,.181,.132,.13,.067,.076,"2d3639",PLATE)
    t.box(0,.206,.132,.107,.035,.058,"616966",METAL)
    t.box(0,.228,.132,.084,.016,.033,"fcf2da",GLOW)
    # Double-curved, outward-facing shield. A thick gasket joins the
    # helmet pivots. The centre rises slightly over the mask nose bridge.
    def shield(a,v,lift=0):
        return ((.14+lift-.008*v*v)*sin(a),.037+(.16+lift-.011*v*v)*cos(a),
                .016+.047*v+.013*cos(3*a))
    arc=[j*pi/20 for j in range(9,-10,-1)]
    t.sculpt([[shield(a,v) for a in arc] for v in [-1,-.66,-.24,.24,.54,.77,1]],
             "143344",GLASS,closed=False,
             shade=lambda k,j,*_:tint(("08141d","0e2630","173a46","2b576a","426d74",
                                       "173a50","0a171d")[k],1-.036*abs(9-j)))
    for v in [-1,1]:
        t.seam([shield(a,v) for a in arc],"1f292d",.009,PLATE,6)
    for j in (0,-1):
        t.seam([shield(arc[j],v) for v in (-1,0,1)],"394044",.014,PLATE,6)
    t.sculpt([[shield(a,v,.002) for a in arc[9:15]] for v in (.435,.526)],
             "96bdc6",GLASS,closed=False)
    t.form([(0,.127,-.123,.063,.041),(0,.128,-.071,.104,.07),
            (0,.13,-.024,.089,.062),(0,.14,.009,.038,.045)],"363e40",PLATE,n=10,box=.77)
    for a in [-1,1]:
        t.taper([((.056*a,.15,-.071),.058),((.096*a,.193,-.073),.049),
                 ((.107*a,.213,-.071),.044)],"353939",METAL,n=10)
        t.rod((.105*a,.209,-.071),(.11*a,.222,-.07),.036,"9d8857",METAL,n=12)
        t.rod((.109*a,.219,-.07),(.113*a,.227,-.07),.028,"171f22",METAL,n=12)
        for k in (-1,0,1):
            t.rod((.098*a,.235,-.07+k*.011),(.13*a,.224,-.07+k*.011),
                  .0029,"788581",METAL,n=5)
    for j in range(3): t.box(0,.204,-.051-j*.017,.068,.012,.008,"12191b",METAL)
    t.seam([(.137,-.045,.114),(.146,-.099,.079),(.12,-.135,.015),(.051,-.154,-.092)],
           TAR,.012,METAL,6)


def infected_arm(t,upper,side,label):
    r=t.role
    runner=r.name=="Runner"
    brute=r.name=="Brute"
    torn=(side<0 and t.name in ("Drifter","Patient","Rigger","Clerk"))
    short=t.name in ("Patient","Clerk","Rigger") or torn
    c="3c5358" if t.name=="Rigger" else r.coat
    w=r.girth*(1.22 if brute else 1.)
    # A single curved envelope puts the sleeve inside the shoulder pivot.
    t.taper([((-.014*side,.013,.078),.018*w),((.008*side,.016,.038),.074*w),
             ((.018*side,.017,-.045),.099*w),((.022*side,.04,-.114),.083*w),
             ((.029*side,.058,-.161),.089*w),((.038*side,.076,-.19),.076*w),
             ((.04*side,.093,-.221),.073*w),((.052*side,.103,-.286),.071*w),
             ((.049*side,.126,-.332),.061*w)],
            c,n=8,axis=(1,0,0),
            distort=lambda k,j,a,x,y,z:(x,y,z+(.023*sin(a*3) if k==5 else 0)),
            shade=t.cloth(c,.11,bands={5:tint(c,.63),6:r.skin,7:r.skin,8:r.skin} if short else {},
                         zones=[(.079*side,.014,-.06,.091,r.blood)]))
    if torn:
        for j in [-1,1]:
            t.fray(.047*side,.084+j*.067,-.191,.082,.089,CLARET,side=j)
    elif t.name=="Deputy":
        t.rod((.106*side,.018,-.084),(.131*side,.021,-.084),.052,"1a2930",n=7)
        t.rod((.121*side,.021,-.084),(.134*side,.021,-.084),.033,BRASS,n=6)
    elif runner:
        t.rod((.016*side,.044,-.086),(.024*side,.055,-.121),.097*w,"d9ac83",n=8)
    elif t.name in ("Clerk","Rigger"):
        t.rod((.035*side,.071,-.177),(.038*side,.084,-.207),.086*w,tint(c,1.19),n=8)
    # Radius/ulna taper, fingers and signs of infection at the wrist.
    e=(.015*side if side>0 else -.045,.387+(.058 if side>0 else 0),-.501)
    t.taper([((.041*side,.073,-.283),.06*w),((.048*side,.125,-.342),.072*w),
             ((.033*side,.178,-.377),.068*w),((.025*side,.224,-.406),.061*w),
             ((e[0],e[1]-.102,-.459),.049*w),(e,.042*w)],
            r.skin,n=8,axis=(1,0,0),
            shade=t.cloth(r.skin,.14,bands={0:c,1:c,2:tint(c,.57)} if not short else {},
                          zones=[(.01,.374,-.49,.092,r.blood),(.02,.251,-.393,.063,CLARET)]))
    if t.name=="Patient" and side>0:
        t.rod((.016,e[1]-.058,-.479),(.015,e[1]-.036,-.486),.052,"d5ceb4",n=8)
    if brute:
        for q in range(4):
            t.apple(.111*side,.057,-.012-q*.062,.094,.087,.081,
                    "844352" if side<0 else "945450",n=6)
        for j in range(3):
            t.rod((.13*side,.152,-.329),(.195*side,.21+j*.028,-.293-j*.035),.019,BONE,n=6,end=.003)
    ex,ey,ez=e
    t.taper([((ex,ey-.021,ez+.012),(.048*w,.035*w)),(e,(.046*w,.039*w)),((ex,ey+.065,ez-.044),(.062*w,.038*w)),
             ((ex-.011*side,ey+.103,ez-.076),(.052*w,.026*w))],
            r.skin,n=8,axis=(1,0,0),shade=t.cloth(r.skin,.16,hems=[2]))
    for j in range(4):
        dx=(j-1.5)*.024*w
        dz=.042+.019*cos(j*1.49)
        u=ex-.012*side+dx
        t.taper([((u,ey+.085,ez-.063),.014*w),((u+dx*.36,ey+.138,ez-.077-dz*.46),.012*w),
                 ((u+dx*.36-.016*side,ey+.164,ez-.113-dz),.006*w)],
                r.skin,n=5,shade=t.cloth(r.skin,.14,bands={1:tint(r.skin,.66),2:CLARET}))
    t.rod((ex-.036*w*side,ey+.039,ez-.034),(ex-.084*w*side,ey+.09,ez-.034),.019*w,
          tint(r.skin,.77),n=5,end=.011)
    # Bring sleeves inboard without changing a single animation pivot.
    sweep=.023 if brute else (.073 if t.name in ("Patient","Runner","Clerk") else .054)
    t.verts[:]=[(x-side*sweep*(.83+.31*max(-.7,z)),y,z) for x,y,z in t.verts]
    t.join(t.name+"Arm"+label,upper,(side*.294,.028,.464))

def rescue_arm(t,upper,side,label):
    # Paired elbows in a braced grip, left palm supporting the fore-end.
    c=t.role.coat
    elbow=(.032,.228,-.19) if side>0 else (-.041,.297,-.193)
    contact=(.087-.274*side,.382 if side>0 else .677,-.063)
    u,v,h=elbow
    # The tape and its stitched hems share the sleeve rings. Separate skins
    # used to poke through the tape when the shoulders swung up.
    cut=[(-.32,.057),(-.235,.091),(-.11,.119),(.095,.127),(.24,.116),
         (.314,.124),(.36,.111),(.404,.115),(.435,.119),(.48,.119),
         (.627,.121),(.665,.116),(.711,.109),(.774,.117),(.827,.097),(.997,.086)]
    t.taper([((u*f,v*f,h*f),r) for f,r in cut],c,n=14,axis=(1,0,0),
            distort=lambda k,j,a,x,y,z:(x,y,z+.008*sin(a*3+.3*k)),
            shade=t.cloth(c,.045,bands={0:"d57c23",2:"f9a02c",3:"f6a039",4:"c96018",
              5:"e88b21",6:"923a12",7:"f79a28",8:"888271",9:"e8d59e",10:"eee3ba",
              11:"847856",12:"ac561e",13:"dc7b1b",14:"853915",15:"543429"}))
    t.apple(u,v-.018,h,.103,.108,.119,"2d383b",PLATE,n=10)
    a=Vector(elbow)
    d=Vector(contact)-a
    t.taper([(tuple(a+d*f),rad) for f,rad in
             [(0,.079),(.18,.096),(.252,.101),(.302,.092),(.377,.1),(.435,.089),
              (.502,.096),(.558,.093),(.646,.092),(.69,.084),(.752,.08),(.82,.067)]],
            c,n=12,distort=lambda k,j,a,x,y,z:(x,y,z+.006*cos(3*a+.4*k)),
            shade=t.cloth(c,.063,bands={1:"a0471e",2:"e78929",3:"b05718",4:"f89e34",
                      5:"a4511c",6:"f9932e",7:"e1d4a3",8:"e3c481",9:"bc6c28",11:"3f382f"}))
    t.rod(tuple(a+d*.71),tuple(a+d*.88),.075,"202930",PLATE,n=10)
    if side<0:
        center=a+d*.76
        x,y,z=center
        t.box(x,y,z+.056,.091,.072,.043,TAR,PLATE,yaw=-.44)
        t.box(x,y,z+.082,.064,.042,.011,"6ba295",GLASS,yaw=-.44)
    t.apple(*contact,.071,.083,.071,"23292b",n=9)
    x,y,z=contact
    for j in range(4):
        if side>0:
            start=(x+.052,y-.017,z+.028-.021*j)
            tip=(x+.034,y+.074,z+.043-.027*j)
        else:
            start=(x-.069,y-.048+j*.029,z-.012)
            tip=(x-.066,y-.057+j*.032,z+.067)
        t.rod(start,tip,.018,tint("554e3b",1.-j*.076),n=6,end=.016)
    if side>0:
        t.rod((x-.047,y-.039,z+.016),(x-.057,y+.027,z+.062),.023,"383b34")
    else:
        t.rod((x+.028,y-.02,z-.025),(x+.068,y+.044,z+.036),.026,"383b34")
    sleeve_patch(t,side,elbow)
    t.join(t.name+"Arm"+label,upper,(side*.274,.037,.437))


def weapon(t,upper,key):
    # Broad silhouettes and deliberately contrasting barrel finishes
    # keep all three loadouts readable over blue-grey asphalt.
    def barrel(y,z,r,d,c=INK,x=0,n=10):
        t.rod((x,y-d*.5,z),(x,y+d*.5,z),r,c,METAL,n)
    t.box(0,.292,-.087,.083,.125,.163,"363634",METAL,lean=.26)
    t.box(0,.335,-.052,.061,.19,.019,"656352",METAL)
    if key in ("Rifle","Shotgun"):
        color="494e51" if key=="Rifle" else "82482b"
        t.taper([((0,-.076,.002),(.064,.086)),((0,.023,.006),(.061,.08)),
                 ((0,.141,.013),(.044,.049)),((0,.239,.022),(.046,.058))],
                color,METAL,n=8,axis=(1,0,0),smooth=False)
        t.box(0,-.079,.007,.128,.031,.196,TAR,METAL,lean=-.14)
        t.box(0,.016,.074,.11,.128,.041,tint(color,1.27),METAL)
        t.box(0,.374,.029,.121,.38,.147,"3d4345",METAL)
        for a in [-1,1]:
            t.box(.063*a,.401,.041,.016,.188,.051,TAR,METAL)
            t.box(.071*a,.418,.048,.019,.151,.026,SILVER,METAL)
            t.box(.068*a,.292,.059,.02,.033,.023,"8a7448",METAL)
    if key=="Rifle":
        t.taper([((0,.452,-.021),(.047,.084)),((0,.467,-.161),(.046,.079)),
                 ((0,.512,-.259),(.043,.077))],"6c704f",METAL,n=8,axis=(1,0,0),smooth=False)
        t.box(0,.505,-.241,.109,.151,.047,INK,METAL,lean=.21)
        t.box(0,.376,.113,.099,.336,.019,"798078",METAL)
        t.box(0,.329,.153,.094,.159,.079,TAR,METAL)
        for j in [-1,1]:
            t.box(0,.328+j*.081,.156,.061,.011,.051,"8e4e42",GLASS)
            t.box(.047*j,.383,.149,.034,.086,.041,"6b6f6a",METAL)
        t.box(0,.728,.039,.129,.394,.112,INK,METAL)
        for j in range(10):
            t.box(0,.546+j*.039,.062,.138,.019,.092,"5d6666",METAL)
        barrel(1.064,.037,.029,.298,"868e88")
        barrel(1.215,.037,.052,.161,"414747",n=12)
        for y in [1.159,1.276]:
            barrel(y,.037,.055,.021,"7a807b")
        barrel(1.299,.037,.039,.012,"111317")
        t.box(0,.817,.124,.052,.126,.041,AMBER,METAL)
        t.box(-.089,.793,.052,.056,.157,.062,"242c30",METAL)
        barrel(.871,.054,.028,.01,"c6b965",-.089)
    elif key=="Shotgun":
        barrel(.932,.051,.049,.816,SILVER)
        barrel(.919,-.038,.044,.756,INK)
        barrel(.727,-.048,.076,.289,"82472a")
        for j in range(6):barrel(.622+.041*j,-.049,.083,.016,"512f23")
        for j in range(5):
            y=.245+j*.056
            t.rod((-.079,y,-.043),(-.079,y,.073),.026,"9e3728",METAL,n=7)
            t.rod((-.079,y,.071),(-.079,y,.094),.027,BRASS,METAL,n=7)
        barrel(1.33,.051,.053,.044,"505750")
        barrel(1.354,.051,.042,.012,"111719")
        t.box(0,1.239,.11,.044,.054,.023,"d06535",METAL)
        t.box(0,.357,.111,.088,.147,.025,AMBER,METAL)
    else:
        barrel(.37,-.015,.152,.664,"464b4c",n=14)
        barrel(.674,-.014,.189,.126,"686e70",n=16)
        barrel(.203,-.019,.186,.114,BRASS,n=14)
        barrel(.41,-.029,.147,.055,"29312f")
        barrel(.399,-.147,.155,.314,"64654f",.24,12)
        for j in range(6):
            barrel(.256+.056*j,-.147,.159,.019,"454335",.24,12)
        t.box(0,.439,.136,.147,.345,.197,"303536",METAL)
        t.box(0,.427,.243,.068,.394,.043,AMBER,METAL)
        for i in range(7):
            a=tau*i/7
            x,z=.121*cos(a),.121*sin(a)-.018
            barrel(1.136,z,.041,.818,tint(SILVER,.94 if i%2 else .71),x,9)
            barrel(1.553,z,.031,.018,TAR,x,8)
        for y in [.924,1.263,1.479]:
            barrel(y,-.018,.173,.089,"3f4648",n=16)
            barrel(y+.034,-.018,.176,.024,BRASS if y<1.3 else "8b8d89",n=16)
    gun_trim(t,key)
    return t.join(key,upper,(.09,.115,.44))

def make_cast():
    for i,role in enumerate(ROLES):
        t=Carving(role,i)
        offset=(-4.5,-2.6,-.68,1.2,3.13,4.98,6.83,8.68)[i]
        root=empty(role.name,(offset,0,0),coll=role.name)
        upper=torso(t,root)
        if t.name=="Ranger":
            ranger_head(t)
            helmet_fit(t)
        else:
            face(t)
            t.verts[:]=[(x,y,z*role.height) for x,y,z in t.verts]
        t.join(t.name+"Head",upper,(0,.092,.735))
        for a,label in [(-1,"L"),(1,"R")]:
            lower_body(t,root,a,label)
            if t.name=="Ranger":rescue_arm(t,upper,a,label)
            else:infected_arm(t,upper,a,label)
        if t.name=="Ranger":
            for key in ["Rifle","Shotgun","Gatling"]:
                weapon(t,upper,key)
            # Decouple the legacy muzzle flash from the number of cloth vertices.
            flash=Random(205)
            flash.getrandbits(5274*32)
            for j in range(10):
                a=tau*j/10.
                t.rod((0,0,0),(.137*cos(a),flash.uniform(.19,.56),.148*sin(a)),
                      .085,"ffcd69","Spark",n=6,end=.004)
            t.apple(0,.071,0,.123,.197,.12,"fff2aa","Spark")
            t.join("Flash",upper,(.09,1.4,.476))


def relief_box(t,pos,size,color,finish=FABRIC,ch=.011):
    """Three-zone bevel on accessory cases and trauma packs."""
    x,y,z=pos
    w,d,h=(k*.5 for k in size)
    v=min(w*.52,d*.52,h*.52,ch)
    t.form([(x,y,z-h,w-v,d-v),(x,y,z-h+v,w,d),
            (x,y,z+h-v,w,d),(x,y,z+h,w-v,d-v)],color,finish,n=12,box=.35,
           phase=pi/12,shade=t.cloth(color,.047,hems=[0]),smooth=False)

def radio_pack(t):
    # Two shoulder harness straps wrap over the rain shell and support
    # a zippered fabric bag. A rubber rail separates it from the plate.
    for a in (-1,1):
        t.taper([((.161*a,.172,.426),(.047,.038)),((.192*a,.111,.527),(.052,.037)),
                 ((.219*a,.029,.597),(.05,.036)),((.215*a,-.063,.6),(.048,.039)),
                 ((.205*a,-.132,.552),(.043,.04)),((.174*a,-.176,.438),(.051,.046)),
                 ((.176*a,-.201,.289),(.045,.048))],
                "2b3436",n=8,axis=(1,0,0))
        t.seam([(.214*a,.133,.548),(.235*a,.038,.629),(.232*a,-.07,.632),
                (.221*a,-.154,.579),(.195*a,-.183,.497)],"8b8462",.007,n=5)
        t.box(.217*a,.028,.629,.079,.058,.015,"bd7029",PLATE,lean=-.2)
        t.box(.177*a,-.141,.521,.086,.069,.054,"586054",PLATE,lean=.58)
        t.box(.174*a,-.154,.535,.052,.064,.052,"262d2b",PLATE,lean=.58)
        t.box(.155*a,-.196,.431,.086,.071,.076,"555e5b")
    t.form([(0,-.215,.096,.146,.101),(0,-.213,.127,.19,.13),
            (0,-.221,.424,.198,.129),(0,-.213,.495,.185,.117),
            (0,-.212,.53,.141,.092)],
           "424a48",n=16,box=.54,shade=t.cloth("45504b",.126,hems=[0,1]))
    # Top carry handle and a continuous zip track around the rim.
    t.taper([((-.093,-.231,.49),(.022,.016)),((-.079,-.246,.571),(.018,.013)),
             ((.079,-.246,.571),(.018,.013)),((.093,-.231,.49),(.022,.016))],
            "232c2e",n=7,axis=(0,1,0))
    for x in [-.161,.161]:
        t.seam([(x,-.154,.117),(x,-.155,.431),(x,-.183,.501),(x,-.27,.509),
                (x,-.316,.461),(x,-.328,.176),(x,-.285,.131)],"202927",.009,n=5)
    for z in [.134,.427,.458]:
        t.form([(0,-.223,z+dz,.203,.134) for dz in [0.,.018]],
               "242e31",n=16,box=.5,caps=False)
    # Compression straps, stamped fasteners, medical cross and a locator.
    for a in [-1,1]:
        for zz in [.18,.282]:
            t.box(a*.189,-.228,zz,.032,.194,.046,"22292c")
            relief_box(t,(a*.206,-.216,zz),(.031,.081,.058),"858264",PLATE,.006)
            t.box(a*.221,-.218,zz,.011,.039,.034,INK,PLATE)
            t.box(a*.214,-.264,zz,.016,.036,.057,"626853")
        t.box(.115*a,-.355,.254,.038,.029,.207,"343e3a")
        t.box(.09*a,-.349,.466,.114,.028,.036,"ad6126")
        t.box(.096*a,-.358,.473,.074,.013,.024,"d3903c")
        t.box(.157*a,-.331,.391,.026,.031,.047,"83866d",METAL)
        t.rod((.16*a,-.338,.397),(.158*a,-.355,.342),.007,"b1783c",METAL,5)
    relief_box(t,(0,-.351,.255),(.279,.077,.231),"555d4d",FABRIC,.016)
    # A domed, replaceable trauma panel sits in a bright waterproof gasket.
    relief_box(t,(0,-.382,.256),(.247,.043,.2),"ba6427",FABRIC,.011)
    relief_box(t,(0,-.396,.257),(.222,.046,.17),"1e2c30",FABRIC,.013)
    t.box(0,-.423,.259,.136,.013,.045,"ffdfac","Weak")
    t.box(0,-.425,.259,.046,.014,.131,"ffdfac","Weak")
    for a in [-1,1]:
        for v in [-1,1]:
            t.rod((.092*a,-.414,.254+.059*v),(.092*a,-.426,.254+.059*v),
                  .009,"a8916b",METAL,6)
    relief_box(t,(0,-.352,.393),(.282,.059,.073),"18262a",PLATE,.012)
    t.box(0,-.385,.393,.23,.016,.029,"77ddd3",GLOW)
    for x in [-.112,0,.112]:
        t.box(x,-.394,.393,.008,.013,.041,"757e6f",METAL)
    # A rolled rescue sling and two retaining straps project below the pack.
    # Keep the centre of mass tight against the torso during the climb.
    t.taper([((x,-.292,.097),r) for x,r in [(-.209,.04),(-.195,.059),(-.16,.061),
             (-.111,.055),(0,.067),(.111,.055),(.16,.062),(.195,.059),(.209,.04)]],
            "b06429",n=12,axis=(0,1,0),
            shade=lambda k,j,*_:tint("db7a2e",.97+.17*cos(j*1.74+.27*k)))
    for a in [-1,1]:
        t.rod((.206*a,-.292,.097),(.214*a,-.292,.097),.034,"542f1e",n=10)
        t.rod((.213*a,-.292,.097),(.216*a,-.292,.097),.023,"e1a25f",n=10)
        t.rod((.097*a,-.292,.097),(.134*a,-.292,.097),.063,"202a2b",n=12)
        t.taper([((.116*a,-.298,.041),(.021,.008)),((.116*a,-.347,.059),(.021,.008)),
                 ((.116*a,-.363,.122),(.021,.008)),((.14*a,-.367,.183),(.021,.008)),
                 ((.15*a,-.358,.301),(.02,.008)),((.146*a,-.339,.415),(.019,.009))],
                "283136",n=6,axis=(1,0,0))
        t.box(.15*a,-.367,.228,.054,.025,.079,"7b8267",PLATE)
        t.box(.15*a,-.381,.228,.034,.01,.052,"1b292c",PLATE)
        t.box(.15*a,-.384,.222,.04,.012,.017,"dca452",PLATE)
    # Recessed radio on the visible shoulder, with the aerial rooted in a
    # threaded socket. Deep ribs read even at game-camera scale.
    relief_box(t,(.205,-.227,.427),(.093,.135,.179),"212c30",PLATE,.012)
    t.box(.251,-.226,.44,.016,.111,.104,"485253",PLATE)
    t.box(.263,-.226,.465,.011,.084,.032,"142222",GLASS)
    t.box(.269,-.227,.468,.005,.058,.012,"8bc9b7","Weak")
    for i in range(5):
        t.box(.267,-.225,.434-.012*i,.011,.083,.005,"1d272a",PLATE)
    t.box(.233,-.156,.43,.046,.014,.05,"936332",PLATE)
    t.cyl(.223,-.202,.535,.019,.051,"4b5352",METAL,9)
    t.cyl(.214,-.267,.533,.016,.036,TAR,METAL,9)
    t.rod((.214,-.267,.534),(.233,-.304,.798),.009,TAR,METAL,n=7,end=.005)
    t.rod((.232,-.302,.786),(.233,-.306,.807),.007,"847667",METAL,n=7)
    for i in range(3):
        t.cyl(.213,-.268,.552+.006*i,.012,.004,"595a50",METAL,8)
    # Spare bottle, protective bands and a braided supply hose.
    t.form([(-.215,-.216,z,u,u) for z,u in [(.113,.041),(.145,.066),(.418,.066),(.456,.041),(.493,.023)]],
           "91a59f",METAL,n=12)
    for z in [.159,.283,.371]:
        t.cyl(-.215,-.216,z,.068,.037,"2a3739",FABRIC,12)
        t.box(-.281,-.213,z,.018,.062,.042,"757764",PLATE)
    t.cyl(-.215,-.216,.456,.04,.031,"bc8a4d",METAL,10)
    t.seam([(-.215,-.219,.483),(-.209,-.223,.56),(-.14,-.118,.63),(-.129,-.032,.584)],TAR,.015,FABRIC,7)
    t.seam([(-.193,-.232,.481),(-.197,-.223,.551),(-.141,-.124,.616)],"827468",.005,FABRIC,5)
    # Side waist pads and belt hardware.
    for a in [-1,1]:
        for z in [.205,.298]:
            t.box(.241*a,-.004,z,.053,.249,.045,"1c292d")
            t.box(.269*a,-.058,z,.014,.065,.058,"576254")
            t.box(.278*a,-.058,z,.009,.032,.031,"202526")
        t.box(.261*a,.005,.046,.063,.13,.099,"283634")
        t.box(.296*a,.005,.042,.018,.109,.069,"555c4b")
        t.box(.307*a,.005,.041,.007,.058,.022,"1b1c1c")
        t.box(.261*a,-.022,.132,.044,.092,.022,"be8c50",METAL)


def helmet_fit(t):
    # Painted seam, rear mount, split cheek guard and metal pivots.
    t.form([(0,.016,.042,.181,.204),(0,.016,.051,.182,.208)],"583923",PLATE,n=20,
           distort=lambda i,j,a,x,y,z:(x,y,z+.023*sin(a)+.008*cos(2*a)),caps=False)
    t.form([(0,.003,.079,.165,.185),(0,.003,.094,.166,.183)],"b05b1d",PLATE,n=22,caps=False)
    t.form([(0,-.013,-.107,.078,.097),(0,-.014,-.064,.116,.128),(0,-.021,.052,.124,.146)],
           "252e32",n=12,shade=t.cloth("343e40",.08,hems=[0,1]))
    for a in [-1,1]:
        t.rod((.141*a,-.017,.026),(.178*a,-.017,.026),.079,"171f26",PLATE,n=14)
        t.rod((.178*a,-.017,.026),(.19*a,-.017,.026),.065,"576160",METAL,n=14)
        t.rod((.188*a,-.017,.026),(.198*a,-.017,.026),.05,"243136",PLATE,n=14)
        for j in range(4):
            d=j*pi*.5+.35
            yy,zz=-.017+.057*sin(d),.026+.057*cos(d)
            t.rod((.191*a,yy,zz),(.197*a,yy,zz),.007,"b5ac8e",METAL,n=6)
        for j in range(-2,3):
            t.box(.199*a,-.017+j*.012,.026,.007,.006,.047,"797d72",METAL)
        t.rod((.182*a,-.054,.069),(.156*a,-.007,.145),.011,"3d484a",METAL,n=6)
        t.rod((.148*a,.054,.148),(.177*a,.054,.148),.012,"99856b",METAL,n=6)
        # Rescue badge: type has enough thickness to remain clear at 720p.
        t.box(.151*a,-.065,.127,.027,.094,.048,"ad5c1d",PLATE)
        t.text("06",.167*a,-.065,.126,.067,.036,"f8db96","Weak",a*pi/2)
        t.box(.138*a,-.103,.086,.012,.051,.014,"f3c170",PLATE)
        t.seam([(.13*a,-.018,-.011),(.118*a,.016,-.079),(.093*a,.102,-.121)],
               "181e21",.013,FABRIC,6)
        for j in [-1,1]:
            t.rod((a*.069,.161,-.069+j*.019),(a*.095,.201,-.069+j*.019),
                  .007,"ac9472",METAL,n=6)
        t.box(.057*a,.197,.132,.017,.082,.064,"696b5e",METAL)
        for i in range(3):
            t.box(.134*a,.103,.126+.009*i,.013,.037,.005,"563824",PLATE,yaw=-a*.35)
    t.seam([(.187,-.036,.0),(.187,.069,-.057),(.146,.14,-.075),(.081,.206,-.086)],"1e282b",.008,METAL,6)
    t.rod((.078,.204,-.086),(.043,.211,-.079),.016,"303734",METAL,8)
    # Recessed rear locator and a neck guard extending past the helmet rim.
    relief_box(t,(0,-.174,.086),(.158,.045,.057),"293538",PLATE)
    t.box(0,-.2,.086,.112,.014,.028,"e96e19","Weak")
    for x in (-.033,0,.033):
        t.box(x,-.208,.086,.023,.006,.019,"ffbb64","Weak")
    rows=[]
    for k,(w,d,z) in enumerate(((.15,.148,-.008),(.165,.171,.005),(.168,.18,.027),(.155,.172,.064))):
        rows.append([(w*sin(a),-.006-d*cos(a),z-.019*cos(a*2))
                     for a in [j*pi/22 for j in range(-8,9)]])
    t.sculpt(rows,"ad581e",PLATE,closed=False,
             shade=lambda k,*_:("342825","d67a25","f6a630","904511")[k])
    t.seam(rows[0],"282d2e",.008,PLATE,6)
    # Crown ribs protect the tape from abrasion and cast thin highlights.
    for side in [-1,1]:
        rib=[(.083*side,.13,.169),(.077*side,.104,.199),(.07*side,.04,.221),
             (.07*side,-.06,.219),(.078*side,-.115,.199),(.09*side,-.142,.159),
             (.088*side,-.145,.112)]
        t.seam(rib,"ad581e",.011,PLATE,7)
        t.seam([(x,y,z+.008) for x,y,z in rib],"ed9135",.006,PLATE,6)
    for x,y,z,a in [(.147,.072,.145,.31),(.15,.065,.151,.54),(.148,-.077,.145,1.18),
                    (.165,-.023,.096,1.18),(.135,.094,.14,.4),(-.14,.094,.127,.33)]:
        t.patch([(x,y,z),(x+.001,y+.012,z+.008*a),(x,y+.018,z+.005*a)],"6c5539",PLATE)

def sleeve_patch(t,side,elbow):
    # A sewn-on octagonal arm badge sits proud of the sleeve.
    y,z=.047,-.043
    t.rod((.074*side,y,z),(.131*side,y,z),.084,"233338",n=8,end=.073)
    t.rod((.129*side,y,z),(.134*side,y,z),.067,"a69a73",n=8)
    t.rod((.134*side,y,z),(.139*side,y,z),.06,"333f3e",n=8)
    for dy,dz in [(.08,.022),(.022,.08)]:
        t.box((.141 if dy>.035 else .142)*side,y,z,.007,dy,dz,"e3dab9")
    for j in range(8):
        a=tau*j/8
        t.rod((.134*side,y+.061*sin(a),z+.061*cos(a)),
              (.134*side,y+.061*sin(a+.29),z+.061*cos(a+.29)),.0026,"c6b68b",n=4)
    # Use the actual joint centre on both sides, even on the support arm.
    u,v,h=elbow
    t.taper([((u+side*d,v-.01,h),r) for d,r in
             [(.045,.069),(.07,.084),(.103,.075),(.117,.06)]],
            "35484c",PLATE,n=10,shade=lambda k,*_:("1d2729","5f6d65","374846","242d31")[k])
    for k in [-1,0,1]:
        t.box(u+.118*side,v-.01,h+.024*k,.013,.082-abs(k)*.019,.012,"757c6b",PLATE)

def gun_trim(t,key):
    if key=="Rifle":
        for a in [-1,1]:
            # Split fairings, catch and a short curved charging handle.
            t.box(.066*a,.36,-.019,.014,.243,.025,"565c5b",METAL)
            t.box(.066*a,.338,.084,.012,.247,.008,"878372",METAL)
            t.box(.055*a,.431,-.122,.014,.023,.128,"3b413d",METAL,lean=-.081)
            for j in range(3):
                t.box(.057*a,.474+j*.028,-.156,.009,.014,.121,"808269",METAL,lean=-.142)
            t.box(.061*a,.79,-.012,.018,.193,.019,"7a7b74",METAL)
            for j,y in enumerate([.225,.335,.511,.848]):
                z=.013 if j!=1 else .049
                t.rod((.053*a,y,z),(.078*a,y,z),.009,"aeab98",METAL,n=6)
            for k in range(5):
                t.box(.068*a,.56+.078*k,.04,.009,.019,.053,"353b39",METAL)
            t.rod((.046*a,.362,.169),(.057*a,.362,.169),.012,"82877d",METAL,n=6)
        t.rod((.07,.322,.027),(.101,.286,.013),.01,"283232",METAL,n=6)
        t.box(.102,.269,.012,.025,.047,.026,"524f45",METAL)
        t.box(0,.91,.115,.092,.053,.043,"50595a",METAL)
        for i in range(3):
            t.rod((0,1.132+i*.02,.037),(0,1.142+i*.02,.037),.056,"414a4b",METAL,n=12)
        t.rod((0,1.275,.037),(0,1.291,.037),.051,"a49f8c",METAL,n=12)
        t.box(0,.327,.196,.067,.133,.013,"626457",METAL)
        t.rod((.026,.39,.121),(.026,.416,.121),.005,"df7b27",GLOW,n=7)
    if key=="Gatling":
        for a in [-1,1]:
            for j in range(6):
                t.box(a*.11,.329+j*.046,.102,.034,.022,.099,"737a77",METAL)
    if key=="Shotgun":
        for side in [-1,1]:
            for j in range(3):
                y=.366+j*.066
                t.rod((.057*side,y,.03),(.068*side,y,.03),.009,"cdc2ac",METAL,n=6)

