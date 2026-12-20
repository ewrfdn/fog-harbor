"""Fog Harbour distant scenery, editable in Harbour.blend.

The two rooftop fittings, fairway and industrial shoreline remain in world space.
Only the narrow skyline extensions named MenuDistant_* belong to the title camera.
Invoke build() after checkpoints(), before serialising the city's layout.
"""
from math import sin, cos, pi, tau
from random import Random
from streets import begin, finish, s

# World plan uses (east, south, height). The current sculpture is emptied by finish.
b = s.box
P, M, C, G, W = 'Paint', 'Steel', 'Cast', 'Glow', 'Weak'
iron, slate, oxide = '333e49', '44515a', '934135'
ivory, sodium, ice, warning = 'bdb8a4', 'ffc079', 'a3d9e8', 'f7492d'
roof_group = '09–10  •  Water & radio'
stage_group = 'Title  •  Distant apartments'
sea_group = 'Port  •  Outer harbour'
sea = -.92


def strut(a, z, radius=.075, col=iron, sides=4):
    s.tube(a, z, radius, col, M, sides)


def light_cap(x,y,h,col=warning,r=.122):
    """Small self-lit lens on a dark socket, no light node or layout record."""
    s.cyl(x,y,h+r*.24,r*1.24,r*.48,iron,M,6)
    s.cyl(x,y,h+r*1.34,r,r*1.72,col,G,6,r*.81)


def panel(x,y,z,w,h,col,material=P):
    # The normal points south in the current local frame.
    s.poly([(x-w/2,y,z-h/2),(x-w/2,y,z+h/2),
            (x+w/2,y,z+h/2),(x+w/2,y,z-h/2)],col,material)


def rooftop():
    # Flat Grime slab on the west-facing apartment, above the old utility ducts.
    # The legs stand between the fan at (79.8,-21.5) and the patch at z=-14.1.
    begin(81.32,-17.54,roof_group)
    for j in (-1,1):
        for k in (-1,1):
            x,y=j*1.14,k*1.14
            b(x,y,.09,.46,.46,.18,'818988',C)
            b(x,y,1.42,.145,.145,2.53,iron,M)
            b(x,y,2.43,.31,.31,.42,'634333','Corrode')
            strut((x,y,.38),(-x,y,2.41),.046,slate)
            strut((x,y,.38),(x,-y,2.41),.046,slate)
        b(0,j*1.14,2.64,3.84,.21,.24,iron,M)
        b(j*1.69,0,2.66,.18,3.26,.2,iron,M)
    s.cyl(0,0,2.82,2.17,.16,'565f5a','Plate',16)
    s.cyl(0,0,4.50,1.728,3.21,'80604c','Corrode',16,1.77)
    for k in range(5):
        s.cyl(0,0,3.05+k*.73,1.771+k*.01,.078,iron,M,16)
    for k in range(16):
        a=(k+.5)*tau/16
        strut((1.7*cos(a),1.7*sin(a),2.93),
              (1.746*cos(a),1.746*sin(a),6.08),.023,'644836',3)
    s.cyl(0,0,6.145,1.917,.115,'56606a',M,16)
    s.cyl(0,0,6.624,1.912,.85,'343e46',M,16,.184)
    s.cyl(0,0,7.09,.21,.11,iron,M,8)
    light_cap(0,0,7.145,r=.093)
    # Guarded catwalk, service ladder and overflow pipe.
    for k in range(12):
        a=tau*k/12
        x,y=2.103*cos(a),2.103*sin(a)
        b(x,y,3.34,.059,.059,.93,slate,M)
        if k!=5:
            strut((x,y,3.79),(2.103*cos(a+tau/12),2.103*sin(a+tau/12),3.79),.038,slate)
    for k in (-1,1):
        b(-2.17,k*.234,2.18,.068,.062,3.56,iron,M)
    for k in range(11):
        b(-2.17,0,.63+k*.301,.059,.537,.05,'8a8476',M)
    s.cyl(.56,.45,1.425,.11,2.85,'45515a',M,7)
    for z in (.36,1.86,2.59):
        s.cyl(.56,.45,z,.147,.113,'995537','Corrode',8)
    finish('HarborTank_10',13.544)

    # Slim three-legged aerial on the motel roof. Anchor it just inside the
    # parapet; the cylindrical tank farther north already belongs to Lot_09.
    begin(49.77,-46.77,roof_group)
    for i in range(3):
        a=tau*i/3
        x,y=cos(a),sin(a)
        b(x,y,.142,.48,.46,.284,'939491',C)
        strut((x,y,.25),(x*.142,y*.142,7.49),.073,'53575a')
        for j in range(5):
            r1,r2=1-j*.171,.829-j*.171
            strut((x*r1,y*r1,.28+j*1.44),
                  (cos(a+tau/3)*r2,sin(a+tau/3)*r2,1.72+j*1.44),.049,'71473a',3)
    for k in range(2):
        b(0,0,5.07+k*1.76,1.47-k*.39,.14,.127,ivory,M)
        for j in (-1,1):
            b(j*(.73-k*.19),0,5.07+k*1.76,.155,.153,1.14,'868983',M)
    s.cyl(0,0,8.47,.105,2.26,'65686a',M,6,.054)
    light_cap(0,0,9.60,r=.12)
    finish('HarborRadio_09',7.464)


def apartments(n,x,y,ground,w,d,levels,style):
    """Title-only setbacks on existing blocks and two empty industrial pads.

    Window bays use single planes, real slab edges, dry service ribbons and
    occasional unlit gaps. Facades on the opposite side stay editable too.
    """
    begin(x,y,stage_group)
    rand=Random(803+n)
    pitch=2.93
    h=pitch*levels
    masonry=['5f6666','58616a','646462','715958'][style]
    face=['Masonry','Stained','Cast','Brick'][style]
    shade=['3c474d','3b484f','444d55','473e3d'][style]
    b(0,0,h/2,w,d,h,masonry,face)
    b(0,0,.36,w+.21,d+.21,.72,shade,'Stained')
    for face_id in range(4):
        span,depth=(w,d) if not face_id%2 else (d,w)
        count=max(2,round((span-1.06)/2.37))
        pitch_x=(span-1.02)/count
        with s.frame(0,0,0,face_id*pi/2),s.frame(0,depth/2,0):
            for j in (-1,1):
                b(j*(span*.5-.23),.061,h*.5,.35,.184,h,'444b50',C)
            for col in range(count):
                cx=(col-(count-1)/2)*pitch_x
                if style in (1,2):
                    b(cx,.046,h*.5,pitch_x*.81,.15,h-.66,shade,M)
                if style==1 and col==count//2:
                    # Unbroken lift riser in the taller residential tower.
                    b(cx,.25,h*.5+.155,pitch_x*.77,.42,h+.31,'64717a','Stained')
                    for k in range(levels):
                        panel(cx,.47,1.36+k*pitch,.55,.83,'13212c','Glass')
                    continue
                for floor in range(levels):
                    z=1.71+floor*pitch
                    lit=rand.random()<(.095 if face_id in (0,3) else .04)
                    shade_y=.151 if style in (1,2) else .045
                    tint=rand.choice(('efab65','c58a4e','699199','8bbcc9','e9a769')) if lit else rand.choice(('192832','26323e','17232b'))
                    width=pitch_x*(.71 if style!=3 else .57)
                    height=1.43 if style!=2 else 1.68
                    panel(cx,shade_y,z,width,height,tint,W if lit else 'Glass')
                    if lit or style==3:
                        panel(cx+.13,shade_y+.018,z,.097,height,iron)
                        panel(cx,shade_y+.022,z+.32,width,.068,iron)
                    if style==2 and not col%2:
                        b(cx,.37,z-.83,pitch_x*.92,.69,.16,slate,M)
                        panel(cx,.713,z-.47,pitch_x*.92,.64,'454b52',M)
            if style in (0,3):
                for floor in range(1,levels):
                    b(0,.08,pitch*floor,span,.18,.186,shade,M)
    b(0,0,h+.148,w+.33,d+.33,.296,'464f56',M)
    b(0,0,h+.424,w+.115,d+.115,.279,shade,C)
    sx=.16*w if n%2 else -.133*w
    b(sx,0,h+1.55,w*.47,d*.48,2.06,shade,'Stained')
    b(sx,0,h+2.66,w*.49,d*.5,.19,'333d45',M)
    for j in (-1,1):
        b(sx+j*w*.137,0,h+3.06,.51,.51,.74,iron,M)
        b(sx+j*w*.137,0,h+3.486,.65,.63,.119,'525354',M)
    if n in (1,3):
        b(sx,0,h+4.53,.139,.139,3.56,slate,M)
        b(sx,0,h+5.08,1.66,.103,.097,slate,M)
        light_cap(sx,0,h+6.31,r=.139)
    else:
        light_cap(-w*.426,d*.41,h+.564,r=.133)
    finish('MenuDistant_%02d'%n,ground)


def skyline():
    # Existing Lot_10 roof equipment is behind each setback. The other two
    # profiles are low-footprint service cores seen through the far street gaps.
    apartments(1,88.65,-85.18,.0515,7.84,7.04,9,3)
    apartments(2,84.76,-46.92,10.504,13.06,5.54,4,0)
    apartments(3,111.47,-44.95,13.544,8.21,7.76,6,1)
    apartments(4,140.78,-11.94,.0515,6.24,5.66,7,2)

def fairway():
    # RescueBoat's swept hull covers z=177.5–185.5. Keep all navigation
    # beacons well to the south of it, including their floats and moorings.
    begin(0,195,sea_group)
    for i,(x,y) in enumerate(((74,-1.8),(41,1.3),(7,-.76),(-26,1.9),(-60,.19))):
        with s.frame(x,y,sea,i*.94):
            s.hull([(0,0,-.37,.38,.38),(0,0,.07,.73,.73),
                    (0,0,.39,.73,.73),(0,0,.50,.48,.48)],'82362f',M,9)
            s.cyl(0,0,.27,.741,.101,ivory,M,9)
            s.cyl(0,0,.535,.51,.093,iron,M,9)
            for k in range(3):
                a=k*tau/3
                x1,y1=cos(a),sin(a)
                strut((x1*.36,y1*.36,.57),(x1*.194,y1*.194,1.64),.049,oxide)
            s.cyl(0,0,1.68,.301,.166,oxide,M,7)
            s.cyl(0,0,1.95,.192,.392,warning,G,7)
            s.cyl(0,0,2.19,.277,.11,iron,M,7)
            # The hoop doubles as a lifting eye.
            for j in (-1,1):
                b(.106*j,0,2.33,.052,.063,.194,iron,M)
            b(0,0,2.43,.259,.055,.05,iron,M)
    finish('HarborFairway')

    for n,(x,y) in enumerate(((68,213.4),(-51.5,212))):
        # Isolated lighted dolphins. These are fixed piles, not part of the boat.
        begin(x,y,sea_group)
        for j in range(5):
            yaw=tau*j/5
            s.cyl(1.31*cos(yaw),1.31*sin(yaw),-.39,.269,2.44,'514743','Corrode',7)
        s.cyl(0,0,.73,1.92,.67,'696d6a','Stained',10)
        s.cyl(0,0,1.10,1.86,.099,iron,M,10)
        for k in range(4):
            s.cyl(0,0,1.645+.997*k,1.01-k*.104,.997,
                  oxide if k%2==0 else ivory,M,12,.906-k*.104)
        s.cyl(0,0,5.21,1.13,.179,slate,M,10)
        for j in range(8):
            u=tau*j/8
            x1,y1=1.052*cos(u),1.052*sin(u)
            b(x1,y1,5.666,.055,.055,.768,iron,M)
            strut((x1,y1,6.05),(1.052*cos(u+pi/4),1.052*sin(u+pi/4),6.05),.043,slate)
        s.cyl(0,0,5.65,.423,.721,iron,M,8)
        s.cyl(0,0,6.39,.363,.79,'80e8bd',G,8)
        s.cyl(0,0,6.95,.55,.39,'36444d',M,8,.106)
        b(0,0,7.464,.069,.069,.753,iron,M)
        finish('HarborMarker_%02d'%n)


def pier_lamp(x,y,z,col,scale=1):
    h=4.9*scale
    b(x,y,z+h*.5,.127,.15,h,slate,M)
    b(x,y,z+h,.14,.93,.155,slate,M)
    b(x,y-.492,z+h,.81,.526,.177,iron,M)
    b(x,y-.588,z+h-.107,.728,.39,.117,col,G)


def rock_slope(span,edge,seed):
    # Two staggered courses of deliberately angular armour stone.
    rand=Random(seed)
    for row in range(2):
        count=round(span/(2.45 if row==0 else 2.87))
        for i in range(count):
            x=(i+.5-count/2)*span/count+rand.uniform(-.27,.27)
            y=edge-.63-row*1.05+rand.uniform(-.24,.24)
            a=rand.uniform(.91,1.67)
            h=rand.uniform(.75,1.23)-row*.27
            q=rand.randrange(5)
            col=('4b5055','635c52','52616a','4c4c4a','615e56')[q]
            with s.frame(x,y,sea,rand.uniform(-.4,.4)):
                s.loft([[(-a,-.66,-.29),(a*.74,-1.01,-.29),(a,.44,-.29),(.09,1.2,-.29),(-a*.83,.74,-.29)],
                        [(-a*.79,-.55,h*.49),(a*.56,-.64,h),(a*.68,.36,h*.96),
                         (.04,.76,h*.94),(-a*.55,.53,h*.72)]],col,C)


def wharves():
    # The stepped line of the old seawall leaves two clear, open-water inlets.
    for i,(cx,y,w,d,angle) in enumerate(((31,236.6,88,9.42,-.036),(-45,228.84,59,8.6,-.026))):
        begin(cx,y,sea_group)
        with s.frame(0,0,0,angle):
            b(0,0,-.773,w,d,1.96,'6c706c','Stained')
            b(0,0,.293,w+.24,d+.27,.18,'888579',C)
            b(0,-d/2-.062,-.08,w,.144,.174,'272c32',M)
            # Tide-stained vertical fenders, pile caps, and lateral safety paint.
            for j in range(round(w/4.25)):
                x=-w/2+1.26+j*4.25
                b(x,-d/2-.178,-.13,.382,.37,1.74,iron,M)
                b(x,-d/2-.178,.802,.415,.381,.144,'aa7e40',M)
                if j%3==1:
                    b(x+1.31,-d/2-.153,.226,1.79,.052,.23,'ba8d48')
            for j in range(5 if i==0 else 4):
                x=-w/2+1.09+(w-2.19)*j/(4 if i==0 else 3)
                pier_lamp(x,-d/2+.59,.38,ice if j in (1,4) else sodium,.89+.082*(j%3))
            if not i:
                # Rail beds for the large travelling harbour crane.
                for side in (-1,1):
                    b(-2,side*2.08,.45,26,.171,.152,'626260',M)
                for j in range(9):
                    x=15.1+(j%4)*6.33
                    z=.39+(j//4)*2.46
                    y=-1.81 if j%2 else 1.22
                    cargo(x,y,z,j)
            else:
                for j in range(6):
                    cargo(-17.8+j%3*6.42,1.91 if j%2 else -1.18,.385,j+1)
                for j in range(2):
                    cargo(-17.8+j*6.42,1.91 if j==0 else -1.18,2.846,j+3)
        finish('HarborWharf_%02d'%i)

    # A low distant breakwater closes the sea's far edge, without a continuous
    # tall wall. Shafts and tanks behind it give widely separated landmarks.
    begin(-9,261,sea_group)
    b(0,0,-.59,188,10.5,2.12,'5a615f','Stained')
    b(0,0,.54,188.4,10.77,.175,'6e7371',C)
    rock_slope(188,-5.24,197)
    for x in [-91,-74,-45,-32,-2,26,44,63,82]:
        pier_lamp(x,-4.45,.61,sodium if x%2 else ice,.61)
    for x in [-72,-21,31,39,47]:
        h=4.72+(x%3)*.68
        s.cyl(x,.07,.6+h*.5,3.31,h,'6e7774','Stained',12)
        s.cyl(x,.07,h+.666,3.47,.149,iron,M,12)
        s.cyl(x,.07,h+1.121,3.365,.813,'535e60',M,12,.38)
        s.cyl(x,.07,h+1.77,.45,.52,iron,M,7)
        for k in range(3):
            s.cyl(x,.07,1.18+k*1.78,3.36,.113,'484d50',M,12)
    for x in [-54,-3,60]:
        b(x,0,2.36,12.61,7.8,3.48,'55585b','Shutter')
        for j in (-1,1):
            b(x,j*2.04,4.59,13,4.33,.189,slate,M,lean=-.254*j)
        for j in (-4,-2,0,4):
            b(x+j,-3.952,3.11,1.38,.083,.58,'ce9058' if j==-4 else '172635',W if j==-4 else 'Glass')
    finish('HarborBreakwater')


def cargo(x,y,z,i):
    col=('874839','474f59','45595c','605f64','8a6037')[i%5]
    b(x,y,z+1.23,6.067,2.478,2.451,col,'Shutter')
    for j in (-1,1):
        b(x,y+j*1.24,z+2.4,6.09,.13,.124,slate,M)
        b(x+2.94*j,y-1.26,z+1.25,.106,.106,2.42,slate,M)
    b(x-2.32,y-1.25,z+1.89,.74,.044,.33,'baa17b',M)

def crane(i,x,y,angle,scale):
    """Rail portal and an asymmetric lattice jib with a double hook block."""
    begin(x,y,sea_group)
    u=scale
    ground=.531 if i==0 else .39
    frame='914236' if not i else '865a3c'
    with s.frame(0,0,ground,angle):
        for j in (-1,1):
            for k in (-1,1):
                a=j*2.85*u
                v=k*2.08*u
                b(a,v,.31*u,2.08*u,.62*u,.62*u,iron,M)
                strut((a,v,.55*u),(1.19*u*j,.955*u*k,5.05*u),.319*u,frame,5)
                strut((a,v,.55*u),(2.51*u*j,-v,1.64*u),.124*u,frame)
            b(0,j*1.49*u,2.72*u,4.43*u,.27*u,.26*u,frame,M)
            b(0,j*1.16*u,4.77*u,4.18*u,.279*u,.34*u,frame,M)
            strut((1.94*u,j*1.54*u,2.72*u),(-1.48*u,j*1.22*u,4.74*u),.086*u,frame)
        s.cyl(0,0,5.17*u,1.839*u,.49*u,iron,M,10)
        s.cyl(0,0,5.58*u,1.48*u,.39*u,ivory,M,10)
        with s.frame(0,0,0,-.198 if not i else .14):
            b(0,0,6.1*u,6.42*u,4.17*u,.74*u,frame,M)
            b(-1.21*u,0,7.79*u,3.73*u,3.5*u,2.67*u,'67605a','Corrode')
            b(-1.21*u,0,9.18*u,3.93*u,3.64*u,.22*u,slate,M)
            for k in range(4):
                b((-2.54+k*.74)*u,-1.779*u,8.04*u,.49*u,.079*u,1.41*u,iron,M)
            b(1.79*u,-1.18*u,7.56*u,2.23*u,1.79*u,2.36*u,ivory,M)
            b(1.79*u,-1.18*u,8.776*u,2.5*u,2.02*u,.17*u,frame,M)
            for k in (-1,0,1):
                b((1.79+k*.71)*u,-2.092*u,7.979*u,.636*u,.05*u,.985*u,
                  'ac854e' if k==1 else '263844',W if k==1 else 'Glass')
            b(2.927*u,-1.18*u,7.979*u,.05*u,1.51*u,.985*u,'42555b','Glass')
            # The counterweight is tied into the apex, clear of the slewing deck.
            b(-5.229*u,0,8.019*u,2.53*u,2.72*u,2.06*u,'726c60',C)
            b(-5.229*u,0,9.141*u,2.86*u,3.09*u,.22*u,frame,M)
            for k in (-1,1):
                b(-3.57*u,k*1.23*u,8.996*u,4.36*u,.24*u,.237*u,frame,M)
                strut((-5.77*u,k*1.25*u,9.17*u),(-1.94*u,.69*k*u,14.15*u),.086*u,iron)
                for j in (-1,1):
                    strut(((-1.13+j*1.92)*u,1.41*k*u,9.17*u),
                          (-1.94*u,.69*k*u,14.15*u),.156*u,frame)
                strut((-1.94*u,.69*k*u,14.15*u),(10.8*u,.547*k*u,12.84*u),.063*u,slate)
            b(-1.94*u,0,14.22*u,.393*u,1.83*u,.31*u,ivory,M)
            light_cap(-1.94*u,0,14.35*u,r=.142)
            # Under-slung trolley and cables below the red-and-white box girder.
            def beam(n,k,l):
                f=n/12
                return ((1.05+16.34*f)*u,(.79-.39*f)*u*k,
                        (8.11+4.95*f+(1.61-.66*f)*l)*u)
            for n in range(12):
                colour=ivory if n in (2,3,7,8,11) else frame
                for k in (-1,1):
                    for l in (0,1):
                        strut(beam(n,k,l),beam(n+1,k,l),.131*u,colour)
                    strut(beam(n,k,n%2),beam(n+1,k,1-n%2),.082*u,colour,3)
                    if n%3==0:strut(beam(n,k,0),beam(n,k,1),.081*u,colour)
                strut(beam(n,-1,0),beam(n,1,0),.078*u,colour)
                strut(beam(n,-1,1),beam(n,1,1),.078*u,colour)
            b(17.39*u,0,13.57*u,.371*u,1.12*u,1.24*u,frame,M)
            light_cap(17.39*u,0,14.19*u,r=.143)
            ht=5 if not i else 6.9
            for k in (-1,1):
                strut((16.5*u,k*.32*u,12.85*u),(16.5*u,k*.26*u,ht*u),.042*u,iron)
            b(16.5*u,0,ht*u,.579*u,1.01*u,.721*u,'bc833d',M)
            strut((16.5*u,0,ht*u),(16.5*u,0,(ht-.99)*u),.11*u,iron)
            b(16.5*u,0,(ht-1.1)*u,2.21*u,.497*u,.278*u,iron,M)
    finish('HarborDerrick_%02d'%i)


def transmission():
    """Distant lattice poles and gently sagging lines behind the tank farm."""
    begin(0,261,sea_group)
    nodes=[(-95,12.7),(-42,13.87),(10,12.18),(63,13.15)]
    for n,(x,h) in enumerate(nodes):
        with s.frame(x,0,.66):
            def post(i,j,k):
                r=(1.581,.922,.464,.369,.293)[i]
                return (r*j,r*k,h*(0,.329,.684,.834,.958)[i])
            for j in (-1,1):
                for k in (-1,1):
                    b(j*1.58,k*1.58,.317,.738,.733,.694,'787976',C)
                    for step in range(4):
                        strut(post(step,j,k),post(step+1,j,k),.094,slate)
                        strut(post(step,j,k),post(step+1,-j,k),.052,slate,3)
                        strut(post(step,j,k),post(step+1,j,-k),.052,slate,3)
                for r,top in ((3.18,.827),(2.28,.94)):
                    strut((0,0,(top-.132)*h),(j*r,0,h*top),.081,slate)
                    b(j*r,0,h*top-.231,.178,.165,.532,'676653',M)
                    if j==1:
                        b(0,0,h*top,2*r,.205,.16,slate,M)
            strut((0,0,h*.95),(0,0,h*1.03),.091,slate)
            if n%2:light_cap(0,0,h*1.03,r=.131)
    for (x1,h1),(x2,h2) in zip(nodes,nodes[1:]):
        for off,top,sag in ((-3.18,.827,.856),(2.28,.94,1.35)):
            def wire(j):
                t=j/10
                return (x1+off+(x2-x1)*t,0,.176+top*(h1+(h2-h1)*t)-sag*4*t*(1-t))
            for j in range(10):
                strut(wire(j),wire(j+1),.044,'252c35',3)
    finish('HarborTransmission')


def build():
    """Append decorative meshes; leave gameplay records and random state intact."""
    rooftop()
    skyline()
    fairway()
    wharves()
    crane(0,29,236.528,-.036,1)
    crane(1,-22.8,229.42,-.026,.79)
    transmission()
