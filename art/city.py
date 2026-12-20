import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from architecture import *
from weathering import breakage
import quayside
import horizon, neighborhood, block_stories, yards
from incidents import checkpoints
def pad():
    # pedestals, gutters and curbs, no step in gameplay
    b(0,0,-.064,51.52,59.52,.225,'d8d2c7','Paver')
    s.quad(0,0,.051,44.6,52.46,'b6ac9d','Grime')
    for j in [-1,1]:
        b(j*25.79,0,.021,.26,59.98,.069,'c8c1b3',C)
        b(0,j*29.79,.021,51.75,.26,.069,'c8c1b3',C)
        for i in range(-7,8):
            if i%4==0 or i%4==1:
                s.quad(j*25.798,i*3.81,.06,.213,3.71,'b9954a','Stripe')
            s.quad(j*25.74,i*3.92,.062,.302,.04,'4a4947')
        for i in range(-6,7):s.quad(i*4,j*29.79,.062,.041,.312,'4a4947')
        lamp(j*23.79,-j*27.51,pi*.5*j,pick(['e8ad70','edb374','a1ced8']),True)
        lamp(j*24,rf(-4,4),j*pi/2,pick(['efb878','89b9cf']))
        lamp(rf(-4,4),j*28.28,0 if j==1 else pi,pick(['ffc77d','ffae59','a1cddd']))
        hydrant(j*20.44,j*28.79)
        tree(24*j,j*17.8)
        tree(-j*11,j*28)
        for i in range(5):
            litter(j*24.94,rf(-28,28),16)
            litter(rf(-24,24),j*29.26,14)
        stain(j*rf(14,25),j*rf(-25,25))
    finish('Plinth')

def suburb(idx):
    # independently composed lots, storefronts, lanes and back courtyards
    nb=idx//12*3+idx%6//2
    def town(x,y,w,d,k=0,a=0,txt=None):
        building(x,y,w,d,k or random.randint(2,4),txt or pick(shops),orient=a)
    def district(x,y):
        gear(nb,x,y)
        litter(x+1,y+1)
        light(x,y,3.8,'d4d4a4',2.1,6)
    if idx in (6,8,5,18,14,23):
        landmark(nb)
        if nb==0:
            town(0,-23.2,34,8.3,4,pi,'MERCY  WARD')
            car(-14,11,.42,'Rescue',1)
            car(12,17,-.17,'Rescue')
            gurney(-5,10,.8)
            gurney(-16,-15.5,-.2)
            tape(8,9,.06,4.9)
            barrier(-7,15,-.26)
            for j in [-1,1]:
                town(j*18.4,-5,13,7.83,2,pi*.5*j,'RX   24')
                bench(j*17,22,pi)
                cone(j*3,12)
            district(18,-17)
            supply(-13.6,23.33,2)
        if nb==1:
            town(0,-23.2,39,8,3,pi,'ARCHIVE')
            for a in [-1,1]:
                for j in range(4):tree(a*18,-18+j*7.86)
                bench(15*a,-5,a*pi/2)
                bench(15*a,2,a*pi/2)
                car(a*11,18,1.2*a,'Patrol' if a==1 else 'Van',1)
                barrier(a*5.44,12.3,0,4.76)
                tape(a*16,10,.13,4.7)
                lamp(a*7,9,0,'ffe7b4')
            s.band(0,16,.086,5.69,.26,'c4b087',M)
            s.band(0,16,.087,4.96,.08,'cea971',M)
            for j in range(8):
                with s.frame(0,16,0,j*pi*.25):
                    s.poly([(-.76,1,.09),(0,.2,.09),(.76,1,.09),(0,4.58,.09)],'9e8966',M)
            district(-16,17)
            supply(16,-11,1)
        if nb==2:
            for j in [-1,1]:
                for a in [-1,1]:b(18*j+a*.84,0,.082,.095,59,.06,trim,M)
                for k in range(-20,21):b(18*j,k*1.38,.072,2.66,.17,.037,'443b36')
                car(18*j,-9*j,.004,'Tram')
                bench(j*8,11)
                lamp(j*13,13)
            town(0,-23.2,24,8.2,3,pi,'RAIL   OFFICE')
            car(-5,19,-1.3,'Cab')
            car(4,21,-.99,'Cab',2)
            district(-20,-19)
            supply(9,7,0)
        if nb==3:
            town(-4,-23,31,9,3,pi,'RIVER   BAZAAR')
            for a in [-1,1]:
                for j in [-1,0,1]:
                    stall(a*17.55,8*j-4)
                    stall(a*8.5,j*5.5+15)
                for j in range(10):
                    x=j*4-18
                    h=4.4+.007*x*x
                    s.ball(x,15+a*4,h,.26,.26,.39,'ff7039',G,7)
                    if j%3==0: light(x,15+a*4,h-.22,'ff6835',3,7)
                    if j<9:s.tube((x,15+a*4,h+.37),(x+4,15+a*4,4.77+.007*(x+4)**2),.025,tar,M,5)
            district(17.5,19.56)
            supply(-20,15,1)
            car(-16,21,-.23,'Van')
        if nb==4:
            town(0,-23.2,38,8.05,3,pi,'PALACE  ROOMS')
            for a in [-1,1]:
                town(a*18.5,-5,19,7.4,3,a*pi*.5,'CLUB  77' if a<0 else 'NIGHT   BAR')
                for j in range(4):
                    s.cyl(a*3.4,7.66+j*2.16,.57,.07,1,'b99147',M)
                    s.ball(a*3.4,7.66+j*2.16,1.19,.135,.135,.135,'cca759',M)
                    if j<3:s.tube((a*3.4,7.66+j*2.16,1.11),(a*3.4,7.66+(j+1)*2.16,1.11),.063,red)
                block(a*3.4,10.9,.14,6.62,1.1)
                lamp(a*10,12)
            s.quad(0,10,.084,6.08,12.04,'702330')
            car(9,19,.98,'Cab',1)
            car(-11,11,-.32,'Sedan')
            district(-21,-18.8)
            supply(12,11,1)
        if nb==5:
            for j in [-1,1]:
                cargo(18*j,3.3,pi/2,'934635')
                cargo(18*j,-10.4,pi/2,'405d61')
                cargo(6*j,-21,.01,'626e7d')
                boxpile(16*j,13)
                lamp(j*12,19,pi,'84cbe5')
                drum(j*7,19,j<0)
            crane(12,9)
            car(-6,16,.169,'Van')
            district(0,-19)
            supply(-13,15,2)
    elif idx in (0,3,7,10,12,21):
        # Brick apartment blocks: a courtyard connected to four narrow side streets
        for j in [-1,1]:
            for a in [-1,1]:
                x=12.22*j+rf(-1,1)
                y=14.5*a+rf(-1,1)
                w,d=rf(15,19.6),rf(14,21)
                town(x,y,w,d,0,pi if a>0 and j==-1 else 0)
            lamp(1,j*17,pi/2,'6d9fac')
            garbage(j*17,0,j*.1)
            bench(j*6,-1.65)
        car(-1,1.44,rf(.02,.47),'Cab' if idx%2 else 'Sedan',2 if idx in (7,12) else 0)
        district(1.54,-14.56)
        supply(7,1,idx%3)
        stain(1.42,-7.4)
        drum(-7,1,True)
        block_stories.build(idx)
    elif idx in (1,15):
        # Departures / impound yard
        town(-5,-18,32,13,2,0,'AUTO    REPAIR' if idx==1 else 'CITY   POLICE')
        town(17.8,-8,30,8.4,3,pi*.5,'TOW  AWAY' if idx==1 else 'PRECINCT    9')
        for a in [-1,1]:
            for j in range(7):
                s.quad(j*3.66-17.13,10+7.34*a,.075,.112,6.32,'c8beaa','Stripe')
                if j in ([0,1,4] if a<0 else [1,2,4,5]):
                    car(j*3.66-15.35,10+7.34*a,rf(-.13,.13)+pi*(a<0),'Patrol' if idx==15 and j==4 else 'Sedan',int(j==2))
            barrier(-18,10,.57*a,2.81) if a<0 else boxpile(15,12)
        car(-2,-5.85,1.76,'Patrol' if idx==15 else 'Van')
        lamp(-9,10,-pi/2)
        district(8,-4)
        supply(-16,-8,2)
    elif idx in (2,13,16):
        town(0,-17,39,15,4,0,'ST.  JUDES' if idx==2 else ('CAMPUS  3' if idx==16 else 'GREEN   PARK'))
        if idx==16:
            court()
            neighborhood.court_wear()
        else:
            for a in [-1,1]:
                for j in [-1,1]:
                    s.quad(a*11,j*7.66+8.6,.068,15.6,10.92,'9c9789','Soil')
                    for k in [-1,1]:
                        tree(a*11+k*4.1,j*7.66+8.6,False)
                        if idx==2:
                            for m in range(3):
                                u,v=a*10+k*4.2,j*7.66+5.86+m*2.76
                                b(u,v,.6,1.06,.31,1.05,'8e8b8c',C)
                                b(u,v+.26,.94,.15,.14,1.47,'bdb3a5',C)
                                b(u,v+.26,1.33,.71,.18,.115,'bdb3a5',C)
                                block(u,v,1.05,.45,1.35)
                    bench(a*8,j*4.91+8.6,pi if j>0 else 0)
                lamp(a*3.61,-3)
                lamp(a*3.61,19.9)
                railing(14*a,24,0,13.52)
            fountain(0,8.6)
            neighborhood.square_detail(idx)
        district(14,8.66)
        supply(-20,6,0)
    elif idx in (4,11,17,22):
        if idx in (4,22):
            crane(13.91,-9)
            for i in [-1,1]:
                for j in [-1,1]:
                    cargo(-6+i*8.3,j*15,.13,'456668' if j>0 else '854339')
                    boxpile(14*i,j*6,.3)
            for j in [-1,1]:tank(15*j,19,0,2.52);block(15*j,19,4.88,4.9,6)
            car(-1,-3,-.52,'Van',2)
        else:
            town(-9,-13,24,21,3,0,'EAST   FREIGHT' if idx==11 else 'CANNERY')
            town(13,-14,14,18,2,pi*.5,'TOOLS')
            for a in [-1,1]:
                for i in range(3):cargo(a*11.66,6.38*i+6.56,a*.185,pick(['285461','865235','655751']))
                boxpile(2.41*a,9+5*a,.22)
            car(-3,1.61,1.55,'Van')
        yards.dress(idx)
        district(-16,10.27)
        supply(18,-1,1)
        lamp(0,16)
    elif idx in (9,19,20):
        town(-11,-16.2,19.2,15,3,0,'RIVERS  GRILL' if idx!=19 else 'MUSIC')
        town(11,-16,18,15.5,2,0,'MOTEL  13' if idx!=20 else 'FERRY   INN')
        if idx==19:
            town(-9,13.52,23,19,3,0,'DOWNTOWN')
            for a in range(3):
                stall(12,2.2+a*8.24,False)
                tree(8,a*8.24)
        else:
            gas()
            neighborhood.gas_detail(idx)
            car(13,15,.11,'Sedan',1)
            car(-17,12,-.63,'Van',2)
        district(17,-3.11)
        supply(-9,-4.85,2)
        lamp(17,-2)
    finish('Lot_%02d'%idx)


def fountain(x,y):
    s.cyl(x,y,.48,3.24,.87,'777774',C,22)
    s.cyl(x,y,.94,3.36,.18,'a49376',C,22)
    s.cyl(x,y,1.05,3.07,.091,'1c3546','Sea',22)
    s.cyl(x,y,2,.66,1.98,'79694b',M,14,.23)
    s.cyl(x,y,2.86,.68,.5,'9d8b69',M,18,1.59)
    s.ball(x,y,3.48,.33,.33,.41,'c69964',M)
    block(x,y,5.52,5.52,1.08)
    light(x,y,4,'7ed3d7',3.5,9)
def court():
    s.quad(0,9,.064,33,21,'735142')
    s.quad(0,9,.067,29,16,'335c57')
    s.quad(0,9,.069,.13,16,chalk)
    s.band(0,9,.074,2,.13,chalk)
    for a in [-1,1]:
        s.quad(0,9+a*8,.069,29,.13,chalk)
        s.quad(a*14.5,9,.069,.13,16,chalk)
        s.quad(a*11.7,9,.071,5.61,5.2,'946d4f')
        s.band(9*a,9,.078,2,.124,chalk)
        s.band(13*a,9,.079,6.4,.131,chalk,P,32,pi*.5*a,pi)
        b(a*15.44,9,1.89,.14,.15,3.72,trim,M)
        b(a*14.37,9,3.4,2.21,.14,.12,trim,M)
        b(a*13.32,9,3.62,.08,1.94,1.05,'bdb399')
        s.band(a*12.88,9,3.21,.37,.073,'e13d27')
        block(a*15.44,9,.16,.16,2)
        railing(a*12,21,0,14)
        lamp(a*18,9,pi/2)
        bench(a*7,-3.44)
    car(-4,5,-.87,'Sedan',2)
    stain(-1,8,1.8)
def gas():
    for a in [-1,1]:
        b(a*7,9,2.61,.61,.54,5.18,'aba692',C)
        b(a*7,9,.23,2.62,9.89,.43,'afaa98',C)
        block(a*7,9,2.59,9.84,1.86)
        for j in [-1,1]:
            b(a*7,9+j*2.46,1.2,1.35,.94,1.86,'a13a30',M)
            b(a*7,9+j*2.46,1.79,1.38,.98,.65,'d4cdae',M)
            b(a*7,9+j*2.46,1.89,1.4,.81,.251,'1b3444',L)
            light(a*6.11,9+3*j,4.63,'c9eafd',3.12,8)
    b(0,9,5.18,19.42,12.76,.81,'9f2c24',M)
    b(0,9,5.34,19.44,12.84,.162,'ff9b4c',G)
    s.text('N  O  V  A      F  U  E  L',0,15.46,5.1,7,.53,chalk,G)
    s.cyl(-18,21,3.21,.169,6.35,trim,M)
    b(-18,21,5.93,4.72,.41,2.84,tar,M)
    s.text('GAS',-18,21.24,6.44,3.41,.97,'ff472b')
    s.text('2.49',-18,21.24,5.28,2.79,.74,warm,W)
def crane(x,y):
    with s.frame(x,y,0,.24):
        block(0,0,3.2,3.18,12)
        for i in [-1,1]:
            for j in [-1,1]:
                b(1.41*i,1.41*j,6,.205,.2,12,'b78033',M)
                for k in range(4):
                    s.tube((1.41*i,1.41*j,3*k),(1.41*i,-1.41*j,3*k+3),.084,'dd9f41',M,5)
                    s.tube((1.41*i,1.41*j,3*k),(-1.41*i,1.41*j,3*k+3),.084,'dd9f41',M,5)
            for k in range(13):
                s.tube((-17+k*2,i*.72,12),(-16+k*2,i*.72,13.6),.101,'c78338',M,5)
                s.tube((-16+k*2,i*.72,13.6),(-15+k*2,i*.72,12),.101,'ce9237',M,5)
            for j in [12,13.6]:b(-4,.72*i,j,26,.24,.19,'da9a39',M)
        b(6,0,12,3.2,2.41,2.24,'716d64',C)
        b(-1,0,12,2.43,2.71,1.76,'a27539',M)
        s.tube((-12,0,12),(-12,0,3.6),.058,tar,M)
        b(-12,0,3.5,.72,.69,.6,hazard,M)
def roads():
    for row in range(5):
        for col in range(7):
            x,y=(col-3)*64,(row-2)*72
            begin(x,y,'Avenues')
            for a in [-1,1]:
                if a==1 and row==4:continue
                s.quad(0,6.38*a,.023,10.92,.24,'d7d3bd','Stripe')
                s.quad(6.38*a,0,.023,.24,10.92,'d7d3bd','Stripe')
                for j in range(-6,7):
                    s.quad(.843*j,8.17*a,.026,.424,2.68,'e2dec7','Stripe')
                    s.quad(8.17*a,.843*j,.026,2.68,.424,'e2dec7','Stripe')
            if col<6:
                for a in [-1,1]:
                    s.quad(32,.123*a,.015,44.6,.104,'e6b956','Stripe')
                    s.quad(32,5.59*a,.016,44.61,.105,'bab8a7','Stripe')
                    for k in range(6): s.quad(14.4+k*7.16,3.48*a,.016,2.67,.112,'d1cbb8','Stripe')
                manhole(17,1.66,(row+col)%3==2)
                car(rf(15,22),-4.072,rf(-.27,.27)+1.57,pick(['Cab','Sedan','Sedan','Van']),pick([0,1,0,2]))
                car(rf(39,48),4.169,rf(-.21,.19)-1.57,pick(['Cab','Sedan','Sedan','Patrol']),pick([0,0,1]))
                litter(19,-2.26,35)
                stain(41,-2.29,.98)
                if (row+col)%2==0:
                    car(31,-1.87,-.76,'Sedan')
                    cone(33,1.41)
                    cone(34,1.84)
                    barrier(35,2.72,-.52)
            if row<4:
                for a in [-1,1]:
                    s.quad(.123*a,36,.015,.11,52.79,'e6b956','Stripe')
                    s.quad(5.59*a,36,.016,.12,52.79,'c9c7b2','Stripe')
                    for k in range(7):s.quad(3.48*a,14+k*7.18,.016,.114,2.89,'d4cdb8','Stripe')
                manhole(-1.86,52,(row+col)%4==0)
                car(4.1,rf(14,25),rf(-.32,.31),pick(['Cab','Van','Sedan','Patrol']),pick([0,0,1,2]))
                car(-4.25,rf(42,56),3.14+rf(-.23,.16),pick(['Patrol','Sedan','Cab']),pick([1,0,0,2]))
                if (row*7+col)%3==0:
                    car(.64,35,-.82,'Tram' if col==5 else 'Van',1)
                    stain(1.18,30)
                if (row+col)%3==2:
                    barrier(-3,38,.23,5)
                    drum(-5,34,True)
                    cone(.51,38.64)
                    tape(2.04,39.67,-.149,2.55)
                litter(2,23)
            if col==0 or col==6:
                a=-1 if col==0 else 1
                b(a*8,0,1.32,1,73,2.64,'8c8781',C)
                for j in [-24,-12,0,12,24]:
                    b(a*7.5,j,1.49,.55,.66,3.12,'595859',M)
                    b(a*7.19,j,2.6,.19,.21,.23,'f63323',G)
                for j in [-16,14]:b(a*21,j,7.5,17,24,15,'444852','Masonry')
            if row==0:
                b(0,-8,1.46,65,1,2.87,'847f7b',C)
                for j in range(-3,4):
                    b(9*j,-7.48,1.62,.92,.35,3.2,'5c5d62',M)
                    b(9*j,-7.19,2.62,.16,.19,.24,'f52927',G)
                for j in [-17,13]:b(j,-24,8,22,17,16,'676356','Brick')
            if row==4:
                if col!=5:b(0,8,.54,64,1,1.14,'847f7b',C)
                else:
                    for a in [-1,1]:b(a*18.1,8,.54,27.8,1,1.14,'847f7b',C)
                for j in [-22,-12,12,22]:b(j,7.64,1.18,.61,.64,2.38,'4e5662',M)
                if col==5:
                    s.band(0,0,.046,4.87,.216,cyan,'Beacon')
                    for k in range(8):
                        with s.frame(0,0,0,k*pi*.25):
                            b(0,5.12,.17,.65,.18,.32,cyan,'Beacon')
                    b(0,7.24,3.48,9.65,.46,1.45,tar,M)
                    s.text('AIRLIFT     /     06',0,7,3.49,8,.84,cyan,G,pi)
                    for a in [-1,1]:
                        b(a*4.61,7.21,1.68,.23,.28,3.44,trim,M)
                        light(a*4.34,4,2.3,'50fbbd',3.81,8,'gate')
                    database['exits'].append([x,y])
            if row==2 and col==3:
                car(-6.53,-3.4,.96,'Patrol',1)
                car(8.6,-4.77,-.96,'Sedan',2)
                lamp(-6.56,-6.58,.32,'ffbd70',True)
                barrier(-3.41,-5.52,-.29)
                cone(-2,-4.51)
                cone(-1.54,-5)
                stain(2.86,1.88)
                litter(-4,2.35,36)
                s.text('EVAC',-1.6,4.6,.048,5.83,1.37,'cdcbb2','Stripe',ground=True)
                supply(5.69,3.31,1)
            breakage(row,col)
            finish('Street_%d_%d'%(row,col))
    begin(0,0,'Avenues')
    s.quad(0,-1.6,0,416,307.2,'edeae7','Tarmac')
    block(0,152,403,1,1.32)
    block(0,-152,403,1,2.76)
    for j in [-1,1]:block(j*200,0,1,305,2.6)
    finish('Foundation')


def drydock():
    begin(128,211,'06  Breakwater')
    from sea_grid import inlet
    inlet(s)
    b(0,0,-.636,56,48,1.27,'aeb0ac','Grime')
    for j in range(-3,4):
        s.quad(j*7,0,.013,.083,47,'655d55',M)
        s.quad(0,j*7,.014,56,.083,'655d55',M)
    for k in [-1,1]:
        block(0,k*24,57,.46,1.1)
        block(k*28,0,.46,48,1.1)
        s.quad(0,k*22.68,.029,55,.149,'e7ad4c','Stripe')
        s.quad(k*26.56,0,.029,.154,47,'e7ad4c','Stripe')
        for a in [-1,1]:
            railing(a*15,k*23.84,0,22)
            railing(k*27.8,a*12,pi*.5,17)
            lamp(k*17,a*21,pi if a>0 else 0,'edbd81')
            lamp(k*25,a*9,-k*pi/2,'bcdef9')
            for j in range(4):b(a*4.74,k*(22.9+j*.59),.48,.194,.25,1,trim,M)
            b(a*4.74,k*23.92,1.03,.22,2.48,.12,red,W)
            b(a*4.74,k*23.92,.46,.23,2.48,.12,chalk,W)
            boxpile(a*16,15*k,.33*k)
            stain(a*10,k*18)
            litter(a*12,k*11,32)
            supply(a*22,k*17,0 if a*k<0 else 2)
        cargo(k*14,2*k,.36*k,'3f596b' if k>0 else '903629')
        boxpile(k*10.45,k*4.67)
        lamp(k*11,-4*k,k*1.72,'ffc989')
        barrier(3.72*k,11.68*k,.18,5.7)
        barrier(-5.4*k,11.24*k,-.06,4.79)
        drum(k*18,-6.42*k,True)
        supply(-k*13,k*10,1)
        b(0,k*29,-.17,8.7,10.7,.33,'817e78',M)
        b(k*35,0,-.17,14.2,6.7,.34,'89827b',M)
        for j in range(-4,5):
            b(k*35,j*4,-.58,2,2,1.5,'555759',C)
            b(k*35,j*4,.34,1.07,.94,.35,'835f32',M)
    for i in [6.5,7.1]:
        s.band(0,0,.04,i,.178,'e5bd69','Stripe',64)
    s.text('0 6',0,-2.16,.062,5.34,3.73,'ecc886','Stripe',ground=True)
    s.text('TIDAL     LOCK',0,2.22,.063,8.27,1.16,'d4c9ac','Stripe',ground=True)
    light(0,0,6.56,'a1cbdc',4.64,13)
    finish('Lock_06')
    quayside.dock_details()
    quayside.gantry()
    quayside.moorings()
    quayside.ferry()
    database['defence']=[128,211]
def build():
    roads()
    drydock()
    for n in range(24):
        x,y=(n%6-2.5)*64,(n//6-1.5)*72
        sector=n//12*3+n%6//2
        begin(x,y,'%02d  %s  •  %02d'%(sector+1,names[sector].strip(),n))
        pad()
        suburb(n)
        print('Block',n,flush=True)
    checkpoints()
    horizon.build()
    from outpost import install
    install(database)
    import street_cache
    street_cache.install(database)
    # Store compact anchors in the Blender scene and matching performance metadata.
    text=bpy.data.texts.new('Layout.json')
    text.write(json.dumps(database,indent=1))
    (MODELS/'Layout.json').write_text(json.dumps(database,separators=(',',':')),encoding='utf8')
    from anchors import make_guides
    make_guides(database)
    save('Harbour')
if __name__=='__main__':build()

