"""Fog Harbor motor pool.

All distances in metres, wheel contact at z = 0, nose toward local +Y.
The shell, glass, weatherstrips, dents and badges remain editable in Blender.
The game instantiates these mesh variants from Harbour.glb.
"""
from math import sin, cos, pi, tau, atan2, hypot
from random import Random

STEEL='Steel'
GLASS='Glass'
ENAMEL='Car'
CORROSION='Corrode'
GLOW='Glow'
WEAK='Weak'
MATTE='Paint'
SOOT='17181b'
SEAL='101419'
CHROME='a1a9ab'
GUNMETAL='49535b'
DIRT='594f40'
GLINT='607684'
LAMP='ffd9a0'
SIDES=(-1,1)


def _tone(col,f):
    return ''.join('%02x'%min(255,round(int(col[i:i+2],16)*f)) for i in (0,2,4))


def _round(x,y,z,w,d,k):
    return [(x+u,y+v,z) for u,v in [
        (-w+k,-d),(w-k,-d),(w,-d+k),(w,d-k),
        (w-k,d),(-w+k,d),(-w,d-k),(-w,-d+k)]]


def _plate(t,x,y,z,width,depth,height,fillet,col,mat=ENAMEL):
    """Rounded corners and a narrow bright shoulder for overhead views."""
    a,b,c=width*.5,depth*.5,height*.5
    lip=min(.027,c*.42,min(a,b)*.13)
    t.loft([_round(x,y,z-c,a-lip,b-lip,fillet),
            _round(x,y,z-c+lip,a,b,fillet),
            _round(x,y,z+c-lip,a,b,fillet),
            _round(x,y,z+c,a-lip,b-lip,fillet)],col,mat)


def _tube(t,p,q,rad=.017,co=CHROME,n=5,mat=STEEL):
    t.tube(p,q,rad,co,mat,n)


def _belt(t,pts,colour,mat=STEEL):
    """Ribbon through pairs of points, e.g. trim following a body panel."""
    n=len(pts)
    t.add([v for p in pts for v in p],[(i,i+1,i+3,i+2) for i in range(0,n*2-2,2)],colour,mat)


def _wheel(t,y,s,x,R=.361,scorched=False,patrol=False):
    # Radiused tyre shoulder, inset alloy wheel, visible spokes and dark brake.
    n=16
    z=R-.014
    def ring(rad,offset):
        return [(s*(x+offset),y+rad*cos(a*tau/n),z+s*rad*sin(a*tau/n)) for a in range(n)]
    t.loft([ring(R*.84,-.204),ring(R,-.172),ring(R,-.021),ring(.9*R,.009),ring(.694*R,.011)],'1c2023',MATTE)
    t.loft([ring(.70*R,.011),ring(.674*R,.026),ring(.604*R,.026)],'655746' if scorched else CHROME,STEEL)
    t.loft([ring(.584*R,.027),ring(.543*R,.029)],SOOT,STEEL)
    t.loft([ring(.203*R,.03),ring(.189*R,.057)],GUNMETAL if patrol else CHROME,STEEL)
    for j in range(6):
        a=(j+.45)*tau/6
        def pt(r,theta):
            return (s*(x+.039),y+R*r*cos(theta),z+R*r*sin(theta))
        t.poly([pt(.172,a-.208),pt(.625,a+.023),pt(.625,a+.286),pt(.172,a+.217)],'716759' if scorched else ('afb3b3' if not patrol else '606a74'),STEEL)
    # Black inner well and lip. Half-ring starts at the asphalt-facing edge.
    points=[]
    for j in range(13):
        a=-.076+j*(pi+.152)/12.
        points.append(((s*(x-.031),y+cos(a)*(R+.028),z+sin(a)*(R+.028)),
                       (s*(x-.016),y+cos(a)*(R+.073),z+sin(a)*(R+.073))))
    _belt(t,points,'15191d',MATTE)


def _corner_lamp(t,x,y,z,w,h,colour,switch):
    # Horizontal lens with rubber gasket, raised inner lenses and two dividers.
    t.box(x,y,z,w+.061,.056,h+.061,SEAL)
    t.box(x,y+.029,z,w,.042,h,colour,switch)
    t.box(x,y+.043,z-h*.31,w-.016,.025,.022,'b28563',GLASS)
    for i in SIDES:
        t.box(x+w*.196*i,y+.052,z,.019,.021,h+.006,'78807d',STEEL)


def _bumper(t,width,depth,z,burned,rng,nose=True):
    colour=GUNMETAL if not burned else '71624c'
    # Impact crease shifts the near corner down and back without changing extent.
    xs=[-1,-.9,-.52,0,.49,.78,.89,1.]
    damage=[-.14,-.138,-.024,.018,-.013,-.011,.013,.0] if burned else [0]*8
    for h,height,material,col in [(z,.158,STEEL,colour),(z+.087,.045,STEEL,CHROME if not burned else GUNMETAL),(z-.096,.044,MATTE,SOOT)]:
        strip=[]
        for k,u in enumerate(xs):
            az=h+damage[k]
            y=depth-.134*max(0.,(abs(u)-.9)*10)+abs(damage[k])*.13
            strip.append(((u*width,y,az+height*.5),(u*width,y,az-height*.5)))
        _belt(t,strip,col,material)
    for s in SIDES:t.box(s*(width-.04),depth-.267,z-.042*(s<0 and burned),.093,.32,.154,colour,STEEL)
    t.box(0,depth+.014,z+.043,.502,.027,.162,'212931')
    t.box(0,depth+.032,z+.043,.472,.018,.137,'bcb8a3',STEEL)
    for j in range(6):
        t.box((j-2.5)*.058,depth+.045,z+.04,rng.uniform(.012,.041),.008,.087,'222630',STEEL)
    if not nose:
        for j in range(2):
            _tube(t,(-width*.68+j*.11,depth-.33,.281),(-width*.68+j*.11,depth-.022,.281),.052,'858884',8)
            _tube(t,(-width*.68+j*.11,depth-.028,.281),(-width*.68+j*.11,depth-.016,.281),.039,SOOT,8)


def _lightbar(t,y,z,w=1.44):
    # Lens is split into red / clear / blue, with low-profile dark alloy backing.
    for a in SIDES:
        t.box(a*w*.34,y,z+.039,.144,.164,.078,SEAL)
    _plate(t,0,y,z+.094,w,.251,.078,.059,'232a31',STEEL)
    _plate(t,0,y,z+.153,w-.017,.239,.091,.052,'bebbbb',GLASS)
    for a in SIDES:
        material='SirenRed' if a<0 else 'SirenBlue'
        col='ea2631' if a<0 else '3373ec'
        for j in range(3):
            t.box(a*w*(.127+j*.139),y,z+.171,w*.128,.242,.099,col,material)
        t.box(a*w*.275,y,z+.226,.387*w,.039,.021,'d1d0cb',GLASS)
    t.box(0,y,z+.159,.155,.24,.119,'828b89',STEEL)


def _laminate(t,project,damage,rng,normal=(0,.84,.58)):
    """Faceted glass with a muted sky strip, star cracks and missing fragments.
    point(u,v) maps a normalized screen-space sheet onto a raked windshield.
    """
    lift=0.
    def point(u,v):
        x,y,z=project(u,v)
        return x+lift*normal[0],y+lift*normal[1],z+lift*normal[2]
    broken=damage==2
    shade='171b20' if broken else ('25353e' if damage else '1f3240')
    high='374654' if not broken else '26292d'
    def pane(a,b,c,d,col):
        t.poly([point(*p) for p in (a,b,c,d)],col,GLASS)
    pane((0,0),(1,0),(1,1),(0,1),shade)
    lift=.004
    pane((0,.60),(1,.83),(1,.95),(0,.75),high)
    pane((0,.785),(.696,.914),(.664,.936),(0,.815),GLINT if not broken else high)
    if not damage:return
    u,v=rng.uniform(.20,.64),rng.uniform(.33,.63)
    nu=10 if broken else 7
    lo,hi=[],[]
    for j in range(nu):
        phi=j*tau/nu+rng.uniform(-.15,.15)
        dx,dy=cos(phi)*.195,sin(phi)*.293
        f=rng.uniform(.38,.91) if broken else rng.uniform(.13,.27)
        lo.append((u+dx*f,v+dy*f))
        hi.append((min(.991,max(.009,u+dx*rng.uniform(.91,1.66))),min(.991,max(.009,v+dy*rng.uniform(1.04,1.73)))))
    lift=.009
    # Deliberately irregular perimeter around the impact hole.
    for j in range(nu):
        start,end=lo[j],hi[j]
        t.poly([point(u,v),point(*start),point(*lo[(j+1)%nu])],SEAL,GLASS)
        t.poly([point(*start),point(*end),point(start[0]+.015,start[1]+.014)],rng.choice(('7e969b','9cacae','4e686c')),GLASS)
        if j%2==1:
            n=lo[(j+1)%nu]
            t.poly([point(*start),point(*n),point(n[0]+.008,n[1]+.014)],'839a9c',GLASS)


def _coffer(py,width,height,spring):
    # Cross-sections perpendicular to the wheelbase. The shallow shoulder
    # chamfer survives even at the default isometric camera distance.
    w=width
    z=height
    return [(-w*.955,py,spring),(-w,py,spring+.055),(-w,py,z-.092),
            (-w*.931,py,z-.017),(-w*.548,py,z+.01),(0,py,z+.018),
            (w*.548,py,z+.01),(w*.931,py,z-.017),(w,py,z-.092),
            (w,py,spring+.055),(w*.955,py,spring)]


def _sedan_body(t,colour,model,dmg,rng):
    b=t.box
    burnt=dmg==2
    patrol=model=='Patrol'
    cab=model=='Cab'
    # Two wheel arches and the rocker sill are part of the body rather than
    # tyre discs attached straight to the side of a solid box.
    b(0,0,.466,1.496,4.297,.35,'202227')
    sections=[(-2.316,.748,.973,.446),(-2.22,.873,1.014,.413),(-2.01,.927,1.028,.378),
              (-1.94,.929,1.03,.441),(-1.82,.935,1.03,.635),(-1.64,.935,1.026,.744),
              (-1.47,.934,1.022,.745),(-1.26,.935,1.019,.634),(-1.125,.935,1.016,.421),
              (-1.103,.936,1.012,.302),(-.976,.934,1.012,.263),(-.254,.933,1.009,.258),
              (.955,.93,.992,.266),(1.079,.934,.992,.296),(1.119,.932,.991,.428),
              (1.248,.935,.979,.639),(1.432,.932,.975,.743),(1.62,.927,.965,.742),
              (1.824,.92,.951,.63),(1.94,.916,.939,.427),(2.018,.904,.931,.353),
              (2.238,.862,.898,.366),(2.318,.694,.878,.435)]
    shell=[]
    for py,width,top,bottom in sections:
        ring=_coffer(py,width,top,bottom)
        if burnt:
            ring=[(x+.035 if py>1.69 and x<0 else x,
                   py-max(0,py-1.4)*max(0,-x)*.17,
                   z-max(0,py-1.81)*max(0,-x)*.43+.011*sin(6*py+3*x)) for x,py,z in ring]
        shell.append(ring)
    t.loft(shell,colour,CORROSION if burnt else ENAMEL)
    for a in SIDES:
        for y in (-1.545,1.532):_wheel(t,y,a,.946,.349,burnt,patrol)
        # Full-length shoulder line, chrome strip and rocker below door.
        b(.937*a,-.016,.854,.014,4.22,.023,'989994' if not burnt else SOOT,STEEL,lean=-.013)
        b(.937*a,-.016,.796,.015,4.21,.075,SOOT if burnt else _tone(colour,.78),ENAMEL)
        b(.929*a,0,.326,.042,2.218,.079,'202529',MATTE)
        b(.932*a,-.054,.625,.034,2.18,.056,'85817b',STEEL)
        # Wheel mud flaps.
        b(.828*a,-1.962,.321,.188,.043,.368,SEAL,lean=.16)
        if not burnt:
            for i in range(2):
                b(.937*a,(-1.925,1.992)[i],.691,.034,.158,.077,'962a20' if i==0 else 'de8625',GLASS)
    for a in SIDES:
        with t.frame(0,0,0,0 if a==1 else pi):
            _bumper(t,.886,2.364,.469,burnt and a==1,rng,a==1)
            b(0,2.303,.737,1.615,.077,.224,'13191c',STEEL)
            if a==1:
                for j in range(4):
                    b(0,2.356,.686+.044*j,.78,.039,.015,'827f74',STEEL)
                b(0,2.372,.748,.113,.021,.071,CHROME,STEEL)
                for side in SIDES:
                    on=dmg==1
                    if not burnt or side==1:
                        _corner_lamp(t,side*.614,2.32,.76,.394,.124,'ffdd97' if on else 'adad99',GLOW if on else GLASS)
                    b(side*.645,2.327,.401,.209,.066,.092,SOOT)
                    if not burnt:b(side*.645,2.367,.401,.169,.024,.053,'fff0bb' if on else '939997',WEAK if on else GLASS)
                if patrol:
                    for x in (-.332,.332):
                        b(x,2.392,.665,.073,.102,.543,SOOT,STEEL)
                        _tube(t,(x,2.224,.932),(x,2.365,.902),.029,GUNMETAL)
                    b(0,2.394,.675,.703,.075,.06,GUNMETAL,STEEL)
            else:
                b(0,2.312,.886,1.535,.04,.054,GUNMETAL,STEEL)
                for side in SIDES:
                    _corner_lamp(t,side*.593,2.316,.762,.467,.178,'ed2920' if dmg==1 else '8a2425',WEAK if dmg==1 else GLASS)
                    b(side*.425,2.376,.759,.077,.02,.123,'beab8d',GLASS)
    # Rain gutter, aerial, roof trunk lip and two stamped hood creases.
    if not burnt:
        b(0,-2.125,1.047,1.56,.023,.018,'454746',STEEL)
        _tube(t,(-.65,-2.068,1.022),(-.674,-2.187,1.93 if patrol else 1.39),.009,SOOT)
        for a in SIDES:
            _tube(t,(.632*a,1.138,1.007),(.534*a,2.232,.929),.019,_tone(colour,.79))
            _tube(t,(.71*a,1.121,.984),(.724*a,2.224,.907),.011,GUNMETAL)
    if patrol:
        # Stylized white service crest on bonnet and console spotlight.
        t.poly([(-.243,1.526,.992),(.243,1.526,.992),(.203,1.896,.96),(0,1.993,.953),(-.206,1.896,.96)],'c8b684',ENAMEL)
        t.poly([(-.189,1.568,.997),(.186,1.568,.997),(.138,1.849,.975),(0,1.936,.963),(-.143,1.849,.975)],'304258',ENAMEL)
        b(0,1.73,.997,.228,.05,.011,'dec389',ENAMEL,lean=-.084)
        b(0,1.74,1.,.049,.263,.011,'dec389',ENAMEL,lean=-.083)
        _tube(t,(-.827,.92,1.17),(-.827,1.07,1.17),.113,SOOT,10)
        _tube(t,(-.827,1.05,1.17),(-.827,1.087,1.17),.09,CHROME,10)


def _powertrain(t,y,rng):
    # Engine well. Hinged sheet is folded back into three crumple zones.
    b=t.box
    b(0,y,.98,1.408,1.043,.07,SOOT)
    for side in SIDES:
        b(side*.618,y,1.059,.119,.966,.102,'776450',CORROSION)
        b(side*.43,y+.04,1.037,.162,.523,.071,'824932',STEEL)
        _tube(t,(side*.467,y-.29,1.132),(side*.417,y+.331,1.132),.054,GUNMETAL,6)
    b(0,y,1.055,.553,.618,.107,'6d716c',STEEL)
    for i in range(6):b(0,y-.226+.084*i,1.122,.479,.036,.031,CHROME,STEEL)
    b(0,y+.389,1.043,1.14,.105,.147,'5f655e',STEEL)
    for i in range(8):b(.127*i-.433,y+.448,1.048,.021,.027,.123,'a4947f',STEEL)
    with t.frame(0,y-.47,1.02):
        rings=[]
        for i in range(6):
            dy=i*.153
            height=i*.137
            if i>=3:
                height=.415+(i-3)*.092
                dy=.452+(i-3)*.15
            ring=[]
            for k in range(9):
                x=(k-4)*.171
                dent=max(0.,.62-abs(x+.24))
                z=height+rng.uniform(-.05,.026)+dent*.135*sin(i*2.8)
                ring.append((x,dy+dent*.1,z))
            rings.append(ring)
        for i in range(5):
            pairs=list(zip(rings[i],rings[i+1]))
            _belt(t,pairs,'897967' if i%2==0 else '6e6554',CORROSION)
            for a in (0,-1):_tube(t,rings[i][a],rings[i+1][a],.028,'85664e',4)
        _tube(t,rings[-1][0],rings[-1][-1],.031,'98644a',5)
        for k in (-1,1):
            _tube(t,(k*.612,.76,.58),(k*.586,.933,.201),.025,'695f4e')


def _door(t,side,colour,patrol,cab,dmg,ajar,rear,rng,height,coupe):
    """Window and lower door share one front hinge, with a recessed interior."""
    a=side
    forward=-.093 if rear else .959
    frontstop=.934 if rear else .967
    y0,y1=forward-frontstop,forward
    b=t.box
    co='e5e2cf' if patrol else colour
    frame='574d40' if dmg==2 else colour
    # Seams and recess expose the upholstery on the damaged driver's side.
    b(.937*a,(y0+y1)/2,.664,.019,frontstop+.012,.602,SEAL)
    if ajar:
        b(.854*a,.241,1.031,.055,.634,.32,SEAL)
        b(.724*a,.199,1.186,.135,.164,.193,'433e34')
        b(.934*a,.264,.677,.045,.64,.16,'494a45')
    with t.frame(.941*a,y1,0,-.315*a if ajar else 0.):
        b(.015*a,-frontstop*.5,.655,.073,frontstop-.026,.556,co,CORROSION if dmg==2 else ENAMEL)
        b(.058*a,-frontstop*.5,.45,.018,frontstop-.034,.133,'51483c' if dmg==2 else _tone(co,.69),STEEL)
        b(.062*a,-frontstop*.5,.411,.024,frontstop-.023,.036,CHROME,STEEL)
        if not (coupe and rear):b(.076*a,-frontstop*.785,.849,.04,.168,.029,CHROME,STEEL)
        # Tapered side windows and rain deflector. Keep the frame during a fire.
        topfront=-.018 if rear else (-.606 if coupe else -.491)
        topback=-.849 if rear else -.963
        high=height-.096
        def q(u,v):
            back=(-frontstop+.012)*(1-v)+topback*v
            front=-.016*(1-v)+topfront*v
            return a*(-.049-.179*v),back*(1-u)+front*u,.977+(high-.977)*v
        if dmg!=2 or rear:
            t.poly([q(0,0),q(1,0),q(1,1),q(0,1)],'111921' if dmg==2 else '202f3d',GLASS)
            if dmg!=2:
                pts=[q(.157,.048),q(.409,.048),q(.788,.934),q(.548,.934)]
                t.poly([(x+a*.006,y,z) for x,y,z in pts],'354754',GLASS)
                if rear:
                    _tube(t,q(.232,.02),q(.196,1),.016,'435361')
        else:
            for i in range(4):
                t.poly([q(i*.24,0),q((i+1)*.24,0),q(i*.24+.094,rng.uniform(.033,.254))],GLINT,GLASS)
        _tube(t,q(.021,0),q(.021,1),.038,frame,5)
        _tube(t,q(.997,0),q(.997,1),.039,frame,5)
        _tube(t,q(.01,1.),q(1,1),.026,CHROME if dmg!=2 else GUNMETAL,5)
        b(.014*a,-frontstop*.5,.96,.12,frontstop,.061,GUNMETAL,STEEL)
        if not rear:
            _tube(t,(.043*a,-.136,.959),(.131*a,-.145,1.043),.031,'252628')
            b(.143*a,-.142,1.069,.19,.129,.099,frame,ENAMEL,yaw=a*.21)
            b(.143*a,-.207,1.069,.169,.013,.08,'728289',GLASS,yaw=a*.21)
        if patrol:
            b(.059*a,-frontstop*.5,.578,.014,frontstop-.027,.071,'37465a',ENAMEL)
            b(.067*a,-frontstop*.5,.534,.011,frontstop-.03,.018,'d79b4a',ENAMEL)
            if not rear:
                _tube(t,(.063*a,-.445,.74),(.077*a,-.445,.74),.151,'cca153',7)
                _tube(t,(.078*a,-.445,.74),(.083*a,-.445,.74),.103,'3c495b',7)
                b(.092*a,-.446,.74,.012,.135,.028,'e7bd72',STEEL)
                b(.095*a,-.446,.74,.012,.023,.137,'e7bd72',STEEL)
            else:
                t.text('POLICE',.071*a,-.415,.708,.657,.133,'273040',ENAMEL,a*pi*.5)
        if cab:
            for i in range(12):
                t.poly([(.068*a,-(i+u)*frontstop/12.,.678+.079*(i%2+v)) for u,v in [(0,0),(1,0),(1,1),(0,1)]],'302e29',ENAMEL)


def _saloon(t,model,colour,dmg,marks,rng):
    patrol=model=='Patrol'
    cab=model=='Cab'
    fire=dmg==2
    family=model=='Sedan' and colour in ('6b8179','4a555a','b8b5a9')
    coupe=model=='Sedan' and colour in ('394c6a','68322a')
    original=colour
    if fire:colour='706455' 
    b=t.box
    _sedan_body(t,colour,model,dmg,rng)
    # A cabin with raked front and rear windscreens. On wrecks the glass
    # is missing on one side, showing the seats and wheel inside.
    roof=(1.624 if family else (1.502 if coupe else 1.591))-(.076 if fire else 0)
    front=.355 if coupe else .464
    back=-1.951 if family else -1.038
    roof_mid=(back+front)*.5
    roof_depth=(front-back)*.5
    greenhouse='cfd8d6' if patrol else colour
    b(0,-.222,1.055,1.41,1.66,.127,SEAL)
    for a in SIDES:
        _door(t,a,colour,patrol,cab,dmg,dmg==1 and a==1,False,rng,roof,coupe)
        _door(t,a,colour,patrol,cab,dmg,False,True,rng,roof,coupe)
        if family:
            t.poly([(a*.896,-1.039,1.003),(a*.851,-2.245,1.022),(a*.667,back,roof-.061),(a*.719,-.905,roof-.065)],'202e3b',GLASS)
            _tube(t,(a*.842,-2.244,1.025),(a*.665,back,roof-.051),.069,colour,6)
            _tube(t,(a*.878,-1.129,1.044),(a*.713,-1.084,roof-.084),.051,colour,5)
            _tube(t,(a*.837,-2.16,1.041),(a*.886,-1.084,1.027),.042,GUNMETAL,5)
            b(a*.502,-1.745,1.183,.412,.104,.31,'403b32')
        else:
            t.poly([(a*.896,-1.044,1.003),(a*.85,-1.744,1.027),(a*.651,-1.048,roof-.076),(a*.719,-.912,roof-.066)],colour,CORROSION if fire else ENAMEL)
        t.poly([(a*.88,.881,1.),(a*.812,1.231,1.),(a*.644,front-.02,roof-.065),(a*.725,front-.032,roof-.067)],colour,ENAMEL)
        b(.384*a,-.033,1.153,.448,.154,.371,'303336')
        b(.384*a,-.076,1.367,.248,.125,.183,'454744')
        b(a*.434,-.808,1.116,.531,.21,.247,'333433')
    _tube(t,(-.419,.579,1.207),(-.419,.81,1.162),.039,SOOT)
    for j in range(9):
        def at(i):
            a=tau*i/9
            return -.419+.163*cos(a),.589-.078*sin(a),1.207+.141*sin(a)
        _tube(t,at(j),at(j+1),.022,GUNMETAL,4)
    for a in SIDES:
        end=(front if a==1 else back)
        start=1.194 if a==1 else (-2.232 if family else -1.739)
        base=1.013 if a==1 else (1.029 if family else 1.037)
        def project(u,v):
            return (u*2-1)*(.804-.15*v),start*(1-v)+end*v,base+(roof-base-.062)*v
        _laminate(t,project,dmg if a==1 else (1 if fire else 0),rng,(0,a*.61,.79))
        for u in (0,1):_tube(t,project(u,0),project(u,1),.056,colour,6)
        _tube(t,project(0,.02),project(1,.02),.024,SEAL)
        _tube(t,project(0,.98),project(1,.98),.023,SEAL)
        if a==1:
            for u in [.416,.894]:
                p=project(u,.031)
                q=project(u-.328,.119 if not fire else .328)
                _tube(t,p,(q[0],q[1]+.014,q[2]+.016),.014,SOOT)
    t.loft([_round(0,roof_mid,roof-.071,.731,roof_depth+.059,.106),_round(0,roof_mid,roof-.03,.694,roof_depth+.019,.157),_round(0,roof_mid,roof,.584,roof_depth-.049,.16)],greenhouse,CORROSION if fire else ENAMEL)
    for a in SIDES:
        _tube(t,(a*.672,back+.099,roof-.018),(a*.661,front-.116,roof-.019),.012,GUNMETAL,4)
    if family:
        # Raised tailgate and touring rails with two canvas cases tied to the rack.
        for a in SIDES:
            b(a*.558,roof_mid,roof+.081,.046,2.053,.067,'35393a',STEEL)
            b(0,roof_mid+a*.724,roof+.11,1.222,.089,.058,'878f8e',STEEL)
            for k in SIDES:
                b(k*.563,roof_mid+a*.829,roof+.035,.086,.139,.097,SOOT)
        if original=='6b8179' and not fire:
            _plate(t,-.194,-.965,roof+.269,.554,1.357,.262,.077,'544536',MATTE)
            _plate(t,.281,-.898,roof+.246,.391,1.097,.224,.043,'5d6650',MATTE)
            for y in (-1.297,-.47):
                b(-.194,y,roof+.406,.555,.066,.033,'2b2826',STEEL)
                b(.281,y,roof+.359,.395,.061,.03,'8c7653',STEEL)
            for i in range(3):b(0,-.524-.326*i,roof+.107,.986,.071,.042,GUNMETAL,STEEL)
        elif fire:
            _tube(t,(-.531,-1.574,roof+.116),(.567,-1.046,roof+.171),.04,GUNMETAL)
    elif coupe:
        # Rear lip and a small intake stand proud of the lower roofline.
        for a in SIDES:b(a*.512,-2.062,1.094,.079,.111,.184,GUNMETAL,STEEL)
        _plate(t,0,-2.071,1.211,1.622,.19,.095,.041,colour,ENAMEL)
        if not fire:
            b(0,1.706,1.009,.704,.547,.054,_tone(colour,.82),ENAMEL,lean=-.064)
            for k in range(4):b(0,1.499+k*.116,1.06-k*.007,.544,.046,.023,SOOT,STEEL)
            _plate(t,0,-.246,roof+.004,1.026,.704,.034,.075,SOOT,STEEL)
            _plate(t,0,-.246,roof+.02,.957,.642,.022,.061,'2a3b46',GLASS)
    if patrol:
        t.text('06',0,-.55,roof+.007,.727,.537,'273040',ENAMEL,ground=True)
        _lightbar(t,.112,roof)
    if cab:
        _plate(t,0,-.109,roof+.112,.722,.313,.196,.047,'e6aa46',WEAK if dmg<2 else STEEL)
        for a in SIDES:t.text('TAXI',0,-.109+a*.163,roof+.11,.522,.123,SOOT,STEEL,0 if a==1 else pi)
    if dmg:
        for idx,(x,y,w,h,angle) in enumerate(marks):
            # Burnt flaking paint and scratches have a tapered, interrupted edge.
            with t.frame(x*.765,y*.53-.289,roof+.004+.00038*idx,angle):
                t.poly([(-w*.5,-h*.45,0),(-w*.16,-h*.8,0),(w*.47,h*.36,0),(w*.31,h*.252,0)],'493a2c' if fire else '656662',STEEL)
    if fire:
        _powertrain(t,1.685,rng)


def _air_unit(t,x,y,z,scale=1):
    b=t.box
    _plate(t,x,y,z+.115,1.31*scale,.89*scale,.24,.083,'aeb2ab',STEEL)
    t.cyl(x-.23*scale,y,z+.242,.346*scale,.022,SOOT,MATTE,14)
    for i in range(6):
        b(x-.23*scale,y,z+.259,.69*scale,.035,.012,'676966',STEEL,yaw=i*pi/6)
    t.cyl(x-.23*scale,y,z+.274,.104*scale,.011,'a2a2a1',STEEL)
    for j in range(9):b(x+.361*scale,y+(j-4)*.069*scale,z+.248,.361*scale,.026,.021,GUNMETAL,STEEL)


def _van(t,model,colour,dmg,glasses,rng):
    b=t.box
    rescue=model=='Rescue'
    fire=dmg==2
    paint=CORROSION if fire else ENAMEL
    tone='838075' if fire else colour
    stripe='c73f28' if rescue else ('5b5148' if fire else 'd4ae72')
    front,tail=2.89,-2.894
    height=2.644 if rescue else 2.52
    b(0,0,.484,1.705,5.448,.339,SOOT)
    # Hood and A pillars define a separate cab and a flat wall between the cab and the box.
    rows=[(-2.826,.94,1.073,.348),(-2.71,1.031,1.086,.294),(-2.39,1.028,1.086,.283),(-2.323,1.02,1.092,.455),(-2.192,1.02,1.096,.702),(-1.97,1.023,1.096,.802),(-1.78,1.02,1.097,.777),(-1.56,1.026,1.096,.571),(-1.451,1.028,1.105,.303),(1.303,1.026,1.144,.293),(1.43,1.019,1.158,.486),(1.572,1.017,1.161,.693),(1.798,1.013,1.165,.793),(1.928,1.01,1.164,.782),(2.105,1.002,1.154,.701),(2.277,.994,1.152,.38),(2.593,.975,1.119,.375),(2.822,.881,1.042,.434)]
    t.loft([_coffer(*q) for q in rows],tone,paint)
    t.loft([_round(0,-1.114,1.049,1.024,1.752,.046),
            _round(0,-1.114,height-.071,1.024,1.752,.046),
            _round(0,-1.114,height-.031,.977,1.709,.055)],tone,paint)
    t.loft([_round(0,1.481,1.037,1.014,.918,.059),
            _round(0,1.386,1.289,1.,.841,.066),
            _round(0,1.184,2.207,.91,.596,.087)],tone,paint)
    _plate(t,0,1.137,2.264,1.939,1.413,.148,.084,tone,paint)
    # Front sheet is lifted above the cab slope so decals and wipers stay visible.
    def screen(u,v):
        return (2*u-1)*(.941-.099*v),2.255-.466*v,1.301+.904*v
    _laminate(t,screen,dmg,rng)
    for u in (0,1):
        _tube(t,screen(u,0),screen(u,1),.054,tone)
    for u in [.084,.584]:
        _tube(t,screen(u,.018),screen(u+.335,.129),.019,SOOT)
    _plate(t,0,-1.115,height-.047,2.087,3.573,.118,.071,'b7b8af' if rescue else _tone(tone,1.27),STEEL)
    for a in SIDES:
        for y in (-1.91,1.862):_wheel(t,y,a,1.042,.383,fire)
        def flank(u,v):
            return a*(1.021-.088*v),.749+(1.45-.464*v)*u,1.296+.84*v
        t.poly([flank(0,0),flank(1,0),flank(1,1),flank(0,1)],glasses[0 if a<0 else -1],GLASS)
        _tube(t,flank(0,.006),flank(1,.006),.022,SOOT)
        _tube(t,flank(.778,.023),flank(.778,.999),.029,SOOT)
        _tube(t,(a*1.006,2.024,1.37),(a*1.176,2.018,1.421),.03,'565450')
        b(1.166*a,2.026,1.49,.173,.119,.328,SOOT)
        b(1.166*a,1.963,1.49,.154,.013,.301,GLINT,GLASS)
        b(1.041*a,-.094,1.119,.037,5.279,.136,stripe,ENAMEL)
        b(1.038*a,-.066,.981,.036,5.218,.057,CHROME,STEEL)
        b(1.018*a,1.005,.823,.084,.255,.052,SEAL)
        b(1.045*a,.683,1.338,.042,.039,1.925,GUNMETAL,STEEL)
        b(a*1.027,-1.119,.885,.039,3.359,.093,SOOT)
        b(a*1.027,-1.119,height-.23,.04,3.433,.065,CHROME,STEEL)
        b(a*1.027,-.113,.344,.084,2.631,.092,SOOT)
        # Back doors, hinges and number plate.
        b(.49*a,-2.877,1.417,.941,.039,1.936,tone,paint)
        b(.49*a,-2.905,1.749,.784,.022,.756,'1e303d',GLASS)
        b(.49*a,-2.906,1.094,.934,.021,.184,stripe,ENAMEL)
        b(.123*a,-2.932,1.104,.104,.048,.22,GUNMETAL,STEEL)
        for z in (.831,2.069):b(.947*a,-2.922,z,.127,.068,.087,CHROME,STEEL)
        b(.871*a,-2.944,.691,.153,.039,.324,'b23021',WEAK if dmg==1 else GLASS)
        if rescue:
            # Medical livery: orange life-star on ivory with a narrow blue pulse.
            for i in range(3):
                b(1.041*a,-1.857,1.788,.031,.895,.212,'d05231',ENAMEL,lean=i*pi/3)
            t.text('RESCUE',1.056*a,-.439,1.807,1.677,.397,'303b49',ENAMEL,pi*.5*a)
            t.text('H A R B O R',1.056*a,-.456,1.474,1.332,.135,stripe,ENAMEL,pi*.5*a)
            for y in (.345,-2.514):b(1.044*a,y,2.27,.093,.343,.141,'f34a42','SirenRed')
            for i in range(6):
                b(.427*a,-2.919,.503+i*.06,.757,.021,.023,'e69c2d' if i%2 else '793427',ENAMEL,roll=a*.176)
        else:
            b(a*1.036,-.373,1.736,.035,1.697,1.089,_tone(tone,.8),paint)
            b(a*1.054,-.373,1.736,.014,1.607,.997,tone,paint)
            b(a*1.071,-.373,1.69,.022,1.507,.137,'4a5760',paint)
            b(a*1.046,-.215,.873,.115,.223,.073,GUNMETAL,STEEL)
            t.text('QUAY',1.091*a,-1.697,1.753,1.682,.466,'dbd4bc',paint,a*pi*.5)
            for z in (1.246,2.31):b(a*1.051,-1.116,z,.038,3.341,.035,GUNMETAL,STEEL)
        b(.924*a,-1.124,height+.036,.056,3.462,.059,CHROME,STEEL)
    for i in range(-3,4):
        b(.181*i,-1.132,height+.027,.065,3.301,.04,'b2b1a9' if rescue else _tone(tone,.87),STEEL)
    _bumper(t,.963,2.902,.453,fire,rng)
    b(0,2.816,.815,1.709,.095,.302,SEAL)
    for i in range(4):b(0,2.871,.71+i*.06,.912,.038,.021,CHROME,STEEL)
    for a in SIDES:
        _corner_lamp(t,a*.693,2.856,.862,.404,.156,'ffc485' if dmg==1 else 'acaa9f',GLOW if dmg==1 else GLASS)
    b(0,-2.91,.362,1.959,.157,.194,SOOT)
    if rescue:
        _air_unit(t,0,-1.962,height+.052)
        for i in range(3):b(0,-.376,height+.054+i*.005,1.21,.292,.023,'d45a32',ENAMEL,yaw=i*pi/3)
        t.text('07',0,-1.213,height+.067,.595,.366,'304355',ENAMEL,ground=True)
        for a in SIDES:
            # Orange strips follow the stamped hood rather than a floating billboard.
            t.poly([(a*x,y,z) for x,y,z in [(.071,2.384,1.159),(.74,2.376,1.15),(.749,2.563,1.134),(.073,2.581,1.145)]],'be4f2b',ENAMEL)
            b(a*.713,1.735,2.331,.086,.174,.063,'c4883c',STEEL)
        _lightbar(t,1.468,2.331,1.631)
        for a in SIDES:b(.815*a,-2.792,height+.077,.202,.136,.116,'ef3533','SirenRed')
    else:
        # Worn utility roof with a tubular ladder rack and loose diagonal load.
        for y in (.119,-2.286):
            b(0,y,height+.087,2.083,.111,.108,GUNMETAL,STEEL)
            for a in SIDES:b(a*.981,y,height+.144,.063,.116,.268,SOOT)
        for k in range(2):
            _tube(t,(.21+k*.51,-2.663,height+.179),(.16+k*.51,.301,height+.179),.047,CHROME)
        for j in range(9):b(.46-j*.006,-2.446+.31*j,height+.179,.5,.045,.053,CHROME,STEEL)
        b(.461,-2.286,height+.212,.725,.087,.046,'956443',STEEL,yaw=.27)
        b(.422,.119,height+.212,.732,.086,.046,'956443',STEEL,yaw=-.23)
    if fire:
        with t.frame(0,0,.195):_powertrain(t,2.311,rng)


def _tram(t,colour,dmg,glasses,rng):
    b=t.box
    _plate(t,0,0,.695,2.421,11.454,.827,.274,colour)
    _plate(t,0,0,1.946,2.432,11.446,1.825,.298,'c7c3ab')
    _plate(t,0,0,2.993,2.428,11.429,.414,.316,colour)
    _plate(t,0,0,3.238,2.508,11.518,.196,.337,'a49f8f',STEEL)
    for a in SIDES:
        for y in (-4.175,-3.447,3.447,4.175):
            # Small recessed steel wheels seen under the valance.
            _tube(t,(.639*a,y,.321),(1.109*a,y,.321),.314,'22282b',10)
            _tube(t,(1.107*a,y,.321),(1.122*a,y,.321),.213,'74797b',10)
        b(a*1.195,0,.88,.078,10.992,.065,'e4d0a3',STEEL)
        b(a*1.194,0,1.252,.063,10.998,.167,'8a2f23',ENAMEL)
        b(a*1.187,0,2.671,.089,11.043,.053,'7a6e5d',STEEL)
        for i in range(9):
            y=1.193*(i-4)
            col=glasses[i+(0 if a<0 else 9)]
            if i==1 or i==7:
                b(a*1.222,y,1.492,.057,1.079,2.41,'293138',STEEL)
                for j in SIDES:
                    b(a*1.254,y+j*.246,1.483,.043,.451,2.231,'7f7768',STEEL)
                    b(a*1.281,y+j*.246,1.816,.022,.373,1.296,col,GLASS)
            else:
                b(a*1.216,y,2.024,.038,1.112,1.156,'283037',STEEL)
                b(a*1.237,y,2.024,.019,1.041,1.088,col if i!=2 else '655338',GLASS if i!=2 else WEAK)
                b(a*1.255,y,2.228,.031,1.039,.061,CHROME,STEEL)
                if i==5 and dmg==1:
                    for j in range(7):
                        t.poly([(a*1.26,y+dy,2+dz) for dy,dz in ((0,0),(.49*cos(j*tau/7),.5*sin(j*tau/7)),(.45*cos(j*tau/7+.08),.5*sin(j*tau/7+.08)))],'81939b',GLASS)
        for y in (-2.2,1.148):
            t.text('H T A',a*1.235,y,.714,1.04,.194,'cfb477',ENAMEL,a*pi*.5)
        with t.frame(0,0,0,0 if a==1 else pi):
            b(0,5.719,2.02,1.913,.037,1.223,SEAL)
            _laminate(t,lambda u,v:(1.818*(u-.5),5.743,1.457+v*1.125),dmg,rng,(0,1,0))
            b(0,5.767,2.024,.071,.037,1.209,GUNMETAL,STEEL)
            b(0,5.721,2.989,1.729,.069,.318,'272824')
            t.text('19   SOUTHBANK',0,5.766,2.996,1.579,.207,'f3b968',WEAK)
            b(0,5.715,.484,2.061,.139,.135,GUNMETAL,STEEL)
            for i in SIDES:
                _tube(t,(.736*i,5.702,1.156),(.736*i,5.784,1.156),.163,GUNMETAL,10)
                _tube(t,(.736*i,5.771,1.156),(.736*i,5.799,1.156),.133,LAMP,10,GLOW if dmg==1 else GLASS)
            b(0,5.698,.31,.58,.305,.251,'454a4a',STEEL)
    for y in (-3.83,3.83):_air_unit(t,0,y,3.334,1.21)
    for a in SIDES:
        t.text('19',0,4.889*a,3.349,1.006,.669,'534d47',STEEL,pi if a<0 else 0,ground=True)
        for j in range(8):
            b(.974*a,(j-3.5)*1.25,3.339,.224,.751,.057,'66615a',CORROSION)
        for j in range(5):
            b(.493*a,(j-2)*.449,3.418,.171,.128,.135,'484136',STEEL)
        _tube(t,(.157*a,-2.27,3.468),(.162*a,-.78,3.531),.031,GUNMETAL)
        _tube(t,(.162*a,-.78,3.531),(.447*a,-.48,3.52),.031,GUNMETAL)
    for y in (-2.58,2.58):b(0,y,3.4,1.24,.737,.157,GUNMETAL,STEEL)
    for a in SIDES:
        _tube(t,(a*.797,-5.164,3.357),(a*.797,5.101,3.357),.04,CHROME)
        _tube(t,(a*.494,-1.399,3.419),(a*.494,1.308,3.419),.059,GUNMETAL)
        # Collapsed pantograph, barely one metre above the roof.
        _tube(t,(a*.467,-1.325,3.437),(a*.429,1.28,3.966),.065,'504436')
        _tube(t,(a*.429,1.28,3.966),(a*.427,-.779,4.449),.053,'715c49')
        b(0,a*.763,3.394,1.182,.096,.109,GUNMETAL,STEEL)
    for y in (-.924,-.718):b(0,y,4.459,1.963,.056,.066,'6c6251',STEEL)


def fabricate(t,model,colour,damage,glass,scuffs):
    """Create the local mesh once. Instances with the same name reuse its datablock."""
    rng=Random('Harbour motor pool | '+model+colour+str(damage))
    if model=='Tram':
        _tram(t,colour,damage,glass,rng)
    elif model in ('Rescue','Van'):
        _van(t,model,colour,damage,glass,rng)
    else:
        _saloon(t,model,colour,damage,scuffs,rng)

