"""Environmental incidents and quarantine infrastructure.
All placements are authored and saved as Blender geometry. No game-time building code.
"""
from streets import *
from quayside import rope, truss
from streetscape import emergency_bus
from weathering import splinter
import random
r=random.Random(78263)
f=r.uniform
b=s.box
l=s.tube
green='4c6459'
canvas='546059'
canvaslight='7b806e'
rescue='d86d2d'
warning='f1af35'

def bus(x,y,a,smoke=False):
    with s.frame(x,y,0,a):
        inst('EvacBus',emergency_bus,0,0,.018)
        block(0,-.1,2.58,9.75,3.25)
        if smoke:
            database['steam'].append([*xy(.647,4.19),1.68,1])
            light(.647,4.51,2.76,'ff672d',7.64,8.,'fire')
        else:
            database['steam'].append([*xy(-.25,4.9),1.25,0])
        for i in range(32):
            x,y=f(-1.93,1.73),f(4.24,6.13)
            m=f(.041,.255)
            s.poly([(x,y,.051),(x+m,y-.07,.069),(x+m*.9,y+.121,.054)],r.choice(['2d434b','536b74','9bafb6']),L)
        for j in [-1,1]:
            for i in range(6):
                s.quad(j*1.12,i*.82-9.12,.042,.26,.89,tar,'RubberMark',.025)
            for i in range(14):
                u,v=j*f(1.44,2.7),f(-4.55,4.34)
                b(u,v,.096,.18,.27,.046,r.choice(['6a4a37','887e6d','776753','493737']),P,yaw=f(-1.3,1.3))
def arrows(x,y,a=0,w=1):
    with s.frame(x,y,.043,a):
        for i in [0,1]:
            s.poly([(-1.34*w,i*1.16,0),(0,i*1.16+.73*w,0),(0,i*1.16+1.21*w,0),(-1.34*w,i*1.16+.48*w,0)],'eac999','Stripe')
            s.poly([(0,i*1.16+.73*w,0),(1.34*w,i*1.16,0),(1.34*w,i*1.16+.48*w,0),(0,i*1.16+1.21*w,0)],'eac999','Stripe')
def flood(x,y,a,color):
    with s.frame(x,y,0,a):
        b(0,0,.65,1.4,1.04,1.19,'c79c56',M)
        b(0,0,1.28,1.47,1.14,.135,'5b5e54','Corrode')
        # Portable lighting tower. Weathered skid, service panels and exposed louvres.
        b(0,0,.146,1.446,1.09,.163,'353a39','Corrode')
        b(0,0,.335,1.423,1.068,.085,'5d4a38',M)
        for side in [-1,1]:
            for j in [-1,1]:
                b(.678*j,side*.50,.723,.078,.104,1.084,'636459','Corrode')
                b(.618*j,.442*side,1.37,.112,.097,.054,'7e6642',M)
            b(.699*side,0,.79,.039,.739,.713,'8b6b40','Corrode')
            b(.723*side,0,.815,.023,.644,.474,'222e32',M)
            for j in range(5):b(.746*side,0,.624+j*.093,.047,.628,.03,'686861',M,roll=side*.308)
            b(.738*side,-.218,.48,.031,.195,.054,'e3c685',P)
            b(.351*side,.143,1.364,.319,.441,.034,'9b9a85','Steel')
            b(.351*side,.143,1.398,.181,.051,.046,'41403d',M)
            b(.388*side,-.527,.954,.349,.03,.279,'293941',M)
            for j in [-1,0,1]:b(.388*side+j*.095,-.551,.991,.047,.029,.041,'b6d791' if j==1 else 'b68946',W)
        b(0,-.533,.56,1.067,.044,.195,'594b40','Corrode')
        for j in range(-4,5,2):b(j*.112,-.561,.563,.102,.035,.181,'d99b47',P,roll=.234)
        s.cyl(0,0,1.392,.178,.122,'58554e',M,8)
        s.cyl(0,0,2.326,.118,.112,'65605a',M,8)
        s.cyl(0,0,3.837,.122,.193,'4d5758',M,8)
        for side in [-1,1]:
            points=[(side*.402,-.116,1.398),(side*.387,-.27,1.47),(side*.117,-.197,1.8),
                    (side*.086,-.068,2.364),(side*.121,-.09,3.28),(side*.09,-.052,3.856),
                    (side*.371,-.12,3.738),(side*.561,-.257,3.885)]
            for start,end in zip(points,points[1:]):s.tube(start,end,.019,'1e2329','Steel',5)
        b(0,.53,.83,.76,.055,.48,tar,M)
        for i in range(-3,4):b(i*.086,.573,.84,.044,.053,.38,'535453',M)
        s.cyl(0,0,2.74,.088,3.09,trim,M)
        b(0,0,4.21,2.14,.155,.152,tar,M)
        for i in [-1,1]:
            b(i*.67,0,4.21,.763,.45,.873,'4b5555',M,lean=.462)
            b(i*.67,-.218,4.292,.669,.113,.651,'373d41','Plate',lean=.462)
            for j in [-1,0,1]:
                b(i*.67+.193*j,-.294,4.329,.053,.112,.601,'2f383c',M,lean=.462)
            b(i*.67,.228,4.081,.61,.087,.643,color,G,lean=.462)
            b(i*.67,.243,4.09,.039,.128,.61,'888e81',M,lean=.462)
        light(0,1.9,3.91,color,5.,10.)
        block(0,0,1.44,1.05,1.4)
def triage(x,y,yaw):
    with s.frame(x,y,0,yaw):
        for dx in [-1,1]:
            b(dx*2.7,0,1.12,.164,7.5,2.13,canvas)
            b(dx*1.37,0,2.65,3.05,7.56,.139,canvaslight,roll=.38*dx)
            b(dx*2.71,0,.825,.186,7.52,.37,'bd7437')
            for k in range(5):
                y2=-3.65+k*1.82
                l((dx*2.84,y2,.09),(dx*2.84,y2,2.14),.071,'373f3c',M)
                l((dx*2.84,y2,2.14),(0,y2,3.28),.061,'343633',M)
                b(dx*2.782,y2+.64,1.52,.097,.907,.57,'273638',L)
            for j in [-1,1]:
                b(dx*1.92,j*3.72,1.13,1.66,.14,2.17,canvas)
                b(dx*.97,j*3.72,1.23,.143,.23,2.4,'474942',M)
            b(dx*.49,-.2,3.13,.94,.41,.048,'e4d9bf',roll=.38*dx)
            b(dx*.19,-.2,3.191,.391,1.76,.051,'d4cbc0',roll=.38*dx)
        b(0,3.74,2.32,3.31,.156,.556,'363f41')
        s.text('TRIAGE    /    02',0,3.846,2.32,2.87,.328,cyan,W)
        b(0,3.66,2.043,1.46,.294,.08,ice,G)
        b(0,0,.29,5.35,7.36,.48,'393e37')
        # A zipped centre panel segments the tent from the playable travel paths.
        b(0,0,1.45,2.21,7.18,2.28,'424941')
        for j in [-1,1]:
            b(0,j*3.62,1.19,.075,.118,2.12,'c7b895')
        light(0,4.32,2.28,'8ddad5',3.,6.8)
        block(0,0,5.63,7.57,2.92)
def fence(x,y,yaw,length):
    with s.frame(x,y,0,yaw):
        n=max(2,round(length/2.))
        for i in range(n+1):
            u=length*(i/n-.5)
            b(u,0,1.33,.063,.083,2.64,trim,M)
            b(u,0,.148,.29,.61,.292,tar,M)
            for m in [-1,1]:
                l((u,0,2.46),(u,.29*m,2.87),.027,'818488',M,6)
        for z in [.27,2.41]:b(0,0,z,length,.066,.072,'626569',M)
        for sign in [-1,1]:
            for i in range(-5,int(length/.278)+2):
                u=i*.278
                z0=max(0,-u/.56)
                z1=min(2.14,(length-u)/.56)
                if z1-z0<.04:continue
                l((sign*(u+z0*.56-length/2),0,.27+z0),(sign*(u+z1*.56-length/2),0,.27+z1),.012,'697376',M,4)
        for a in [-1,1]:
            b(0,a*.27,2.82,length,.031,.031,'85857d',M)
            b(0,a*.063,1.27,length,.029,.198,'c59533',P,roll=.063*a)
            for i in range(int(length/.35)): b((i+.49)*.35-length/2,a*.063,1.27-((i+.49)*.35-length/2)*.063*a,.171,.041,.197,tar,roll=.23)
        b(-length*.21,0,1.78,1.53,.216,.97,'893326',M)
        s.text('RESTRICTED',-length*.21,.116,1.86,1.267,.225,'f6e6c2',W)
        b(-length*.21,0,1.59,.97,.26,.097,'dfaa66')
        block(0,0,length,.26,2.46)
def underground(x,y,yaw):
    with s.frame(x,y,0,yaw):
        block(0,0,4.28,6.38,1.42)
        b(0,0,.054,4.23,6.31,.062,'0c1217')
        for j in range(12):
            k=j*.038
            b(0,2.79-j*.233,.109,3.76,.169,.045,(.48-k,.43-k*.82,.37-k*.71,1.),M)
        b(0,-3.13,.773,4.3,.31,1.43,'575f64',C)
        for a in [-1,1]:
            b(a*2,0,.72,.289,6.44,1.37,'626b6e',C)
            for j in range(-3,4):b(2*a,j,1.76,.062,.062,.87,'9f9d87',M)
            b(2*a,0,2.11,.088,6.49,.104,'828984',M)
            s.cyl(2*a,3,2.28,.104,4.54,'3d524e',M)
            s.ball(2*a,3,4.55,.223,.223,.253,cyan,G)
        b(0,3,3.52,4.39,.37,.83,'1a453f',M)
        s.text('METRO   /   E',0,3.193,3.48,3.59,.461,'dcf7d9',G)
        b(0,3,.83,4.22,.14,1.44,'514d4b','Shutter')
        for k in [-1,1]: b(0,3.12+k*.016,.96,4.23,.065,.213,'d1984a',roll=k*.24)
        light(0,3.5,3.1,'8ecfb4',3.31,6.23)
        for i in range(32):
            rx,ry=f(-1.86,1.83),f(-2.91,1.13)
            splinter(s,rx,ry,.079,f(.22,.63),f(.22,.57),f(.16,.84),'9d9186','Rubble',r)
def sink(x,y,yaw,large=False):
    with s.frame(x,y,.014,yaw):
        w=3.97 if large else 2.58
        block(0,0,w*1.64,3.7,1.45)
        for i in range(88):
            a=f(0,tau)
            u,v=f(.13,1.24),f(.36,1.19)
            x1,y1=cos(a)*w*u,sin(a)*2.52*v
            high=max(.01,1.47-abs(x1)*.25-abs(y1)*.38)
            splinter(s,x1,y1,.062,f(.17,1.08),f(.21,.76),high*f(.64,1.45),r.choice(['94918c','b2a08d','afa999','786963']),r.choice(['Debris','Cast','Stained','Rubble']),r)
        for i in range(4):
            u,v=f(-2,2),f(-1.19,1.19)
            b(u,v,1.,f(1.58,3.27),f(.63,1.12),f(.28,.44),'a48f79','Stained',yaw=f(-2.1,2.1),lean=f(-1.,1.),roll=f(-.384,.64))
        for i in range(14):
            u,v=f(-w,w),f(-1.43,1.43)
            l((u,v,.051),(u+f(-1.6,1.66),v+f(-1.55,1.3),f(.59,2.24)),.023,'673d29',M,5)
        for sign in [-1,1]:
            l((-w-.48,sign*.37,.81),(w*.31,sign*.37,1.411),.19,'7e6451','Corrode',12)
        if large:database['steam'].append([*xy(0,.98),1.081,0])


def checkpoints():
    # The angled terminals, not repeating prefabs, break the long street sightlines.
    for x,y,ang in [(-128,-72,.79),(64,-72,1.15),(128,0,-.85),(-64,72,1.83),(192,72,-.38)]:
        begin(x,y,'Incident  •  Last convoy')
        bus(.33,-.8,ang,x in (64,-64))
        flood(-5.14,4.09,pi-.32,'f5bc7d' if x!=128 else ice)
        arrows(3.16,3.12,0,.89)
        for i in range(4):
            cone(4.+.27*i,3.74-.77*i)
        finish('Convoy')
    for x,y,angle in [(-192,-72,-.81),(-64,0,.68),(64,72,-.32),(128,-144,.56),(-128,72,1.2),(0,-72,-1.23),(-64,-144,1.11),(192,-72,-.93)]:
        begin(x,y,'Incident  •  Subsidence')
        sink(-1,1,angle,x in (64,-64))
        flood(4.1,-3.,-.8,'ffc987')
        for j in range(5):cone(-3+j*1.51,-3.33+.15*j)
        if x<0:
            fence(0,6,.08,6.87)
        finish('Rupture')
    # Triage overflow
    begin(-160,-36,'01  •  Outside admissions')
    triage(-14,18.45,-.09)
    triage(19.26,13.79,.22)
    flood(4.13,15.2,1.6,ice)
    fence(-20.37,18.86,1.52,5.85)
    fence(18.65,24.02,-.12,5.19)
    arrows(1.17,23.16,pi,.81)
    finish('Intake')
    begin(160,-108,'03  •  Ticket area')
    underground(11.79,12.51,.01)
    flood(-13.61,12.83,.517,ice)
    fence(-16.75,20.08,.12,6.16)
    arrows(1.32,10.36,pi)
    finish('EastAccess')
    begin(-96,36,'04  •  Shelter')
    triage(0,-4,.12)
    flood(-10.66,20.82,1.54,warm)
    fence(-19.83,16.5,1.53,5.42)
    finish('CivicShelter')
    begin(-128,0,'04  •  Repairs')
    underground(1.,.66,-.41)
    flood(-4.78,-4.53,.68,'ffce84')
    finish('WestAccess')
    begin(-64,-72,'02  •  Civil defence')
    fence(-4.4,-.83,1.7,7.78)
    fence(4.36,-1.88,-1.58,8.63)
    truss(.04,1.62,8.64,4.34,'78663e')
    for a in [-1,1]:
        block(a*4.34,1.62,.42,.91,4.43)
        flood(3.126*a,-4,0.,'ffd58c')
    b(.04,1.62,4.66,7.19,.63,1.28,'342f2e',M)
    s.text('STOP     /     CONTROL',.04,1.97,4.66,6.31,.72,'f2784c',G)
    finish('Cordon')
    begin(0,72,'05  •  Sign collapse')
    fence(2.97,-3.66,-.12,5.43)
    with s.frame(-1.5,.11,0,-.62):
        block(0,0,6.31,2.62,1.7)
        b(0,0,.91,6.26,2.26,.15,'984033','Corrode',lean=-.52)
        for a in [-1,1]:
            s.tube((3.*a,1.29,.11),(3.*a,-1.65,1.89),.145,tar,M)
            for j in range(16):
                splinter(s,f(-2.31,2.1),a*f(.84,1.66),.024,.21,.25,.25,'a58156','Debris',r)
        for j in range(5):
            b(-2+j*.95,0,1.11,.68,1.39,.08,'e3af66',W,lean=-.52)
        light(0,1.5,1.29,'f59954',2.,5.8,'neon')
    finish('SignWreck')
    # A staffed line once stretched from the inland road to the south sea wall.
    begin(0,144,'05  •  South closure')
    bus(-2.5,0,.22)
    fence(4.13,.42,.55,5.7)
    flood(4.36,4.61,pi,'f6bb98')
    finish('LastStop')

