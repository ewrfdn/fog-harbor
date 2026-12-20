"""The night shelter, seen from the street as the door rolls open.

Blender authoring in metres, east / south / up.  The central passage from the
carpet to the street stays clear.  Lanterns, monitor faces and lamp filaments
are meshes; their animated lighting is supplied by the shot controller.
"""
from math import pi, tau, sin, cos
from random import Random
from studio import Sculpture, paint

IRON = '354342'
BRASS = 'AE854E'
WALNUT = '74533F'
PALE = 'D4D5BE'
OIL = '1F292C'
IVORY = 'DFCCA6'
BLOOD = '752933'


def tint(col, k):
    return tuple(min(max(c * k, 0), 1) for c in paint(col)[:3]) + (1.,)


def emit(s, name):
    return s.build('Prelude_Room' + name, coll='Shelter')


def cable(s, nodes, r=.007, col='242425', n=5):
    for a, b in zip(nodes, nodes[1:]):
        s.tube(a, b, r, col, 'Steel', n)


def architecture(rng):
    s = Sculpture()
    # Timber over the concrete floor. Stagger the end joints and nail heads.
    s.box(.20, -3.5, -.075, 7.4, 6.6, .10, '211F1D')
    for i in range(33):
        d = -.30 - i * .20
        x = -3.50
        while x < 3.895:
            end = min(3.9, x + rng.uniform(1.36, 2.55))
            if 3.9 - end < .32:
                end = 3.9
            s.box((x + end)/2, d, -.016, end - x - .005, .196, .032,
                  tint('D7B994', rng.uniform(.84, 1.05)), 'Worn')
            if -2 < x < 2 and i < 11:
                for v in (-.058, .058):
                    s.cyl(x+.022, d+v, .0007, .005, .002, IRON, 'Steel', 5)
            x = end
    # Rear wall with an actual open stairwell, never a printed backdrop.
    s.box(-1.14, -6.86, 1.575, 4.72, .12, 3.15, 'CBC7AE', 'Stained')
    s.box(3.20, -6.86, 1.575, 1.4, .12, 3.15, 'CBC7AE', 'Stained')
    s.box(1.86, -6.86, 2.955, 1.30, .12, .39, 'C1BDA7', 'Stained')
    s.box(.2, -3.5, 3.20, 7.4, 6.60, .10, 'B9BBB0')
    for side in (-1, 1):
        s.box(.20+side*3.77, -3.5, 1.575, .14, 6.6, 3.15, 'EEE6BC', 'Ivory')
        x = .2+side*2.845
        s.box(x+side*.52, -2.03, 1.575, 1.04, 3.66, 3.15, '99A499')
        s.box(x+side*.10, -3.87, 1.57, .20, .12, 3.14, '69766D', 'Fabric')
        for z, h, w in ((.107,.206,.042),(.21,.024,.062),
                        (2.47,.034,.022),(2.53,.014,.029),
                        (2.984,.077,.044),(3.028,.028,.068),(3.094,.096,.091)):
            s.box(x-side*w/2, -2.03, z, w, 3.66, h, 'B1B6A4', 'Fabric')
        # Recessed wooden panels behind each open rack.
        for i in range(6):
            d = -.507 - i*.607
            for a in (-.27,.27):
                s.box(x-.011*side, d+a, 1.31, .022, .032, 2.11, 'B7BCAB')
            for h in (.265, 1.14, 1.19, 2.35):
                s.box(x-.012*side, d, h, .024, .52, .032, 'B7BCAB')
        for w, z, h in ((.036,.105,.21),(.03,2.45,.038),(.072,3.07,.12)):
            s.box(.2+side*3.68, -5.34, z, w, 2.92, h, 'A5AA97')
    # Door, jambs and two plaster returns behind the table.
    for x, width in ((-2.013, 2.97), (.892, .61), (3.2, 1.4)):
        s.box(x, -6.770, .60, width, .059, 1.2, '7C887B', 'Fabric')
        for z,h in ((.078,.156),(1.195,.055),(2.431,.046)):
            s.box(x, -6.714, z, width, .045, h, 'A1A392')
    s.box(.044,-6.74,1.172,1.065,.101,2.344,'4E5749','Fabric')
    for v in (-1,1):
        s.box(.044+v*.527,-6.697,1.22,.078,.089,2.44,'848477','Fabric')
        s.box(.044+v*.477,-6.669,1.19,.027,.064,2.38,'B7B49E')
        for z,h in ((.565,.83),(1.7,1.173)):
            s.box(.044+v*.207,-6.681,z,.36,.025,h,'454F46','Fabric')
            for j in (-1,1):
                s.box(.044+v*.207+j*.188,-6.650,z,.022,.03,h+.023,'697264')
                s.box(.044+v*.207,-6.650,z+j*h/2,.36,.03,.023,'697264')
    for z,h in ((2.392,.076),(2.447,.034)):
        s.box(.044,-6.683,z,1.142,.10,h,'999B85','Fabric')
    s.box(.440,-6.638,1.04,.061,.03,.203,BRASS,'Steel')
    s.tube((.44,-6.62,1.096),(.44,-6.558,1.096),.022,BRASS,'Steel')
    s.tube((.44,-6.547,1.096),(.334,-6.547,1.096),.018,BRASS,'Steel')
    # Brass lamp with a milky, luminous filament against the rear door.
    s.tube((.05,-6.665,2.02),(.05,-6.598,2.02),.06,'544330','Steel',12)
    s.cyl(.05,-6.59,2.024,.041,.042,BRASS,'Steel',10)
    s.ball(.05,-6.59,2.074,.037,.034,.048,'FFF2C2','Spark',10)
    s.cyl(.05,-6.59,2.116,.054,.023,BRASS,'Steel',10,end=.011)
    s.cyl(.05,-6.59,2.133,.009,.019,'C3AB80','Steel',7)
    # The overhead fixture sits just inside the top edge of the shot.
    s.cyl(.20,-.80,3.127,.124,.037,'748171','Steel',16)
    s.cyl(.20,-.80,3.081,.054,.075,'4E5D56','Steel',12)
    s.ball(.20,-.80,3.008,.042,.043,.064,'CFFFE1','Glow',12)
    s.cyl(.20,-.80,3.056,.128,.033,'67746B','Steel',16,end=.061)
    for a in range(0,8,2):
        p=(.2+.059*cos(tau*a/8),-.80+.059*sin(tau*a/8))
        s.cyl(*p,3.009,.003,.091,'787B69','Steel',5)
    s.cyl(.20,-.8,2.96,.062,.008,'B3BFA8','Steel',12)
    emit(s,'Walls')


def stairwell():
    s=Sculpture()
    # Risers, worn nosing and timber stringers mark a climbing vanishing point.
    s.box(1.86,-10.47,1.575,1.54,.16,3.15,'D7B985','Stained')
    s.box(1.86,-8.65,3.208,1.43,3.70,.116,'C1AA88')
    for v in (-1,1):
        x=1.86+v*.698
        s.box(x,-8.65,1.575,.12,3.70,3.15,'FAD6A1','Stained')
        s.box(1.86+v*.64,-6.703,1.37,.067,.117,2.76,'B4A487','Fabric')
        s.tube((1.86+v*.56,-6.63,.72),(1.86+v*.56,-9.22,2.93),.043,
               'A7794B','Fabric',8)
        for pos in (0,.20,.36,.51,.67,.82,.93):
            y=-6.63-2.59*pos
            z=.72+2.21*pos
            x=1.86+v*.56
            s.cyl(x,y,z-.402,.026,.835,'937456','Fabric',6)
            if pos==0:
                s.ball(x,y,z+.055,.036,.036,.047,'B18B5A','Steel',8)
    for i in range(16):
        d=-6.79-.221*i
        h=.18*(1+i)
        s.box(1.86,d,h-.105,1.261,.22,.208,'927855','Fabric')
        s.box(1.86,d+.013,h-.014,1.273,.25,.029,'BF996A','Fabric')
        s.box(1.86,d+.139,h-.017,1.272,.008,.019,'A18462','Steel')
        for v in (-1,1):
            s.box(1.86+v*.61,d,h,.052,.225,.212,'E1B984','Fabric')
    s.box(1.86,-6.701,2.779,1.37,.115,.068,'AFA182')
    s.box(1.86,-9.88,3.11,1.16,.062,.04,'FFC382','Weak')
    emit(s,'Stairwell')

# Stores are arranged with their labels facing into the aisle.
CANS = ('9C3335','48889A','379268','DBA332','A54035','758A42','69748F','C69975')


def can(s,x,d,z,r,col,side):
    h=r*2.83
    s.cyl(x,d,z+h/2,r,h,col,'Car',8)
    for dh in (.006,h-.005):
        s.cyl(x,d,z+dh,r+.003,.009,'BDBFA6','Steel',8)
    s.cyl(x,d,z+h*.72,r+.0008,h*.09,IVORY,'Paint',8)
    s.box(x-side*r,d,z+h*.414,.006,r*.96,h*.31,PALE)
    s.box(x-side*(r+.004),d,z+h*.42,.006,r*.41,h*.276,col,'Car')


def flask(s,x,d,z,h,col,side,r=.040):
    s.hull([(x,d,z,r,r),(x,d,z+.061*h,1.06*r,1.06*r),
            (x,d,z+.68*h,r,r),(x,d,z+.79*h,.52*r,.52*r),
            (x,d,z+.97*h,.49*r,.49*r)],col,'Car',7)
    s.cyl(x,d,z+.978*h,r*.66,h*.075,'B9B992','Steel',7)
    s.cyl(x,d,z+.49*h,r*1.054,h*.28,'B2A982','Fabric',7)
    s.box(x-side*r,d,z+h*.48,.005,1.04*r,h*.199,col)


def carton(s,x,d,z,size,col,seed=0):
    w,b,h=size
    s.box(x,d,z+h/2,w,b,h,col,'Fabric')
    v=-1 if x>.2 else 1
    s.box(x,d,z+h+.002,.132*w,b,.004,'B99259','Car')
    for a in (-1,1):
        s.box(x,d+a*b/2,z+h*.906,w*.132,.004,h*.185,'B99259','Car')
    # Shipping label with the lower edge lifting away from the corner.
    s.box(x+w*v*.245,d+b*.501+.003,z+h*.603,w*.263,.005,h*.343,'DED3B5')
    for j in range(4):
        s.box(x+w*v*(.245+.018*(j%2)),d+b*.501+.006,z+h*(.706-j*.062),
              w*(.201-.042*(j%3)),.003,h*.037,'7B7462')
    s.box(x+v*w*.50,d+.02*b,z+.67*h,.005,b*.257,.067*h,'483A2C')
    for i in range(2):
        s.box(x+w*v*(.262-.086*i),d+.502*b,z+.153*h,w*.045,.005,h*.086,'423627')
    s.box(x+v*w*.503,d-.23*b,z+.245*h,.006,b*.303,h*.27,
          ('74614A','8E5546','45645F')[seed%3])


def rack(s,x,d,b,h,tiers,side,wire=False):
    half=.214
    for v in (-1,1):
        for a in (-1,1):
            xx=x+half*v
            dd=d+a*(b/2-.017)
            s.box(xx,dd,h*.5,.033,.033,h,'5E6966','Steel')
            s.box(xx,dd,.047,.043,.046,.081,'293B39','Steel')
            if v==-side:
                for i in range(18):
                    s.box(xx-.017*side,dd,.23+i*(h-.298)/18,.003,.011,.023,'283932')
        # Tension X braces at the end of the shelving.
        dd=d+v*(b/2-.017)
        for k in (-1,1):
            s.tube((x-.204,dd,h/2+k*(h/2-.145)),(x+.204,dd,h/2-k*(h/2-.145)),
                   .007,'596863','Steel',5)
    for i,z in enumerate(tiers):
        s.box(x,d,z-.018,.45,b,.034,'616B64','Steel')
        if wire:
            for j in range(19):
                dd=d-b/2+(j+.5)*b/19
                s.tube((x-.21,dd,z+.003),(x+.21,dd,z+.003),.004,'91968C','Steel',4)
            for j in range(36):
                dd=d-b/2+j*b/36
                xx=x-side*.222
                a,bh=(.006,.051) if j%2==0 else (.051,.006)
                s.tube((xx,dd,z-a),(xx,dd+b/36,z-bh),.005,'7A8880','Steel',4)
        else:
            s.box(x-side*.222,d,z-.035,.027,b,.068,'707973','Fabric')
            s.box(x-side*.237,d,z-.003,.004,b,.007,'C2C6AB','Steel')
            for k in (0,1,3,4):
                dd=d+b*(k*.198-.39)
                s.box(x-side*.237,dd,z-.036,.005,.077,.03,IVORY)
                s.box(x-side*.241,dd,z-.035,.004,.05,.014,'6A624F')


def right_provisions(rng):
    s=Sculpture()
    x=2.62
    rack(s,x,-1.366,1.85,2.284,(.195,.75,1.29,1.83),1)
    for j in range(13):
        d=-.563-j*.134
        # Alternating canned soups and aid parcels in a double row.
        n=2 if j>2 and j<=9 else 3
        r=.059
        for k in range(n):
            can(s,2.48,d,.754+k*.169,r,CANS[(j//2+2)%len(CANS)],1)
        if n==2:
            s.box(2.531,d,1.173,.251,.126,.151,'C8C7A2','Fabric')
            s.box(2.405,d,1.164,.006,.052,.092,CANS[j//3])
        if j<9:
            for k in range(2 if j%5 else 1):
                col=CANS[(j//3+k*4+2)%8]
                xx=2.497+rng.uniform(-.014,.051)
                s.box(xx,d,1.423+k*.25,.18,.124,.247,col,'Fabric')
                s.box(xx-.091,d,1.458+k*.25,.008,.091,.067,'D8CCA0')
                s.box(xx-.096,d,1.45+k*.25,.005,.051,.039,'955026')
        else:
            flask(s,2.47,d,1.294,rng.uniform(.34,.47),rng.choice(('235D54','703C2F','30527B')),1,.053)
        if j%5!=2:
            h=rng.uniform(.18,.37)
            xx=2.495+rng.uniform(.014,.06)
            s.box(xx,d,1.838+h/2,.162,.113,h,rng.choice(('63806E','C39E65','BBB595','365854')),'Fabric')
            s.box(xx-.082,d,1.855+h*.5,.006,.079,h*.61,IVORY)
            s.box(xx-.086,d,1.85+h*.501,.003,.07,h*.21,IRON)
        if j%3==0:
            s.box(2.73,d,1.55,.17,.18,.48,'A67A50','Fabric')
    for i in range(4):
        carton(s,x,-.713-i*.411,.203,(.388,.4,.49),'AC9F73' if i%2 else '938259',i)
    # A second bay recedes into darkness beyond the front shelves.
    rack(s,x,-3.104,1.26,2.205,(.18,.766,1.26,1.779),1,True)
    for i in range(5):
        d=-2.634-.23*i
        for j,h in enumerate((.184,.77,1.267)):
            carton(s,x,d,h,(.382,.22,.426 if j else .501),
                   ('9C7249','7E663C','BDA878','9C853A','887458')[i],i+j)
        if i%2==0:
            flask(s,2.502,d,1.785,.334,'3E5948',1,.063)
    # Leave a clear sightline past the end of the near shelf on the right.
    s.verts[:] = [(x+.126, y, z) for x, y, z in s.verts]
    # Staggered paper cartons against the right rear wall.
    for j in range(3):
        for i in range(2):
            xx=2.517+i*.662-.073*(j%2)
            with s.frame(xx,-4.568-.049*j+rng.uniform(-.04,.04),j*.478,rng.uniform(-.039,.083)):
                carton(s,0,0,0,(.65,.643,.47),rng.choice(('BEA373','957947','A1865C')),j)
    carton(s,2.592,-4.783,1.431,(.77,.619,.481),'B09875')
    # Front emergency reserves and a moulded water can.
    carton(s,2.282,-.793,.002,(.397,.392,.29),'938052')
    carton(s,2.021,-1.442,.002,(.342,.571,.211),'B89B70')
    with s.frame(2.062,-.756,.004,-.048):
        s.box(0,0,.265,.264,.213,.512,'B9B994','Fabric')
        for z in (.079,.427):
            s.box(0,0,z,.268,.219,.024,'7E8C72')
        s.box(0,.11,.25,.19,.006,.191,'536F68')
        s.box(0,.116,.25,.023,.006,.116,PALE)
        s.box(0,.116,.25,.117,.006,.025,PALE)
        cable(s,[(-.051,0,.512),(-.037,0,.566),(.093,0,.571),(.11,0,.512)],.013,'A9AE97',6)
        s.cyl(-.088,0,.531,.033,.046,'697462','Car',8)
    emit(s,'RightStores')


def left_provisions(rng):
    s=Sculpture()
    x=-2.398
    rack(s,x,-1.513,1.978,2.411,(.22,.813,1.516,2.187),-1,True)
    for i in range(14):
        d=-.683-.124*i
        if i%6!=0:
            flask(s,x+.151,d,2.194,rng.uniform(.162,.304),
                  rng.choice(('366E4C','A38B6B','853947','754B85','B4A79A')),-1,.042)
        if i<7:
            flask(s,x+.107,d,1.522,rng.uniform(.13,.226),rng.choice(('576644','7C725D','633C48')),-1)
        elif i>8:
            for k in range(2):
                s.box(x+.054,d,1.636+.222*k,.248,.12,.22,'AE8C4A' if k else '968253','Fabric')
                s.box(x+.183,d,1.634+.222*k,.008,.08,.173,'E7C875')
    for i in range(4):
        carton(s,x,-.821-i*.449,.82,(.393,.38,.393),rng.choice(('B19068','A78552','806344')),i+1)
    for i in range(2):
        carton(s,x,-1.059-i*.882,.225,(.387,.792,.566),'8F7649',i)
    # A pile of faded grain sacks and one tied bag leaned against the rack.
    for i in range(4):
        with s.frame(-1.824+rng.uniform(-.05,.03),-.933-i*.017,.008+i*.119,rng.uniform(-.114,.091)):
            col=('A06A49','CABA8F','8A563F','CDB588')[i]
            s.hull([(0,0,z,.391*u,.337*u) for z,u in
                    ((.0,.717),(.019,.969),(.073,1.),(.112,.934),(.125,.68))],col,'Fabric',10)
            s.loft([[(.395*cos(tau*i/10),.342*sin(tau*i/10),z) for i in range(10)] for z in (.037,.064)],
                   ('4A665B','853B37')[i%2],'Fabric',False)
            s.box(.368,0,.064,.019,.281,.083,'CCA36C','Fabric')
    with s.frame(-1.831,-.941,.49,-.112):
        s.hull([(x,0,z,rx,ry) for x,z,rx,ry in ((0,0,.122,.191),(-.064,.086,.191,.189),
                 (-.104,.221,.15,.175),(-.199,.312,.097,.118),(-.22,.369,.053,.061),
                 (-.23,.43,.081,.079))],'A89460','Fabric',8)
        s.cyl(-.22,0,.368,.061,.018,'674232','Fabric',8)
    emit(s,'LeftStores')

def monitor(s,scene,rng):
    # Back shell, curved glass, ventilation and a stub antenna. Each phosphor
    # cell is a solid-colour patch on the curved CRT face, not a pasted image.
    s.box(0,-.089,.157,.352,.204,.281,'31312D','Fabric')
    s.box(0,-.203,.167,.29,.092,.234,'222624','Steel')
    s.box(0,.009,.157,.343,.055,.263,'484743','Steel')
    s.box(-.034,.041,.166,.259,.022,.226,'161419','Car')
    s.box(-.034,.051,.166,.238,.021,.207,'34332F','Steel')
    for t in (-1,1):
        s.box(t*.124,-.055,.011,.042,.198,.023,'1E201D')
    for j in range(2):
        s.tube((.130,.035,.237-j*.049),(.130,.051,.237-j*.049),.018,'9D9980','Steel',8)
        s.box(.13,.054,.237-j*.049,.026,.006,.007,'222325')
    for j in range(5):
        s.box(.129,.039,.133-j*.011,.054,.006,.006,'1C221F')
    s.box(.136,.040,.059,.012,.007,.008,'9B3232' if scene==1 else 'BDDB91','Weak')
    nx,ny=18,13
    def on_glass(i,j):
        a,b=(i*2/nx-1),(j*2/ny-1)
        return (-.034+.114*a*(1-.061*b*b),.073-.005*(a*a+b*b),.166+.094*b*(1-.056*a*a))
    for j in range(ny):
        for i in range(nx):
            if scene==0:
                # Harbor cam, violet sky above a dark row of cranes.
                c=('25488F','132564','2B2851','432856','34204A')[min(j//3,4)]
                if 3<=j<=4 and i%5==1:
                    c='78FCEA'
                if j==8 and i in (4,5,6,7,11):
                    c='CAEFE2'
                if (i in (3,4) and 3<=j<8) or (j==7 and 4<i<9):
                    c='122127'
            elif scene==1:
                # The emergency cross alternates with a signal break.
                c='AB3925' if j>=6 else '264B26'
                if i<4 or i>13:
                    c='335943'
                if (7<=i<=10 and 1<=j<=11) or (2<=i<=15 and 5<=j<=7):
                    c='E4F689' if j>=6 else '68AB59'
            elif scene==2:
                # Lost signal under a slanted shadow.
                c='313232' if abs(i-j)>7 else 'B2AE9F'
                if j==3 or (j>=10 and i>8):
                    c='65645F'
            else:
                c='384F2A' if j>7 else '78963C'
                if (i-11)**2+(j-8)**2<22 or i==j:
                    c='F8D88A'
                if j<3:
                    c='393525' if (i-3)%4==1 else '676337'
            col=tint(c,rng.uniform(.54,1.24) if j%2 else rng.uniform(.65,1.42))
            s.poly([on_glass(i,j+1),on_glass(i+1,j+1),on_glass(i+1,j),on_glass(i,j)],col,'Weak')


def radio_bench(rng):
    s=Sculpture()
    # Vintage monitor bank left of the opening, facing the street.
    s.box(-2.222,-3.943,.829,1.57,.755,.065,'B8A882','Fabric')
    s.box(-2.222,-3.943,.773,1.53,.588,.056,'827455','Fabric')
    s.box(-2.222,-3.943,.215,1.52,.647,.061,'8E896B','Fabric')
    for dx in (-.663,.155,.703):
        for v in (-1,1):
            s.box(-2.222+dx,-3.943+v*.307,.421,.063,.065,.842,'999779','Fabric',roll=-.052*v)
    for i in range(3):
        with s.frame(-2.415+i*.363,-3.703-.025*(i%2),.862,(2-i)*.054):
            monitor(s,i,rng)
    with s.frame(-2.037,-3.738,1.16,.041):
        monitor(s,3,rng)
    # Transceiver and pilot lamps above a shallow rack of spare cassettes.
    with s.frame(-2.405,-3.833,1.163):
        s.box(0,0,.075,.348,.24,.15,'232924','Steel')
        s.box(0,.123,.084,.25,.008,.093,'121817')
        s.box(-.039,.132,.089,.112,.009,.041,'708363','Weak')
        s.cyl(.059,0,.261,.004,.425,IRON,'Steel',5)
        for k in range(3):
            s.box(.06+k*.022,.13,.107,.013,.013,.018,'757262','Steel')
    s.box(-1.735,-4.313,1.283,.293,.249,.847,'2B302E','Fabric')
    for j in range(4):
        s.box(-1.735,-4.181,.984+.189*j,.264,.025,.146,'171D21','Steel')
        s.box(-1.789,-4.165,1.001+.189*j,.126,.021,.032,'3A423C')
        s.box(-1.661,-4.163,1.016+.189*j,.017,.019,.019,
              ('84A5E1','D3B881','A56953','809959')[j],'Weak')
    for j in range(2):
        carton(s,-2.61+j*.48,-3.958,.246,(.453,.41,.433),'766045',j)
    # Quiet wall fan on a short stem.
    with s.frame(-2.285,-4.385,1.872,.271):
        s.cyl(0,-.05,-.945,.026,1.853,'3D4943','Steel')
        s.cyl(0,-.05,-1.847,.16,.038,IRON,'Steel',9)
        s.tube((0,-.13,0),(0,-.022,0),.077,'7D897F','Steel',9)
        s.tube((0,-.022,0),(0,.041,0),.165,'394342','Steel',20)
        for k in range(4):
            a=tau*k/4
            p=[(.049,0),(.061,.054),(.137,.062),(.158,.011),(.093,-.039)]
            s.poly([(u*cos(a)+v*sin(a),.043,v*cos(a)-u*sin(a)) for u,v in p],'82998C','Steel',True)
        for j in range(3):
            r=.085+j*.041
            cable(s,[(r*cos(i*tau/22),.074-j*.012,r*sin(i*tau/22)) for i in range(23)],.004,'9EAC96',4)
        for j in range(10):
            a=tau*j/10
            s.tube((0,.09,0),(.169*cos(a),.041,.169*sin(a)),.004,'A6AB9A','Steel',4)
        s.tube((0,.09,0),(0,.111,0),.041,'B9B994','Steel',10)
    # Cords droop naturally from the CRT bank to the power strip.
    for i in range(3):
        cable(s,[(-2.46+.26*i+j*.039,-4.046-j*.038,.88-.16*j+.011*j*j)
                 for j in range(10)],.007,'232222')
    cable(s,[(-2.118,-3.841,.278),(-2.016,-3.851,.026),(-1.562,-3.679,.021),
             (-1.366,-3.82,.018),(-1.54,-4.51,.022),(-2.355,-5.15,.022)])
    emit(s,'Communications')


def back_stock(rng):
    s=Sculpture()
    # Emergency stock room beyond the chessboard.
    s.box(-1.306,-6.374,.621,1.352,.642,1.242,'777F72','Fabric')
    for i in range(3):
        s.box(-1.306,-6.032,.229+i*.395,1.285,.056,.337,'747E78','Fabric')
        s.box(-1.306,-5.982,.327+i*.395,.305,.042,.031,'B3B6A6','Steel')
        s.box(-1.75,-5.990,.211+i*.395,.207,.023,.102,PALE)
        s.box(-1.75,-5.974,.207+i*.395,.172,.013,.009,IRON)
    for i in range(12):
        flask(s,-1.904+i*.104,-6.207+rng.uniform(-.04,.04),1.242,rng.uniform(.137,.229),
              rng.choice(('774539','416454','68683D')),-1,.036)
    for row in range(2):
        for i in range(3):
            carton(s,-1.61+i*.345,-5.579,.000+row*.373,(.332,.405,.367),
                   ('AD7343','5D8876','D7CBAD')[i],i)
    s.box(-2.591,-6.437,1.171,.922,.622,2.341,'6B7266','Steel')
    for i in (-1,1):
        s.box(-2.591+i*.222,-6.114,1.18,.427,.046,2.267,'7E8B80','Steel')
        s.box(-2.591+i*.111,-6.058,1.165,.064,.071,.11,IRON,'Steel')
        for j in range(5):
            s.box(-2.591+i*.222,-6.084,2.093-j*.057,.311,.014,.026,'3C4743')
    emit(s,'BackStock')

def chair(s,col,slats=True):
    # Asymmetric back pitch, stretchers and exposed plugs make the two
    # silhouettes legible against the pale stair light.
    for v in (-1,1):
        for t in (-1,1):
            s.box(v*.208,t*.21,.249,.043,.047,.498,col,'Fabric',lean=t*.091,roll=-v*.079)
            s.box(v*.198,t*.198,.463,.061,.062,.056,tint(col,.91),'Fabric')
        s.box(v*.207,0,.202,.025,.442,.03,tint(col,.85),'Fabric')
        s.box(0,v*.199,.446,.43,.043,.062,tint(col,.81),'Fabric')
        s.box(v*.196,-.238,.727,.037,.052,.579,col,'Fabric',lean=.207)
        for z in (.523,.941):
            s.tube((v*.191,-.198-(z-.5)*.206,z),(v*.215,-.198-(z-.5)*.206,z),
                   .011,BRASS,'Steel',7)
    s.box(0,0,.493,.483,.482,.039,tint(col,1.06),'Fabric')
    s.box(0,-.296,.963,.467,.058,.107,col,'Fabric',lean=.207)
    if slats:
        for j in range(3):
            z=.671+j*.091
            s.box(0,-.199-(z-.5)*.206,z,.38,.029,.031,col,'Fabric',lean=.207)
    else:
        for j in range(4):
            x=(j-1.5)*.086
            s.tube((x,-.199,.512),(x,-.289,.935),.016,col,'Fabric',7,end=.022)


def chess(s):
    s.box(0,0,.013,.514,.515,.026,'342824','Fabric')
    for i in range(8):
        for j in range(8):
            xx,dd=(i-3.5)*.06,(j-3.5)*.06
            s.quad(xx,dd,.0264,.06,.06,IVORY if (i+j)%2 else '44352E')
            dark=(i,j) in {(0,0),(4,0),(6,0),(1,1),(3,1),(7,1),(2,2),(5,2),(6,3),(3,3)}
            if dark or (i,j) in {(0,7),(1,7),(5,7),(7,7),(0,6),(2,6),(6,6),(3,5),(1,4),(4,4)}:
                h=.084 if j in (0,7) else .056
                col='392720' if dark else 'DECEAA'
                s.hull([(xx,dd,.027+v*h,r,r) for v,r in
                        ((0,.021),(.10,.020),(.25,.011),(.54,.007),(.64,.016),(.85,.016),(1,.008))],
                       col,'Steel',6)


def common_room(rng):
    s=Sculpture()
    # Frayed rug. Its narrow pattern and broken fringe keep it grounded
    # through the glancing-angle reflection at the bottom of the image.
    with s.frame(.018,-3.886,.003,.013):
        s.box(0,0,.005,3.082,2.389,.011,'A88B5B','Fabric')
        for j,(w,c) in enumerate(((.037,'613A2C'),(.014,'D3AD72'),(.027,'6F4836'))):
            x=1.46-j*.064
            d=1.126-j*.064
            for v in (-1,1):
                s.quad(v*x,0,.011,w,2*d+w,c,'Fabric')
                s.quad(0,v*d,.011,2*x-w,w,c,'Fabric')
        for i in range(25):
            x=(i-12)*.109
            for v in (-1,1):
                s.quad(x,v*.936,.011,.061,.061,'5B4231' if i%2 else 'C69C66','Fabric',pi/4)
        for i in range(93):
            x=(i-46)*.032
            s.quad(x,1.211,.008,.016,rng.uniform(.041,.087),'AA9466','Fabric',rng.uniform(-.19,.19))
        s.quad(0,0,.011,1.21,1.21,'69503B','Fabric',pi/4)
    # Pedestal table, scuffed planks, unfinished game.
    with s.frame(.069,-3.927,.018,.027):
        for x in (-.49,.49):
            s.hull([(x,0,z,w,d) for z,w,d in
                    ((0,.084,.244),(.052,.072,.244),(.145,.051,.14),(.247,.061,.064),
                     (.31,.084,.086),(.397,.052,.064),(.531,.052,.066),(.581,.086,.091),(.71,.082,.128))],
                   WALNUT,'Fabric',8)
            for v in (-1,1):
                s.tube((x,0,.128),(x,.37*v,.048),.054,'5D402D','Fabric',7,end=.034)
                s.cyl(x,.371*v,.039,.045,.076,'70503B','Fabric',7)
        s.box(0,0,.30,1.004,.048,.079,WALNUT,'Fabric')
        s.box(0,0,.681,1.278,.729,.082,'513729','Fabric')
        for i in range(4):
            s.box(0,(i-1.5)*.214,.742,1.48,.212,.059,tint(WALNUT,.91+i*.045),'Fabric')
        with s.frame(.005,0,.772,-.11):
            chess(s)
        for x,d in ((.484,-.267),(-.452,.23)):
            s.cyl(x,d,.831,.048,.117,'B7C2AA','Car',10)
            s.cyl(x,d,.888,.043,.006,'322B21','Paint',10)
            cable(s,[(x+.038,d,.875),(x+.078,d,.876),(x+.082,d,.813),(x+.037,d,.802)],.008,PALE)
        for i in range(4):
            s.quad(.463+rng.uniform(-.042,.052),.182+i*.017,.773+i*.002,.163,.184,
                   'D5C8A4','Fabric',-.25+i*.08)
        s.tube((.367,.101,.781),(.566,.18,.783),.007,'85392E','Car',6)
        flask(s,-.565,-.171,.772,.244,'705038',1,.037)
        s.box(-.486,-.348,.79,.198,.136,.032,'3F5139','Fabric')
    with s.frame(-1.055,-3.733,.017,1.163):
        chair(s,'835839',False)
    with s.frame(1.101,-3.519,.017,-1.209):
        chair(s,'B9C5A5')
    # The residents have left a scuffed old ball under the table.
    with s.frame(-.766,-2.904,.136,-.084):
        s.ball(0,0,0,.166,.123,.121,'B58958','Fabric',11)
        for v in (-1,1):
            s.tube((v*.102,0,0),(v*.117,0,0),.088,'CCC39E','Fabric',10,end=.078)
        for i in range(4):
            s.box(-.034+i*.023,.108,.038,.008,.023,.047,'715248','Fabric',lean=.41)
    emit(s,'CommonRoom')


def floor_litter(rng):
    s=Sculpture()
    for side in (-1,1):
        for i in range(48):
            x=.2+side*rng.uniform(1.16,2.031)
            d=rng.uniform(-2.38,-.259)
            scale=rng.uniform(.006,.036)
            col=rng.choice(('837E65','B39D72','695038','584A36','313C35'))
            s.box(x,d,scale*.427,scale*1.603,scale,.731*scale,col,'Fabric',rng.uniform(0,pi))
        for i in range(5):
            x=.2+side*rng.uniform(1.061,1.946)
            s.quad(x,rng.uniform(-2.332,-.404),.004+i*.00038,.131,.183,
                   rng.choice(('C3B68E','776948','A3956B')),'Fabric',rng.uniform(0,pi))
    s.box(-1.422,-.446,.012,.547,.061,.025,'6B5947','Fabric',.151)
    s.box(1.761,-2.252,.009,.372,.142,.019,'4D3930','Fabric',-.236)
    emit(s,'Litter')


def build():
    rng = Random(21287)
    architecture(rng)
    stairwell()
    right_provisions(rng)
    left_provisions(rng)
    radio_bench(rng)
    back_stock(rng)
    common_room(rng)
    floor_litter(rng)

