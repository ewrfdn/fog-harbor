"""Single-object pickups, steel storage cases and the directional impact decal."""
from math import sin, cos, pi, tau
from random import Random
from studio import Sculpture, paint

GROUP="Field devices"
STEEL="Steel"
GLOW="Glow"
GOLD="Gold"
BLOOD="Blood"

def cog():
    t=Sculpture()
    teeth=12
    # The outer rings share their angular samples. The last loop joins directly
    # to the bore so each side of the wheel has a real chamfer and no seams.
    spokes=[(i+u,r) for i in range(teeth) for u,r in
            [(0,.411),(.163,.411),(.224,.419),(.292,.494),(.338,.507),
             (.662,.507),(.708,.494),(.776,.419),(.837,.411)]]
    # Inner wall, front face, tooth tips. Mirror the profile for the back.
    front=[(.163,.071,"6e3d19",GOLD),(.182,.091,"ffd579",GOLD),
           (.198,.091,"ffa123",GLOW),(.219,.091,"cc7122",GOLD),
           (.232,.074,"794118",GOLD),(.238,.063,"9b5924",GOLD),
           (.268,.063,"ed9d3e",GOLD),(.333,.063,"e79531",GOLD),
           (.342,.075,"ad6623",GOLD),(.361,.075,"ffbc46",GLOW),
           (.373,.075,"ef9e32",GOLD),(-.012,.075,"f9ba4a",GOLD),
           (0,.061,"ffd772",GOLD)]
    nodes=[(r,-z,c,m) for r,z,c,m in reversed(front)]
    nodes.extend(front)
    # The bore needs fewer samples than the teeth. Three fine tooth
    # segments transition to one hub segment without T-junctions.
    rows=[]
    vs=[]
    for r,z,_,_ in nodes:
        points=spokes if r<=0 else [(i/3,r) for i in range(teeth*3)]
        row=[]
        for ang,outer in points:
            rad=r if r>0 else outer+r
            a=tau*ang/teeth
            row.append(len(vs))
            vs.append((rad*cos(a),rad*sin(a),z))
        rows.append(row)
    fs=[]
    pigments=[]
    for j,u in enumerate(rows):
        color,finish=nodes[j if j<len(front) else (j+1)%len(nodes)][2:]
        if j==len(nodes)-1:color,finish="ae6321",GOLD
        v=rows[(j+1)%len(nodes)]
        if len(u)==len(v):
            for i,p in enumerate(u):
                q=(i+1)%len(u)
                fs.append((p,v[i],v[q],u[q]))
                if j==len(nodes)-1 and i%9==4:
                    pigments.append(("ffab35",GLOW))
                else:pigments.append((color,finish))
            continue
        coarse,fine=(u,v) if len(u)<len(v) else (v,u)
        for i,start in enumerate(coarse):
            end=coarse[(i+1)%len(coarse)]
            a,b,c,d=[fine[(3*i+k)%len(fine)] for k in range(4)]
            for face in [(start,a,b),(start,b,c,end),(end,c,d)]:
                fs.append(face if u is coarse else face[::-1])
                pigments.append((color,finish))
    t.add(vs,fs,"ffdda5",GOLD)
    for i,(color,finish) in enumerate(pigments):
        t.inks[i]=paint(color)
        t.coats[i]=finish
    for j in range(6):
        a=tau*j/6+pi/12
        x,y=.291*cos(a),.291*sin(a)
        t.cyl(x,y,0,.034,.131,"6d421b",GOLD,10)
        t.cyl(x,y,0,.026,.134,"412317",GOLD,8)
        t.cyl(x,y,0,.016,.14,"ab7444",GOLD,6)
    return t.build("Cog",(-4,3,.12),coll=GROUP)

def case_ring(w,d,z,ch):
    return [(w-ch,d,z),(-w+ch,d,z),(-w,d-ch,z),(-w,-d+ch,z),
            (-w+ch,-d,z),(w-ch,-d,z),(w,-d+ch,z),(w,d-ch,z)]

def case(kind,index):
    t=Sculpture()
    box=t.box
    coat=["38756a","935136","69704c"][index]
    lid=["519788","b46d48","8b9065"][index]
    accent=["54efc2","ff7437","f9bc58"][index]
    iron="343b3d"
    rubber="19232b"
    def shell(section,color,metal=STEEL):
        t.loft([case_ring(w,d,z,ch) for w,d,z,ch in section],color,metal)
    # Waterproof lower shell, gasket, lid and coloured lantern seam.
    shell([(.425,.264,.007,.057),(.458,.304,.04,.046),
           (.464,.31,.358,.047)],coat)
    shell([(.468,.313,.329,.053),(.484,.338,.343,.06),(.486,.339,.377,.06)],rubber)
    shell([(.478,.327,.374,.052),(.478,.327,.393,.052)],accent,GLOW)
    shell([(.485,.337,.396,.062),(.484,.337,.457,.061),
           (.455,.302,.498,.039)],lid)
    for a in [-1,1]:
        for side in [-1,1]:
            # Corner protectors and spring clips on both long faces.
            box(.427*a,.265*side,.207,.083,.087,.361,iron,STEEL)
            box(.31*a,.325*side,.345,.107,.047,.183,rubber,STEEL)
            box(.31*a,.351*side,.353,.076,.021,.101,"989d97",STEEL)
            box(.31*a,.365*side,.362,.047,.008,.052,iron,STEEL)
            box(.31*a,.348*side,.432,.099,.024,.029,"bbbdac",STEEL)
            box(.31*a,.365*side,.271,.069,.01,.015,accent,GLOW)
            box(.405*a,.243*side,.489,.111,.086,.047,iron,STEEL)
        # Two ribbed top rails and thin luminous alignment strips.
        box(.312*a,0,.495,.095,.611,.054,rubber,STEEL)
        box(.312*a,0,.525,.045,.518,.015,accent,GLOW)
        box(.47*a,0,.232,.057,.242,.074,iron,STEEL)
        for j in [-1,1]:box(.467*a,.101*j,.25,.062,.037,.137,"75807a",STEEL)
        for j in range(-2,3):box(.419*a,.088*j,.508,.059,.037,.033,"646d62",STEEL)
        box(0,.312*a,.187,.401,.016,.164,"283536",STEEL)
        if kind=="Medic":
            box(0,.324*a,.19,.18,.014,.052,"c4fff4",GLOW)
            box(0,.326*a,.19,.058,.014,.138,"c4fff4",GLOW)
        else:
            for n in range(-2,3):
                box(.062*n,.329*a,.188,.024,.013,.096,accent,STEEL,roll=-.39)
    if kind=="Medic":
        box(0,0,.509,.427,.427,.033,"203d3c",STEEL)
        box(0,0,.534,.337,.102,.023,"c1fcdd",GLOW)
        box(0,0,.535,.102,.337,.024,"c1fcdd",GLOW)
        for a in [-1,1]:
            box(a*.155,.167,.533,.03,.019,.01,"82998d",STEEL)
            box(a*.155,-.167,.533,.03,.019,.01,"82998d",STEEL)
    else:
        box(0,0,.508,.441,.419,.022,"263031",STEEL)
        ammo=kind=="Ammo"
        total=7 if ammo else 4
        radius=.025 if ammo else .044
        for i in range(total):
            x=(i-(total-1)*.5)*(.061 if ammo else .107)
            t.tube((x,-.12,.552),(x,.154,.552),radius,"b59347" if ammo else "ae3027",STEEL,8)
            t.tube((x,.12,.552),(x,.162,.552),radius+.003,"ebc267",STEEL,8)
            if ammo:
                t.tube((x,-.122,.552),(x,-.19,.552),radius*.87,"6c4d3a",STEEL,7,.005)
        # Raised webbing loops retain the cartridges on the lid.
        for a in [-1,1]:
            box(0,.082*a,.589 if ammo else .601,.472,.047,.016,"353937",STEEL)
            for j in [-1,1]:box(.224*j,.082*a,.549,.021,.045,.094,"353937",STEEL)
    return t.build(kind,(-2+index*1.55,3,0),coll=GROUP)

def impact_pool():
    sequence=Random(102)
    t=Sculpture()
    r=Random(81056)
    # A single shared mesh has a dark broken rim, a wet centre and a
    # tapered spray pointing south (+Z in Godot). No textures required.
    n=60
    outline=[]
    for i in range(n):
        a=tau*i/n
        radius=(.495+.062*sin(3*a-.4)+.047*cos(7*a+.14)+.028*sin(11*a)+.034*cos(14*a))
        radius*=r.uniform(.88,1.09)
        outline.append((radius*cos(a),radius*sin(a)*.86-.147))
    vertices=[(0,-.147,.00011)]
    faces=[]
    colors=[]
    for j,(amount,color) in enumerate([(.46,"5a0d16"),(.85,"72121b"),(1.,"370e17")]):
        for i,(x,y) in enumerate(outline):
            f=amount*r.uniform(.952,1.031)
            vertices.append((x*f,(y+.147)*f-.147,.00012+(.00021*j)))
            left=1+j*n+i
            right=1+j*n+(i+1)%n
            if j==0:faces.append((0,left,right))
            else:faces.append((left-n,left,right,right-n))
            colors.append(r.choice([color,color,color,"57111a" if j==1 else "430915"]))
    t.add(vertices,faces,"5f1219",BLOOD)
    t.inks[:]=[paint(c) for c in colors]
    def fleck(x,y,w,length,angle,z,c,sides=7):
        vs=[]
        for j in range(sides):
            a=tau*j/sides
            ru=1+r.uniform(-.17,.18)
            u=w*cos(a)*ru*(.92-.24*sin(a))
            v=length*sin(a)*ru
            vs.append((x+cos(angle)*u+sin(angle)*v,y-sin(angle)*u+cos(angle)*v,z))
        t.poly(vs,c,BLOOD)
    for i in range(12):
        angle=r.uniform(-1.3,1.24)
        q=r.uniform(.29,.65)
        fleck(sin(angle)*q,cos(angle)*q-.15,r.uniform(.017,.059),r.uniform(.16,.397),
              angle,.00091+i*.000073,r.choice(["4c0f18","5b1315","701220"]),9)
    # Irregular satellite spots break up the silhouette of the main stain.
    for i in range(20):
        rad=.65 if i==0 else sequence.uniform(.028,.174)
        x,y=(0.,0.) if i==0 else (sequence.uniform(-1,1),sequence.uniform(-.83,.94))
        pts=[]
        for j in range(12):
            u=cos(j*tau/12)*rad*sequence.uniform(.75,1.27)
            v=sin(j*tau/12)*rad*sequence.uniform(.71,1.34)
            pts.append((x+u*.31,y+v*.55-.141,.00143+i*.00013))
        t.poly(pts,sequence.choice(["490b15","5c101a","3b0910"]),BLOOD)
    for i in range(71):
        # Directional spines get longer towards the front of the fan.
        angle=r.uniform(-1.16,1.26) if i<45 else r.uniform(0,tau)
        q=r.uniform(.4,1.63 if i<45 else 1.1)
        rad=r.uniform(.006,.038)*(1.19-q*.35)
        fleck(sin(angle)*q,cos(angle)*q-.103,rad,rad*r.uniform(1.13,3.71) if i<45 else rad,
              angle,.00411+(i%8)*.00019,r.choice(["621421","621119","380810","701119","460c17"]),6)
    return t.build("Pool",(4,3,.02),coll=GROUP)

def make_kit():
    cog()
    for index,name in enumerate(["Medic","Shells","Ammo"]):
        case(name,index)
    impact_pool()

