"""Quay, marine equipment and emergency transport. Mesh axes in city plan coordinates."""
from streets import *
from weathering import splinter
import random
r=random.Random(132)
rf=r.uniform
b=s.box
t=s.tube
off='d3ceb5'
boat_red='9b382b'
frost='89c7d5'
def knuckle(x,y,z,r=.19):
    s.cyl(x,y,z+.36,r,.71,'4c4235',M,12)
    s.cyl(x,y,z+.716,r*1.27,.127,'877155',M,14)
    s.cyl(x,y,z+.128,r*1.34,.181,'756653',M,12)
    s.cyl(x,y,z+.327,r*1.17,.156,'eaac43',P,14)
def rope(t,a,b,color,sag=.38,radius=.036,n=9):
    pt=a
    for i in range(1,n+1):
        f=i/n
        q=tuple((1-f)*u+f*v for u,v in zip(a,b))
        q=(q[0],q[1],q[2]-sag*4*f*(1-f))
        t.tube(pt,q,radius,color,P,6)
        pt=q
def truss(x,y,span,h,co):
    for j in [-1,1]:
        for k in [-1,1]:
            b(x+j*span*.5,y+k*.29,h*.5,.145,.165,h,co,M)
            for i in range(6):
                t((x+j*span*.5,y+k*.28,i*h/6),(x+j*span*.5,y-k*.28,(i+1)*h/6),.047,co,M,5)
        b(x+j*span*.5,y,.39,.47,.91,.78,'807965',C)
        b(x,y+j*.28,h,span+.14,.13,.157,co,M)
        b(x,y+j*.28,h+.76,span+.14,.13,.157,co,M)
        for i in range(12):
            u=x-span*.5+span*i/12
            t((u,y+j*.28,h+.76*(i%2)),(u+span/12,y+j*.28,h+.76*(1-i%2)),.053,co,M,6)
def tower(x,y,facing):
    with s.frame(x,y,0,facing):
        for j in [-1,1]:
            for k in [-1,1]:
                t((.66*j,.66*k,.06),(.35*j,.35*k,6.82),.082,'6a6356',M)
                for i in range(5):
                    w=.66-.062*i
                    t((w*j,w*k,i*1.36),((w-.062)*j,-(w-.062)*k,(i+1)*1.36),.036,'7a766a',M,5)
                    t((w*j,w*k,i*1.36),(-(w-.062)*j,(w-.062)*k,(i+1)*1.36),.036,'77705e',M,5)
        b(0,0,.22,1.52,1.52,.44,'8e8976',C)
        b(0,0,6.82,2.28,1.67,.19,tar,M)
        for j in [-1,0,1]:
            b(j*.68,-.19,7.54,.61,.33,1.04,'3a4347',M,lean=.48)
            for k in [-1,1]:
                b(j*.68,-.006-k*.104,7.48+k*.22,.48,.054,.36,ice,G,lean=.48)
        s.cyl(0,-.34,8.24,.089,.23,'ff432d',G,8)
        light(0,1.2,6.98,'a4cddf',8.21,15,'lamp')
        block(0,0,1.46,1.46,6.4)
def ring_float(x,y,z,facing):
    with s.frame(x,y,z,facing):
        for j in range(16):
            a=j*tau/16
            b(cos(a)*.39,0,sin(a)*.39,.167,.148,.14,'f05c28' if j%4 else off,roll=pi/2-a)
def moorings():
    begin(0,0,'Port  •  South quay')
    for i in range(-16,17):
        x=i*12
        if x==132:continue
        b(x,153,.28,12.03,1.42,.66,'70645a','Stained')
        b(x,154,-.267,12,1.27,1.22,'574739','Corrode')
        for j in [-1,1]:
            t((x+3.6*j,154.7,-.23),(x+3.6*j,155.14,-.23),.664,rubber,P,14)
            t((x+3.6*j,155.08,-.23),(x+3.6*j,155.19,-.23),.331,tar,M,14)
            knuckle(x+3.3*j,152.24,1.18)
        rope(s,(x-3.3,152.24,1.67),(x+3.3,152.24,1.67),'908468')
        if i%3==0:ring_float(x,151.37,.95,pi)
        if i%4==0:
            b(x+2,151.86,2.68,.137,.165,5.28,tar,M)
            b(x+2,151.86,5.44,.31,.31,.43,'ff7741',G)
            light(x+2,150.77,3.87,'f69b63',3.8,9.17)
    finish('Seawall')
    begin(128,144,'06  •  Ticket gate')
    truss(0,6.21,10.25,4.76,'6c7671')
    for a in [-1,1]:
        block(a*5.125,6.21,.51,.86,4.8)
        b(4.13*a,6.51,1.21,1.33,1.33,2.31,'729598',M)
        b(4.13*a,6.49,2.42,1.28,1.27,.088,'a5afab',M)
        s.cyl(4.13*a,6.57,2.65,.207,.39,'63e2b1','Beacon',12)
        block(4.13*a,6.5,1.32,1.32,2.51)
        ring_float(4.13*a,5.8,1.69,pi)
        t((4.52*a,6.23,4.74),(4.52*a,6.23,2.86),.033,tar,M)
        b(5.12*a,6.18,3.64,.42,.93,.63,'52606b',M)
        b(5.12*a,5.68,3.62,.387,.06,.42,ice,G)
        for j in range(7):
            b(a*(6.1+.88*j),6.75,.19,.55,.69,.36,'9e9a81',C)
            b(a*(6.1+.88*j),6.77,.389,.52,.61,.035,'e6b453',M)
    for j in range(2):
        b(0,6.05,1.17+j*.41,6.96,.127,.285,'dbc591',M)
        for i in range(-7,8):
            b(i*.434,6.04,1.17+j*.41,.249,.14,.283,'b53129',M,roll=-.52)
    for j in range(6):
        s.cyl((j-2.5)*1.04,6.21,5.23,.21,.22,'45ffb2','Beacon')
    for j in range(2):
        s.text('DEPARTURES',0,6.02 if j==0 else 6.44,5.17,5.3,.45,'d0f4ef',W,0 if j else pi)
    s.text('FERRY    06',0,-2.06,.071,5.5,1.14,'e6d9a7','Stripe',ground=True)
    for k in range(4):
        s.quad(0,1.42+k*.67,.067,3.,.22,'eddbb3','Stripe')
    block(0,6.05,7,.22,1.85)
    finish('LockMotor')
    # A covered walkway connects the quay and the breakwater, outside combat bounds.
    b(0,20.245,-.11,7.29,25.35,.346,'6a6e6b',M)
    for i in range(17):
        b(0,8.08+i*1.35,.068,7.1,.099,.079,dark,M)
        for a in [-1,1]:
            b(a*3.57,8.08+i*1.35,.65,.124,.11,1.31,trim,M)
            if i%3==0:b(a*3.57,8.08+i*1.35,1.46,.174,.171,.23,frost,W)
    for a in [-1,1]:
        b(a*3.57,19.21,1.34,.111,23.4,.092,'93988e',M)
    finish('Footbridge')
def dock_details():
    # base origin is the defence square
    for a in [-1,1]:
        for j in [-1,1]:
            tower(25*a,21*j,a*pi*.5+pi)
            for dx in [7,20]:
                knuckle(a*dx,j*22.02,.044,.269)
                block(a*dx,j*22.02,.53,.53,.88)
            ring_float(13*a,23.55*j,.89,pi if j>0 else 0)
            for k in range(10):
                s.quad(a*(5.58+k*2),j*22.96,.05,.93,.289,hazard,'Stripe',.38)
            for k in range(7):
                s.quad(a*26.91,j*(6.1+k*2.14),.052,.316,.98,hazard,'Stripe',-.39)
            for k in range(3):
                s.band(19.07*a,12*j,.093+k*.064,1.17-k*.14,.117,'776f56',P,25)
                s.cyl(19.07*a,12*j,.074+k*.061,.087,.13,'756950')
            for k in range(8):
                s.quad(a*rf(9,25),j*rf(8,22),.073,rf(.05,.52),rf(.046,.151),r.choice(['625e51','8f7e5a','61594c','655240']),P,rf(0,tau))
        b(0,23.46*a,3.33,9.53,.34,.52,'4e585a',M)
        for side in [-1,1]:
            b(4.74*side,23.46*a,1.64,.17,.19,3.34,'5e6769',M)
            b(4.74*side,23.46*a,3.77,.28,.28,.32,'ff4627',G)
            block(4.74*side,23.46*a,.2,.2,3.32)
        s.text('ACCESS   %02d'%(1 if a<0 else 3),0,23.22*a,3.34,4,.31,'ff8c39',W,pi if a>0 else 0)
        for i in range(7):
            x=a*(11.22+i*1.76)
            s.quad(x,.01,.053,.79,.192,hazard,'Stripe')
        for j in range(2):
            y=6.11*a
            knuckle(a*21.1,y+j*1.31,.05,.27)
            block(a*21.1,y+j*1.31,.57,.57,.94)
        # Guidance dots in the central ring and two flare stacks.
        for j in range(5):
            ang=pi*.25+j*pi/8
            b(7.31*a*cos(ang),7.31*a*sin(ang),.066,.46,.085,.074,'aeeae3',W,yaw=pi*.5-ang)
        t((8.58*a,-11.2*a,.01),(8.58*a,-11.2*a,.91),.123,red,M)
        s.cyl(8.58*a,-11.2*a,1.01,.101,.251,'ff512e',G)
        light(8.58*a,-11.2*a,1.28,'ff3930',2.94,6.35,'fire')
        database['steam'].append([*xy(8.58*a,-11.2*a),1.1,2])
    finish('BreakwaterEquipment')


def ferry():
    # A working harbour launch, on a single origin for animated approach.
    begin(109,181.5,'06  •  Relief boat')
    with s.frame(0,0,0,pi/2):
        def skin(w,d,z):
            return [(x*w,y*d,z) for x,y in [(-1,-.84),(-.84,-1.),(.84,-1),(1,-.84),(1,.40),(.84,.74),(.47,.93),(0,1),(-.47,.93),(-.84,.74),(-1,.4)]]
        s.loft([skin(3.11,12.3,-1.7),skin(3.69,13.5,-.27),skin(3.78,13.79,1.56)],'a94737',M)
        for z in [.68,1.48]:
            s.loft([skin(3.86,13.88,z),skin(3.86,13.88,z+.12)],'e8d8b5' if z>.8 else tar,M)
        s.loft([skin(3.41,13.38,1.64),skin(3.41,13.38,1.75)],'7e857b','Plate')
        for a in (-1,1):
            for j in range(-9,8,2):
                s.tube((3.63*a,j,.45),(3.96*a,j,.45),.486,tar,P,14)
                s.tube((3.93*a,j,.45),(4.01*a,j,.45),.235,dark,M,12)
                b(3.73*a,j,1.06,.125,.112,1.39,tar,M)
                b(3.42*a,j,2.19,.067,.067,1.14,trim,M)
            for z in [2.25,2.69]: b(3.42*a,-.86,z,.07,16.61,.069,off,M)
            ring_float(3.48*a,1.18,2.32,a*pi/2)
            for y in [-6.3,-1.1,3.3]:knuckle(2.85*a,y,1.74,.15)
            b(2.18*a,1.5,3.93,.093,5.54,1.38,'5b828d',L)
            for k in range(-2,4):b(2.23*a,1.25+k*.91,4.14,.089,.118,1.59,'c9c0a8',M)
            b(a*1.67,-4.85,3.45,.869,1.34,3.61,'ad4c32',M)
            b(a*1.67,-4.85,5.24,.891,1.37,.37,dark,M)
            for k in range(3):b(a*1.67,-4.85,4.48+k*.174,.903,1.376,.075,off,M)
            b(1.9*a,-8.38,2.19,1.46,2.96,1.02,'586d62',M)
            for k in [-1,0,1]: b(1.9*a,-8.38+k,2.22,1.55,.08,1.08,'292f32')
            b(2.26*a,4.71,5.31,.173,.17,.45,'ff493a' if a>0 else '54ffcc',G)
        b(0,1.48,2.81,4.31,6.82,2.13,off,M)
        b(0,1.48,4.23,4.34,6.77,1.29,'2a4e55',L)
        for a in [-1,1]:
            b(0,1.48+3.41*a,4.33,4.33,.093,.72,'f7cc82',W)
            for j in range(-2,3): b(j*1.054,1.48+3.47*a,4.29,.104,.113,1.39,off,M)
            s.text('HARBOR    06',2.17*a,.99,3.09,4.17,.638,'4e6061',P,a*pi*.5)
        b(0,1.48,4.98,4.95,7.22,.27,'bdb3a4',M)
        s.cyl(0,1.22,7.12,.097,4.36,'777c78',M,10,.057)
        b(0,1.22,8.14,3.84,.117,.147,trim,M)
        for a in [-1,1]:
            s.cyl(1.66*a,1.22,8.34,.11,.32,'ff543c',G)
            s.tube((0,1.22,9.22),(1.94*a,1.22,5.13),.029,tar,M)
        b(0,4.2,5.36,2.78,.425,.43,'36434a',M)
        b(0,4.416,5.37,2.33,.046,.21,ice,G)
        for a in [-1,1]:
            b(a*.94,9.01,2.04,.454,.51,.58,trim,M)
            s.cyl(a*.94,9.01,2.42,.183,.28,'d0f6f0',G)
        for j in range(3):s.band(0,-7.68,1.823+j*.093,1.21-j*.18,.129,'caa465')
    finish('RescueBoat')

def gantry():
    begin(128,211,'06  •  Breakwater')
    for a in [-1,1]:
        for side in [-1,1]:
            with s.frame(a*34,11*side,0,pi*.5):
                for j in [-1,1]:
                    b(5.56*j,0,1.83,.63,.63,5.84,'84562c','Corrode')
                    b(5.56*j,0,4.81,.9,.9,.26,hazard,M)
                b(0,0,3.19,11,.16,1.34,'63472f','Corrode')
                b(0,0,4.33,11,.16,.13,'956b42',M)
    finish('OuterWorks')

