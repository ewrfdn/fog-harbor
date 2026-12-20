"""Lot-specific details for the four industrial blocks. All coordinates in metres.

Call dress(index) in the active lot's frame after its heavy equipment is placed.
Only the existing lot mesh is extended. No entities or navigation records.
"""
from math import sin, cos, pi, tau, hypot, atan2
from random import Random
from streets import s

STEEL, RUST, PAINT = 'Steel', 'Corrode', 'Paint'
IRON, RUBBER, CREAM = '55595a', '212329', 'ddd7bb'
GOLD, RED, TEAL = 'db9935', 'ab3b2b', '306979'
b = s.box


def _bar(p, q, radius, shade=IRON, mat=STEEL):
    s.tube(p, q, radius, shade, mat, 5)


def _flat(x, y, r, a, z):
    return x+r*cos(a), y+r*sin(a), z


def _patch(rng, x, y, z, rx, ry, shade, mat, n=17, ragged=.22):
    """Triangulated lobes keep long, irregular oil and ash edges well defined."""
    points = [(x, y, z)]
    for k in range(n):
        a = tau*k/n
        r = rng.uniform(1-ragged, 1+ragged)
        points.append((x+rx*r*cos(a), y+ry*r*sin(a), z))
    s.add(points, [(0, k+1, 1+(k+1)%n) for k in range(n)], shade, mat)


def _streak(p, q, width, shade, z=.065, mat='Stained'):
    x, y = p
    u, v = q
    s.quad((x+u)/2, (y+v)/2, z, hypot(u-x, v-y), width, shade, mat, atan2(y-v, u-x))


def _hose(points, shade, radius=.042, h=.097):
    for p, q in zip(points, points[1:]):
        _bar((*p, h), (*q, h), radius, shade, PAINT)
    for k in (0, -1):
        x, y = points[k]
        u, v = points[1 if k == 0 else -2]
        scale = .16 / hypot(u-x, v-y)
        _bar((x, y, h), (x+scale*(u-x), y+scale*(v-y), h), radius*1.46, 'af8f58')


def _chippings(rng, x, y, rx, ry, count, burnt=False):
    """Shallow wedge-shaped shards resting on the existing 51 mm slab."""
    tones = ('766860','514542','3f3635','ac7b52') if burnt else ('b9ad94','917666','a78466','6f7373')
    for _ in range(count):
        a = rng.random()*tau
        rr = rng.random()**.58
        u, v = x+rx*rr*cos(a), y+ry*rr*sin(a)
        size = rng.uniform(.058, .26)
        with s.frame(u, v, .052, rng.uniform(-pi, pi)):
            pts = [(-size, -size*.44, 0), (size, -size*.36, 0), (size*.62, size*.61, 0),
                   (-size*.67, size*.5, 0), (-size*.32, -.014, size*rng.uniform(.26,.54))]
            s.add(pts, [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],
                  rng.choice(tones), rng.choice(('Debris','Cast',PAINT)))


def _tank(rng, side, burned):
    """Skin the three bays between the original 16-sided tank's steel bands."""
    with s.frame(15*side, 19):
        palette = ('715b4d','91634b','5e5650','834938') if burned else ('bdc3b7','98abae','a8a69a','dbd6c9')
        accent = ('973421' if side == 1 else 'ab7436') if burned else ('27758b' if side == 1 else '438080')
        step = tau/16
        def pt(a, r, h):
            return _flat(0, 0, r, a, h)
        def cap(a, r, extra=0):
            return pt(a, r, 5.559-(r-.19)*(.93/2.55)+extra)
        for k in range(16):
            a, e = k*step, (k+1)*step
            bad = burned and (k+side*2) % 16 in (0, 1, 2, 3, 4, 10)
            for j, h in enumerate((1.688, 2.633, 3.578)):
                col = rng.choice(palette) if j != 1 else accent
                if bad and j:
                    col = rng.choice(('262729','49413c','373638'))
                s.poly([pt(a,2.532,h), pt(e,2.532,h), pt(e,2.532,h+.829), pt(a,2.532,h+.829)],
                       col, RUST if bad or (j != 1 and k % 4 == 3) else STEEL)
                # Interpolate *along the same facet*. A circular strip here
                # would float away from the flat-sided cylinder between corners.
                def drip(f, height):
                    return tuple((1-f)*u+f*v for u,v in zip(pt(a,2.542,height), pt(e,2.542,height)))
                t = rng.uniform(.15,.74)
                d = rng.uniform(.092,.413)
                s.poly([drip(t,h+.81), drip(t+.018,h+.81-d), drip(t+.03,h+.79-d*.28),
                        drip(t+.046,h+.754-d*.57), drip(t+.059,h+.81)],
                       'b98c70' if not bad else '514841', RUST)
            col = rng.choice(('282d30','4c433b','73533b','38393c')) if burned else rng.choice(palette)
            curl = rng.uniform(.085,.265) if bad and k%2 else 0.
            s.poly([cap(a,2.724), cap(e,2.724), cap(e,.245,curl), cap(a,.245)], col, RUST if bad else STEEL)
            if not burned or not bad:
                s.poly([cap(a,2.58,.015), cap(e,2.58,.015), cap(e,2.12,.015), cap(a,2.12,.015)],
                       accent, PAINT)
            if k%2==0:
                _bar(cap(a,2.708,.021), cap(a,.41,.021), .031, '8b7663' if burned else '788387')
        for k in (-1, 1):
            b(0,k*1.486,.42,3.12,.158,.21,'665748',RUST)
            _bar((-1.486,k*1.486,.22),(1.486,k*1.486,1.43),.069,'514944')
            b(0,k*1.486,.165,3.34,.45,.213,'b2a89a','Stained')
        # Central flange and vent sit on top of the existing conical roof.
        s.cyl(0,0,5.57,.391,.11,'5d5348',RUST,10)
        s.cyl(0,0,5.637,.333,.044,accent,STEEL,10)
        s.cyl(0,0,5.742,.147,.18,'4b4340',STEEL,8)
        s.cyl(0,0,5.862,.232,.085,'363334' if burned else CREAM,STEEL,8,.198)
        for n in range(6):
            a = tau*n/6
            s.cyl(.293*cos(a),.293*sin(a),5.67,.032,.037,'c9b58b',STEEL,5)
        # Only the shoulders of the old round vessel project beyond the
        # collision box. Set new ladders and valves on the inward diagonals.
        with s.frame(0,0,0,-side*pi*.25):
            for t in (-1,1):
                b(t*.305,2.79,2.69,.062,.077,5.14,accent,STEEL)
                for h in (.67,2.02,4.06):
                    b(t*.305,2.647,h,.075,.345,.074,IRON,STEEL)
                _bar((t*.305,2.79,5.22),(t*.305,1.86,5.23),.037,GOLD)
                _bar((t*.305,1.86,5.23),(t*.305,1.86,4.95),.037,GOLD)
            for j in range(16):
                if burned and j in (4,10,11):
                    continue
                b(0,2.794,.31+j*.287,.605,.062,.048,'988570' if burned else 'bdbca5',STEEL)
        with s.frame(0,0,0,side*pi*.25):
            s.cyl(0,2.71,.15,.216,.196,'736557',RUST,8)
            s.cyl(0,2.71,.269,.161,.049,IRON,STEEL,8)
            b(0,2.71,2.31,.187,.18,4.12,'945838' if burned else TEAL,RUST)
            for h in (.57,2.62,3.8):
                s.cyl(0,2.71,h,.159,.111,'a79270',STEEL,8)
            _bar((0,2.71,1.16),(0,2.967,1.16),.057)
            s.band(0,2.71,.656,.235,.056,RED,STEEL,10)
            for t in (-1,1):
                b(t*.152,2.71,.654,.13,.041,.041,RED,STEEL)
                b(0,2.71+t*.152,.654,.041,.13,.041,RED,STEEL)
            _bar((0,2.71,4.36),(0,2.512,4.36),.085,IRON)
        with s.frame(0,0,0,side*pi/16):
            b(0,2.499,3.035,.76,.04,.724,'d8cdad')
            b(0,2.527,3.036,.431,.025,.431,RED if not burned else '342c2b',PAINT,roll=.7854)
            s.poly([(-.126,2.547,2.973),(-.039,2.547,3.161),(.02,2.547,3.084),
                    (.086,2.547,3.147),(.121,2.547,2.973),(0,2.547,2.907)],'f3d69c')
        if not burned:
            # Partial roof guard, with an opening facing the ladder.
            start = pi*.5+side*pi*.25+.34
            for j in range(10):
                a = start+j*.473
                p = pt(a,1.58,5.816)
                _bar(pt(a,1.58,4.968), p, .029,IRON)
                if j < 9:
                    _bar(p,pt(a+.473,1.58,5.816),.042,GOLD)
        else:
            for p in (-1, 1):
                b(.39*p,0,.334,.385,.385,.551,'685244',RUST)


def _crane(burned):
    """Complete the existing .24 rad tower and its 26 metre jib."""
    color = 'c27b32' if burned else '2c7184'
    trim = '4f4543' if burned else 'a5b5b3'
    with s.frame(13.91,-9,0,.24):
        for t in (-1,1):
            for j in (-1,1):
                b(1.41*j,1.41*t,.249,.362,.362,.396,'a49988','Stained')
                b(1.41*j,1.41*t,.475,.328,.323,.061,trim,STEEL)
            for h in (3.,6.,9.,11.45):
                b(0,1.41*t,h,2.708,.111,.135,color,STEEL)
                b(1.41*t,0,h,.111,2.709,.135,color,STEEL)
            # Upper chord flanges and ribs, inside the original stretched boom.
            b(-4,t*.725,13.704,25.96,.194,.049,trim,STEEL)
            b(-4,t*.85,12.,25.98,.066,.216,color,STEEL)
            # Broken crown on the north site, upright stays on the south jib.
            crown = (-1.02, t*.526,15.65) if burned else (.55,t*.53,17.66)
            _bar((-1.42,t*.716,13.69),crown,.109,color)
            _bar((1.62,t*.716,13.69),crown,.102,color)
            _bar(crown,(8.75,t*.73,13.72),.051,'343333')
            if not (burned and t == 1):
                _bar(crown,(-16.67,t*.73,13.72),.058,'434747')
            else:
                # Parted stay pulled tight at the pulley, then hanging loose.
                _bar(crown,(-3.6,.45,14.29),.05,'484240')
                _bar((-3.6,.45,14.29),(-4.8,.42,12.26),.044,'4b423a')
                _bar((-4.8,.42,12.26),(-4.95,.43,11.05),.039,'413e38')
                _bar((-4.95,.43,11.05),(-4.82,.42,10.44),.037,'4c4743')
            b(-1,t*1.374,12.153,2.24,.059,1.23,'272c30',STEEL)
            for k in (-1,1):
                b(-1+k*.539,t*1.42,12.18,.973,.049,1.012,
                  '36393a' if burned else '466270','Glass')
                _bar((-1+k*.539-.41,t*1.455,11.715),(-1+k*.539-.23,t*1.455,12.64),.017,trim)
            b(-1,1.449*t,11.41,2.281,.079,.354,color,STEEL)
            b(6,t*1.219,12.,3.04,.045,1.956,'746758' if burned else 'c3beac','Stained')
            for k in range(7):
                b(4.76+k*.413,t*1.256,12.,.128,.037,1.63,
                  '433d39' if k%2 else color,PAINT,roll=.188)
            _bar((-12,.29*t,11.89),(-12,.235*t,3.73),.033,'373532')
        for x in (-16.84,-14.,-10.,-6.,-2.,2.,6.,8.85):
            b(x,0,13.624,.127,1.41,.113,trim,STEEL)
        b(crown[0],0,crown[2],.25,1.342,.215,trim,STEEL)
        b(0,0,10.999,2.734,2.693,.179,'65513c','Plate')
        b(-1,0,12.949,2.54,2.8,.129,color,STEEL)
        b(-1.014,0,13.063,1.244,1.161,.112,IRON,STEEL)
        for k in range(6):
            b(-1, -.418+.161*k,13.131,1.03,.053,.04,'8f7e67',RUST)
        for k in range(5):
            b(4.708+.636*k,0,13.157,.552,2.33,.09,'94897a','Stained')
        b(-12,0,11.809,1.247,1.689,.194,trim,STEEL)
        for j in (-1,1):
            b(-12,.361*j,3.5,.675,.064,.516,'d9b47a')
            for i in (-1,0,1):
                b(-12+i*.166,.404*j,3.502,.076,.032,.448,'50453a',roll=.275)
        b(0,0,.284,2.24,2.24,.464,'847b6e','Stained')
        s.cyl(0,0,.883,.873,.741,'544e45','Corrode',12)
        s.cyl(0,0,1.293,.926,.131,'9b7843',STEEL,12)
        for k in range(3):
            s.cyl(0,0,.722+k*.161,.891,.051,trim,STEEL,12)


def _tank_skid():
    """Banding, saddle cradle and tank-container shell on the heavy steel rails."""
    for t in (-1,1):
        b(0,1.055*t,2.862,5.631,.151,.182,'596b69',STEEL)
        b(0,1.055*t,4.579,5.602,.107,.107,TEAL,STEEL)
        for j in (-1,1):
            b(j*2.73,1.055*t,3.746,.133,.132,1.79,'49707c',STEEL)
            _bar((j*2.72,1.055*t,2.95),(j*2.09,1.055*t,4.54),.047,'c5bd9d')
        for h in (2.956,4.58):
            b(2.731*t,0,h,.131,2.114,.097,'657d78',STEEL)
        b(t*1.74,0,2.962,.254,2.033,.18,'7e6a51',RUST)
    s.tube((-2.491,0,3.754),(2.491,0,3.754),.827,'cabda7',STEEL,12)
    for t in (-1,1):
        s.tube((t*2.488,0,3.754),(t*2.601,0,3.754),.824,'9fa19c',STEEL,12,.67)
        s.tube((t*1.516,0,3.754),(t*1.701,0,3.754),.852,'417171',STEEL,12)
    s.tube((-.756,0,3.754),(.756,0,3.754),.833,'8c4b36',STEEL,12)
    s.cyl(0,0,4.611,.255,.149,'454c4b',STEEL,8)
    s.cyl(0,0,4.702,.287,.068,'876948',RUST,8)


def _girders(rng, burnt=False):
    """Band-sawn I beams or a collapsed scaffold rack on a container top."""
    for t in (-1,1):
        b(1.489*t,0,2.835,.189,2.066,.126,'6f5340',PAINT)
    for k in range(5):
        w = rng.uniform(3.92,5.101)
        y = (k-2)*.392
        shade = rng.choice(('65483a','554741','927052')) if burnt else rng.choice(('585b5b','968579','9c673f'))
        with s.frame(rng.uniform(-.133,.14),y,2.898,rng.uniform(-.014,.013)):
            b(0,0,.135,w,.047,.262,shade,RUST)
            for z in (.022,.262):
                b(0,0,z,w,.181,.037,shade,STEEL)
    if burnt:
        for k in (-1,1):
            b(.172*k,.37*k,3.224,4.665,.138,.094,'353334',RUST,yaw=.112*k)
        b(-.774,-.017,3.332,2.969,.124,.111,'917460',RUST,yaw=-.54)
    else:
        for t in (-1,1):
            b(1.489*t,0,3.196,.139,1.863,.043,GOLD,STEEL)
            for a in (-1,1):
                b(1.489*t,a*.925,3.035,.139,.046,.315,GOLD,STEEL)


def _cooler():
    """Refrigeration packs and flush roof ducts on the cannery containers."""
    b(0,0,2.81,5.514,2.092,.078,'8d9d9c','Stained')
    b(.461,0,2.949,4.231,1.65,.234,'b6bdac',STEEL)
    b(-1.846,0,3.019,1.32,1.886,.39,'638485',STEEL)
    for a in (-1,1):
        for h in (3.067,3.168):
            b(-1.847,a*.947,h,1.183,.043,.035,'373d43',STEEL)
        b(.531,.686*a,3.1,3.96,.117,.082,'798078',RUST)
        b(-1.842,a*.39,3.24,1.094,.578,.064,'59646a','Plate')
    for k in (-1,1):
        x = .513+k*1.007
        s.cyl(x,0,3.086,.576,.06,'30383e',PAINT,12)
        s.band(x,0,3.123,.579,.064,'a39884',STEEL,12)
        for j in range(5):
            with s.frame(x,0,3.118,tau*j/5):
                s.poly([(.072,-.051,0),(.498,-.023,0),(.367,.141,.017),(.093,.041,.023)],'737e82',STEEL)
        s.cyl(x,0,3.169,.127,.083,'8c8c7d',STEEL,8)


def _staves(rng, x, y, yaw, black=False):
    """Broken shipping pallet lying on its skids."""
    colours = ('3e3836','4b4038','775540') if black else ('ac865f','907253','72533b')
    with s.frame(x,y,0,yaw):
        for j in (-1,1):
            b(j*.582,0,.077,.071,1.039,.052,'584838')
        for j in range(5):
            if j == 1:
                b(.358,-.201,.126,.77,.149,.044,rng.choice(colours),yaw=.043)
                b(-.625,-.198,.126,.414,.149,.044,rng.choice(colours),yaw=-.102)
            else:
                b(0,(j-2)*.219,.126,rng.uniform(1.39,1.68),.161,.044,rng.choice(colours))
        b(-.075,-.133,.17,1.267,.101,.045,rng.choice(colours),yaw=.677)


def _screed(rng, x, y, w, h, yaw, ash=False):
    """Split ground slab with exposed mesh, broken aggregate and torn rebar."""
    with s.frame(x,y,0,yaw):
        w *= .5
        h *= .5
        corners = [(-w,-h*.84),(-w*.79,-h),(w*.84,-h),(w,-h*.5),(w*.83,h*.49),
                   (w*.46,h*.84),(w*.34,h),(w*.047,h*.812),(-w*.34,h),(-w*.74,h*.93),(-w,h*.56)]
        a = ('a89b8c','998775') if ash else ('a8a295','8e8979')
        grit = Random(round(x*1731+y*124))
        vs = [(u*grit.uniform(.88,1.08),v*grit.uniform(.82,1.074),.106) for u,v in corners]
        s.poly(vs,rng.choice(a),'Stained')
        for k, p in enumerate(vs):
            q = vs[(k+1)%len(vs)]
            s.poly([(p[0],p[1],.051),(q[0],q[1],.051),q,p],'716457','Debris')
        for v in (-.47,.11,.62):
            _streak((-w*.92,h*v),(w*.75,h*(v+.03)),.021,'353230',.109,PAINT)
        start = (-.69*w,-h*.95)
        for k in range(7):
            end = (start[0]+rng.uniform(-.12,.26)*w, start[1]+h*.246)
            _streak(start,end,rng.uniform(.016,.048),'332e2c',.111+k*.00028,PAINT)
            start=end
        for k in range(4):
            y = h*(.077+k*.124)
            x = (.67-.064*k)*w
            _bar((x,y,.108),(x+1.079,y+.138,.086),.024,'774f39',RUST)
        for k in range(8):
            _patch(grit,grit.uniform(-w*.68,w*.62),grit.uniform(-h*.52,h*.41),
                   .1134+k*.00056,grit.uniform(.06,.249),grit.uniform(.04,.21),
                   '8c8070' if k%3 else 'd4c2a2','Debris',9,.423)
        _chippings(rng,w*.84,h*.68,w*.39,h*.47,13,ash)


def _grating(x, y, span, yaw=0):
    with s.frame(x,y,0,yaw):
        s.quad(0,0,.071,span+.09,.531,'443e36','Plate')
        for j in (-1,1):
            _streak((-span/2,.258*j),(span/2,.258*j),.062,'847768',.077,RUST)
        for k in range(int(span/.163)):
            u = -span/2+(k+.5)*.163
            s.quad(u,0,.081,.053,.407,'262626')
        s.quad(0,0,.083,span,.042,'897766',RUST)


def _warning_rail(x, y, yaw):
    """Bent, red-and-white construction barrier fallen face-up."""
    with s.frame(x,y,0,yaw):
        for j in (-1,1):
            b(j*1.652,0,.082,.074,1.676,.056,'806c52',RUST)
            b(j*1.652,-.801,.094,.642,.121,.081,'685546',RUST)
            b(j*1.652,.816,.087,.128,.133,.077,IRON,STEEL)
        b(0,.036,.146,4.21,.339,.064,'b9af95')
        b(0,-.342,.138,3.83,.066,.048,'937961',RUST)
        for k in range(9):
            u = -.463*4+k*.463
            s.poly([(u-.171,-.13,.181),(u+.045,-.13,.181),(u+.175,.203,.181),
                    (u-.041,.203,.181)],'a8432a' if k%4 else '79503f')
        for j in (-1,1):
            s.cyl(1.653*j,.037,.193,.039,.024,'797263',STEEL,5)


def _foundation(rng):
    """Trace the remaining footing and reinforcement of the burnt workshop."""
    with s.frame(-6.049,5.414,0,.057):
        for a in (-1,1):
            for i in range(5):
                if i == (2 if a<0 else 1) or (a < 0 and i == 4):
                    continue
                x = -3.946+i*1.963
                y = 5.919*a
                b(x,y,.107,rng.uniform(1.322,1.887),.299,.109,'b5a790','Stained',
                  yaw=rng.uniform(-.037,.033))
                for z in (0., .106):
                    _bar((x-.924,y+z,.167),(x+.947,y+z,.164),.021,'a57150',RUST)
            for i in range(6):
                if i == (0 if a>0 else 5):
                    continue
                y = -4.915+i*1.963
                x = 5.044*a
                b(x,y,.091,.252,1.742,.077,'b59c7e','Cast',yaw=rng.uniform(-.049,.051))
                _bar((x,y-.976,.134),(x,y+.947,.156),.022,'815a43',RUST)
                for j in (-1,1):
                    b(x,y+j*.524,.158,.29,.049,.042,IRON,STEEL)
    # Crushed, half-buried blockwork rather than intact walls across a route.
    for x,y,yaw in [(-10.94,4.52,.231),(-7.21,11.727,-.232),(3.78,5.11,.91),
                    (10.89,-2.55,.26),(11.72,7.31,-.892),(-12.201,-8.47,-.171)]:
        with s.frame(x,y,.105,yaw):
            for j in range(2):
                for k in range(6):
                    if rng.random()<.144:
                        continue
                    u = (k-2.5)*.549+rng.uniform(-.105,.106)
                    v = (j-.5)*.337+rng.uniform(-.126,.133)
                    a = rng.uniform(-.46,.58)
                    b(u,v,0,rng.uniform(.359,.58),.278,rng.uniform(.097,.155),
                      rng.choice(('ae8761','a19281','957c63','8c5943')),
                      rng.choice(('Debris','Fracture','Stained')),yaw=a)
    # Mark out the crane slew zone with a broken annular warning stencil.
    with s.frame(13.91,-9.,0,.24):
        for k in range(24):
            if k not in (3,8,9,17,19):
                angle = tau*k/24
                s.band(0,0,.0705,5.959,.457,'d79832','Stripe',4,angle,.193)
        s.band(0,0,.0725,6.204,.075,'c59f6e','Stripe',48)
        for x in (-1,1):
            for j in range(7):
                s.quad(x*2.487,(j-3)*.62,.071,.731,.276,'d49b41','Stripe',x*.47)
    # Broken site perimeter and faded white paint on the former safety aisle.
    for j in range(8):
        u = -17.86+j*5.042
        s.quad(u,-18.007,.058,4.48,.144,'dacda6','Stripe')
        if j not in (1,4,7):
            s.quad(u+.947,-19.165,.059,.194,2.27,'b99b61','Stripe',.387)
    for v in (-12.1,-7.8,-3.53,.81,5.36):
        s.quad(-18.79,v,.066,.189,3.696,'bca675','Stripe')
    _warning_rail(8.03,-1.09,-.624)
    _warning_rail(-15.425,3.775,.312)
    _warning_rail(13.121,10.464,-.127)
    # Temporary steel shuttering, folded and stacked on the north container.
    with s.frame(2.3,-15,0,.13):
        for j in (-1,1):
            b(1.491*j,0,2.844,.151,2.067,.147,'785e45')
        with s.frame(.053,0,2.912,.095):
            for j in range(12):
                u = -.911+j*.162
                w = 4.68-rng.uniform(0,.456)
                z = .071 if j%2 else 0.
                s.poly([(-w/2,u,z),(w/2,u,z),(w/2-.094,u+.16,.071-z),
                        (-w/2+.139,u+.16,.071-z)],'9c825e' if j<7 else '5d5750',
                       STEEL if j%3 else RUST)
            for k in (-1,1):
                b(k*1.091,0,.126,.132,1.966,.087,'9e6339',RUST)
            b(-.212,-.069,.201,2.746,.604,.062,'bd6a31',PAINT,yaw=.127)
            for k in range(5):
                b(-1.154+.481*k,.067-k*.061,.244,.221,.536,.017,'423833',PAINT,yaw=-.314)


def _arrows(x, y, yaw=0, gold=False):
    with s.frame(x,y,0,yaw):
        col = 'd5a049' if gold else 'cbc6a9'
        for j in (-1,1):
            _streak((0,-1.02),(j*.83,-.107),.246,col,.074+j*.001,'Stripe')
        s.quad(0,.627,.077,.371,1.639,col,'Stripe')


def _burn_scar(rng):
    # A blackened fan runs from the burning van to the failed site office.
    # Larger patches sit beneath fragments. The clear route remains at grade.
    for k,(x,y,rx,ry,shade) in enumerate([
            (-4,1,7.33,5.43,'827168'),(-8,5,5.9,5.09,'635652'),(2,5,5.7,5.,'665950'),
            (-3,2,5.56,4.44,'40393a'),(-2.33,-1.17,3.35,3.53,'2a2728'),
            (-7,4,3.49,2.81,'49423e'),(5.57,7.13,4.72,3.142,'514b47')]):
        _patch(rng,x,y,.054+k*.0014,rx,ry,shade,'AsphaltPatch' if k%2 else 'Rubble',29,.255)
    # Broken out slab foundations. Keep away from the west-side gear marker.
    for x,y,w,h,a in [(-13.4,-2.5,4.45,3.09,.11),(-9.45,3.2,5.1,3.46,-.075),
                      (-8.18,7.92,5.397,3.34,.14),(4.2,5.17,5.8,3.783,-.32),
                      (9.18,8.05,3.04,3.66,-.093),(-12.1,-9.3,4.6,2.7,.17)]:
        _screed(rng,x,y,w,h,a,True)
    for x,y,ax,ay in [(-8.7,-5.9,3.4,1.65),(-7,1.07,4.1,1.3),(-4.23,5.9,4.34,2),
                      (3.89,8.4,3.9,1.4),(6.133,.319,2.985,3.533),(6.6,-8.3,2.78,2.072),
                      (13.0,12.806,3.94,1.957),(-15.1,-12.13,3.922,1.002)]:
        _patch(rng,x,y,.067,ax,ay,'726659','Debris',17,.33)
        _chippings(rng,x,y,ax*1.16,ay*1.22,36,True)
    # Collapsed scaffold bays. Two stacked rails and diagonals lie flat.
    for x,y,yaw,length in ((-6.133,-1.09,-.747,4.95),(4.368,1.46,.266,5.78),
                            (5.44,10.417,-.23,5.982),(-6.33,11.139,.302,4.76)):
        with s.frame(x,y,0,yaw):
            for n in (-1,1):
                b(0,n*.603,.106,length,.111,.094,'754e38',RUST)
                _bar((-length*.46,n*.597,.153),(length*.46,-n*.597,.153),.032,'695343')
            for n in (-1,0,1):
                b(length*.461*n,0,.162,.11,1.323,.063,'aa7641' if n else IRON,STEEL)
            for j in range(3):
                b(-length*.359+j*.675,.607,.159,.213,.109,.023,'af803c',RUST)
    # Unrolled and scorched fire hose leads back to the van's front axle.
    _hose([(-13.25,-6.15),(-11.58,-5.7),(-10.6,-4.75),(-9.5,-4.41),(-8.885,-4.6),
           (-8.23,-5.35),(-7.94,-6.19),(-7.58,-6.79),(-6.85,-6.87),(-6.15,-6.41),
           (-6.06,-5.36),(-6.72,-4.23),(-6.44,-3.3),(-5.12,-2.37),(-3.58,-2.04)],
          'a5482d',.051,.112)
    for x,y,yaw in [(-17.51,-9.77,.593),(10.7,-5.72,-.568),(-3.5,9.583,.13),(13.16,11.21,.613)]:
        _staves(rng,x,y,yaw,True)
    for k in range(9):
        x = -17.2+k*3.69
        if k not in (2,6):
            s.quad(x,12.94,.07,rng.uniform(1.81,3.5),.178,'ba995a','Stripe')
    for h in (-1,1):
        for j in range(14):
            pt = (-1.865+h*.823+j*.384,-2.144-j*.694)
            _streak(pt,(pt[0]+.327,pt[1]-.644),.217,'302f2f',.068,'AsphaltPatch')
    # Charred frame rail and a few reflected hot fragments in front of the bonnet.
    for j in range(32):
        a = rng.uniform(0,pi)
        x = -2.4+cos(a)*rng.uniform(.49,1.62)
        y = -.77+sin(a)*rng.uniform(.73,2.35)
        s.quad(x,y,.087+rng.uniform(0,.009),rng.uniform(.046,.11),.027,
               'cc5a26' if j%5 else 'fa8b3a','Weak' if j%5==0 else PAINT,a)


def _loading_lane(rng):
    # Two weathered transfer stations connected by a delineated return lane.
    for t in (-1,1):
        x, y = 15*t,19
        _patch(rng,x,y,.056,4.093,3.912,'9da6a0','Stained',22,.089)
        s.band(x,y,.064,3.84,.197,'d6aa53','Stripe',32)
        s.band(x,y,.065,3.431,.062,'e3c46e','Stripe',32)
        for n in range(12):
            with s.frame(x,y,0,tau*n/12):
                s.quad(0,3.67,.067,.322,.317,'3e3832',PAINT,.231)
        for k in range(10):
            s.quad(7.64*t,2.51*k-10.52,.064,.171,1.863,'d2bd75','Stripe')
        _streak((7.164*t,-11.7),(7.164*t,23.54),.073,'ced2b6',.062,'Stripe')
        for y in (-10.8,2.65,8.56):
            s.quad(13.74*t,y,.062,8.24,.151,'c9a658','Stripe')
        for n in range(7):
            s.quad(10.02*t+n*t*1.083,11.05,.063,.38,3.65,'d99e3b','Stripe',.431*t)
        for i in range(2):
            s.band(14*t,-1.88,.059,6.611+i*1.45,.229,'4c4947','AsphaltPatch',23,
                   .328 if t<0 else 2.003,1.216)
    for t in (-1,1):
        for k in range(6):
            s.quad(2.516*t,4.71+1.321*k,.062,.173,.825,'c0b9a0','Stripe')
    for k in range(5):
        s.quad(-18.91+8.87*k,23.671,.061,7.14,.166,'d4af65','Stripe')
    s.text('FUEL',0,9.174,.069,3.966,1.84,'95896c',PAINT,ground=True)
    s.text('FUEL',0,9.174,.073,3.966,1.84,'ead9a2','Stripe',ground=True)
    _arrows(4.757,-6.)
    _arrows(-4.788,9.,pi)
    _arrows(5.575,19.7,pi,True)
    for x,y,ry in ((-9.44,17.51,3.7),(10.04,18.18,3.2),(14.69,-12.13,2.63)):
        _patch(rng,x,y,.069,1.71,ry,'363333','AsphaltPatch',19)
        _patch(rng,x+.08,y,.072,1.079,ry*.727,'222830','Glass',23,.301)
        for j in range(13):
            _patch(rng,x+rng.uniform(-1.8,1.8),y+rng.uniform(-ry,ry),.074+j*.00044,
                   rng.uniform(.1,.29),rng.uniform(.12,.32),'2e3131','Glass',7)
    _grating(-6.55,18.364,7.42,pi*.5)
    _grating(8.48,18.264,7.42,pi*.5)
    _grating(-10.74,-10.31,7.26)
    _hose([(13.024,17.408),(11.89,16.58),(10.79,16.437),(9.716,16.882),(9.147,17.723),
           (9.243,18.699),(9.671,19.32),(10.549,19.733),(11.06,20.31),(11.05,21.064),
           (10.492,21.674),(9.622,22.062),(7.164,22.13),(5.393,21.836)],'34363a',.063,.119)
    _hose([(-13.132,20.618),(-11.988,21.523),(-10.435,21.713),(-9.5,21.196),(-9.293,20.333),
           (-9.912,19.569),(-10.85,19.175),(-11.125,18.402),(-10.6,17.514),(-9.44,17.39),
           (-8.112,17.69),(-7.397,16.953),(-7.364,15.43),(-7.565,14.377)],'766244',.056,.114)
    for x,y in ((17,-13.36),(11.62,-3.4),(-11.21,-8.173),(9.526,11.21),(-14.218,22.68)):
        _chippings(rng,x,y,2.198,1.24,21)
    _staves(rng,-11.223,-5.923,.434)
    _staves(rng,13.227,-3.187,-.307)


def _cargo_lanes(rng, cold):
    # Eastern transfer depot and fish cannery share positions but not markings,
    # roof loads, pallet failures or the condition of the loading surface.
    for a in (-1,1):
        for j in range(3):
            y = 6.38*j+6.56
            with s.frame(a*11.66,y,0,a*.185):
                if cold and (j != 1 or a == -1):
                    _cooler()
                elif not cold and (j == 0 or j == 1 and a == 1):
                    _girders(rng)
                for k in (-1,1):
                    s.quad(0,k*1.782,.066,7.816,.127,'c9c5a3' if cold else 'c28c45','Stripe')
                s.quad(-3.826*a,0,.068,.186,3.62,'a0c7bc' if cold else 'dc9542','Stripe')
                for k in range(5):
                    s.quad((k-2)*1.28,2.592,.064,.279,1.047,
                           '7caaa9' if cold else 'd39a45','Stripe',.61)
        if cold:
            _grating(6.178*a,13.167,17.,pi*.5)
            _patch(rng,a*7.44,13.34,.06,2.23,7.812,'526062','Grime',23,.314)
            _patch(rng,a*5.04,18.,.065,1.17,3.7,'354547','Standing',17,.418)
            for j in range(12):
                _patch(rng,a*rng.uniform(3.9,6.17),rng.uniform(15.2,20.7),.067+j*.00098,
                       rng.uniform(.08,.31),rng.uniform(.1,.467),'373a3d','Standing',8,.28)
            _chippings(rng,a*7.981,16.042,1.49,.973,24)
        else:
            for j in range(7):
                s.quad(a*5.911,4.718+j*2.779,.059,.168,2.12,'c3beaa','Stripe')
            for offset in (-.68,.68):
                s.band(a*7.43,23.774,.061,4.62+offset,.173,'534e40','AsphaltPatch',18,
                       -1.43 if a==-1 else pi+.09,1.14)
    if not cold:
        s.text('LOAD',0,21.846,.069,5.513,1.51,'9c8960',PAINT,ground=True)
    s.text('COLD' if cold else 'LOAD',0,21.846,.073,5.513,1.51,
           'bfdfdf' if cold else 'e5c381','Stripe',ground=True)
    _arrows(-4.431,9.,0,not cold)
    _arrows(4.392,10.431,pi,not cold)
    for x,y in ((16.971,17.641),(-16.972,18.517),(-8.237,23.177),(7.461,3.012)):
        _chippings(rng,x,y,1.948,.904,15)
        _staves(rng,x,y,rng.uniform(-.82,.82))
    if cold:
        _hose([(-10.84,17.21),(-9.812,16.73),(-8.63,16.458),(-7.635,16.737),(-7.244,17.667),
               (-7.18,18.821),(-6.711,19.46),(-5.836,19.544),(-5.461,18.891),(-5.67,17.939)],
              '36575d',.042,.099)
    else:
        _screed(rng,1.23,7.217,4.27,1.899,.144)
        _grating(2.17,23.755,8.591)


def dress(index):
    """Append detail to Lot_04, _11, _17 or _22 without advancing the city RNG."""
    rng = Random(48197+index*107)
    if index in (11,17):
        _cargo_lanes(rng,index == 17)
    if index not in (4,22):
        return
    burned = index == 4
    _crane(burned)
    for t in (-1,1):
        _tank(rng,t,burned)
        with s.frame(-6+t*8.3,-15.,0,.13):
            if burned:
                if t<0:
                    _girders(rng,True)
            else:
                _tank_skid()
    # Leave the south-east container lid free around the existing lamppost.
    with s.frame(-14.3,15.,0,.13):
        if burned:
            _girders(rng,True)
        else:
            _girders(rng)
    if burned:
        _burn_scar(rng)
        _foundation(rng)
    else:
        _loading_lane(rng)

