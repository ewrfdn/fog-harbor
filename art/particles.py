"""Editable in-flight props for Fog Harbour.

Call particles.build() from cast.py before save('Cast'). Every object is a
single surface at unit scale. Its local AABB is centred at zero for rotation
by MultiMesh or a browser instance matrix. Locations only arrange the tray
in the Blender file. The long axis of cases and embers is X, paper lies flat.
"""
from math import sin, cos, tau
from random import Random
from studio import Sculpture, paint

TRAY = "Cartridges and windblown litter"


def _object(mesh, name, slot):
    # Studio stores its working vertices in Blender axes (x,-south,up).
    center = [(min(a)+max(a))*.5 for a in zip(*mesh.verts)]
    mesh.verts[:] = [tuple(v[i]-center[i] for i in range(3)) for v in mesh.verts]
    if len(set(mesh.coats)) != 1:
        raise ValueError(f"{name} must have exactly one material")
    obj = mesh.build(name, (slot, 5., .082), coll=TRAY)
    if obj.name != name or obj.parent is not None:
        raise ValueError(f"Duplicate or nested particle {name}")
    return obj


def _solid(rows, sides, material, flare=0.):
    """A turned surface about +X. Last two returns can form a recessed mouth."""
    result = Sculpture()
    vertices, faces, colors = [], [], []
    for i,(x,r,color) in enumerate(rows):
        for j in range(sides):
            a = tau*j/sides
            f = flare if i in (len(rows)-2, len(rows)-3) and j % 2 else 0.
            vertices.append((x-f, r*cos(a), r*sin(a)))
            if not i:
                continue
            u = (i-1)*sides+j
            v = (i-1)*sides+(j+1)%sides
            faces.append((u,v,v+sides,u+sides))
            colors.append(color)
    n = len(vertices)
    faces.extend([tuple(reversed(range(sides))),tuple(range(n-sides,n))])
    colors.extend([rows[0][2],rows[-1][2]])
    result.add(vertices,faces,colors[0],material)
    result.inks[:] = [paint(c) for c in colors]
    return result


def _case():
    # A dark primer, rolled extraction rim and broad, warm brass glint.
    return _solid([
        (-.0460,.0040,"70462a"),(-.0475,.0060,"bf8d4d"),
        (-.0475,.0155,"d9a650"),(-.0458,.0170,"ffe089"),
        (-.0410,.0170,"da9c42"),(-.0400,.0137,"835029"),
        (-.0370,.0137,"71472a"),(-.0350,.0158,"fac86e"),
        ( .0230,.0152,"dd9c3d"),( .0320,.0114,"f3c574"),
        ( .0475,.0114,"ad7132"),( .0475,.0097,"ffe3a1"),
        ( .0300,.0094,"482e23")
    ],10,"Gold")


def _shotshell():
    # An open scalloped paper crimp, red lacquer, black registration mark
    # and a brass heel. Colour changes never split off another draw call.
    return _solid([
        (-.0585,.006,"6d4724"),(-.0600,.008,"b37e43"),
        (-.0600,.023,"e9b74b"),(-.0575,.025,"ffe191"),
        (-.0525,.025,"d79435"),(-.0505,.022,"684421"),
        (-.0320,.022,"ecad47"),(-.0295,.021,"ffd27a"),
        (-.0260,.021,"7c2321"),( .0040,.021,"c63323"),
        ( .0080,.021,"562022"),( .0110,.021,"d84126"),
        ( .0140,.021,"622622"),( .0470,.021,"c73321"),
        ( .0600,.023,"db4027"),( .0600,.021,"ff9656"),
        ( .0370,.019,"4d1917")
    ],12,"Gold",.007)


def _cinder():
    # The pale hot end points +X. The long dusky tail points -X.
    return _solid([(-.054,.0011,"ad300b"),(.015,.0067,"ee490d"),
                   (.043,.0079,"ff992c"),(.054,.0023,"ffe390")],4,"Spark")


def _splinter():
    t = Sculpture()
    t.loft([
        [(-.036,-.012,-.015),(-.01,-.023,-.018),(.035,-.011,-.015),
         (.019,.008,-.021),(-.011,.016,-.015)],
        [(-.043,-.014,.003),(.001,-.025,.009),(.042,-.012,.002),
         (.02,.021,.005),(-.017,.022,.001)],
        [(-.023,-.005,.019),(-.002,-.009,.022),(.014,-.006,.014),
         (.013,.012,.013),(-.009,.011,.024)]
    ],"71645a","Paint")
    t.inks[:] = [paint(c) for c in ["433c37","d3bd9f","7a695b","5c5047","6b6361","605650",
                                     "928675","b09a7d","958d84","d5ba97","8b7d72","776961"]]
    return t


class _FoldedSheet:
    """Cut the ink directly into a bent sheet.

    The crease profile is piecewise linear. Each horizontal band is split
    only at its own ink edges and at permanent folds. This keeps the print
    flush with the paper at grazing angles, without stacked decals or UVs.
    """

    def __init__(self, width, height, fold_x, fold_y, paper):
        self.width,self.height = width,height
        self.x,self.y = fold_x,fold_y
        self.paper = paper
        self.ink = []
        self.heights = {v for v,_ in fold_y}

    def block(self,u,v,w,h,color):
        # Fractional coordinates measured from the top left of the page.
        self.ink.append((u,v,u+w,v+h,color))
        self.heights.update((v,v+h))

    def masthead(self,word,u,v,width,height,ink):
        # Compact, block-printed five-row capitals. The strips are merged
        # into their neighbouring runs just like the other printed ink.
        font = {
            "A":(6,9,15,9,9), "E":(15,8,14,8,15), "F":(15,8,14,8,8),
            "G":(7,8,11,9,7), "O":(6,9,9,9,6), "P":(14,9,14,8,8),
            "R":(14,9,14,10,9), "T":(15,6,6,6,6), "Z":(15,1,6,8,15),
            "0":(6,9,9,9,6), "6":(7,8,14,9,6), " ":(0,0,0,0,0),
        }
        dx = width/(len(word)*5-1)
        for i,letter in enumerate(word):
            for row,mask in enumerate(font[letter]):
                for j in range(4):
                    if mask & (8 >> j):
                        self.block(u+(i*5+j)*dx,v+row*height/5,dx,height/5,ink)

    @staticmethod
    def height_at(profile,t):
        for (x,z),(y,w) in zip(profile,profile[1:]):
            if t <= y:
                return z+(w-z)*(t-x)/(y-x)
        return profile[-1][1]

    def point(self,u,v):
        edge = .013*(1-v/.061) if v<.061 else 0.
        if v>.937:
            edge = max(edge,.023*((v-.937)/.063))
        x = self.width*(u-.5)*(1-edge)
        y = self.height*(v-.5)
        z = self.height_at(self.x,u)+self.height_at(self.y,v)
        return x,y,z

    def make(self):
        sheet = Sculpture()
        rectangles = []
        last = {}
        folds_y = {v for v,_ in self.y}
        folds_x = {u for u,_ in self.x}
        bands = sorted(set(round(v,6) for v in self.heights))
        for top,bottom in zip(bands,bands[1:]):
            middle = (top+bottom)*.5
            available = [(x,y,c) for x,v,y,w,c in self.ink if v<=middle<w]
            cuts = sorted(set([a for a,_ in self.x] +
                              [round(a,6) for x,y,c in available for a in (x,y)]))
            row=[]
            for left,right in zip(cuts,cuts[1:]):
                value = (left+right)*.5
                ink = self.paper
                for x,y,c in available:
                    if x<=value<y:
                        ink=c
                if row and row[-1][2]==ink and left not in folds_x:
                    row[-1][1]=right
                else:
                    row.append([left,right,ink])
            for left,right,ink in row:
                key=(left,right,ink)
                prev=last.get(key)
                if prev and top not in folds_y and prev[3]==top:
                    prev[3]=bottom
                else:
                    rect=[left,right,top,bottom,ink]
                    rectangles.append(rect)
                    last[key]=rect
        # Reuse paper vertices but keep sharp changes of tint on face loops.
        points={}
        for left,right,top,bottom,ink in rectangles:
            face=[]
            for u,v in [(left,top),(right,top),(right,bottom),(left,bottom)]:
                if (u,v) not in points:
                    points[u,v]=len(points)
                face.append(points[u,v])
            sheet.faces.append(tuple(reversed(face)))
            sheet.coats.append("Paper")
            sheet.inks.append(paint(ink))
        for u,v in points:
            x,y,z=self.point(u,v)
            sheet.verts.append((x,-y,z))
        return sheet


def _receipt():
    s = _FoldedSheet(.22,.32,
        [(0,.008),(.15,.001),(.56,-.003),(1,.009)],
        [(0,.018),(.061,.006),(.421,-.006),(.5,.008),(.59,-.004),(.937,.003),(1,.008)],"d6c8a3")
    ink, faded = "404446","6f695a"
    s.block(0,0,1,.031,"aa9f7a")
    s.block(.061,.064,.878,.107,"783827")
    s.masthead("PORT 06",.126,.085,.746,.065,"ecd8ae")
    s.block(.081,.197,.835,.011,ink)
    # A two-column till roll with totals and a bottom barcode.
    for j,n in enumerate([.42,.49,.27,.336,.55,.24]):
        v = .242+j*.067
        s.block(.083,v,n,.014,faded)
        s.block(.749,v,.157,.014,ink)
    s.block(.063,.651,.843,.012,faded)
    s.block(.09,.698,.261,.024,ink)
    s.block(.647,.698,.26,.024,ink)
    for j in range(15):
        s.block(.147+.048*j,.777,.016+.009*((j*7)%3),.092,ink)
    s.block(.177,.891,.636,.011,faded)
    s.block(0,.971,1,.029,"aba383")
    return s.make()


def _gazette():
    s = _FoldedSheet(.43,.35,
        [(0,.027),(.098,.006),(.477,-.003),(.532,.004),(.854,.001),(1,.019)],
        [(0,.009),(.061,.002),(.46,-.002),(.937,.003),(1,.009)],"aaa692")
    ink,fade = "343a3b","68706a"
    s.block(0,0,1,.044,"797e70")
    s.block(.046,.061,.904,.011,ink)
    # Tall columns and skyline print. A narrow red strip is visible even
    # when the paper is tumbling at just a few screen pixels.
    s.masthead("GAZETTE",.086,.094,.829,.085,"2a3638")
    s.block(.038,.207,.928,.033,"8a3b30")
    s.block(.052,.272,.526,.334,"737f82")
    s.block(.076,.302,.143,.031,"c2b998")
    for j,h in enumerate([.121,.22,.181,.09,.267,.188,.22]):
        s.block(.055+.074*j,.599-h,.078,h,"3f4b4e")
    s.block(.052,.632,.518,.028,ink)
    for j in range(12):
        s.block(.632,.271+j*.055,.311-.052*(j%3),.019,ink if j<2 else fade)
    for j in range(5):
        for i in range(2):
            s.block(.056+i*.275,.69+j*.051,.231-.033*((i+j)%3),.018,fade)
    s.block(0,.956,1,.044,"797864")
    return s.make()


def _leaf():
    # An asymmetric serrated blade with a raised vein and a curved petiole.
    t = Sculpture()
    rng = Random(3725)
    rows = []
    profile = [(-.046,.007,.001),(-.036,.018,.005),(-.031,.014,.007),
               (-.021,.03,.011),(-.017,.024,.01),(-.008,.035,.008),
               (-.004,.029,.006),(.008,.033,.005),(.012,.025,.004),
               (.026,.027,.003),(.03,.018,.003),(.041,.019,.004),
               (.053,.009,.01),(.073,.00165,.019)]
    for y,width,z in profile:
        u = .005*sin(36*y)
        rows.append([(u-width*rng.uniform(.86,1.12),y,z-rng.uniform(.003,.01)),
                     (u-.0012,y,z),(u+.0012,y,z),
                     (u+width*rng.uniform(.9,1.16),y,z-rng.uniform(.006,.015))])
    for a,b in zip(rows,rows[1:]):
        for i in range(3):
            col = "c59345" if i==1 else rng.choice(["925028","af692c","824622","9f622e","ad733a"])
            t.poly([a[i],a[i+1],b[i+1],b[i]],col,"Paper")
    t.tube((-.004,-.075,.002),(-.004,-.044,.001),.00157,"774224","Paper",5,.00113)
    return t


def build():
    """Seven independent centred meshes. Returns a name-to-object mapping."""
    return {
        "ShellCase": _object(_case(),"ShellCase",3.63),
        "ShellRed": _object(_shotshell(),"ShellRed",3.85),
        "Cinder": _object(_cinder(),"Cinder",4.07),
        "Splinter": _object(_splinter(),"Splinter",4.28),
        "Receipt": _object(_receipt(),"Receipt",4.59),
        "Gazette": _object(_gazette(),"Gazette",5.066),
        "Leaf": _object(_leaf(),"Leaf",5.46),
    }

