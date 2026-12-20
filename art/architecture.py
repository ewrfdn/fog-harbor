from streets import *
import ruined_arch as scar

styles=[('Brick','e0c0ad','4e4945'),('Ivory','b3b9b9','505860'),('Masonry','d5b39f','514842'),('Cast','9faeb5','40494d'),('Brick','867e7a','383538'),('Ivory','dacda7','5f554a')]
shops=['BAKERY','PAWN  24','SILVER FISH','BARBER','VHS  VIDEO','GROCERY','VINYL','MOTEL','JET  LAUNDRY','DELI','WORKWEAR','PRINT','RAVEN PUB','PHARMACY','LIQUOR','TANNERY','POOL','DINER','RECORDS']
neons=['f39b57','73d4ff','e44c4f','6aebc1','ffbc66','ffa6ba','aad5d1']
b=s.box
def canopy(w,c,h=3.36,depth=1.4):
    scar.valance(None,w,c,h,depth)

def shop(w,txt,outer,clr,plan=None):
    if plan: txt=plan.alias(txt)
    b(0,.025,1.71,w-.72,.16,3.36,outer)
    n=max(3,int(w/2))
    for i in range(n):
        x=(i-(n-1)/2)*(w-1.3)/n
        pane=(w-1.3)/n-.107
        shade=pick(['1b2a34','223034','201f20','41403a'])
        b(x,.135,1.55,pane,.08,2.64,shade,L)
        if i==n//2:
            for a in [-1,1]:b(x+a*.08,.225,1.21,.042,.064,.55,trim,M)
            b(x,.186,.21,pane,.03,.33,tar,M)
            panel(s,x,.187,1.96,.47,.225,'a6503a')
        elif random.random()<.28:
            b(x,.196,1.53,pane,.04,2.63,'9c9c9a','Shutter')
        else:
            b(x,.192,.46,pane,.066,.41,'504948')
            if random.random()<.49:
                for k in range(2):b(x,.22+k*.056,1.36+k*.64,pane+.26,.07,.18,'8e6f4d',roll=rf(-.43,.41))
            else:
                b(x,.192,1.61,pane,.03,.08,'b49f81',M)
                for j in range(5):
                    c=pick(['6c573b','a57f52','4e626b','293b46','51484a'])
                    b(x+rf(-.5,.5)*pane,.19,.72+rf(0,.18),.125,.026,.24,c)
    scar.fascia(plan,w,txt,clr)
    if random.random()<.46:
        scar.valance(plan,w-.78,pick([red,'35574e','874232','494441','30395a']),2.89,1.4)
    if plan:
        plan.store(w,txt,clr)
        scar.wreckage(plan)
    light(0,1.06,3.14,clr,3.25,7.25,'neon')
def escape(dx,y,levels):
    with s.frame(dx,y):
        for j in range(min(levels,3)):
            h=4.43+j*3.04
            b(0,.63,h,4.2,1.31,.145,'343030',M)
            b(0,1.26,h+.98,4.21,.065,.069,dark,M)
            for a in [-1,1]:
                b(a*2.05,.64,h+.98,.067,1.3,.065,dark,M)
                s.tube((a*2.04,0,h-1.07),(a*2.04,1.24,h),.061,'353033',M)
            for k in range(-8,9):
                b(k*.252,1.26,h+.52,.032,.032,1,dark,M)
            if j==0:
                for k in [-1,1]:b(1.3+k*.31,1.33,h-1.39,.069,.078,2.85,dark,M)
                for k in range(9):b(1.3,1.35,h-.31*k,.62,.06,.06,dark,M)
            else:
                for i in range(11):
                    b(1.54-i*.31,.79,h-2.93+i*.276,.332,.69,.084,dark,M)
                for h2 in [.13,.95]: s.tube((1.68,1.08,h-3.04+h2),(-1.62,1.08,h+h2),.043,dark,M)
def tank(x,y,h,r=1.83):
    for i in [-1,1]:
        for j in [-1,1]: b(x+i*r*.59,y+j*r*.59,h+.85,.176,.17,1.79,dark,M)
    s.cyl(x,y,h+3.07,r,3.2,'6a5344',P,16)
    for j in range(4): s.cyl(x,y,h+1.63+j*.945,r+.051,.09,'292827',M,16)
    s.cyl(x,y,h+5.08,r+.22,.93,'3b4145',M,16,.19)
def roof(x,y,w,d,h,plan=None):
    if plan is not None:
        plan.roof()
    else:
        b(x,y,h,w+.48,d+.48,.24,'6b6c69',C)
        b(x,y,h+.12,w-.45,d-.45,.047,'494c52','Grime')
        for a in [-1,1]:
            b(x+a*w*.5,y,h+.24,.26,d+.319,.54,'7b7771',C)
            b(x,y+a*d*.5,h+.24,w+.25,.26,.54,'7b7771',C)
    for j in range(3):
        dx=x+rf(-w/3,w/3)
        dy=y+rf(-d/3,d/3)
        if plan: dx,dy=plan.roof_location(dx,dy)
        b(dx,dy,h+.59,1.53,1.14,.85,'7f827f',M)
        s.cyl(dx,dy,h+1.022,.48,.065,tar,M)
        for i in range(-3,4):b(dx+i*.127,dy,h+1.061,.024,.89,.033,trim,M)
    if random.random()<.31: tank(x-plan.sign*(w*.21) if plan else x-2,y-2,h)
def building(x,y,w,d,floors=3,txt=None,clr=None,sty=None,orient=0):
    with s.frame(x,y,0,orient):
        mat,co,outer=styles[sty if sty!=None else random.randrange(len(styles))]
        h=floors*3.04+1.24
        block(0,0,w+.1,d+.1,h)
        plan=scar.Plan(w,d,floors,txt)
        plan.shell(co,mat,outer)
        for a in range(4):
            wid,depth=(w,d) if a%2==0 else (d,w)
            with s.frame(0,0,0,a*pi/2),s.frame(0,depth*.5):
                n=max(2,round(wid/2.53))
                for i in [-1,1]:
                    ht=4.17 if plan.missing(a,(wid/2-.29)*i) else h
                    b((wid/2-.29)*i,.031,ht*.5,.42,.186,ht,outer,C)
                for i in range(n):
                    u=(i+.5-n*.5)*(wid-.88)/n
                    for k in range(1 if a==0 or a==2 else 0,floors):
                        height=2.81+k*3.04 if k else 2.26
                        t=1.37 if sty!=3 else (wid-.96)/n-.145
                        lit=random.random()<.082
                        shade=pick(['f6c592','dfa15e','8dacab']) if lit else pick(['18252e','233343','141d29','1b242e'])
                        has_ac=random.random()<.092
                        plan.window(a,i,k,u,height,t,shade,lit,has_ac)
                if a==0:
                    shop(w,txt or pick(shops),outer,clr or pick(neons),plan)
                    if floors>=3 and w>=11:
                        u=(-plan.sign if plan.breached else 1)*(w/2-3)
                        if plan.title in ("ST. JUDES","PALACE ROOMS"): u=w/2-4.2
                        # Mount over a pilaster so the ladder does not cross the neon sign.
                        escape(u,.631,floors-1)
                        scar.damaged_escape(u,.631,floors-1,plan.severity>1)
                elif a==2:
                    b(0,.06,1.51,min(wid-2,4.09),.166,2.93,'747a7d','Shutter')
                    b(0,.19,3.19,1.31,.37,.11,warm,W)
                    light(0,.89,3.05,'f7ba7a',2.15,5)
                else:
                    ht=4.13 if plan.missing(a,wid*.43) else h
                    s.cyl(wid*.43,.149,ht*.49,.105,ht*.97,'585857',M,7)
                    for j in range(3):
                        panel(s,-1+j*.71,.074,1.63+rf(-.3,.36),.65,.953,pick(['925948','716653','7b8177']))
                plan.frontage(a,wid)
        roof(0,0,w,d,h,plan)
    scar.courtyard_lines()
def arch(x,y,z,r,thickness,depth,co,coat=P,arc=pi):
    with s.frame(x,y,z):
        for i in range(16):
            a=arc*(i+.5)/16
            b(r*cos(a),0,r*sin(a),r*arc/16+.018,depth,thickness,co,coat,roll=pi/2-a)


def chairs(x,y,n,a=0,co='586c70'):
    with s.frame(x,y,0,a):
        for i in range(n):
            u=(i-(n-1)/2)*.814
            b(u,0,.31,.094,.51,.52,tar,M)
            b(u,0,.573,.74,.62,.16,co)
            b(u,-.31,.927,.736,.14,.78,co,lean=.105)
            b(u-.367,0,.79,.061,.51,.073,tar,M)
        scar.seat_wear(n)
        block(0,0,n*.81,.69,1.26)
def desk(x,y,w=4,glass=False):
    b(x,y,.611,w,1.04,1.12,'95654d','Corrode')
    b(x,y,1.20,w+.12,1.16,.13,'d2c9ad',"Stained")
    for dx in [-w*.35,w*.34]:
        b(x+dx,y,1.58,.63,.32,.569,"838178",M)
        b(x+dx,y-.173,1.59,.54,.036,.37,'356573',W)
        for i in range(6):
            s.quad(x+dx*.6+rf(-.26,.26),y+rf(-.32,.32),1.273+i*.002,.25,.324,chalk,P,rf(-.4,.4))
    if glass:
        for i in [-1,1]:b(x+w*.47*i,y+.41,2.08,.065,.065,1.66,'695541',M)
        b(x,y+.41,2.92,w,.074,.07,trim,M)
    with s.frame(x,y):scar.repair_desk(w,glass)
    block(x,y,w,1.11,1.24)
def gurney(x,y,angle=0):
    with s.frame(x,y,0,angle):
        b(0,0,.865,1.01,2.16,.18,trim,M)
        b(0,0,1.015,.95,2.066,.18,'b8b7a4')
        b(0,-.73,1.146,.764,.476,.126,'e3d8ba')
        for a in [-1,1]:
            for j in [-1,1]:
                s.cyl(.48*a,j*.97,.672,.03,1.13,trim,M)
                s.ball(.48*a,j*.97,.15,.075,.102,.101,tar,M,6)
            b(.48*a,0,1.24,.05,2,.057,trim,M)
        s.quad(0,0,1.109,.96,.7,'5c827c')
        scar.trolley_wear()
        block(0,0,1,2.16,1.2)

names=['MERCY    +    EMERGENCY','CIVIC   HALL','EAST   TERMINAL','NIGHT   MARKET','ORPHEUM','PIER     06']
colors=['61ffdd','ffbf66','69ceff','ff6542','ff5269','ffd179']
def landmark(i):
    # Cross shaped concourse. Full height fascia and roofs cut back when approached.
    c=colors[i]
    face=['Ivory','Cast','Masonry','Brick','Brick','Shutter'][i]
    stone=['afc0bb','e7d8b8','b89f98','9c7165','b29885','74949c'][i]
    x=0
    y=-6
    with s.frame(x,y):
        database['rooms'].append([i,*xy(0,0),23.25,17.5])
        s.quad(0,0,.074,24,18,'bfbdaf','Cobbles' if i!=5 else 'Grime')
        for a in [-1,1]:
            for j in [-1,1]:
                b(a*7.05,j*8.8,2.38,9.9,.46,4.68,stone,face)
                block(a*7.05,j*8.8,9.9,.46,4.73)
                b(a*11.78,j*5.37,2.38,.465,6.93,4.68,stone,face)
                block(a*11.78,j*5.37,.46,6.93,4.73)
                for n in range(3):
                    dx=a*(3.96+n*2.78)
                    b(dx,j*8.8,2.13,2.109,.51,2.52,'1d3037',L)
                    b(dx,j*8.8,2.13,.093,.53,2.58,tar,M)
                    b(dx,j*8.8,2.52,2.19,.547,.08,tar,M)
                    b(dx,j*8.8,.88,2.31,.71,.15,'8b8579',C)
                b(a*7.055,j*8.8,.49,9.9,.54,.49,'695f55',C)
                b(a*11.786,j*5.37,.49,.55,6.93,.49,'695f55',C)
                b(a*2.15,j*8.8,2.29,.32,.84,4.52,'555753',M)
                b(a*2.15,j*9.228,2.29,.093,.039,4.18,c,W)
                b(a*11.78,j*1.96,2.28,.79,.38,4.46,'62625c',M)
                b(a*12.21,j*1.96,2.91,.12,.187,1.72,c,G)
            b(0,a*8.82,4.27,24.27,.65,.84,'47494b',M)
            b(0,a*8.82,3.84,4.51,.81,.076,c,W)
            b(a*11.8,0,4.36,.61,18,.69,'45433f',M)
            s.quad(a*2.24,0,.094,.084,16,'a5996e')
            light(a*5,0,3.63,'ffd5ac' if i in (1,3,4) else 'abbfcd',4,9)
            light(0,a*9.74,3.32,c,4.05,8.5,'neon')
        for j in range(-2,3):
            s.quad(0,j*3,.09,4.36,.046,'c7af95')
        light(0,0,3.5,'e2e6cf',3.3,8,'lamp')
        gear(i,0,-3.7)
        supply(-9.24,-6.55,0)
        if i==0:
            desk(-6.5,-2.54,5)
            for j in range(2):
                chairs(-6.8,2.48+j*1.89,6,pi)
                gurney(5.1+j*2.91,-4.28,rf(-.3,.3))
                gurney(5.1+j*3.23,4.48,rf(-.47,.47))
            for a in [-1,1]:
                b(a*8.3,9.18,2.24,.83,.27,3.1,'f56952',G)
                b(a*8.3,9.19,2.24,3.1,.28,.83,'f56952',G)
            stain(3,2)
        if i==1:
            for a in [-1,1]:
                desk(6.56*a,-3.13,5.56,True)
                desk(6.56*a,3.13,5.56,True)
                for j in [-1,1]:
                    s.cyl(a*4.3,j*5.8,2.39,.37,4.7,'dacebc',C,12)
                    block(a*4.3,j*5.8,.78,.78,4.7)
        if i==2 or i==4:
            for j in [-1,1]:
                for k in range(2):
                    chairs(j*7,-5.27+k*2.11,8,0,'893143' if i==4 else '526473')
                desk(7*j,4.37,4.1,True)
                b(7*j,-8.38,2.32,6.1,.11,2.65,tar)
                s.text('SCREEN   0'+str(2+j) if i==4 else 'TRACK  '+str(2+j),7*j,-8.31,2.7,4.4,.72,c)
        if i in (3,5):
            for a in [-1,1]:
                for j in [-1,1]:
                    if i==5:
                        boxpile(5.8*a,j*4.14,.11)
                        drum(8.55*a,j*3.25)
                    else: stall(a*6.6,j*4.32,j<0,False)
        litter(-4.36,.25,41)
        litter(2.89,-6.1)
        scar.details(i,c)
        scar.room_floor(i,c)
        scar.plaza(i,c)
        if i==0:
            for a in [-1,1]:
                b(a*10,13.07,1.86,.37,.38,3.62,trim,M)
                block(a*10,13.07,.46,.46,3.55)
        elif i==1:
            for j in [-11,-7,-3,3,7,11]:
                s.cyl(j,10.54,2.823,.466,5.6,'dbccaf',C,12,.327)
                for h in [.49,5.25]:b(j,10.54,h,1.17,1.17,.59,'c5b8a0',C)
                block(j,10.54,.95,.95,5.35)
    # Concourse and Crown have the same local origin. Only the latter and
    # Roof are removed on entry, so pillars do not become invisible colliders.
    finish('Concourse_'+str(i))
    with s.frame(x,y):
        scar.terminal(i,c)
        scar.crown_details(i,c)
        # Signature facade silhouettes
        if i==1:
            b(0,10.39,5.86,24.94,3.4,.68,'cabda4',C)
            s.poly([(-12,12.095,6.12),(0,12.095,10.09),(12,12.095,6.12)],'d8c6a9','Stained')
            for a in [-1,1]:
                b(6*a,10.39,8.13,13.1,3.65,.36,'b9ac93',C,roll=a*.325)
            b(0,5,8.17,4.7,5,7.24,'988a79',C)
            b(0,5,11.83,5.231,5.463,.297,'9c977c',C)
            s.cyl(0,5,12.852,3.429,2.468,'70655b',M,4,.216)
        elif i==4:
            b(0,11.01,3.77,14.99,3.78,.88,'692938',M)
            for j in range(-22,23): s.ball(j*.33,12.928,3.59,.071,.068,.084,warm,G,5)
            s.text('LAST   SHOW   /   MIDNIGHT',0,12.943,3.96,8.7,.29,chalk,G)
            for a in [-1,1]:
                b(a*9.83,9.16,6.59,2.71,1.04,10.5,tar,M)
                for j,letter in enumerate('CINEMA'):
                    s.text(letter,9.83*a,9.715,10.85-j*1.38,.246 if letter=='I' else .81,1.03,c,G)
                for j in [-1,1]:b(a*9.83+j*1.21,9.709,6.56,.113,.122,10.37,warm,G)
        elif i==2:
            arch(0,8.78,4.66,10,.518,1.2,'616b76',M)
            arch(0,9.44,4.66,9.94,.116,.183,c,G)
            for j in range(-8,9,2):
                h=sqrt(99-j*j)
                b(j,8.61,4.66+h*.5,.102,.14,h,trim,M)
        elif i==3:
            for a in [-1,1]:canopy_side(6.78*a)
        elif i==0:
            b(0,5.43,6.5,23,6,3.51,'a1b2ad',face)
            for j in range(-5,6):b(j*1.86,8.47,6.73,1.51,.26,1.74,'385760' if j%3 else '9cc1c9',W if j%3==0 else L)
            b(0,11.24,3.68,21,4.81,.274,'7f9498',M)
        elif i==5:
            for j in [-1,1]:
                b(j*6,9.24,6,12.7,.18,.18,c,W,roll=.232*j)
    finish('Crown_'+str(i))
    with s.frame(x,y):
        if i!=5:
            b(0,0,4.71,24.4,18.28,.18,'555e67','Grime')
            for j in [-1,1]:b(j*8,0,4.88,4.1,11,.13,'233241',L)
            for j in [-1,1]:
                for k in range(-4,5):b(j*8,k*1.23,4.97,4.3,.063,.06,trim,M)
        else:
            scar.wharf_roof()
    finish('Roof_'+str(i))

def canopy_side(x):
    with s.frame(x,9.05): canopy(8.89,'a63927')
def stall(x,y,reverse=False,awning=True):
    with s.frame(x,y,0,pi if reverse else 0):
        b(0,0,.617,4.98,1.73,1.15,'775235')
        scar.counter_wear(4.98)
        block(0,0,5,1.7,1.27)
        for j in [-2,-1,0,1,2]:
            b(j,0,1.22,.9,1.56,.073,'463727')
            col=pick(['c75132','bf9134','bbc24c','68924b'])
            for k in range(8):
                s.cyl(j+rf(-.34,.34),rf(-.64,.64),1.36,.13,.227,col,P,6,.076)
        if awning:
            for a in [-1,1]: b(2.31*a,-.73,1.56,.076,.086,2.98,'655743',M)
            with s.frame(0,-1.24): canopy(5.43,pick(['994237','488367','c49042']),3.15,2.67)

