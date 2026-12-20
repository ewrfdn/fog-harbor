"""Six low-profile courtyard vignettes, all in the current block's local frame.

The only output is extra faces on streets.s. No instances, light or path
markers, and no calls into the city generator's procedural random stream.
"""
from math import pi, tau, cos, sin
from random import Random

METAL, PAINT, PAPER = "Steel", "Paint", "Paper"
CHALK, CHARCOAL = "d8cca8", "272c31"
COPPER, STEEL = "9b6240", "929b99"
IVORY, RED = "cfc7ac", "a6322c"


def _profile(w,d,z,bevel):
    w,d = w/2,d/2
    a = min(w*.55,d*.55,bevel)
    return [(-w+a,-d,z),(w-a,-d,z),(w,-d+a,z),(w,d-a,z),
            (w-a,d,z),(-w+a,d,z),(-w,d-a,z),(-w,-d+a,z)]


class Yard:
    def __init__(self,mesh,seed):
        self.s=mesh
        self.b=mesh.box
        self.q=mesh.quad
        self.r=Random(47280+seed*9511)

    def pad(self,x,y,w,d,h,col,z=.054,material=PAINT,bevel=.054):
        with self.s.frame(x,y):
            self.s.loft([_profile(w,d,z,bevel),_profile(w,d,z+h*.84,bevel),
                         _profile(w*.943,d*.927,z+h,bevel)],col,material)

    def paint(self,text,x,y,w,h,color=CHALK,yaw=0,z=.064,material=PAINT):
        self.s.text(text,x,y,z,w,h,color,material,yaw,ground=True)

    def cable(self,path,r=.027,col=CHARCOAL,material=METAL):
        for a,b in zip(path,path[1:]):
            self.s.tube(a,b,r,col,material,n=5)

    def rope(self,path,r,col):
        # Smooth bends with linear station heights, so even the underside
        # of the thick fire hose clears the pavement.
        line=[]
        for i in range(len(path)-1):
            a,b,c,d=path[max(0,i-1)],path[i],path[i+1],path[min(len(path)-1,i+2)]
            for t in (0,.25,.5,.75):
                xy=tuple(b[k]+.5*t*((c[k]-a[k])+t*((2*a[k]-5*b[k]+4*c[k]-d[k])
                    +t*(-a[k]+3*b[k]-3*c[k]+d[k]))) for k in (0,1))
                line.append((*xy,b[2]+t*(c[2]-b[2])))
        self.cable(line+[path[-1]],r,col,PAINT)

    def dust(self,x,y,rx,ry,color="443c35",z=.055):
        self.s.poly([(x+rx*cos(a)*self.r.uniform(.76,1.19),
                      y+ry*sin(a)*self.r.uniform(.78,1.15),z)
                     for a in (j*tau/17 for j in range(17))],color,"Grime")
        # Rings of dried dirt and smaller spatters around the outer edge.
        rr=Random(round(1000*(x-y)))
        for k in range(49):
            a,q=rr.uniform(0,tau),rr.uniform(.79,1.21)
            u,v=x+rx*q*cos(a),y+ry*q*sin(a)
            w=rr.uniform(.021,.176)
            self.s.poly([(u-w,v-w*.33,z+.002),(u+.82*w,v-w*.71,z+.002),
                         (u+w,v+.17*w,z+.003),(u-w*.44,v+w*.74,z+.003)],
                        rr.choice([color,"78675a","514638","57453e"]),"Grime")

    def tarp(self,x,y,w,d,turn,palette,cols=7,rows=5,fold=.04):
        # A stranded tarpaulin with dog-eared corners, warped seams,
        # uneven tension and a hem torn out of one side.
        rr=self.r
        with self.s.frame(x,y,0,turn):
            grid=[]
            for j in range(rows+1):
                line=[]
                for i in range(cols+1):
                    u,v=i/cols-.5,j/rows-.5
                    ht=.064+fold*(.36+.24*cos(i*3.3+j*.6)+rr.random()*.41)
                    line.append((w*(u+.023*sin(j*2.+.3*i))+rr.uniform(-.031,.031),
                                 d*(v+.025*cos(i*2.3))+rr.uniform(-.034,.034),ht))
                grid.append(line)
            for j in range(rows):
                for i in range(cols):
                    if j==rows-1 and i==1:continue
                    a,b=grid[j][i:i+2]
                    c,dn=grid[j+1][i:i+2]
                    col=palette[i%len(palette)]
                    self.s.poly([a,b,dn,c],col)
            for line in [grid[0],grid[-1]]:
                for i in (0,cols//2,cols):
                    a,b,h=line[i]
                    self.s.band(a,b,h+.004,.039,.014,STEEL,METAL,7)
            for i in [0,cols]:
                self.cable([grid[j][i] for j in range(rows+1)],.012,"5a5146",PAINT)

    def forms(self,x,y,count,rx,ry,color=RED):
        for i in range(count):
            u=x+self.r.uniform(-rx,rx)
            v=y+self.r.uniform(-ry,ry)
            w=self.r.uniform(.18,.37)
            h=w*1.31
            z=.065+(i%8)*.00157
            with self.s.frame(u,v,z,self.r.uniform(-pi,pi)):
                self.q(0,0,0,w,h,self.r.choice(["d4c4a2","ada791","948a73","c6bfa9"]),PAPER)
                self.q(0,-h*.29,.0013,w*.81,h*.131,color,PAPER)
                if i%2:
                    self.q(-.141*w,.024,.0016,w*.47,h*.035,"5c534a",PAPER)
                    self.q(-.061*w,.075,.0016,w*.63,h*.029,"675e56",PAPER)
                else:
                    self.q(.18*w,.053,.0013,w*.408,h*.319,"595d59",PAPER)

    def chips(self,x,y,rx,ry,count,mix=None):
        shades=mix or ("77716c","968c79","595355","544c49","ac9882","4a4945")
        for j in range(count):
            a=self.r.uniform(0,tau)
            q=self.r.random()**.64
            cx=x+cos(a)*rx*q
            cy=y+sin(a)*ry*q
            w=self.r.uniform(.046,.241)*(1.-q*.36)
            v=w*self.r.uniform(.44,.81)
            h=min(.147,w*self.r.uniform(.38,.95))
            color=self.r.choice(shades)
            with self.s.frame(cx,cy,0,self.r.uniform(-pi,pi)):
                self.s.add([(-w,-v,.054),(w*.8,-v*.75,.054),(w,v*.8,.054),(-w*.63,v,.054),
                            (-w*.72,-v*.66,.057+h*.59),(.36*w,-v*.38,.061+h),(.17*w,v*.69,.055+h*.66)],
                           [(0,1,5,4),(1,2,6,5),(2,3,6),(3,0,4,6),(4,5,6)],color,PAINT)

    def spatter(self,x,y,rx,ry,n,colors,material=PAINT):
        for i in range(n):
            v=self.r.uniform(0,tau)
            q=self.r.random()**.68
            u,h=x+rx*cos(v)*q,y+ry*sin(v)*q
            r=self.r.uniform(.019,.112)*(1.-q*.22)
            self.s.poly([(u-r,h-r*.56,.062),(u+r*.46,h-r*.741,.062),
                         (u+r,h+r*.36,.069),(u-r*.31,h+r*.48,.066)],
                        self.r.choice(colors),material)

    def arrow(self,x,y,length,width,yaw,color):
        with self.s.frame(x,y,.063,yaw):
            self.s.poly([(u*width,v*length,0) for u,v in [
                (-.145,-.5),(.145,-.5),(.145,.115),(.5,.115),
                (0,.5),(-.5,.115),(-.145,.115)]],color,"Stripe")

    def cross(self,x,y,z,size,color):
        self.q(x,y,z,size,size*.297,color)
        self.q(x,y,z+.0018,size*.296,size,color)

    def stretcher(self,x,y,a):
        with self.s.frame(x,y,0,a):
            self.pad(0,0,.873,2.03,.041,"394a4d")
            self.pad(0,0,.80,1.97,.043,"b0c8b7",.094)
            for j in (-1,1):
                self.s.tube((j*.46,-1.22,.103),(j*.46,1.22,.103),.033,STEEL,METAL,n=7)
                for k in (-1,1):
                    self.s.tube((j*.46,k*1.04,.103),(j*.46,k*1.25,.103),.041,CHARCOAL,n=6)
                self.q(0,j*.434,.142,.89,.064,CHARCOAL)
                self.b(-.196,j*.434,.157,.12,.083,.021,STEEL,METAL)
            self.pad(0,-.756,.59,.307,.042,CHALK,.138)
            self.cross(0,.051,.14,.397,"884237")

    def triage(self):
        # Emergency spillover ward. Two stretchers were left out on the
        # pavement, one pointed through the alley towards the hospital.
        self.tarp(-11.58,-.69,5.23,3.94,-.19,["3c5d62","476461","4e6a67"])
        with self.s.frame(-11.58,-.69,0,-.19):
            for a in [-1,1]:
                self.q(a*2.39,0,.113,.068,3.51,"b6b39e")
                self.q(0,a*1.72,.115,4.88,.069,"aeac98")
            self.cross(-.599,-.21,.124,2.31,"e0d8bd")
            self.cross(-.599,-.21,.131,1.91,"99342b")
            self.paint("AID",1.34,.01,1.61,.579,IVORY,pi/2,.129)
        self.stretcher(-9.28,1.07,.37)
        self.stretcher(-8.24,-4.12,-1.23)
        self.forms(-11.,-4.98,14,2.28,.82,"93413b")
        self.spatter(-9.,-3.73,2.77,1.53,32,("76322e","5a2829","401d22"),"Blood")
        self.rope([(-9.25,2.07,.082),(-8.78,2.55,.085),(-8.09,2.34,.078),
                    (-7.82,2.58,.077),(-7.36,2.53,.084)],.017,"8c8a70")
        # Tipped canvas trauma satchel and unpacked bandage rolls.
        self.dust(11.512,.291,1.955,1.41)
        with self.s.frame(10.34,-.91,0,.43):
            self.pad(0,0,1.13,.689,.164,"7c4132")
            self.pad(0,-.66,1.1,.56,.069,"925142")
            self.cross(0,0,.221,.333,"d6cbb2")
            for a in [-1,1]:
                self.q(a*.369,0,.223,.067,.596,"282c28")
                self.q(a*.369,-.656,.126,.068,.511,"423c34")
                self.b(a*.369,.171,.231,.139,.071,.02,"c2904a",METAL)
        for j in range(7):
            x,y=self.r.uniform(10.9,12.51),self.r.uniform(-.61,1.174)
            self.s.cyl(x,y,.1,.084,.095,"c8c6aa",PAINT,9)
            self.s.cyl(x,y,.151,.037,.011,"66544c",PAINT,8)
        self.forms(12.09,1.65,14,2.25,.57,"487a7d")
        self.arrow(-.43,7.5,2.9,2.03,pi,"d0c7a9")
        self.cross(-.43,10.36,.065,1.48,"9e4737")


    def sign(self):
        # The split hotel lightbox still carries fragments of ruby glass.
        # The pale strips are paint, not additional light sources.
        self.dust(-11.47,-1.214,3.188,1.98,"2c292b")
        self.spatter(-11.43,-.416,4.01,2.78,68,("84493b","698384","96a399","dbac77"),"Glass")
        self.chips(-12.04,-.46,2.99,2.07,25)
        for text,x,y,angle,w in [("MOT",-12.33,-1.96,.23,3.34),("EL",-9.44,-2.62,-.17,2.02)]:
            with self.s.frame(x,y,0,angle):
                self.pad(0,0,w,1.28,.113,"2e363b",material=METAL)
                self.q(0,0,.169,w-.094,1.173,"872d31")
                for k in [-1,1]:
                    self.b(0,k*.587,.167,w,.052,.066,"b49960",METAL)
                    for j in range(int(w*3)):
                        if (j+(k+1))%5==2:continue
                        self.s.cyl((j+.5-int(w*3)/2)*.334,k*.493,.186,.048,.042,"e5bb71",PAINT,7)
                self.paint(text,0,0,w-.196,.814,"e9ceb2",0,.192)
        for dx in [-.12,.12]:
            self.cable([(-13.82+dx,-1.51,.099),(-14.68+dx,-1.47,.108),
                        (-14.81+dx,-.69,.09),(-13.79+dx,.06,.083),
                        (-13.64+dx,.721,.08),(-13.53+dx,1.02,.079)],.023,CHARCOAL)
        self.paint("VACANCY",-10.91,1.014,3.94,.58,"b1473a",.31,.071)
        # Broken mounting rails and zig-zagging porcelain tubes.
        for j in range(7):
            x,y=self.r.uniform(-12.77,-8.62),self.r.uniform(.09,2.68)
            self.b(x,y,.094,self.r.uniform(.51,1.84),.085,.074,self.r.choice([STEEL,COPPER]),METAL,yaw=self.r.uniform(-.88,.89))
        with self.s.frame(11.82,2.05,0,.31):
            self.dust(.04,.014,2.611,1.54,"322f31")
            self.pad(-.4,0,2.81,1.43,.092,"5f2f34",material=METAL)
            self.paint("24H",-.45,.021,2.36,1.024,"e1c38c",0,.152)
            self.b(1.28,0,.105,2.44,.13,.09,"836d5a",METAL)
            self.b(2.38,0,.09,.166,1.032,.064,"716d64",METAL)
            self.chips(.892,.16,2.4,1.21,26,["413f38","98583a","745f4f"])
            self.spatter(.15,.43,3.1,2.03,51,("ce9b77","91a4a8","9f543e"),"Glass")
        # A trail of room keys and paper envelopes in the south passage.
        self.forms(.13,8.69,13,1.87,2.73,"9c5145")
        for j in range(6):
            x,y=self.r.uniform(-1.94,1.61),self.r.uniform(6.44,10.91)
            self.s.band(x,y,.077,.047,.015,"cfab70",METAL,9)
            self.b(x+.096,y,.083,.121,.024,.016,STEEL,METAL)

    def fracture(self):
        # Street repair cut by the collapsed slab. The opening is an inlay:
        # there is no actual pit and the raised edges stay below a boot.
        self.dust(-11.24,-2.82,3.13,2.027,"484445")
        with self.s.frame(-11.35,-2.29,0,-.319):
            self.s.poly([(-3.17,-.64,.064),(-1.46,-1.111,.064),
                         (1.98,-.886,.064),(2.94,-.264,.064),(2.42,.73,.064),
                         (.7,1.08,.064),(-2.03,.802,.064)],"1e252c")
            self.s.poly([(-2.66,-.43,.068),(-1.37,-.91,.068),(1.79,-.683,.068),
                         (2.23,-.04,.068),(.633,.81,.068),(-1.75,.52,.068)],"141517")
            for a in (-1,1):
                for j in range(11):
                    x=-2.66+j*.54
                    y=a*(.698+.218*cos(.86*x)+self.r.uniform(-.17,.16))
                    with self.s.frame(x,y,0,self.r.uniform(-.394,.201)):
                        w,d=self.r.uniform(.19,.34),self.r.uniform(.173,.306)
                        self.s.loft([[(-w,-d,.054),(w,-d,.054),(w,d,.054),(-w,d,.054)],
                                     [(-w*.88,-d*.84,.121),(w*.97,-d*.98,.094),
                                      (w*.75,d*.98,.189),(-w*.73,d*.92,.156)]],
                                     self.r.choice(["b8afa1","928677","968e83"]),"Cast")
                    self.chips(x,y+a*.37,.532,.42,3)
                for j in range(4):
                    x=j*1.42-2.17
                    self.q(x,a*1.97,.065,.956,.074,"baa265")
            for j in range(11):
                x=-2.302+j*.461
                self.cable([(x,-.86,.131),(x+.062,-.613,.167),
                            (x+self.r.uniform(-.093,.107),-.28,.147),
                            (x-.062,.08,.121),(x+.09,.85,.144)],.023,"935239")
            for j in range(3):
                self.cable([(-2.63,j*.32-.34,.137),(-1.03,j*.33-.32,.172),
                            (.621,j*.26-.296,.179),(2.47,j*.32-.426,.137)],.017,"966142")
        # The dislodged hose curls out from the open trench.
        self.rope([(-10.74,-1.43,.105),(-10.39,.176,.108),(-9.7,1.52,.108),
                    (-10.84,2.21,.103),(-12.01,1.79,.108),(-11.82,.92,.103),
                    (-10.58,.871,.11),(-9.57,1.114,.12),(-8.31,.46,.124)],.047,"936044")
        self.s.tube((-8.46,.523,.128),(-8.17,.366,.126),.071,"b4ac88",METAL,n=8)
        with self.s.frame(11.52,2.52,0,-.44):
            self.dust(.512,0,2.71,1.12)
            for a in (-1,1):
                self.b(a*1.36,0,.1,.114,1.88,.094,STEEL,METAL)
                self.b(a*1.36,.814,.109,.723,.176,.104,CHARCOAL,METAL)
            self.pad(0,-.53,3.49,.53,.083,"333031",.147,METAL)
            for j in range(9):
                self.q(-1.502+j*.37,-.532,.233,.19,.479,"e4ab3b",yaw=-.51)
            self.b(0,.197,.11,2.72,.127,.093,"986f3d",METAL)
            self.chips(.206,1.141,2.33,.761,19)
            self.spatter(.208,.557,2.67,1.241,28,("594635","544f48","95866d"))
        self.q(0,10.48,.068,2.48,.083,"c69c4b")
        for x in (-1.17,1.17):
            for j in range(6):self.q(x,6.13+.811*j,.067,.092,.46,"c69c4b")
        self.paint("CUT",0,8.17,1.651,.614,"c29947")

    def suitcase(self,x,y,w,turn,col,strap,extend):
        with self.s.frame(x,y,0,turn):
            d=w*.645
            self.pad(0,0,w,d,.081,CHARCOAL,bevel=.064)
            self.pad(0,0,w*.986,d*.991,.093,col,z=.132,bevel=.067)
            self.b(w*.44,0,.162,.057,d*.881,.052,CHARCOAL,METAL)
            for a in (-1,1):
                self.q(a*w*.273,0,.228,.071,d*.9,strap)
                self.b(a*w*.273,-.103,.233,.092,.059,.021,"ba9b66",METAL)
                self.s.cyl(-w*.463,a*d*.403,.092,.051,.074,CHARCOAL,METAL,n=7)
                if extend:self.b(w*.795,a*.132,.094,w*.612,.024,.035,STEEL,METAL)
            if extend:self.b(1.088*w,0,.091,.058,.317,.042,"394343",METAL)
            self.q(-w*.043,-.064,.231,.19,.119,"d6c4a6",PAPER,.26)
            for j in range(3):self.q(-w*.047,-.086+j*.027,.234,.116,.011,"584e48",PAPER,.26)

    def left_luggage(self):
        # East Line transfer. A half-packed queue leads to a discarded
        # timetable at the end of the aisle.
        for j in range(7):
            for a in [-1,1]:
                self.q(-10.67+a*1.97,-4.47+j*.99,.061,.086,.589,"a9874c")
        self.arrow(-10.542,-3.38,2.206,1.56,-.092,"d6bf83")
        self.paint("03",-10.421,-.617,2.567,1.994,"b3a276")
        for a in [-1,1]:self.q(-10.461,-.6+a*1.21,.065,2.93,.052,"d4bd91")
        self.suitcase(-13.75,-2.43,1.01,.44,"955746","c49862",True)
        self.suitcase(-12.92,.844,.89,-.61,"37545a","786c51",False)
        self.suitcase(-9.14,1.73,1.03,1.376,"a77439","382e28",True)
        self.suitcase(-13.21,2.28,.86,.3,"4d515e","988477",False)
        self.forms(-10.57,2.79,13,1.27,.825,"466c76")
        for i in range(8):
            u=.172*(-1 if i%2 else 1)
            for j in range(3):
                self.q(.138+u,-4.136-j*.061+i*.446,.063,.117,.031,"837664",yaw=-.045)
        self.suitcase(10.37,-.705,1.054,-.176,"675443","292828",True)
        self.suitcase(12.066,1.34,.943,.81,"6f3631","944d35",False)
        with self.s.frame(11.23,2.583,0,-.27):
            self.pad(.047,0,4.012,1.247,.094,"34404b",material=METAL)
            self.paint("EAST LINE",0,-.106,3.27,.495,"d6cdb7",0,.162)
            self.q(0,.36,.166,3.73,.056,"aa7335")
            for j in range(5):self.s.cyl(-1.554+j*.781,.36,.169,.077,.015,"d5ccaa",PAINT,8)
        self.forms(9.69,.322,9,.471,.51,"465265")
        self.arrow(.2,8.619,2.65,1.492,pi*.55,"b6a277")


    def crate(self,x,y,angle,broken):
        with self.s.frame(x,y,0,angle):
            self.q(0,0,.058,.986,.754,"3d352a")
            for j in range(6):
                if broken and j in (1,2):continue
                self.b(-.391+j*.155,0,.087,.138,.724,.058,
                       self.r.choice(["815638","8e6542","94674a"]))
            for a in (-1,1):
                self.b(a*.476,0,.134,.063,.737,.158,"aa8055")
                if broken and a==1:
                    self.b(-.319,.442,.115,.39,.058,.121,"ad815d",yaw=.42)
                    self.b(.48,.678,.111,.589,.06,.108,"9c7148",yaw=-.74)
                else:self.b(0,a*.34,.136,.92,.056,.161,"9b7147")
                for b in (-1,1):
                    self.q(a*.473,b*.316,.218,.033,.033,"47413a",METAL)

    def market(self):
        # Stripes on a collapsed produce stall. Keep the shape asymmetric,
        # with canvas caught on a bent leg and the handwritten price board
        # now facing the sky.
        with self.s.frame(-11.71,-.34,0,.216):
            self.tarp(0,0,4.69,3.026,0,["31706c","d4ba84","3c7f77","cabe97"],10,7,.087)
            for a in (-1,1):
                self.cable([(a*2.42,-1.881,.116),(a*2.368,-.907,.126),
                            (a*2.42,1.377,.115),(a*2.13,2.348,.1)],.045,STEEL)
                self.b(0,a*1.69,.107,4.886,.093,.079,"755736",yaw=.041*a)
            self.pad(-.08,-.077,3.119,.976,.061,"923829",.146)
            self.paint("FRESH",-.072,-.09,2.61,.677,"e4d6b9",0,.212)
            for k in range(8):
                u=-2.123+k*.562
                self.s.poly([(u-.217,1.71,.113),(u+.218,1.71,.117),
                             (u+.049,2.163,.066)],"b54932" if k%2 else "c3914e")
            self.chips(.191,2.614,2.87,.651,24,["8c623d","b98959","8a603e"])
        self.dust(11.932,.042,2.125,2.047,"48322b")
        self.crate(10.483,-1.284,-.354,False)
        self.crate(12.106,-1.573,.52,True)
        self.crate(13.49,1.811,-.83,True)
        # The small fruit use flat cuts to catch reflected light without
        # turning each into a high-poly sphere.
        taken=[]
        for k in range(24):
            for attempt in range(8):
                a=self.r.uniform(0,tau)
                radius=self.r.uniform(.32,1.84)
                x,y=11.63+radius*1.19*cos(a),.603+radius*.66*sin(a)
                if all((x-u)**2+(y-v)**2>.046 for u,v in taken):break
            else:continue
            taken.append((x,y))
            r=self.r.uniform(.061,.094)
            tint=self.r.choice(["c9782a","d18738","866d34","be4c2b","793e27","a49754"])
            self.s.hull([(x,y,.054,r*.562,r*.58),(x,y,.054+r,r,r*.96),
                         (x,y,.054+1.87*r,r*.546,r*.559)],tint,PAINT,6)
            if k%3==0:
                self.q(x+.035,y+.007,.059+1.87*r,.107,.046,"646530",yaw=.82)
        self.spatter(11.45,.831,2.21,1.633,41,("69332a","7d492e","604234"))
        with self.s.frame(10.318,2.753,0,-.352):
            self.pad(0,0,1.936,.988,.061,"ae8b5b")
            self.q(0,0,.118,1.804,.866,"294745")
            self.paint("1.50 KG",0,0,1.569,.519,"e7d9ae",0,.123)
        # A failed string of paper pennants leads out of the court.
        knots=[(-1.25,6.52,.084),(-.43,7.84,.088),(-.79,9.14,.077),
               (.11,10.43,.079),(1.31,11.31,.087)]
        self.cable(knots,.017,"5b5041",PAINT)
        for j,(a,b) in enumerate(zip(knots,knots[1:])):
            for k in (0,1):
                u=.5*k+.12
                m,n=b[0]-a[0],b[1]-a[1]
                x,y=a[0]+m*u,a[1]+n*u
                self.s.poly([(x,y,.077),(x+.301*m,y+.301*n,.078),
                             (x+.15*m-.344*n,y+.15*n+.344*m,.061)],
                            ["b74c37","ab7337","58847b"][(j+k)%3],PAPER)

    def lifering(self,x,y,angle):
        # Faceted foam body. The white bands share vertices in the same
        # cross-section, so no transparent overlays are needed.
        with self.s.frame(x,y,0,angle):
            n=36
            profile=[(.438,.056),(.5,.105),(.494,.178),(.443,.222),
                     (.338,.222),(.29,.169),(.29,.105),(.334,.056)]
            ring=[[(r*cos(tau*i/n),r*sin(tau*i/n),z) for r,z in profile]
                  for i in range(n)]
            for i in range(n):
                col="dfd8bc" if i%9 in (0,1) else ("c4592b" if i%9==2 else "df612f")
                m=len(profile)
                self.s.add(ring[i]+ring[(i+1)%n],
                           [(j,m+j,m+(j+1)%m,(j+1)%m) for j in range(m)],col,PAINT)
            for i in range(4):
                points=[]
                for j in range(6):
                    a=tau*(i*.25+1/n+j*.05)
                    r=.464+.163*sin(pi*j*.2)
                    points.append((r*cos(a),r*sin(a),.13+.067*cos(tau*j*.2)))
                self.cable(points,.018,"c3b58d",PAINT)

    def vest(self,x,y,turn):
        with self.s.frame(x,y,0,turn):
            self.pad(0,.065,.833,.636,.061,"653627")
            for a in (-1,1):
                self.pad(a*.215,0,.382,.774,.104,"c75b27",.114,bevel=.086)
                self.pad(a*.257,-.381,.245,.143,.105,"b14e25",.092)
                self.q(a*.24,-.245,.222,.213,.119,"d7cda2",METAL)
                for b in (-.053,.216):
                    self.b(a*.202,b,.223,.415,.067,.017,"373533")
                    self.b(a*.056,b,.229,.104,.084,.023,"514639",METAL)
            self.cable([(-.38,.18,.127),(-.52,.197,.096),(-.605,.366,.081),
                        (-.771,.395,.083)],.026,"3e3831",PAINT)

    def quay(self):
        # Evacuation by launch. Loose deck equipment is left on the west
        # side and a weathered gangway sign points back to the quayside.
        self.tarp(-11.899,.109,3.744,2.796,.119,["344f60","334b55","405969"],8,6,.037)
        self.lifering(-12.818,-.294,.12)
        self.vest(-11.2,-.28,-.46)
        self.vest(-10.495,.588,.26)
        self.vest(-13.92,1.81,-.24)
        self.lifering(-9.05,1.648,-.253)
        self.rope([(-9.57,1.591,.111),(-10.08,1.981,.134),(-11.87,1.9,.096),
                    (-12.95,2.476,.096),(-12.917,2.881,.109),(-11.494,3.167,.094),
                    (-10.65,2.563,.097),(-11.282,1.794,.111),(-12.225,1.649,.127)],
                   .037,"bc955e")
        with self.s.frame(11.893,-.796,0,-.412):
            self.pad(.099,0,4.24,1.57,.083,"786e61",material=METAL)
            self.q(.099,0,.144,4.096,1.442,"285562")
            self.paint("PIER 06",-.169,-.068,2.99,.869,"dacfaa",0,.149)
            self.q(.1,.571,.151,3.97,.057,"d8a355")
            self.s.poly([(1.474,-.448,.152),(1.855,-.033,.152),
                         (1.474,.377,.152)],"e4d5b6")
            for a in (-1,1):
                self.b(a*1.376,1.619,.117,.178,1.767,.093,"816749",METAL)
                for j in range(2):
                    self.s.cyl(a*1.376,1.947+.303*j,.179,.047,.047,STEEL,METAL,7)
        self.chips(12.467,2.731,2.235,1.39,29,["765035","987345","91613f","675748"])
        self.lifering(10.128,2.633,.21)
        # A broken section of the harbour rail, with chain on the ground.
        with self.s.frame(.274,8.814,0,.41):
            self.b(0,0,.111,.132,3.867,.116,"aa613e",METAL)
            for a in (-1,1):
                self.b(-.389,a*1.395,.106,.827,.097,.099,"856955",METAL)
                self.pad(-.89,a*1.4,.381,.402,.045,"746152",material=METAL)
            for i in range(16):
                t=i/15
                self.s.band(-.938-.374*sin(pi*t),2.8*t-1.4,.079+(i%2)*.012,
                            .129,.038,"ad8358",METAL,9)


def build(index):
    """Append a residential scene to the current streets.s, in metres."""
    from streets import s
    scene=Yard(s,index)
    scenes={0:scene.triage,3:scene.sign,7:scene.fracture,10:scene.left_luggage,
            12:scene.market,21:scene.quay}
    if index in scenes:
        scenes[index]()

