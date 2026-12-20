"""District architecture kits for the Blender harbour file.

All measurements are metres. Details use their own PRNG so the level's object
placements, collision boxes and item locations remain reproducible. Broken
corners start on the second storey, leaving the ground floor collision valid.
"""
from math import pi, sin, cos, tau, sqrt, atan2, hypot
from random import Random
from streets import s, xy, panel, dark, tar, trim, chalk, hazard, red, warm, ice, M, G, W, L, C, P

b=s.box
COPPER="Corrode"
BRICK="Fracture"
STONE="Stained"
BRICK_COLOURS=("d59979","bc7750","efb99a","895848","ce7053")
GREYS=("87857b","c3b8a9","a99c8b","c9c4b8","86705b")
DUST=("81786b","574f47","6b655f","5c5c58")
SOOT="27272a"
OIL="191e21"
STEEL="524b43"
WIRE="262528"
GILT="b08954"
HOT="ffad55"
ICE="b5e2ea"

def strand(points,r=.022,c=WIRE,coat=M):
    for a,bp in zip(points,points[1:]):
        if a!=bp:
            s.tube(a,bp,r,c,coat,5)

def cable(first,last,drop,r=.027,n=8,co=WIRE):
    x,y,z=first
    dx,dy,dz=(q-p for p,q in zip(first,last))
    strand([(x+dx*u,y+dy*u,z+dz*u-4*drop*u*(1-u))
            for u in (i/n for i in range(n+1))],r,co,M)

def pipe(x,y,z,w,h,co="626367",r=.046):
    pts=[(x,y,z),(x,y,z+h-.15),(x+.15*(1 if w>0 else -1),y,z+h),(x+w,y,z+h)]
    strand(pts,r,co)
    for height in (z+.17,z+h*.59,z+h-.23):
        s.cyl(x,y,height,r*1.39,.064,STEEL,M,7)

def rung(x,y,z,w,h,co=STEEL):
    for j in [-1,1]:
        b(x+j*w*.5,y,z+h*.5,.051,.083,h,co,M)
        for k in [.11,h-.13]:
            b(x+j*w*.5,y-.077,z+k,.119,.2,.063,co,M)
    for j in range(1,int(h/.34)+1):
        b(x,y,z+.33*j,w,.052,.052,"727272",M)

def facet(x,y,z,w,h,c,coat=P,slant=0):
    """Surface graphic on a wall, facing local +Y."""
    if slant:
        with s.frame(x,y,z):
            pts=[(-w/2,-h/2),(-w/2,h/2),(w/2,h/2),(w/2,-h/2)]
            s.poly([(u*cos(slant)+v*sin(slant),0,v*cos(slant)-u*sin(slant)) for u,v in pts],c,coat)
    else: panel(s,x,y,z,w,h,c,coat)

def ragged_wall(x,y,z,w,h,col,coat,rng):
    # Slight convex facets avoid self-crossing at small scales.
    pts=[]
    n=11
    phase=rng.uniform(-.2,.2)
    for j in range(n):
        a=-j*tau/n+phase
        u,v=cos(a)*w*.5,sin(a)*h*.5
        pts.append((x+u*rng.uniform(.63,1.16),y,z+v*rng.uniform(.72,1.04)))
    s.poly(pts,col,coat)

def diagonal(x,y,z,w,h,col,coat=P):
    """Ribbon across a wall, w and h are the signed offsets."""
    sz=.027
    s.poly([(x,y,z-sz),(x,y,z+sz),(x+w,y,z+h+sz),(x+w,y,z+h-sz)],col,coat)

def crazing(x,y,z,scale,rng):
    # Branching diagonal grout breaks below a failing lintel.
    u,v=x,z
    sign=rng.choice((-1,1))
    for j in range(6):
        dx=sign*scale*rng.uniform(.05,.29)*(-.7 if j in [1,4] else 1.)
        dz=-rng.uniform(.075,.247)*scale
        diagonal(u,y,v,dx,dz,SOOT)
        if j in [1,3]:
            diagonal(u,y+.002,v,-dx*1.72,dz*.69,"343435")
        u+=dx
        v+=dz

def slab(x,y,z,w,d,h,c,mat,rng,turn=0,slump=0):
    """A convex, chipped fender stone or brick, with a tilted cap."""
    with s.frame(x,y,z,turn):
        planar=[(a*w,b*d) for a,b in [(-.48,-.36),(-.25,-.51),(.39,-.46),(.5,-.21),(.46,.42),(-.36,.49),(-.5,.23)]]
        shape=[]
        taper=rng.uniform(.53,.94)
        for k in [0,1]:
            shape.append([(u*(taper if k else 1.),v*(taper if k else 1.),
                          h*(k-.5)+u*slump) for u,v in planar])
        s.loft(shape,c,mat)

def apron(x,y,z,w,d,rng,amount=22,tall=False):
    """A mound against the wall that thins to chips on the walkable side."""
    with s.frame(x,y,z):
        pts=[]
        a0=rng.uniform(-.22,.22)
        for j in range(18):
            a=j*tau/18+a0
            r=rng.uniform(.73,1.11)
            pts.append((cos(a)*w*.53*r,(.48+.56*sin(a)*r)*d,.001))
        s.poly(pts,"cec3ae","Rubble")
        for i in range(amount):
            pull=rng.random()
            dx,dy=(rng.random()-.5)*w,d*(1.-pull**1.25)
            big=pull>.74
            brick=rng.random()<.36
            if brick:
                side=rng.uniform(.19,.366)
                b(dx,dy,.037+pull*.044+(.17*pull if tall else 0.),side,
                  side*.48,.122,rng.choice(BRICK_COLOURS),C,yaw=rng.uniform(0,pi),
                  lean=rng.uniform(-.45,.45),roll=rng.uniform(-.37,.37))
            elif big:
                side=rng.uniform(.28,.71) if tall else rng.uniform(.18,.49)
                height=rng.uniform(.16,.43) if tall else rng.uniform(.044,.19)
                slab(dx,dy,height*.36,side,side*rng.uniform(.55,1.05),height,
                     rng.choice(GREYS),"Debris",rng,rng.uniform(0,pi),rng.uniform(-.29,.36))
            else:
                # Tiny angular chips do not need six-sided meshes.
                u=rng.uniform(.034,.255)
                s.poly([(dx-u*.43,dy+.21*u,.008),(dx-u*.15,dy-.422*u,.008),
                        (dx+.46*u,dy-.21*u,.008),(dx+.17*u,dy+.24*u,.008)],
                       rng.choice(DUST+GREYS),P)
        for j in range(6):
            dx=rng.uniform(-.5,.5)*w
            dy=d*rng.uniform(.49,1.09)
            s.quad(dx,dy,.011+j*.0006,rng.uniform(.054,.19),rng.uniform(.031,.187),
                   rng.choice(["a3b4ae","748b85","7a9c9c"]),L,rng.uniform(0,pi))

def girder(p1,p2,depth=.14,col="8a6656"):
    """A steel beam, with two flanges rather than a round pole."""
    a,bp,c=p1
    x,y,z=p2
    dx,dy,dz=x-a,y-bp,z-c
    angle=atan2(-dy,dx)
    slope=atan2(-dz,hypot(dx,dy))
    length=hypot(hypot(dx,dy),dz)
    with s.frame((x+a)/2,(y+bp)/2,(z+c)/2,angle):
        b(0,0,0,length,.053,depth*1.68,col,COPPER,roll=slope)
        for j in [-1,1]:
            b(sin(slope)*j*depth*.77,0,cos(slope)*j*depth*.77,length,depth,.047,col,COPPER,roll=slope)

class Plan:
    def __init__(self,w,d,levels,txt):
        self.w,self.d,self.levels=w,d,levels
        self.h=levels*3.04+1.24
        self.title=" ".join((txt or "").split())
        x,y=xy(0,0)
        salt=(round(50*x)*149417+round(50*y)*657+round(100*w)*31)%2147483647
        rng=self.rand=Random(salt)
        self.severity=rng.choices([0,1,2,3],[12,29,30,29])[0]
        if self.title in ("EAST FREIGHT","CITY POLICE","RIVERS GRILL","CANNERY","MERCY WARD"):
            self.severity=3
        if self.title in ("RX 24","ST. JUDES","PALACE ROOMS","CLUB 77","NIGHT BAR"):
            self.severity=1
        self.breached=self.severity>=3
        self.sign=rng.choice([-1,1])
        if self.title in ("CITY POLICE","RIVERS GRILL","EAST FREIGHT"):
            self.sign=-1
        self.side=1 if self.sign==1 else 3
        self.bays=(max(2,round(w/2.53)),max(2,round(d/2.53)))
        self.cut_w=(w-.88)*(3 if w>=20 else 2)/self.bays[0]+.39
        self.cut_d=(d-.88)*(1 if d<=10 else 2)/self.bays[1]+.39
        self.cut_w=min(self.cut_w,w*.46)
        self.cut_d=min(self.cut_d,d*.43)
        self.kind="walkup"
        by_use={"loft":("CANNERY","DYEWORKS","TANNERY","EAST FREIGHT","AUTO REPAIR","PRINT","RAIL OFFICE","TOW AWAY","TOOLS","ARCHIVE","WORKWEAR"),
                "artdeco":("RIVERS GRILL","DINER","NIGHT BAR","CLUB 77","PALACE ROOMS","RAVEN PUB","VINYL","VHS VIDEO","RECORDS","MUSIC","POOL"),
                "municipal":("CITY POLICE","PRECINCT 9","MERCY WARD","ST. JUDES","CAMPUS 3","GREEN PARK")}
        for genre,names in by_use.items():
            if self.title in names:self.kind=genre
        self.feature=(rng.randrange(5),rng.randrange(3))
        self.street_no=(int(abs(2*x+y))+41)%600+9
        self.x,self.y=x,y

    def alias(self,txt):
        if self.title=="PAWN 24":
            return ("WEST END NEWS" if self.x<-96 else ("PAWN  24" if self.y<-36 else "TAILOR"))
        if self.title=="TANNERY" and self.y>0:return "ENAMEL   WORKS"
        if self.title=="WORKWEAR" and self.x>96:return "BLUE   COLLAR"
        if self.title=="RIVERS GRILL" and self.y>0:return "MEL'S   DINER"
        if self.title=="MOTEL 13" and self.y>0:return "AMBER   LODGE"
        return txt

    def missing(self,side,u):
        if not self.breached:return False
        if side==0:return self.sign*u>self.w*.5-self.cut_w-.34
        if side==self.side:return -self.sign*u>self.d*.5-self.cut_d-.34
        return False


    def shell(self,wall,mat,outer):
        w,d,h=self.w,self.d,self.h
        if not self.breached:
            b(0,0,h*.5,w,d,h,wall,mat)
            b(0,0,h-.26,w+.34,d+.34,.176,outer,M)
        else:
            # The upper corner is physically removed. Roof and lintel are two
            # staggered L-pieces with a chipped slab at the torn-out joint.
            b(0,0,2.109,w,d,4.218,wall,mat)
            k,cw,cd=self.sign,self.cut_w,self.cut_d
            for half,z,ex,sy,ch,style in [
                ((h+4.216)*.5,h-4.216,0,0,wall,mat),
                (h-.26,.176,.17,.17,outer,M)]:
                b(0,-cd/2,half,w+ex*2,d-cd+sy*2,z,ch,style)
                b(-k*cw/2,(d-cd)/2+sy*.5,half,w-cw+ex*2,cd+sy,z,ch,style)
            self.corner()
        # Exposed stone skirting, cornice, soffit.
        b(0,0,.42,w+.21,d+.21,.81,"aca090",STONE)
        b(0,0,.885,w+.244,d+.244,.116,"6c6960",C)
        b(0,0,4.14,w+.39,d+.39,.187,"9e9385",C)
        b(0,0,4.014,w+.301,d+.301,.086,"433c36",M)

    def roof(self):
        """Glazed paper roof over occupied shell, not over collapsed floors."""
        w,d,h=self.w,self.d,self.h
        k,cw,cd=self.sign,self.cut_w,self.cut_d
        if not self.breached:
            b(0,0,h,w+.48,d+.48,.24,"a19d93",C)
            b(0,0,h+.12,w-.45,d-.45,.047,"898d8f","Grime")
            for a in [-1,1]:
                b(a*w*.5,0,h+.24,.26,d+.319,.54,"9a938d",C)
                b(0,a*d*.5,h+.24,w+.25,.26,.54,"9a938d",C)
        else:
            for z,eps,t,c,mt in [(0,.24,.24,"a19d93",C),(.12,-.22,.046,"898d8f","Grime")]:
                b(0,-cd/2-eps/2,h+z,w+eps*2,d-cd+eps,t,c,mt)
                b(-k*(cw+eps)/2,d*.5-cd*.5+eps/2,h+z,w-cw+eps,cd+eps,t,c,mt)
            for side in (-1,1):
                loss=cd if side==k else 0
                b(side*w*.5,-loss*.5,h+.24,.26,d+.31-loss,.54,"9a938d",C)
                loss=cw if side==1 else 0
                b(-k*loss*.5,side*d*.5,h+.24,w+.25-loss,.26,.54,"9a938d",C)
        # Patch strips and steel ducting run towards the intact rear side.
        for j in range(2):
            y=-d*.36+j*.73
            b(0,y,h+.24,w*.74,.123,.15,"726254",COPPER)
            for x in [-w*.29,w*.27]:
                b(x,y,h+.245,.083,.196,.2,tar,M)
        if self.severity>=1 and self.d>=13:
            # access hatch and ductwork
            b(-k*w*.27,-d*.16,h+.34,2.06,2.79,.46,"665c56",M)
            b(-k*w*.27,-d*.16,h+.59,1.88,2.48,.126,"77766d",COPPER)
            b(-k*w*.27-.45,-d*.16,h+.746,.063,.33,.18,"947557",M)

    def roof_location(self,x,y):
        if self.breached and x*self.sign>self.w/2-self.cut_w-1.38 and y>self.d/2-self.cut_d-1.18:
            return -self.sign*self.w*.29,y
        return x,y

    def corner(self):
        """A partial floor collapse, sheared slab edges and failed steel."""
        k,cw,cd,h=self.sign,self.cut_w,self.cut_d,self.h
        rng=self.rand
        with s.frame(k*(self.w/2-cw),self.d/2-cd):
            # Fire-blackened corner, a faded partition and the open air shaft.
            for f in range(1,self.levels):
                z=4.23+3.04*(f-1)
                b(k*cw*.5,.013,z+1.50,cw,.046,2.94,"938478" if f%2 else "8e827b",STONE)
                b(k*.019,cd*.5,z+1.49,.047,cd,2.91,"766962",BRICK)
                b(k*cw*.22,.051,z+1.082,1.14,.088,2.14,"1b1d1d")
                b(k*cw*.22,.112,z+2.19,1.36,.13,.157,"604834")
                for q in [-1,1]:
                    b(k*cw*.22+q*.585,.12,z+1.07,.095,.16,2.15,"6e5a48",COPPER)
                if f%2==0:
                    # A ripped doorway with a hanging door leaf.
                    b(k*cw*.22+.12,.39,z+1.019,.91,.079,1.95,"69665a",yaw=-.7,roll=.12)
                for j in range(5):
                    dx=k*(.64+cw*.08+j*cw*.15)
                    ragged_wall(dx,.051+.001*j,z+2.77,rng.uniform(.23,.77),rng.uniform(.43,1.11),"64554b",BRICK,rng)
                crazing(k*cw*.81,.073,z+2.74,.96,rng)
                # Cut through the floor profiles with an irregular scallop.
                top=z+2.997 if f<self.levels-1 else h+.097
                seq=[(k*cw,0),(k*cw,.26)]
                for j in range(1,11):
                    u=j/11.
                    depth=rng.uniform(.68,1.18)*(1-.38*sin(u*pi))
                    seq.append((k*cw*(1-u)*depth,cd*u*depth))
                seq+=[(k*.22,cd),(0,cd)]
                points=[(0.,0.)]+seq
                if k==-1:points.reverse()
                s.loft([[(x,y,top+offset) for x,y in points] for offset in [-.263,0]],
                       "b8b2a6",STONE)
                for j,((x,y),(u,v)) in enumerate(zip(seq[1:-2],seq[2:-1])):
                    # Chunks dangling below the deck, one rebar every other slice.
                    width=hypot(u-x,v-y)
                    if width<.025:continue
                    slope=atan2(y-v,u-x)
                    slab((x+u)*.5,(y+v)*.5,top-.19,width+.05,.34,
                         rng.uniform(.12,.493),rng.choice(GREYS),"Debris",rng,slope,rng.uniform(-.24,.24))
                    if j%2==0:
                        bend=rng.uniform(.26,.72)
                        strand([(x,y,top-.103),(x+k*.29,y+.173,top-.145),
                                (x+k*.54,y+.319,top-bend)],.028,"825438",COPPER)
                # Stubs of the masonry skin step up the exposed left and right piers.
                for j in range(10):
                    step=rng.randrange(1,5)
                    gap=rng.randrange(1,5)
                    height=z+.143+j*.283
                    b(k*(max(.07,gap*.138)),cd-.063,height,gap*.285,.34,.267,
                      rng.choice(BRICK_COLOURS),BRICK)
                    b(k*(cw-.058),step*.14,height,.34,step*.28,.272,
                      rng.choice(BRICK_COLOURS),BRICK)
                for j in range(7):
                    x=k*cw*rng.uniform(.39,.95)
                    u=rng.uniform(.22,.57)
                    slab(x,.37,z+.066,u,.309,.22,rng.choice(GREYS),"Debris",rng,rng.uniform(-pi,pi),.23)
                if f<self.levels-1:
                    girder((k*(cw-.28),.09,z+2.82),(k*cw,cd*.78,z+.22),.18,"a87854")
                if f==1:
                    b(k*(cw-.42),cd-.46,z+.494,.59,.61,1.02,"bcada0",STONE)
                    for dx in [-.18,.11]:
                        for dy in [-.22,.16]:
                            strand([(k*(cw-.42+dx),cd-.46+dy,z+.91),
                                    (k*(cw-.42+dx),cd-.46+dy,z+1.28),
                                    (k*(cw-.48+dx),cd-.32+dy,z+rng.uniform(1.34,2.07))],
                                    .025,STEEL,COPPER)
                # Exterior brick aggregate rests on the top of the intact level.
                for j in range(24):
                    xx,yy=k*rng.uniform(.08,cw-.17),rng.uniform(.12,cd-.17)
                    if f>1:yy=min(yy,cd*.21)
                    block_size=rng.uniform(.145,.631)
                    b(xx,yy,z+rng.uniform(.03,.18),block_size,block_size*.51,.162,
                      rng.choice(BRICK_COLOURS+GREYS),C,yaw=rng.uniform(0,pi),roll=rng.uniform(-.26,.42))
            cable((0,cd,h+.14),(k*cw,.11,h-.19),2.09,.031,11)
            strand([(0,cd,h-.08),(.19*k,cd+.23,h-.91),(.09*k,cd+.43,h-1.95),
                    (.45*k,cd+.71,h-2.76)],.042,OIL)
            girder((k*cw*.34,cd,4.27),(k*cw,cd*.38,4.82),.169)


    def window(self,wall,idx,bay,x,z,width,shade,lit,has_ac):
        if bay and self.missing(wall,x):return
        rng=self.rand
        arch=self.kind=="loft"
        def pane(u,v,w,h,d,c,mt=P):facet(x+u,d,z+v,w,h,c,mt)
        # A real dark inner reveal beneath the painted stone sill.
        pane(0,0,width+.183,1.97,.014,"191c1e")
        pane(0,-.004,width,1.79,.026,shade,W if lit else L)
        pane(0,0,.076,1.88,.041,"252b2b")
        pane(0,.243,width,.078,.044,"34353a")
        b(x,.085,z-1.01,width+.38,.295,.145,"b2a594",C)
        if arch:
            # Steel-framed warehouse glazing with a shallow arch at the lintel.
            pane(0,-.289,width,.047,.052,"141a20")
            for j in [-1,1]:
                pane(j*width*.268,0,.049,1.793,.046,"1b2025")
            b(x,.08,z+.996,width+.327,.234,.158,"986d57",BRICK)
            if bay<=1:
                for j in [-1,1]:
                    diagonal(x,.211,z+1.192,j*width*.53,-.167,"b79571")
        elif self.kind=="municipal" or (wall==0 and bay==1):
            b(x,.091,z+.989,width+.387,.203,.155,"b2a28a",STONE)
            for j in [-1,1]:
                pane(j*(width/2+.08),0,.072,1.91,.066,"6c645a",C)
        if not lit and rng.random()<(.084+self.severity*.11):
            # A pane has collapsed inward. Fragments remain in the rebate.
            k=rng.choice([-1,1])
            cx=x+k*width*.253
            fill_width=width*.425
            e=z-.319
            facet(cx,.055,e,fill_width,1.018,"0c1115",P)
            for j in range(4):
                a=cx-fill_width*.5+j*fill_width*.25
                dz=rng.uniform(.117,.47)
                s.poly([(a,.058,e+.51),(a+fill_width*.25,.058,e+.51),
                        (a+fill_width*.093,.058,e+.51-dz)],"5d7173",L)
            if rng.random()<.4:
                for _ in range(rng.randrange(1,4)):
                    b(x,.12+rng.random()*.065,z+rng.uniform(-.61,.57),width+.38,
                      .042,.14,rng.choice(["745039","8f6f51","756251"]),P,roll=rng.uniform(-.31,.16))
        elif lit:
            for j in range(3):
                pane(0,.69-j*.124,width-.04,.069,.075,"7c634f")
            pane(.3,-.227,.127,1.136,.072,"584539")
        if has_ac:
            b(x,.323,z-.81,.725,.542,.412,"968e82",M)
            for j in range(4):
                facet(x,.603,z-.929+j*.071,.59,.029,"1a1f1f")
            facet(x+.267,.606,z-.82,.107,.33,"9b9487")
            for j in [-1,1]:
                b(x+j*.26,.307,z-1.031,.083,.64,.057,STEEL,M)
            if bay<2:
                cable((x+.376,.38,z-.87),(x+.551,.032,z-.413),.314,.014,5)
        if bay<2 and rng.random() < .43:
            # Mineral streaking follows anchors, cracks and sill ends.
            for j in range(3):
                u=rng.uniform(-.63,.63)
                width=rng.uniform(.044,.169)
                c=rng.choice(["685a4b","6c6a5d","58534e"])
                s.poly([(x+u,.023,z-1.071),(x+u+width,.023,z-1.071),
                        (x+u+width*.31,.023,z-rng.uniform(1.19,1.79))],c,STONE)
        if not bay and rng.random() < .37:
            # Ground floor burglary grilles and fence brackets.
            for u in range(-3,4):
                b(x+u*.186,.229,z,.04,.051,1.88,"423a35",M)
            for fault in [-1,1]:
                b(x,.233,z+fault*.687,width+.14,.062,.057,STEEL,M)
        if bay==1 and wall==0 and idx%3==1:
            cable((x-width*.61,.112,z-.971),(x+width*.61,.112,z-.98),.44,.019,6)

    def sprig(self,x,y,z,scale=1):
        # Broken corner ornament and a few angled leaves growing from a gutter.
        rng=self.rand
        for i in range(9):
            u,v=rng.uniform(-.58,.56)*scale,rng.uniform(.226,.52)*scale
            x1=x+u
            z1=z+v
            s.poly([(x,y,z),(x1*.65+x*.35-.065,y+.084,z1-.16),(x1,y+.184,z1),
                    (x1*.67+x*.33+.065,y+.084,z1-.18)],rng.choice(["474833","464931","565d38","616949"]),P)

    def frontage(self,wall,width):
        rng=self.rand
        severity=self.severity
        side=self.sign
        edge=width*.5
        east=wall==self.side
        right=side if wall==0 else (-side if east else rng.choice([-1,1]))
        # Street-level damage is narrow, close to the actual solid wall.
        if wall==0 or (wall==self.side and self.breached):
            apron(right*(edge-1.62),.19,.068,3.34,1.28+severity*.29,rng,18+severity*13)
            if self.breached:
                # Debris slopes toward the clear footway. A support peels off
                # the wall but stops well above the player's head.
                girder((right*(edge-.57),.34,4.32),(right*(edge-1.27),1.56,2.48),.138)
                cable((right*(edge-2.25),.69,3.74),(right*(edge-.61),1.44,2.57),.56,.028,7)
                for i in range(6):
                    span=rng.uniform(.49,1.41)
                    xx=right*(edge-rng.uniform(.2,3.08))
                    slab(xx,.27,.233,span,.45,rng.uniform(.19,.51),rng.choice(GREYS),STONE,rng,rng.uniform(-.21,.34),rng.uniform(-.341,.28))
                for j in [-1,1]:
                    b(right*(edge-1.26),.62+j*.21,.204,1.5,.16,.067,"86603d",yaw=rng.uniform(-.75,.75))
        else:
            if rng.random()<.7:
                apron(right*edge*.54,.18,.066,2.1,1.31,rng,18)
            for j in range(2):
                x=rng.choice([-1,1])*rng.uniform(.13,.76)*edge
                # Different depth offsets avoid z fighting the plaster.
                ragged_wall(x,.128+j*.003,.59,rng.uniform(.8,2.2),.64,"cfb29b",BRICK,rng)
                crazing(x,.14,.79,.51,rng)
        if wall in [1,3]:
            face_right=1 if self.missing(wall,edge) else -1
            x=-face_right*(edge-.749)
            h=self.h if not self.missing(wall,x) else 4.19
            pipe(x,.262,.19,-.45*face_right,h-.72,"665344",.074)
            if rng.random()<.45:self.sprig(x,.31,.062)
        if wall==2:
            # Goods door, jambs, rain hood and protection markings.
            for q in [-1,1]:
                b(q*2.151,.094,1.619,.184,.275,3.213,"695f54",COPPER)
                for j in range(6):
                    facet(q*2.15,.239,.427+j*.237,.19,.107,hazard,P,-.36)
                b(q*2.214,.285,.672,.273,.22,.983,tar,M)
                for j in range(3):
                    facet(q*2.21,.406,.41+j*.294,.255,.105,"ba8544",P,-.42)
            b(0,.305,3.374,4.99,.732,.148,"514d4a",COPPER,lean=-.147)
            b(0,.259,2.86,1.545,.048,.272,"453d38",M)
            s.text("BAY  "+str(self.street_no),0,.301,2.854,1.252,.168,"c9b788",P)
            # Mortar separation at the side of a loading door and a mains box.
            for q in [-1,1]:
                x=q*(edge-.723)
                pipe(x,.193,.095,-q*.74,3.7,"745a4a",.078)
                ragged_wall(q*(edge*.5+.804),.045,2.4,1.65,2.877,"bd9d8c",BRICK,rng)
                crazing(q*(edge*.5+1.033),.086,3.6,1.43,rng)
            x=right*min(.721*edge,edge-1.131)
            b(x,.29,1.697,.754,.33,1.14,"7c7970",COPPER)
            facet(x,.469,1.73,.45,.287,"d1ad55")
            for j in range(3):
                facet(x,.475,1.38-j*.055,.475,.031,tar)
            cable((x,.34,2.22),(right*(edge-.686),.23,2.756),.51,.032,7)
            cable((x,.32,2.22),(right*(edge-.686),.256,2.71),.73,.024,7)
        # Deliberately fewer pipes on the street-facing side.
        if wall==0:
            for q in [-1,1]:
                x=q*(edge-.28)
                if not self.missing(wall,x):
                    b(x,.173,self.h*.5,.142,.129,self.h-.56,"705e4e",COPPER)
            if self.kind=="municipal":
                for j in range(1,self.bays[0]):
                    u=(j-self.bays[0]/2)*(width-.88)/self.bays[0]
                    if not self.missing(wall,u):
                        b(u,.132,(self.h+4.4)*.5,.244,.252,self.h-4.4,"b6b0a1",STONE)
                        b(u,.212,self.h-.615,.45,.319,.364,"cabb9d",C)
            if self.kind=="artdeco":
                for q in [-1,1]:
                    x=q*(edge-.438)
                    h=4.03 if self.missing(wall,x) else self.h-.23
                    b(x,.23,h/2+.2,.438,.332,h-.34,"5b554b",COPPER)
                    b(x,.42,h/2+.27,.09,.047,h-1.21,"e6bd7e",W)
            if self.title in ("MOTEL","MOTEL 13","PALACE ROOMS","FERRY INN","DOWNTOWN"):
                self.hotel_screen(width)
            if self.title=="ST. JUDES":
                self.steeple(width)
            if self.title in ["CITY POLICE","PRECINCT 9"]:
                self.precinct(width)
        if wall==3 and not self.missing(wall,0):
            x=right*(edge-2.331)
            if not self.missing(wall,x) and self.h>8:
                rung(x,.445,2.49,.59,self.h-2.44)
                cable((x,.269,3.62),(-x,.195,4.123),.41,.03,8)

    def store(self,w,txt,colour):
        rng=self.rand
        # Numerous original shop names would otherwise look alike at this
        # angle. Types inherit their own trims and silhouettes.
        front=1 if self.kind=="municipal" else 0
        art=self.kind=="artdeco"
        grille=self.kind=="loft"
        if front:
            b(0,.224,4.019,w-.54,.84,.138,"bfaf96",C)
        elif art:
            b(0,.255,3.985,w-.61,.572,.077,colour,W)
            for q in [-1,1]:
                for j in range(3):
                    length=1.71-j*.265
                    facet((w*.5-1.76)*q,.497,3.34+j*.178,length,.07,colour,G)
        elif grille:
            for q in [-1,1]:
                b((w*.5-.641)*q,.327,3.506,.257,.39,.92,"75503d",COPPER)
                facet((w*.5-.659)*q,.533,3.58,.182,.21,"dfbc65",W)
        # Number plate, transom and evacuation notice.
        n=max(3,int(w/2))
        dx=(n//2-(n-1)/2)*(w-1.3)/n
        pane=(w-1.3)/n-.107
        for j in [-1,1]:
            b(dx+j*pane*.48,.182,1.61,.051,.063,2.68,"69645b",M)
            facet(dx+j*.51,.197,2.41,.16,.286,"81624b")
        b(dx,.176,2.568,pane,.089,.079,"746755",M)
        facet(dx,.221,2.758,.61,.25,"212428")
        s.text(str(self.street_no),dx,.225,2.76,.389,.163,"ccbd93",W)
        if self.severity>=1:
            for j in [-1,1]:
                tilt=j*.415
                b(dx,.241+j*.015,1.571,pane+.17,.032,.117,"d9ae53",roll=tilt)
                for k in [-3,-2,-1,0,1,2,3]:
                    u=k*pane*.133
                    facet(dx+u*cos(tilt),.267+j*.016,1.571-u*sin(tilt),.075,.112,"332e29",P,tilt+.36)
        if self.severity>1:
            # Battered store end: broken glass with boards, hanging wiring.
            x=self.sign*(w*.5-pane*.6-.65)
            facet(x,.243,1.615,pane*.93,2.323,"10171b")
            for j in range(7):
                u=x-pane*.463+j*pane*.132
                s.poly([(u,.261,2.762),(u+pane*.132,.261,2.762),
                        (u+.08,.261,2.762-rng.uniform(.12,.768))],rng.choice(["353e47","466064","828c90"]),L)
            for j in range(8):
                u=x+pane*rng.uniform(-.35,.35)
                s.poly([(u,.271,.46),(u+.096,.271,.46),(u+.036,.271,rng.uniform(.51,1.09))],"44545b",L)
            b(x,.333,1.298,pane+.14,.081,.167,"876647",P,roll=.43*self.sign)
            b(x,.422,1.75,pane+.34,.084,.237,"61452b",P,roll=-.73*self.sign)
            cable((x-self.sign*pane*.43,.5,3.085),(x-self.sign*pane*.78,.633,2.17),.69,.024,8)
        if self.kind=="artdeco" and rng.random()<.78:
            # Repeating diner skirting.
            n=int(w/.49)
            for j in range(n):
                x=(j-(n-1)*.5)*.433
                if abs(x-dx)<pane*.52:continue
                facet(x,.241,.511,.431,.194,"bbab8a" if j%2==0 else "493735")
                facet(x,.241,.31,.431,.197,"493735" if j%2==0 else "bbab8a")
        if self.title in ("MERCY WARD","PHARMACY","RX 24"):
            x=-self.sign*(w*.5-1.44)
            b(x,.288,2.087,1.761,.124,1.465,"183336",M)
            b(x,.361,2.087,1.189,.064,.329,"6ac28e",G)
            b(x,.363,2.087,.324,.066,1.179,"6ac28e",G)


    def hotel_screen(self,w):
        k=-self.sign
        x=-(w*.5-1.298)
        h=min(self.h,10.68)
        # Projecting neon on both faces of its weathered steel bracket.
        for z in [5.126,h-.346]:
            girder((x,.066,z),(x,1.491,z),.106)
        b(x,1.31,(h+4.663)*.5,.349,1.836,h-4.526,"724345",COPPER)
        word="ROOMS" if self.h>=9 else "INN"
        for side in (-1,1):
            with s.frame(x+side*.19,1.31,0,side*pi/2):
                facet(0,.018,(h+4.68)*.5,1.652,h-4.737,"151e21")
                label_h=(h-4.88)/len(word)
                for j,letter in enumerate(word):
                    s.text(letter,0,.051,h-.32-label_h*(j+.5),.57,label_h*.79,
                           "e86d57" if j!=2 or self.severity==0 else "492629",G if j!=2 else P)
                for k in [-1,1]:
                    facet(k*.708,.036,(h+4.68)*.5,.052,h-5.05,"efba66",W)
        cable((x,.21,5.48),(x,1.881,5.14),.58)

    def precinct(self,w):
        x=-self.sign*(w*.5-4.689)
        b(x,.325,1.638,5.12,.221,3.07,"a4a9aa","Shutter")
        for dx in [-2.64,2.64]:
            b(x+dx,.421,1.63,.257,.26,3.288,"685d52",COPPER)
            for j in range(7):facet(x+dx,.564,.319+j*.242,.266,.131,"d5ac41",P,-.52)
        b(x,.483,.716,5,.106,.29,tar,M)
        for j in range(-8,9):facet(x+j*.282,.542,.716,.141,.277,"c6953f",P,-.51)
        b(x,.469,1.87,2.616,.079,.824,"172630",M)
        s.text("SEALED",x,.517,1.87,1.99,.445,"bf9761",P)
        for dx in [-1.71,1.71]:
            b(x+dx,.552,2.84,.373,.29,.186,"f97555",W)

    def steeple(self,w):
        # A deconsecrated parish with a broken clockwork rose window.
        x=-w*.217
        h=self.h
        b(x,.402,8.891,6.364,1.059,9.432,"c2a28b",BRICK)
        s.tube((x,.94,8.671),(x,1.12,8.671),2.503,"232930",M,30)
        for j in range(12):
            a=j*pi/6
            u=x+cos(a)*1.328
            v=8.671+sin(a)*1.328
            s.tube((u,1.13,v),(u,1.17,v),.335,("e4b475" if j%2 else "6c8990") if j not in (4,5,8) else tar,
                   W if j not in (4,5,8) else M,12)
            b(x+cos(a)*2.362,1.227,8.671+sin(a)*2.362,1.294,.308,.358,
              "b4916f",C,roll=pi/2-a)
            b(x+cos(a+.252)*1.151,1.209,8.671+sin(a+.252)*1.151,2.316,.138,.115,
              "a38869",C,roll=-a-.252)
        s.tube((x,1.17,8.671),(x,1.294,8.671),.472,"ddbb85",W,14)
        for j in [-1,1]:
            b(x+j*3.018,.7,8.664,.629,1.324,9.152,"b4a68f",STONE)
            b(x+j*1.636,.433,12.279,4.346,1.965,.466,"b8b9aa",C,roll=j*.62)
        b(x,1.419,12.221,.211,.239,2.73,"7b7156",M)
        b(x,1.419,12.75,1.499,.232,.213,"7b7156",M)
        b(x,-2.05,h+1.94,4.47,5.12,4.247,"74594e",BRICK)
        for j in [-1,0,1]:
            b(x+j*1.076,.568,h+1.74,.8,.138,2.99,tar,M)
            for n in range(6):b(x+j*1.076,.72,h+.537+n*.44,.904,.25,.073,"6b6660",M,lean=-.38)
        s.cyl(x,-2.05,h+6.83,3.779,5.884,"454349",COPPER,4,.12)

def damaged_escape(dx,y,levels,battered):
    """Additional stringers and brackets for the steel fire escape."""
    with s.frame(dx,y):
        for j in range(min(levels,3)):
            h=4.43+j*3.04
            for q in [-1,1]:
                b(2*q,.653,h+.461,.095,.096,.877,"826446",COPPER)
                for end in range(4):
                    b(q*2.041,.279+end*.279,h+.488,.041,.041,.962,STEEL,M)
                b(q*2.047,.156,h+.79,.124,.167,1.89,STEEL,M)
                if j:
                    girder((-1.65,.784+q*.332,h-.156),(1.673,.784+q*.332,h-3.09),.073,"755949")
            if j==0 and battered:
                strand([(-2.066,1.33,h+1),(-2.094,1.426,h+.149),(-2.331,1.586,h-.394),
                        (-2.261,1.785,h-1.343)],.032,STEEL)
                cable((-1.93,1.33,h+.18),(.679,1.31,h+.16),.673,.026,9)


def caution(x,y,z,width,yaw=0,slant=0):
    """Paired contrasting strips on damaged panes; they never cross an open door."""
    with s.frame(x,y,z,yaw):
        b(0,0,0,width,.034,.126,"dcb64f",roll=slant)
        n=max(2,int(width/.319))
        for j in range(n):
            u=(j-(n-1)/2)*width/n
            facet(u*cos(slant),.021,-u*sin(slant),.14,.117,"40362a",P,slant+.31)

def vent(x,y,z):
    b(x,y,z,1.772,.311,.807,"8b867e",COPPER)
    for j in range(7):
        facet(x,y+.165,z-.319+.105*j,1.57,.061,tar)

def frame_light(x,y,z,colour):
    b(x,y,z,.426,.189,.631,tar,M)
    b(x,y+.081,z,.329,.099,.377,colour,W)
    b(x,y+.211,z+.257,.448,.389,.104,"594c43",COPPER,lean=-.313)

def film_poster(x,y,z,idx):
    b(x,y,z,1.67,.22,2.575,"3d292b",M)
    facet(x,y+.12,z,1.51,2.364,"daba90")
    col=["945747","572133","226b77","812e23"][idx]
    accent=["d6b885","f7ae6f","d7a952","a7adc0"][idx]
    with s.frame(x,y+.126,z):
        facet(0,0,0,1.391,2.231,col)
        s.tube((.08,.01,.264),(.08,.019,.264),.486,accent,W,15)
        # Original cut-paper illustrations, without using any film art.
        if idx%2:
            for j in range(7):
                h=.306+.958*(.5+.5*sin(j*3.31))
                facet(-.547+j*.183,.026,-.54+h/2,.199,h,"24252d")
            for j in [-1,1]:
                diagonal(-.53,.055,.53,1.076,.319*j,"563736")
        else:
            for k in range(3):
                u=(k-1)*.379
                s.poly([(u-.308,.032,-.55),(u+.141,.032,.339+.16*k),
                        (u+.308,.032,-.55)],"21313f" if k%2 else "25252d")
        s.text(["TIDE","VOLT","GLASS","VOID"][idx],0,.047,-.794,1.063,.284,"d4c39a",W)

def notice_frame(x,y,z,w,rng):
    b(x,y,z,w,.136,1.384,"3b4044",M)
    facet(x,y+.084,z,w-.129,1.24,"765744")
    for j in range(8):
        u=x+w*(j-3.5)*.111+rng.uniform(-.09,.09)
        v=z+rng.uniform(-.317,.383)
        facet(u,y+.1+j*.003,v,.351,.427,rng.choice(["d7c9aa","adae9c","bf8e5c","8a9a93"]),P,rng.uniform(-.18,.18))
        facet(u,y+.121+j*.003,v+.133,.207,.057,"724741")
    b(x,y+.12,z+.758,w+.17,.32,.128,STEEL,M)

def evacuation_marks(i,c,rng):
    """Keep the four passageways completely free of physical obstacles."""
    for k in [-1,1]:
        with s.frame(0,0,0,0 if k>0 else pi):
            for a in [-1,1]:
                dx=a*2.377
                # Recessed double-leaf jamb and guide rail.
                b(dx,8.356,2.043,.316,.22,3.931,"504a46",M)
                b(dx,8.476,1.093,.373,.178,.127,"c29555",M)
                b(dx,8.38,2.971,.377,.231,.086,c,W)
            b(0,8.314,3.664,4.381,.22,.18,"584e45",M)
            s.quad(0,8.688,.088,4.233,.659,"758286",M)
            for j in range(5):
                s.quad(0,8.459+j*.111,.093,4.196,.036,"26292d",M)
            # An unobtrusive weatherstrip and a floor arrow lead out of the nave.
            for j in [-1,1]:
                s.quad(j*.281,6.612,.103,.653,.088,"d4b372","Stripe",yaw=j*.568)
            if k==-1:
                # Mark the back door with an illuminated exit sign on its inner face.
                b(0,8.343,3.207,1.752,.169,.55,tar,M)
                s.text("EXIT",0,8.249,3.207,1.311,.319,"6bbb9d",W,pi)
            for a in [-1,1]:
                vent((10.416 if k<0 and i in [2,4] else (5.374 if i in (0,1,4) else 8.434))*a,8.178,3.335)
                if k<0 or i in (0,4):
                    apron(8.716*a,9.084,.073,3.112,1.102,rng,24)
    for a in [-1,1]:
        with s.frame(0,0,0,pi*.5*a):
            # Exterior side doors, marked egress and battered shuttered walls.
            b(0,11.839,3.936,5.732,.706,.49,"4b4c49",M)
            s.text(["ER","HALL","RAIL","MARKET","SHOW","06"][i],0,12.214,3.937,2.36,.34,c,W)
            for j in [-1,1]:
                b(j*1.84,12.169,1.53,.282,.24,2.941,"626263",COPPER)
                frame_light(j*2.709,12.131,2.689,c)
                pipe(j*7.61,12.104,.206,-j*.826,3.762,"604f42",.087)
                ragged_wall(j*6.291,12.044,1.524,2.194,2.175,"bd9a78",BRICK,rng)
                crazing(j*6.991,12.068,3.882,2.418,rng)
                apron(j*6.928,12.087,.069,3.213,1.059,rng,24)
                with s.frame(j*5.5,11.505,0,pi):
                    if i==4:
                        film_poster(0,.003,2.25,j+1)
                    elif j>0:notice_frame(0,.012,2.258,3.703,rng)
                    else:
                        b(0,.212,1.622,3.529,.398,2.991,"667075","Shutter")
                        b(0,.456,1.683,3.582,.084,.238,"2c3439",M)
                        caution(0,.522,1.682,3.482)
            s.quad(0,11.74,.088,.687,3.551,"786a55",M,pi/2)
            for q in [-1,1]:
                s.quad(q*1.582,10.24,.09,.073,2.423,"c7af79","Stripe",pi*.5)
    # Chips and broken glass from the collapsed corner of the concourse.
    side=(-1 if i in (0,1,4) else 1)
    apron(side*10.287,9.082,.088,2.747,2.039,rng,36)
    for j in range(3):
        slab(side*(9.919+j*.61),9.418,.232,.537,.492,.347,"b2a99a",STONE,rng,
             rng.uniform(0,pi),rng.uniform(-.389,.377))
    for k in [-1,1]:
        # Cracked transoms either side of the public doors.
        x=k*3.97
        if i not in [0,4]:
            facet(x,9.081,2.341,1.96,1.748,"17232a",L)
            for j in range(5):
                u=x-.979+j*.39
                s.poly([(u,9.095,3.156),(u+.39,9.095,3.156),
                        (u+rng.uniform(.085,.296),9.095,rng.uniform(2.434,3.052))],"466068",L)
            if k==side:caution(x,9.155,2.081,2.032,slant=.31)
        if i!=1:cable((k*2.33,9.162,3.65),(k*10.654,9.119,3.631),.49,.022,11)
    crazing(side*10.84,9.13,3.815,1.754,rng)

def terminal(i,c):
    if i==0:
        # The medical portico sign is at the forward edge of its canopy.
        b(0,13.589,4.06,21.158,.424,1.113,"203d43",M)
        b(0,13.844,4.589,21.296,.091,.117,"bcc1bc",M)
        b(0,13.847,3.592,21.229,.086,.085,c,W)
        s.text("MERCY      EMERGENCY",0,13.826,4.097,14.649,.689,c,G)
        for a in [-1,1]:
            b(a*9.339,13.844,4.104,1.09,.092,.245,"ff695e",G)
            b(a*9.339,13.85,4.104,.279,.091,.81,"ff695e",G)
    elif i==1:
        # Raised cornice, a projecting stone clock and front-lit brass letters.
        b(0,12.141,5.879,24.826,.244,.828,"715f49",M)
        b(0,12.236,6.313,25.386,.512,.149,"af9f81",STONE)
        b(0,12.236,5.436,25.332,.494,.191,"b7ac93",STONE)
        s.text("C I V I C     H A L L",0,12.312,5.931,10.262,.568,c,G)
        for a in [-1,1]:
            for j in range(6):
                b((6.034+j*1.136)*a,12.269,5.879,.679,.181,.491,"ad9b7e",C)
            for k in range(19):
                x=k*.634
                b(x*a,12.176,10.026-.333*x,.311,.317,.327,"a18d72",C)
        sx,sy=0,12.687
        z=9.168
        s.tube((sx,11.674,z),(sx,sy,z),1.868,"a79268",C,36)
        s.tube((sx,sy,z),(sx,sy+.079,z),1.652,"262825",M,36)
        s.tube((sx,sy+.073,z),(sx,sy+.102,z),1.427,"d8b169",W,36)
        for j in range(12):
            a=j*pi/6
            b(sin(a)*1.236,sy+.137,z+cos(a)*1.236,.083,.061,.246,"3a332a",M,roll=a)
        for a,r in [(-1.152,.812),(.383,1.074)]:
            b(sin(a)*r*.5,sy+.187,z+cos(a)*r*.5,.119,.058,r,"282720",M,roll=a)
        s.tube((0,sy+.152,z),(0,sy+.236,z),.159,"4c3f29",M,10)
    elif i==2:
        b(0,9.686,4.786,19.693,1.359,1.502,"142635",M)
        b(0,10.418,5.507,19.703,.191,.098,c,W)
        s.text("E A S T    T E R M I N A L",0,10.407,4.816,13.5,.884,c,G)
        for k in [-1,1]:
            for j in range(3):
                b(k*8.49,10.412,4.571+j*.211,1.822-j*.262,.086,.092,c,G)
    elif i==3:
        b(0,9.741,5.017,18.4,.788,1.516,"572e24",M)
        b(0,10.24,5.668,18.66,.241,.181,"c59457",M)
        s.text("NIGHT   MARKET",0,10.204,5.022,12.442,.766,"f8b455",W)
    elif i==4:
        # Project the theatre name to the front of the movie marquee.
        b(0,12.104,4.987,14.021,.741,1.553,"301e28",M)
        b(0,12.493,4.33,13.974,.165,.053,"f9cf95",W)
        b(0,12.477,5.711,13.881,.147,.061,c,G)
        s.text("O R P H E U M",0,12.527,5.08,11.271,.923,c,G)
        for j in [0,1,2]:
            v=5.794+.173*j
            b(0,12.1,v,12.321-1.703*j,.679,.164,"614039",M)
            b(0,12.468,v,12.321-1.728*j,.084,.043,"f4b36b",W)
    else:
        b(0,9.468,4.383,13.838,.57,1.26,"263036",M)
        b(0,9.805,4.985,13.969,.177,.145,"969384",M)
        s.text("P I E R     0 6",0,9.791,4.371,8.499,.839,c,G)
        for k in [-1,1]:
            caution(5.589*k,9.804,4.336,1.608)


def details(i,c):
    rng=Random(6178+i*1319)
    evacuation_marks(i,c,rng)
    if i==0:
        for k in [-1,1]:
            # Stripes and wheelchair-clear curb form the ambulance approach.
            for j in range(8):
                b(k*10.,13.07,.291+j*.244,.384,.411,.122,"873632" if j%2==0 else "c2b594",M)
            for j in [-2,-1,0,1,2]:
                s.quad(6.064*k+j*.832,12.214,.08,.361,2.592,"bc9e61","Stripe",.309)
        # The hung curtain stays within the bounds of the occupied beds.
        for j in [-1,1]:
            y=4.247*j
            x=8.98
            b(x,y,1.19,.055,.055,2.234,"969c97",M)
            b(x,y+.468,2.283,.074,1.515,.066,"7b7e78",M)
            for q in range(9):
                b(x+.034*(q%2),y-.104+q*.157,1.611,.055,.184,1.283,
                  "4b736e" if q%2 else "71918a",yaw=.42*(-1)**q)
                b(x+.034*(q%2),y-.104+q*.157,1.286,.073,.184,.091,
                  "bbbaae",yaw=.42*(-1)**q)
            b(7.03,y-1.217,1.415,.367,.352,.338,"365356",M)
            facet(7.03,y-1.03,1.431,.246,.194,"85c09d",W)
        b(0,9.16,3.366,3.841,.31,.621,"30373d",M)
        s.text("A M B U L A N C E",0,9.326,3.387,3.097,.334,c,W)
        for j in range(17):
            s.quad(rng.uniform(-3.49,-1.773),rng.uniform(1.057,3.947),.111+j*.0012,
                   rng.uniform(.143,.225),.284,rng.choice(["c2b3a1","c4c3ab","667976"]),P,rng.uniform(0,pi))
    elif i==1:
        for x in [-11,-7,-3,3,7,11]:
            for z,r,h in [(.91,.493,.118),(1.021,.468,.066),(4.612,.439,.106),(4.737,.481,.142),(4.873,.523,.113)]:
                s.cyl(x,10.54,z,r,h,"c7b69b",C,12)
            for j in range(8):
                a=tau*j/8
                s.tube((x+.445*cos(a),10.54+.445*sin(a),1.081),
                       (x+.355*cos(a),10.54+.355*sin(a),4.611),.029,"868174",C,5)
        for k in [-1,1]:
            # Security booth lamps and filing bays in the former records hall.
            for j in [-1,1]:
                v=3.13*j
                x=6.56*k
                b(x,v+.086,1.515,.361,.247,.411,"44494a",M)
                b(x,v+.148,1.892,.621,.391,.108,"52695e",M)
                b(x,v+.165,1.831,.476,.327,.054,"d9b974",W)
                for a in range(5):
                    b(x+.58*k+.018*a,v-.12,1.303+.047*a,.52,.29,.037,
                      "9f765d" if a%2 else "7f6f59",yaw=rng.uniform(-.27,.27))
            b(k*8.113,-8.202,1.564,3.78,.481,2.947,"594334",M)
            for j in range(7):
                for a in [-1,0,1]:
                    x=k*8.113+a*1.18
                    facet(x,-7.943,.361+.39*j,1.091,.336,"7b654f",M)
                    facet(x,-7.929,.38+.39*j,.302,.09,"b7a67c",M)
        s.band(0,0,.114,2.066,.143,"ad9568",M,32)
        s.band(0,0,.117,1.71,.059,"c4b195",M,32)
        for j in range(8):
            with s.frame(0,0,0,j*pi*.25):
                s.poly([(-.172,.428,.121),(0,.121,.121),(.172,.428,.121),(0,1.5,.121)],"b2976c",M)
    elif i==2:
        for a in [-1,1]:
            x=a*8.502
            b(x,9.286,2.194,3.277,.32,1.987,"13222e",M)
            for j in range(6):
                v=2.874-j*.245
                facet(x+.674,9.466,v,.591,.094,"bc6937" if j%3 else "dfa744",W)
                facet(x-.747,9.464,v,rng.uniform(.51,1.1),.068,"afab86",W)
            b(a*7.588,4.242,2.611,2.542,.204,.653,tar,M)
            s.text("FARES",a*7.588,4.351,2.64,1.967,.334,c,W)
    elif i==3:
        # Paper lanterns below the fascia leave its text clear from street level.
        for a in [-1,1]:
            # Sliding market shutters and woven pull-down awnings.
            for j in [-1,1]:
                for k in [-1,1]:
                    x=6.63*a+2.36*k
                    b(x,4.24*j,1.133,.082,.089,2.139,"a97e54",P)
                b(a*6.633,4.24*j,2.168,4.816,.161,.276,"815b3c",M)
                for k in range(4):
                    facet(a*6.633-.996+k*.645,4.333*j,2.23,.563,.273,"c19967")
    elif i==4:
        # Hand-painted one-sheets, faded queue guides and tattered tickets.
        for k in [-1,1]:
            for j in [0,1]:
                film_poster(k*(4.017+j*2.51),9.186,2.114,j+(2 if k>0 else 0))
            for j in range(8):
                x=k*(2.816+j*.203)
                b(x,-8.038,1.874,.215,.238 if j%2 else .394,3.147,
                  "692836" if j%2 else "582032",P)
            b(k*5.831,4.484,1.378,.73,.346,.17,"c06547",M)
            for j in range(6):
                s.quad(k*5.831+rng.uniform(-.25,.25),4.501,1.481+j*.0017,.068,.177,
                       "dfb784",P,rng.uniform(0,pi))
            for j in range(26):
                x=k*rng.uniform(1.564,3.728)
                v=rng.uniform(9.759,18.067)
                s.quad(x,v,.113+j*.0004,rng.uniform(.052,.192),rng.uniform(.073,.237),
                       rng.choice(["bba373","bf704b","d5bf94","af5344","b2a488"]),P,rng.uniform(0,pi))
            # A pair of slit trim strips makes the carpet edges look worn.
            s.quad(k*2.909,15.979,.09,.064,11.976,"a07f59","Stripe")
    else:
        # Corrugated loading hall, loading hooks and industrial pipe gallery.
        for k in [-1,1]:
            b(8.384*k,9.118,2.339,5.932,.433,4.231,"9f8d74","Shutter")
            b(8.384*k,9.414,.603,5.913,.138,.392,"302f2b",M)
            for j in range(13):
                facet(8.384*k-2.573+j*.426,9.51,.587,.207,.388,"c98c3c",P,-.33)
            for j in range(3):
                b((11.522-.248*j)*k,0,3.113+.284*j,.192,17.322,.183,"90664b",COPPER)
            b(k*3.386,9.379,2.523,1.657,.461,1.428,"373c3b",M)
            s.text("06",k*3.386,9.638,2.523,1.057,.869,"cbaf73",W)
        cable((-11.7,9.537,4.314),(-7.34,9.598,4.32),.763)
        cable((7.552,9.411,4.539),(11.462,9.587,4.39),.65)

def wharf_roof():
    """Roof trusses, the torn sheets on the east side and the broken skylights."""
    for k in [-1,1]:
        for n in range(-8,9):
            if k>0 and n in (-5,-4,-3,0,1):continue
            b(k*6,n*1.071,6,12.7,1.068,.27,"818686",COPPER,roll=.232*k)
            b(k*6,n*1.071+.522,6.137,12.781,.089,.059,"8c8e88",M,roll=.232*k)
        for j in [-6.78,-3.52,0.,3.38,6.71]:
            b(k*6,j,5.791,12.7,.225,.157,"745c4e",COPPER,roll=.232*k)
        for n in [-5,-4,0]:
            if k>0:
                b(3.227,n*1.071,6.39,6.874,1.049,.218,"847f73",COPPER,lean=.14,roll=.286)
    b(0,0,7.531,.517,18.448,.18,"797467",M)


def crown_details(i,c):
    # All of these meshes can be cut away together as the actor enters.
    if i==0:
        for k in [-1,1]:
            b(k*8.472,5.652,6.691,.631,6.517,4.464,"637478",STONE)
            b(k*8.459,8.986,6.918,.18,.21,3.534,"579592",M)
            b(k*8.459,9.115,6.918,.094,.091,3.264,c,W)
            for j in range(4):
                u=k*(1.86+j*1.86)
                b(u,8.605,6.641,.107,.169,1.772,"4c5353",M)
            b(k*9.011,8.769,8.567,5.142,.383,.59,"87978f",M)
            for j in range(5):
                facet(k*(7.36+j*.759),8.971,8.575,.396,.244,dark)
            for j in [1.034,2.293,3.993,6.655]:
                b(k*j,11.123,3.508,.107,4.277,.079,"577479",M)
        b(0,8.617,8.247,23.664,.73,.192,"9eadab",M)
    elif i==2:
        # Open trussed clerestory behind the station sign. Some glass is gone.
        for j in range(-9,9):
            x=j+.027
            ht=min(8.331,sqrt(max(.1,97.-x*x))-.29)
            if ht<1.:continue
            if j not in (-8,2,3,4,7):
                facet(x+.435,8.553,4.547+ht*.5,.95,ht,"243845",L)
            if j not in (3,4):
                b(x,8.674,4.547+ht*.5,.067,.107,ht,"7f898f",M)
            if j in (2,3,4,7):
                s.poly([(x,8.674,4.671+ht),(x+.411,8.674,4.671+ht),
                        (x+.221,8.674,ht+3.671)],"405362",L)
        for j in range(1,6):
            v=4.51+1.441*j
            b(0,8.769,v,2*sqrt(98-(v-4.66)**2),.17,.099,"667783",M)
        for a in [-1,1]:
            girder((a*8.259,9.05,5.421),(a*.35,9.05,11.75),.207,"948778")
        cable((-8.871,9.612,11.445),(9.479,10.174,9.744),3.257,.042,18)
    elif i==3:
        for a in [-1,1]:
            cable((8.029*a,9.505,4.032),(1.587*a,9.566,4.032),.782,.027,10)
            for j in range(5):
                x=a*(3.51+1.48*j)
                z=3.641+.024*(j-1)**2
                s.tube((x,9.452,4.459),(x,10.535,z+.378),.021,tar,M,5)
                s.hull([(x,10.535,z-.304,.157,.159),(x,10.535,z-.171,.267,.284),
                        (x,10.535,z+.182,.274,.286),(x,10.535,z+.327,.163,.164)],
                       "ef6638" if j%2 else "ffc379",W,10)
                for q in [-1,1]:s.cyl(x,10.535,z+q*.315,.142,.103,STEEL,M,8)
    elif i==4:
        for k in [-1,1]:
            for j in range(3):
                b(k*(8.217-j*.16),9.454,5.57-j*.592,.108,.456,8.419-j*1.063,
                  "b4875a",M)
        cable((-10.741,9.778,10.181),(-7.191,11.673,5.673),1.93,.03,10)
        # One slack reel cable and a snapped rail leave the approach open.
        cable((10.971,9.809,6.321),(7.061,11.931,5.559),1.27,.025,10)
        for x in [-.52,.52]:
            b(x,12.186,6.91,.124,.354,1.593,"987744",M)
        for j in range(-2,3):
            u=2.652-abs(j)*.657
            b(.316*j,12.083,6.073+u*.5,.252,.38,u,"572e34",M)
            b(.316*j,12.297,6.164+u*.5,.112,.086,u,"ef9259",W)
    elif i==5:
        for k in [-1,1]:
            # End-truss fixed to the lintel, never spanning a door at ground level.
            for j in range(6):
                u=1.+j*1.852
                top=7.333-u*.236
                girder((u*k,9.127,4.677),((u-1.07)*k,9.127,top),.102)
                girder((u*k,9.127,4.677),((u+1.01)*k,9.127,top-.27),.1)

def trail(x,y,z,steps,turn,rng):
    """Fading muddy shoe treads; every mark follows a single escape path."""
    with s.frame(x,y,z,turn):
        for j in range(steps):
            k=1 if j%2 else -1
            c=rng.choice(["541f1c","351922","47211a","4d2623"]) if j<steps*.64 else "43352d"
            with s.frame(k*.132+rng.uniform(-.04,.05),j*.591,.001*j,k*.139+rng.uniform(-.164,.02)):
                s.quad(0,-.087,.004,.11,.079,c,"Blood")
                for q in [-1,0,1]:
                    s.quad(0,.063+q*.047,.005,.122-q*.005,.036,c,"Blood")
                if j<3:
                    for _ in range(3):
                        s.quad(rng.uniform(-.26,.26),rng.uniform(-.21,.31),.008,.038,.029,c,"Blood",rng.uniform(0,pi))

def paper_spill(x,y,z,count,rng,d=1.9):
    for j in range(count):
        c=rng.choice(["ced0c8","817b6e","958365","bbb196","dad0b5","938c79"])
        dx,dy=x+rng.uniform(-d,d),y+rng.uniform(-d,d)*.85
        with s.frame(dx,dy,z+j*.00033,rng.uniform(0,pi)):
            s.quad(0,0,0,.229,.317,c)
            if j%3==1:
                s.quad(-.021,-.042,.002,.133,.033,"46433f")
                s.quad(-.01,.031,.002,.162,.069,"766b5c")

def room_floor(i,c):
    rng=Random(44196+367*i)
    if i==0:
        # Pale resilient tiles, some broken and missing. Keep a dark perimeter.
        for j in range(-11,12):
            for k in range(-8,9):
                if rng.random()<.041:continue
                col=("b4c4be" if (j+k)%2 else "a7b4ae") if abs(j)<=2 else ("88968d" if (j+k)%2 else "979e8f")
                s.quad(j,k,.078,.978,.978,col,STONE)
        s.quad(-2.28,0,.084,.106,16.72,"458e75","Stripe")
        s.quad(2.27,0,.084,.106,16.72,"458e75","Stripe")
        trail(6.571,-3.248,.112,12,-1.228,rng)
        paper_spill(-6.66,-4.028,.122,23,rng)
        for a in [-1,1]:
            # IV rack, oxygen caddy and portable cardiac monitor on a wheeled cart.
            y=4.247*a-1.217
            x=7.03
            b(x,y,.242,.664,.562,.073,"636866",M)
            b(x,y,.873,.574,.458,.718,"c2b6a4",M)
            b(x,y,.441,.556,.42,.468,"666c75",M)
            b(x,y,1.224,.64,.591,.083,"959889",M)
            for p in [-1,1]:
                for q in [-1,1]:
                    s.tube((x+.249*p,y+.187*q,.179),(x+.317*p,y+.187*q,.179),.084,tar,P,7)
            s.cyl(x-.219,y-.122,1.68,.022,1.806,trim,M,7)
            b(x-.093,y-.122,2.464,.285,.064,.04,trim,M)
            b(x+.041,y-.122,2.187,.162,.089,.344,"bcc4b5",L)
            cable((x+.041,y-.122,2.013),(x+.568,y+.652,1.127),.214,.012,6,"5c463d")
            for j in range(4):
                facet(x,y+.247,.641+j*.141,.411,.033,"686f6c",M)
        for j in [4.68,7.56]:
            for v in [-4.431,4.436]:
                s.quad(j,v,.081,1.863,3.483,"677567","Grime")
    elif i==1:
        # Diagonal stone banding, inlaid service bays and files torn from cabinets.
        for a in [-1,1]:
            s.quad(a*2.45,0,.085,.092,16.514,"b39f72",M)
            s.quad(0,a*7.212,.084,22.543,.129,"837457",M)
            for k in range(12):
                s.quad(a*2.437,k*1.064-6,.091,.159,.173,"ceb581",M,.759)
            for k in [-1,1]:
                x=a*7
                y=k*3.13
                s.quad(x,y,.097,6.681,2.278,"554235",STONE)
                s.quad(x,y+1.007,.106,6.489,.058,"b39e67",M)
                s.quad(x,y-1.003,.107,6.489,.058,"b39e67",M)
            paper_spill(a*7.838,-6.674,.099,23,rng,1.373)
        trail(-8.24,-6.827,.112,9,1.537,rng)
    elif i==2:
        # Tactile strips mark the station platforms and ticket kiosks.
        for a in [-1,1]:
            for q in range(32):
                s.quad(a*2.482,.491*q-7.61,.09,.306,.456,"dab14c","Stripe")
            s.quad(6.999*a,-4.184,.088,7.964,4.14,"a6a29a","Grime")
            s.quad(6.999*a,4.374,.09,5.338,2.118,"989990",STONE)
            for j in range(3):
                s.quad(a*6.876,-5.66+.313*j,.104,7.762,.046,"ae8642",P)
            paper_spill(a*7.52,-1.517,.117,12,rng,1.283)
        trail(7.116,1.88,.124,9,-1.696,rng)
        for a in [-1,1]:
            # Inset metro line diagrams behind the passenger seats.
            x=7*a
            for j in range(5):
                u=x-1.73+j*.836
                facet(u,-8.235,1.83,.854,.073,"748776" if j>2 else "bb783e",W)
                s.tube((u,-8.219,1.83),(u,-8.143,1.83),.098,"efdfac",W,8)
                facet(u,-8.212,1.56,.349,.061,"968a74",P)
    elif i==3:
        # Cracks in the market tiles and spilled produce beside the counters.
        for k in [-1,1]:
            for j in [-1,1]:
                x,y=6.6*k,4.32*j
                s.quad(x,y,.082,6.318,3.169,"8a744f",STONE)
                for q in range(5):
                    s.quad(x-2.853+q*1.429,y,.086,.036,3.063,"c4985b",P)
                for q in range(7):
                    dx=x+rng.uniform(-1.566,1.567)
                    dy=y-j*rng.uniform(1.039,1.834)
                    s.cyl(dx,dy,.173,.114,.154,rng.choice(["bc5839","bc943c","889141","778741"]),P,7,.079)
                for q in [-1,1]:
                    u=x+q*1.667
                    facet(u,y+.092,1.883,.733,.385,"212922")
                    s.text(rng.choice(["2.90","3.20","1.95","8.00"]),u,y+.107,1.883,.554,.217,"f9e0a7",P)
                    b(u,y,2.038,.119,.149,.166,"5e4a35",M)
            paper_spill(k*9.811,4.038,.109,13,rng,.972)
    elif i==4:
        # Faded carpet runner with aged brass trim and wayfinding stars.
        s.quad(0,0,.087,4.367,17.06,"8d2932","Grime")
        for j in [-1,1]:
            s.quad(j*2.106,0,.091,.047,16.81,"b58553",P)
            for k in [-1,1]:
                s.quad(6.889*j,4.432*k,.092,7.167,4.244,"683937","Grime")
                for d in [-1,1]:
                    s.quad(6.889*j,4.432*k+d*1.922,.098,7.064,.068,"b48d61",M)
            for r in range(8):
                x=j*1.852
                y=r*1.856-6.398
                for a in [-1,1]:
                    s.quad(x,y,.101,.071,.293,"cc9c58",P,a*.733)
            paper_spill(j*6.713,2.581,.128,12,rng,1.278)
        trail(-3.641,-.329,.132,11,.727,rng)
    else:
        # Painted loading zones, chalked serial numbers and mooring coils.
        for k in [-1,1]:
            for a in [-1,1]:
                x,y=k*6.023,a*4.172
                s.quad(x,y,.086,4.687,4.149,"827869",STONE)
                for j in [-1,1]:
                    s.quad(x+2.198*j,y,.089,.123,4.016,"d9a239","Stripe")
                    s.quad(x,y+1.996*j,.09,4.352,.1,"d9a239","Stripe")
                for j in range(10):
                    s.quad(x-1.933+j*.42,y-1.719,.094,.174,.387,"d4a24a","Stripe",.381)
                s.text(("A" if k<0 else "B")+("1" if a<0 else "2"),x+1.523,y+.794,.112,.794,.798,
                       "ddbc6c","Stripe",ground=True)
            for n in range(5):
                s.band(9.683*k,-5.68,.123+n*.025,.538-.069*n,.044,"8d6947",P,24)
            s.band(k*7.244,0,.086,1.102,.075,"918360","Stripe",24)
            b(k*8.668,-8.36,1.223,1.336,.373,1.931,"784535",COPPER)
            facet(k*8.668,-8.151,1.237,1.146,1.657,"592f2e",M)
            for j in range(12):
                angle=j*pi/6
                sx=8.668*k+.469*sin(angle)
                sz=1.242+.469*cos(angle)
                b(sx,-8.032,sz,.269,.113,.154,"d5784b" if j%3 else "dcc9ab",P,roll=angle)
        trail(8.419,-1.791,.117,7,-1.052,rng)

def repair_desk(w,glass):
    # Cable trays, the vented rear of a CRT and peeling veneer.
    b(0,.523,.398,w-.223,.032,.059,"262526",M)
    for j in [-1,1]:
        x=w*.346*j
        b(x,.164,1.56,.372,.091,.292,"6d726d",P)
        for q in range(4):
            facet(x,.216,1.481+q*.062,.272,.027,"1e2422")
        b(x,0,1.301,.547,.423,.068,"5e574c",M)
        cable((x,.17,1.441),(x+.239,.36,1.308),.035,.013,5)
        facet(x,.544,.84,.45,.189,"867762")
        facet(x,.555,.862,.247,.053,dark)
        if glass:
            b(x*.724,.414,2.056,.048,.052,1.741,"605049",M)
            for q in range(6):
                u=(q-2.5)*.21+x
                s.poly([(u,.414,2.862),(u+.21,.414,2.862),(u+.074,.414,2.65-.127*cos(q*.977))],
                       "729499" if q%2 else "566972",L)


def scuff(x,y,z,width,depth,rng,colour="463a34",coat="Grime"):
    # Feather the edge in the mesh rather than stamping a solid ellipse.
    with s.frame(x,y,z,rng.uniform(-.42,.42)):
        n=18
        rim=[]
        for j in range(n):
            a=j*tau/n
            h=rng.uniform(.58,1.1)
            rim.append((width*.5*cos(a)*h,depth*.5*sin(a)*h,.002))
        s.poly(rim,colour,coat)
        for j in range(8):
            u,v,h=rim[2*j]
            s.quad(u+rng.uniform(-.111,.111),v+rng.uniform(-.13,.13),
                   .005+j*.00031,rng.uniform(.026,.159),rng.uniform(.053,.19),colour,coat,rng.uniform(0,pi))

def plank(x,y,z,w,turn,c="745240"):
    b(x,y,z,w,.168,.071,c,P,yaw=turn,roll=.047)
    for q in [-1,1]:
        u=q*(w*.5-.097)
        s.quad(x+u*cos(turn),y-u*sin(turn),z+.039-u*.047,.033,.029,dark,M)

def fallen_seats(x,y,z,rng):
    with s.frame(x,y,z,.623):
        # A dry-rotted café tabletop, snapped feet and bent chairs.
        s.cyl(0,0,.049,.54,.069,"72533b",P,14)
        s.cyl(0,0,.117,.486,.107,"756149",M,8)
        b(-.246,.118,.153,1.493,.078,.101,"795340",yaw=-.273,roll=-.147)
        b(.364,-.348,.138,1.171,.078,.104,"644333",yaw=.521,roll=.187)
        for q in [-1,1]:
            with s.frame(1.287*q,.417*q,.018,1.792*q):
                b(0,0,.194,.474,.111,.389,"6d5846",P,lean=.23)
                for j in [-1,1]:
                    strand([(.226*j,-.38,.032),(.226*j,-.269,.283),(.226*j,0,.328),
                            (.226*j,.495,.145)],.026,"595150",M)
                    b(0,.411,.149+j*.028,.506,.173,.051,"916548")
    for j in range(5):
        plank(x+rng.uniform(-1.01,1.49),y+rng.uniform(.2,.664),
              z+.064+j*.011,rng.uniform(.31,.98),rng.uniform(0,pi))

def cables_down(x,y,z,sign,rng):
    # PVC-wrapped conductors kink at the broken conduit.
    for j in range(3):
        pts=[]
        for n in range(12):
            u,v=n*.38,rng.uniform(.036,.226)+j*.087
            pts.append((x+u*sign,y+v+.22*sin(.71*n)-.71*cos(.21*n),
                        z+.017+.025*rng.uniform(0,1)))
        strand(pts,.024,"352c22" if j==2 else "191b1b",M)

def wreckage(plan):
    rng=plan.rand
    d=plan.sign
    w=plan.w
    x=d*(w*.5-2.27)
    # A blast throws dust and broken trim past the clipped corner onto the walk.
    if plan.breached:
        scuff(x,2.328,.071,6.118,2.646,rng,"858481","Debris")
        scuff(x-.443*d,1.963,.076,3.289,2.181,rng,"745e4f","Rubble")
        for j in range(13):
            dx=x+d*rng.uniform(-2.979,1.017)
            dy=rng.uniform(1.27,3.319)
            dim=rng.uniform(.081,.491)
            slab(dx,dy,.113,dim,dim*.67,rng.uniform(.094,.213),rng.choice(GREYS),
                 "Debris",rng,rng.uniform(0,pi),rng.uniform(-.17,.16))
        for j in range(5):
            plank(x-d*rng.uniform(-.423,2.764),rng.uniform(1.31,2.324),
                  .177+j*.011,rng.uniform(.68,1.873),rng.uniform(-.76,.76))
        cables_down(x,2.224,.092,-d,rng)
        # One mangled steel sash with shards still hanging near the jamb.
        with s.frame(x-.471*d,1.659,.084,rng.uniform(-.52,.52)):
            for j in [-1,1]:
                b(.711*j,0,.113,.063,1.621,.089,STEEL,COPPER,lean=.076)
                b(0,.766*j,.128+.078*j,1.429,.063,.091,STEEL,COPPER)
                b(0,.267*j,.106+.063*j,1.433,.044,.066,STEEL,M)
            b(.026,.041,.16,.055,1.456,.067,STEEL,M,lean=.071)
            for j in range(7):
                u=rng.uniform(-.656,.447)
                s.poly([(u,.715,.209),(u+.228,.715,.209),(u+.139,rng.uniform(.307,.56),.171)],
                       "4f6564",L)
    elif plan.severity==2:
        scuff(x,1.926,.071,3.12,2.162,rng,"7f7568","Debris")
        for j in range(4):
            plank(x+rng.uniform(-.598,.89),rng.uniform(.762,2.269),.147+j*.024,
                  rng.uniform(.456,1.471),rng.uniform(-1.16,.922))
    if plan.title in ["RIVERS GRILL","DINER","RAVEN PUB","NIGHT BAR"]:
        fallen_seats(-x*.613,1.377,.062,rng)
        paper_spill(-x*.618,2.74,.099,19,rng,1.16)
    elif plan.title in ["CITY POLICE","PRECINCT 9","AUTO REPAIR"]:
        # Repeated non-blocking painted guides. Metal drain in front of the roller door.
        v=-plan.sign*(w*.5-4.683)
        for i in [-1,1]:
            s.quad(v+2.181*i,3.166,.078,.124,5.049,"c59d53","Stripe")
        s.quad(v,1.486,.077,3.751,.57,"413d35","Plate")
        for j in range(7):
            s.quad(v-1.767+j*.586,4.796,.083,.223,.789,"bb8747","Stripe",.373)
        paper_spill(-v*.29,1.89,.117,13,rng,1.332)
        trail(.357,.397,.118,7,.229,rng)
    elif plan.title in ["PRINT","MUSIC","TANNERY","PAWN 24","MOTEL 13"]:
        paper_spill(.827,2.477,.102,14,rng,1.814)
        paper_spill(-3.661,3.082,.103,11,rng,1.092)
    elif plan.title in ("EAST FREIGHT","CANNERY","TOOLS","MERCY WARD"):
        for i in [-1,1]:
            s.quad(4.284*i,2.772,.086,4.928,.34,"47453e","Plate")
            for j in range(4):
                s.quad(4.21*i,3.69+.279*j,.085,2.881,.113,"b89956","Stripe")
    # Snow fence / checkpoint poles snapped in a collision, flush with the pavement.
    if plan.severity>1 and plan.feature[0]==3:
        with s.frame(-x*.609,1.761,.068,-.283):
            for j in [-1,1]:
                b(1.077*j,0,.117,.135,1.176,.083,"977054",M)
            for k in range(6):
                b(0,-.409+k*.171,.207,2.403,.108,.059,"9e7952",P)
            b(0,0,.259,2.43,.173,.073,"63553f",yaw=-.298)

def plaza(i,c):
    rng=Random(140017+89*i)
    if i==0:
        # Mud from the two ambulance runs, the trail toward an empty stretcher.
        for k in [-1,1]:
            for dx in [-.873,.873]:
                x=11.64*k+dx
                with s.frame(x,17.344,.074,.184*k):
                    for j in range(18):
                        s.quad(0,-3.548+j*.398,.002,.18,.344,"312e2e","RubberMark")
            paper_spill(k*4.637,16.118,.087,22,rng)
            s.quad(k*4.384,19.828,.094,5.247,.314,"776d58","Plate")
            for j in range(4):
                s.quad(k*(2.826+1.21*j),19.181,.093,.391,.113,"caa766","Stripe")
        scuff(-4.453,15.76,.107,2.07,1.351,rng,"71191d","Blood")
        trail(-4.949,15.766,.115,13,2.491,rng)
        for j in range(5):
            s.quad(-4.913+.576*j,16.344+.167*j,.123,.558,.045,"673635","Blood",-.288)
        s.text("KEEP    CLEAR",0,21.91,.084,7.816,.934,"af905d","Stripe",ground=True)
        # Canopy emergency graphics end at the front row of ambulance bays.
        for a in [-1,1]:s.quad(7.47*a,21.844,.076,5.342,.113,"ba975a","Stripe")
    elif i==1:
        # Disturbed files and the aftermath of an abandoned checkpoint.
        paper_spill(-6.72,18.896,.12,18,rng,1.968)
        paper_spill(7.452,12.239,.101,22,rng,2.388)
        trail(-6.911,18.824,.113,14,2.292,rng)
        for a in [-1,1]:
            s.quad(10.947*a,11.071,.079,7.111,.392,"534b3d","Plate")
            for j in range(8):
                s.quad(a*(2.819+j*.689),17.201,.094,.264,.739,"af8b4d","Stripe",.249)
            b(a*9.938,12.166,.154,2.288,.119,.081,"6e6255",M,yaw=a*.496)
        scuff(-7.124,16.442,.075,2.118,1.767,rng,"574a43",STONE)
    elif i==2:
        for k in [-1,1]:
            s.quad(k*10.079,13.136,.082,6.318,.368,"786753","Plate")
            paper_spill(k*10.808,14.822,.122,14,rng,1.766)
            s.quad(k*3.188,17.282,.081,.119,10.367,"cc9733","Stripe")
            for j in range(6):
                s.quad(k*4.106,13.724+j*.786,.086,1.744,.309,"d8b442","Stripe",k*.434)
        trail(5.32,21.118,.11,13,-2.697,rng)
        s.text("TAXI",0,20.731,.088,4.159,.937,"c6b08d","Stripe",ground=True)
    elif i==3:
        for k in [-1,1]:
            paper_spill(k*5.639,13.649,.106,23,rng,1.512)
            for j in range(12):
                s.cyl(k*rng.uniform(3.442,6.6),rng.uniform(12.844,17.533),.158,.138,.192,
                      rng.choice(["a15335","bf6543","7d9347"]),P,7,.08)
            scuff(k*4.638,11.514,.091,3.866,1.487,rng,"48352d",STONE)
        fallen_seats(3.937,16.821,.094,rng)
        trail(-3.411,10.112,.128,11,.427,rng)
    elif i==4:
        # A damp three-lane runner. The ends turn up under the fallen film reel.
        s.quad(0,15.986,.089,5.711,11.923,"d6665c","Grime")
        for j in [-1,1]:
            s.quad(j*2.713,15.976,.096,.103,11.947,"9c7653","Stripe")
            s.quad(j*2.502,15.976,.096,.036,11.947,"9c7653","Stripe")
            s.quad(j*2.881,16.,.103,.062,11.917,"ac865a",M)
            for k in range(6):
                s.quad(j*2.392,11.819+k*1.689,.105,.166,.166,"be9461",M,.76)
            paper_spill(4.913*j,18.24,.111,16,rng,.883)
            for n in range(4):
                x=j*(3.457+rng.random())
                y=rng.uniform(13.196,18.513)
                plank(x,y,.111,.586,rng.uniform(1.26,1.83),"775742")
        scuff(-1.396,17.485,.111,1.173,1.722,rng,"50151a","Blood")
        trail(-1.157,17.461,.129,14,.41,rng)
        # Ripped nap at the end and a shallow crease across the carpet.
        for j in range(12):
            u=2.761-.34*j
            s.poly([(u,21.996,.109),(u+.216,21.996,.109),(u+.102,21.941-rng.uniform(.05,.436),.113)],
                   "7b685d","Grime")
        with s.frame(3.387,20.033,.12):
            s.cyl(0,0,.069,.428,.085,"6c6556",M,20)
            for j in range(6):
                s.cyl(.283*cos(j*tau/6),.283*sin(j*tau/6),.122,.087,.025,"231f21",P,8)
            s.cyl(.0,.0,.123,.151,.081,"423d36",M)
            for j in range(8):
                s.quad(.298+.341*j,.241*sin(j*.9),.081,.419,.057,"3b2825",M,.4*cos(.9*j))
    elif i==5:
        for k in [-1,1]:
            s.quad(k*6.829,16.557,.082,.147,11.55,"b2873d","Stripe")
            s.quad(k*7.116,16.557,.083,.057,11.55,"b2873d","Stripe")
            s.quad(7.23*k,11.036,.088,7.439,.478,"706154","Plate")
            for j in range(6):
                s.quad(k*8.398,14.224+j*.863,.09,2.232,.24,"c89748","Stripe",.363*k)
            scuff(k*7.889,15.366,.084,2.488,1.98,rng,"423636",STONE)
        s.text("LOADING   ONLY",0,20.26,.101,9.153,.953,"b78d4f","Stripe",ground=True)
        s.quad(0,19.243,.095,10.14,.12,"b99567","Stripe")
        s.quad(0,21.216,.095,10.14,.117,"b99567","Stripe")
        cables_down(5.935,16.22,.096,1,rng)
        paper_spill(-4.52,19.063,.109,20,rng)
        trail(3.251,18.1,.121,14,-2.799,rng)


def fascia(plan,w,text,colour):
    """Different construction for each institution and type of business."""
    kind=plan.kind if plan else "walkup"
    geno=plan.feature[0] if plan else 0
    # Hand lettering fits between the side pilasters, leaving the fire escape clear.
    offset=0
    max_width=w-3.529
    if plan and plan.levels>=3 and w>=11:
        sign=-plan.sign if plan.breached else 1
        offset=-sign*1.04
        max_width=w-7.312
    span=min(max_width,max(3.631,len(text)*.682))
    if kind=="municipal":
        b(0,.21,3.51,w-.37,.488,.937,"625546",COPPER)
        b(0,.473,3.963,w-.37,.134,.09,"c1a575",M)
        b(0,.474,3.077,w-.41,.111,.082,"b59c61",M)
        b(offset,.46,3.551,span+1.911,.195,.776,"282a2b",M)
        s.text(text,offset,.57,3.543,span,.519,colour,G)
        for k in [-1,1]:
            x=k*(w*.5-1.123)
            facet(x,.503,3.499,.734,.499,"ae9566",P)
            facet(x,.509,3.499,.52,.261,"735f44",M)
    elif kind=="loft":
        b(0,.136,3.472,w-.68,.392,.94,"ab8a78",COPPER)
        b(0,.29,3.889,w-.428,.529,.137,"68584a",M)
        b(offset,.35,3.487,span+1.061,.151,.782,"262623",M)
        s.text(text,offset,.445,3.487,span,.514,colour,G)
        for k in [-1,1]:
            for n in range(2):
                x=offset+k*(span*.5+.251)
                b(x,.437,3.299+.342*n,.091,.067,.096,"a08960",M)
    elif kind=="artdeco":
        b(0,.22,3.48,w-.55,.51,.979,"32242b",M)
        b(0,.482,3.066,w-.71,.066,.055,colour,W)
        s.text(text,offset,.502,3.539,span,.58,colour,G)
    elif geno in (0,2,4):
        b(0,.209,3.52,w-.55,.491,.837,"4a4042","Damaged")
        b(offset,.364,3.509,span+1.389,.496,1.118,"1b2a32",M)
        for q in [-1,1]:
            b(offset,.62,3.509+q*.453,span+1.274,.052,.047,colour,W)
        s.text(text,offset,.629,3.542,span,.574,colour,G)
    else:
        b(0,.22,3.48,w-.55,.51,.979,"1e272c",M)
        b(0,.482,3.065,w-.71,.066,.055,colour,W)
        s.text(text,offset,.494,3.55,span,.579,colour,G)

def valance(plan,w,colour,h,depth):
    """Rain-soaked canvas and twisted stays on derelict storefronts."""
    if plan and plan.kind in ("municipal","loft"):
        if plan.title!="ST. JUDES":
            b(0,.448,2.962,w,.882,.137,"71614f",COPPER,lean=-.112)
        return
    n=max(7,int(w/.52))
    side=plan.sign if plan else 1
    seed=(round(53*w)+int(abs(xy(0,0)[0])*51))%29557
    rng=Random(seed)
    wreck=plan and plan.severity>=2
    for j in range(n):
        x=w*(-.5+(j+.5)/n)
        co=colour if j%3!=2 else "c5b293"
        ripped=wreck and x*side>w*.5-3.716
        broken=ripped and rng.random()<.53
        if broken:
            shade="6a5744"
            b(x,depth*.446,h+.03,.063,depth*.84,.049,shade,COPPER,lean=-.39)
            u=x-w/n*.5
            v=x+w/n*.5
            tip=rng.uniform(.41,.93)*depth
            s.poly([(u,0,h+.173),(v,0,h+.173),(v,tip*.5,h-.053),(x,tip,h-.271),
                    (u,tip*.31,h-.06)],co,P)
        elif ripped:
            b(x,depth*.5,h-.071,w/n,depth+.07,.09,co,lean=-.439)
            b(x,depth,h-.477,w/n,.063,.254,co)
        else:
            b(x,depth*.5,h,w/n,depth+.07,.086,co,lean=-.28)
            b(x,depth,h-.31,w/n,.066,.29,co)
        if j%4==1 and not broken:
            b(x-.263,depth*.514,h-.076,.042,depth+.079,.065,"625244",M,lean=-.28)
    for j in [-1,1]:
        x=(w*.5-.2)*j
        s.tube((x,0,h-.78),(x,depth,h-.22),.037,tar,M)
    if wreck:
        cable((side*(w*.5-.043),depth,h-.326),(side*(w*.5-3.943),depth,h-.27),.583,.027,8)


def courtyard_lines():
    """Anchor utility cables to completed townhouse walls, never to open air."""
    import streets
    ox,oy=streets.base
    idx=round((ox+160)/64)+6*round((oy+108)/72)
    if idx not in (0,3,7,10,12,21):return
    houses=[]
    for x,y,w,d,a,h in streets.database["barriers"]:
        if abs(x-ox)<23 and abs(y-oy)<25 and h>6 and w>=12 and d>=12:
            houses.append((x-ox,y-oy,w*.5-.05,d*.5-.05))
    if len(houses)!=4:return
    rng=Random(1760+idx)
    for sign in [-1,1]:
        row=sorted([p for p in houses if p[1]*sign>0])
        if len(row)!=2:continue
        left,right=row
        xa,ya=left[0]+left[2],left[1]
        xb,yb=right[0]-right[2],right[1]
        z=5.164+rng.uniform(.06,.473)
        # Insulators sit just above the steel racks. The cables avoid the
        # centre of a roofless interior when viewed through the game camera.
        for x,y,k in [(xa,ya,1),(xb,yb,-1)]:
            b(x+k*.24,y,z-.115,.641,.176,.167,"664d3e",M)
            b(x+k*.474,y,z-.12,.136,1.654,.149,"785f4b",COPPER)
            for j in [-1,0,1]:
                s.cyl(x+k*.473,y+.553*j,z,.071,.283,"76675c",M,6)
        for j in [-1,0,1]:
            cable((xa+.47,ya+.553*j,z),(xb-.47,yb+.553*j,z),
                  .534+.15*j,.021,7)
    # One secondary loop across the larger court. All anchors are below
    # the lowest collapsed storey and outside the camera's immediate focus.
    west=sorted([p for p in houses if p[0]<0],key=lambda p:p[1])
    if len(west)==2:
        xa,ya,_,da=west[0]
        xb,yb,_,db=west[1]
        a=(xa+2.778,ya+da+.19,4.234)
        bp=(xb+2.61,yb-db-.19,4.197)
        cable(a,bp,.539,.024,10)
        cable((a[0]+.18,a[1],a[2]),(bp[0]+.18,bp[1],bp[2]),.719,.022,10)

def counter_wear(width):
    for sigma in [-1,1]:
        for j in range(4):
            x=-width*.5+.126+j*(width-.252)/3
            b(x,.866*sigma,.592,.117,.086,1.094,"645037",M)
        for j in range(3):
            b(0,.877*sigma,.381+.31*j,width-.16,.096,.043,"ac8962",P)
        b(0,.88*sigma,1.172,width+.014,.105,.094,"b28858",P)
    for dx in [-2.398,2.398]:
        b(dx,0,1.246,.071,1.557,.224,"765439",P)
        for j in range(3):
            b(dx,0,.367+j*.269,.239,1.406,.056,"997657",P)

def trolley_wear():
    # Articulated X-frame underneath the cot, rubber bumpers, a frayed sheet.
    for k in [-1,1]:
        for j in [-1,1]:
            s.tube((.405*k,-.787*j,.257),(.405*k,.76*j,.781),.041,"777570",M,6)
            b(.478*k,.872*j,.91,.12,.125,.098,"363b42",M)
        b(0,.866*k,.249,.96,.059,.065,"60645f",M)
    x,y=xy(0,0)
    if int(abs(x*2-y))%3:
        rng=Random(round(100*(x+y)))
        scuff(.11,.477,1.116,.479,.706,rng,"77272c","Blood")
        s.quad(-.187,.591,1.114,.138,.136,"9e8c73",P,.612)
        b(-.382,.496,1.056,.186,.618,.08,"8e907c",lean=-.038,roll=-.183)

def seat_wear(n):
    b(0,-.366,.863,n*.814-.116,.099,.064,"655343",M)
    for i in range(n):
        u=(i-(n-1)*.5)*.814
        b(u,-.384,.949,.376,.034,.112,"463c34",P)
        b(u,-.386,1.231,.724,.035,.066,"594e43",M)
        if i%3==0:
            s.quad(u,.072,.662,.18,.27,"c9b99d",P,.412)
            s.quad(u-.021,.026,.665,.127,.051,"756858",P,.412)

