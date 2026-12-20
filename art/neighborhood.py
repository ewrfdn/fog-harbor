"""Small neighbourhood surfaces and fittings for the five central blocks.

Call from city.suburb() just after gas(), court(), or fountain(0, 8.6).
All coordinates are local to a lot. No object, anchor, light, or collision records
are emitted here. The caller batches these faces with the rest of the lot.
"""
from math import sin, cos, pi, tau, hypot
from random import Random
from streets import s, paint
from streetscape import street_paper

b=s.box
P,M,C,R='Paint','Steel','Cast','Corrode'
iron='343a40'
slate='616b6e'
zinc='8e9593'
black='1d2126'
cream='cbc4a8'
amber='d79035'


def _pipe(points,r,col=iron,mat=M,n=4):
    for start,end in zip(points,points[1:]):
        s.tube(start,end,r,col,mat,n)


def _face(x,y,z,w,h,col,mat=P):
    s.poly([(x-w*.5,y,z-h*.5),(x-w*.5,y,z+h*.5),
            (x+w*.5,y,z+h*.5),(x+w*.5,y,z-h*.5)],col,mat)


def _patch(x,y,z,rx,ry,col,rand,mat=P,n=7):
    # Fan triangles allow ragged, non-convex borders without long thin slivers.
    vertices=[(x,y,z)]
    for k in range(n):
        a=tau*k/n
        r=rand.uniform(.65,1.15)
        vertices.append((x+rx*cos(a)*r,y+ry*sin(a)*r,z))
    s.add(vertices,[(0,k+1,(k+1)%n+1) for k in range(n)],col,mat)


def _stripe(a,b,z,width,col,mat=P,end=None):
    x,y=a
    u,v=b
    inv=.5/hypot(u-x,v-y)
    dx,dy=(y-v)*inv,(u-x)*inv
    w=width if end is None else end
    s.poly([(x-dx*width,y-dy*width,z),(u-dx*w,v-dy*w,z),
            (u+dx*w,v+dy*w,z),(x+dx*width,y+dy*width,z)],col,mat)


def _scraps(x,y,z,r,count,rand):
    for k in range(count):
        a=rand.uniform(-pi,pi)
        t=rand.random()**.65*r
        w=rand.uniform(.062,.24)
        street_paper(s,x+t*cos(a),y+t*.68*sin(a),z+.0009*k,
                     w,w*.72,rand.choice(('84684f','6a6760','656151','b1aa93')),a,rand)


def _pump(side,j,ruined,rand):
    x,y=side*7,9+j*2.46
    col=rand.choice(('90362f','923b31','954135')) if not ruined else '694b3a'
    # Original glass strip ends at x=±0.7. Attach one pump face per lane.
    for k in (-1,1):
        with s.frame(x,y,0,k*pi*.5):
            _face(0,.708,1.89,.754,.204,'101d20')
            _face(-.089,.712,1.897,.467,.119,'233a38')
            for a in range(3):
                _face(-.233+.145*a,.718,1.895,.069,.061,
                      'c5d6a5' if not ruined else '646f66','Weak' if not ruined and k*j==1 else P)
            _face(.246,.718,1.888,.093,.063,'d06432')
            # Card reader and keypad in the painted lower shell.
            _face(-.106,.695,1.582,.392,.158,'2c3236',M)
            _face(-.106,.697,1.605,.249,.023,black)
            _face(.243,.698,1.58,.115,.118,'a5997f')
            _face(0,.681,1.17,.853,.449,col,R if ruined else M)
            for a in range(3):
                _face(-.084,.686,.79+a*.046,.488,.022,'292a29',M)
            _face(.317,.683,1.179,.12,.356,'bf9051')
            _face(-.217,.685,1.256,.237,.096,cream)
            # The hose stays within the concrete island's collision footprint.
            curve=[(-.444,.704,1.65),(-.558,.824,1.12),(-.536,.918,.716),
                   (-.273,.979,.543),(.142,.978,.566),(.394,.913,.761),(.406,.824,1.156)]
            _pipe(curve,.043,black,P,5)
            _face(.405,.704,1.346,.113,.291,'383636')
            _pipe([(.406,.824,1.128),(.386,.827,1.399),(.333,.755,1.471)],.063,
                  '47685f' if k==1 else 'b5663b',M)
            _pipe([(.376,.819,1.23),(.242,.864,1.236),(.239,.864,1.372),
                   (.375,.82,1.419)],.022,zinc,M,3)
            _pipe([(.339,.76,1.472),(.353,.731,1.581),(.353,.696,1.581)],.028,zinc)
    b(x,y,2.168,1.421,1.028,.073,'66473a' if ruined else '7a7f7c',M)
    with s.frame(x,y,0,0 if j>0 else pi):
        _face(0,.499,1.832,1.22,.458,cream)
        _face(0,.503,1.938,1.157,.103,'bf5433')
        _face(-.177,.507,1.767,.67,.093,iron)
        _face(.401,.507,1.767,.16,.101,amber)
        _face(0,.476,1.002,1.139,.709,'a26b51' if ruined else '9e4634',R)
        for xx in (-.52,.52):
            _face(xx,.479,.996,.036,.61,iron)


def _station_base(ruined,rand):
    for side in (-1,1):
        x=side*7
        for j in (-1,1):
            _pump(side,j,ruined,rand)
            with s.frame(x,9,0,0 if j>0 else pi):
                # Rubber wheel stop and two bollards on the existing island.
                b(0,4.119,.533,1.92,.225,.172,'343839',P)
                for k in (-1,1):
                    s.cyl(k*.906,4.482,.873,.086,.86,'aa773e',M,6)
                    s.cyl(k*.906,4.482,1.189,.094,.122,'383e3f',P,6)
                    s.cyl(k*.906,4.482,.482,.173,.08,'595a54',M,6)
                    s.quad(k*.68,4.115,.623,.32,.216,'d4ac67')
                s.quad(0,3.419,.451,2.01,.154,'bb8e51','Stripe')
                for k in (-1,1):
                    s.quad(k*1.178,2.53,.45,.105,4.581,'cba968','Stripe')
                for n in range(4):
                    s.quad((n-1.5)*.559,3.811,.452,.224,.43,'3a3934',P,-.31)
            for k in (-1,1):
                # Direction chevrons are worn through on the southern station.
                off=side*(7+k*1.84)
                s.quad(off,9+4.13*j,.062,.101,1.672,'a2916e','Stripe')
                s.quad(off+.186*side,9+4.902*j,.064,.578,.095,'b49d77','Stripe')
            for i in range(2+(1 if ruined else 0)):
                rx=rand.uniform(.21,.67)
                _patch(x-side*rand.uniform(2.1,3.84),9+j*rand.uniform(1.6,3.9),
                       .061+i*.0014,rx,rx*1.37,'20292c',rand,'Standing',9)
        # Concrete skirt, bottom impact protection and drainage riser.
        b(x,9,.816,.71,.639,.731,'858378','Stained')
        b(x,9,1.109,.737,.653,.162,amber,M)
        b(x,9,1.334,.677,.643,.131,black,P)
        b(x,9,4.47,.819,.65,.54,'655349' if ruined else '657077',M)
        b(x-.523*side,9,2.608,.164,.169,4.319,slate if not ruined else '945638',M)
        for h in (.71,2.32,3.89):
            b(x-.442*side,9,h,.355,.219,.084,iron,M)
        for k in (-1,1):
            _pipe([(x,9,3.34),(x+1.49*k,9,4.575)],.091,'686b67',M,4)
        # Extinguisher and hose on the outer side of the column.
        s.cyl(x+.486*side,9,.992,.144,.81,'a63c2c',M,8)
        s.cyl(x+.486*side,9,1.435,.146,.112,'b34331',M,8,.057)
        s.cyl(x+.486*side,9,1.183,.148,.159,cream,P,8)
        b(x+.486*side,9,1.542,.129,.317,.095,iron,M)
        _pipe([(x+.486*side,9,1.546),(x+.525*side,9.26,1.397),
               (x+.525*side,9.264,1.061)],.028,black,P)
    for x in (-4.95,-3.23,3.68,5.29):
        off=rand.uniform(-.13,.13)
        for y in (4.32,9.12,13.41):
            s.quad(x+off,y,.058,.179,rand.uniform(2.22,4.079),'34312f','RubberMark',off*.22)
    for x,y in ((-4.77,2.91),(8.91,10.64),(4.81,16.61)):
        _scraps(x,y,.077,1.19,6 if ruined else 4,rand)

def _sheet(x,y,w,d,col,mat,rand,torn=False):
    # A folded metal panel with an overlapping high seam and two shallow ribs.
    # The subsided bay ends in a buckled, irregular edge above the torn rafters.
    profile=[(0,.013),(.025,.058),(.059,.058),(.082,.013),(.31,.013),
             (.339,.038),(.378,.013),(.647,.013),(.68,.036),(.715,.013),
             (.972,.013),(1,.051)]
    tilt=rand.uniform(-.016,.014)
    verts=[]
    rows=4 if torn else 2
    for v in range(rows):
        depth=v/(rows-1)
        for i,(u,h) in enumerate(profile):
            yy=y+d*depth
            zz=5.755+h+tilt*u
            if torn:
                yy+=rand.uniform(-.39,.12) if v==rows-1 else 0
                bend=max(0,depth-.27)
                zz+=bend*bend*(.191+.626*u)+rand.uniform(-.14,.14)*bend
            verts.append((x+u*w,yy,zz))
    n=len(profile)
    faces=[(i,i+1,i+n+1,i+n) for i in range(n*(rows-1)) if i%n!=n-1]
    s.add(verts,faces,col,mat)
    if torn:
        s.add(verts,[f[::-1] for f in faces],'744734',R)
        return
    # Rust streaks taper along the flat troughs, following each sheet's tilt.
    # A separate stream keeps the layout and crumple profile reproducible.
    wear=Random(round(50003*x+d*53+y*37))
    for k in range(wear.randrange(4,9) if mat==R else wear.randrange(1,4)):
        u=wear.choice((.159,.498,.816))
        u+=wear.uniform(-.041,.053)
        v=wear.uniform(.015,.776)
        width=wear.uniform(.011,.045)
        height=wear.uniform(.041,.187)
        patch=[(u-width*.51,v),(u+width,v+height*.13),(u+width*.33,v+height*.68),
               (u,v+height),(u-width*.67,v+height*.53)]
        tint=wear.choice(('6f4434','563628','905c38','a26d3e')) if mat==R else wear.choice(('715747','5c5c55','4f5352'))
        s.poly([(x+a*w,y+t*d,5.772+tilt*a+.0005*k) for a,t in patch],tint,P)


def _plant(x,y,ruined):
    with s.frame(x,y,5.824):
        for j in (-1,1):
            b(1.03*j,0,.08,.148,1.846,.18,iron,M)
        b(0,0,.528,2.325,1.514,.741,'73665c' if ruined else '9a9c91',R if ruined else M)
        b(0,0,.939,2.433,1.527,.108,slate,M)
        for i in (-1,1):
            s.cyl(.553*i,0,1.009,.427,.051,'272824',M,10)
            s.band(.553*i,0,1.04,.456,.056,'858270',M,12)
            for k in range(-2,3):
                b(.553*i+.149*k,0,1.065,.029,.728,.042,slate,M)
        for k in range(4):
            _face(0,.765,.381+k*.111,1.977,.066,'272c31')
        _pipe([(1.173,-.28,.39),(1.63,-.28,.396),(1.63,-.28,.068),
               (1.63,1.917,.068)],.071,'494d4a',M)
        b(1.63,1.972,.061,.473,.247,.242,iron,M)


def _roof(ruined,rand):
    # Original deck top is 5.585. The membrane sits underneath the corrugated
    # panels. Keeping the red edge and NOVA fascia preserves the street profile.
    s.quad(0,0,5.594,19.341,12.69,'363638' if ruined else '444b50','Stained')
    for k in (-1,1):
        b(k*9.564,0,5.716,.167,12.618,.244,'704535' if ruined else slate,R if ruined else M)
        b(0,k*6.24,5.724,18.992,.173,.264,'7d4937' if ruined else '7f8280',R if ruined else M)
        # Interior beams and supporting plates. Keep lights and branding clear.
        b(0,k*4.93,4.701,18.91,.171,.146,'6b5e52' if ruined else '868885',M)
        b(k*7,0,4.69,.24,12.33,.168,slate,M)
        b(k*7,0,4.501,4.131,.378,.213,iron,M)
        for j in (-1,1):
            b(k*6.11,3*j,4.701,.417,1.87,.146,slate,M)
            working=not ruined or (k*j<0)
            b(k*6.11,3*j,4.612,.318,1.61,.054,'b6dfea' if working else '635e58',
              'Weak' if working else M)
            if not working:
                _pipe([(k*6.263,3*j,4.56),(k*6.17,3*j+.247,4.114),
                       (k*6.311,3*j+.351,3.861)],.031,black,P,3)
    for n in range(4):
        y=-6.13+n*4.079
        b(0,y,5.682,18.941,.102,.152,slate if not ruined else '654332',M)
    # Herringbone of exposed trusses in the damaged north-east bay.
    if ruined:
        for j in range(5):
            x=3.157+j*1.58
            b(x,-2.095,5.67,.173,8.099,.137,'a46239',R)
            if j<4:
                for k in range(3):
                    y=-5.994+2.531*k
                    _pipe([(x,y,5.647),(x+1.582,y+2.492,5.647)],.069,'705346',M)
        _patch(5.45,-2.82,5.605,3.296,2.926,'302822',rand,'Debris',15)
        for j in range(22):
            x,y=rand.uniform(3.26,9.21),rand.uniform(-5.91,-1.13)
            s.quad(x,y,5.612+j*.0014,rand.uniform(.224,.832),rand.uniform(.059,.277),
                   rand.choice(('4d3c2f','6f5038','353235')),'Corrode',rand.uniform(-1,1))
    for i in range(12):
        x=-9.465+1.5775*i
        for row in range(3):
            y=-6.11+row*4.075
            if ruined and ((row==0 and i>=8) or (row==1 and i in (9,10))):
                continue
            torn=ruined and row==1 and i>=8
            if ruined:
                tint=rand.choice(('ad7d5c','754f3f','927463','987156','854434','a56242'))
                finish=R
            elif i in (1,10):
                tint,finish='a34335',M
            elif i in (4,8) and row==2:
                tint,finish='a59572',R
            else:
                tint,finish=rand.choice(('737979','656e73','777e80','858780','616d73')),M
            _sheet(x,y,1.568,4.059,tint,finish,rand,torn)
            if row!=2 and not torn:
                s.quad(x+.79,y+4.033,5.825,1.565,.077,'5c615f' if not ruined else '5b4031',M)
    if ruined:
        # Shed tiles curl away from the split. The hanging fascia is high
        # above vehicle and avatar clearance and entirely behind the front sign.
        b(6.224,-5.972,5.731,1.441,.227,.11,iron,M)
        b(7.047,.301,5.73,1.461,.319,.109,iron,M)
        with s.frame(6.138,-5.952,0,.071):
            _sheet(-.591,0,1.193,2.277,'94684d',R,rand,True)
        with s.frame(7.126,.319,0,pi+.127):
            _sheet(-.578,0,1.164,3.168,'a25f38',R,rand,True)
        b(9.795,-3.721,5.031,.127,3.162,.421,'764938',R,lean=-.21)
        _pipe([(9.794,-5.166,5.077),(9.83,-3.906,4.351),
               (9.79,-3.612,4.322),(9.763,-2.113,4.549)],.052,'4c4240',M)
        for k in (-1,1):
            b(9.795,-3.554+k*1.465,5.322,.14,.119,.621,iron,M)
        for j in range(8):
            _face(-8.35+j*.58,6.435,5.068,rand.uniform(.14,.563),.387,
                  rand.choice(('603835','78433a','7f513a')),R)
    else:
        # Retained white safety striping and a row of repaired sheet joints.
        for i in range(5):
            s.quad(-1.77+.47*i,4.153,5.842,.169,1.34,'bbad8f','Stripe',.59)
        for x in (-4.637,4.817):
            s.quad(x,.11,5.846,.127,11.994,'aeac96','Stripe')
        for k in (-1,1):
            _face(k*6.664,6.436,5.069,4.211,.059,'cfbca3',M)
            _face(k*6.664,6.44,5.164,4.211,.052,'b07340',M)
    _plant(-6.638,-3.691,ruined)
    if not ruined:_plant(5.631,.164,False)
    for k in range(2 if ruined else 3):
        x,y=((-1.41,-4.35),(-7.13,3.83),(8.097,-4.166))[k]
        s.cyl(x,y,6.067,.261,.563,'6b685f' if not ruined else '885032',R,8)
        s.cyl(x,y,6.305,.335,.147,iron,M,8)
        s.cyl(x,y,6.477,.401,.182,slate,M,8,.087)
    # Different service histories on the two rear price boards.
    for j in (-1,1):
        b(-18,12,5.93+j*1.483,4.929,.433,.124,iron,M)
        b(-18+j*2.414,12,5.93,.104,.431,2.841,'684a3c' if ruined else slate,M)
    for i in range(3):
        b(-18,11.763,5.139+.672*i,4.632,.115,.108,'79583c' if ruined else slate,M)
    if ruined:
        _pipe([(-20.401,11.72,6.747),(-20.502,11.771,5.433),
               (-20.127,11.758,4.372),(-19.644,11.75,4.375)],.04,black,P)


def gas_detail(index):
    if index not in (9,20):return
    rand=Random(268311+index)
    ruined=index==20
    _station_base(ruined,rand)
    with s.frame(0,9):
        _roof(ruined,rand)

def _finish_quad(x,y,z,w,d,old,new,mat):
    """Recoat one existing painted quad in place, never lay a second plane
    less than a millimetre from it. Test all four original corners and tint.
    """
    target=[]
    for dx,dy in ((-1,-1),(1,-1),(1,1),(-1,1)):
        east,south,h=s.at(x+dx*w/2,y+dy*d/2,z)
        target.append((east,-south,h))
    before=paint(old)
    for k in reversed(range(len(s.faces))):
        f=s.faces[k]
        if len(f)!=4 or s.inks[k]!=before or s.coats[k]!=P:continue
        if all(max(abs(a-b) for a,b in zip(s.verts[ii],xyz))<.000001
               for ii,xyz in zip(reversed(f),target)):
            s.inks[k]=paint(new)
            s.coats[k]=mat
            return True
    return False


def _in_paint(x,y,r):
    # Keep clear of the perimeter, halfway, free-throw and three-point lines.
    u,v=abs(x),abs(y-9)
    if u+r>16.47 or v+r>10.43:return False
    if abs(u-14.5)<r+.083 and v<8.1+r:return False
    if (abs(v-8)<r+.083 or u<r+.086) and u<14.583+r:return False
    if abs(hypot(x,y-9)-1.932)<r+.087:return False
    if abs(hypot(u-9,y-9)-1.934)<r+.079:return False
    if u<13+r and abs(hypot(u-13,y-9)-6.332)<r+.077:return False
    # Keep the burning car clear of new decals, and the eastern gear legible.
    if (x+4)**2+(y-5)**2<(r+2.73)**2:return False
    if (x-14)**2+(y-8.66)**2<(r+1.33)**2:return False
    return True


def _crack(x,y,a,n,rand,fork=True):
    w=rand.uniform(.041,.076) if fork else rand.uniform(.018,.03)
    for k in range(n):
        aa=a+rand.uniform(-.5,.51)
        length=rand.uniform(.137,.419 if fork else .28)
        nx,ny=x+length*cos(aa),y+length*sin(aa)
        next_w=w*(1-(k+.56)/n)
        if _in_paint(.5*(x+nx),.5*(y+ny),length*.51+w):
            _stripe((x,y),(nx,ny),.084+rand.uniform(.0,.001),next_w,
                    '242e32' if fork else '293434',end=next_w*.58)
            if fork and k%3!=2:
                off=next_w*.59
                _stripe((x-off*sin(aa),y+off*cos(aa)),(nx,ny),
                        .0854,off,'7b7666',end=next_w*.06)
            if fork and k%6==3:
                _crack(nx,ny,aa+rand.choice((-.94,1.01)),rand.randrange(4,8),rand,False)
        x,y=nx,ny


def _basket(sgn):
    # Existing rim is centred at x=±12.88, y=9, h=3.21. Add the missing bracket,
    # narrow glass frame and a net with a torn quarter on the north-west side.
    x=sgn*12.88
    b(sgn*13.237,9,3.215,.121,.284,.067,'a14c30',M)
    for k in (-1,1):
        b(sgn*13.32,9+k*.97,3.62,.126,.057,1.104,slate,M)
        b(sgn*13.32,9,3.62+k*.528,.126,1.97,.057,slate,M)
    with s.frame(sgn*13.32,9,0,-sgn*pi*.5):
        _face(0,.046,3.58,1.866,.939,'b3b2a2','Worn')
        for k in (-1,1):
            _face(0,.052,3.575+k*.235,.681,.058,'85392f')
            _face(k*.33,.053,3.575,.046,.45,'85392f')
        if sgn<0:
            _face(-.581,.054,3.546,.112,.312,'62584a','Stained')
            _face(.46,.054,3.278,.35,.106,'77634f','Stained')
    def point(i,j):
        a=(i+.5*(j%2))*tau/9
        r=.316-.077*j
        broken=sgn<0 and i in (1,2)
        return (x+r*cos(a),9+r*sin(a),3.196-.179*j-(.121 if broken and j>0 else .0))
    for i in range(9):
        for j in range(2):
            if sgn<0 and j==1 and i in (1,2,3):continue
            _pipe([point(i,j),point(i,j+1),point(i+(1 if not j else -1),j)],.0115,'bab18c',P,3)
    if sgn<0:
        _pipe([point(2,1),(x-.04,9.17,2.613),(x-.147,9.104,2.49)],.014,'a79771',P,3)


def _ball(x,y):
    with s.frame(x,y,.067,.54):
        s.ball(0,0,.104,.143,.132,.106,'965037',P,9)
        for j in (-1,1):
            _pipe([(k*.033,j*(.041+k*k*.0022),.111+.103*max(.0,1-(k/4.12)**2-.13)**.5)
                   for k in range(-4,5)],.005,'43241b',P,3)
        s.band(0,0,.113,.144,.012,'4a281b',P,12)


def court_wear():
    rand=Random(410611)
    _finish_quad(0,9,.064,33,21,'735142','c98c73','Cast')
    _finish_quad(0,9,.067,29,16,'335c57','69adc4','Cast')
    for side in (-1,1):
        _finish_quad(side*11.7,9,.071,5.61,5.2,'946d4f','deac89','Stained')
        _basket(side)
    # A few dominant stress lines with finer offshoots and chipped aggregate.
    for x,y,a,n in [(-16,.94,.37,23),(-10.01,18.34,-1.22,26),
                    (-16,8.134,.12,28),(-6.045,17.34,-.746,23),
                    (1.737,-1.13,1.013,28),(15.642,5.539,-2.581,19),
                    (15.74,11.915,2.66,27),(2.42,18.81,-1.052,21),
                    (8.051,6.32,.492,19),(16.24,16.82,-2.537,28)]:
        _crack(x,y,a,n,rand)
    for i in range(46):
        px,py=rand.uniform(-15.95,15.95),rand.uniform(-1,19)
        if not _in_paint(px,py,.144):continue
        inside=abs(px)<14.5 and abs(py-9)<8
        col=('4e5952','636955','3d514a','46534c') if inside else ('736453','694c3d','82624d')
        # Fine chips, then the larger washed-out abrasive patches.
        for k in range(rand.randint(5,13)):
            x,y=px+rand.uniform(-.721,.721),py+rand.uniform(-.486,.486)
            r=rand.uniform(.018,.132)
            if _in_paint(x,y,r*1.24):
                _patch(x,y,.081+rand.uniform(.0,.002),r,r*rand.uniform(.374,.91),rand.choice(col),rand,P,4)
        if i%2==0 and _in_paint(px,py,.49):
            _patch(px,py,.079,.423,.253,rand.choice(('9a947d','927657','807764')),rand,'Worn',8)
    # Tyres cut across the outside apron towards the wreck, with small breaks.
    for j in (-1,1):
        for i in range(21):
            x=-14.4+i*.454+j*.338
            y=.092+i*.153+j*.668
            if not _in_paint(x,y,.319) or rand.random()<.24:continue
            s.quad(x,y,.0823,.457,.153,'313231','RubberMark',-.328)
    for x,y in [(-14.43,18.48),(-2.3,3.21),(11.29,-.548),(4.83,15.01)]:
        _scraps(x,y,.09,.821,9,rand)
    for x,y in [(-10.7,18.34),(12.14,-.431),(5.06,14.744)]:
        with s.frame(x,y,.09,rand.uniform(-pi,pi)):
            s.tube((0,-.093,.052),(0,.093,.052),.057,'974736',M,6)
            s.tube((0,-.021,.052),(0,.032,.052),.059,'bab08f',M,6)
    _ball(-8.93,17.83)

def _tuft(x,y,z,rand,dry=False,n=7):
    colours=('74653a','66543b','71563a','a57f46') if dry else ('5d633c','61643d','6b6b46','504d36')
    for k in range(n):
        a=tau*k/n+rand.uniform(-.17,.17)
        r=rand.uniform(.066,.184)
        u,v=x+r*cos(a),y+r*sin(a)
        dx,dy=.031*sin(a),-.031*cos(a)
        s.poly([(u-dx,v-dy,z),(u+dx,v+dy,z),
                (u+.105*cos(a),v+.105*sin(a),z+rand.uniform(.081,.269))],
               rand.choice(colours),P,True)


def _leaf_pile(x,y,z,rand,r=.631,n=16):
    for j in range(n):
        a=rand.uniform(-pi,pi)
        dx,dy=rand.uniform(-r,r),rand.uniform(-r*.71,r*.71)
        u=rand.uniform(.063,.151)
        with s.frame(x+dx,y+dy,z+rand.uniform(.001,.021),a):
            s.add([(-u,0,0),(-.16*u,-.47*u,.012),(.69*u,-.246*u,.013),
                   (u,0,.016),(.23*u,.51*u,.012),(.15*u,.04*u,.031)],
                  [(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5)],
                  rand.choice(('875b37','573924','927243','766140','534733')),P)


def _votive(x,y,rand):
    with s.frame(x,y,.085,rand.uniform(-.3,.3)):
        for dx in (-.097,.017,.134):
            h=rand.uniform(.083,.17)
            s.cyl(dx,0,h*.5,.046,h,'a83d2f' if dx<0 else 'b7a585',P,6)
            s.cyl(dx,0,h+.017,.021,.057,'ee9e4b','Weak',5,.004)
        # Dried stems, cloth ribbon and the dark heads of an old bouquet.
        for k in range(4):
            x2,y2=rand.uniform(-.14,.135),rand.uniform(.368,.5)
            z2=rand.uniform(.081,.177)
            _pipe([(.08,.114,.012),(x2,y2,z2)],.011,'575336',P,3)
            s.cyl(x2,y2,z2,.051,.055,'763633' if k%2 else '9a784d',P,5,.033)
        b(.043,.202,.052,.108,.027,.043,'886041',P,.31)


def _grave(x,y,rand,idx):
    # Original concrete slab and cross stay untouched. Each stone gets a
    # weathered cap, a pair of bronze plaques and a low, worn burial border.
    with s.frame(x,y):
        cap=rand.choice(('938c7f','8b8375','8e9089','a39b85'))
        if idx%4:
            a=rand.uniform(.026,.122)
            s.loft([[(-.548,-.171,1.127),(.548,-.171,1.127),(.548,.171,1.127),(-.548,.171,1.127)],
                    [(-.49,-.133,1.19),(.53-a,-.138,1.179),(.53-a,.137,1.173),(-.479,.137,1.19)]],
                   cap,'Stained')
        for sign in (-1,1):
            x1=.283*sign
            _face(x1,.159,.736,.335,.458,'45413a',M)
            _face(x1,.163,.742,.287,.388,'826848' if idx%5 else '5b6057',R)
            for k in range(3):
                _face(x1,.17,.801-k*.081,rand.uniform(.134,.245),.025,'b0a07a')
        if idx%4:
            for k in range(3):
                x1=rand.uniform(-.369,.369)
                s.quad(x1,.007,1.193+k*.001,.133,.172,'3a463c','Soil')
        cover='Soil' if idx%4!=1 else 'Debris'
        # End plots have broken borders, the others retain their corner tiles.
        _patch(0,1.321,.076,.593,.973,'716147' if idx%3 else '6a5540',rand,cover,11)
        for sign in (-1,1):
            for k in (0,1):
                if idx%5==0 and k==1 and sign>0:continue
                s.quad(sign*.518,1.32+(k-.5)*.934,.083,.111,.921,
                       rand.choice(('aaa58e','898572','8a7b68')),'Stained',rand.uniform(-.032,.032))
        s.quad(0,2.252,.083,1.111,.11,'99917a','Stained')
        if idx%4==1:
            s.quad(0,1.291,.088,.769,1.479,'807f74','Cast')
            s.quad(0,1.321,.093,.073,.791,'a7a18e')
            s.quad(0,1.141,.094,.421,.078,'a7a18e')
        else:
            for k in range(4):
                x1,y1=rand.uniform(-.357,.344),rand.uniform(.57,2.15)
                w=rand.uniform(.02,.136)
                _patch(x1,y1,.092+k*.001,w,w*.74,rand.choice(('4f4533','6e6244','594135')),rand,P,4)
        _tuft(-.328 if idx%2 else .319,.487,.076,rand,True,5)
        if idx in (1,7,9,15,19):
            _votive(.162,.462,rand)


def _memorial(rand):
    idx=0
    for side in (-1,1):
        for row in (-1,1):
            for column in (-1,1):
                for k in range(3):
                    _grave(side*10+column*4.2,row*7.66+5.86+2.76*k,rand,idx)
                    idx+=1
    # Broken slabs in the approach to the memorial basin.
    for x in (-1.22,0,1.22):
        for y in (1.25,2.71,4.17,13.18,14.64,16.1):
            if rand.random()<.19:continue
            s.quad(x,y,.066,1.179,1.411,rand.choice(('959889','949389','868a83')),'Stained')
            for k in range(3):
                _patch(x+rand.uniform(-.49,.46),y+rand.uniform(-.55,.55),
                       .072+k*.001,.094,.071,'615b51',rand,P,5)
    for j in (-1,1):
        _scraps(j*4.97,5.83,.095,.926,7,rand)
        _leaf_pile(j*3.31,14.95,.091,rand,.74,13)
        _leaf_pile(j*8.11,8.56,.097,rand,1.28,18)


def _promenade(rand):
    # Muted brass and old terracotta on the concentric park inlay. The stone
    # beam of the fountain ends at radius 3.36; these tiles are at grade.
    with s.frame(0,8.6):
        s.band(0,0,.079,4.621,1.243,'83867a','Stained',40)
        s.band(0,0,.082,4.638,.088,'907644',M,48)
        s.band(0,0,.083,3.648,.094,'aa9160',M,48)
        for k in range(24):
            with s.frame(0,0,0,k*tau/24):
                if k in (4,16,21):continue
                s.poly([(-.345,4.063,.087),(0,3.735,.087),(.346,4.063,.087),(0,4.461,.087)],
                       '6d4430' if k%2 else '335a56',P)
                s.poly([(-.193,4.071,.089),(0,3.899,.089),(0,4.324,.089)],'9f895d',M)
        for k in range(12):
            a=rand.uniform(-pi,pi)
            r=rand.uniform(1.27,2.89)
            s.band(r*cos(a),r*sin(a),1.101,rand.uniform(.021,.062),.014,
                   'ad965f' if k%2 else '878465',M,6)
    for side in (-1,1):
        # Interrupted edging around the four lawns, half sunk in the pavers.
        for j in (-1,1):
            x,y=side*11,j*7.66+8.6
            for sign in (-1,1):
                for k in range(7):
                    if rand.random()<.15:continue
                    s.quad(x+(k-3)*2.198,y+sign*5.41,.076,2.145,.196,
                           rand.choice(('aba18b','a7957a','9b927c')),'Cast',rand.uniform(-.018,.018))
                for k in range(5):
                    if rand.random()<.18 or (side<0 and sign==1 and y<6):continue
                    s.quad(x+sign*7.721,y+(k-2)*2.112,.077,.179,2.068,'a39c8b','Cast')
                tx=x+sign*4.1
                s.band(tx,y,.079,.947,.135,'737061','Stained',18)
                _leaf_pile(tx+sign*.56,y+.247,.085,rand,1.21,23)
                for k in range(3):
                    a=rand.uniform(-pi,pi)
                    _tuft(tx+.69*cos(a),y+.69*sin(a),.076,rand,False)
            _leaf_pile(x-.51,y+1.64,.089,rand,1.12,15)
        # Medical debris flush with the ground beside the existing shelter.
        _scraps(side*4.362,1.548,.093,.911,9,rand)
        for xoff in (0,.42):
            with s.frame(side*(4.387+xoff),2.156,.087,rand.uniform(-.6,.65)):
                s.quad(0,0,0,.291,.389,'b6ad95','Paper')
                s.quad(0,0,.005,.169,.056,'8d3025')
                s.quad(0,0,.006,.053,.163,'8d3025')
    _leaf_pile(-3.05,12.164,.107,rand,.884,35)
    _leaf_pile(4.24,7.645,.106,rand,1.062,28)


def square_detail(index):
    if index not in (2,13):return
    rand=Random(537421+index)
    if index==2:
        _memorial(rand)
    else:
        _promenade(rand)
