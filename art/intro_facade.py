"""The tenement above the night shelter, seen during the opening dolly.

Use studio's east/south/up metres throughout. All pieces are editable static
Blender meshes. No animation, lights, camera, decals or characters are exported
from this file. The shelter and sliding shutter have their own collections.
"""
from math import sin, cos, tau, pi, hypot, atan2
from random import Random
from studio import Sculpture

STEEL, OXIDE, GLASS = 'Steel', 'Corrode', 'Glass'
IRON, TAR, EDGE = '4c4744', '211f20', '80746b'
FLOORS = (7.91, 10.82)
SASH = (-1.795, .095)
RNG = Random()
rf, pick = RNG.uniform, RNG.choice


def finish(s, name, at=(0, 0, 0)):
    return s.build('Prelude_Facade_' + name, at, coll='Tenements')


def hoop(s, x, z, y, radius, thick, high, ink=IRON, material=STEEL, n=24):
    """A rolled steel lip with a real, open centre."""
    profiles = [(radius, high), (radius-thick, high), (radius-thick, 0),
                (radius, 0), (radius, high)]
    s.loft([[(x+r*cos(tau*j/n), z+r*sin(tau*j/n), y+d) for j in range(n)]
            for r, d in profiles], ink, material, caps=False)


def pipe(s, points, r=.012, col=TAR, coat=STEEL, n=6):
    for a, b in zip(points, points[1:]):
        s.tube(a, b, r, col, coat, n)


def cable(s, a, b, droop=.15, radius=.008, outward=.022, pieces=12):
    pts = []
    for i in range(pieces+1):
        t = i/pieces
        x, z, y = (j*(1-t)+k*t for j, k in zip(a, b))
        bow = 4*t*(1-t)
        pts.append((x, z+bow*outward, y-bow*droop))
    pipe(s, pts, radius, '282327', STEEL, 5)


def bracket(s, x, z, y, r=.019, col=EDGE):
    s.tube((x, z-.009, y), (x, z+.01, y), r, col, STEEL, 6)


def masonry():
    # Walls are constructed around the four open windows. Filling these with
    # opaque glass would hide the fire shot when the camera tracks down.
    s = Sculpture()

    def wall(left, right, lo, hi, ink='ddd6d7', coat='Brick'):
        s.box((left+right)/2, -.1, (lo+hi)/2, right-left, .20, hi-lo, ink, coat)

    wall(-8, -2.15, 0, 2.96, 'b8b1b2')
    wall(2.55, 8, 0, 2.96, 'c9beba')
    wall(-8, 8, 2.96, 7.16)
    for y in FLOORS:
        left = -8
        for x in SASH:
            wall(left, x-.485, y-.75, y+.75)
            left = x+.485
        wall(left, 8, y-.75, y+.75)
        wall(-8, 8, y+.75, min(12.40, y+2.16))
    # Side returns, compressed brick and a cornice with projecting dentils.
    for side in (-1, 1):
        s.box(7.9*side, -3.1, 6.2, .2, 5.8, 12.4, '988678', 'Brick')
        s.box(5.15*side, .031, .225, 4.05, .08, .45, 'b0a89d', 'Stained')
        s.box(5.18*side, .055, .45, 4.16, .12, .07, 'a1968a', 'Cast')
        for x in (3.68, 6.42):
            s.box(x*side, .095, 6.04, .33, .19, 12.08, '968c85', 'Masonry')
            for h in (.64, 2.92, 6.26, 9.23, 11.94):
                s.box(x*side, .122, h, .396, .28, .20, 'a59b90', 'Cast')
    s.box(-3.5,-.0195,11.886,9,.201,.052,'a19287','Stained')
    s.box(5.565,-.0195,11.886,4.87,.201,.052,'a19287','Stained')
    for y, z, h, col, coat in [
                               (12.173, .207, .098, 'a99d93', 'Cast'),
                               (12.254, .252, .083, 'ccc0ac', 'Cast'),
                               (12.315, .228, .048, '6b5f5a', OXIDE),
                               (12.375, .291, .07, '796c68', STEEL)]:
        s.box(0, (z-.12)/2, y, 16.1, z+.12, h, col, coat)
    for j in range(-32, 33):
        if .95 < j*.245 < 3.17:
            continue  # flashing is cut around the upper sign
        s.box(j*.245, .091, 12.057, .118, .186, .146,
              pick(('e1dbce', 'd3c9bd', 'cfc1ac')), 'Stained', lean=-.19)
    # Brick soldiers beneath the course, small corbel shadows readable from street.
    for i in range(-42, 43):
        if .99 < i*.091 < 3.125:
            continue
        s.box(i*.091, .008, 11.801, .082, .025, .117,
              pick(('9b6e59', 'a26b56', '886052', 'a97563')), 'Steel')
    s.box(0, -2.6, 12.198, 15.9, 4.77, .37, '776c67', 'Worn')
    finish(s, 'BearingWalls')


def air_handler(s, x, y):
    # A salvaged window unit, bent side mounts and an unplugged drain.
    top = y+.196
    s.box(x, .030, y, .745, .458, .407, 'bfbcac', 'Stained')
    s.box(x, .260, y, .692, .026, .331, '15181b', STEEL)
    for i in range(21):
        s.box(x-.064, .284, y+(i-10)*.0142, .527, .025, .006,
              pick(('8a8882', '676764', '928c80')), STEEL, lean=.32)
    for dx in (-.254, -.135, -.017, .097):
        s.box(x+dx, .295, y, .009, .020, .31, '857e73', STEEL)
    s.box(x+.265, .28, y, .092, .04, .319, 'a7a18f', STEEL)
    for dy in (.077, -.044):
        s.tube((x+.263, .30, y+dy), (x+.263, .322, y+dy), .025, IRON, STEEL, 10)
    for dx in (-.28, .28):
        s.box(x+dx, .084, top-.422, .037, .409, .03, EDGE, OXIDE)
        s.tube((x+dx, .24, top-.44), (x+dx, .034, top-.58), .018, EDGE, OXIDE)
    pipe(s, [(x-.336, .166, y-.181), (x-.359, .189, y-.329),
             (x-.462, .125, y-.42), (x-.575, .036, y-.431),
             (x-.585, .025, y-.678)], .015, '847b65')


def sash(number, x, height):
    s = Sculpture()
    b = s.box
    burning = number == 0
    # Mortise detail, two moving sashes, old limestone drip cap.
    for direction in (-1, 1):
        b(direction*.45, -.057, 0, .082, .205, 1.5, '504135', STEEL)
        b(direction*.477, .027, 0, .04, .074, 1.5, '382d29', STEEL)
        b(direction*.42, .036, 0, .039, .026, 1.5, '69554a', STEEL)
        b(0, -.043, direction*.718, .882, .141, .064, '39332f', STEEL)
        for h in (-.629, .036, .602):
            bracket(s, direction*.464, .061, h, .011)
    b(0, .034, .842, 1.139, .209, .205, 'e4dbc7', 'Stained')
    b(0, .011, .705, 1.014, .173, .062, '938878', 'Cast')
    b(0, .092, -.788, 1.137, .268, .107, 'b6aa9c', 'Stained')
    b(0, .057, -.851, 1.047, .202, .025, '88857c', 'Cast')
    b(0, .019, -.011, .858, .105, .076, '413732', STEEL)
    b(0, .075, .009, .831, .019, .017, '736451', STEEL)
    b(0, -.193, .719, 1.04, .073, .066, IRON, STEEL)
    # Recessed room, with a few shapes to catch the moving firelight.
    b(0, -1.76, -.01, 1.87, .15, 2.23, '8e8171', 'Stained')
    b(0, -.94, -.865, 1.78, 1.52, .12, '5b4640', 'Worn')
    for side in (-1, 1):
        b(side*.831, -1.014, .01, .09, 1.65, 2.13, '796356', 'Cast')
    b(0, -.91, .96, 1.68, 1.41, .07, '7f786a', 'Cast')
    for h in (-.55, -.11, .36):
        b(.22, -1.415, h, 1.08, .35, .036, '4f392d', STEEL)
        for k in range(8):
            bw, bh = rf(.07,.113), rf(.124,.397)
            b(-.205+.127*k, -1.407, h+.019+bh/2, bw, .207, bh,
              pick(('80624c','6e7072','61564f','754e44')), 'Fabric', roll=rf(-.1,.1))
    # Each brass slat is real geometry; cords cross the gaps.
    curtain = ('674c43', '77736b', 'afab93', '74746c')[number]
    slats = (8, 18, 16, 19)[number]
    for j in range(slats):
        y = .642-j*.033
        tilt = .345+.022*j
        b(0, -.081, y, .819, .044, .022, curtain, STEEL,
          lean=tilt, roll=rf(-.038,.044) if burning and j >= slats-3 else 0.)
    for dx in (-.293, -.006, .277):
        b(dx, -.051, .660-slats*.0167, .009, .01, slats*.034, '928873')
    pipe(s, [(.347, -.055, .613), (.353, -.019, -.05),
             (.362, -.013, -.199)], .004, '927f6c', STEEL, 4)
    s.cyl(.362, -.013, -.215, .01, .04, '5e4b34', STEEL, 6)
    # Glass teeth remain in the sash instead of an opaque pane hiding the flames.
    if burning:
        for j in range(8):
            a = -.409+j*.102
            base = -.683 if j % 2 else -.045
            sign = 1 if j % 2 else -1
            s.poly([(a, -.016, base), (a+.049, -.004, base+sign*rf(.03,.164)),
                    (a+.143, -.020, base)], '504d4a', GLASS)
        for sign in (-1, 1):
            for j in range(5):
                q = -.059-j*.123
                s.poly([(sign*.406, -.022, q), (sign*rf(.293,.399), -.034, q-.092),
                        (sign*.41, -.025, q-.138)], '3e4244', GLASS)
        for i in range(6):
            s.box(-.182+.064*i, -.548, -.63, .048, .378, .42,
                  pick(('55342a','654234','392a21')), OXIDE, roll=rf(-.84,.26))
    else:
        b(0, -.038, -.364, .817, .018, .639, '172227', GLASS)
        if number == 2:
            air_handler(s, -.021, -.485)
        elif number == 1:
            for y, slope in ((-.216, -.19), (-.547, .115)):
                b(0, .125, y, .972, .048, .135, '765c42', 'Fabric', roll=slope)
                for sign in (-1, 1):
                    bracket(s, sign*.442, .151, y-sign*.442*sin(slope), .012, TAR)
        else:
            b(0, -.163, -.24, .802, .018, .741, '584a45', 'Fabric')
    finish(s, ('FireRoom','Boarded','Cooling','Blinds')[number], (x, 0, height))


def faded_wash(s):
    """Fragments of lime wash and a branching fracture behind the painted warning."""
    rand = Random(49562)
    u = rand.uniform
    for j in range(640):
        x, h = u(-2.628,.962), u(8.901,10.162)
        if h > 9.924 and not -1.25 < x < -.487:
            continue
        if h < 9.292 and x < -.776:
            continue
        radius = .1 + .83*sin((h-8.90)*2.44)
        if u(0,1)>radius:
            continue
        z = u(.00297,.00453)
        w, r = u(.011,.147), u(.012,.058)
        ink = rand.choice(('c3c1b2','d9d3c8','b8b7af','ded9d2','b8b4aa'))
        col = rand.choice(('Brick','Brick','Brick','Brick','Worn','Brick'))
        s.poly([(x-w,z,h), (x-w*.62,z,h+r), (x+w*.72,z,h+r*.863),
                (x+w,z,h-r*.38), (x-w*.417,z,h-r)], ink, col)
    def fracture(x,h,n,slope):
        for i in range(n):
            dx,dh = u(-.08,.078)+slope,u(.036,.101)
            w = .002+i*.000124
            s.poly([(x-w,.0047,h), (x+w,.0047,h), (x+dx+w,.0047,h+dh),
                    (x+dx-w,.0047,h+dh)],'39221c','Brick')
            if i%7 == 5 and n > 8:
                fracture(x,h,5,u(-.13,-.056))
            x,h = x+dx,h+dh
    fracture(-2.78,8.873,23,.004)
    fracture(.731,7.86,26,.001)
    fracture(-.646,6.257,19,-.008)


def tag():
    """Hand-painted evacuation message, following the brick's own UV and relief."""
    s = Sculpture()
    # A few dark water tracks from the windows and weather-stripped mortar.
    for x in SASH:
        for h in FLOORS:
            for i in range(21):
                a, w = x+rf(-.52,.53), rf(.012,.082)
                top = h-.826
                toe = top-rf(.047,.627)
                z = .00115+i*.000078
                s.poly([(a, z, top), (a+w, z, top),
                        (a+w*.46, z, toe+.052), (a+.007, z, toe)],
                       pick(('ac9b99','c1b5aa','998c87')), 'Brick')
    faded_wash(s)
    # A slanted brush alphabet. Discrete paint loss and runoff sell the age
    # when the camera passes the wall up close.
    alphabet = {
        'A': ('004980','1363'),
        'N': ('00099099',), 'O': ('120170818769291712',),
        'F': ('000989', '0575'), 'E': ('80000989', '0575'),
        'R': ('00095988866505', '4590'), 'Y': ('094589', '4540'),
        'T': ('0989', '4940'), 'D': ('00095998725000',),
        'W': ('0920457099',),
    }

    def daub(ax, ay, bx, by, weight):
        length = max(hypot(bx-ax, by-ay), .001)
        nx, ny = (ay-by)/length, (bx-ax)/length
        for i in range(6):
            u, v = (i-.18)/6, (i+1.16)/6
            x, y = ax+(bx-ax)*u, ay+(by-ay)*u
            w, h = ax+(bx-ax)*v, ay+(by-ay)*v
            r, rr = weight*rf(.67,1.15), weight*rf(.72,1.25)
            z = rf(.005,.007)
            s.poly([(x+nx*r,z,y+ny*r), (w+nx*rr,z,h+ny*rr),
                    (w-nx*rr,z,h-ny*rr), (x-nx*r,z,y-ny*r)],
                   pick(('c42524','da2922','d62a20')), 'Brick')
            if rf(0,1)<.145:
                s.poly([(x-.005,z+.0003,y), (x+.007,z+.0003,y),
                        (x-.012,z+.0003,y-rf(.03,.14))], 'a51a1b', 'Brick')
            if rf(0,1)<.58:
                d = pick((-1,1))*rf(1.1,1.54)
                q, t = x+nx*r*d, y+ny*r*d
                s.poly([(q,z,t), (q+.009,z,t), (q+.013,z,t+.016)], 'ba2525', 'Brick')

    def hand(text, x, base, height, spacing):
        for i, letter in enumerate(text):
            offset = rf(-.025,.016)+i*.014
            for row in alphabet.get(letter, ()):
                pts = []
                for k in range(0, len(row), 2):
                    u, v = int(row[k])/9, int(row[k+1])/9
                    pts.append((x+(i+u*.85)*spacing+v*.072+rf(-.017,.017),
                                base+offset+v*height+rf(-.009,.009)))
                for a, b in zip(pts, pts[1:]):
                    daub(*a, *b, .023)
    hand('NO', -1.07, 9.946, .294, .248)
    hand('FERRY AFTER', -2.038, 9.471, .282, .237)
    hand('DAWN', -.206, 9.056, .288, .243)
    finish(s, 'LastFerry')


def escape(side):
    s = Sculpture()
    b, t = s.box, s.tube
    # The cheek of each balcony lies just inside the wide camera framing.
    inner = 3.255 if side == 1 else -2.86
    centre = inner+1.81*side
    for k, h in enumerate((3.16, 6.26, 9.17, 12.27)):
        for z in (.075, 1.132):
            b(centre, z, h, 3.68, .068, .147, '78645b', OXIDE)
            b(centre, z, h+.064, 3.68, .096, .022, EDGE, STEEL)
        for j in range(17):
            x = inner+side*j*.226
            b(x, .601, h+.017, .035, 1.109, .078, IRON, OXIDE)
            b(x, 1.138, h+.567, .023, .025, .986, IRON, STEEL)
        b(centre, 1.138, h+.993, 3.74, .053, .049, '816356', OXIDE)
        b(centre, 1.138, h+.259, 3.74, .026, .027, '65463c', STEEL)
        for j in (0, 1, 2):
            x = inner+j*1.82*side
            b(x, .599, h+.046, .045, 1.115, .113, IRON, STEEL)
            b(x, 1.138, h+.538, .053, .053, 1.034, '6b4439', OXIDE)
            b(x, .236, h-.52, .115, .066, 1.065, '684639', OXIDE)
            t((x,.248,h-.981), (x,1.119,h-.033), .032, '846453', OXIDE, 6)
            for a in (.848, .197):
                bracket(s, x, .272, h-a, .03)
        for j in range(8):
            z = .069+.131*j
            b(inner, z, h+.502, .024, .02, .889, IRON, STEEL)
        b(inner, .586, h+1., .049, 1.127, .051, EDGE, OXIDE)
        b(inner, .586, h+.232, .032, 1.127, .027, IRON, STEEL)
        # Alternating metal flights with treads, inclined rails, bracing.
        lo = (0., 3.16, 6.26, 9.17)[k]
        dx = 3.1*side*(-1 if k%2 else 1)
        origin = centre-dx*.5
        for j in range(15):
            q = (j+.5)/15
            x, y = origin+dx*q, lo+(h-lo)*q
            b(x,.641,y,.249,.817,.049,'866b5e','Plate')
            if j%2 == 0:
                b(x,1.048,y+.446,.026,.024,.981,IRON,STEEL)
        for z in (.231, 1.044):
            for rise in (-.028, .908):
                t((origin,z,lo+rise), (origin+dx,z,h+rise), .038 if rise < 0 else .023,
                  '79584e', OXIDE, 6)
    # Utility ladder and hand returns onto the roof.
    for dx in (.041,.467):
        x = inner+side*dx
        pipe(s, [(x,1.219,8.93), (x,1.211,13.31), (x,1.141,13.42),
                 (x,.877,13.42), (x,.79,13.32), (x,.79,12.33)], .025, '70564b', OXIDE)
    for j in range(12):
        y = 9.258+j*.26
        t((inner+.041*side,1.211,y), (inner+.467*side,1.211,y), .019,
          '725b4d', OXIDE, 6)
    finish(s, 'EastEscape' if side == 1 else 'WestEscape')


def rooftop():
    s = Sculpture()
    b, t = s.box, s.tube
    for x in (-2.54, -.84, 1.18, 2.93):
        for z in (-1.26, -.116):
            b(x,z,12.48,.26,.266,.166,'85786b','Cast')
        b(x,-.125,13.953,.082,.090,2.94,IRON,STEEL)
        t((x,-1.266,12.546), (x,-.271,14.944), .039, '534441', OXIDE, 6)
        t((x,-1.266,12.546), (x,-.271,12.548), .041, IRON, STEEL, 6)
    for h in (12.614, 13.91, 15.343):
        b(.2,-.086,h,5.88,.115,.063,IRON,OXIDE)
    # Riveted rooftop reservoir, aerials and a distant service trunk.
    cx, cz = 4.80, -1.94
    for dx in (-.89, .89):
        for dz in (-.89, .89):
            b(cx+dx,cz+dz,12.958,.11,.10,1.249,IRON,STEEL)
            t((cx+dx,cz+dz,12.48),(cx-dx,cz+dz,13.51),.034,IRON,OXIDE,6)
    s.cyl(cx,cz,14.96,1.4,2.863,'8c7461',OXIDE,36)
    s.cyl(cx,cz,16.708,1.48,.64,'3b4040',STEEL,36,.08)
    for j in range(7):
        s.cyl(cx,cz,13.61+j*.447,1.42,.05,'4a3930',STEEL,36)
    for j in range(36):
        a = tau*j/36
        b(cx+1.391*cos(a),cz+1.391*sin(a),14.96,.033,.039,2.847,
          '574a3c',STEEL,yaw=-a)
    for x,z,h in ((-3.85,-.92,4.52),(-5.42,-1.8,2.89)):
        b(x,z,12.641,.266,.241,.567,'65594e','Cast')
        s.cyl(x,z,12.46+h/2,.051,h,'635b50',OXIDE,8,.029)
        for j in range(7):
            b(x,z+.031,12.22+h-j*.15,1.07-j*.092,.018,.026,IRON,STEEL)
    for i in range(3):
        cable(s,(-3.82,-.85,13.5+i*.28),(-6.1,-1.61,16.3+i*.215),.24)
    finish(s, 'WaterTower')


def services():
    s = Sculpture()
    b, t = s.box, s.tube
    # Hand-bent delivery conduits beside the windows.
    for dx in (.0, .072):
        x = -1.1+dx
        cable(s, (x,.038,12.27), (x+.108,.072,11.36), .048, .009)
        cable(s, (x+.108,.072,11.36), (x-.081,.037,9.05), .153, .008, .064)
        cable(s, (x-.081,.037,9.05), (x+.081,.026,6.307), .112, .009)
    for x,y in ((-1.,11.36), (-1.155,9.05), (-1.032,6.322)):
        b(x,.051,y,.145,.11,.037,IRON,STEEL)
    for x,z,side in ((-2.688,.108,-1), (3.227,.118,1)):
        s.cyl(x,z,6.21,.073,12.388,'83776c',OXIDE,12)
        s.cyl(x+.105*side,z+.044,6.17,.023,12.3,'988b7e',STEEL,8)
        for j in range(8):
            h = .46+j*1.64
            s.cyl(x,z,h,.087,.136,'6f5c50',OXIDE,12)
            s.cyl(x,z,h+.069,.089,.016,EDGE,STEEL,12)
            b(x,z-.035,h,.294,.09,.062,'564f48',STEEL)
            for d in (-.123, .123):
                bracket(s,x+d,z+.019,h,.015)
        # Spliced, unevenly sagging coax.
        a = x+.19*side
        for j in range(3):
            cable(s,(a,.184,3.02+j*.032),(a+.33*side,.086,9.12-j*.13),
                  .512,.008+j*.0015,.211+j*.18,17)
            cable(s,(a+.33*side,.086,9.12-j*.13),(a,.142,12.51-j*.143),
                  .19,.008+j*.0015,.149+j*.08)
        for h in (.632, 3.627, 6.6, 10.021):
            b(a,.14,h,.226,.22,.329,'7a7262',OXIDE)
            b(a,.253,h,.13,.018,.192,'463933',STEEL)
            for j in range(5):
                b(a,.269,h+j*.032-.064,.113,.018,.013,'776455',STEEL,lean=-.4)
    # Old bent satellite receiver in the alley.
    x, z, y = 3.379, .486, 4.307
    pipe(s, [(x,.017,y-.48),(x,.37,y-.48),(x,.407,y-.033)],.041,IRON)
    rings = []
    for radius in (.01,.156,.32,.451,.445):
        f = radius if radius < .451 else .466
        rings.append([(x+radius*cos(a),z+f*f*.43+.133*cos(a),y+radius*sin(a))
                      for a in (tau*k/26 for k in range(26))])
    s.loft(rings,'978f85','Stained')
    pipe(s,[(x,.553,y-.36),(x,.858,y-.246),(x,.866,y-.106)],.018,EDGE)
    t((x,.832,y-.096),(x,.898,y-.130),.056,'545148',STEEL,9)
    cable(s,(x,.899,y-.146),(3.262,.137,3.87),.081,.013)
    finish(s, 'Lines')


def jamb():
    s = Sculpture()
    b, t = s.box, s.tube
    # Door returns, rubber stop, powder-coated rails and worn handgrips.
    for side, x in ((-1,-2.15),(1,2.55)):
        b(x+.159*side,.039,1.516,.317,.157,3.032,'b0a194','Stained')
        b(x+.059*side,.119,1.474,.118,.142,2.948,'665949',OXIDE)
        b(x+.026*side,.198,1.459,.042,.039,2.918,EDGE,STEEL)
        b(x+.141*side,.132,1.483,.043,.059,2.966,TAR,STEEL)
        b(x+.276*side,.141,1.474,.038,.032,2.948,EDGE,STEEL)
        for j in range(10):
            bracket(s,x+.076*side,.193,.186+j*.29,.016)
        b(x+.19*side,.166,2.565,.171,.085,.163,IRON,STEEL)
        b(x+.19*side,.214,2.565,.127,.023,.122,'18191b',STEEL)
        t((x+.19*side,.226,2.57),(x+.19*side,.244,2.57),.011,'6b1512','Weak',8)
        h = x+.167*side
        pipe(s,[(h,.161,.136),(h,.311,.177),(h,.353,.211),
                (h,.356,1.434),(h,.336,1.492),(h,.153,1.59)],
             .038,'bd8c32',STEEL,9)
        for j in range(28):
            a, k = rf(0,tau), rf(.21,1.408)
            b(h+.036*cos(a),.356+.036*sin(a),k,rf(.01,.026),.008,rf(.009,.052),
              pick(('716250','322e2b','867157')),STEEL,yaw=pi*.5-a,roll=rf(-.22,.20))
        for y in (.137,1.584):
            b(h,.155,y,.128,.035,.133,'74563c',OXIDE)
        b(x+.168*side,.146,.123,.316,.194,.246,'56463d',OXIDE)
        b(x+.168*side,.159,.248,.316,.183,.022,EDGE,STEEL)
    for y, z, dep, h, ink, coat in ((3.053,.123,.356,.186,'67584d',OXIDE),
                                      (3.071,.299,.025,.111,'372e30',STEEL),
                                      (2.981,.316,.036,.036,'806858',OXIDE),
                                      (3.174,.231,.472,.046,'433e37',STEEL),
                                      (3.205,.422,.048,.058,'80736a',STEEL)):
        b(.20,z,y,5.337,dep,h,ink,coat)
    # Concentric razor coils just under the shop sign.
    pts = []
    for j in range(457):
        a = tau*j/12
        pts.append((-2.27+4.94*j/456,.263+.098*cos(a),3.290+.092*sin(a)))
    for j in range(len(pts)-1):
        a,bp = pts[j], pts[j+1]
        t(a,bp,.006,EDGE,STEEL,4)
        if j%7 == 2:
            x,z,y = a
            t((x-.027,z-.024,y+.029),(x+.025,z+.014,y-.027),.008,EDGE,STEEL,4,.001)
    for dx in (-2.44,-1.225,0,1.28,2.445):
        b(.2+dx,.234,3.299,.022,.032,.202,IRON,STEEL)
    for j in range(3):
        cable(s,(-2.39,.358+j*.013,3.254+j*.043),
              (2.793,.361+j*.013,3.269+j*.043),.021,.006)
    finish(s, 'RollerRails')


def burn_basket():
    # Open diamond mesh: the fire remains visible through the actual cage
    # rather than a single perforation texture on a dark cylinder.
    s = Sculpture()
    b = s.box
    s.cyl(0,0,.169,.305,.311,'5e483c',OXIDE,24,.33)
    for y,r in ((.038,.325),(.252,.338),(.306,.345),(.717,.357),(.757,.352)):
        hoop(s,0,0,y,r,.018,.028,'67483e',OXIDE)
    for n in range(10):
        a = tau*n/10
        b(.337*cos(a), .337*sin(a), .516,.029,.034,.492,'4e3f36',STEEL,yaw=-a)
        for h in (.315,.724):
            r = .352
            s.tube((r*cos(a),r*sin(a),h),((r+.008)*cos(a),(r+.008)*sin(a),h),
                   .01,EDGE,STEEL,6)
    # Spiral strips with alternating setbacks at each crossover.
    for direction in (-1,1):
        for j in range(37):
            rings = []
            for k in range(18):
                a = tau*(j+.49*k*direction)/37
                r = .324+.004*(k%2==int(direction>0))+.00072*k
                w = .0164
                y = .31+k*.026
                rings.append([(r*cos(a-w),r*sin(a-w),y), (r*cos(a+w),r*sin(a+w),y)])
            vs = [v for ring in rings for v in ring]
            s.add(vs,[(i,i+1,i+3,i+2) for i in range(0,len(vs)-2,2)],
                  pick(('69564a','554838','6f5947')), STEEL)
    for k in range(17):
        a = rf(0,tau)
        x,z = rf(-.13,.13),rf(-.132,.132)
        b(x,z,rf(.313,.389),rf(.106,.249),rf(.048,.12),rf(.033,.087),
          pick(('2c2624','65534a','503422')), OXIDE,yaw=a,roll=rf(-.25,.31))
    for k in range(39):
        a = rf(0,tau)
        r = rf(.018,.282)
        b(r*cos(a),r*sin(a),rf(.374,.423),rf(.015,.059),rf(.012,.038),.021,
          pick(('fa5a19','993115','4a160e')), 'Weak',yaw=a,roll=rf(-.25,.31))
    finish(s, 'Brazier', (-3.05,.58,0))


def sack(s, x, z, r, color):
    angle = rf(0,tau)
    rings = []
    n = 26
    variation = [rf(.89,1.097) for _ in range(n)]
    for y,rad,slip in ((.007,.691,.0),(.19,.941,0),(.37,1,.01),(.633,1,.04),(.951,.928,.073),
                      (1.28,.827,.13),(1.508,.61,.214),(1.633,.38,.249),(1.85,.109,.31),
                      (2.032,.268,.29)):
        ring = []
        for i in range(n):
            a = angle+i*tau/n
            d = (rad*variation[i])*rf(.93,1.05)
            ring.append((x+r*(d*cos(a)+slip), z+r*(.91*d*sin(a)-slip*.38),
                         r*(y+rf(-.019,.026))))
        rings.append(ring)
    s.loft(rings,color,STEEL)
    s.cyl(x+r*.303,z-r*.11,r*1.853,r*.165,.019,'807771',STEEL,8)


def rubbish():
    s = Sculpture()
    b = s.box
    # Discarded barrel with loose lid leaning against the curb.
    with s.frame(2.721,.69):
        s.cyl(0,0,.38,.246,.752,'5b5750',STEEL,20,.305)
        hoop(s,0,0,.754,.327,.033,.031,'8d8881',OXIDE)
        hoop(s,0,0,.067,.277,.025,.034,'675f50',OXIDE)
        for k in range(20):
            a = tau*k/20
            b(.284*cos(a),.284*sin(a),.402,.022,.041,.627,'7b7364',STEEL,
              yaw=-a,roll=.071)
        s.cyl(0,0,.763,.291,.003,'222120','Paint',20)
        for a in (.45,-.44):
            b(a*.68,0,.56,.049,.147,.036,IRON,OXIDE)
        s.tube((-.048,0,.799),(-.061,0,.827),.328,'6a6257',OXIDE,24,.331)
        s.tube((-.061,0,.827),(-.071,0,.85),.296,'69645c',STEEL,24,.231)
        b(-.12,.0,.882,.132,.028,.042,'6a665b',STEEL,roll=-.405)
    for x,z,r,c in [(-2.543,.828,.241,'212844'), (-2.553,.346,.307,'242220'),
                    (-2.218,.789,.175,'262525'), (3.247,.412,.361,'282825'),
                    (3.026,1.069,.275,'212123'), (3.336,1.526,.255,'43372b')]:
        sack(s,x,z,r,c)
    for x,z,y,w,d,h,yaw in [(3.244,1.114,.172,.598,.44,.343,-.364),
                             (3.161,1.206,.447,.390,.363,.206,.066),
                             (2.868,1.731,.099,.41,.24,.196,.39)]:
        with s.frame(x,z,y,yaw):
            b(0,0,0,w,d,h,'8f6749','Fabric')
            b(0,0,0,.064,d+.003,h+.004,'ae9374','Fabric')
            b(.092,d*.502,.004,.096,.007,.079,'ccb994')
            for i in range(6):
                b(.058+i*.01,d*.531,.009,.006,.003,.03,'341f15')
    finish(s, 'Refuse')


def litter():
    s = Sculpture()
    # Scatter in uneven windrows while keeping a corridor for the central
    # reflection, the door track and the walking animation.
    for j in range(166):
        center = pick(((-2.15,.628),(2.384,.158),(-1.378,.14),
                       (2.396,1.804),(1.573,.347),(-2.53,1.887)))
        x,z = center[0]+rf(-.719,.722), max(.082,center[1]+rf(-.448,.542))
        with s.frame(x,z,rf(.008,.015),rf(0,tau)):
            if j%7 == 0:
                color = pick(('ada69a','cdc6b6','925045','807971','959297'))
                u,v = rf(.054,.122), rf(.039,.092)
                flap = rf(.009,.063)
                s.poly([(-u,-v,.001),(u,-v,.001),(u,v,flap),(-u*.57,v,flap)],color,'Fabric')
                s.poly([(-u,-v,.001),(-u*.57,v,flap),(-u,v*.81,.024)],color,'Fabric')
                if j%2 == 0:
                    for k in range(5):
                        yy = .004+k*v*.105
                        s.quad(.0,yy,flap*(yy/v+1)*.5+.003,u*rf(.6,1.24),.005,'372e2c')
            elif j%8 == 0:
                s.box(.0,.0,.016,rf(.036,.121),rf(.05,.108),rf(.026,.046),
                      pick(('937768','857066','a39991')), 'Debris', roll=rf(-.21,.203))
            else:
                size = rf(.018,.083)
                s.poly([(-size*.62,-size,0),(size,-size*.728,.008),
                        (rf(-.062,.04),size,rf(.002,.019))],
                       pick(('859193','68787c','868679','78898c')),GLASS)
    for j,(x,z) in enumerate(((-1.786,.543), (-2.19,1.19), (2.218,.827),
                              (2.356,.211), (2.005,1.616), (-2.83,1.48))):
        with s.frame(x,z,.008,rf(0,tau)):
            ink = pick(('43544d','354237','754734'))
            if j%3 == 0:
                s.hull([(0,0,y,r,r) for y,r in ((0,.038),(.174,.038),(.211,.018),
                         (.276,.015),(.28,.02),(.296,.02))],ink,GLASS,8)
                s.cyl(0,0,.088,.039,.082,'c0a982','Fabric',8)
            else:
                s.tube((-.083,0,.039),(.104,0,.039),.038,ink,GLASS,8)
                s.tube((-.027,0,.039),(.064,0,.039),.039,'9b896c','Fabric',8)
                s.tube((.104,0,.039),(.144,0,.042),.038,ink,GLASS,8,.016)
                s.tube((.144,0,.042),(.213,0,.042),.016,ink,GLASS,8)
                s.tube((.193,0,.042),(.214,0,.042),.019,EDGE,STEEL,8)
    # Dead weeds in the cracks by the threshold.
    for x,z in ((-1.458,.159),(2.083,.105),(-2.87,.369),(2.638,1.383),(1.646,.259)):
        for i in range(20):
            h, a, r = rf(.063,.241), rf(0,tau), rf(.044,.139)
            with s.frame(x+rf(-.065,.065),z+rf(-.032,.032),.007,a):
                s.poly([(-.008,.0,.0),(.006,.0,.0),(.018,r*.265,h*.714),
                        (.0,r,h),(.003,r*.228,h*.596)],pick(('4e4a2c','4e4f33','6c6242')), 'Fabric')
    finish(s, 'Windrows')


def build():
    """Static, editable environment. Call once in a fresh studio scene."""
    RNG.seed(423761)
    masonry()
    for n, h in enumerate(FLOORS):
        for k, x in enumerate(SASH):
            sash(n*2+k, x, h)
    tag()
    for side in (-1,1):
        escape(side)
    rooftop()
    services()
    jamb()
    burn_basket()
    rubbish()
    litter()
