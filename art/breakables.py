"""Street interactables for the native and browser editions.

Each mesh has a self-contained vertex-paint palette and a ground pivot. The
flying fragment pivots about its centre of mass. Only Steel and Weak are used.
"""
from math import sin, cos, tau, pi, hypot
from random import Random
from studio import Sculpture

GROUP='Street interactables'
METAL='Steel'
INK='17212b'
SHADOW='342c29'
GREY='647076'
SLATE='34424f'
LIP='a7aca5'
WHITE='fffde5'
GOLD='ffb420'
LIGHT='ffde45'
RED='ef3521'
RUST='6e3829'
SOOT='251f1e'


def flame(fn):
    """Safety diamond and a cut-out two-colour flame. fn maps decal UV to skin."""
    def diamond(r):
        return [(-r,0),(0,r),(r,0),(0,-r)]
    fn(diamond(1.),0,INK,METAL)
    fn(diamond(.912),1,LIGHT,'Weak')
    fn([(-.44,-.39),(.44,-.39),(.39,-.47),(-.39,-.47)],2,INK,METAL)
    fn([(-.298,-.321),(-.444,-.111),(-.372,.201),(-.229,.064),
        (-.066,.311),(-.114,.627),(.155,.447),(.269,.192),
        (.247,.013),(.399,.157),(.447,-.127),(.314,-.316),(.156,-.341),
        (-.162,-.345)],2,INK,METAL)
    fn([(-.155,-.338),(-.19,-.151),(-.076,.056),(-.043,.272),
        (.116,.101),(.192,-.13),(.124,-.34)],3,GOLD,'Weak')


def _slice(poly,u,keep_right):
    """Clip a warning label along each wrinkle of the round drum."""
    output=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        f0=(a[0]>=u)==keep_right
        f1=(b[0]>=u)==keep_right
        if f0:
            output.append(a)
        if f0!=f1:
            t=(u-a[0])/(b[0]-a[0])
            output.append((u,a[1]*(1-t)+b[1]*t))
    # A vertex exactly on the clipping plane belongs to both adjoining
    # faces. Drop duplicate corners to avoid zero-area triangles on export.
    return [p for i,p in enumerate(output) if hypot(p[0]-output[i-1][0],
                                                     p[1]-output[i-1][1])>1e-6]


def oil():
    s=Sculpture()
    rng=Random(415)
    # A single rolled shell with a stamped rim and two raised structural ribs.
    # Adjacent profiles share edges rather than glowing through overlapping cans.
    n=24
    rows=[
        (.392,0.,SHADOW),(.416,.014,GREY),(.418,.047,'962920'),
        (.396,.065,'c43221'),(.396,.133,'9c241d'),
        (.396,.154,RED),(.396,.334,'ae281b'),(.419,.361,'df3323'),
        (.42,.39,'881f1a'),(.396,.422,RED),(.396,.869,'9e2019'),
        (.42,.892,'d12a1c'),(.42,.923,'ff5131'),(.396,.951,'c62418'),
        (.396,1.071,'4f2420'),(.396,1.091,GOLD),(.396,1.136,'60201c'),
        (.396,1.152,RED),(.396,1.225,'aa261b'),(.417,1.241,'b83022'),
        (.42,1.264,'ff633a'),(.403,1.28,'913329'),(.386,1.28,'7d211a'),
        (.376,1.238,'e03021'),(.157,1.238,'d02719')]
    rings=[[(r*sin(tau*i/n),-r*cos(tau*i/n),h) for i in range(n)] for r,h,c in rows]
    for k in range(len(rings)-1):
        s.loft(rings[k:k+2],rows[k][2],'Weak' if k==15 else METAL,caps=False)
    s.poly(rings[0][::-1],SHADOW,METAL)
    s.poly(rings[-1],RED,METAL)
    # Geodesic front, rear and side symbols. Subdivide the larger shapes so
    # that no chord of a label ever cuts through the wall of the drum.
    def sticker(a):
        def wrap(shape,level,c,coat):
            r=.4+level*.0019
            for low,high in ((-1.001,-.5),(-.5,0),(0,.5),(.5,1.001)):
                strip=_slice(_slice(shape,low,True),high,False)
                if len(strip)<3:
                    continue
                points=[]
                for x,y in strip:
                    theta=a+x*.487
                    points.append((r*sin(theta),r*cos(theta),.645+y*.206))
                s.poly(points,c,coat)
        flame(wrap)
    for nside in range(4):
        sticker(nside*pi/2)
    def top(shape,level,c,coat):
        s.poly([(-.037+x*.265,.034-y*.265,1.241+.002*level)
               for x,y in shape],c,coat)
    flame(top)
    # Recessed screw caps and the short batch stencil on the upper belt.
    for x,z,r in ((.226,-.182,.062),(-.227,-.215,.036)):
        s.cyl(x,z,1.247,r,.018,SHADOW,METAL,9)
        s.cyl(x,z,1.261,r*.815,.014,LIP,METAL,6)
        s.box(x,z,1.27,.071 if r>.05 else .04,.017,.008,SHADOW,METAL,yaw=.342)
    for a in (pi/4,pi*1.25):
        with s.frame(sin(a)*.397,cos(a)*.397,.656,a):
            s.text('F-7',0,.002,0,.156,.095,WHITE,METAL)
            for j in range(4):
                w=.127-.012*j
                s.poly([(-w*.5,.003,-.081-j*.021),(w*.5,.003,-.081-j*.021),
                        (w*.5,.003,-.09-j*.021),(-w*.5,.003,-.09-j*.021)],LIP,METAL)
    for k in range(113):
        a=rng.uniform(0,tau)
        y=rng.choice((.088,.16,.313,.441,.851,.973,1.167))+rng.uniform(-.014,.014)
        w,h=rng.uniform(.008,.077),rng.uniform(.004,.036)
        r=.399
        c=rng.choice((RUST,SHADOW,'f87943','aa3024','ab7c68'))
        s.poly([(r*sin(a),r*cos(a),y), (r*sin(a+w),r*cos(a+w),y+h*.67),
                (r*sin(a+w*.84),r*cos(a+w*.84),y+h)],c,METAL)
    return s.build('OilBarrel',(-6.9,3,0),coll=GROUP)


def case_ring(w,d,y,t):
    return [(w-t,d,y),(-w+t,d,y),(-w,d-t,y),(-w,-d+t,y),
            (-w+t,-d,y),(w-t,-d,y),(w,-d+t,y),(w,d-t,y)]


def crate():
    s=Sculpture()
    b=s.box
    rng=Random(174)
    ochre='c27017'
    yellow='ffbe23'
    sea='134349'
    # Impact-resistant double shell, metal feet, seal and top lamp.
    rows=[(.496,.38,0.,.054,INK),(.551,.43,.046,.065,GREY),
          (.551,.43,.113,.065,ochre),(.519,.403,.139,.044,yellow),
          (.519,.403,.723,.044,ochre),(.544,.421,.753,.057,INK),
          (.552,.431,.826,.066,LIGHT),(.552,.431,.864,.066,INK),
          (.552,.431,.889,.066,yellow),(.552,.431,1.086,.066,GOLD),
          (.507,.396,1.145,.077,ochre)]
    rings=[case_ring(*row[:4]) for row in rows]
    for k in range(len(rings)-1):
        s.loft(rings[k:k+2],rows[k][4],'Weak' if k==6 else METAL,caps=False)
    s.poly(rings[0][::-1],INK,METAL)
    s.poly(rings[-1],yellow,METAL)
    # The case is held in a double webbing sling. Separate X and Z buckles
    # catch highlights at the oblique gameplay angle.
    for sign in (-1,1):
        x=.382*sign
        b(x,0,1.145,.079,.758,.033,INK,METAL)
        b(x,0,1.165,.044,.748,.011,GREY,METAL)
        for side in (-1,1):
            z=side*.414
            b(x,z,.43,.079,.038,.622,INK,METAL)
            b(x,z,.43,.038,.041,.604,GREY,METAL)
            b(x,z,.945,.086,.052,.331,INK,METAL)
            b(x,z,.919,.103,.080,.155,LIP,METAL)
            b(x,side*.451,.925,.061,.008,.079,INK,METAL)
            b(x,side*.453,.939,.035,.004,.016,GREY,METAL)
            b(x,z,.233,.121,.067,.053,GREY,METAL)
            # Bumper rails, wraparound corner plates and high-visibility pad.
            xx,zz=sign*.503,side*.372
            b(xx,zz,.443,.061,.066,.758,INK,METAL)
            for y in (.089,1.052):
                b(sign*.506,side*.397,y,.127,.107,.146,INK,METAL)
                b(sign*.533,side*.377,y,.069,.142,.092,GREY,METAL)
                b(sign*.482,side*.433,y,.103,.043,.091,GREY,METAL)
            b(sign*.457,side*.332,1.151,.135,.095,.038,INK,METAL)
            b(sign*.453,side*.326,1.175,.04,.045,.009,LIP,METAL)
    # Rescue crosses with dark blue backing, readable on the lid and faces.
    b(0,0,1.15,.571,.571,.019,sea,METAL)
    b(0,0,1.163,.169,.455,.012,WHITE,'Weak')
    b(0,0,1.165,.455,.169,.012,WHITE,'Weak')
    for sign in (-1,1):
        z=sign*.409
        b(0,z,.465,.442,.013,.439,sea,METAL)
        b(0,sign*.421,.465,.118,.014,.353,WHITE,'Weak')
        b(0,sign*.423,.465,.352,.014,.118,WHITE,'Weak')
        b(0,sign*.43,.982,.394,.027,.083,INK,METAL)
        for k in range(3):
            b((k-1)*.094,sign*.448,.983,.057,.009,.026,
              LIGHT if k==1 else GREY,METAL)
        # Laced side reinforcement. Use layered ribbons instead of cylinder
        # chains so that these instances stay inexpensive on mobile GPUs.
        def ribbon(a,y,c,h,q):
            dd=hypot(a-c,y-h)
            dx=(h-y)/dd*.016
            dy=(a-c)/dd*.016
            xx=(.526+.004*q)*sign
            s.poly([(xx,a+dx,y+dy),(xx,c+dx,h+dy),(xx,c-dx,h-dy),
                    (xx,a-dx,y-dy)],'414547' if q else INK,METAL)
        for k in range(4):
            z=-.344+k*.172
            for q in (0,1):
                ribbon(z,.18+q*.475,z+.172,.655-q*.475,q)
        for yy in (.166,.673):
            b(.528*sign,0,yy,.034,.717,.044,INK,METAL)
        b(.521*sign,0,.433,.029,.665,.069,GREY,METAL)
        for z in (-.258,.258):
            b(.533*sign,z,.42,.036,.053,.502,SLATE,METAL)
        # Folding side handles and hinge pins.
        b(.553*sign,0,.996,.032,.394,.17,INK,METAL)
        b(.559*sign,0,.996,.02,.291,.044,LIP,METAL)
        for side in (-1,1):
            b(.554*sign,.141*side,.961,.024,.037,.091,LIP,METAL)
        for j in range(15):
            # Repeated edge knocks and exposed alloy, independent on each side.
            x0=rng.uniform(-.316,.316)
            z0=sign*.434
            y0=rng.choice((.915,1.054))+rng.uniform(-.013,.011)
            s.poly([(x0,z0,y0),(x0+.029,z0,y0+.012),(x0+.049,z0,y0)],
                   rng.choice((ochre,LIP,SHADOW)),METAL)
            dx=rng.uniform(-.309,.31)
            dz=rng.choice((-.344,.346))+rng.uniform(-.034,.032)
            s.poly([(dx,dz,1.148),(dx+.019,dz-.013,1.148),(dx+.067,dz+.006,1.148)],
                   ochre,METAL)
    return s.build('SupplyCrate',(-8.4,3,0),coll=GROUP)


def wreck():
    """Burnt skirt, sheared shell petals, blackened lid and curved debris."""
    s=Sculpture()
    rng=Random(177)
    n=28
    # Keep the original drum width at the ground for a clean swap.
    p=[(0,.384,SOOT),(.012,.415,'473a36'),(.053,.412,'683d32'),
       (.068,.396,'493932'),(.134,.392,'423033'),(.146,.381,'312726')]
    rings=[[(r*sin(tau*i/n),-r*cos(tau*i/n),h) for i in range(n)] for h,r,c in p]
    for i in range(len(rings)-1):
        s.loft(rings[i:i+2],p[i][2],METAL,caps=False)
    s.poly(rings[0][::-1],SOOT,METAL)
    s.poly(rings[1],SOOT,METAL)
    for j in range(n):
        a=tau*j/n
        left=a-.005
        right=a+tau/n+.003
        radius=rng.uniform(.389,.443)
        high=.32 if j==3 else rng.uniform(.169,.307)
        mid=(left+right)/2+rng.uniform(-.052,.039)
        curl=rng.uniform(-.089,.051)
        def pt(r,t,h):return (r*sin(t),-r*cos(t),h)
        base1,base2=pt(.39,left,.133),pt(.39,right,.133)
        tip1=pt(radius,left+.003,high*.764+.029)
        tip2=pt(radius,right-.003,high*.61+.047)
        kink=pt(min(.449,radius+curl),mid,high)
        for a0,b0,c0 in ((base1,base2,kink),(base1,kink,tip1),(base2,tip2,kink)):
            col=rng.choice(('6b3122','402c29','4e4238','322a24','66291e'))
            s.poly([a0,b0,c0],col,METAL)
            s.poly([(x*.986,z*.986,h-.007) for x,z,h in (c0,b0,a0)],SOOT,METAL)
        for a0,b0 in ((tip1,kink),(kink,tip2)):
            s.poly([a0,b0,(b0[0]*.986,b0[1]*.986,b0[2]-.007),
                    (a0[0]*.986,a0[1]*.986,a0[2]-.007)],'8c5c46',METAL)
    # Pile of crumpled metal, separated into irregular triangular plates.
    for j in range(39):
        r=rng.uniform(.019,.303)
        a=rng.uniform(0,tau)
        with s.frame(r*cos(a),r*sin(a),rng.uniform(.034,.099),a):
            x0=rng.uniform(.039,.081)
            s.poly([(-x0,-.06,0),(x0,-.04,.021),(.036,.06,rng.uniform(.011,.053)),
                    (-.04,.051,.011)],rng.choice((SOOT,'312722','463835','3b302b')),METAL)
    for j in range(8):
        a=(j+.5)*tau/8
        with s.frame(.238*cos(a),.238*sin(a),.079,-a):
            s.box(0,0,0,.172,.092,.039,rng.choice((SOOT,'381f18','593529')),
                  METAL,lean=rng.uniform(-.266,.149),roll=rng.uniform(-.306,.217))
            for k in range(3):
                s.box(rng.uniform(-.063,.063),rng.uniform(-.039,.039),.021,
                      rng.uniform(.015,.049),.011,.007,
                      rng.choice(('c44618','94361c','7d391e','4d332b')),METAL,
                      yaw=rng.uniform(-.36,.31))
    s.cyl(0,0,.026,.363,.032,'1e1b1b',METAL,22)
    return s.build('CharredDrum',(-5.46,3,0),coll=GROUP)


def fragment():
    s=Sculpture()
    # Bent steel torn off the red belt. Duplicate the underside with a real
    # thin edge so one-sided browser pipelines can render a tumbling shard.
    profile=[(-.14,.032,-.018),(-.089,.064,.003),(-.029,.069,.023),
             (.037,.073,.016),(.107,.049,-.002),(.14,.031,-.023)]
    pairs=[[(x,z,h),(x,-z,h+.019*sin(x*21))] for x,z,h in profile]
    for top,c in ((.004,RED),(-.004,SHADOW)):
        points=[(x,z,h+top) for row in pairs for x,z,h in row]
        for j in range(len(pairs)-1):
            i=j*2
            face=(i,i+1,i+3,i+2)
            local=[points[k] for k in face]
            s.poly(local if top>0 else local[::-1],c if j!=2 else RUST,METAL)
    for k in range(2):
        for i in range(len(pairs)-1):
            p,q=pairs[i][k],pairs[i+1][k]
            s.poly([(x,z,h+t) for (x,z,h),t in
                    ((p,-.004),(q,-.004),(q,.004),(p,.004))],GREY,METAL)
    for i in (0,-1):
        p,q=pairs[i]
        s.poly([(x,z,h+t) for (x,z,h),t in ((p,-.004),(q,-.004),(q,.004),(p,.004))],
               'a27761',METAL)
    z0=(max(z for x,y,z in s.verts)+min(z for x,y,z in s.verts))*.5
    s.verts=[(x,y,z-z0) for x,y,z in s.verts]
    return s.build('DrumPetal',(-5.457,3.692,.144),coll=GROUP)


def build():
    """One Blender mesh per asset with no extra parent or transform nodes."""
    return oil(),crate(),wreck(),fragment()
