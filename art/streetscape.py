"""Weathered street furniture and debris for the Blender scene.

All scraps are placed in the mesh of their parent street or a shared cluster.
There are no per-piece nodes or per-piece scripts in the Godot scene.
"""
from math import sin, cos, tau, pi
from random import Random
from vehicles import _tube, _round, _tone, _plate, _belt

STEEL='Steel'
PAPER='Paper'
FABRIC='Paint'
RUST='Corrode'
CHALK='bcb6a0'
TAR='262a2e'
BLACK='17191c'
IRON='515658'
BRASS='9f6d2e'
DANGER='a43127'
GOLD='e8a734'
DEBRIS=['605c52','403935','4a4336','8e6240','78624a','5e5041','807464','655e54']
FOLIOS=['b4a98c','a99e89','8b887c','837161','a49c8c','7e8780','7d786f']


def plane_height(east,south):
    # Streets are at grade, the raised pavement and floor overlays sit above it.
    if south>171:
        return .068 if (east-128)**2+(south-211)**2<62 else .035
    x,y=abs((east+32)%64-32),abs((south+36)%72-36)
    if x>6.04 and y>6.04:
        return .064 if min(x,y)<10 else .085
    if max(x,y)<10.1 or min(x,y)<.38 or abs(min(x,y)-3.49)<.24:
        return .032
    return .011


def detail_seed(x,y,key=0):
    return int(round(x*203.))*11467 + int(round(y*197.))*4369 + key*234017


def _paper(t,w,d,c,ink,rng):
    """Two folds with a curled corner, a faded printed block and a headline."""
    hw,hd=w*.5,d*.5
    z=rng.uniform(.006,.031)
    t.poly([(-hw,-hd*.72,.0),(-hw*.612,-hd,.0),(hw,-hd*.958,.0),(hw,hd*.69,.0),(-hw,hd*.58,.0)],c,PAPER)
    t.poly([(-hw,hd*.58,.0),(hw,hd*.69,.0),(hw*.863,hd*.94,.005),(-hw*.959,hd,z)],_tone(c,.78),PAPER)
    if ink:
        c2=rng.choice(('4e4b41','38434b','336072','603129','533125','395043'))
        t.quad(0,-.305*d,.0029,w*.831,d*.102,c2,PAPER)
        if rng.random()<.49:
            t.quad(-.158*w,.005*d,.0031,w*.451,d*.34,c2,PAPER)
            t.quad(.25*w,-.104*d,.0034,w*.27,d*.059,'53534f',PAPER)
        else:
            t.quad(.007*w,-.143*d,.0031,w*.726,d*.065,'44484a',PAPER)
            t.quad(-.11*w,.062*d,.0034,w*.401,d*.073,'464848',PAPER)


def _chip(t,x,y,z,r,c,rng):
    # Convex three-sided chip, with separate facets for the broken edges.
    a=rng.uniform(.43,.82)
    h=r*rng.uniform(.15,.45)
    t.add([(x-r,y-r*a,z),(x+r*.34,y-.87*r,z),(x+.78*r,y+r*.22,z),(x-r*.2,y+a*r,z),(x-.089*r,y+.07*r,z+h)],
          [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],c,FABRIC)


def _plank(t,w,d,co,rng):
    # Torn strip of board or split dry wood, deliberately nonrectangular.
    t.poly([(-.5*w,-.5*d,0),(.5*w,-.46*d,.006),(.5*w,.31*d,.028),
            (.28*w,.47*d,.031),(-.26*w,.40*d,.028),(-.5*w,.5*d,.022)],co,PAPER)
    t.poly([(-.5*w,-.5*d,0),(-.5*w,.5*d,.022),(-.5*w,.5*d,0)],_tone(co,.55),PAPER)


def street_paper(t,x,y,z,w,d,c,angle,rng):
    """Mix different silhouettes without adding an object for each scrap."""
    roll=rng.random()
    if w<.084 or roll<.18:
        t.poly([(x-w*.41,y,z),(x+w*.21,y-d*.42,z+.002),(x+w*.38,y+d*.16,z+.014),(x+w*.11,y+d*.63,z)],c,PAPER)
    elif roll<.397:
        _chip(t,x,y,z,w*.599,rng.choice(DEBRIS),rng)
    elif roll<.606:
        with t.frame(x,y,z,angle):
            _plank(t,w*.44,d*1.94,rng.choice(('775541','8e704b','48372b','504033')),rng)
    else:
        with t.frame(x,y,z,angle):
            _paper(t,w*1.385,d*1.583,rng.choice(FOLIOS) if roll<.89 else c,roll<.794,rng)


def _can(t,x,y,z,angle,rng):
    with t.frame(x,y,z,angle):
        co=rng.choice(['826141','455a62','732c30','38635f','766849'])
        _tube(t,(0,-.082,.063),(0,.082,.063),.059,co,6)
        _tube(t,(0,-.09,.063),(0,-.073,.063),.061,'aaa599',6)
        _tube(t,(0,-.029,.063),(0,.019,.063),.060,CHALK,6)


def _blackbag(t,x,y,z,r,rng):
    """A weighted garbage sack with a flattened base, cinch, folds and knot."""
    co=rng.choice(('24292d','34383c','1e2327','2a353b'))
    n=9
    def ring(h,radius,shift):
        v=[]
        for i in range(n):
            a=tau*i/n
            rad=radius*rng.uniform(.87,1.12)
            v.append((x+r*(rad*cos(a)+shift),y+r*(rad*sin(a)*.91-shift*.36),z+r*h))
        return v
    t.loft([ring(.002,.61,0),ring(.39,1.06,0),ring(1.14,.91,.05),ring(1.66,.48,.09),ring(1.89,.112,.19)],co,'Car')
    t.cyl(x+r*.19,y-r*.062,z+r*1.9,.145*r,.15*r,'76684c',STEEL,6)
    t.cyl(x+r*.19,y-r*.062,z+r*2.058,.1*r,.244*r,co,'Car',6,.314*r)


def _waste_bin(t,x,y,z,ang,rng):
    # Tipped galvanized can, genuinely hollow at the open rim.
    with t.frame(x,y,z,ang):
        n=12
        h=.393
        def ring(axis,r):
            return [(cos(tau*j/n)*r,axis,h-sin(tau*j/n)*r) for j in range(n)]
        t.loft([ring(-.517,.293),ring(-.466,.325),ring(.477,.374),ring(.535,.369)],'918f83',STEEL,False)
        t.loft([ring(.529,.337),ring(.456,.349),ring(-.472,.282)],'3a3938',STEEL,False)
        t.add(ring(-.472,.286),[tuple(range(n))],'262a2e',FABRIC)
        for i in [-.463,-.211,.29,.491]:
            r=.37+i*.048
            t.loft([ring(i-.027,r),ring(i+.027,r)],'aba89a',STEEL,False)
        for i in range(n):
            a=tau*i/n
            if sin(a)<.64:
                _tube(t,(.328*cos(a),-.462,h-.328*sin(a)),(.383*cos(a),.449,h-.383*sin(a)),.014,'595957',4)
        t.box(0,.21,.772,.24,.205,.016,'685f51',PAPER,lean=.049)
        t.box(0,.221,.785,.20,.042,.011,'35383a',PAPER,lean=.049)
        _blackbag(t,.053,.719,0,.276,rng)
        for i in range(7):
            _chip(t,rng.uniform(-.49,.48),rng.uniform(.69,1.36),.006,rng.uniform(.039,.114),rng.choice(DEBRIS),rng)


def _tyre(t,x,y,z,r):
    with t.frame(x,y,z):
        n=14
        def ring(h,rad):return [(r*rad*cos(i*tau/n),r*rad*sin(i*tau/n),h) for i in range(n)]
        t.loft([ring(0,.657),ring(.032,.929),ring(.071,1),ring(.212,1),ring(.243,.928),ring(.264,.682),ring(.24,.604),ring(.031,.582),ring(0,.657)],'25292a',FABRIC,False)
        t.band(0,0,.258,r*.751,.022,'3e4442',FABRIC,n)
        for i in range(n):
            with t.frame(0,0,0,tau*i/n):
                t.box(0,r,.148,.044,.015,.145,'151718',lean=.01,roll=.29)


def _carton(t,x,y,z,w,d,h,co):
    with t.frame(x,y,z,0):
        t.box(0,0,h*.48,w,d,h*.96,co)
        t.box(0,0,h*.967,w*.949,d*.893,.021,'553e29')
        t.box(0,d*.39,h*1.062,w*.987,d*.267,.022,'9d7b4e',lean=-.43)
        t.box(0,d*.506,h*.53,w*.56,.013,h*.384,'c7b397')
        t.box(0,d*.531,h*.51,w*.449,.011,h*.076,'644e37')
        t.box(w*.361,0,h*1.134,w*.352,d*.981,.019,'92744f',roll=.428)
        t.box(-w*.477,0,h*1.047,.167*w,d*.86,.018,'755436',roll=-.513)


def kerb_cluster(t,variant):
    rng=Random(316357+variant*57)
    if variant==0:
        _waste_bin(t,-.358,0,.012,-1.193,rng)
        _blackbag(t,.563,-.25,0,.21,rng)
        _can(t,-.813,.29,.003,.312,rng)
    elif variant==1:
        _tyre(t,.394,0,.002,.352)
        _tyre(t,-.493,-.04,.005,.389)
        _tyre(t,-.395,.03,.267,.374)
        _can(t,.873,-.23,.004,-.216,rng)
    elif variant==2:
        _blackbag(t,-.072,0,.001,.37,rng)
        _blackbag(t,.564,-.135,0,.254,rng)
        _blackbag(t,-.637,.102,0,.228,rng)
        _carton(t,.451,.213,0,.38,.265,.29,'a88555')
    elif variant==3:
        _carton(t,-.554,0,.003,.769,.561,.431,'8c663f')
        with t.frame(.321,.053,0,.26):_carton(t,0,0,0,.771,.55,.36,'775139')
        _can(t,.811,.133,0,-.24,rng)
        _blackbag(t,.03,-.334,.002,.175,rng)
    elif variant==4:
        _waste_bin(t,.381,0,0,1.571,rng)
        _tyre(t,-.684,-.114,0,.322)
    elif variant==5:
        # Broken shipping pallet, ink stamps and broken boards.
        for i in (-.77,0,.77):
            t.box(i,0,.069,.14,.883,.14,'624730')
        for i in range(5):
            t.box(.11 if i==1 else 0,(i-2)*.18,.16,.972 if i==1 else 1.794,.143,.059,'946940' if i%2 else '7b5f40',yaw=.135 if i==1 else 0)
        t.box(.23,.01,.25,1.68,.151,.081,'986b42',yaw=.33,lean=.14)
        _carton(t,-.451,.056,.18,.612,.513,.39,'a18362')
    else:
        # Ejected transmission fragments and a scuffed fender.
        _belt(t,[((i*.188,.267-.024*i*i,.011), (i*.188,.13-.024*i*i,.143)) for i in range(-4,5)],'88715a',RUST)
        for j in range(12):_chip(t,rng.uniform(-.93,.85),rng.uniform(-.42,.233),.01,rng.uniform(.045,.22),rng.choice(DEBRIS),rng)
    for i in range(6):
        with t.frame(rng.uniform(-1.23,1.22),rng.uniform(-.62,.61),.006+i*.001,rng.uniform(0,pi)):
            _paper(t,rng.uniform(.21,.38),rng.uniform(.19,.47),rng.choice(FOLIOS),i%2==0,rng)


def spill(t,x,y,local_to_world,model,dmg):
    """Accident debris kept below player shins, baked into the street mesh."""
    rng=Random(detail_seed(x,y,861))
    length=2.9 if model in ('Van','Rescue') else 5.76 if model=='Tram' else 2.39
    if not dmg and rng.random()>.198:return
    side=rng.choice((-1,1))
    for i in range(11+11*dmg):
        sx=side*(1.058+rng.random()**1.7*1.73)
        sy=length-.446+rng.uniform(-1.37,.841) if i%3 else rng.uniform(-1.011,1.582)
        z=plane_height(*local_to_world(sx,sy))+.004+rng.random()*.006
        w,d=rng.uniform(.038,.183),rng.uniform(.062,.194)
        with t.frame(sx,sy,z,rng.uniform(0,pi)):
            t.poly([(-w*.54,-d*.536,.0),(w*.497,-d*.387,.001),(w*.278,d*.499,.009)],rng.choice(('6b8e91','364e52','2f424a','4b6f70','737c7d','aab8ab')),'Glass')
    if not dmg:return
    # Small splatter, detached bumper fragment and hub trim.
    if dmg==2:
        for i in range(8):
            ax=side*rng.uniform(.15,1.32)
            ay=length+rng.uniform(-.45,.44)
            az=plane_height(*local_to_world(ax,ay))+.003+i*.001
            r=rng.uniform(.077,.446)
            pts=[]
            for j in range(9):
                a=tau*j/9
                pts.append((ax+r*cos(a)*rng.uniform(.61,1.11),ay+r*sin(a)*rng.uniform(.37,.895),az))
            t.poly(pts,'211f1d','RubberMark')
        dx,dy=side*1.466,length+.52
        with t.frame(dx,dy,plane_height(*local_to_world(dx,dy)),rng.uniform(-.9,.88)):
            _belt(t,[((i*.166,.133-.016*i*i,.005), (i*.166,.077-.016*i*i,.114)) for i in range(-3,4)],'8e7054',RUST)
            for j in range(5):
                _chip(t,rng.uniform(-.46,.52),rng.uniform(-.29,.218),.01,rng.uniform(.074,.18),rng.choice(DEBRIS),rng)
        if rng.random()<.49:
            dx,dy=-side*1.472,1.22
            _tyre(t,dx,dy,plane_height(*local_to_world(dx,dy)),.34)
    if dmg==1 and rng.random()<.387:
        dx,dy=side*1.61,-1.23
        h=plane_height(*local_to_world(dx,dy))
        t.cyl(dx,dy,h+.026,.187,.046,'6d7474',STEEL,10)
        t.cyl(dx,dy,h+.052,.148,.02,'303336',STEEL,10)
        for k in range(3):t.box(dx,dy,h+.066,.319,.038,.02,'8a8d87',STEEL,yaw=k*pi/3)


def turned_barrel(t,fire):
    # Rolled upper lip, pressed seams, partially peeled aerosol hazard diamond.
    t.loft([_round(0,0,.022,.297,.297,.162),_round(0,0,.066,.321,.321,.194)],'392e28',STEEL)
    t.cyl(0,0,.524,.338,.928,'986d56',RUST,14)
    t.cyl(0,0,.501,.342,.144,'9c8860',STEEL,14)
    for h in [.077,.312,.699,.956]:t.cyl(0,0,h,.356,.04,'423c34',STEEL,14)
    for a in [pi/14,pi+pi/14]:
        with t.frame(0,0,0,a):
            t.box(0,.343,.523,.224,.015,.223,'ab4020',roll=.746)
            t.box(0,.354,.523,.185,.011,.185,'dbb67d',roll=.746)
            t.box(0,.365,.539,.037,.012,.095,BLACK)
            t.box(0,.365,.453,.038,.012,.039,BLACK)
    if fire:
        t.cyl(0,0,.974,.322,.02,'ff7a22','Glow',14)
        for i in range(12):
            with t.frame(0,0,0,i*tau/12):
                t.poly([(-.081,.31,.944),(.081,.31,.94),(.056,.308,1.059+.053*cos(i*2.73)),(-.046,.321,.997)],'42352c',RUST)
    else:
        t.cyl(0,0,1.001,.334,.041,'554a3a',RUST,14)
        t.band(0,0,1.022,.33,.034,'928672',STEEL,14)
        t.cyl(.108,.19,1.047,.068,.049,'35342f',STEEL,9)


def skip(t,rng,bags):
    # Tapered painted bin with a bent rear lid, steel lip and partly visible load.
    b=t.box
    t.loft([_round(0,0,.191,.941,.529,.094),_round(0,0,1.221,1.088,.676,.084)],'406058',STEEL)
    for a in (-1,1):
        for j in (-1,1):
            _tube(t,(a*.734,j*.378,.149),(a*.846,j*.378,.149),.103,BLACK,8)
        b(a*1.069,-.024,1.21,.146,1.4,.108,'364743',RUST)
        b(a*1.087,0,.836,.13,.589,.179,'6d786c',STEEL)
        b(a*1.112,.009,.837,.116,.472,.101,BLACK)
        b(0,a*.663,1.231,2.212,.112,.106,'3a4541',STEEL)
        for dx in [-.921,-.643,0,.643,.921]:
            b(dx,a*.634,.738,.053,.059,.962,'657263',STEEL,lean=-a*.121)
    b(0,.671,.848,.734,.042,.286,'b6a17f')
    b(0,.704,.899,.638,.026,.071,'514336')
    b(.052,.699,.774,.551,.036,.029,'504337')
    b(0,-.248,1.412,2.246,1.17,.086,'323739',STEEL,lean=.322)
    for j in range(-4,5):
        b(j*.242,-.252,1.446,.073,1.116,.083,'23282b',STEEL,lean=.322)
    b(0,.057,1.233,1.973,1.068,.048,BLACK)
    _blackbag(t,.573,.416,1.183,.23,rng)
    _blackbag(t,-.278,.274,1.19,.19,rng)
    _carton(t,-.705,.402,1.193,.438,.298,.217,'916846')
    for i,(u,v,r,c) in enumerate(bags):
        _blackbag(t,u,v,.051,r*.884,rng)
        if i==1:_can(t,u+.411,v+.039,.064,.22,rng)
    with t.frame(-.49,.692,1.245,-.08):
        t.poly([(-.192,-.28,.028),(.186,-.24,.024),(.179,.046,.04),(-.155,.048,.03)],'c6b797',PAPER)
        t.poly([(-.155,.048,.03),(.179,.046,.04),(.167,.067,-.294),(-.167,.073,-.317)],'ae9d88',PAPER)


def jersey(t,w,rng):
    # Uneven concrete toes and chipped edge profiles on a steel-reinforced barrier.
    for a in (-1,1):
        x=a*(w*.5-.455)
        t.box(x,0,.109,.585,.839,.15,'9c9d94','Cast')
        t.box(x,0,.807,.479,.257,.536,'acaca0','Cast')
        _tube(t,(x-.152,0,1.003),(x-.152,0,1.158),.026,IRON)
        _tube(t,(x-.152,0,1.158),(x+.152,0,1.158),.027,IRON)
        _tube(t,(x+.152,0,1.158),(x+.152,0,1.003),.026,IRON)
        for i in range(7):
            dx=x+rng.uniform(-.243,.245)
            z=rng.uniform(.13,.359)
            t.poly([(dx-.101,a*.384,z),(dx+.067,a*.384,z+.093),(dx+.024,a*.384,z-.026)],rng.choice(('6b6b60','75736a','7c7a70')),'Paint')
    for j in range(9):
        dx=rng.uniform(-.5,.5)*w
        _chip(t,dx,rng.choice((-1,1))*rng.uniform(.376,.693),.063,rng.uniform(.041,.147),rng.choice(DEBRIS),rng)
    if rng.random()<.46:
        with t.frame(rng.choice((-1,1))*(w*.5-.818),0,1.001,rng.uniform(-.11,.119)):
            t.box(0,0,.064,.317,.214,.131,'323638',STEEL)
            t.cyl(0,0,.206,.11,.196,'db7f1d','Weak',8,.091)
            t.cyl(0,0,.32,.107,.039,BLACK,STEEL,8)


def tape_strip(t,w,side,rng):
    """Printed ribbons follow a catenary, with one loose wind-blown tail."""
    points=[]
    n=max(15,round(w/.166))
    for i in range(n+1):
        u=i/n
        x=w*(u-.5)
        z=.916+side*(u-.5)*.51-sin(u*pi)*.103
        y=.052*side+sin((u+.23)*pi)*.049
        points.append(((x-.028,y,z+.061),(x+.028,y+.001,z-.061)))
    for i in range(n):
        _belt(t,[points[i],points[i+1]],'f4bf40' if i%2==0 else '21211f',FABRIC)
    if side<0:
        tail=points[-1]
        _belt(t,[tail,((w*.5+.184,0,.603),(w*.5+.234,0,.508)),((w*.5+.078,.027,.352),(w*.5+.166,.036,.329))],GOLD,FABRIC)


def crate(t,colour,rng):
    """Battened timber box with a diagonal stretcher and shipping stencil."""
    b=t.box
    b(0,0,0,.916,.896,.88,colour)
    for j in range(5):
        x=.173*(j-2)
        co=_tone(colour,rng.uniform(.87,1.23))
        b(x,0,.439,.167,.873,.028,co)
        b(x,0,0,.164,.913,.839,co)
    for side in (-1,1):
        edge=_tone(colour,1.356)
        b(.443*side,0,0,.069,.96,.973,edge)
        b(.451*side,0,.407,.094,.847,.069,edge)
        for h in (-.411,.405):
            b(0,side*.45,h,.903,.075,.088,edge)
            b(.463*side,0,h,.031,.831,.079,edge)
        b(0,side*.432,.448,.882,.096,.071,edge)
    b(0,0,.479,1.087,.098,.041,_tone(colour,1.35),yaw=.766)
    b(0,.469,.019,1.055,.045,.086,_tone(colour,1.286),roll=-.691)
    b(.131,.489,-.079,.299,.024,.192,'b6a889')
    b(.144,.506,-.041,.227,.018,.029,'463829')
    b(.178,.506,-.084,.163,.013,.017,'6a5945')
    for a in (-1,1):
        t.quad(.257*a,.047,.508,.026,.094,'453728')
        t.poly([(.257*a-.049,.017,.51),(.257*a,-.064,.51),(.257*a+.046,.017,.51)],'453728',PAPER)


def freight(t,colour,rng):
    # Corrugated shells, oxide patches, ISO corners and cargo seals.
    b=t.box
    b(0,0,1.378,6,2.46,2.654,colour,STEEL)
    rim=_tone(colour,1.281)
    for i in range(-13,14):
        x=i*.213
        shade=_tone(colour,rng.uniform(.84,1.19))
        b(x,0,1.399,.093,2.531,2.677,shade,STEEL)
        b(x,0,2.733,.099,2.401,.075,_tone(colour,1.16),STEEL)
    for side in (-1,1):
        for wall in (-1,1):
            b(2.968*side,1.235*wall,1.422,.146,.14,2.747,TAR,STEEL)
            for h in (.136,2.74):
                b(2.959*side,1.234*wall,h,.239,.177,.162,rim,STEEL)
                b(2.966*side,1.234*wall,h+.081,.128,.093,.021,BLACK)
            b(2.997*side,.579*wall,1.39,.082,1.067,2.439,_tone(colour,.836),STEEL)
            for j in range(4):b(3.025*side,.611*wall,.628+j*.538,.056,1.035,.152,_tone(colour,1.126),STEEL)
            for j in range(3):b(3.077*side,1.107*wall,.366+j*1.059,.168,.231,.108,'937458',RUST)
        for z in (.141,2.719):
            b(side*2.942,0,z,.172,2.448,.128,'646664',STEEL)
            b(0,side*1.232,z,5.912,.122,.127,'535454',STEEL)
        for j in [-.95,-.26,.26,.95]:
            b(side*3.081,j,1.396,.071,.073,2.593,'a5a497',STEEL)
            for z in (.766,1.867):b(side*3.109,j,z,.094,.139,.088,'625d59',STEEL)
        for i in range(8):
            # Chipped paint on the stationary upper rail.
            x=rng.uniform(-2.629,2.614)
            z=rng.uniform(2.18,2.65)
            t.poly([(x,1.271*side,z),(x+.049,1.271*side,z+.005),(x+.039,1.271*side,2.678),(x-.057,1.271*side,2.638)],'886239',RUST)
        b(side*1.968,1.277,1.686,1.02,.018,.698,'a99677')
        for j in range(4):b(side*1.968,1.297,1.499+j*.109,.864-j*.078,.01,.052,'50483d')
    for j in range(11):
        x=rng.randint(-12,12)*.213
        y=rng.uniform(-.865,.832)
        t.poly([(x-.039,y-.175,2.772),(x+.039,y-.168,2.772),(x+.016,y+.089,2.772),(x-.029,y+.308,2.772)],'8f6443',RUST)
    code=rng.choice(('13','21','48','06','77','51'))
    t.text('HARBOR   /   '+code,0,1.278,1.67,2.1,.45,'e3d8b8',PAPER)
    b(-2.059,.17,2.774,.528,.392,.009,'524d45',STEEL)
    for i in range(-3,4):
        t.quad(-2.059+i*.054,.17,2.782,.022,.343,'c4b599',PAPER)
    for dx in (-2.716,2.716):
        for a in (-1,1):
            t.box(dx,a*1.281,2.384,.229,.033,.471,'c89237',STEEL,roll=.104*a)
            t.box(dx,a*1.302,2.394,.189,.016,.106,'292c2f',STEEL,roll=.301*a)


def bench(t,rng):
    b=t.box
    for a in (-1,1):
        x=.891*a
        b(x,-.061,.386,.092,.586,.096,'49484a',STEEL)
        b(x,-.069,.227,.153,.403,.334,'363735',STEEL,lean=-.127)
        b(x,-.026,.081,.182,.684,.083,'443e37',RUST)
        b(x,.071,.604,.073,.064,.442,IRON,STEEL)
        b(x,-.079,.807,.083,.39,.079,'5b5d58',STEEL)
        b(x,-.304,.813,.083,.066,.897,IRON,STEEL,lean=.16)
    damaged=rng.random()<.533
    for j in range(4):
        oak=rng.choice(('815d40','866648','78553e','704f3a'))
        for at,limit in ((0,None),) if not (damaged and j==1) else ((-.702,.996),(.789,.81)):
            b(at,-.279+j*.149,.51,2.38 if limit==None else limit,.134,.097,oak,roll=0 if limit==None else (-.086 if at>0 else .04))
        if j!=2 or not damaged:
            b(0,-.342-j*.024,.685+j*.154,2.38,.091,.117,oak,lean=.153)
        else:
            b(-.403,-.397,.978,1.569,.091,.117,oak,lean=.151,roll=.037)
            b(.757,-.409,.957,.836,.094,.099,oak,lean=.153,roll=-.139)
    if damaged:
        b(.46,.386,.111,.824,.146,.068,'816343',yaw=.217)
        b(.017,.437,.109,.419,.077,.064,'765336',yaw=-.371)
    elif rng.random()<.688:
        with t.frame(rng.uniform(-.624,.497),0,.57,rng.uniform(-.346,.34)):
            _paper(t,.414,.447,'c3baa4',True,rng)


def damaged_rail(t,w,rng):
    # One impact buckles the handrail and splays nearby bars in the same direction.
    n=max(4,round(w/.36))
    strike=rng.uniform(-w*.26,w*.26)
    bend=rng.uniform(-.29,.29)
    depth=rng.uniform(.247,.523)
    def node(i,z):
        x=-w*.5+w*i/n
        hit=max(0.,1.-abs(x-strike)/1.68)
        return x+hit*bend*z,hit*depth*.57*z,.048+z*(1.-.344*hit)
    for i in range(n+1):
        if i%6==0 or i==n:
            x,y,z=node(i,0)
            t.box(x,y,z+.061,.149,.198,.097,IRON,STEEL)
        a=node(i,.096)
        b=node(i,1.251)
        _tube(t,a,b,.041 if i%6 else .056,'686b6d',5)
    for z in (.247,1.096,1.248):
        pairs=[]
        for i in range(n+1):
            x,y,height=node(i,z)
            pairs.append(((x,y+.035,height+.055),(x,y+.035,height-.042)))
        _belt(t,pairs,'747572',STEEL)
        _belt(t,[((x,y-.083,h),(x,y,h)) for (x,y,h),_ in pairs],'82817c',STEEL)
    for side in (-1,1):
        t.box(w*.443*side,.069,1.139,.342,.035,.132,'a1442e',STEEL)


def signal_detail(t,traffic,rng):
    """Galvanised cover, old notices, tie bands and a visor over each signal lens."""
    for k in (.862,1.42,3.064):
        t.cyl(0,0,k,.177 if k<1 else .11,.051,'848585',STEEL,8)
    t.box(0,-.135,1.256,.243,.176,.373,'4f595f',STEEL)
    t.box(0,-.226,1.31,.094,.019,.083,'a89768',FABRIC)
    if rng.random()<.513:
        with t.frame(0,0,0,rng.uniform(-.696,.696)):
            t.box(.002,.105,1.692,.265,.036,.393,'b2a88e',FABRIC,roll=.094)
            t.box(-.029,.126,1.797,.175,.012,.036,'69332b',FABRIC)
            t.box(.015,.13,1.711,.138,.009,.091,'494747',FABRIC)
    if traffic:
        _tube(t,(0,0,5.351),(0,3.761,4.811),.023,'3d4144')
        t.box(0,4.614,4.867,.264,.215,.207,'333b40',STEEL)
        for a in (-1,1):
            for j in (-1,0,1):
                t.box(a*.301,4.59,4.301+.374*j,.239,.39,.039,'3a4143',STEEL)
            t.box(a*.188,0,2.59,.193,.327,.533,'393e42',STEEL)
            t.box(a*.294,0,2.59,.017,.267,.453,'151a1f')
            t.box(a*.308,0,2.616,.024,.15,.196,'d6573f','Weak')
        t.box(0,.849,3.633,.095,2.036,.491,'404a4b',STEEL)


def _bus_skin(t,rng):
    """Transit body, lower stainless skirts and route 27 fleet markings."""
    from vehicles import _wheel
    b=t.box
    teal='356b6a'
    ivory='c9bea3'
    sill='626b68'
    tyre_centres=[-3.22,2.733]
    b(0,0,.523,2.064,9.658,.289,'202329',STEEL)
    # Floor is a level well that remains visible through both broken doors.
    b(0,.11,.819,2.305,9.474,.182,'474745',STEEL)
    b(0,-.093,.935,.653,8.913,.035,'3f403e','Plate')
    for a in (-1,1):
        for y in tyre_centres:
            _wheel(t,y,a,1.211,.479,scorched=(y>0 and a==1))
            b(.941*a,y,.951,.49,1.082,.241,'3b3e3e',STEEL)
            for k in range(6):
                u=k*tau/6
                _tube(t,(a*1.253,y+.131*cos(u),.471+.131*sin(u)),(a*1.265,y+.131*cos(u),.471+.131*sin(u)),.019,'514a43',5)
        # Molded skirt rises in two arches just clear of the wheel wells.
        stations=[(-4.871,.424),(-4.627,.318)]
        for y in tyre_centres:
            stations.append((y-.653,.308))
            stations.extend((y-.553*cos(tau*j/24),.451+.548*sin(tau*j/24)) for j in range(13))
            stations.append((y+.653,.308))
        stations.extend([(4.227,.316),(4.617,.342),(4.874,.403)])
        side=[]
        for y,z in stations:
            x=(1.207-.147*max(0.,abs(y)-4.649)/.225)*a
            side.append((x,y,z))
        _belt(t,[(p,(p[0],p[1],1.282)) for p in side],teal,'Car')
        _belt(t,[((x+.012*a,y,z+.077),(x+.012*a,y,z)) for x,y,z in side],sill,STEEL)
        _belt(t,[((x,y,z),(x-.136*a,y,z)) for x,y,z in side],'2c3031',STEEL)
        b(1.201*a,0,1.318,.065,9.316,.175,ivory,'Car')
        b(1.214*a,0,1.152,.042,9.331,.071,'d18b3b','Car')
        b(1.201*a,0,1.391,.098,9.355,.046,'4a5254',STEEL)
        for j in range(12):
            y=-4.476+j*.831
            if abs(y+3.22)>.68 and abs(y-2.733)>.68:
                b(a*1.219,y,.644,.016,.02,.629,'313837',STEEL)
        for k in range(41):
            y=rng.uniform(-4.449,4.483)
            z=rng.uniform(.456,1.187)
            if (abs(y+3.22)<.69 or abs(y-2.733)<.67) and z<1.076:continue
            pts=[(a*1.224,y+.193,z+.014),(a*1.226,y+.056,z+.031),
                 (a*1.225,y-.171,z-.011),(a*1.224,y+.042,z-.024)]
            t.poly(pts,rng.choice(('734f3e','664831','937559','4c4037')),RUST)
        # Lower utility compartment, louvers and amber side indicators.
        for y in (-4.229,-2.202,.034,1.879,4.416):
            b(a*1.229,y,.59,.036,.178,.089,'313334',STEEL)
            b(a*1.253,y,.59,.024,.133,.057,'ef942c','Weak')
        b(a*1.226,-4.193,.864,.046,.688,.412,'535a5b',STEEL)
        for j in range(5):b(a*1.252,-4.193,.722+.072*j,.036,.582,.036,'202329',STEEL)
    # Farebox ad, with a custom wave logo and detached corner.
    for a in (-1,1):
        side=1.244*a
        span=3.365 if a<0 else 2.539
        mid=-.217 if a<0 else .508
        with t.frame(side,mid,0,a*pi*.5):
            b(0,0,.831,span,.018,.647,'202f36',STEEL)
            b(0,.012,.831,span-.074,.015,.593,'714132','Paint')
            x=-span*.5+.368
            for j in range(9):
                u=(j-4)*.061
                h=.084+.307*abs(sin(5.1*j))
                t.box(x+u,.029,.823,.035,.013,h,'f0b65e','Paint')
            t.text('BAY   97.3',.291,.031,.871,span-.979,.302,'d4bb8a','Paint')
            for j in range(3):b(.291,.032,.666-j*.039,span-1.092-.163*j,.011,.017,'ab9975',STEEL)
            t.poly([(span*.5-.288,.047,.522),(span*.5-.045,.042,.528),(span*.5-.072,.046,.708),(span*.5-.143,.047,.614)],'806653',RUST)
    # Lower caps, overrun bumpers, windscreens and route display.
    for a in (-1,1):
        with t.frame(0,0,0,0 if a>0 else pi):
            b(0,4.811,.881,2.183,.144,.935,teal,'Car')
            b(0,4.883,1.293,2.124,.046,.157,ivory,'Car')
            b(0,4.892,1.158,2.192,.047,.056,'d18b3b','Car')
            b(0,4.884,.613,2.164,.137,.219,'3d4240',STEEL)
            b(0,4.943,.651,2.151,.046,.038,'96958b',STEEL)
            b(0,4.973,.587,.421,.022,.138,'b7a57d',STEEL)
            for k in (-1,1):
                b(k*.864,4.877,.902,.424,.078,.239,'27292a',STEEL)
                for m in (-1,1):
                    _tube(t,(k*.849+.097*m,4.905,.903),(k*.849+.097*m,4.95,.903),.077,
                          ('b9ae90' if a>0 else 'a03427'),9,'Glass' if k==1 else 'Weak')
                b(1.064*k,4.797,1.964,.085,.104,1.848,ivory,'Car')
                _tube(t,(1.06*k,4.824,.497),(1.192*k,4.684,.489),.065,IRON)
                b(.924*k,4.848,2.92,.127,.083,.089,'dd822e','Weak')
            b(0,4.766,2.776,2.186,.153,.419,teal,'Car')
            b(0,4.851,2.76,1.682,.046,.361,'1f2222',STEEL)
            t.text('27   EVAC',0,4.887,2.767,1.491,.228,'e8ac5f','Weak' if a>0 else FABRIC)
            if a>0:
                t.text('HTA',0,4.896,.92,.543,.166,'decca2',FABRIC)
            else:
                b(0,4.908,.922,.944,.033,.371,'262d30',STEEL)
                for i in range(5):b(0,4.934,.803+i*.063,.869,.023,.024,'5b5f5e',STEEL)
        # Impact damage leaves an open front frame, including jagged glazing.
        for side in (-1,1):
            def pane(u,v):
                return side*(.045+.95*u),a*(4.815-.049*v),1.382+1.167*v
            if a>0:
                _broken_window(t,pane,rng)
                _tube(t,pane(.93,.049),pane(.321,.115 if side>0 else .512),.018,'191b1e')
            else:
                t.poly([pane(0,0),pane(1,0),pane(1,1),pane(0,1)],'1c2a31','Glass')
                _tube(t,pane(.01,.734),pane(.986,.734),.029,IRON)
        _tube(t,(0,a*4.817,1.354),(.135 if a==1 else 0.,a*4.749,2.564),.049,'525a5b')


def _broken_window(t,project,rng):
    for j in range(8):
        u=(j+.487)*.125
        for edge in (0,1):
            if rng.random()<.31:continue
            h=rng.uniform(.019,.16) if rng.random()>.109 else rng.uniform(.199,.333)
            points=[project(u-.057,edge),project(u+.057,edge),project(u+rng.uniform(-.061,.063),edge+h*(1-edge*2))]
            t.poly(points,rng.choice(('49616a','6d8a92','3b5057','283338')),'Glass')


def _bus_windows(t,rng):
    b=t.box
    for side in (-1,1):
        x=side*1.191
        # Swept waistline, riveted crown and eight framed lights per side.
        b(x,0,2.702,.112,9.417,.362,'c7bea6','Car')
        b(x,0,2.833,.129,9.419,.096,'32706e','Car')
        for k in range(9):
            b(x,-4.68+k*1.17,1.942,.112,.088,1.314,'525958',STEEL)
        for k in range(8):
            yc=-4.095+k*1.17
            if side==1 and k in (2,7):
                # Folding doors, abandoned half open. The handrails tilt into
                # the cabin, not out into the player's circulation path.
                b(x-.415,yc,1.608,.031,1.137,1.881,'182126',STEEL)
                for sign in (-1,1):
                    with t.frame(x+.025,yc+sign*.555,0,sign*(.103 if k==2 else .324)):
                        b(0,-sign*.265,1.603,.065,.504,1.858,'374448',STEEL)
                        b(.036,-sign*.269,1.861,.031,.399,1.218,'22363f','Glass')
                        b(.039,-sign*.265,.949,.048,.441,.315,'535c5a',RUST)
                        b(.059,-sign*.462,1.431,.05,.037,1.056,'d39836',STEEL)
                b(x+.018,yc,.624,.115,1.119,.071,'dbab62',STEEL)
                continue
            def window(u,v):
                return side*(1.206-.033*v),yc+(u-.5)*1.077,1.401+v*1.133
            if (side==1 and k in (0,5,6)) or (side==-1 and k in (1,4,6,7)):
                _broken_window(t,window,rng)
                _tube(t,window(.967,.727),window(.073,.88),.017,IRON)
            else:
                t.poly([window(0,0),window(1,0),window(1,1),window(0,1)],rng.choice(('22353b','273a41','203037')),'Glass')
                _tube(t,window(.005,.732),window(.997,.732),.026,'909695')
                _tube(t,window(.5,.735),window(.5,.983),.018,'646a69')
        for y in (-3.53,-1.267,1.163,4.26):
            b(side*1.244,y,2.674,.032,.166,.098,'ce762f','Weak')
        # Vinyl fleet number and rear route-change notice.
        t.text('427',side*1.253,-4.118,2.663,.519,.175,'2c4544',FABRIC,side*pi*.5)
        b(side*1.224,2.626,1.673,.024,.387,.462,'a89a74',PAPER,lean=.094)
        b(side*1.241,2.649,1.772,.014,.311,.085,'753c2b',PAPER,lean=.094)


def _bus_cabin(t,rng):
    b=t.box
    # Paired passenger seats retain a conspicuous aisle. A missing roof panel
    # leaves two overturned seats, the driver console and the fare reader visible.
    for side in (-1,1):
        for j in range(7):
            if side>0 and j in (2,6):continue
            colour=rng.choice(['4d6e68','595e58','4c5860','394947'])
            y=-3.912+j*1.076
            with t.frame(.741*side,y,.943,rng.uniform(-.049,.051) if j<5 else rng.uniform(-.246,.283)):
                b(0,0,.239,.146,.309,.483,IRON,STEEL)
                b(0,.023,.531,.71,.548,.129,colour)
                b(0,-.211,.803,.723,.119,.622,colour,lean=.079 if j!=5 else -.402)
                b(0,-.258,1.106,.697,.082,.069,'b3a88a',STEEL)
                _tube(t,(-.337,.243,.612),(-.338,-.202,.709),.023,IRON)
        for y in [-3.411,-1.232,.891,2.43]:
            _tube(t,(.398*side,y,.91),(.421*side,y,2.742),.026,'c19049')
        _tube(t,(.422*side,-4.487,2.526),(.422*side,2.729,2.526),.034,'ce984a')
        for j in range(6):
            y=-2.901+j*.981
            _tube(t,(.423*side,y,2.537),(.415*side,y+.014,2.283),.022,'57544b')
            _tube(t,(.423*side,y-.065,2.271),(.423*side,y+.084,2.271),.025,'d1b780')
    b(-.526,3.49,1.204,.171,.398,.559,IRON,STEEL)
    b(-.508,3.499,1.435,.647,.596,.158,'34454a')
    b(-.521,3.243,1.739,.646,.142,.726,'26363d',lean=.147)
    b(-.525,3.179,2.091,.497,.154,.156,'3c474b')
    b(-.231,4.423,1.221,1.661,.5,.407,'323838',STEEL)
    b(-.474,4.312,1.476,.852,.322,.203,'232728',STEEL)
    _tube(t,(-.568,4.186,1.345),(-.52,3.977,1.71),.048,'272c2e',7)
    def steering(a):
        return -.518+.232*cos(a),3.972+.182*sin(a),1.707+.138*sin(a)
    for i in range(12):
        _tube(t,steering(tau*i/12),steering(tau*(i+1)/12),.022,'262927',6)
        if i%4==0:_tube(t,(-.518,3.972,1.707),steering(tau*i/12),.031,IRON)
    b(.106,3.943,1.418,.279,.298,.971,'4f5551',STEEL)
    b(.113,3.964,1.928,.326,.329,.207,'987644',STEEL,lean=.273)
    b(.124,3.951,2.035,.219,.172,.024,BLACK,lean=.273)
    _tube(t,(.374,4.039,.947),(.467,4.192,1.911),.038,'d59b48')
    _tube(t,(.467,4.192,1.911),(.894,4.307,1.616),.032,'c99543')
    _tube(t,(.894,4.307,1.616),(1.132,4.487,2.413),.041,IRON)
    for i in range(11):
        with t.frame(rng.uniform(-.155,.914),rng.uniform(2.511,3.723),.968+.0027*i,rng.uniform(0,pi)):
            _paper(t,.22,.29,rng.choice(FOLIOS),i%2==0,rng)


def _bus_roof(t,rng):
    from vehicles import _air_unit
    b=t.box
    # Radius at the eaves and a roof peeled back above the driving position.
    for side in (-1,1):
        stations=[-4.76,-4.11,-3.55,-2.51,-1.32,-.45,.824,1.561,2.042,2.379,2.783,3.414,4.146,4.738]
        sidewall=[]
        crown=[]
        for y in stations:
            fall=0 if y<2.173 else (.149 if side==1 else .064)*cos(4.26*y)
            sidewall.append(((1.219*side,y,2.857),(1.103*side,y,3.023+fall*.33)))
            crown.append(((1.103*side,y,3.023+fall*.33),(.929*side,y,3.081+fall)))
        _belt(t,sidewall,'77807c',STEEL)
        _belt(t,crown,'a4a395',STEEL)
        for k in range(8):
            b(.983*side,-4.068+k*.923,3.081,.041,.621,.026,'5a6363',STEEL)
        _tube(t,(side*1.141,-4.19,3.024),(side*1.085,2.514,3.113),.026,IRON)
    b(0,-1.629,3.008,1.905,6.282,.146,'ad9a7e',RUST)
    b(0,-3.086,3.104,1.792,2.994,.058,'696e68',STEEL)
    _air_unit(t,0,-3.453,3.121,1.247)
    for i in range(12):
        b(.11*i-.601,-2.316,3.148,.054,.521,.044,'313736',STEEL)
    # One sprung emergency hatch and a crushed exit placard.
    b(0,-.811,3.087,1.115,.889,.069,'343838',STEEL)
    b(.073,-.737,3.164,1.019,.763,.071,'927654',RUST,yaw=-.12,lean=.114)
    t.text('EXIT',.045,-.714,3.228,.631,.226,'ede0ba',FABRIC,yaw=-.12,ground=True)
    for j in (-1,1):
        _tube(t,(j*.791,-4.334,3.113),(j*.791,1.336,3.115),.035,'474f50')
        for k in range(5):
            x=.707*j
            b(x,-3.929+k*1.208,3.129,.144,.092,.1,'7e6339',RUST)
    # Alternating torn strips, upper skin folded back from the windshield.
    for i in range(13):
        x=-.944+i*.146
        y=1.662+rng.uniform(.089,.803)
        rise=rng.uniform(.106,.394)
        col=rng.choice(('9a9a8f','777d76','948064','9e8c72'))
        pts=[((x,1.444,3.078),(x+.146,1.444,3.078)),
             ((x,1.675,3.065),(x+.146,1.646,3.079)),
             ((x+.036,y-.13,3.133+rise*.42),(x+.141,y-.11,3.079+rise*.38)),
             ((x+.048,y,3.124+rise),(x+.121,y-.084,3.116+rise))]
        _belt(t,pts,col,RUST if i%4==1 else STEEL)
    # Cross-brace wrenched off at one end, leaving the cab open.
    _tube(t,(-1.034,2.77,2.986),(.298,2.918,2.802),.052,'655240')
    _tube(t,(.298,2.918,2.802),(.915,2.31,2.983),.045,'98714c')
    _tube(t,(-.948,4.186,3.055),(-.638,3.616,2.947),.042,'8a7250')
    _tube(t,(-.638,3.616,2.947),(-.701,3.142,2.198),.033,'635c51')
    b(0,4.666,2.983,1.965,.25,.091,'91988e',STEEL)
    for i in range(17):
        x=rng.uniform(-.911,.856)
        y=rng.uniform(-1.526,1.33)
        length=rng.uniform(.097,.351)
        t.poly([(x-.033,y,3.084),(x+.042,y-.097,3.084),(x+.014,y+length,3.084)],'956b4b',RUST)


def emergency_bus(t):
    """Ten-metre evacuation wreck, front at local +Y. No gameplay anchors."""
    rng=Random(270617)
    start=len(t.verts)
    _bus_skin(t,rng)
    _bus_windows(t,rng)
    _bus_cabin(t,rng)
    _bus_roof(t,rng)
    # Transform every panel, badge and handrail together. The front-right
    # suspension collapses and the driver-side windscreen pillar kinks inward.
    ox,oy,oz,c,s=t.pose
    local=[]
    for i in range(start,len(t.verts)):
        bx,by,bz=t.verts[i]
        u,v=bx-ox,-by-oy
        x,y,z=c*u-s*v,s*u+c*v,bz-oz
        fore=max(0.,min(1.,(y+3.8)/8.70))
        right=max(0.,min(1.,(x+1.26)/2.52))
        high=max(0.,min(1.,(z-.03)/.63))
        crush=max(0.,min(1.,(y-3.462)/1.51))
        sag=high*(.036+.114*fore+.217*fore*right+.036*sin(y*1.283))
        dent=crush*(.019+right**2*.574)*(.93+.157*cos(7*x+1.4*z))
        # The aluminum destination board twists as one rigid panel. Keeping the
        # back plate and glyphs coplanar prevents dents swallowing the lettering.
        if z>2.49 and y>4.4:
            dent=crush*(.033+.153*right)
        z2=max(.0,z-sag-.092*crush*right*high)
        y2=y-dent
        x2=.967*x+z2*(.024*fore+.006)-.095*crush*right*high+.018*crush*sin(z*8.14)
        local.append((x2,y2,z2))
    # Centre the deformed body on the same footprint as its physics proxy.
    xlo,xhi=min(q[0] for q in local),max(q[0] for q in local)
    ylo,yhi=min(q[1] for q in local),max(q[1] for q in local)
    for i,(x,y,z) in enumerate(local,start):
        x2=2.6*(x-xlo)/(xhi-xlo)-1.3
        y2=10.*(y-ylo)/(yhi-ylo)-5.
        t.verts[i]=(ox+c*x2+s*y2,-oy-c*y2+s*x2,oz+z)

