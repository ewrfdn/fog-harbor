"""The Chainbreaker, a dockhand fused with salvage from a broken mooring.

The character faces +south (+Z in Godot). Mesh origins are anatomical pivots.
Spine starts 1.35 metres above the floor. The throw hand is the oversized R
arm. Its grasp point is (.016, -.94, .19) in ForearmR's Godot local frame.
"""
from math import sin, cos, pi, tau, sqrt
from random import Random

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from studio import Sculpture, empty
from survivors import Carving, Role, tint, blend, FABRIC, METAL, PLATE, GLOW

NAME = 'Colossus'
OIL = '182129'
DEEP = '222A35'
WORK = '354253'
HEM = '5D6C70'
COAT = 'EC5F15'
BRIGHT = 'FF9F28'
BURNT = '78361D'
LIME = 'EADC81'
BONE = 'CBB699'
STEEL = '7D8A8C'
RUST = 'A85A31'
ANCHOR = '535D66'
JADE = '3F7471'
FLESH = 'A45B52'
SKIN = '94867A'
ASH = '695058'
VEIN = '571422'
CUT = '8D2432'
SCAR = 'C0614B'
SOCKET = '240F15'
HEAT = 'F73814'
EMBER = 'FF8E23'
HOT = 'FFD45D'

DOCKHAND = Role(NAME, COAT, WORK, SKIN, '312428', CUT, 1.9, 1.61)


def relief(t):
    """Project scar detail onto the sculpt, before any chains or hardware.

    Sampling only the skin prevents a seam across the sleeve from casting a
    visible shadow a few centimetres off the arm in an oblique camera view.
    """
    verts = [(x, -y, z) for x, y, z in t.verts]
    tree = BVHTree.FromPolygons(verts, t.faces)
    def line(points, normal, width, shade=VEIN, finish=FABRIC, amount=.26):
        axis = Vector(normal).normalized()
        spans = []
        for i,(start,end) in enumerate(zip(points,points[1:])):
            p,q = Vector(start),Vector(end)
            n = max(1,round((q-p).length/(.035 if width>.009 else .023)))
            for j in range(n+(1 if i==len(points)-2 else 0)):
                point = p.lerp(q,j/n)
                contact = tree.ray_cast(point+axis*1.3,-axis,2.6)[0]
                if contact is not None:
                    spans.append(tuple(contact+axis*width*amount))
        if len(spans)<2:
            return
        path = []
        for i,p in enumerate(spans):
            f = sin(pi*i/(len(spans)-1))
            if not path or (Vector(path[-1][0])-Vector(p)).length > .0001:
                path.append((p, width*(.16+.84*f**.584)))
        if len(path)>1:
            t.taper(path,shade,finish,4)
    return line




def ellipse(t, at, long, wide, r, col=ANCHOR, sides=10, smooth=False):
    """A forged link with a bevel that also reads as a specular strip."""
    p, a, b = Vector(at), Vector(long), Vector(wide)
    n = a.cross(b).normalized()
    rows = []
    for i in range(sides+1):
        u = tau*i/sides
        mid = p + a*cos(u) + b*sin(u)
        out = (b*cos(u) - a*sin(u)).cross(n).normalized()
        rows.append([tuple(mid + out*(r*cos(v)) - n*(r*sin(v)))
                     for v in (0, tau/5, 2*tau/5, 3*tau/5, 4*tau/5)])
    t.sculpt(rows, col, METAL, smooth=smooth, caps=False,
             shade=t.cloth(col,.125,hems=(0,sides)))


def chain(t, path, normal, width=.046):
    """Interlock successive links, twisting each one in the chain's frame."""
    points = [Vector(p) for p in path]
    lengths = [(b-a).length for a,b in zip(points,points[1:])]
    count = max(1,round(sum(lengths)/(2.26*width)))
    step = sum(lengths)/count
    ref = Vector(normal)
    for i in range(count):
        along = step*(i+.5)
        for j, length in enumerate(lengths):
            if along <= length:
                break
            along -= length
        axis = (points[j+1] - points[j]).normalized()
        p = points[j] + axis*along
        u = axis.cross(ref).normalized()
        v = axis.cross(u)
        if i%2:
            u = v*.939 + u*.344
        ellipse(t, p, axis*(.714*step), u*width, width*.354,
                t.rand.choice(('626B70','5C6366','76655A','8D7867')))


def blister(t,p,normal,r,hot=True):
    """Shell-like wound with an ember centre and a broken horn rim."""
    c=Vector(p)
    n=Vector(normal).normalized()
    a=n.orthogonal().normalized()
    b=n.cross(a)
    def pos(x,y,z):
        return tuple(c + r*(a*x+b*y+n*z))
    rows=[]
    for k,(z,radius) in enumerate(((-.42,1.15),(-.012,1.04),(.35,.86),(.52,.62),(.366,.488))):
        row=[]
        for j in range(8):
            theta=tau*j/8
            s=radius*(1+.069*sin(theta*3.3))
            row.append(pos(s*cos(theta),s*sin(theta),z+.086*sin(j*2.17)))
        rows.append(row)
    t.sculpt(rows,VEIN,FABRIC,smooth=True,caps=False,
             shade=t.cloth(CUT,.144,bands={0:VEIN,1:SCAR,2:'B6503D',3:'E18048',4:'7D1D20'}))
    t.taper([(pos(0,0,.21),r*.59),(pos(0,0,.46),r*.528),
             (pos(0,0,.61),r*.314),(pos(0,0,.663),r*.141)],HEAT,GLOW,7,axis=a,
            shade=t.cloth(HEAT,.052,bands={0:CUT,1:'E22512',2:'FF7019' if hot else 'DB230F',
                                           3:HOT if hot else 'FF5B21'}))
    if r>.083:
        # Split shell lips form asymmetric crescents, not identical spheres.
        for j in (0,2,5):
            u=tau*j/8+.24*r
            q=pos(1.08*cos(u),1.08*sin(u),.009)
            tip=pos(.588*cos(u+.226),.588*sin(u+.226),.567)
            t.taper([(q,r*.131),(pos(.836*cos(u+.12),.836*sin(u+.12),.441),r*.11),
                     (tip,r*.037)],'AB4737',FABRIC,5,
                    shade=t.cloth('A84034',.112,bands={0:VEIN,1:'BA6243',2:'CF9469'}))


def spur(t,p,q,rad,hook=.022):
    """A compact barnacle spine, cracked and worn at the tip."""
    p,q=Vector(p),Vector(q)
    d=q-p
    wind=Vector((0,hook,0))
    t.taper([(tuple(p),rad),(tuple(p+d*.21+wind*.56),rad*1.03),
             (tuple(p+d*.56+wind),rad*.66),(tuple(p+d*.8+wind*.72),rad*.42),
             (tuple(q),rad*.085)],BONE,FABRIC,7,
            shade=t.cloth(BONE,.118,bands={0:SOCKET,1:'97463A',2:'B68164',3:BONE,4:'A88C78'}))


def leg(t,root,v,label):
    # The upper thigh under the battered oilskin trousers.
    knee=(.067*v,.056,-.626)
    c=WORK if v<0 else '453F4C'
    profile=[(.067*v,.056,-.69,.144,.147),(.067*v,.071,-.584,.164,.164),
             (.046*v,.045,-.526,.177,.18),(.057*v,.048,-.463,.16,.179),
             (.042*v,.017,-.35,.201,.204),(.024*v,.01,-.255,.207,.232),
             (.003*v,0,-.16,.222,.238),(.002*v,0,.028,.231,.216)]
    scar=(.158*v,.133,-.359,(.19,.14,.23),CUT)
    t.form(profile,c,n=12,phase=pi/2,
           distort=lambda k,j,a,x,y,z:(x,y,z+(.035*cos(a*3-.77*k) if k in (2,3,5) else 0)),
           shade=t.cloth(c,.14,zones=(scar,),hems=(1,3,7)))
    t.seam([(.236*v,0,-.1),(.234*v,.02,-.32),(.211*v,.003,-.51)],HEM,.009)
    # Canvas pouch on the intact side. Torn, blood-stained tape on the other.
    if v<0:
        t.box(-.222,.016,-.27,.083,.278,.245,'475153',FABRIC)
        t.box(-.241,.016,-.19,.093,.307,.121,'675D4F',FABRIC)
        for u in (-1,1):
            t.box(-.291,.016+.078*u,-.276,.024,.04,.198,OIL,FABRIC)
            t.box(-.308,.016+.078*u,-.24,.019,.054,.049,STEEL,PLATE)
    else:
        t.form([(.05,.042,z,.182,.197) for z in (-.52,-.45,-.408)],BURNT,n=12,caps=False,
               distort=lambda k,j,a,x,y,z:(x,y,z+.022*sin(a*3)),
               shade=t.cloth(COAT,.137,bands={0:BURNT,1:LIME,2:BURNT}))
        t.fray(.143,.206,-.321,.106,.118,VEIN,count=7)
        t.patch([(.182,.169,-.352),(.108,.22,-.24),(.075,.248,-.15),(.195,.183,-.279)],VEIN)
    thigh=t.join(NAME+'Thigh'+label,root,(.248*v,0,1.35))
    # Articulated knee, front impact guard and oil-stained tall port boots.
    t.form([(0,-.02,-.433,.106,.125),(0,-.043,-.354,.131,.145),
            (0,-.033,-.264,.163,.154),(0,-.019,-.160,.146,.17),
            (0,.008,-.021,.139,.161),(0,.0,.074,.164,.143)],c,n=11,
           shade=t.cloth(c,.132,zones=[(.096*v,.035,-.132,.214,VEIN)]))
    t.form([(0,.13,z,w,d) for z,w,d in ((-.205,.103,.063),(-.14,.163,.096),
            (.013,.178,.098),(.107,.119,.057))],OIL,n=9,box=.69)
    t.form([(0,.191,z,w,d) for z,w,d in ((-.177,.073,.041),(-.107,.131,.069),
            (.022,.147,.062),(.078,.113,.037))],ANCHOR,PLATE,9,box=.71,smooth=False,
           shade=t.cloth(ANCHOR,.129,bands={0:OIL,1:ANCHOR,2:'858177',3:HEM}))
    for i in range(3):
        t.box(0,.255,-.095+i*.047,.192,.023,.014,BRIGHT if i==1 else OIL)
    for z in (-.152,.012):
        t.form([(0,-.018,z+.062*i,.174,.187) for i in (0,1)],'2F2928',n=9,caps=False)
        t.box(v*.161,.037,z+.03,.037,.102,.067,RUST,METAL)
    # Layered soles, steel toe caps and thick rubber gaiters.
    t.form([(0,.115,z,w,d) for z,w,d in ((-.718,.168,.269),(-.685,.186,.305),
            (-.625,.179,.299),(-.59,.176,.281))],OIL,n=12,box=.597,
           shade=t.cloth(OIL,.14,bands={0:'17191A',1:'25262A',2:'222126',3:'554941'}))
    for k in range(7):
        t.box(0,-.116+k*.077,-.707,.282,.048,.033,'232226')
    t.form([(0,.108,-.607,.181,.281),(0,.093,-.542,.175,.292),
            (0,.077,-.486,.169,.267),(0,.023,-.432,.148,.172),
            (0,-.031,-.36,.138,.158),(0,-.031,-.26,.162,.157),
            (0,-.031,-.224,.169,.17)],'473E35',n=12,box=.709,
           shade=t.cloth('4D483E',.138,bands={0:'343131',4:'553B33',6:'825638'}))
    t.form([(0,.275,z,w,d) for z,w,d in ((-.603,.174,.131),(-.539,.168,.13),
            (-.488,.119,.1),(-.47,.103,.064))],ANCHOR,PLATE,9,box=.721,
           shade=t.cloth('666E70',.13,bands={0:'362F29',1:'5D5A53',2:'9C9386',3:STEEL}))
    for j in range(3):
        t.seam([(-.103,.279-.055*j,-.463+.027*j),(0,.288-.053*j,-.461+.028*j),
                (.103,.271-.055*j,-.461+.027*j)],'A19779',.011)
    for z,col in ((-.35,BURNT),(-.321,LIME),(-.286,COAT)):
        t.form([(0,-.03,h,.164,.169) for h in (z,z+.032)],col,n=10,caps=False)
    t.join(NAME+'Shin'+label,thigh,knee)

# (x, south, height over belt pivot, radius across, radius fore/aft)
TORSO = (
    (0,-.012,-.196,.358,.247), (0,-.014,-.105,.411,.263),
    (0,-.013,.106,.396,.266), (.024,.014,.239,.417,.283),
    (.035,.028,.382,.467,.342), (.038,.018,.528,.498,.366),
    (.061,.025,.643,.544,.394), (.068,.046,.784,.606,.417),
    (.063,.041,.931,.684,.393), (.061,.019,1.042,.702,.378),
    (.048,.003,1.145,.662,.346), (.039,-.022,1.225,.536,.332),
    (.015,-.027,1.306,.369,.299), (.003,.006,1.369,.233,.225),
)


def surface(z,a,pad=.0):
    for row,nxt in zip(TORSO,TORSO[1:]):
        if z<=nxt[2]:
            break
    t=max(0,min(1.,(z-row[2])/(nxt[2]-row[2])))
    x,y,_,w,d=[(1-t)*i+t*j for i,j in zip(row,nxt)]
    return (x+(w+pad)*cos(a), y+(d+pad)*sin(a), z)


def flotation(t):
    # One side of a torn PFD survives, dirty day-glo canvas with reflective
    # horizontal welts. Panel ends have distinct tears in front and back.
    n=19
    rows=[]
    for k,z in enumerate((.201,.264,.353,.444,.539,.682,.733,.846,.927,.979,
                          1.072,1.153,1.227,1.304)):
        row=[]
        for j in range(n):
            left=pi*.539+.139*sin(.4*k)+.027*cos(2.3*k)
            right=pi*1.53+.153*sin(.68*k)+.057*cos(k)
            a=left+(right-left)*j/(n-1)
            h=z+.039*sin(a*2.12+.26)+(.042*cos(4.57*j) if k in (0,13) else 0)
            pad=.068+.006*sin(3.8*j)+(.012 if k in (3,5,7,10) else 0)
            row.append(surface(h,a,pad))
        rows.append(row)
    t.sculpt(rows,COAT,closed=False,
             shade=t.cloth(COAT,.137,hems=(0,1,4,9,13),
                           bands={0:BURNT,1:BRIGHT,2:COAT,3:BRIGHT,4:BURNT,5:COAT,
                                  6:BRIGHT,7:'EF8C29',8:COAT,9:BURNT,10:BRIGHT,11:COAT},
                           zones=[(-.251,.367,.938,(.201,.27,.334),VEIN),
                                  (-.349,-.334,.431,(.241,.28,.283),'4D2C20')]))
    for j in (0,-1):
        edge=[r[j] for r in rows]
        t.seam(edge,BURNT,.021)
        for k in (1,3,5,6,9,11,12):
            p=Vector(edge[k])
            q=Vector(edge[k+1])
            point=p+Vector((.093+.048*sin(k),.012 if j==0 else -.041,-.102))
            t.patch([tuple(p),tuple(q),tuple(point)],TARNISH[k%3])
    # Bright trim remains visible under coloured street lamps.
    for z,h,c in ((.392,.083,'E8CF79'),(.75,.104,'D8D5B0'),(.883,.036,'E9C543')):
        for j in range(3):
            angles=[pi*.578+j*.956+k*.146 for k in range(7)]
            band=[[surface(z+dh+.039*sin(2.12*a+.26),a,.088) for a in angles] for dh in (0,h)]
            t.sculpt(band,c,closed=False,caps=False,
                     shade=t.cloth(c,.094,zones=[(-.231,.366,.785,.141,'753632')]))
    # A broad black webbing shoulder strap, with a rolled-up rope line.
    points=[(-.198,.349,.26),(-.219,.409,.497),(-.26,.476,.709),
            (-.317,.507,.862),(-.334,.427,1.06),(-.368,.331,1.224),
            (-.361,.121,1.346),(-.343,-.183,1.364),(-.32,-.411,1.121),
            (-.272,-.442,.88),(-.247,-.424,.682),(-.203,-.357,.341)]
    t.ribbon(points,'332F2A',(.131,0,0))
    t.taper([((-.351,.303,1.167),.096),((-.362,.095,1.274),.103),
             ((-.351,-.148,1.273),.099),((-.312,-.298,1.116),.092)],'765134',FABRIC,8)
    for v in (-1,1):
        t.seam([(x+v*.056,y,z) for x,y,z in points],'9D7145',.006)
    t.box(-.279,.493,.727,.148,.049,.135,'6D6962',PLATE)
    t.box(-.279,.523,.727,.104,.019,.07,OIL,PLATE)
    t.box(-.279,.534,.731,.132,.017,.024,RUST,METAL)
    for j in range(3):
        ellipse(t,(-.457,.3,.517+j*.036),(.114,-.099,0),(-.019,-.037,.181),
                .019,'BF8D43',12,True)
    # Broken handheld radio, a small speaker grill and one green status LED.
    with t.frame(-.429,.343,.974,-.449):
        t.box(0,0,0,.17,.106,.268,OIL,PLATE)
        t.box(.01,.055,.063,.127,.018,.066,'32403A',PLATE)
        for j in range(4):
            t.box(.001,.061,-.037-.018*j,.126,.023,.009,'585555',METAL)
        t.box(.048,.069,.063,.022,.01,.018,'80C95F','Weak')
        t.rod((-.056,0,.126),(-.083,.016,.319),.013,'222B2C',PLATE,end=.007)


TARNISH = (BURNT,'AB431C','CF6132')


def salvage(t):
    # A wrought-iron kedge anchor salvaged as a back brace. Both flukes
    # remain visible from above, even with the head dipped in a charge.
    base=Vector((.315,-.4,.116))
    up=Vector((-.638,0,.77)).normalized()
    across=Vector((up.z,0,-up.x))
    def point(x,z,d=0):
        return tuple(base+across*x+up*z+Vector((0,d,0)))
    t.taper([(point(0,z),r) for z,r in ((.015,.079),(.16,.087),(.31,.063),
             (.77,.053),(1.17,.064),(1.343,.046))],ANCHOR,METAL,8,
             shade=t.cloth(ANCHOR,.147,bands={0:'494441',1:RUST,2:ANCHOR,3:'667179',4:'9B8870'}))
    ellipse(t,point(0,1.362),up*.111,across*.097,.031,'837767',13,True)
    t.rod(point(-.317,.43),point(.32,.43),.039,'655E55',METAL,8)
    for v in (-1,1):
        t.taper([(point(v*x,z),r) for x,z,r in
                 ((0,.102,.091),(.264,.119,.079),(.46,.225,.065),(.563,.402,.053),(.574,.56,.039))],
                ANCHOR,METAL,8,shade=t.cloth(ANCHOR,.13,bands={2:RUST,4:STEEL}))
        end=point(.579*v,.721)
        a,b=point(.414*v,.443),point(.701*v,.482)
        t.add([a,b,point(.564*v,.467,.085),point(.564*v,.467,-.085),end],
              [(0,1,2),(0,3,1),(0,2,4),(1,4,2),(0,4,3),(1,3,4)],'7B766D',METAL)
        t.rod(point(v*.312,.43),point(v*.361,.43),.053,'83523B',METAL,8)
    # A short length of heavy cable binds it to a rusted diving plate.
    t.form([(0,-.347,z,w,d) for z,w,d in
            ((.245,.241,.061),(.34,.309,.092),(.907,.381,.108),(1.13,.294,.061))],
           '333B41',PLATE,8,.551,smooth=False)
    chain(t,[(-.582,-.254,1.126),(-.397,-.499,1.03),(-.097,-.518,.776),
             (.131,-.531,.492),(.286,-.461,.224),(.414,-.224,.143)],(0,-1,0),.054)
    chain(t,[(-.43,.214,1.223),(-.375,.414,1.19),(-.228,.548,1.037),
             (.058,.536,.706),(.243,.485,.486),(.447,.244,.36)],(0,1,0),.058)
    # The last link has snapped, leaving a pair of open iron hooks.
    for v in (-1,1):
        t.taper([((.419,.239,.423),.022),((.46+.04*v,.22,.298),.022),
                 ((.484+.044*v,.218,.236),.021),((.483+.031*v,.221,.204),.014)],
                '968471',METAL,5)


def waist(t):
    t.form([(0,-.01,z,.444,.308) for z in (.052,.187)],'242726',FABRIC,14,box=.842)
    for z in (.062,.173):
        t.form([(0,-.01,h,.449,.313) for h in (z,z+.017)],'765937',n=14,box=.842,caps=False)
    for j in range(9):
        a=j*tau/9
        t.box(.423*cos(a),-.01+.306*sin(a),.126,.083,.074,.177,'554334',FABRIC,-a)
    t.box(.009,.327,.12,.238,.042,.141,'846C4C',METAL)
    t.box(.009,.356,.12,.169,.017,.081,OIL,PLATE)
    t.box(.02,.367,.12,.088,.029,.02,'B39365',METAL)
    for i in range(2):
        with t.frame(-.266-i*.113,.284-i*.097,.027,-.439-i*.262):
            t.box(0,0,0,.138,.109,.237,'665341',FABRIC)
            t.box(0,.026,.081,.149,.114,.092,'8B6846',FABRIC)
            t.box(0,.084,.011,.033,.022,.132,DEEP,FABRIC)
            t.box(0,.096,.054,.054,.019,.037,STEEL,METAL)


def trunk(t,root):
    t.form(TORSO,WORK,n=18,box=.949,phase=pi/2,
           distort=lambda k,j,a,x,y,z:(x,y,z+(.015*cos(3*a+k) if 3<k<12 else 0)),
           shade=t.cloth(WORK,.146,bands={0:DEEP,1:WORK,3:'43434C',5:VEIN,6:VEIN,7:'692337',
                                          8:'783135',9:ASH,10:FLESH,11:ASH,12:FLESH},
                         zones=[(.24,.361,.871,(.267,.251,.281),VEIN)]))
    waist(t)
    flotation(t)
    # Off-centre thoracic rupture, ribs curling around the hot core.
    t.apple(.319,.328,.803,.294,.181,.341,'501421',n=12,
            shade=t.cloth('641925',.189,hems=[0,3]))
    for i in range(4):
        z=.569+.105*i
        t.taper([((.587,.237,z+.101),.052),((.504,.345,z+.031),.042),
                 ((.405,.474,z),.031),((.315-.014*i,.499,z+.044),.009)],
                'B77761',FABRIC,7,shade=t.cloth(BONE,.128,bands={0:VEIN,1:CUT,2:'B17A5F',3:BONE}))
    blister(t,(.226,.478,.88),(-.09,1,.27),.121)
    blister(t,(.246,.467,.699),(-.08,1,.102),.077,False)
    t.form([(.412,.027,.98,.349,.311),(.462,-.004,1.114,.403,.357),
            (.444,-.019,1.322,.336,.302),(.405,-.045,1.441,.259,.199),
            (.352,-.054,1.485,.116,.13),(.331,-.081,1.49,.039,.054)],'884456',n=14,
           distort=lambda k,j,a,x,y,z:(x,y,z+.019*sin(3*a+.39*k)),
           shade=t.cloth(ASH,.136,bands={0:'673845',1:'9E625D',2:'A05455',3:'743846',4:'6C293D'}))
    # Parallel sinews carry the swelling across to the lower pectoral.
    graft=relief(t)
    for j in range(3):
        graft([(.193+.029*j,0,1.316),(.248+.032*j,0,1.217),(.419+.028*j,0,1.143),
               (.511+.037*j,0,1.072),(.56+.028*j,0,.938)],(0,1,.177),
              .013 if j!=1 else .021,('B7584A',VEIN,'9F3833')[j])
    graft([(.271,0,1.121),(.329,0,1.071),(.381,0,1.039),(.442,0,.989)],
          (0,1,0),.007,'D32913','Weak')
    graft([(.106,0,.817),(.143,0,.703),(.226,0,.559),(.254,0,.401),(.315,0,.288)],
          (0,1,0),.018,VEIN)
    # Ragged plates fan backward, visible over the shoulder in top-down play.
    for j in range(4):
        x=.1+j*.148
        z=1.38+.114*sin(j*.86)
        spur(t,(x,-.18,z-.234),(x+.046,-.406-.019*j,z+.11),.083)
    for j,x in enumerate((.163,.361,.563)):
        blister(t,(x,-.311,1.314+.048*sin(j*2.6)),(.061,-.641,.769),.091+j*.014,j==1)
    # Hunched neck and raised trapezius. The head itself stays mobile.
    t.taper([((-.067,.031,1.056),.248),((-.093,.133,1.207),.234),
             ((-.112,.244,1.354),.181)],SKIN,FABRIC,11,
            shade=t.cloth(SKIN,.097,bands={0:ASH,1:'8D6458',2:SKIN}))
    salvage(t)
    return t.join(NAME+'Spine',root,(0,0,1.35))

def face(t,spine):
    # A barrel-shaped cranium, overhanging brow and failed jaw. The eyes sit
    # above the hollow cheekbones, angled up to catch the overhead camera.
    t.form([(0,.061,-.145,.114,.101),(.013,.073,-.095,.169,.148),
            (.01,.046,-.045,.206,.171),(.007,.036,.025,.205,.198),
            (0,.018,.116,.212,.207),(-.004,.006,.197,.208,.195),
            (-.012,-.014,.274,.173,.171),(-.011,-.031,.319,.098,.128)],
           SKIN,n=16,box=.847,
           distort=lambda k,j,a,x,y,z:(x,y+.008*sin(3.32*j),z+.013*cos(a+k)),
           shade=t.cloth(SKIN,.094,hems=[0],zones=[
               (.169,.119,.079,(.154,.142,.214),VEIN),
               (-.077,.228,.074,(.261,.12,.126),'584441'),
               (-.106,.009,-.111,(.135,.135,.178),'40312F')]))
    cheek=relief(t)
    cheek([(-.043,0,.163),(-.091,0,.097),(-.111,0,.056),(-.135,0,.011),
           (-.104,0,-.037),(-.089,0,-.109)],(0,1,0),.012,CUT)
    cheek([(.136,0,.089),(.167,0,.063),(.149,0,-.017),(.078,0,-.066)],
          (0,1,0),.014,'802D34')
    t.taper([((-.147,.111,-.037),.072),((-.116,.189,-.139),.071),
             ((-.057,.238,-.179),.067),((.069,.216,-.168),.066),
             ((.121,.17,-.135),.054),((.171,.139,-.047),.048)],
            '675249',FABRIC,9,shade=t.cloth('73564A',.152,bands={4:CUT,5:'7A3239'}))
    t.form([(0,.242,-.17,.061,.033),(0,.238,-.126,.109,.045),
            (.002,.232,-.074,.142,.054),(.023,.226,-.035,.119,.041),
            (.006,.225,-.01,.079,.044)],SOCKET,n=12,box=.71,
           shade=t.cloth(SOCKET,.071,bands={0:'57202A',1:'35121A',3:'321214',4:'57211F'}))
    # A bruised gum line, torn tongue and two uneven rows of teeth.
    t.seam([(-.111,.249,-.037),(-.077,.284,-.023),(.022,.294,-.019),(.107,.263,-.027)],'8A3332',.016)
    t.apple(.007,.272,-.128,.073,.022,.018,'8E3442',n=8)
    for i in range(-5,6):
        x=.0211*i
        d=.289-.00114*i*i
        z=-.023-.0015*abs(i)
        length=t.rand.uniform(.029,.056)+(.029 if abs(i)==4 else 0)
        if i==2: length*=.41
        t.rod((x,d-.005,z),(x+.004*sin(i),d,z-length),.0135,tint(BONE,t.rand.uniform(.63,1.07)),
              n=5,end=.0049)
        if i in (-5,-2,2):
            continue
        z=-.143+.0015*abs(i)
        t.rod((x-.005,d+.002,z),(x,d+.007,z+t.rand.uniform(.021,.049)),.0119,
              tint(BONE,t.rand.uniform(.61,.99)),n=5,end=.0041)
    t.seam([(-.113,.241,-.116),(-.071,.284,-.153),(.037,.292,-.155),(.107,.249,-.121)],CUT,.016)
    t.form([(0,.237,-.021,.043,.033),(-.008,.25,.003,.061,.039),(-.01,.238,.048,.037,.037),
            (-.009,.222,.111,.019,.021)],'986E5E',n=9,
           shade=t.cloth('9D7863',.11,hems=[0]))
    for v in (-1,1):
        t.apple(.025*v-.009,.278,.001,.014,.016,.012,VEIN,n=6)
        t.apple(.209*v,.023,.044,.041,.061,.078,tint(SKIN,.71) if v<0 else FLESH,n=8)
        t.apple(.225*v,.047,.044,.031,.034,.049,'673332',n=7)
        eye=.091*v
        t.apple(eye,.208,.086,.085,.043,.062,SOCKET,n=8)
        t.taper([((v*.011,.248,.102),.023),((v*.088,.242,.148),.042),((v*.167,.186,.177),.044),
                 ((v*.201,.108,.134),.019)],
                '695849' if v<0 else '782C2E',FABRIC,7)
        t.taper([((v*.035,.236,.046),.014),((v*.126,.21,.025),.032),
                 ((v*.18,.155,.058),.041)],'936B5C',FABRIC,7)
        if v>0:
            blister(t,(eye,.23,.084),(.16,.972,.188),.061)
            t.seam([(.123,.193,.079),(.161,.195,.026),(.138,.209,-.071),
                    (.179,.146,-.119)],CUT,.017)
        else:
            t.apple(eye,.245,.089,.035,.019,.021,HOT,GLOW,n=8)
            t.rod((eye,.261,.102),(eye,.265,.076),.006,SOCKET,n=5)
            t.seam([(-.047,.222,.035),(-.071,.208,.022),(-.129,.203,-.022),
                    (-.158,.161,-.087),(-.111,.188,-.166)],VEIN,.012)
    # Split marine helmet with the remnants of a lamp clamp. The missing
    # quarter reveals the same crust as the right shoulder.
    t.form([(0,-.006,.17,.229,.223),(0,-.006,.206,.239,.221),
            (0,-.012,.23,.218,.214)],'423F35',n=16,caps=False)
    shell=[]
    for k,(z,r) in enumerate(((.208,.235),(.222,.246),(.273,.228),(.342,.19),
                              (.384,.147),(.403,.083),(.408,.019))):
        shell.append([(r*cos(a)-.016,-.011+.981*r*sin(a),z+.014*cos(a-.8)+.009*sin(3*a+k))
                      for a in (1.192+.039*sin(k)+j*.303 for j in range(17))])
    t.sculpt(shell,BRIGHT,FABRIC,closed=False,
             shade=t.cloth('EB7423',.119,bands={0:BURNT,1:'DB843F',2:'E28A3D',5:'ED963F'},
                           zones=[(-.167,.13,.337,.182,'653429')]))
    t.seam([row[0] for row in shell],'CF8147',.012)
    t.seam([row[-1] for row in shell],BURNT,.018)
    crest=relief(t)
    crest([(-.073,.184,0),(-.064,.152,0),(-.069,.051,0),(-.066,-.153,0),(-.058,-.208,0)],
          (0,0,1),.016,'BCAE71',FABRIC,.48)
    crest([(-.14,.128,0),(-.138,.082,0),(-.142,.053,0),(-.168,.002,0),(-.131,-.061,0)],
          (0,0,1),.008,BURNT)
    for j in (-1,1):
        crest([(-.079+.052*j,.152,0),(-.085+.052*j,.093,0),
               (-.078+.052*j,-.079,0),(-.071+.052*j,-.163,0)],(0,0,1),.009,'9E581D')
    # Low brim on the intact side with a dent in the leading edge.
    rows=[]
    for r,z in ((.207,.203),(.279,.194),(.288,.181)):
        rows.append([(r*cos(a)-.013,.001+r*sin(a),z+.018*sin(a*2)-.011*cos(a*3))
                     for a in (.992+j*.187 for j in range(17))])
    t.sculpt(rows,'DA7A20',PLATE,closed=False,
             shade=t.cloth('E88A30',.142,bands={0:'95552D',1:'D77E33',2:'623B24'}))
    t.box(-.092,.195,.261,.148,.101,.102,'41342A',PLATE)
    t.rod((-.092,.229,.262),(-.092,.287,.262),.059,'666559',METAL,10,end=.064)
    t.rod((-.092,.286,.262),(-.092,.296,.262),.047,'7E9989','Weak',12)
    ellipse(t,(-.092,.294,.262),(.052,0,0),(0,0,.052),.008,'977E5A',12,True)
    for v in (-1,1):
        t.rod((-.092+v*.067,.242,.273),(-.092+v*.067,.26,.273),.009,STEEL,METAL,6)
    # Bent brass earring, a fragment of the dockhand's former identity.
    ellipse(t,(-.224,.03,-.047),(.031,0,0),(0,.005,.038),.009,'A4804A',10,True)
    for j,(x,d,z,r) in enumerate(((.153,.104,.23,.089),(.11,.069,.323,.071),(.171,-.041,.282,.059))):
        t.apple(x,d,z,r,r,r*1.08,'7B3A38',n=8,shade=t.cloth('7E3431',.147))
        blister(t,(x+.031,d+.016,z+.057),(.392,.322,.887),r*.738,j==0)
    t.join(NAME+'Head',spine,(-.125,.342,1.316))

def work_arm(t,spine):
    # The lighter arm still wears half a rescue sleeve. The shoulder and
    # elbow have separate origins, allowing a counter-swing before a throw.
    t.taper([((.043,.012,.115),(.149,.175)), ((-.018,.008,.018),(.243,.226)),
             ((-.076,.011,-.161),(.246,.235)), ((-.09,.051,-.286),(.207,.196)),
             ((-.116,.076,-.442),(.189,.195)), ((-.132,.089,-.547),(.159,.166)),
             ((-.137,.111,-.659),(.136,.151))],SKIN,FABRIC,11,axis=(1,0,0),
            shade=t.cloth(SKIN,.12,bands={1:FLESH,2:ASH},zones=[(-.216,.21,-.453,.155,CUT)]))
    t.taper([((.083,-.008,.15),(.157,.185)), ((.008,.016,.051),(.249,.232)),
             ((-.051,.013,-.084),(.281,.246)), ((-.078,.035,-.174),(.269,.252)),
             ((-.093,.044,-.249),(.243,.225)), ((-.106,.063,-.329),(.237,.229)),
             ((-.102,.064,-.392),(.211,.204))],COAT,FABRIC,12,axis=(1,0,0),
            distort=lambda k,j,a,x,y,z:(x,y,z+(.054*sin(5.49*j) if k==6 else .012*cos(2*a+k))),
            shade=t.cloth(COAT,.114,bands={0:BURNT,1:BRIGHT,2:COAT,3:'EF7528',4:LIME,5:COAT,6:BURNT},
                          zones=[(-.241,-.138,-.273,.158,'65242C')]))
    t.fray(-.149,.243,-.306,.205,.191,BURNT,count=7)
    # A low armoured shoulder shell with a numbered salvage stripe.
    t.form([(-.046,0,z,w,d) for z,w,d in ((-.141,.283,.262),(-.041,.294,.271),
            (.066,.247,.245),(.156,.196,.183),(.188,.094,.112))],
           ANCHOR,PLATE,10,box=.826,
           shade=t.cloth('48535C',.132,bands={0:RUST,1:'56616A',4:'29373C'}))
    t.ribbon([(-.269,.159,-.093),(-.252,.132,.026),(-.2,.083,.142),(-.154,-.043,.177),
              (-.153,-.164,.104),(-.182,-.239,-.058)],BRIGHT,(.064,0,0))
    for j in range(4):
        a=1.21+.678*j
        t.apple(-.046+.294*cos(a),.27*sin(a),-.064,.019,.019,.019,'A2926D',METAL,n=6)
    arm=t.join(NAME+'ArmL',spine,(-.654,.038,.982))
    # A battered gauntlet lashed over the lower arm.
    t.taper([((0,0,.072),.119),((-.014,.017,-.072),.164),
             ((-.022,.084,-.22),.163),((-.004,.156,-.34),.122),((.023,.238,-.463),.105)],
            '836959',FABRIC,11,shade=t.cloth(SKIN,.137,hems=[3],zones=[(-.09,.148,-.238,.17,CUT)]))
    for k in range(3):
        p=Vector((-.023,.044,-.151))+Vector((.012,.053,-.096))*k
        q=p+Vector((.009,.041,-.069))
        t.rod(tuple(p),tuple(q),.186-.017*k,ANCHOR if k!=1 else RUST,PLATE,10,end=.18-.018*k)
    t.box(-.173,.109,-.226,.068,.136,.213,STEEL,PLATE,lean=.51)
    t.taper([((.021,.222,-.423),.119),((.029,.274,-.512),.143),
             ((.053,.318,-.612),.144),((.058,.326,-.66),.114)],
            '554638',FABRIC,11,shade=t.cloth('585046',.147,hems=[0]))
    for j in range(4):
        d=.24+j*.06
        t.taper([((-.021,d,-.573),.048),((-.022,d+.026,-.664),.044),
                 ((.018,d+.033,-.727-j*.005),.036),((.072,d+.029,-.749),.021)],
                '46392F',FABRIC,7,shade=t.cloth('604637',.151,bands={2:'876453',3:'443432'}))
        t.rod((.066,d+.031,-.754),(.107,d+.016,-.746),.023,'AF8E65',PLATE,6,end=.008)
    t.taper([((.042,.387,-.481),.071),((.102,.439,-.549),.059),
             ((.157,.434,-.613),.039),((.16,.39,-.658),.017)],'50433B',FABRIC,8)
    t.join(NAME+'ForearmL',arm,(-.137,.111,-.639))


def throw_arm(t,spine):
    # Huge right arm. Bulging deltoid, torn fascia and a conspicuous ridge
    # of luminous barnacles mark the throwing side from any camera angle.
    t.taper([((-.127,-.02,.198),(.239,.239)), ((-.038,-.057,.138),(.354,.373)),
             ((.092,-.054,-.009),(.422,.432)), ((.144,-.009,-.213),(.403,.381)),
             ((.23,.037,-.456),(.373,.363)), ((.274,.081,-.627),(.401,.346)),
             ((.289,.037,-.838),(.267,.261)), ((.294,.062,-.99),(.224,.253))],
            FLESH,FABRIC,14,axis=(1,0,0),
            distort=lambda k,j,a,x,y,z:(x+.013*cos(4*a+k),y+.017*sin(3*a-k),z+.026*cos(j*1.9+k)),
            shade=t.cloth('89545D',.122,bands={0:VEIN,1:'AD6766',3:ASH,4:FLESH,6:VEIN},
                          zones=[(.315,.364,-.466,.246,'9C2934'),(.41,-.126,-.68,.279,'582437')]))
    t.apple(.138,-.031,.067,.431,.445,.43,'80414D',n=14,
            shade=t.cloth('8F565B',.152,bands={0:VEIN,1:'874953',2:'B26259',3:FLESH,4:'7B393C'}))
    t.taper([((.096,.262,-.261),.144),((.174,.259,-.436),.219),
             ((.164,.286,-.599),.181),((.159,.211,-.848),.078)],
            '954F50',FABRIC,11,shade=t.cloth('AC6157',.151,bands={0:VEIN,1:'A95251',3:'733541'}))
    # Ribbed armour plates emerge between soft masses.
    for i in range(3):
        z=-.365-i*.176
        t.taper([((.462,-.189,z+.124),.079),((.552,-.123,z+.035),.161),
                 ((.572,.064,z-.031),.117),((.51,.152,z-.068),.071)],
                '733848',FABRIC,9,shade=t.cloth('794553',.136,bands={1:'A25651',2:'793240'}))
    veins=relief(t)
    for i,p in enumerate((
        ((.116,0,-.061),(.18,0,-.258),(.279,0,-.343),(.284,0,-.461),(.381,0,-.55),(.337,0,-.724)),
        ((.381,0,.072),(.344,0,-.058),(.39,0,-.204),(.378,0,-.308),(.47,0,-.497),(.539,0,-.609)),
        ((.543,0,-.051),(.481,0,-.226),(.452,0,-.24),(.493,0,-.339)),
        ((.247,0,-.099),(.293,0,-.195),(.254,0,-.248),(.377,0,-.341)),
        ((.481,0,-.491),(.382,0,-.489),(.345,0,-.517),(.27,0,-.496)),
        ((.164,0,-.561),(.139,0,-.618),(.204,0,-.694),(.188,0,-.747)))):
        veins(p,(0,1,0),.019 if i<2 else .011,VEIN)
        if i in (0,2,5):
            veins(p,(0,1,0),.006 if i else .009,'E33111','Weak',1.36)
    veins([(.116,-.116,0),(.028,.031,0),(.061,.103,0),(.154,.153,0)],
          (0,0,1),.015,'7B2631')
    veins([(.331,-.31,0),(.412,-.192,0),(.374,-.071,0),(.331,.068,0)],
          (0,0,1),.017,'7B2631')
    # Infection travels along the same diagonal as the arm's motion.
    for i,(x,d,z,r,n) in enumerate((
            (-.028,.232,.317,.109,(-.22,.591,.794)),(.226,.181,.395,.159,(.21,.35,.91)),
            (.425,.142,.281,.136,(.72,.39,.568)),(.144,.376,.144,.181,(.08,.939,.311)),
            (.374,.306,.049,.113,(.511,.826,.21)),(.539,.13,.046,.099,(.853,.47,.091)),
            (.522,-.165,.169,.156,(.871,-.284,.428)),(.251,-.396,.206,.14,(.245,-.807,.536)),
            (.183,-.449,-.021,.113,(.079,-.97,.24)),(.089,.435,-.401,.09,(-.15,.98,.105)),
            (.198,.447,-.501,.079,(.09,.99,.104)),(.519,.254,-.709,.091,(.62,.77,.19)))):
        blister(t,(x,d,z),n,r,i not in (0,4,6,9))
    for j in range(4):
        x=.003+j*.129
        z=.343-.026*j
        spur(t,(x,-.206,z-.112),(x+.088*j,-.332-.067*j,z+.211-.021*j),.09-.008*j)
    spur(t,(.498,-.16,-.48),(.76,-.322,-.378),.093,-.03)
    spur(t,(.495,-.152,-.643),(.671,-.343,-.629),.072)
    # Ripped caution webbing and a fraying sleeve sit above the elbow.
    t.taper([((.265,.069,-.748),.341),((.278,.062,-.791),.322),
             ((.286,.058,-.846),.296),((.288,.064,-.916),.261)],COAT,FABRIC,13,
            distort=lambda k,j,a,x,y,z:(x,y,z+.046*cos(3*a+k*.2)),
            shade=t.cloth(COAT,.146,bands={0:BURNT,1:'D98740',2:'CDB580',3:BURNT}))
    t.fray(.332,.373,-.786,.182,.181,BURNT,count=5)
    arm=t.join(NAME+'ArmR',spine,(.747,.031,1.048))
    t.taper([((.012,0,.147),.188),((.017,-.013,.017),.257),
             ((.081,.003,-.133),(.329,.318)),((.094,.018,-.262),(.392,.361)),
             ((.079,.071,-.401),(.349,.341)),((.073,.117,-.554),(.272,.26)),
             ((.042,.147,-.692),(.231,.227)),((.012,.173,-.812),(.234,.242))],
            FLESH,FABRIC,14,axis=(1,0,0),
            distort=lambda k,j,a,x,y,z:(x+.009*cos(2.779*j),y+.007*sin(3.1*j+k),z+.023*sin(2*a+.43*k)),
            shade=t.cloth('81404A',.158,bands={0:'602834',1:'8B434D',3:'965159',6:'672F36',7:VEIN},
                          zones=[(.32,.184,-.231,.211,'C46154')]))
    # Ulna and hard keratin ridges run into a broad restraining cuff.
    for i in range(4):
        ang=.39+i*1.481
        x,d=cos(ang),sin(ang)
        t.taper([((.076+x*.236,.004+d*.224,-.062),.043),
                 ((.091+x*.356,.025+d*.334,-.227),.085),
                 ((.076+x*.313,.063+d*.32,-.382),.066),
                 ((.046+x*.19,.137+d*.207,-.691),.037)],'81353E',FABRIC,7,
                shade=t.cloth('834053',.12,bands={1:'B86055',2:'A64C4C'}))
    fracture=relief(t)
    for j in range(3):
        x=-.072+.149*j
        path=[(x+.03,0,-.081),(x-.013,0,-.165),(x+.014,0,-.269),
              (x+.026,0,-.386),(x,0,-.428),(x+.061,0,-.56)]
        fracture(path,(0,1,0),.017,'692535')
        if j==1:
            fracture(path,(0,1,0),.008,'D6331A','Weak',1.47)
    for i in range(3):
        x=-.026+.164*i
        blister(t,(x,(.311,.399,.359)[i],-.183-.105*i),(-.17+.288*i,.979,.162),.117-.019*i,i==0)
        spur(t,(.141+.076*i,-.259+.04*i,-.191-.105*i),
             (.178+.113*i,-.477+.039*i,-.126-.079*i),.087-.009*i)
    t.taper([((.058,.121,-.523),(.318,.303)),((.052,.134,-.562),(.318,.297)),
             ((.038,.153,-.673),(.278,.271)),((.029,.168,-.713),(.275,.267))],
            ANCHOR,METAL,14,axis=(1,0,0),
            shade=t.cloth(ANCHOR,.151,bands={0:'A67C58',1:'626361',2:ANCHOR,3:'A08661'}))
    for i in range(8):
        a=tau*i/8
        t.apple(.046+.295*cos(a),.148+.285*sin(a),-.619+.044*sin(a),.029,.029,.031,
                'D0A171',METAL,n=6)
    # The shackle ends at a broken oval rather than passing through the hand.
    ellipse(t,(.382,.167,-.62),(.122,0,0),(0,0,.087),.029,'8E6B4D',12,True)
    chain(t,[(.465,.166,-.636),(.491,.171,-.807),(.419,.196,-.949)],(0,1,0),.052)
    knuckles(t)
    t.join(NAME+'ForearmR',arm,(.293,.061,-.976))


def knuckles(t):
    # Distinct opposing thumb, palm, four rolled fingers and broken nails.
    # The outer knuckles almost graze the ground at rest.
    t.taper([((.022,.178,-.688),(.21,.207)),((.03,.181,-.816),(.27,.289)),
             ((.026,.197,-.967),(.277,.337)),((.027,.21,-1.092),(.242,.293)),
             ((.002,.237,-1.123),(.192,.217))],
            '713B3F',FABRIC,12,axis=(1,0,0),
            shade=t.cloth('8E4D4F',.133,bands={0:'612532',1:'85363B',3:'9F5851',4:'692B34'}))
    for i in range(4):
        d=-.037+i*.152
        x=.156+.028*sin(i*.89)
        z=-1.251-.047*sin(.95*i)
        t.taper([((x-.031,d+.012,-.873),.103),((x+.024,d,-1.061),.121),
                 ((x,d+.031,z+.056),.112),((x-.106,d+.048,z),.092),
                 ((x-.242,d+.05,z+.049),.067),((x-.295,d+.048,z+.13),.046)],
                FLESH,FABRIC,8,shade=t.cloth('90484A',.147,
                    bands={0:CUT,1:'984D4D',2:'B16854',3:'A57260',4:'73443F',5:VEIN}))
        t.taper([((x-.192,d+.046,z-.016),.054),((x-.272,d+.053,z+.044),.051),
                 ((x-.321,d+.05,z+.124),.029),((x-.327,d+.051,z+.178),.009)],
                'B29574',PLATE,7,shade=t.cloth('CBB193',.143,bands={0:'433033',1:'795E4E',2:'A78D6B'}))
        t.seam([(.141,d,-.873),(.224,d+.022,-.974),(.273,d+.01,-1.098)],
               '672130' if i!=1 else 'C37159',.014)
    t.taper([((-.097,.385,-.772),.134),((-.197,.447,-.915),.128),
             ((-.283,.436,-1.023),.101),((-.312,.328,-1.141),.075),
             ((-.287,.253,-1.165),.051)],FLESH,FABRIC,9,
            shade=t.cloth('9F534D',.156,bands={0:'662733',1:'8F4147',2:'A86050',4:'7A3B39'}))
    t.taper([((-.353,.348,-1.109),.062),((-.338,.255,-1.165),.054),
             ((-.284,.192,-1.144),.021)],BONE,PLATE,7)
    blister(t,(.271,.216,-.922),(.958,.208,.191),.108,False)

def breaker():
    """A sheared corner of the quay with old reinforcement still attached."""
    rng=Random(3609)
    s=Sculpture()
    rim=[(-.42,-.14),(-.37,-.27),(-.21,-.30),(.20,-.291),(.371,-.21),
         (.406,.07),(.339,.231),(.178,.324),(-.058,.294),(-.326,.256),(-.433,.102)]
    rings=[]
    for j,(z,w,d) in enumerate(((-.323,.737,.759),(-.242,.966,.952),
                                (.084,1.0,1.0),(.211,.971,.936),(.28,.792,.832))):
        ring=[]
        for x,y in rim:
            ring.append((x*w+rng.uniform(-.024,.024),y*d+rng.uniform(-.021,.023),
                         z+rng.uniform(-.036,.03) if j!=4 else z))
        rings.append(ring)
    s.poly(list(reversed(rings[0])),'8A8679','Debris')
    s.poly(rings[-1],'C9C5AF','Cast')
    for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
        for i in range(len(lo)):
            a,b,c,d=lo[i-1],lo[i],hi[i],hi[i-1]
            col=('A59F8D','B8AF9F','B6B098','D1C6AD')[j]
            s.poly([a,b,c],tint(col,rng.uniform(.77,1.12)),'Cast')
            s.poly([a,c,d],tint(col,rng.uniform(.74,1.13)),'Debris' if j==0 else 'Cast')
    # Worn warning paint on the remaining square of finished concrete.
    for i in range(3):
        x=-.245+i*.167
        s.poly([(x,-.158,.282),(x+.105,-.158,.282),(x+.206,.141,.282),
                (x+.105,.141,.282)],'DC9334','Fabric')
    for path in (((-.276,.15),(-.167,.115),(-.142,.052),(-.063,.01),(.01,-.08),(.16,-.128),(.211,-.178)),
                 ((-.143,.05),(-.125,.112),(-.021,.183))):
        for (x,y),(a,b) in zip(path,path[1:]):
            s.tube((x,y,.285),(a,b,.285),.008,'363331','Fabric',4)
    # Two exposed, bent reinforcing bars, with welded ferrules.
    for path in (((-.242,-.011,.175),(-.47,-.052,.174),(-.54,.085,.189)),
                 ((.157,.128,.047),(.426,.167,.041),(.508,.24,.209))):
        for p,q in zip(path,path[1:]):
            s.tube(p,q,.029,'8B553B',METAL,7)
            axis=Vector(q)-Vector(p)
            for i in range(4):
                a=Vector(p)+axis*(i*.244)
                s.tube(tuple(a),tuple(a+axis*.068),.032,'B97851',METAL,6)
    for j in range(24):
        a=rng.uniform(0,tau)
        x,y=.373*cos(a),.295*sin(a)
        z=rng.uniform(-.182,.219)
        r=rng.uniform(.021,.066)
        s.add([(x+r,y,z),(x-r*.83,y+r*.37,z+r*.29),(x,y-r,z-r*.61),(x,y+r,z+r)],
              [(0,2,1),(0,1,3),(2,0,3),(1,2,3)],rng.choice(('B1AC99','D1C6AE','7A7466')),'Debris')
    s.build('Breaker',(12.76,2.718,.698),coll=NAME)


def warning_ring():
    """Meter-radius ground telegraph. Runtime supplies its pulsing opacity."""
    s=Sculpture()
    coat='Warning'
    # A broken outer rim, etched range marks, inward-pointing danger arrows
    # and segmented inner target. The middle stays readable during a dodge.
    s.band(0,0,0,.935,.012,'FE5524',coat,96)
    for j in range(8):
        a=tau*j/8
        s.band(0,0,0,1.,.043,'FF4926' if j%2 else 'FF832B',coat,10,a+.028,tau/8-.056)
        s.band(0,0,0,.714,.021,'A21B15',coat,8,a+.113,tau/8-.226)
        for i in range(5):
            th=a+i*tau/40
            r=.119 if i==0 else .056
            s.band(0,0,0,.907,r,'FFE392' if i==0 else 'D43815',coat,2,th-.012,.024)
    for i in range(4):
        with s.frame(0,0,0,tau*i/4):
            for y,k in ((.619,'FFB93B'),(.493,'DA361B')):
                s.poly([(x,d,0) for x,d in ((-.128,y+.051),(0,y-.067),(.128,y+.051),(.074,y+.079),(0,y+.014),(-.074,y+.079))],
                       k,coat)
            s.band(0,0,0,.209,.027,'DD3517',coat,9,.192,pi/2-.384)
            s.quad(0,.184,0,.021,.174,'FF7B2A',coat)
    s.band(0,0,0,.053,.047,'FFCD6A',coat,12)
    s.build('WarningRing',(12.74,2.718,.018),coll=NAME)


def build():
    root=empty(NAME,(11.47,0,0),coll=NAME)
    t=Carving(DOCKHAND,19)
    spine=trunk(t,root)
    face(t,spine)
    for v,label in ((-1,'L'),(1,'R')):
        leg(t,root,v,label)
    work_arm(t,spine)
    throw_arm(t,spine)
    breaker()
    warning_ring()

