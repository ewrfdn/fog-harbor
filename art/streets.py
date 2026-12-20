"""Fog Harbour streetscape, all dimensions and pivots in metres."""
from studio import *
import streetscape as _dress
from vehicles import fabricate as _motor_pool
random.seed(281061)
pick=random.choice
rf=random.uniform
dark='20252b'
tar='292e36'
rubber='16171b'
trim='98a0a0'
chalk='e5e0cc'
hazard='e59e32'
oxide='853e2d'
red='ae262a'
warm='ffbf76'
ice='9ae2ff'
cyan='4dffdb'
M='Steel'
G='Glow'
W='Weak'
L='Glass'
C='Cast'
P='Paint'
s=Sculpture()
objects={}
database={'barriers':[],'lights':[],'exits':[],'gears':[],'supplies':[],'rooms':[],'steam':[],'start':[0,0]}
coll='Town'
base=(0,0)
def begin(x,y,name):
    global base,coll
    base=(x,y)
    coll=name
def finish(name,z=0):
    o=s.build(name,(*base,z),coll=coll)
    s.__init__()
    return o
def xy(x,y):
    a,b,h=s.at(x,y,0)
    return round(a+base[0],3),round(b+base[1],3)
def block(x,y,w,d,height=2,rot=0):
    a,b=xy(x,y)
    angle=atan2(s.pose[4],s.pose[3])+rot
    database['barriers'].append([a,b,round(w,3),round(d,3),round(angle,4),height])
def light(x,y,z,co,power=3,r=8,kind='steady'):
    a,b=xy(x,y)
    database['lights'].append([a,b,z,co,power,r,kind])
def gear(i,x,y):
    database['gears'].append([i,*xy(x,y)])
def supply(x,y,kind=0):
    database['supplies'].append([kind,*xy(x,y)])
def inst(name,fn,x,y,z=0,rot=0):
    a,b,h=s.at(x,y,z)
    yaw=atan2(s.pose[4],s.pose[3])+rot
    pos=(a+base[0],b+base[1],h)
    if name in objects:
        return place(bpy.data.objects.new(name,objects[name]),pos,yaw,coll=coll)
    t=Sculpture()
    fn(t)
    o=t.build(name,pos,yaw,coll=coll)
    objects[name]=o.data
    return o

def panel(t,x,y,z,w,h,col,coat='Paint'):
    t.poly([(x-w/2,y,z-h/2),(x-w/2,y,z+h/2),(x+w/2,y,z+h/2),(x+w/2,y,z-h/2)],col,coat)
def shape(x,y,z,w,d,q):
    return [(x+a,y+b,z) for a,b in [(-w+q,-d),(w-q,-d),(w,-d+q),(w,d-q),(w-q,d),(-w+q,d),(-w,d-q),(-w,-d+q)]]
def automobile(t,model,color,crash):
    # Preserve seeded layout draws: the glass shades and all 17 original
    # damage marks feed the new profiles while detail uses its own stream.
    shades=[]
    marks=[]
    if model in ('Rescue','Van','Tram'):
        shades=[pick(['293940','131b23','233440']) for _ in range(18 if model=='Tram' else 2)]
    elif crash:
        marks=[(rf(-.72,.72),rf(-1,1),rf(.02,.09),rf(.05,.28),rf(0,pi)) for _ in range(17)]
    _motor_pool(t,model,color,crash,shades,marks)

palette=['6b8179','8d9596','394c6a','68322a','b8b5a9','4a555a','60433d','403944']
def car(x,y,angle,model='Sedan',crash=0,col=None):
    color=col or {'Patrol':'273040','Cab':'d19a37','Van':'72818c','Rescue':'e0dfd6','Tram':'92302e'}.get(model,pick(palette))
    with s.frame(x,y,0,angle):
        inst(model+'_'+color+'_'+str(crash),lambda t:automobile(t,model,color,crash),0,0,.03)
        _dress.spill(s,*xy(0,0),xy,model,crash)
        bus=model=='Tram'
        van=model in ['Rescue','Van']
        block(0,0,2.43 if bus else (2.1 if van else 1.90),11.55 if bus else (5.88 if van else 4.75),2.3 if van or bus else 1.50)
        if model in ['Patrol','Rescue']:
            light(-.67,1.47 if van else .112,2.81 if van else 2.02,'ff1832',5.6,6.25,'red')
            light(.67,1.47 if van else .112,2.81 if van else 2.02,'176cff',6.5,6.25,'blue')
        if crash==1:
            light(0,6.72 if bus else (3.89 if van else 3.35),1.02,'ffe9b7',2.3,5.2,'headlamp')
        elif crash==2: fire(0,2.49 if van else 1.99,1.09)
        for i in range(2):
            litter(rf(-2,2),rf(-3,3),8)


_clusters=[]
def _rng_at(x,y,tag=0):
    return random.Random(_dress.detail_seed(*xy(x,y),tag))

def _scatter_kerb(x,y,n,rng):
    if n not in (14,16) or rng.random()>.236:return
    if n==16:
        if abs(y)>25 or abs(abs(y)-17.8)<1.85:return
        x=math.copysign(25.09,x)
        rot=pi*.5
    else:
        if abs(x)>18.7 or abs(abs(x)-11)<1.50:return
        y=math.copysign(29.04,y)
        rot=0
    sx,sy=xy(x,y)
    if any((ux-sx)**2+(uy-sy)**2<5.95 for ux,uy in _clusters):return
    k=rng.randrange(7)
    _clusters.append((sx,sy))
    inst('Gutter_'+str(k),lambda t:_dress.kerb_cluster(t,k),x,y,.054,rot+rng.uniform(-.169,.169))

def litter(x,y,num=24):
    rng=_rng_at(x,y,404)
    _scatter_kerb(x,y,num,rng)
    for i in range(num):
        u,v=x+rf(-1.65,1.65),y+rf(-1.2,1.2)
        r=rf(.045,.28)
        z=_dress.plane_height(*xy(u,v))+rf(0,.009)
        _dress.street_paper(s,u,v,z,r,r*rf(.6,1.6),pick(['907c62','665644','817469','857c69','443c30','39312c','aa9984','676364']),rf(-pi,pi),rng)

def stain(x,y,sc=1):
    with s.frame(x,y,_dress.plane_height(*xy(x,y))+.003,rf(-pi,pi)):
        for i in range(14):
            radius=(.79 if i==0 else rf(.018,.26))*sc
            a,b=(0,0) if i==0 else (rf(-1,1)*sc,rf(-1,1.6)*sc)
            s.poly([(a+cos(t*tau/9)*radius*rf(.86,1.15),b+sin(t*tau/9)*radius*1.27*rf(.8,1.22),i*.0006) for t in range(9)],pick(['500e13','461015','330d10']),'Blood')
def fire(x,y,z):
    light(x,y,z+1,'ff5c17',8.6,7,'fire')
    database['steam'].append([*xy(x,y),z,1])
def drum(x,y,burn=False):
    with s.frame(x,y):
        _dress.turned_barrel(s,burn)
    if burn:fire(x,y,1)
    block(x,y,.63,.63,1)
def garbage(x,y,a=0):
    with s.frame(x,y,0,a):
        bags=[(rf(-1.6,1.6),rf(.92,1.39),rf(.18,.41),pick([dark,'313335','22262a'])) for _ in range(4)]
        _dress.skip(s,_rng_at(0,0,83),bags)
        block(0,0,2.1,1.33,1.34)
        litter(0,1.3)
def hydrant(x,y):
    block(x,y,.315,.305,1.075)
    s.cyl(x,y,.485,.16,.85,red,M)
    s.ball(x,y,.917,.167,.167,.14,red,M)
    for h in [.18,.78,.9]:s.cyl(x,y,h,.192,.05,'7a3228',M)
    s.tube((x-.27,y,.63),(x+.27,y,.63),.088,trim,M)
    s.cyl(x,y,1.057,.043,.055,trim,M,6)
def barrier(x,y,rot=0,w=3.15):
    with s.frame(x,y,0,rot):
        s.loft([shape(0,0,z,w*.5,d,.068) for z,d in [(.05,.38),(.31,.36),(.56,.18),(1.0,.14)]],'d3d0ca',C)
        s.box(0,0,.822,w-.019,.392,.271,'252525')
        count=max(1,round(w/.446))
        for i in range(count):
            u=-w*.5+(i+.5)*w/count
            for side in (-1,1):
                s.poly([(u+q,.199*side,.822+z) for q,z in ((-.035,-.131),(.165,-.131),(.034,.132),(-.162,.132))],hazard)
        for a in [-1,1]:
            s.box((w*.5-.22)*a,0,1.048,.17,.16,.087,'f9a64e',W)
        _dress.jersey(s,w,_rng_at(0,0,811))
        block(0,0,w,.65,1.08)
def cone(x,y):
    h=_dress.plane_height(*xy(x,y))
    s.box(x,y,h+.035,.465,.465,.078,'24262a')
    s.cyl(x,y,h+.387,.195,.641,'db551b',P,10,.032)
    s.cyl(x,y,h+.483,.109,.101,'e8e1d4',P,10,.082)
    s.cyl(x,y,h+.324,.141,.054,'e2dac7',P,10,.131)
    s.cyl(x,y,h+.711,.033,.008,'5f3423',P,10)
def tape(x,y,angle=0,w=3.3):
    with s.frame(x,y,0,angle):
        for i in [-1,1]:
            s.cyl(i*w/2,0,.655,.047,1.25,trim,M)
            s.cyl(i*w/2,0,.12,.27,.17,dark)
        for i in [-1,1]:_dress.tape_strip(s,w,i,_rng_at(0,0,453))
        block(0,0,w,.16,1.13)
def boxpile(x,y,yaw=0):
    with s.frame(x,y,0,yaw):
        rng=_rng_at(0,0,482)
        for i,j,k in [(-.53,-.68,0),(.53,-.68,0),(0,-.68,1),(.3,.37,0)]:
            with s.frame(i,j,k*.973+.538,rng.uniform(-.041,.037)):
                _dress.crate(s,pick(['776148','635241','87705c']),rng)
        block(0,-.14,1.97,1.99,1.8)
def cargo(x,y,yaw=0,color='844131'):
    with s.frame(x,y,0,yaw):
        _dress.freight(s,color,_rng_at(0,0,942))
        block(0,0,6.06,2.5,2.78)
def bench(x,y,rot=0):
    with s.frame(x,y,0,rot):
        _dress.bench(s,_rng_at(0,0,193))
        block(0,0,2.34,.61,1.28)
def railing(x,y,yaw=0,w=6):
    with s.frame(x,y,0,yaw):
        _dress.damaged_rail(s,w,_rng_at(0,0,127))
        block(0,0,w,.16,1.38)
def leafless(t,rng=random,variant=0):
    # Storm-broken plane trees. Keep the profile tapered along the full length,
    # attach little clumps of autumn leaves directly to the twig segments.
    radial=rng.uniform
    twig=random.Random(9258+variant*97)
    profile=[(0,0,0,.242,.224),(-.039,.018,.363,.201,.171),(-.045,0,1.64,.158,.143),(.107,0,3.24,.107,.097),(.22,.13,4.36,.065,.061),(-.1,0,5.8,.026,.027)]
    if variant==1:profile=profile[:-1]
    t.hull(profile,'554638',P,8)
    for j in range(5):
        a=tau*j/5.
        t.tube((0,0,.319),(.45*cos(a),.413*sin(a),.049),.109,'514334',P,5,.035)
    for j in range(3):
        t.tube((0,0,.72+j*.641),(.197*cos(j*2.5),.214*sin(j*2.5),.861+j*.647),.073,'4e3f34',P,5,.039)
    for i in range(9):
        a=2.4*i
        start=(max(0,i-2)*.026,max(0,i-5)*.024,1.55+i*.34)
        dx,dy=radial(.69,1.49)*cos(a),radial(.85,1.5)*sin(a)
        x,y,z=dx,dy,2.7+i*.34
        tip=(x*1.44,y*1.46,z+radial(.65,1.39))
        broken=variant==1 and i in (0,3,6,7,8)
        if broken:
            t.tube(start,(x*.41,y*.41,z-.49),.085,'594635',P,6,.057)
            t.tube((x*.41,y*.41,z-.49),(x*.461,y*.461,z-.426),.062,'b59a75',P,5,.013)
            continue
        t.tube(start,(x,y,z),.088,'594633',P,6,.046)
        t.tube((x,y,z),tip,.048,'574333',P,5,.012)
        for j in range(3):
            b=a+radial(-1.5,1.5)
            end=(x+.65*cos(b),y+.68*sin(b),z+radial(.45,1.17))
            t.tube((x,y,z),end,.031,'513d31',P,5,.008)
            for k in range(8):
                stem_x,stem_y,height=radial(-.45,.45),radial(-.45,.45),radial(-.25,.22)
                shade=rng.choice(['74452d','866827','725f30','af7235','604b21'])
                if variant==1 and k%3:continue
                if variant==2:shade=twig.choice(['9b622c','a8642d','78482b','bb7f31'])
                root=Vector((x,y,z)).lerp(Vector(end),.42+.072*k)
                inv=Vector((stem_x,stem_y,height)).normalized()
                h=twig.uniform(.166,.329)
                wing=Vector((-inv.y,inv.x,.21)).normalized()*.087
                stem=root+inv*h*.463
                t.poly([tuple(root),tuple(stem+wing),tuple(root+inv*h),tuple(stem-wing)],shade,P)
def tree(x,y,grate=True):
    rng=_rng_at(x,y,774)
    variant=0 if 'PlaneTree' not in objects else rng.randrange(3)
    if variant:
        key=('PlaneTree','StormTree','AutumnPlane')[variant]
        inst(key,lambda t:leafless(t,random.Random(4632+variant),variant),x,y,0,rf(-pi,pi))
    else:inst('PlaneTree',leafless,x,y,0,rf(-pi,pi))
    if grate:
        s.quad(x,y,.065,1.24,1.24,tar,M)
        for i in range(-4,5):s.quad(x+i*.127,y,.071,.055,1.22,'4c4b47',M)
        for i in (-1,1):
            s.quad(x,y+i*.556,.074,1.228,.069,'6b6156',M)
            s.quad(x+i*.572,y,.074,.069,1.197,'6b6156',M)
    for i in range(18):
        dx,dy=x+rf(-1.64,1.64),y+rf(-1.4,1.4)
        col=pick(['946334','89713f','604329'])
        with s.frame(dx,dy,.085+i*.00034,rf(-pi,pi)):
            s.poly([(-.121,0,0),(-.024,-.046,.014),(.068,-.063,.003),(.091,.006,.006),(.037,.044,0),(-.061,.048,.007)],col,P)
    block(x,y,.4,.4,2)
def lamp(x,y,a=0,color='ffbb7e',traffic=False):
    with s.frame(x,y,0,a):
        block(0,0,.307,.307,5.53)
        s.cyl(0,0,2.78,.095,5.54,'42474c',M,8,.062)
        s.cyl(0,0,.5,.21,1,'393d41',M,8,.165)
        s.tube((0,0,5.2),(0,.64,5.76),.083,trim,M)
        s.tube((0,.64,5.76),(0,1.9,5.87),.066,trim,M)
        s.box(0,1.97,5.86,.49,.95,.19,'42484b',M)
        s.box(0,1.97,5.727,.41,.749,.12,color,G)
        s.box(0,0,1.08,.27,.27,.14,hazard)
        light(0,2,5.46,color,6,11.4,'lamp')
        _dress.signal_detail(s,traffic,_rng_at(0,0,904))
        if traffic:
            s.tube((0,0,4.75),(0,4.9,4.75),.075,'6e7578',M)
            s.box(0,4.6,4.125,.49,.48,1.30,'343538',M)
            for i in [-1,0,1]:
                s.tube((-.285,4.6,4.125+.374*i),(.285,4.6,4.125+.374*i),.157,'ff2820' if i==1 else dark,G if i==1 else P)
            sx,sy=xy(0,0)
            avenue=['W QUAY','MERCY','MARKET','CIVIC','RELAY','BASIN','E QUAY'][round(sx/64)+3]
            s.box(0,.83,3.62,.109,1.95,.424,'296356')
            s.text(avenue,.062,.83,3.62,1.612,.277,chalk,W,pi*.5)
def manhole(x,y,steam=False):
    s.cyl(x,y,.018,.528,.033,'292e32',M,22)
    for j in [.18,.29,.39,.49]:s.band(x,y,.036,j,.028,'535453',M,24)
    for j in [-1,0,1]:s.quad(x+j*.18,y,.037,.036,.81,'11161a')
    if steam:database['steam'].append([*xy(x,y),.045,0])

